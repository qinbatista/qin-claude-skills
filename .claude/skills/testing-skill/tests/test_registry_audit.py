"""Exercise registry drift and duplicate-purpose detection."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SKILL_ROOT.parents[2]
SCRIPT = SKILL_ROOT / "scripts" / "audit_registry.py"
SPEC = importlib.util.spec_from_file_location("audit_registry", SCRIPT)
AUDITOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDITOR)
sys.path.insert(0, str(PROJECT_ROOT / "plugin" / "skills" / "code-skill" / "scripts"))
from hidden_process import hidden_process_options


@contextmanager
def fixture_project():
    """A throwaway project inside this repository's ignored Cache, removed with its parent when empty."""
    cache_root = PROJECT_ROOT / "Cache" / "temp-testing-skill"
    cache_root.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="external-test-", dir=cache_root) as temporary_root:
            project_root = Path(temporary_root)
            skill_file = project_root / ".claude" / "skills" / "testing-skill" / "SKILL.md"
            skill_file.parent.mkdir(parents=True)
            skill_file.write_text("---\nname: testing-skill\n---\n", encoding="utf-8")
            yield project_root
    finally:
        try:
            cache_root.rmdir()
        except OSError:
            pass


def write(path, text="# fixture\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def entry(path, purpose, owner, runner="unittest"):
    return {"path": path, "purpose": purpose, "goal": f"Fixture goal for {purpose}.", "level": 2, "runner": runner, "owner": owner}


class RegistryAuditTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads((SKILL_ROOT / "references" / "test-registry.json").read_text(encoding="utf-8"))

    def test_real_project_registry_matches_test_files(self):
        self.assertEqual(AUDITOR.audit_registry(PROJECT_ROOT, self.registry), [])
        self.assertEqual(AUDITOR.inventory_drift(PROJECT_ROOT, self.registry), {"missing": [], "unregistered": []})

    def test_every_packaged_skill_test_is_registered_by_its_layout_path(self):
        registered = {item["path"] for item in self.registry["tests"]}
        packaged = {path.relative_to(PROJECT_ROOT).as_posix() for path in (PROJECT_ROOT / "plugin" / "skills").glob("*/tests/test_*.py")}
        self.assertTrue(packaged)
        self.assertTrue(packaged.issubset(registered), sorted(packaged - registered))
        self.assertFalse([path for path in registered if path.split("/", 1)[0].endswith("-skill")], "registry paths must start at plugin/skills/")

    def test_missing_entry_and_duplicate_purpose_are_reported(self):
        missing = json.loads(json.dumps(self.registry))
        omitted = next(item for item in missing["tests"] if item["path"].startswith("plugin/skills/"))
        missing["tests"].remove(omitted)
        self.assertIn(f"unregistered test file: {omitted['path']}", AUDITOR.audit_registry(PROJECT_ROOT, missing))

        duplicate = json.loads(json.dumps(self.registry))
        duplicate["tests"][1]["purpose"] = duplicate["tests"][0]["purpose"]
        self.assertIn(f"duplicate purpose: {duplicate['tests'][0]['purpose']}", AUDITOR.audit_registry(PROJECT_ROOT, duplicate))

        duplicate_goal = json.loads(json.dumps(self.registry))
        duplicate_goal["tests"][1]["goal"] = duplicate_goal["tests"][0]["goal"].upper().replace(",", "  ")
        self.assertTrue(any(issue.startswith("duplicate goal:") for issue in AUDITOR.audit_registry(PROJECT_ROOT, duplicate_goal)))

    def test_removed_and_added_skill_tests_are_reported_separately(self):
        with fixture_project() as project_root:
            write(project_root / "plugin" / "skills" / "demo-skill" / "SKILL.md", "---\nname: demo-skill\n---\n")
            write(project_root / "plugin" / "skills" / "demo-skill" / "tests" / "test_kept.py")
            write(project_root / "plugin" / "skills" / "demo-skill" / "tests" / "test_added.py")
            write(project_root / "plugin" / "skills" / "demo-skill" / "tests" / "fixture_helper.py")
            write(project_root / "plugin" / "skills" / "not-a-skill" / "tests" / "test_ignored.py")
            registry = {"schema_version": 1, "tests": [
                entry("plugin/skills/demo-skill/tests/test_kept.py", "kept", "demo-skill"),
                entry("plugin/skills/demo-skill/tests/test_removed.py", "removed", "demo-skill"),
            ]}
            issues = AUDITOR.audit_registry(project_root, registry)
            self.assertIn("missing test file: plugin/skills/demo-skill/tests/test_removed.py", issues)
            self.assertIn("unregistered test file: plugin/skills/demo-skill/tests/test_added.py", issues)
            self.assertEqual(AUDITOR.inventory_drift(project_root, registry), {"missing": ["plugin/skills/demo-skill/tests/test_removed.py"], "unregistered": ["plugin/skills/demo-skill/tests/test_added.py"]})

            write(project_root / ".claude" / "skills" / "testing-skill" / "references" / "test-registry.json", json.dumps(registry))
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--project-root", str(project_root)], capture_output=True, text=True,
                                    timeout=60, stdin=subprocess.DEVNULL, **hidden_process_options())
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("registered but missing on disk (1; remove or update the entry):\n  plugin/skills/demo-skill/tests/test_removed.py", result.stderr)
            self.assertIn("on disk but not registered (1; add an entry):\n  plugin/skills/demo-skill/tests/test_added.py", result.stderr)
            report = json.loads(result.stderr.strip().splitlines()[-1])
            self.assertEqual((report["missing"], report["unregistered"]), (["plugin/skills/demo-skill/tests/test_removed.py"], ["plugin/skills/demo-skill/tests/test_added.py"]))

    def test_skill_owned_tests_require_their_owner_and_unittest(self):
        with fixture_project() as project_root:
            write(project_root / "plugin" / "skills" / "demo-skill" / "SKILL.md", "---\nname: demo-skill\n---\n")
            write(project_root / "plugin" / "skills" / "demo-skill" / "tests" / "test_owned.py")
            write(project_root / ".claude" / "skills" / "testing-skill" / "tests" / "test_local.py")
            registry = {"schema_version": 1, "tests": [
                entry("plugin/skills/demo-skill/tests/test_owned.py", "owned", "other-skill"),
                entry(".claude/skills/testing-skill/tests/test_local.py", "local", "testing-skill", runner="pytest"),
            ]}
            issues = AUDITOR.audit_registry(project_root, registry)
            self.assertIn("entry 1: Skill-owned test requires owner demo-skill and runner unittest: plugin/skills/demo-skill/tests/test_owned.py", issues)
            self.assertIn("entry 2: Skill-owned test requires owner testing-skill and runner unittest: .claude/skills/testing-skill/tests/test_local.py", issues)

    def test_required_external_test_location_is_registered_without_copying(self):
        with fixture_project() as project_root:
            external_test = project_root / "NativeApp" / "Toolchain" / "Tests" / "test_interaction.py"
            write(external_test, "# Native toolchain test fixture\n")
            registry = {"schema_version": 1, "tests": [{"path": external_test.relative_to(project_root).as_posix(), "purpose": "native-interaction", "goal": "Verify the toolchain interaction at its required test location.", "level": 2, "runner": "Native runner", "owner": "NativeApp"}]}
            self.assertEqual(AUDITOR.audit_registry(project_root, registry), [])
            skill_file = project_root / ".claude" / "skills" / "testing-skill" / "SKILL.md"
            skill_file.write_text("---\nname: wrong-skill\n---\n", encoding="utf-8")
            self.assertIn("testing-skill/SKILL.md requires frontmatter name: testing-skill", AUDITOR.audit_registry(project_root, registry))


if __name__ == "__main__":
    unittest.main()
