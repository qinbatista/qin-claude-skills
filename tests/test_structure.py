import json
import re
import unittest

from support import PLUGIN, REPO, SKILLS, frontmatter, manifest, skill_dirs

MAX_LISTING_CHARS = 1536  # description + when_to_use are truncated beyond this in the Skill listing
MAX_BODY_LINES = 500


class StructureTests(unittest.TestCase):
    def test_manifest_and_changelog_agree(self):
        data = manifest()
        self.assertRegex(data["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(data["name"], REPO.name, "plugin name must match the repository name")
        top = re.search(r"^## \[?(\d+\.\d+\.\d+)\]?", (REPO / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
        self.assertIsNotNone(top, "CHANGELOG.md needs a '## <version>' entry")
        self.assertEqual(top.group(1), data["version"], "top CHANGELOG entry must match plugin.json version")

    def test_version_equals_the_aligned_codex_version(self):
        pin = json.loads((REPO / "tools" / "codex-upstream.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest()["version"], pin["version"])
        self.assertRegex(pin["commit"], r"^[0-9a-f]{40}$")
        for path in [*pin["counterparts"].values(), *pin["renamed"].values()]:
            self.assertTrue((REPO / path).is_file(), path)

    def test_every_skill_has_valid_frontmatter(self):
        names = []
        for directory in skill_dirs():
            fields, body = frontmatter(directory / "SKILL.md")
            names.append(fields.get("name"))
            self.assertEqual(fields.get("name"), directory.name)
            self.assertRegex(fields["name"], r"^[a-z0-9-]{1,64}$")
            description = fields.get("description", "")
            self.assertGreater(len(description), 40, directory.name)
            self.assertLessEqual(len(description) + len(fields.get("when_to_use", "")), MAX_LISTING_CHARS, directory.name)
            self.assertLessEqual(len(body.splitlines()), MAX_BODY_LINES, directory.name)
        self.assertEqual(len(names), len(set(names)))

    def test_only_skill_directories_under_skills(self):
        for entry in SKILLS.iterdir():
            if entry.name.startswith("."):
                continue
            self.assertTrue((entry / "SKILL.md").is_file(), f"{entry} is not a Skill directory")

    def test_hooks_and_agents_are_well_formed(self):
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for event, groups in hooks["hooks"].items():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertEqual(hook["type"], "command")
                    self.assertIn("${CLAUDE_PLUGIN_ROOT}", hook["command"])
                    if not hook.get("async"):
                        self.assertLessEqual(hook.get("timeout", 60), 30, "session hooks must stay fast")
        for agent in sorted((PLUGIN / "agents").glob("*.md")):
            fields, body = frontmatter(agent)
            self.assertEqual(fields.get("name"), agent.stem)
            self.assertTrue(fields.get("description"))
            self.assertTrue(body.strip())

    def test_marketplace_points_at_plugin(self):
        data = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(data["plugins"][0]["name"], manifest()["name"])
        self.assertTrue((REPO / data["plugins"][0]["source"] / ".claude-plugin" / "plugin.json").is_file())


if __name__ == "__main__":
    unittest.main()
