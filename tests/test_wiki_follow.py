"""The pack follows the shared qin-llm-wiki and never carries its own copy of it."""
import json
import unittest
from unittest import mock

from support import PLUGIN, REPO

import packlib

WIKI_REPOSITORY = "https://github.com/qinbatista/qin-llm-wiki"


class WikiFollowTests(unittest.TestCase):
    def test_pin_names_the_shared_repository_and_a_verified_version(self):
        pin = json.loads((REPO / "tools" / "qin-llm-wiki.json").read_text(encoding="utf-8"))
        self.assertEqual(pin["repository"], WIKI_REPOSITORY)
        self.assertRegex(pin["verified_version"], r"^\d+\.\d+\.\d+$")
        self.assertRegex(pin["verified_commit"], r"^[0-9a-f]{7,40}$")

    def test_status_reports_verified_changed_and_missing_installs(self):
        verified = json.loads(packlib.WIKI_PIN.read_text(encoding="utf-8"))["verified_version"]
        cases = {verified: "verified", "99.0.0": "changed"}
        for installed, expected in cases.items():
            with mock.patch("importlib.metadata.version", return_value=installed):
                self.assertEqual(packlib.wiki_status()["state"], expected)
        with mock.patch("importlib.metadata.version", side_effect=Exception("missing")):
            state = packlib.wiki_status()
        self.assertEqual((state["state"], state["installed_version"]), ("not_installed", None))

    def test_payload_has_no_copy_of_the_wiki_generator_or_vault_runtime(self):
        shipped = [str(path).replace("\\", "/") for path in packlib.payload_files(PLUGIN)]
        copies = [path for path in shipped
                  if path.endswith("ai_memory.py") or "/qin_llm_wiki/" in f"/{path}"]
        self.assertEqual(copies, [])

    def test_upgrade_docs_explain_following_the_wiki(self):
        upgrade = (REPO / "docs" / "UPGRADE.md").read_text(encoding="utf-8")
        shipped = (PLUGIN / "skills" / "management-skill" / "references" / "claude-skills-upgrade.md").read_text(encoding="utf-8")
        for text in (upgrade, shipped):
            self.assertIn(WIKI_REPOSITORY, text)
            self.assertIn("no Claude edition", text)


if __name__ == "__main__":
    unittest.main()
