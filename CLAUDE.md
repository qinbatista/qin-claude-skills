# qin-claude-skills

This repository owns the Claude Code edition of Qin's eight general Skills (Task Analyze,
Workflow, Code, Verify, Prompt, Optimization, Project Memory, Management), packaged as one
plugin in `plugin/`. It carries the same ideas and the same version as the Codex edition,
`qin-codex-skills`, and [follows its releases every day](docs/CODEX_PARITY.md#daily-alignment).
The installed payload stays independent: never read from, write to or link to `~/.agents/skills/`
or `~/.codex/`. Layout and conventions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

- Read the [project AI index](skills/ai-index/SKILL.md) at task start and finish; update the
  affected route when a change moves ownership, files or tests.
- Edit sources here, never the installed copy under `~/.claude/skills/qin-claude-skills/`.
  Install or update with `python3 -B tools/update.py`; uninstall with `tools/uninstall.py`.
- Write Skills, references, docs and commit messages in English (Management's
  [authoring rules](plugin/skills/management-skill/SKILL.md#authoring-rules)); talk to the owner in Chinese.
- Follow [docs/AUTHORING.md](docs/AUTHORING.md) for budgets, scripts, tests, links and the
  Codex isolation rule.
- Put scratch output in ignored `Cache/temp-*` and remove it after the result is verified.
- Before delivery: `python3 -B tools/verify.py` passes, the test registry is current, the
  CHANGELOG has the change, and installed state is reported accurately
  (`tools/verify.py --installed` after installing).
- The version always equals the aligned Codex version. Record a Claude-only change under the top
  CHANGELOG entry without changing the version.
- Commit locally with the Skill, problem and verification in the message, and leave `main` clean:
  the daily alignment waits for uncommitted work. Push only on the owner's explicit request.
