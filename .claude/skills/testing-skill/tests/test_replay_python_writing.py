"""Exercise the Python writing replay with a mocked claude CLI; no model is ever called."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SKILL_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SKILL_ROOT.parents[2]
SPEC = importlib.util.spec_from_file_location("replay_python_writing", SKILL_ROOT / "scripts" / "replay_python_writing.py")
REPLAY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPLAY)
FAKE_CLAUDE = "/fake/bin/claude"
CURSOR_ANSWER = '''def collect_ids(fetch_page):
    requested, seen, ids, cursor = set(), set(), [], None
    while True:
        if cursor in requested:
            raise ValueError("cursor cycle")
        requested.add(cursor)
        page = fetch_page(cursor)
        for item in page["ids"]:
            if item not in seen:
                seen.add(item)
                ids.append(item)
        cursor = page["next"]
        if cursor is None:
            return ids
'''


def claude_json(result, **extra):
    return json.dumps({"type": "result", "is_error": False, "result": result, **extra})


@contextlib.contextmanager
def run_directory():
    """A throwaway run directory inside this repository's ignored Cache, removed with its parent when empty."""
    cache_root = PROJECT_ROOT / "Cache" / "temp-testing-skill"
    cache_root.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="writing-replay-", dir=cache_root) as directory:
            yield Path(directory)
    finally:
        try:
            cache_root.rmdir()
        except OSError:
            pass


class ReplayPythonWritingTests(unittest.TestCase):
    def test_casebook_defines_the_three_cases(self):
        self.assertEqual(list(REPLAY.read_cases()), ["csv-import", "cursor-pages", "ledger-retry"])

    def test_claude_resolves_from_claude_bin_then_path(self):
        with run_directory() as root:
            configured = root / "claude"
            configured.write_text("", encoding="utf-8")
            self.assertEqual(REPLAY.resolve_claude({"CLAUDE_BIN": str(configured), "PATH": ""}), str(configured))
            configured.unlink()
            self.assertIsNone(REPLAY.resolve_claude({"CLAUDE_BIN": str(configured), "PATH": ""}))
        with mock.patch.object(REPLAY.shutil, "which", return_value=FAKE_CLAUDE) as which:
            self.assertEqual(REPLAY.resolve_claude({"PATH": "/fake/bin"}), FAKE_CLAUDE)
        which.assert_called_once_with("claude", path="/fake/bin")

    def test_writer_runs_isolated_print_mode_without_a_transcript(self):
        command = REPLAY.writer_command(FAKE_CLAUDE, "claude-test-model")
        self.assertEqual(command[:2], [FAKE_CLAUDE, "-p"])
        for flag in ("--bare", "--no-session-persistence"):
            self.assertIn(flag, command)
        self.assertEqual(command[command.index("--output-format") + 1], "json")
        self.assertEqual(command[-2:], ["--model", "claude-test-model"])
        self.assertNotIn("--model", REPLAY.writer_command(FAKE_CLAUDE))

    def test_model_calls_need_the_live_flag(self):
        stderr = io.StringIO()
        with mock.patch.object(REPLAY.subprocess, "run", side_effect=AssertionError("no process may start")), \
                mock.patch.object(REPLAY, "resolve_claude", side_effect=AssertionError("claude must not be resolved")), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exited:
            REPLAY.main(["cursor-pages"])
        self.assertEqual(exited.exception.code, 2)
        self.assertIn("--live", stderr.getvalue())

    def test_live_run_without_claude_fails_before_allocating_scratch(self):
        stderr = io.StringIO()
        with mock.patch.object(REPLAY, "resolve_claude", return_value=None), \
                mock.patch.object(REPLAY, "task_artifact_scope", side_effect=AssertionError("no Cache run may be allocated")), \
                contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exited:
            REPLAY.main(["--live"])
        self.assertEqual(exited.exception.code, 1)
        self.assertIn("CLAUDE_BIN", stderr.getvalue())

    def test_answer_is_the_last_fenced_block_and_errors_are_reported(self):
        model, code = REPLAY.extract_answer(claude_json("Here:\n```python\nx = 1\n```\nFinal:\n```python\nx = 2\n```", modelUsage={"claude-test-model": {}}))
        self.assertEqual((model, code), ("claude-test-model", "x = 2"))
        self.assertEqual(REPLAY.extract_answer(claude_json("x = 3"))[1], "x = 3")
        for stdout in ("not json", json.dumps({"is_error": True, "result": "limit"}), claude_json("   ")):
            with self.assertRaises(RuntimeError):
                REPLAY.extract_answer(stdout)

    def test_mocked_answer_is_checked_by_the_real_evaluator(self):
        prompt, checks = REPLAY.read_cases()["cursor-pages"]
        real_run = subprocess.run
        writer_calls = []

        def fake_run(command, **options):
            if command[0] != FAKE_CLAUDE:
                return real_run(command, **options)
            writer_calls.append((command, options))
            return subprocess.CompletedProcess(command, 0, claude_json(f"```python\n{answer}```", modelUsage={"claude-test-model": {}}), "")

        with run_directory() as root, mock.patch.object(REPLAY.subprocess, "run", side_effect=fake_run):
            environment = dict(os.environ)
            answer = CURSOR_ANSWER
            with contextlib.redirect_stdout(io.StringIO()) as output:
                REPLAY.replay(FAKE_CLAUDE, environment, "RULES", root, "cursor-pages", prompt, checks, model="claude-test-model")
            self.assertIn("cursor-pages (claude-test-model)", output.getvalue())
            self.assertIn("passed cursor-pages", output.getvalue())
            command, options = writer_calls[0]
            self.assertEqual(command, REPLAY.writer_command(FAKE_CLAUDE, "claude-test-model"))
            self.assertEqual(Path(options["cwd"]).parent, root)
            self.assertIn("RULES", options["input"])
            self.assertIn(prompt, options["input"])

            answer = CURSOR_ANSWER.replace('raise ValueError("cursor cycle")', "return ids")
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                REPLAY.replay(FAKE_CLAUDE, environment, "RULES", root, "cursor-pages", prompt, checks)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
