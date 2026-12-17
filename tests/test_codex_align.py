"""Daily Codex alignment against a throwaway Codex repository, pack checkout and CLAUDE_CONFIG_DIR."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import PLUGIN, REPO

PACK = "qin-claude-skills"
SKILL = "demo-skill/SKILL.md"
GUIDE = "demo-skill/references/guide.md"
REGISTRY = ".agents/skills/testing-skill/references/test-registry.json"
LINES = "".join(f"Rule {number}.\n" for number in range(1, 13))


def git(root, *arguments):
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-C", str(root), *arguments],
                          capture_output=True, text=True, check=True)
    return done.stdout.strip()


def write(root, files):
    for relative, content in files.items():
        path = root / relative
        if content is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


class CodexAlignTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name).resolve()
        self.home, self.codex, self.repo = base / "claude-home", base / "codex", base / PACK
        self.codex.mkdir()
        git(self.codex, "init", "--quiet", "--initial-branch=master")
        self.release("1.0.0", {SKILL: "# Demo\n\n" + LINES, GUIDE: "Guide.\n", REGISTRY: self.registry("old")})
        pin = {"repository": str(self.codex), "branch": "master", "manifest": "plugins/demo/plugin.json",
               "commit": git(self.codex, "rev-parse", "HEAD"), "version": "1.0.0", "renamed": {},
               "codex_only": ["*/agents/openai.yaml"], "counterparts": {"demo-skill/scripts/install.py": "tools/packlib.py"}}
        self.repo.mkdir()
        write(self.repo, {
            "tools/codex-upstream.json": json.dumps(pin), ".gitignore": "__pycache__/\n",
            # Like the real suites, this refuses to run inside the Claude home.
            "tools/verify.py": "import os, sys\nfrom pathlib import Path\n"
                               "inside = Path(os.environ['CLAUDE_CONFIG_DIR']) in Path.cwd().parents\n"
                               "sys.exit('FAIL broken' if inside or 'BROKEN' in Path('plugin/skills/demo-skill/SKILL.md').read_text() else 0)\n",
            "plugin/.claude-plugin/plugin.json": json.dumps({"name": PACK, "version": "0.9.0"}),
            "plugin/skills/" + SKILL: "# Demo\n\nClaude only.\n" + LINES, "plugin/skills/" + GUIDE: "Guide.\n",
            ".claude/skills/testing-skill/references/test-registry.json": self.registry("old", prefix="plugin/skills/"),
            "CHANGELOG.md": "# Changelog\n\n## 0.9.0 - 2026-01-01\n\nFirst.\n"})
        for name in ("codex_align.py", "packlib.py", "install.py"):
            shutil.copy2(REPO / "tools" / name, self.repo / "tools" / name)
        git(self.repo, "init", "--quiet", "--initial-branch=main")
        git(self.repo, "config", "user.name", "t")
        git(self.repo, "config", "user.email", "t@example.invalid")
        self.commit_pack("First")
        self.environment = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.home), CLAUDE_BIN="/nonexistent")
        subprocess.run([sys.executable, "-B", str(self.repo / "tools" / "install.py")], env=self.environment, check=True, capture_output=True)

    def registry(self, goal, prefix=""):
        return json.dumps({"schema_version": 1, "tests": [{"path": prefix + "demo-skill/tests/test_demo.py", "goal": goal}]})

    def release(self, version, files):
        write(self.codex, {**files, "plugins/demo/plugin.json": json.dumps({"version": version})})
        git(self.codex, "add", "--all")
        git(self.codex, "commit", "--quiet", "-m", f"Release {version}")

    def commit_pack(self, message):
        git(self.repo, "add", "--all")
        git(self.repo, "commit", "--quiet", "-m", message)

    def tool(self, action, event=None):
        return subprocess.run([sys.executable, "-B", str(self.repo / "tools" / "codex_align.py"), action], env=self.environment,
                              input=json.dumps(event) if event else "", capture_output=True, text=True, timeout=60)

    def start_session(self):
        """Run the installed hook the way Claude Code does. Returns the context Claude receives."""
        done = subprocess.run([sys.executable, "-B", str(PLUGIN / "hooks" / "codex_align.py")], env=self.environment,
                              input=json.dumps({"source": "startup"}), capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout else ""

    def state(self):
        return json.loads((self.home / "qin-skill-packs" / "codex-align" / "state.json").read_text())

    def forget_today(self):
        path = self.home / "qin-skill-packs" / "codex-align" / "state.json"
        path.write_text(json.dumps({**self.state(), "day": "2026-01-01"}))

    def installed(self, relative):
        path = self.home / "skills" / PACK / relative
        return path.read_text(encoding="utf-8") if path.is_file() else None

    def version(self):
        return json.loads(self.installed(".claude-plugin/plugin.json"))["version"]

    def test_first_session_of_the_day_installs_the_codex_release(self):
        self.release("1.2.0", {SKILL: "# Demo\n\n" + LINES.replace("Rule 12.", "Rule 12, improved."), GUIDE: None,
                               "new-skill/SKILL.md": "Use $CODEX_HOME and ~/.agents/skills/qin-codex-skills/demo-skill.\n",
                               "demo-skill/agents/openai.yaml": "name: demo\n"})
        self.assertIn("1.2.0", self.start_session())
        self.assertEqual(self.version(), "1.2.0")
        skill = self.installed("skills/" + SKILL)
        self.assertIn("Claude only.", skill)
        self.assertIn("Rule 12, improved.", skill)
        self.assertIsNone(self.installed("skills/" + GUIDE))
        self.assertIsNone(self.installed("skills/demo-skill/agents/openai.yaml"))
        self.assertEqual(self.installed("skills/new-skill/SKILL.md"), "Use $CLAUDE_CONFIG_DIR and ~/.claude/skills/qin-claude-skills/skills/demo-skill.\n")
        self.assertRegex((self.repo / "CHANGELOG.md").read_text(), r"\A# Changelog\n\n## 1\.2\.0 - .*\n\nAligned with .*\n\n- Release 1\.2\.0 .*\n\n## 0\.9\.0")
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")
        self.assertEqual(git(self.repo, "branch", "--format=%(refname:short)"), "main")

        self.release("1.3.0", {"new-skill/SKILL.md": "Later.\n"})
        self.assertEqual(self.start_session(), "")
        self.assertEqual(self.version(), "1.2.0", "one check per day")
        self.forget_today()
        self.assertIn("1.3.0", self.start_session())
        self.assertEqual(self.version(), "1.3.0")
        self.forget_today()
        self.assertEqual(self.start_session(), "", "silent when already aligned")

    def test_conflicts_are_handed_to_claude_and_finished(self):
        write(self.repo, {"plugin/skills/" + SKILL: "# Demo\n\n" + LINES.replace("Rule 5.", "Claude rule 5.")})
        self.commit_pack("Reword")
        before = git(self.repo, "rev-parse", "HEAD")
        self.release("1.1.0", {SKILL: "# Demo\n\n" + LINES.replace("Rule 5.", "Better rule 5."), "demo-skill/scripts/install.py": "pass\n"})
        message = self.start_session()
        brief = Path(self.state()["brief"])
        self.assertIn(str(brief), message)
        self.assertIn("tools/packlib.py", brief.read_text())
        self.assertEqual((git(self.repo, "rev-parse", "HEAD"), self.version()), (before, "0.9.0"), "nothing changes before the port is done")
        self.assertEqual(self.start_session(), "", "one session owns the port")

        refused = self.tool("finish")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("conflict markers", refused.stdout)
        ported = self.repo.parent / ".codex-align" / PACK / "plugin" / "skills" / SKILL
        ported.write_text("# Demo\n\n" + LINES.replace("Rule 5.", "Better Claude rule 5."), encoding="utf-8")
        done = self.tool("finish")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.version(), "1.1.0")
        self.assertIn("Better Claude rule 5.", self.installed("skills/" + SKILL))
        self.assertFalse((self.repo.parent / ".codex-align").exists())

    def test_failed_verification_keeps_the_installed_version(self):
        self.release("1.1.0", {SKILL: "# Demo\n\n" + LINES + "BROKEN\n"})
        self.assertIn("PORT.md", self.start_session())
        self.assertIn("FAIL broken", Path(self.state()["brief"]).read_text())
        self.assertEqual(self.version(), "0.9.0")
        self.assertEqual(self.tool("finish").returncode, 1)
        self.assertEqual(self.version(), "0.9.0")

    def test_offline_and_dirty_checkouts_retry_in_the_next_session(self):
        self.release("1.1.0", {GUIDE: "Better guide.\n"})
        away = self.codex.with_name("away")
        self.codex.rename(away)
        self.assertIn("did not finish", self.start_session())
        self.assertEqual(self.start_session(), "", "the same problem is reported once")
        away.rename(self.codex)
        (self.repo / "draft.md").write_text("work in progress", encoding="utf-8")
        self.assertIn("not a clean main checkout", self.start_session())
        (self.repo / "draft.md").unlink()
        self.assertIn("1.1.0", self.start_session())
        self.assertEqual(self.installed("skills/" + GUIDE), "Better guide.\n")

    def test_registry_follows_changed_codex_tests(self):
        write(self.repo, {"plugin/skills/demo-skill/tests/test_demo.py": ""})
        self.commit_pack("Add test")
        self.release("1.1.0", {REGISTRY: self.registry("new")})
        self.start_session()
        entries = json.loads((self.repo / ".claude/skills/testing-skill/references/test-registry.json").read_text())["tests"]
        self.assertEqual(entries, [{"path": "plugin/skills/demo-skill/tests/test_demo.py", "goal": "new"}])

    def test_marketplace_install_without_a_checkout_is_silent(self):
        (self.home / "qin-skill-packs" / f"{PACK}.json").unlink()
        self.assertEqual(self.start_session(), "")


if __name__ == "__main__":
    unittest.main()
