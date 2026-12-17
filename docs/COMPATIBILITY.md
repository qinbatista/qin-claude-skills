# Claude Code compatibility

| Item | Value |
| --- | --- |
| Pack version | see `plugin/.claude-plugin/plugin.json` |
| Last verified Claude Code | 2.1.345 (desktop-bundled CLI, macOS arm64), 2026-12-14 |
| Minimum Claude Code | 2.1.x with skills-dir plugins (`claude plugin init`, `<name>@skills-dir`) |
| Python | 3.9+ (standard library only; tested with `/usr/bin/python3` 3.9.6) |
| qin-llm-wiki (shared, all AI clients) | follows the version in `tools/qin-llm-wiki.json` (1.3.1, `1d5c516`); round trip in `tools/verify.py`; interop with the Codex scripts verified 2026-12-14 |
| Platforms | macOS verified; Linux expected (POSIX paths, `fcntl` locks); Windows untested (`py -3`, no `fcntl`) |

## Claude Code features this pack depends on

Each row is something a Claude Code release could change. Re-check every row during an
[upgrade](UPGRADE.md).

| Feature | Used for | Verified how |
| --- | --- | --- |
| skills-dir plugin: a folder with `.claude-plugin/plugin.json` under `~/.claude/skills/` loads in place as `<name>@skills-dir` | Global, cross-project install without editing `settings.json` | `claude plugin list --json`, `claude plugin details qin-claude-skills@skills-dir` |
| Plugin Skill namespace `/<plugin>:<skill>` | Manual invocation, no collision with other packs | Fresh-session invocation |
| `SKILL.md` frontmatter `name`, `description`, `when_to_use` | Natural-language routing; combined text must stay under 1,536 characters | `tests/test_structure.py` |
| Skill body loaded only on invocation; listing budget about 1% of context | Low always-on cost | `claude plugin details` projected cost |
| `${CLAUDE_SKILL_DIR}` substitution in Skill bodies | Script paths independent of install location | Fresh-session invocation runs a script |
| Plugin `hooks/hooks.json`, `SessionStart` matchers `startup|resume|clear|compact`, `hookSpecificOutput.additionalContext` | Short Qin operating rules and housekeeping signals | `tests/test_hooks.py`, `tools/verify.py --installed` |
| `async: true` command hooks, `additionalContext` delivered on the next turn | Daily Codex alignment without delaying the session | `tests/test_codex_align.py`, fresh session |
| `${CLAUDE_PLUGIN_ROOT}` in hook commands | Hook script path | Installed hook smoke test |
| Plugin subagents in `agents/*.md` (`name`, `description`, `tools`, `model`) | `qin-verifier` independent review | `claude plugin details` inventory |
| `CLAUDE_CONFIG_DIR` | Isolated installs for tests; Claude home resolution | `tests/test_installer.py` |
| `CLAUDE_CODE_SESSION_ID` (environment of Bash tool calls) | Task identity for Cache runs and memory provenance | Script fallbacks when absent |
| `claude plugin validate` | Manifest, frontmatter and hook schema | `tools/verify.py` |

Not used on purpose: `settings.json` edits, global `~/.claude/CLAUDE.md` edits, permission
rules, `disable-model-invocation`, `context: fork`, MCP servers, output styles. Each would add
always-on cost or change user-owned configuration without a demonstrated need.

## Known limits

- The plugin name contains "claude"; `claude plugin validate` warns that it "reads as
  Anthropic's own". The name is the owner's chosen pack name and is kept. It matters only
  for public marketplace submission.
- `claude -p` live checks need an authenticated CLI. In the desktop app the bundled CLI is
  not on `PATH` and is not logged in by itself, so model-in-the-loop checks run inside an
  app session instead.
- The SessionStart hook only adds reminders. Every rule it mentions also lives in a Skill,
  so nothing breaks where hook output is absent (for example inside a subagent).

## Version policy

`plugin/.claude-plugin/plugin.json` always carries the version of the Codex release this pack is
[aligned with](CODEX_PARITY.md#daily-alignment), recorded in `tools/codex-upstream.json`. Claude-only
changes keep that version and are listed under the top CHANGELOG entry. Receipts identify the exact
build by commit and digest.

The manifest, the pin and the top entry of `CHANGELOG.md` must agree (`tests/test_structure.py`).
