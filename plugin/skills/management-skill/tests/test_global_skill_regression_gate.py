import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "global_skill_regression_gate.py"
MODULE_SPEC = importlib.util.spec_from_file_location("global_skill_regression_gate", MODULE_PATH)
GATE = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(GATE)
# The pack repository: <repo>/plugin/skills/management-skill/tests/<this file>.
PROJECT_ROOT = Path(__file__).resolve().parents[4]
SKILLS_ROOT = PROJECT_ROOT / GATE.SKILLS_RELATIVE_PATH


def install_like_the_pack_installer(source_plugin, target):
    """A deployed pack as tools/install.py leaves it: plugin/ without tests, plus its marker."""
    GATE.shutil.copytree(source_plugin, target, ignore=GATE.shutil.ignore_patterns("tests", "__pycache__", "*.pyc", ".DS_Store"))
    (target / GATE.INSTALL_MARKER).write_text('{"name": "test"}\n', encoding="utf-8")


class GlobalSkillRegressionGateTests(unittest.TestCase):
    def run_main(self, argv, environment):
        report = {"status": "pass", "summary": {}}
        with mock.patch.dict(os.environ, environment), mock.patch.object(GATE.sys, "argv", ["global_skill_regression_gate.py", *argv]), \
                mock.patch.object(GATE, "run_gate", return_value=report) as runner, mock.patch.object(GATE, "write_report") as write_report, \
                mock.patch.object(GATE, "append_history") as append_history, mock.patch("builtins.print"):
            self.assertEqual(GATE.main(), 0)
        return runner, write_report, append_history, report

    def test_cli_defaults_to_the_installed_pack_under_the_claude_home(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            home = Path(temp_dir) / "claude-home"
            runner, *_ = self.run_main(["check", "--project-root", str(PROJECT_ROOT), "--mode", "source"], {"CLAUDE_CONFIG_DIR": str(home)})
            name = json.loads((PROJECT_ROOT / "plugin/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["name"]
            runner.assert_called_once_with(PROJECT_ROOT.resolve(), (home / "skills" / name).resolve(), "source")
            other = Path(temp_dir) / "elsewhere"
            for option in ("--deployed-root", "--skills-dir"):
                with self.subTest(option=option):
                    runner, *_ = self.run_main(["check", "--project-root", str(PROJECT_ROOT), "--mode", "deployed", option, str(other)], {"CLAUDE_CONFIG_DIR": str(home)})
                    runner.assert_called_once_with(PROJECT_ROOT.resolve(), other.resolve(), "deployed")

    def test_cli_defaults_reports_to_the_configured_task_cache(self):
        task_cache = GATE.resolve_task_artifact_root(PROJECT_ROOT, "testing-skill")
        _, write_report, append_history, report = self.run_main(
            ["check", "--project-root", str(PROJECT_ROOT), "--mode", "source", "--deployed-root", str(PROJECT_ROOT / "plugin")],
            {"QIN_PROJECT_CACHE_ROOT": str(task_cache)})
        write_report.assert_called_once_with(task_cache / "global-skill-regression" / "latest.json", report)
        append_history.assert_called_once_with(task_cache / "global-skill-regression" / "history.jsonl", report)

    def test_catalog_covers_the_pack_skills_with_resolvable_commands(self):
        catalog = GATE.load_catalog(PROJECT_ROOT)
        self.assertEqual(sorted(catalog["managed_skills"]), sorted(path.parent.name for path in SKILLS_ROOT.glob("*/SKILL.md")))
        capability_ids = [capability["id"] for capability in catalog["capabilities"]]
        check_ids = {check["id"] for check in catalog["checks"]}
        referenced = {check_id for capability in catalog["capabilities"] for check_id in capability["checks"]}
        self.assertEqual(len(capability_ids), len(set(capability_ids)))
        self.assertEqual(check_ids, referenced)
        self.assertTrue({"skill-usage-visibility", "action-completion", "coordination", "verification", "ending-memory", "project-isolation",
                         "concise-code", "installation", "source-publication", "project-ai-index"}.issubset(capability_ids))
        self.assertFalse({"agents-preservation"} & set(capability_ids))
        self.assertFalse({"global-agents-parity", "lifecycle-trigger-matrix", "model-capability-sync", "cache-layout-units"} & check_ids)
        self.assertFalse(any(check["kind"] == "attestation" for check in catalog["checks"]))
        retired = {item["id"]: item["replacement"] for item in catalog["retired_architectures"]}
        self.assertEqual(retired["global-agents-preservation"], "installation")
        self.assertTrue(set(retired.values()).issubset(capability_ids))
        for capability in catalog["capabilities"]:
            self.assertIn(capability["owner_skill"], catalog["managed_skills"])
            self.assertTrue(capability["function"].strip())
        for check in catalog["checks"]:
            for argument in check.get("command", []):
                if "/" in argument and not argument.startswith("{"):
                    with self.subTest(check=check["id"], argument=argument):
                        self.assertTrue((PROJECT_ROOT / argument).exists())
        by_id = {check["id"]: check for check in catalog["checks"]}
        for source_only in ("project-testing-units", "project-ai-index-check", "pack-units", "git-diff-check"):
            self.assertEqual(by_id[source_only]["targets"], ["source"])
        self.assertEqual(by_id["plugin-manifest"]["targets"], ["source", "deployed"])
        verification = next(capability for capability in catalog["capabilities"] if capability["id"] == "verification")
        self.assertIn("project-testing-units", verification["checks"])

    def test_catalog_previews_steps_and_keeps_verification_in_task(self):
        policy = GATE.load_catalog(PROJECT_ROOT)["policy"]
        self.assertEqual(policy["workflow_version"], 6)
        self.assertEqual(policy["ending_placement"], "active_task")
        self.assertEqual(policy["ending_completion"], "inline_guidance_memory_and_resource_readback")
        self.assertEqual(policy["claude_sessions"], "user_managed")
        for obsolete in ("ending_creation_requires_native_delete_route", "ending_launch_completion", "ending_origin_recovery"):
            self.assertNotIn(obsolete, policy)
        self.assertEqual(policy["execution_preview"], "brief_goal_and_steps_before_execution")
        self.assertEqual(policy["action_request_completion"], "execute_recover_deliver_or_evidenced_blocker")
        self.assertEqual(policy["skill_usage_reporting"], "final_only_actual_use_steps_and_reasons")
        self.assertEqual(policy["verification_owner"], "active_task")
        self.assertEqual(policy["ending_purpose"], "memory_resources_and_project_index")
        self.assertEqual(policy["project_index_lifecycle"], "start_resume_intent_structure_finish")
        self.assertEqual(policy["missing_memory"], "respect_vault_creation_scope_then_skip_absent_matching_note")
        self.assertTrue(policy["process_contract_is_not_result_memory"])

    def test_catalog_preserves_safe_install_and_publication_separation(self):
        policy = GATE.load_catalog(PROJECT_ROOT)["policy"]
        for flag in ("local_install_always_replaces_managed_skills", "local_install_writes_only_pack_root_and_receipts", "local_install_backup_and_safe_write_prerequisites_only", "maintainer_publication_owns_release_validation", "github_publication_requires_pass"):
            self.assertTrue(policy[flag], flag)
        for flag in ("local_deployment_completion_requires_pass", "local_install_write_requires_pass", "local_install_semantic_precheck_allowed", "local_installation_completion_requires_pass", "consumer_install_runs_semantic_validation", "agent_owns_install_test_repair"):
            self.assertFalse(policy[flag], flag)
        self.assertNotIn("local_install_preserves_user_global_agents", policy)

    def test_capability_counters_report_runs_and_assertions_separately(self):
        catalog = {
            "capabilities": [
                {"id": "GSR-001", "owner_skill": "test", "name": "one", "function": "one", "checks": ["a", "b"]},
                {"id": "GSR-002", "owner_skill": "test", "name": "two", "function": "two", "checks": ["b"]},
            ]
        }
        results = [
            {"check_id": "a", "status": "pass", "test_count": 3, "passed_count": 3},
            {"check_id": "b", "status": "pass", "test_count": 5, "passed_count": 5},
        ]
        summaries = GATE.capability_results(catalog, results)
        self.assertEqual((summaries[0]["test_runs"], summaries[0]["passed_runs"]), (2, 2))
        self.assertEqual((summaries[0]["test_count"], summaries[0]["passed_count"]), (8, 8))
        self.assertEqual(summaries[0]["status"], "pass")
        self.assertEqual((summaries[1]["test_runs"], summaries[1]["passed_runs"]), (1, 1))

    def test_capability_fails_when_any_mapped_check_fails(self):
        catalog = {"capabilities": [{"id": "GSR-001", "owner_skill": "test", "name": "one", "function": "one", "checks": ["a"]}]}
        summary = GATE.capability_results(catalog, [{"check_id": "a", "status": "fail", "test_count": 4, "passed_count": 3}])[0]
        self.assertEqual(summary["status"], "fail")
        self.assertEqual((summary["test_count"], summary["passed_count"]), (4, 3))

    def test_zero_test_command_is_a_failure_even_with_exit_zero(self):
        completed = subprocess.CompletedProcess(["test"], 0, stdout="Ran 0 tests\nOK\n", stderr="")
        native_run = subprocess.run

        def execute(command, **kwargs):
            return completed if command == ["test"] else native_run(command, **kwargs)

        with mock.patch.object(GATE, "verify_cache_git"), mock.patch.object(GATE.subprocess, "run", side_effect=execute):
            result = GATE.command_result("zero", "source", ["test"], PROJECT_ROOT, 1, {})
        self.assertEqual(result["status"], "fail")
        self.assertEqual((result["test_count"], result["passed_count"]), (0, 0))

    def test_attestation_rejects_a_stale_watched_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            watched = root / "code-skill" / "SKILL.md"
            watched.parent.mkdir(parents=True)
            watched.write_text("before", encoding="utf-8")
            attestation = root / "management-skill" / "assets" / "attestation.json"
            attestation.parent.mkdir(parents=True)
            attestation.write_text(json.dumps({
                "schema_version": 1, "check_id": "sample", "status": "pass", "trial_count": 3, "passed_trials": 3,
                "watched_files": {"code-skill/SKILL.md": GATE.attestation_watched_file_sha256(watched)},
            }), encoding="utf-8")
            check = {"id": "sample", "kind": "attestation", "path": "management-skill/assets/attestation.json", "watched_files": ["code-skill/SKILL.md"]}
            self.assertEqual(GATE.attestation_result(check, root)["status"], "pass")
            watched.write_text("after", encoding="utf-8")
            result = GATE.attestation_result(check, root)
            self.assertEqual(result["status"], "fail")
            self.assertIn("stale watched file", result["errors"][0])

    def test_attestation_normalizes_watched_text_but_not_bound_evidence(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            watched = root / "code-skill" / "SKILL.md"
            evidence = root / "Cache" / "remote-test" / "evidence.json"
            attestation = root / "management-skill" / "assets" / "attestation.json"
            for path in (watched, evidence, attestation):
                path.parent.mkdir(parents=True)
            watched.write_bytes(b"line one\nline two\n")
            evidence.write_bytes(b'{"line":"one"}\n')
            payload = {"schema_version": 1, "check_id": "sample", "status": "pass", "trial_count": 1, "passed_trials": 1, "evidence_sha256": GATE.sha256_file(evidence), "watched_files": {"code-skill/SKILL.md": GATE.attestation_watched_file_sha256(watched)}}
            attestation.write_text(json.dumps(payload), encoding="utf-8")
            check = {"id": "sample", "kind": "attestation", "path": "management-skill/assets/attestation.json", "evidence": "Cache/remote-test/evidence.json", "bind_evidence": True, "watched_files": ["code-skill/SKILL.md"]}
            watched.write_bytes(b"line one\r\nline two\r\n")
            self.assertEqual(GATE.attestation_result(check, root)["status"], "pass")
            evidence.write_bytes(b'{"line":"one"}\r\n')
            result = GATE.attestation_result(check, root)
            self.assertEqual(result["status"], "fail")
            self.assertIn("attestation evidence digest is stale", result["errors"])

    def test_deployment_parity_compares_the_shipped_payload_only(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "source"
            deployed = Path(temp_dir) / "deployed"
            source_skill = root / "plugin" / "skills" / "code-skill"
            deployed_skill = deployed / "skills" / "code-skill"
            for directory in (source_skill / "tests", deployed_skill, root / "plugin" / ".claude-plugin", deployed / ".claude-plugin"):
                directory.mkdir(parents=True)
            for plugin in (root / "plugin", deployed):
                (plugin / ".claude-plugin" / "plugin.json").write_text('{"name": "pack", "version": "1.0.0"}\n', encoding="utf-8")
            (source_skill / "SKILL.md").write_bytes(b"line one\nline two\n")
            (deployed_skill / "SKILL.md").write_bytes(b"line one\r\nline two\r\n")
            (source_skill / "tests" / "test_only_in_source.py").write_text("pass\n", encoding="utf-8")
            (deployed / GATE.INSTALL_MARKER).write_text("{}\n", encoding="utf-8")
            (source_skill / "fixture.bin").write_bytes(b"same\n")
            (deployed_skill / "fixture.bin").write_bytes(b"same\n")
            result = GATE.deployment_parity_result("deployment-parity", root, deployed, ["code-skill"])
            self.assertEqual((result["status"], result["test_count"]), ("pass", 2), result)
            (deployed_skill / "fixture.bin").write_bytes(b"same\r\n")
            (deployed / ".claude-plugin" / "plugin.json").write_text('{"name": "pack", "version": "1.0.1"}\n', encoding="utf-8")
            result = GATE.deployment_parity_result("deployment-parity", root, deployed, ["code-skill"])
            self.assertEqual(result["status"], "fail")
            self.assertEqual(result["differences"], ["code-skill", ".claude-plugin"])

    def test_plugin_manifest_check_validates_source_and_installed_versions(self):
        catalog = GATE.load_catalog(PROJECT_ROOT)
        source = GATE.plugin_manifest_result("plugin-manifest", "source", PROJECT_ROOT, PROJECT_ROOT / "plugin", catalog["managed_skills"])
        self.assertEqual(source["status"], "pass", source)
        with tempfile.TemporaryDirectory() as temp_dir:
            deployed = Path(temp_dir) / "pack"
            install_like_the_pack_installer(PROJECT_ROOT / "plugin", deployed)
            installed = GATE.plugin_manifest_result("plugin-manifest", "deployed", PROJECT_ROOT, deployed, catalog["managed_skills"])
            self.assertEqual(installed["status"], "pass", installed)
            manifest = json.loads((deployed / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
            manifest["version"] = "0.0.1"
            (deployed / ".claude-plugin/plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
            skill = deployed / "skills" / catalog["managed_skills"][0] / "SKILL.md"
            skill.write_text(skill.read_text(encoding="utf-8").replace(f"name: {catalog['managed_skills'][0]}", "name: renamed", 1), encoding="utf-8")
            stale = GATE.plugin_manifest_result("plugin-manifest", "deployed", PROJECT_ROOT, deployed, catalog["managed_skills"])
            self.assertEqual(stale["status"], "fail")
            self.assertTrue(any("differs from source" in error for error in stale["errors"]), stale["errors"])
            self.assertTrue(any("frontmatter name" in error for error in stale["errors"]), stale["errors"])

    def test_candidate_layouts_mirror_the_repository_and_overlay_tests_on_the_installation(self):
        catalog = GATE.load_catalog(PROJECT_ROOT)
        with tempfile.TemporaryDirectory() as temp_dir:
            deployed = Path(temp_dir) / "claude-home" / "skills" / "pack"
            install_like_the_pack_installer(PROJECT_ROOT / "plugin", deployed)
            private = deployed / "skills" / "task-analyze-skill" / "local" / "events.jsonl"
            private.parent.mkdir(parents=True)
            private.write_text("private", encoding="utf-8")
            with mock.patch.dict(os.environ):
                os.environ.pop("QIN_PROJECT_CACHE_ROOT", None)
                with GATE.candidate_layouts(PROJECT_ROOT, deployed, catalog["managed_skills"]) as roots:
                    workspace = roots["source"].parent
                    self.assertEqual((roots["source"].name, roots["deployed"].name), ("s", "d"))
                    self.assertTrue(workspace.is_relative_to(PROJECT_ROOT / "Cache"))
                    for root in roots.values():
                        self.assertEqual((root / ".gitignore").read_bytes(), (PROJECT_ROOT / ".gitignore").read_bytes())
                        GATE.verify_cache_git(root, root / "Cache" / "temp-candidate-check")
                        for skill in catalog["managed_skills"]:
                            self.assertTrue((root / "plugin" / "skills" / skill / "SKILL.md").is_file(), skill)
                            source_tests = SKILLS_ROOT / skill / "tests"
                            self.assertEqual((root / "plugin" / "skills" / skill / "tests").is_dir(), source_tests.is_dir(), skill)
                        self.assertFalse((root / "plugin" / GATE.INSTALL_MARKER).exists())
                        self.assertFalse((root / "Cache").exists())
                    for relative in GATE.SOURCE_ONLY_INPUTS:
                        self.assertEqual((roots["source"] / relative).exists(), (PROJECT_ROOT / relative).exists(), relative)
                        self.assertFalse((roots["deployed"] / relative).exists(), relative)
                    self.assertFalse((roots["deployed"] / "plugin" / "skills" / "task-analyze-skill" / "local").exists())
                    self.assertFalse((roots["source"] / ".git").exists())
                self.assertFalse(workspace.exists())

    def test_publication_candidates_use_shallow_owned_layout_on_windows(self):
        previous_fixture = os.environ.get("QIN_SKILL_GATE_FIXTURE_ROOT")
        with GATE.task_artifact_scope(PROJECT_ROOT, "shallow-release-layout-test") as run:
            source = run / "publication" / "s"
            deployed = run / "publication" / "i"
            source.mkdir(parents=True)
            (source / ".gitignore").write_bytes((PROJECT_ROOT / ".gitignore").read_bytes())
            deployed.mkdir()
            with GATE.candidate_layouts(source, deployed, [], layout_run_root=run, layout_owner_project=PROJECT_ROOT) as roots:
                if os.name == "nt":
                    self.assertEqual(os.environ.get("QIN_SKILL_GATE_FIXTURE_ROOT"), str(run))
                for root in roots.values():
                    self.assertTrue(root.is_relative_to(run))
                    self.assertEqual(root.parents[1], run)
                    GATE.verify_cache_git(root, root / "Cache" / "temp-check")
            self.assertFalse(any(child.name.startswith("c-") for child in run.iterdir()))
        self.assertEqual(os.environ.get("QIN_SKILL_GATE_FIXTURE_ROOT"), previous_fixture)

    @unittest.skipUnless((PROJECT_ROOT / GATE.PROJECT_TESTING_SKILL_RELATIVE_PATH / "SKILL.md").is_file(), "project testing Skill is source-only")
    def test_source_candidate_runs_the_project_testing_skill_and_detects_a_missing_registry(self):
        catalog = GATE.load_catalog(PROJECT_ROOT)
        check = next(item for item in catalog["checks"] if item["id"] == "project-testing-units")
        direct = subprocess.run([sys.executable, "-B", *check["command"][1:]], cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=120, check=False,
                                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, **GATE.hidden_process_options())
        with mock.patch.dict(os.environ):
            os.environ.pop("QIN_PROJECT_CACHE_ROOT", None)
            with GATE.candidate_layouts(PROJECT_ROOT, PROJECT_ROOT / "plugin", catalog["managed_skills"]) as roots:
                candidate = GATE.run_check(check, "source", PROJECT_ROOT, PROJECT_ROOT / "plugin", roots, catalog["managed_skills"])
                self.assertEqual(candidate["status"] == "pass", direct.returncode == 0, candidate)
                registry = roots["source"] / GATE.PROJECT_TESTING_SKILL_RELATIVE_PATH / "references" / "test-registry.json"
                registry.unlink()
                invalid = GATE.run_check(check, "source", PROJECT_ROOT, PROJECT_ROOT / "plugin", roots, catalog["managed_skills"])
                self.assertEqual(invalid["status"], "fail", invalid)
        self.assertTrue((PROJECT_ROOT / GATE.PROJECT_TESTING_SKILL_RELATIVE_PATH / "references" / "test-registry.json").is_file())

    def test_command_tempfile_stays_in_project_cache_and_cleans_on_timeout(self):
        task_cache = GATE.resolve_task_artifact_root(PROJECT_ROOT, "testing-skill")
        task_cache.mkdir(parents=True, exist_ok=True)
        self.addCleanup(task_cache.rmdir)
        with tempfile.TemporaryDirectory(prefix="gate-check-", dir=task_cache) as project_dir:
            project_root = Path(project_dir)
            code = "import os,tempfile; from pathlib import Path; p=Path(tempfile.gettempdir()); assert all(Path(os.environ[k]) == p for k in ('TMP','TEMP','TMPDIR')); assert Path(os.environ['QIN_PROJECT_CACHE_ROOT']) == p.parent; assert 'YOFA_TASK_ARTIFACT_ROOT' not in os.environ; assert p.is_relative_to(Path.cwd() / 'Cache'); print('Ran 1 test')"
            cleanup = sys.modules["task_cache_cleanup"]
            with mock.patch.object(cleanup, "checkpoint", wraps=cleanup.checkpoint) as checkpoint:
                with mock.patch.object(GATE.subprocess, "run", wraps=GATE.subprocess.run) as runner:
                    result = GATE.command_result("cache", "source", [sys.executable, "-B", "-c", code], project_root, 10, {})
            self.assertEqual(checkpoint.call_args.kwargs["budget_seconds"], 60)
            self.assertTrue(checkpoint.call_args.kwargs["requested_only"])
            self.assertEqual(result["status"], "pass", result)
            command_call = next(call for call in runner.call_args_list if call.kwargs.get("env", {}).get("QIN_PROJECT_CACHE_ROOT"))
            completed_cache = Path(command_call.kwargs["env"]["QIN_PROJECT_CACHE_ROOT"])
            self.assertFalse(completed_cache.exists())
            self.assertTrue(completed_cache.parent.is_dir())
            observed = []
            original_run = subprocess.run

            def timeout(*args, **kwargs):
                if "env" not in kwargs:
                    return original_run(*args, **kwargs)
                observed.append(Path(kwargs["env"]["QIN_PROJECT_CACHE_ROOT"]))
                self.assertTrue(observed[-1].is_dir())
                self.assertTrue(observed[-1].is_relative_to(project_root / "Cache"))
                raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

            with mock.patch.object(GATE.subprocess, "run", side_effect=timeout):
                with self.assertRaises(subprocess.TimeoutExpired):
                    GATE.command_result("timeout", "source", ["test"], project_root, 1, {})
            self.assertFalse(observed[0].exists())
            self.assertTrue(observed[0].parent.is_dir())

    def test_candidate_cache_override_rejects_foreign_locations_before_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            client_storage = Path(temp_dir) / ".claude" / "scratch"
            for cache_root in (SKILLS_ROOT / "management-skill", client_storage, PROJECT_ROOT / "Cache" / "remote-test", Path("%SystemDrive%/tmp")):
                with self.subTest(cache_root=cache_root):
                    with mock.patch.dict(os.environ, {"QIN_PROJECT_CACHE_ROOT": str(cache_root)}):
                        with mock.patch.object(Path, "mkdir", side_effect=AssertionError("invalid cache must fail before writing")):
                            with self.assertRaises(ValueError):
                                with GATE.candidate_layouts(PROJECT_ROOT, PROJECT_ROOT / "plugin", []):
                                    self.fail("invalid cache was accepted")

    def test_runner_uses_argument_arrays_without_shell_execution(self):
        text = MODULE_PATH.read_text(encoding="utf-8")
        self.assertNotIn("shell=True", text)
        self.assertIn("sys.executable", text)
        self.assertIn("subprocess.run(command", text)


if __name__ == "__main__":
    unittest.main()
