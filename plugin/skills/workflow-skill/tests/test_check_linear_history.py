"""Check the outgoing range against real Git histories."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
SCRIPT = SKILLS / "workflow-skill" / "scripts" / "check_linear_history.py"
sys.path.insert(0, str(SKILLS / "code-skill" / "scripts"))
from hidden_process import hidden_process_options


class LinearHistoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.git("init", "--quiet", "--initial-branch=main")
        self.base = self.commit("base")

    def git(self, *arguments):
        done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *arguments],
                              cwd=self.repo, capture_output=True, text=True, check=True, **hidden_process_options())
        return done.stdout.strip()

    def commit(self, message):
        self.git("commit", "--quiet", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def check(self, base, tip):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--repo", str(self.repo), "--base", base, "--tip", tip],
                              capture_output=True, text=True, **hidden_process_options())

    def test_accepts_a_linear_range(self):
        done = self.check(self.base, self.commit("next"))
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_rejects_a_merge_below_a_regular_commit(self):
        self.git("switch", "--quiet", "-c", "side")
        self.commit("side")
        self.git("switch", "--quiet", "main")
        self.commit("main")
        self.git("merge", "--quiet", "--no-ff", "-m", "merge", "side")
        done = self.check(self.base, self.commit("after"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("Merge commit", done.stderr)

    def test_rejects_a_tip_without_the_destination_and_short_hashes(self):
        ahead = self.commit("ahead")
        self.assertIn("does not contain destination", self.check(ahead, self.base).stderr)
        self.assertIn("full commit hashes", self.check(self.base[:7], ahead).stderr)


if __name__ == "__main__":
    unittest.main()
