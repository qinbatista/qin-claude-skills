# qin-claude-skills

Qin's general engineering Skills for [Claude Code](https://code.claude.com/docs), packaged as one
plugin and installed once for every project on the machine. Chinese: [README.zh.md](README.zh.md).

| Skill | Use it for |
| --- | --- |
| `task-analyze-skill` | Starting, resuming or closing project work: final result, acceptance criteria, plan, recovery of interrupted tasks, closing **Skills used / Memory used** report |
| `workflow-skill` | Git delivery, branches and worktrees, parallel and background work, project `Cache/temp-*` scratch and cleanup |
| `code-skill` | Writing, fixing, refactoring and reviewing code with ownership and maintainability rules; Python rules and checker |
| `verify-skill` | Proving a change by running the smallest real check; regression and delivery quality |
| `prompt-skill` | Designing, optimizing and testing prompts, CLAUDE.md, Skills and other AI instructions |
| `optimization-skill` | Performance, workflow and token/context cost, instruction pruning, measured before/after |
| `project-memory-skill` | Recalling and recording durable project knowledge in the shared Obsidian vault (qin-llm-wiki) |
| `management-skill` | Creating, installing, upgrading and releasing Skills and plugins; project AI index |

The pack also ships a short `SessionStart` hook (operating rules plus Cache and AI-index signals)
and the `qin-verifier` subagent for independent verification.

## Install

Requirements: Claude Code 2.1 or newer, Python 3.9+. Details: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

```bash
python3 -B tools/install.py
```

The installer copies `plugin/` to `~/.claude/skills/qin-claude-skills/` (or under
`$CLAUDE_CONFIG_DIR`). Claude Code loads it in every project as the plugin
`qin-claude-skills@skills-dir` from the next session (or after `/reload-plugins`). It writes a receipt
and backups to `~/.claude/qin-skill-packs/`, refuses to overwrite a folder it does not own, and
reports duplicate Skills. It never edits `settings.json`, `CLAUDE.md` or any Codex directory.

### Install from GitHub

Without a local checkout, Claude Code can install the pack straight from this repository:

```bash
claude plugin marketplace add qinbatista/qin-claude-skills
claude plugin install qin-claude-skills@qin-claude-skills
```

Update with `claude plugin marketplace update qin-claude-skills` followed by `claude plugin update qin-claude-skills@qin-claude-skills`.
Use one method per machine: a GitHub install and a `tools/install.py` install of the same pack would
load its Skills twice, and `tools/status.py` reports that as a conflict.

| Task | Command |
| --- | --- |
| Update from this checkout | `python3 -B tools/update.py` (`--pull` fast-forwards the checkout first) |
| Status, drift, conflicts | `python3 -B tools/status.py` |
| Roll back to the previous install | `python3 -B tools/rollback.py` |
| Uninstall | `python3 -B tools/uninstall.py` (`--purge-backups` also removes backups and receipt) |
| Verify source and install | `python3 -B tools/verify.py [--installed]` |

To turn the pack off without removing it: `claude plugin disable qin-claude-skills@skills-dir`.

## Use

Skills trigger from natural language, for example "继续上次没完成的任务", "检查这段代码",
"优化这个 Prompt", "分析上一个项目的技术决策", "更新 Claude Skills". Invoke one directly with
`/qin-claude-skills:<skill>`, for example `/qin-claude-skills:verify-skill`.

The Unity pack, `qin-claude-unity-skill`, is a separate repository and install that works alongside
this one.

## Shared memory

`project-memory-skill` uses the existing qin-llm-wiki vault (default `~/Documents/Obsidian/LLM Memory`,
override with `CLAUDE_OBSIDIAN_VAULT`), the same store Codex uses. It never creates a second
vault, keeps per-project owners separate, writes through the vault's own locked tools, and keeps
Claude-only behavior rules in Claude's own memory instead of the shared vault.

qin-llm-wiki itself has no Claude edition: every AI client uses the same
[qin-llm-wiki](https://github.com/qinbatista/qin-llm-wiki). This pack follows it
(`tools/qin-llm-wiki.json`), and an update of qin-llm-wiki and of this pack happen together;
see [docs/UPGRADE.md](docs/UPGRADE.md#follow-qin-llm-wiki).

## Repository

- [CLAUDE.md](CLAUDE.md): rules for working in this repository
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): layout and porting conventions
- [docs/AUTHORING.md](docs/AUTHORING.md): Skill development guidelines
- [docs/UPGRADE.md](docs/UPGRADE.md): adapting to a new Claude Code release
- [docs/CODEX_PARITY.md](docs/CODEX_PARITY.md): daily alignment with the Codex edition and the mapping between them
- [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md)
