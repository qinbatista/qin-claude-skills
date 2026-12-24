# Changelog

All notable changes to this pack. Versions equal the [aligned Codex release](docs/COMPATIBILITY.md#version-policy);
the top entry always equals `plugin/.claude-plugin/plugin.json`.

## 1.3.2 - 2026-12-21

Aligned with `qin-codex-skills@b3b929c`:

- Route maximum-optimization production Docker work through a tested C++ template (`7b56d1b`)
- Refresh qin-codex-skills marketplace files (`b3b929c`)

Full comparison of all eight Skills with that release. Restored steps the first port had shortened away:

- Session rules: AI-index gate and Cache cleanup checkpoints load in every session instead of only with Workflow.
- Workflow: standing cleanup authorization, cleanup order, AI-index Cache inventory refresh and early reclaim before new scratch.
- Project Memory: first-vault creation, stable issue IDs, and index and Cache steps in the closeout.
- Verify, Code, Optimization, Prompt and Management: evidence limits, registered CLI runs, closeout links and cross-project audits.
- Skill audit: placeholders such as `<name>` and user-data locations no longer count as missing files.

Aligned with `qin-codex-skills@3900d24`:

- Commit and push each scoped Git change immediately and verify the live remote tip (`f21bbfb`)
- Define handoffs and evidence for all eight Qin Codex Skills (`bb029f7`)
- Check grouped Qin Codex Skills on daily session start or resume (`549a748`)
- Check grouped Qin Codex Skills on first daily use in 1.3.0 (`6dce6a8`)
- Check Qin Codex Skills on first use only and retire session triggers (`c4bf821`)
- Bind Skill audits to the loaded entry and observable outcomes (`1efdb35`)
- Keep implementation steps visible in the Code opening brief (`8fa2ad5`)
- Recognize Skill directory variables in command examples (`93d096f`)
- Give release checks time to verify native process cleanup on busy hosts (`c393158`)
- Run independent work concurrently by default and bound shared resources (`3900d24`)

Claude-only: Workflow lands pull requests by rebase only and undoes or straightens a mistaken landing on a shared branch
without a revert or merge commit (cancel its CI, lease-protected reset, bypass only where the host allows).

Claude-only: Optimization answers Unity package size questions from a short measured table and names the Unity pack as owner
of the full list.

Claude edition notes: ported the parallel-by-default rule, work handoffs, review findings, branch ownership before
edits, the designated upstream base, `check_linear_history.py --verify-remote`, the skill-directory placeholders
(`<skill>`, `$SKILL_DIR`, `${SKILL_DIR}` beside `${CLAUDE_SKILL_DIR}`) and the release-check cleanup budget. The
first-use Codex updater and standing push authorization are not ported; see `docs/CODEX_PARITY.md`.

## 1.0.2 - 2026-12-17

Aligned with `qin-codex-skills@d4b87a3`:

- Route Git work by project and verify linear history before publishing (`8ef2e3a`)
- Keep live Cache repositories in place during grouped Skill installs (`d4b87a3`)

In this edition the Git policy lives in `workflow-skill/references/git-delivery.md` and the SessionStart rules, and
`tools/packlib.py` keeps the installed `Cache/`. Pushing still needs the user's request or a declared push-on-verify.

## 1.0.1 - 2026-12-17

Takes over the version of the Codex release this pack was ported from, `qin-codex-skills@6e0688b`.

### Added
- Daily alignment with the Codex edition: `tools/codex_align.py`, started in the background by the first session of each day in any project. It keeps the same ideas and the same version and verifies a release before installing it.

## 1.0.0 - 2026-12-14

First Claude Code edition, ported from `qin-codex-skills@6e0688b`. Verified with Claude Code 2.1.345.

### Added
- Claude Code plugin layout (`plugin/`) installed as the skills-dir plugin `qin-claude-skills@skills-dir`.
- `tools/` installer, updater, status, rollback, uninstaller and `verify.py`; receipts and backups in `~/.claude/qin-skill-packs/`.
- SessionStart hook with the standing Qin rules (about 350 tokens) plus AI-index and idle-Cache signals; replaces the Codex global AGENTS.md entry.
- `qin-verifier` subagent for independent verification in a clean context.
- Management: Claude Skills upgrade procedure, pack status and skill-root doctor.
- Pack-level tests: structure, links, Codex isolation, hooks, installer.
- Maintainer docs: architecture, authoring, compatibility, upgrade, Codex parity; README.zh.md.
- Follows the shared qin-llm-wiki (no Claude edition): `tools/qin-llm-wiki.json` pins the verified version (1.3.1), `tools/status.py` reports the installed one, and `tools/verify.py` round-trips a throwaway vault with it.

### Changed
- All eight Skills: Claude frontmatter (`description` + `when_to_use`, English and Chinese triggers), `${CLAUDE_SKILL_DIR}` script paths, Claude session ids, Claude home resolution.
- Shared Obsidian vault (qin-llm-wiki) access keeps the on-disk formats and locks; writes go through the vault runtime with a hashed Claude session key. Verified both ways against the original Codex scripts in a throwaway vault.
- Git delivery: commit locally at once; push only when the user asks or the project declares push-on-verify.
- Environment: `QIN_PROJECT_CACHE_ROOT`, `QIN_TASK_NAME`, `QIN_TASK_GROUP` and `CLAUDE_OBSIDIAN_VAULT` replace the Codex-prefixed variables.
- `project_ai_index.py` accepts `CLAUDE.md`, `.claude/CLAUDE.md` or `AGENTS.md` as root guidance and never creates `AGENTS.md`.
- The repository Python writing replay calls `claude -p` only with `--live` (explicit authorization).

### Removed
- Codex-only features: auth profiles, Codex SQLite access, chat titles/deletion helpers, global AGENTS.md installer, Codex marketplace sync, Codex bundled-runtime re-exec.
- The local project-change store (`record`, `reconcile`, `remove-invalid`, `--store`) and `personal_memory replay`; durable history lives only in the vault.
- Automatic Ending chats (`ending_conversation.py`, `ending_memory_launch.py`); closeout runs inline.
