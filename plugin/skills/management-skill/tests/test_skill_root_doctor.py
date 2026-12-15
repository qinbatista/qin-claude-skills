import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(SKILL_ROOT / "tests"))
from test_project_cache_artifact_policy import ProjectCacheTestCase


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, SKILL_ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DOCTOR = load("skill_root_doctor_under_test", "scripts/skill_root_doctor.py")
STATUS = load("skill_pack_status_under_test", "scripts/skill_pack_status.py")


def snapshot(root):
    result = {}
    for directory, subdirectories, names in os.walk(root):
        for name in sorted(subdirectories + names):
            path = Path(directory) / name
            if path.is_symlink():
                result[str(path.relative_to(root))] = "link:" + os.readlink(path)
            elif path.is_file():
                result[str(path.relative_to(root))] = path.read_bytes()
    return result


class SkillRootDoctorTests(ProjectCacheTestCase):
    fixture_task_name = "skill-root-doctor-tests"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="doctor-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name) / "claude-home"
        self.root = self.home / "skills"
        self.root.mkdir(parents=True)
        environment = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    def skill(self, directory, name=None, body="Do the thing.\n"):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "SKILL.md").write_text(f"---\nname: {name or directory.name}\ndescription: test Skill\n---\n{body}", encoding="utf-8")
        return directory

    def plugin(self, directory, name, skills=()):
        (directory / ".claude-plugin").mkdir(parents=True)
        (directory / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": name, "version": "1.0.0"}), encoding="utf-8")
        for skill in skills:
            self.skill(directory / "skills" / skill)
        return directory

    def run_cli(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = DOCTOR.main(list(arguments))
        return code, json.loads(output.getvalue())

    def kinds(self, report):
        return sorted(finding["kind"] for finding in report["findings"])

    def test_clean_root_is_reported_without_changes(self):
        self.skill(self.root / "notes")
        self.plugin(self.root / "pack", "pack", ["alpha", "beta"])
        before = snapshot(self.root)
        code, report = self.run_cli()
        self.assertEqual((code, report["status"], report["findings"]), (0, "clean", []))
        self.assertEqual(report["skills_root"], str(self.root))
        self.assertEqual(snapshot(self.root), before)

    def test_missing_root_is_not_an_error(self):
        code, report = self.run_cli("--skills-root", str(self.home / "absent"))
        self.assertEqual((code, report["status"]), (0, "missing"))

    def test_audit_finds_every_problem_class_and_is_read_only(self):
        self.plugin(self.root / "pack", "pack", ["alpha", "beta"])
        self.plugin(self.root / "pack-old", "pack", ["alpha"])
        self.skill(self.root / "alpha")
        (self.root / "alpha" / "SKILL.md").write_bytes((self.root / "pack" / "skills" / "alpha" / "SKILL.md").read_bytes())
        self.skill(self.root / "beta", body="A different beta.\n")
        self.skill(self.root / "grouped" / "gamma")
        self.skill(self.root / "pack" / "delta")
        (self.root / "gone").symlink_to(self.home / "missing-skill")
        (self.root / "pack" / "skills" / "lost").symlink_to(self.home / "missing-plugin-skill")
        (self.root / "broken-manifest" / ".claude-plugin").mkdir(parents=True)
        (self.root / "broken-manifest" / ".claude-plugin" / "plugin.json").write_text("{", encoding="utf-8")
        (self.home / "plugins").mkdir()
        (self.home / "plugins" / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {"pack@market": []}}), encoding="utf-8")
        self.skill(self.root / "notes" / "tests" / "fixture")
        before = snapshot(self.root)

        code, report = self.run_cli()

        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "findings")
        self.assertEqual(self.kinds(report), ["broken_symlink", "broken_symlink", "duplicate_skill_name", "duplicate_skill_name",
                                              "invalid_plugin_manifest", "shadowed_plugin", "undiscoverable_skill", "undiscoverable_skill"])
        duplicates = {finding["name"]: finding for finding in report["findings"] if finding["kind"] == "duplicate_skill_name"}
        alpha = {provider["path"]: provider.get("repair") for provider in duplicates["alpha"]["providers"]}
        self.assertEqual(alpha[str(self.root / "alpha")], "retire_identical_duplicate")
        self.assertIsNone(alpha[str(self.root / "pack" / "skills" / "alpha")])
        self.assertTrue(duplicates["beta"]["needs_review"])
        self.assertIsNone(duplicates["beta"]["repair"])
        shadowed = next(finding for finding in report["findings"] if finding["kind"] == "shadowed_plugin")
        self.assertEqual([item["path"] for item in shadowed["directories"]], [str(self.root / "pack"), str(self.root / "pack-old")])
        self.assertEqual(shadowed["marketplace_plugins"], ["pack@market"])
        stray = sorted(finding["path"] for finding in report["findings"] if finding["kind"] == "undiscoverable_skill")
        self.assertEqual(stray, [str(self.root / "grouped" / "gamma" / "SKILL.md"), str(self.root / "pack" / "delta" / "SKILL.md")])
        self.assertEqual(snapshot(self.root), before)
        self.assertFalse((self.home / "qin-skill-packs").exists())

    def test_apply_backs_up_only_deterministic_repairs_and_is_idempotent(self):
        self.plugin(self.root / "pack", "pack", ["alpha", "beta"])
        (self.root / "alpha").mkdir()
        (self.root / "alpha" / "SKILL.md").write_bytes((self.root / "pack" / "skills" / "alpha" / "SKILL.md").read_bytes())
        self.skill(self.root / "beta", body="A different beta.\n")
        (self.root / "gone").symlink_to(self.home / "missing-skill")
        original_alpha = snapshot(self.root / "alpha")

        code, report = self.run_cli("--apply")

        self.assertEqual((code, report["status"]), (1, "needs_review"))
        backup = Path(report["backup"])
        self.assertEqual(backup.parent, self.home / "qin-skill-packs" / "doctor-backups")
        self.assertEqual(sorted(item["status"] for item in report["applied"]), ["moved", "moved"])
        self.assertFalse(os.path.lexists(self.root / "gone"))
        self.assertEqual(os.readlink(backup / "gone"), str(self.home / "missing-skill"))
        self.assertFalse((self.root / "alpha").exists())
        self.assertEqual(snapshot(backup / "alpha"), original_alpha)
        self.assertTrue((self.root / "beta" / "SKILL.md").is_file())
        self.assertTrue((self.root / "pack" / "skills" / "alpha" / "SKILL.md").is_file())
        manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual({item["path"] for item in manifest["applied"]}, {str(self.root / "gone"), str(self.root / "alpha")})
        self.assertEqual(self.kinds(report), ["duplicate_skill_name"])

        before = snapshot(self.root)
        code, again = self.run_cli("--apply")
        self.assertEqual((code, again["status"], again["backup"], again["applied"]), (1, "needs_review", None, []))
        self.assertEqual(snapshot(self.root), before)

    def test_apply_reports_repaired_when_nothing_needs_review(self):
        self.plugin(self.root / "pack", "pack", ["alpha"])
        (self.root / "gone").symlink_to(self.home / "missing-skill")
        code, report = self.run_cli("--apply")
        self.assertEqual((code, report["status"], report["findings"]), (0, "repaired", []))

    def test_backup_inside_the_skill_root_is_refused_before_moving(self):
        (self.root / "gone").symlink_to(self.home / "missing-skill")
        code, report = self.run_cli("--apply", "--backup-root", str(self.root / "backups"))
        self.assertEqual((code, report["status"]), (2, "refused"))
        self.assertTrue(os.path.lexists(self.root / "gone"))
        self.assertFalse((self.root / "backups").exists())

    def test_project_skill_root_is_inspected_without_marketplace_state(self):
        project = self.home.parent / "project" / ".claude" / "skills"
        self.skill(project / "testing-skill")
        self.skill(project / "group" / "nested")
        code, report = self.run_cli("--skills-root", str(project))
        self.assertEqual(code, 1)
        self.assertEqual(self.kinds(report), ["undiscoverable_skill"])

    def test_default_root_follows_claude_config_dir(self):
        self.assertEqual(DOCTOR.claude_home(), self.home)
        self.assertEqual(DOCTOR.default_backup_root(), self.home / "qin-skill-packs" / "doctor-backups")
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""}), mock.patch.object(Path, "home", return_value=self.home.parent):
            self.assertEqual(DOCTOR.claude_home(), self.home.parent / ".claude")


