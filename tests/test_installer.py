"""Install, update, rollback and uninstall against a throwaway CLAUDE_CONFIG_DIR."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import PLUGIN, manifest, skill_dirs

import packlib


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name) / "claude-home"
        self.env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.home), "CLAUDE_BIN": "/nonexistent"})
        self.env.start()
        self.no_cli = mock.patch.object(packlib, "find_claude", return_value=None)
        self.no_cli.start()
        self.name = manifest()["name"]
        self.target = self.home / "skills" / self.name

    def tearDown(self):
        self.no_cli.stop()
        self.env.stop()
        self.temp.cleanup()

    def test_install_update_rollback_uninstall(self):
        first = packlib.install()
        self.assertEqual(first["status"], "installed")
        self.assertTrue((self.target / ".claude-plugin" / "plugin.json").is_file())
        self.assertEqual(sorted(first["skills"]), [path.name for path in skill_dirs()])
        self.assertFalse(list(self.target.rglob("tests")), "tests must not be installed")
        self.assertFalse(list(self.target.rglob("__pycache__")))
        self.assertTrue(packlib.status()["installed_matches_source"])
        receipt = json.loads((self.home / "qin-skill-packs" / f"{self.name}.json").read_text())
        self.assertEqual(receipt["version"], manifest()["version"])

        (self.target / "skills" / "local-edit.txt").write_text("drift", encoding="utf-8")
        self.assertTrue(packlib.status()["installed_modified_since_install"])
        second = packlib.install()
        self.assertEqual(second["status"], "updated")
        self.assertFalse((self.target / "skills" / "local-edit.txt").exists())
        self.assertTrue(Path(second["backup"]).is_dir())

        restored = packlib.rollback()
        self.assertEqual(restored["status"], "rolled_back")
        self.assertTrue((self.target / "skills" / "local-edit.txt").exists())

        removed = packlib.uninstall()
        self.assertEqual(removed["status"], "uninstalled")
        self.assertFalse(self.target.exists())
        self.assertTrue(Path(removed["backup"]).is_dir())
        packlib.uninstall(purge_backups=True)
        self.assertFalse((self.home / "qin-skill-packs").exists())
        self.assertTrue((self.home / "skills").is_dir(), "the shared skills directory itself stays")

    def test_local_cache_stays_in_place(self):
        packlib.install()
        checkout = self.target / "Cache" / "remote-checkout" / "data.txt"
        checkout.parent.mkdir(parents=True)
        checkout.write_text("user data", encoding="utf-8")
        for change in (packlib.install, packlib.rollback, packlib.uninstall, packlib.install):
            change()
            self.assertEqual(checkout.read_text(encoding="utf-8"), "user data", change.__name__)
        self.assertTrue(packlib.status()["installed_matches_source"])
        self.assertIsNone(json.loads((self.home / "qin-skill-packs" / f"{self.name}.json").read_text())["backup"])

    def test_refuses_unowned_target_and_duplicates(self):
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_text("---\nname: someone-else\n---\n", encoding="utf-8")
        with self.assertRaises(packlib.PackError):
            packlib.install()
        with self.assertRaises(packlib.PackError):
            packlib.uninstall()
        self.assertTrue((self.target / "SKILL.md").exists(), "unowned directory must be untouched")

        adopted = packlib.install(adopt=True)
        self.assertEqual(adopted["status"], "updated")
        self.assertTrue(Path(adopted["backup"], "SKILL.md").exists(), "adopted directory is backed up, not deleted")

        duplicate = self.home / "skills" / skill_dirs()[0].name
        duplicate.mkdir(parents=True)
        (duplicate / "SKILL.md").write_text("---\nname: dup\n---\n", encoding="utf-8")
        with self.assertRaises(packlib.PackError):
            packlib.install()
        self.assertEqual(packlib.install(force=True)["warnings"][0].split()[0], "standalone")

    def test_other_skills_are_preserved(self):
        other = self.home / "skills" / "someone-elses-skill"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("---\nname: someone-elses-skill\n---\n", encoding="utf-8")
        packlib.install()
        packlib.uninstall(purge_backups=True)
        self.assertTrue((other / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
