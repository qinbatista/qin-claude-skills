# Parity with the Codex edition

Baseline: `qin-codex-skills@6e0688b`. This table records how each Codex capability maps to this
edition. It is a reference for deliberate, owner-requested comparisons only; there is no sync.

## Skills

| Codex Skill | Claude Skill | Status |
| --- | --- | --- |
| task-analyze-skill | `task-analyze-skill` | Ported; adds evidence-based resume (Git, Cache receipts, memory, transcript). Global AGENTS entry rule → plugin SessionStart hook |
| workflow-skill | `workflow-skill` | Ported; push only on request or declared push-on-verify; Codex chat/tab APIs → Claude sessions and the browser pane |
| code-skill | `code-skill` | Ported; complements Claude's `/code-review` |
| verify-skill | `verify-skill` | Ported; adds the `qin-verifier` subagent; PDF report needs Pillow/reportlab installed (no Codex runtime re-exec) |
| prompt-skill | `prompt-skill` | Ported; live checks via bounded `claude -p` with authorization |
| optimization-skill | `optimization-skill` | Ported; audits Claude frontmatter limits, `claude plugin details` cost, `claude -p --bare` ablations |
| project-memory-skill | `project-memory-skill` | Ported; same vault, formats and locks; `CLAUDE_OBSIDIAN_VAULT`; Claude-only rules stay out of the vault |
| management-skill | `management-skill` | Ported; Claude install/upgrade/release; skill-root doctor and pack status |
| `.agents/skills/testing-skill` (repo) | `.claude/skills/testing-skill` (repo) | Ported |
| `skills/ai-index` (repo) | `skills/ai-index` (repo) | Ported with paths for the `plugin/` layout |

## Scripts

| Codex script | Claude edition |
| --- | --- |
| `install_skill_pack.py`, `sync_global_skills.py` | `tools/install.py`, `update.py`, `uninstall.py`, `rollback.py`, `status.py`, `verify.py` (repo-side); `skill_pack_status.py` (installed) |
| `repair_user_skill_root.py` (`~/.codex/skills` → `~/.agents/skills`) | `skill_root_doctor.py` for `~/.claude/skills` (duplicates, broken links, undiscoverable Skills, shadowed plugins) |
| `codex_sqlite.py`, `manage_auth_profiles.py`, `show_all_auth_status.py` | Removed: Codex databases and auth profiles have no Claude counterpart |
| `ending_conversation.py`, `ending_memory_launch.py` | Removed: they created and deleted Codex threads; Claude closes out inline and sessions stay user-managed |
| `project_change_memory.py` local store (`record`, `reconcile`, `--store`) | Vault-backed `search`/`status` only; history lives in the vault event store |
| `personal_memory.py replay`, `--local-store` | Removed with the local store |
| Codex bundled-Python re-exec in `generate_test_pdf_report.py` | Removed; missing Pillow/reportlab gives an install hint |
| `CODEX_PROJECT_CACHE_ROOT`, `CODEX_OBSIDIAN_VAULT`, `CODEX_HOME`, `CODEX_THREAD_ID` | `QIN_PROJECT_CACHE_ROOT`, `CLAUDE_OBSIDIAN_VAULT`, `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_SESSION_ID` |

## Mechanisms

| Codex mechanism | Claude edition |
| --- | --- |
| Global `AGENTS.md` entry rule (~13 KB, always loaded) | SessionStart hook with the standing rules (~1.3 KB) + Skill descriptions (~1 K tokens listing) |
| `developer_instructions` Cache countdown | Hook reports `Cache/temp-*` runs idle > 24 h at session start |
| `agents/openai.yaml` picker metadata | `description` + `when_to_use` frontmatter |
| Codex chat titles (`set_thread_title`) | Session title only where the host offers a control |
| Automatic Ending chats | Inline closeout in the same session |
| Codex marketplace / publish workflow | skills-dir plugin; `.claude-plugin/marketplace.json` for future Git distribution |
| — | New: `qin-verifier` subagent, `claude plugin validate/details` checks, Claude upgrade procedure |

Shared on-disk identifiers kept for compatibility: `BEGIN/END CODEX ...` markers, `codex_session_key`,
`codex-project-result`, Cache run and registry names, `.codex-task-resource-*` ledgers, owner aliases.
