"""SessionStart hook for qin-claude-skills.

Emits compact standing rules plus project signals (AI index pointer, idle task
Cache runs). Never fails the session: any error degrades to the rules alone.
"""
import json
import os
import sys
import time
from pathlib import Path

IDLE_SECONDS = 24 * 3600
MAX_RUNS = 200
# Workflow's shared run registry lives beside the runs; it is not a task run.
NOT_RUNS = {"temp-task-cache-registry"}
PLUGIN_ROOT = Path(__file__).resolve().parent.parent

RULES = """Qin Claude Skills {version} (plugin qin-claude-skills) standing rules:
- Reply in the user's language (Qin: Chinese by default). Write durable docs, Skills, project guidance and memory in English.
- Action requests: first state the final result and observable acceptance criteria, then continue through verification and delivery while a viable authorized path remains (task-analyze-skill/SKILL.md#complete-action-requests). Verify at the smallest real boundary (verify-skill).
- Final response of project work: Skills used (exact Skill name, step, reason, incl. delegated work; else "Skills: none" and why) and Memory used (task-analyze-skill/SKILL.md#mandatory-visible-skill-reporting).
- Follow project CLAUDE.md/AGENTS.md. At start/resume and finish of the current project, inspect its AI index (skills/ai-index, management-skill) before broad searching and update it for every project change; ask once before creating a first index. Consulted projects are references: no gate, cleanup or writes.
- Before any Git edit, commit, pull, push, merge or rebase: read workflow-skill first. Rebase and fast-forward, never a merge commit; verify the remote tip after a push. Team rules apply only where the user or project assigns them.
- Task scratch goes in <project>/Cache/temp-<task>-<run>/ (workflow-skill's allocator) from the first write, never in system Temp, Desktop or ad-hoc Delivery/Outputs folders. Run workflow-skill's cleanup checkpoint at task start, before each new unit and right after each verified result is reported, then read back absence. Cache never enters Git.
- UI or visual output (websites, PDF reports, documents, slides): workflow-skill's readable UI rules. Browser tests use the built-in browser; another browser only when the user names it. Device tests: physical device if available, else emulator/simulator without waiting.
- Shared project memory is the Obsidian vault via project-memory-skill: recall the exact project before project work; before the final response of project work run its inline closeout (verified decisions, outcomes, failures, next steps). Claude-only behavior feedback stays in Claude's own memory, never in the vault."""


def plugin_version():
    manifest = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
    try:
        return "v" + json.loads(manifest.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return ""


def project_root(event):
    configured = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
    root = Path(configured).expanduser()
    return root if root.is_dir() else None


def index_signal(root):
    for relative in ("skills/ai-index/SKILL.md", ".agents/skills/ai-index/SKILL.md"):
        if not (root / relative).is_file():
            continue
        for guide in ("CLAUDE.md", "AGENTS.md", ".claude/CLAUDE.md"):
            try:
                if "ai-index" in (root / guide).read_text(encoding="utf-8", errors="ignore"):
                    return None
            except OSError:
                continue
        return f"- This project has an AI index at {relative}; read it before broad project searches."
    return None


def newest_mtime(run):
    newest = run.stat().st_mtime
    try:
        for child in run.iterdir():
            newest = max(newest, child.lstat().st_mtime)
    except OSError:
        pass
    return newest


def cache_signal(root):
    cache = root / "Cache"
    if not cache.is_dir() or root == Path.home():
        return None
    now = time.time()
    idle = 0
    try:
        for count, run in enumerate(sorted(cache.glob("temp-*"))):
            if count >= MAX_RUNS:
                break
            if run.name in NOT_RUNS:
                continue
            if run.is_dir() and not run.is_symlink() and now - newest_mtime(run) > IDLE_SECONDS:
                idle += 1
    except OSError:
        return None
    if not idle:
        return None
    return f"- {idle} task Cache run(s) in Cache/ have been idle for over 24 hours; run workflow-skill's cleanup checkpoint before allocating new scratch."


def main():
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    lines = [RULES.format(version=plugin_version()).replace("  (", " (")]
    try:
        root = project_root(event)
        if root is not None:
            lines.extend(signal for signal in (index_signal(root), cache_signal(root)) if signal)
    except OSError:
        pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}))


if __name__ == "__main__":
    main()
