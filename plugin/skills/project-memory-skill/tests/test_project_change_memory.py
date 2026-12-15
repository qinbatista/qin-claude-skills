import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SKILLS_ROOT = Path(__file__).resolve().parents[2]
# The repository root (above plugin/skills) owns the ignored Cache used by tests.
ARTIFACT_PROJECT = SKILLS_ROOT.parents[1]
sys.path.insert(0, str(SKILLS_ROOT / "workflow-skill" / "scripts"))
from task_artifact_paths import resolve_task_artifact_root, validate_external_directory
sys.path.insert(0, str(SKILLS_ROOT / "code-skill" / "scripts"))
from hidden_process import hidden_process_options


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "project_change_memory.py"
SPEC = importlib.util.spec_from_file_location("project_change_memory", SCRIPT)
MEMORY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MEMORY)

SEARCH_RUNTIME = '''
import json
from pathlib import Path
def search_events(**arguments):
    Path(__file__).with_name("search-arguments.json").write_text(json.dumps(arguments, sort_keys=True), encoding="utf-8")
    return {"status": "ok", "matches": [{"event_id": "event-1", "project": arguments["project"]}]}
'''


class ProjectChangeMemoryTests(unittest.TestCase):
    def setUp(self):
        override = os.environ.get("PROJECT_CHANGE_MEMORY_TEST_CACHE")
        self.cache = validate_external_directory(override, ARTIFACT_PROJECT) if override is not None else resolve_task_artifact_root(ARTIFACT_PROJECT, "project-change-memory-tests", create=True)
        self.cache.mkdir(parents=True, exist_ok=True)
        if override is None:
            self.addCleanup(self.cache.rmdir)
        environment = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": "", "CLAUDE_OBSIDIAN_VAULT": "", "CLAUDE_CODE_SESSION_ID": ""})
        environment.start()
        self.addCleanup(environment.stop)

    def vault(self, root, runtime=SEARCH_RUNTIME):
        vault = Path(root) / "vault"
        (vault / "AI Memory").mkdir(parents=True)
        (vault / "Projects").mkdir()
        (vault / "AI Memory" / "ai_memory.py").write_text(runtime, encoding="utf-8")
        return vault

    def test_optional_package_resolves_only_declared_roots_from_its_installed_registry(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary, mock.patch.object(MEMORY.Path, "home", return_value=Path(temporary)):
            home = Path(temporary)
            collection = "Examples"
            renamed = MEMORY.LEGACY_RENAMED_ROOT
            primary = f"{collection}/Inventory"
            current = home / "Documents" / renamed
            package = MEMORY._companion_owner_catalogs()[0]
            self.assertTrue(package.is_relative_to(home / ".claude" / "skills"))
            rows = [[primary, "Inventory"], [renamed, "Inventory"]]
            contents = json.dumps({"schema_version": 1, "document_roots": rows})
            self.assertEqual(package, home / ".claude/skills/qin-claude-unity-skill/skills/unity-code-skill/assets/project-memory-owners.json")
            for unrelated in (home / ".claude/skills/unrelated/assets/project-memory-owners.json", home / ".claude/skills/qin-claude-unity-skills/skills/unity-code-skill/assets/project-memory-owners.json", home / ".agents/skills" / "qin-unity-skills/unity-code-skill/assets/project-memory-owners.json"):
                unrelated.parent.mkdir(parents=True)
                unrelated.write_text(contents, encoding="utf-8")
            with self.assertRaises(MEMORY.ProjectOwnerRegistryUnavailable):
                MEMORY._registered_owner(current, require_registration=True)
            self.assertIsNone(MEMORY._registered_owner(home / "Documents" / collection / "Independent"))
            package.parent.mkdir(parents=True)
            package.write_text(contents, encoding="utf-8")
            self.assertEqual(MEMORY._registered_owner(current / "src"), "Inventory")
            self.assertIsNone(MEMORY._registered_owner(home / "Documents/Clones" / current.name))
            self.assertIsNone(MEMORY._registered_owner(current / "Cache/temp-fixture"))
            self.assertEqual(MEMORY._registered_owner_project_keys("Inventory"), {MEMORY._project_key_for_root(home / "Documents" / path) for path, owner in rows})

            for bad in ([renamed.swapcase(), "Other"], [renamed, "Other"], ["../escape", "Other"], ["Muse/MuseAI", "Other"], [primary + "/nested", "Other"], [f"{collection}/Foreign", "Global Codex Skills"], [f"{collection}/Foreign", "Global Claude Skills"], [f"{collection}/MuseAI", "MuseAI"], ["Cache/Foreign", "Other"]):
                with self.subTest(row=bad):
                    package.write_text(json.dumps({"schema_version": 1, "document_roots": [*rows, bad]}), encoding="utf-8")
                    with self.assertRaises(MEMORY.ProjectOwnerRegistryUnavailable):
                        MEMORY._registered_owner(current, require_registration=True)
                    self.assertEqual(MEMORY._registered_owner(home / "Documents/Muse/MuseAI"), "MuseAI")

    def test_global_skill_owners_keep_claude_and_codex_history_separate(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary, mock.patch.object(MEMORY.Path, "home", return_value=Path(temporary)):
            home = Path(temporary)
            for directory in (".claude", ".claude/skills", ".claude/skills/qin-claude-skills/skills/project-memory-skill", "Documents/ClaudeSkills/qin-claude-skills"):
                self.assertEqual(MEMORY._registered_owner(home / directory), "Global Claude Skills", directory)
            self.assertEqual(MEMORY._registered_owner(home / "Documents/AIProject/qin-codex-skills/management-skill"), "Global Codex Skills")
            for directory in (".claude/projects/game", ".claude/plugins/cache/plugin", ".claude/cache/session", ".agents/skills/project-memory-skill", ".codex/skills/project-memory-skill"):
                self.assertIsNone(MEMORY._registered_owner(home / directory), directory)
            alternate = home / "alternate-claude"
            with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(alternate)}):
                self.assertEqual(MEMORY._registered_owner(alternate / "skills" / "qin-claude-skills"), "Global Claude Skills")
                self.assertEqual(MEMORY._registered_owner(home / ".claude" / "skills"), "Global Claude Skills")
                self.assertIsNone(MEMORY._registered_owner(alternate / "projects" / "game"))

    def test_owner_aliases_accept_both_clients_spellings(self):
        for value, owner in (("qin-claude-skills", "Global Claude Skills"), ("Global Claude Skills", "Global Claude Skills"), ("qin-codex-skills", "Global Codex Skills"), ("global codex skills", "Global Codex Skills"), ("MuseAI", "MuseAI")):
            self.assertEqual(MEMORY._canonical_project_owner(value), owner)

    def test_no_client_local_store_is_resolved_or_written(self):
        for retired in ("DEFAULT_STORE", "record_change", "remove_invalid_record", "reconcile_projections", "search_records"):
            self.assertFalse(hasattr(MEMORY, retired), retired)
        source = SCRIPT.read_text(encoding="utf-8")
        for marker in (".codex", "CODEX_", "project-change-memory\""):
            self.assertNotIn(marker, source)

    def test_explicit_existing_vault_is_resolved_without_local_write(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary:
            vault = self.vault(temporary, "# runtime\n")
            self.assertEqual(MEMORY._resolve_vault(vault), vault.resolve())
            self.assertFalse((vault / "events.jsonl").exists())

    def test_only_the_claude_vault_variable_selects_the_vault(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary:
            vault = self.vault(temporary, "# runtime\n")
            with mock.patch.object(MEMORY, "_configured_open_vault", return_value=None), mock.patch.object(MEMORY, "DEFAULT_VAULT", Path(temporary) / "absent"):
                with mock.patch.dict(os.environ, {"CODEX_OBSIDIAN_VAULT": str(vault)}):
                    self.assertIsNone(MEMORY._resolve_vault())
                with mock.patch.dict(os.environ, {"CLAUDE_OBSIDIAN_VAULT": str(vault)}):
                    self.assertEqual(MEMORY._resolve_vault(), vault.resolve())

    def test_search_reads_exact_owner_history_through_the_vault_runtime(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary:
            project = Path(temporary) / "ExampleProject"
            project.mkdir()
            vault = self.vault(temporary)
            before = sorted(path.relative_to(vault) for path in vault.rglob("*"))
            session = "019F2500-AAAA-7000-8000-123456789ABC"
            with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": session}):
                result = MEMORY.search_history(project, module="memory-closeout", files=["src/memory.py"], query="retain", vault=vault)
            arguments = json.loads((vault / "AI Memory" / "search-arguments.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "ok")
            self.assertEqual((result["project"], result["history_document"]), ("ExampleProject", "AI Memory/events.jsonl"))
            self.assertEqual(arguments["project"], "ExampleProject")
            self.assertEqual(arguments["file_path"], "src/memory.py")
            self.assertEqual(arguments["session_id"], session.lower())
            self.assertFalse(arguments["all_projects"])
            (vault / "AI Memory" / "search-arguments.json").unlink()
            self.assertEqual(sorted(path.relative_to(vault) for path in vault.rglob("*")), before)
            with self.assertRaisesRegex(ValueError, "at most one"):
                MEMORY.search_history(project, files=["a.py", "b.py"], vault=vault)
            with self.assertRaisesRegex(ValueError, "project-root is required"):
                MEMORY.search_history(vault=vault)

    def test_search_without_a_vault_runtime_is_pending(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary:
            project = Path(temporary) / "project"
            project.mkdir()
            result = MEMORY.search_history(project, vault=Path(temporary) / "missing")
            self.assertEqual((result["status"], result["reason"], result["matches"]), ("pending", "obsidian_vault_unavailable", []))
            vault = self.vault(temporary, "# runtime without search\n")
            self.assertEqual(MEMORY.search_history(project, vault=vault)["reason"], "vault_search_unavailable")

    def test_cli_search_and_status_use_the_vault(self):
        with tempfile.TemporaryDirectory(dir=self.cache) as temporary:
            project = Path(temporary) / "ExampleProject"
            project.mkdir()
            vault = self.vault(temporary)
            environment = {**os.environ, "HOME": temporary, "PYTHONDONTWRITEBYTECODE": "1", "QIN_TASK_NAME": "Port memory"}
            searched = subprocess.run([sys.executable, "-B", str(SCRIPT), "--vault", str(vault), "search", "--project-root", str(project), "--query", "retain"], capture_output=True, text=True, timeout=30, env=environment, **hidden_process_options())
            self.assertEqual(searched.returncode, 0, searched.stderr)
            self.assertEqual(json.loads(searched.stdout)["matches"][0]["project"], "ExampleProject")
            self.assertEqual(json.loads((vault / "AI Memory" / "search-arguments.json").read_text(encoding="utf-8"))["task_name"], "Port memory")
            status = subprocess.run([sys.executable, "-B", str(SCRIPT), "--vault", str(vault), "status"], capture_output=True, text=True, timeout=30, env=environment, **hidden_process_options())
            self.assertEqual(json.loads(status.stdout), {"status": "ready", "obsidian": {"status": "available", "vault": "vault"}})
            missing_root = subprocess.run([sys.executable, "-B", str(SCRIPT), "--vault", str(vault), "search", "--query", "retain"], capture_output=True, text=True, timeout=30, env=environment, **hidden_process_options())
            self.assertEqual(missing_root.returncode, 2)
            self.assertIn("--project-root", missing_root.stderr)
            self.assertNotIn("Traceback", missing_root.stderr)
            for retired in (["record"], ["reconcile"], ["remove-invalid"], ["--store", str(vault), "status"]):
                with self.subTest(arguments=retired):
                    rejected = subprocess.run([sys.executable, "-B", str(SCRIPT), *retired], capture_output=True, text=True, timeout=30, env=environment, **hidden_process_options())
                    self.assertEqual(rejected.returncode, 2)


if __name__ == "__main__":
    unittest.main()
