"""Generate fresh Claude Code answers and run the Python casebook's independent checks.

Each live case calls `claude -p` and spends model budget, so the replay calls the model only
with --live, which the operator passes after the user explicitly authorizes the run.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
REPOSITORY = SKILL.parents[2]
SKILLS = REPOSITORY / "plugin" / "skills"
CASEBOOK = SKILL / "references" / "python-writing.md"
sys.path.insert(0, str(SKILLS / "workflow-skill" / "scripts"))
from task_artifact_paths import task_artifact_environment, task_artifact_scope

sys.path.insert(0, str(SKILLS / "code-skill" / "scripts"))
from hidden_process import hidden_process_options

CODE_RULES = ["SKILL.md", "references/code-writing-philosophy.md", "references/python-rules.md", "references/state-and-side-effects.md"]
ANSWER_BLOCK = re.compile(r"```(?:python|py)?[ \t]*\r?\n(.*?)\r?\n```", re.DOTALL)


def read_cases(casebook=CASEBOOK):
    text = Path(casebook).read_text(encoding="utf-8")
    cases = {}
    for section in text.split("\n## ")[1:]:
        name, body = section.split("\n", 1)
        match = re.fullmatch(r"\s*```text\n(.+?)\n```\n\n```python\n(.+?)\n```\s*", body, re.DOTALL)
        if not match or name in cases:
            raise ValueError(f"Invalid writing case: {name}")
        cases[name] = match.groups()
    if not cases:
        raise ValueError("The writing casebook is empty.")
    return cases


def resolve_claude(environ=None):
    """Resolve the Claude Code CLI: $CLAUDE_BIN when it names a file, else `claude` on PATH."""
    environ = os.environ if environ is None else environ
    configured = environ.get("CLAUDE_BIN", "").strip()
    if configured:
        return configured if Path(configured).is_file() else None
    return shutil.which("claude", path=environ.get("PATH"))


def writer_command(claude, model=None):
    # --bare skips settings, hooks, plugins, auto-memory and CLAUDE.md discovery, so the writer sees only
    # the supplied rules and task; --no-session-persistence leaves no transcript behind.
    command = [claude, "-p", "--bare", "--no-session-persistence", "--output-format", "json", "--max-turns", "1"]
    return command + (["--model", model] if model else [])


def extract_answer(stdout):
    """Return (model, code) from `claude -p --output-format json`; the code is the last fenced block."""
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"claude -p returned no JSON result: {error}") from error
    if not isinstance(payload, dict) or payload.get("is_error") or not isinstance(payload.get("result"), str):
        raise RuntimeError(f"claude -p reported an error: {str(payload)[-600:]}")
    usage = payload.get("modelUsage")
    model = ", ".join(sorted(usage)) if isinstance(usage, dict) and usage else payload.get("model") or "model not reported"
    blocks = ANSWER_BLOCK.findall(payload["result"])
    code = blocks[-1] if blocks else payload["result"]
    if not code.strip():
        raise RuntimeError("claude -p returned an empty answer")
    return model, code


def verify_answer(environment, work, name, code, checks):
    """Run the evaluator's assertions against the answer in a separate isolated Python process."""
    (work / "answer.py").write_text(code, encoding="utf-8")
    harness = "import runpy, unittest\nfrom pathlib import Path\ncheck = unittest.TestCase()\nsolution = runpy.run_path('answer.py')\n"
    marker = f"passed {name}"
    (work / "check.py").write_text(harness + checks + f"\nprint({marker!r})\n", encoding="utf-8")
    verified = subprocess.run(
        [sys.executable, "-I", "-B", "check.py"],
        cwd=work, capture_output=True, text=True, encoding="utf-8", env=environment, timeout=30, stdin=subprocess.DEVNULL, **hidden_process_options(),
    )
    if verified.returncode or marker not in verified.stdout.splitlines():
        raise RuntimeError(verified.stderr.strip()[-1800:] or f"Checker exited {verified.returncode} without completing its assertions")
    print(marker, flush=True)


def replay(claude, environment, rules, root, name, prompt, checks, model=None):
    with tempfile.TemporaryDirectory(prefix=f"writing-{name}-", dir=root) as directory:
        work = Path(directory)
        instructions = ("Write a complete Python module using only the task and supplied Code rules. Do not use tools. "
                        f"Reply with only the module source in one ```python fenced block.\n\n{rules}\n\nTask\n{prompt}")
        writer = subprocess.run(
            writer_command(claude, model),
            cwd=work, input=instructions, capture_output=True, text=True, encoding="utf-8", env=environment, timeout=300, **hidden_process_options(),
        )
        if writer.returncode:
            print(f"{name} (model not reported)", flush=True)
            raise RuntimeError(writer.stderr.strip()[-1800:] or writer.stdout.strip()[-1800:] or f"claude exited {writer.returncode}")
        reported_model, code = extract_answer(writer.stdout)
        print(f"{name} ({reported_model})", flush=True)
        verify_answer(environment, work, name, code, checks)


def main(argv=None):
    cases = read_cases()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", choices=cases, help="Run a single case; the default runs all.")
    parser.add_argument("--live", action="store_true", help="Call claude -p; pass only after the user explicitly authorizes the model calls.")
    parser.add_argument("--model", help="Model passed to claude -p; the CLI default otherwise.")
    args = parser.parse_args(argv)
    selected = [args.case] if args.case else list(cases)
    if not args.live:
        print(f"casebook valid: {', '.join(selected)}")
        parser.exit(2, "A live writing replay calls claude -p and spends model budget; rerun with --live once the user authorizes it.\n")
    claude = resolve_claude()
    if not claude:
        parser.exit(1, "Claude Code CLI is required for a writing replay: set CLAUDE_BIN or put claude on PATH.\n")
    rules = "\n\n".join((SKILLS / "code-skill" / path).read_text(encoding="utf-8") for path in CODE_RULES)
    task_id = os.environ.get("CLAUDE_CODE_SESSION_ID") or "python-writing-replay"
    failures = 0
    borrowed_root = os.environ.get("QIN_PROJECT_CACHE_ROOT")
    project = Path.cwd() if borrowed_root else REPOSITORY
    with task_artifact_scope(project, task_id, borrowed_root=borrowed_root) as run:
        environment = task_artifact_environment(run, create=True)
        for name in selected:
            try:
                replay(claude, environment, rules, run, name, *cases[name], model=args.model)
            except (KeyError, OSError, RuntimeError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
                print(f"FAILED {name}: {error}", file=sys.stderr)
                failures += 1
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
