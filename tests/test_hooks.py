import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from support import PLUGIN, manifest

HOOK = PLUGIN / "hooks" / "session_start.py"


def run_hook(cwd, env_extra=None):
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    env.update(env_extra or {})
    started = time.monotonic()
    completed = subprocess.run([sys.executable, "-B", str(HOOK)], input=json.dumps({"cwd": str(cwd), "source": "startup"}),
                               capture_output=True, text=True, timeout=20, env=env)
    return completed, time.monotonic() - started


class SessionStartHookTests(unittest.TestCase):
    def test_emits_rules_for_any_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            completed, elapsed = run_hook(directory)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)["hookSpecificOutput"]
        self.assertEqual(payload["hookEventName"], "SessionStart")
        self.assertIn(manifest()["version"], payload["additionalContext"])
        self.assertLess(len(payload["additionalContext"]), 2300, "standing rules must stay compact")
        self.assertIn("cleanup checkpoint at task start", payload["additionalContext"], "Cache cleanup must not depend on a Skill trigger")
        self.assertIn("inline closeout", payload["additionalContext"], "memory closeout must not depend on a Skill trigger")
        self.assertLess(elapsed, 5)

    def test_reports_index_and_idle_cache_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "skills" / "ai-index").mkdir(parents=True)
            (root / "skills" / "ai-index" / "SKILL.md").write_text("# index\n", encoding="utf-8")
            stale = root / "Cache" / "temp-old-run"
            stale.mkdir(parents=True)
            old = time.time() - 3 * 24 * 3600
            os.utime(stale, (old, old))
            (root / "Cache" / "temp-fresh-run").mkdir()
            registry = root / "Cache" / "temp-task-cache-registry"
            registry.mkdir()
            os.utime(registry, (old, old))
            context = json.loads(run_hook(root)[0].stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("skills/ai-index/SKILL.md", context)
        self.assertIn("1 task Cache run(s)", context)

    def test_index_pointer_skipped_when_guidance_links_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "skills" / "ai-index").mkdir(parents=True)
            (root / "skills" / "ai-index" / "SKILL.md").write_text("# index\n", encoding="utf-8")
            (root / "CLAUDE.md").write_text("Read skills/ai-index/SKILL.md first.\n", encoding="utf-8")
            context = json.loads(run_hook(root)[0].stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("has an AI index", context)

    def test_survives_bad_input(self):
        completed = subprocess.run([sys.executable, "-B", str(HOOK)], input="not json", capture_output=True, text=True, timeout=20)
        self.assertEqual(completed.returncode, 0)
        self.assertIn("standing rules", completed.stdout)


if __name__ == "__main__":
    unittest.main()