class SkillPackStatusTests(ProjectCacheTestCase):
    fixture_task_name = "skill-pack-status-tests"

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="pack-status-")
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.home = base / "claude-home"
        self.source = base / "source"
        plugin = self.source / "plugin"
        (plugin / ".claude-plugin").mkdir(parents=True)
        (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "pack", "version": "1.2.0"}), encoding="utf-8")
        (plugin / "skills" / "alpha").mkdir(parents=True)
        (plugin / "skills" / "alpha" / "SKILL.md").write_text("---\nname: alpha\n---\nBody.\n", encoding="utf-8")
        (plugin / "skills" / "alpha" / "tests").mkdir()
        (plugin / "skills" / "alpha" / "tests" / "test_alpha.py").write_text("excluded from the payload\n", encoding="utf-8")
        self.target = self.home / "skills" / "pack"
        (self.target / ".claude-plugin").mkdir(parents=True)
        (self.target / ".claude-plugin" / "plugin.json").write_bytes((plugin / ".claude-plugin" / "plugin.json").read_bytes())
        (self.target / "skills" / "alpha").mkdir(parents=True)
        (self.target / "skills" / "alpha" / "SKILL.md").write_bytes((plugin / "skills" / "alpha" / "SKILL.md").read_bytes())
        marker = {"name": "pack", "version": "1.2.0", "source": str(self.source), "digest": STATUS.tree_digest(self.target), "installed_at": "20261214T000000"}
        (self.target / STATUS.MARKER).write_text(json.dumps(marker), encoding="utf-8")

    def test_installed_pack_matches_source_and_reports_drift_after_edits(self):
        result = STATUS.status(self.home)
        pack = result["packs"][0]
        self.assertEqual((pack["name"], pack["installed_version"], pack["source_version"]), ("pack", "1.2.0", "1.2.0"))
        self.assertEqual((pack["installed_matches_source"], pack["modified_since_install"], pack["receipt"]), (True, False, False))
        self.assertEqual(result["skill_root"]["status"], "clean")
        (self.target / "skills" / "alpha" / "SKILL.md").write_text("---\nname: alpha\n---\nEdited in place.\n", encoding="utf-8")
        pack = STATUS.status(self.home)["packs"][0]
        self.assertEqual((pack["installed_matches_source"], pack["modified_since_install"]), (False, True))

    def test_missing_source_and_duplicates_are_reported(self):
        (self.home / "skills" / "alpha").mkdir()
        (self.home / "skills" / "alpha" / "SKILL.md").write_bytes((self.target / "skills" / "alpha" / "SKILL.md").read_bytes())
        marker = json.loads((self.target / STATUS.MARKER).read_text(encoding="utf-8"))
        marker["source"] = str(self.source.parent / "moved-away")
        (self.target / STATUS.MARKER).write_text(json.dumps(marker), encoding="utf-8")
        result = STATUS.status(self.home)
        self.assertEqual((result["packs"][0]["source_available"], result["packs"][0]["installed_matches_source"]), (False, None))
        self.assertEqual([finding["kind"] for finding in result["skill_root"]["findings"]], ["duplicate_skill_name"])

    @unittest.skipUnless((REPOSITORY / "tools" / "packlib.py").is_file(), "the pack installer is not beside this source")
    def test_digest_matches_the_pack_installer(self):
        spec = importlib.util.spec_from_file_location("qin_packlib_under_test", REPOSITORY / "tools" / "packlib.py")
        packlib = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(packlib)
        self.assertEqual(packlib.MARKER, STATUS.MARKER)
        self.assertEqual(packlib.EXCLUDED_DIRS, STATUS.EXCLUDED_DIRS)
        self.assertEqual(tuple(packlib.EXCLUDED_FILES), STATUS.EXCLUDED_FILES)
        self.assertEqual(packlib.tree_digest(self.source / "plugin"), STATUS.tree_digest(self.source / "plugin"))


if __name__ == "__main__":
    unittest.main()
