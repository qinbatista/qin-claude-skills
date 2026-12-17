# Architecture and porting conventions

This repository is the Claude Code edition of Qin's general Skill pack. It started from
`qin-codex-skills@6e0688b` (see the first commit) and follows every later Codex release through
`tools/codex_align.py` ([daily alignment](CODEX_PARITY.md#daily-alignment)). Only that repository
tool reads the Codex edition, from its Git repository. The installed payload never does.

## Layout

```
plugin/                          Install payload (a Claude Code plugin)
  .claude-plugin/plugin.json     Name, version (single source of truth), description
  skills/<skill>/SKILL.md        Eight Skills, each with references/, scripts/, assets/
  skills/<skill>/tests/          Unit tests for that Skill's scripts (not installed)
  hooks/hooks.json               SessionStart hooks (silent unless they find work)
  hooks/session_start.py         Standing rules and project signals
  hooks/codex_align.py           Starts the checkout's daily Codex alignment in the background
  agents/*.md                    Plugin subagents
.claude-plugin/marketplace.json  Optional marketplace entry for future Git distribution
.claude/skills/testing-skill/    Project Skill: test map for maintaining this repository
tools/                           Installer, updater, uninstaller, verifier, Codex alignment (not installed)
tests/                           Pack-level regression tests (not installed)
docs/                            Architecture, compatibility, authoring, upgrade, parity
```

The installer copies `plugin/` (minus `tests/`, caches and VCS files) to
`~/.claude/skills/qin-claude-skills/`. Claude Code loads that folder in place as the plugin
`qin-claude-skills@skills-dir`, so every project on the machine sees the Skills as
`/qin-claude-skills:<skill>`. Install receipts and rollback backups live in
`~/.claude/qin-skill-packs/`, outside any directory Claude Code scans for Skills.

## Where each kind of rule lives

| Kind | Location | Loaded |
| --- | --- | --- |
| Routing signal (when to use a Skill) | `description` / `when_to_use` frontmatter | Always (listing, budgeted) |
| Procedure and judgment calls | `SKILL.md` body, under ~150 lines | When the Skill is invoked |
| Detail, cases, long policies | `references/*.md` | Only the linked section, on demand |
| Deterministic checks and transforms | `scripts/*.py` | Executed, never loaded |
| Session-start housekeeping signals | `hooks/session_start.py` | Runs every session; prints only when it finds work |
| Independent review in a clean context | `agents/*.md` | Only when delegated |
| Durable cross-client knowledge | Shared Obsidian vault via `project-memory-skill` | On recall |

Global `~/.claude/CLAUDE.md` and `~/.claude/settings.json` are never modified by the installer.

## Porting conventions

1. **No Codex runtime coupling.** Scripts must not read or write `~/.codex`, `~/.agents`,
   `CODEX_HOME` or any Codex executable, database or session file. `tests/test_isolation.py`
   enforces this for the installed payload.
2. **Claude home.** Resolve `CLAUDE_CONFIG_DIR` first, then `~/.claude`.
3. **Neutral environment names.** Process-level variables use the `QIN_` prefix
   (`QIN_PROJECT_CACHE_ROOT`, `QIN_TASK_NAME`, `QIN_TASK_GROUP`). The vault override is
   `CLAUDE_OBSIDIAN_VAULT`. The session identity comes from `CLAUDE_CODE_SESSION_ID`.
4. **Shared on-disk formats stay byte-compatible.** Codex and Claude may work in the same
   project and the same vault. Cache run names and receipts, registries, ledgers,
   `skills/ai-index`, `Memory.json`, `Knowledge.md` block markers (for example
   `<!-- BEGIN CODEX CURRENT PROJECT KNOWLEDGE -->`) and `events.jsonl` field names
   (for example `codex_session_key`) keep their existing spelling. Treat those strings as
   schema identifiers, not as client branding.
5. **Client provenance.** Vault writes go through the vault's own runtime (`ai_memory.py`),
   so Claude events have the same `source` as every other writer; the Claude session id is
   passed only as the runtime's hashed `session_key`. Readers accept both clients' events.
6. **Codex-only features** (auth profiles, Codex SQLite, Codex chat titles and deletion,
   global `AGENTS.md` installation, Codex marketplace) are removed or replaced by a
   Claude-native equivalent. `docs/CODEX_PARITY.md` lists every case.
7. **Python 3.9+, standard library only.** Tests use `unittest` and run with
   `python3 -B -m unittest discover`.
8. **LLM-cost operations** (for example `claude -p` ablations) require explicit user
   authorization at run time. Tests mock the executable.
