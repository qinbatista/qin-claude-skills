# Parity with the Codex edition

Both editions carry the same ideas and the same version. `tools/codex-upstream.json` names the Codex
commit this pack matches. The tables below record how each Codex capability maps to this edition.

## Daily alignment

The SessionStart hook runs `tools/codex_align.py session` in the background, in every project. The first
session of each local day does the check. Later sessions exit at once.

1. Fetch the published Codex `master` into a private mirror in `~/.claude/qin-skill-packs/codex-align/`.
2. For a new commit, create a Git worktree in `.codex-align/` beside this checkout and merge every changed
   Skill file, reference, script and test three ways: the last matched Codex commit, this pack, the new
   Codex commit. The worktree cannot live in the Claude home, where the Skills refuse task output.
3. Set the Codex version, add its commit subjects to the CHANGELOG and move the pin.
4. Run `tools/verify.py` in the worktree. Only then commit, fast-forward `main` and install. New sessions
   load the result.

When a change touches text this edition words differently, or verification fails, `main` and the installed
pack stay as they are. The session receives `PORT.md` with the open files and the Codex diff, finishes the
port with a background agent and runs `codex_align.py finish`, which applies the same verification. An
offline attempt or uncommitted work in this checkout is retried by the next session.

`codex-upstream.json` also lists `codex_only` files without a Claude use, `renamed` files, and
`counterparts`: Codex files whose ideas live in a different Claude file and need a port when they change.
Each edition owns its README, root guidance, AI index and release workflow. Nothing is pushed.

```text
python3 -B tools/codex_align.py status   # versions on both sides and the last result
python3 -B tools/codex_align.py run      # check now
```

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
| `skill_pack_update.py` (first-use daily update of grouped Codex Skills) and the baseline `install_skill_pack.py` writes for it | Not ported: the SessionStart hook runs the [daily alignment](#daily-alignment) and installs a verified result; `tools/install.py` records a digest receipt that `skill_pack_status.py` compares for drift. Claude Code runs plugin hooks in every session, so no first-use fallback is needed |
| `CODEX_PROJECT_CACHE_ROOT`, `CODEX_OBSIDIAN_VAULT`, `CODEX_HOME`, `CODEX_THREAD_ID` | `QIN_PROJECT_CACHE_ROOT`, `CLAUDE_OBSIDIAN_VAULT`, `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_SESSION_ID` |

## Mechanisms

| Codex mechanism | Claude edition |
| --- | --- |
| Global `AGENTS.md` entry rule (~13 KB, always loaded) | SessionStart hook with the standing rules (~2.2 KB), including the AI-index gate and the Cache checkpoints + Skill descriptions (~1 K tokens listing) |
| `developer_instructions` Cache countdown | Standing rule to run the start checkpoint; the hook also reports `Cache/temp-*` runs idle > 24 h at session start |
| `agents/openai.yaml` picker metadata | `description` + `when_to_use` frontmatter |
| Codex chat titles (`set_thread_title`) | Session title only where the host offers a control |
| Automatic Ending chats | Inline closeout in the same session |
| "Grouped installs run `skill_pack_update.py use`" line at the top of each Skill entry | Omitted; the SessionStart alignment keeps the pack current |
| Standing authorization to commit and push every in-scope change immediately | Immediate local commits are ported. Push stays on the user's request or a declared push-on-verify ([porting rule](ARCHITECTURE.md#porting-conventions); Claude Code confirms outward-facing actions). The push-target, remote-tip check (`check_linear_history.py --verify-remote`) and pending-push reporting rules are ported for authorized pushes |
| Codex marketplace / publish workflow | skills-dir plugin; `.claude-plugin/marketplace.json` for future Git distribution |
| — | New: `qin-verifier` subagent, `claude plugin validate/details` checks, Claude upgrade procedure |

Shared on-disk identifiers kept for compatibility: `BEGIN/END CODEX ...` markers, `codex_session_key`,
`codex-project-result`, Cache run and registry names, `.codex-task-resource-*` ledgers, owner aliases.
