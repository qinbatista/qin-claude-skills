---
name: management-skill
description: >-
  Create, maintain, install, update, release or repair Claude Code Skills and plugins (including the
  Qin packs), upgrade them for new Claude Code versions, diagnose Skill selection, packaging and
  installation issues, and maintain a project's AI index and root guidance (CLAUDE.md/AGENTS.md). Skills 创建、维护、安装、升级、发布，项目 AI 索引管理。
when_to_use: >-
  "Create a Skill", "update / upgrade Claude Skills", "install / uninstall the skill pack", "check
  skill installation", duplicate or broken Skills, release a pack version, or create / update a
  project AI index.
---

# Management

Keep scratch in the project Cache; keep source, installations and recovery backups with their owners; check exact paths and the Git index before committing. Identify the entry the consumer loads, its editable source and the requested delivery boundary. Scripts: `${CLAUDE_SKILL_DIR}/scripts/` (`python3 -B`).

## Project AI index

The project AI index is a project-local Skill at `skills/ai-index/` (legacy `.agents/skills/ai-index/`), shared with Codex users of the same project. Claude Code reaches it through the project's CLAUDE.md or AGENTS.md pointer. Follow [the AI-index rules](references/project-ai-index.md):

- Applies to the **current** project only; pass `--project-scope reference` for consulted projects (no prompts, reads or writes).
- `project_ai_index.py inspect --project-root ROOT --phase start` at start/resume; `route --module M [--target T]` for [code navigation](references/project-ai-index.md#code-navigation); `inspect --phase end --changed-path P` at finish.
- No index yet: ask once for consent before reading bootstrap rules and creating the first index (`inspect --allow-bootstrap` after approval). With consent, also add one pointer line to the project CLAUDE.md (create it if absent) so future Claude sessions load the index route automatically.
- Existing index: repair or extend within editable scope without asking again. Every project change updates and reads back the relevant routes, docs or metadata before delivery.
- Changes go through a reviewed plan: `project_ai_index.py apply --project-root ROOT --plan PLAN.json --work-dir CACHE_RUN`. When a check reports `compression.status: due`, run [AI Index Compression](references/project-ai-index.md#ai-index-compression).
- Cache inventory: read `cache/README.md` and optional `owners.json` at startup and finish. After cleanup, `project_ai_index.py cache --project-root ROOT --apply` refreshes the bounded ignored `cache/current.json`.

## Authoring rules

- Write every new or revised passage of project documentation, Skills, CLAUDE.md/AGENTS.md, AI-index prose and durable memory in **English**, whatever the conversation language. Preserve exact identifiers, paths, commands and quotations.
- Keep only concise judgment calls, essential routing and acceptance criteria in prose. Delete claims that restate code, schemas or types. Move mechanically enforceable rules into types, linters, validators, CI or tests first, verify the check rejects a violation, then delete the prose. Link conditional procedures to one owner. Compare one general instruction at a time on matched tasks, preserving required formats, permissions, evidence and failure handling.
- Reuse existing capabilities, merge duplicates, retire obsolete instructions, put conditional detail in linked references. Use [blinded ablation](../optimization-skill/references/agent-text-ablation.md) for empirical pruning. Check that shortening preserves routing, behavior, evidence, permissions and failure handling.
- Deterministic transformations, validation and repeated operations belong in scripts; describe invocation, inputs, outputs and failures in the Skill.
- One owner per rule: Code owns state and side effects, Verify owns evidence, Workflow owns coordination, Git and resources, Project Memory owns durable knowledge. Link to the owner instead of copying. Promote a rule to a global Skill only with evidence from distinct consumers or an explicit global preference; product-specific facts stay in their project.
- For a cross-project audit, group checkouts by verified repository and revision and review local differences separately. Extend an existing Skill or reference first, and check helpers, installers, validators and tests for superseded behavior before claiming a fix prevents recurrence.

## Create or revise a Skill

1. Choose the owner: a project Skill (`.claude/skills/<name>/` in the repository), a personal Skill (`~/.claude/skills/<name>/`), or a pack Skill (`plugin/skills/<name>/` in a pack repository).
2. Frontmatter: `name`, a `description` that leads with the key use case and names a neighbouring request it does *not* cover, optional `when_to_use`; add `disable-model-invocation: true` for Skills that must run only on request. Body under ~150 lines; detail in `references/`; executables in `scripts/` referenced via `${CLAUDE_SKILL_DIR}`.
3. Review routing by comparing one request that should select the Skill with a similar request owned elsewhere, and put the distinction in the description. Give the starter prompt a concrete input and observable result. Follow both routes to the consumer: the actual input, action and success check. For a stale rule, identify the file the session actually loads. A Skill release leaves global `~/.claude/CLAUDE.md` unchanged. For a [release handoff](../workflow-skill/references/work-handoffs.md#check-the-combined-result), compare the maintained entry, published revision, package and installed copy, and trace the first difference to its owner; if all match, check selection in a fresh session.
4. Validate: `claude plugin validate <plugin-or-skills-dir>`; measure cost with `claude plugin details <plugin>`; run the pack's tests.

## Install, update, uninstall the Qin packs

Each pack is an independent Git repository with its own installer; installation never touches Codex directories or global settings.

| Pack | Source | Installed as |
| --- | --- | --- |
| General | `~/Documents/ClaudeSkills/qin-claude-skills` | `~/.claude/skills/qin-claude-skills/` → plugin `qin-claude-skills@skills-dir` |
| Unity | `~/Documents/ClaudeSkills/qin-claude-unity-skill` | `~/.claude/skills/qin-claude-unity-skill/` → plugin `qin-claude-unity-skill@skills-dir` |

```text
python3 -B <source>/tools/install.py      # install or update from that checkout (backs up the previous install)
python3 -B <source>/tools/uninstall.py    # remove (backup kept; --purge-backups to delete them)
python3 -B <source>/tools/verify.py       # tests, link checks, plugin validation, installed-copy drift
python3 -B "${CLAUDE_SKILL_DIR}/scripts/skill_pack_status.py"   # installed versions, sources, drift, duplicates
```

Updates, rollback and uninstall leave the installed pack's local `Cache/` in place, including independent Git checkouts and user data, and a reinstallation reuses it. Changes take effect in new sessions (or `/reload-plugins`). Receipts and backups live in `~/.claude/qin-skill-packs/`. Inspect `~/.claude/skills` problems (duplicate names, broken links, shadowed plugins) with `skill_root_doctor.py` (read-only unless `--apply`); when a task meets duplicates or stale roots, apply the [directory repair workflow](references/skill-directory-repair.md) within its scope. Run installer, candidate and regression work in Workflow's registered runs and close them on success or failure.

## Upgrade for a new Claude Code version

When asked to "update Claude Skills", follow [the upgrade procedure](references/claude-skills-upgrade.md): check the installed Claude Code version, read the current official docs and changelog, compare capabilities with each pack's `docs/COMPATIBILITY.md`, adapt Skills, retire obsolete mechanisms, keep still-valid engineering rules, update tests and docs, run regression, then record it in the CHANGELOG.

The general pack keeps the ideas and the version of its Codex edition automatically: the first session of each day checks the Codex repository, verifies the merged result and installs it. When a session receives an open port, finish it as its `PORT.md` says. Check or run it with `python3 -B <source>/tools/codex_align.py status|run`.

## Release

Publish only when authorized. Before tagging: `tools/verify.py` passes, `plugin.json` version and the top CHANGELOG entry agree, docs match behavior. `claude plugin tag <plugin-dir>` creates a `{name}--v{version}` tag. Keep source free of private history, machine paths, vault contents and secrets. Remote repositories and pushes require the user's explicit request.
