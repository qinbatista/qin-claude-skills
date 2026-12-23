---
name: workflow-skill
description: >-
  Use for any Git repository edit: scoped commits, pulls, pushes, branch merges, rebases, pull requests
  and remote verification, with linear history. Coordinate branches and worktrees, parallel assignments
  and long-running monitoring, and manage task
  resources — project Cache/temp-* scratch, temporary files, processes and cleanup across projects.
  Git 工作流、并行任务、临时文件与资源清理。
when_to_use: >-
  Git commits, branches, pulls, merges, rebases, conflicts, push or landing a pull request; running parallel or background work;
  supervising long jobs; allocating or cleaning scratch, Cache or temp files; "clean up Cache on all
  projects".
---

# Workflow

Apply [Task Analyze](../task-analyze-skill/SKILL.md) for naming, the opening brief and [action completion](../task-analyze-skill/SKILL.md#complete-action-requests) through verification and delivery. Track actual Skill use across branches for [one final report](../task-analyze-skill/SKILL.md#mandatory-visible-skill-reporting).

Scripts live in `${CLAUDE_SKILL_DIR}/scripts/` (Python 3.9+, run with `python3 -B`). Pass the project root and a task id; in Claude Code use `--task-id "${CLAUDE_CODE_SESSION_ID}"` unless the task has its own key.

## Task resources and Cache

Task completion includes releasing what the task acquired. Before writing payloads, make the [unit cleanup plan](references/project-cache-artifact-policy.md#plan-before-producing-files): purpose, what is deleted, final destinations, and any exact retained input with its consumer and end condition. Default to releasing all scratch; no shared pools, convenience backups or speculative copies.

- **Allocate** fresh producer-owned scratch per request or test/build/package unit: `task_artifact_paths.py --project-root ROOT --task-id ID --create` → `ROOT/Cache/temp-<task>-<run>/`. Every generic temporary file, CLI test directory, command output, screenshot or recording without a declared destination goes there — never into ad-hoc `Delivery/`, `Outputs/`, `Recordings/` or `Documentation/GameplayReview/` folders. Reserve `Cache/remote-*` for exact files in a Git-tracked contract with a lasting consumer and a verified synchronization route. Default uncertain output to `temp-*`. Keep each project's output and tests in its own Cache; a requested generator's required Cache is in scope.
- **One-off commands**: `task_artifact_paths.py --project-root ROOT --task-id ID --exec PROGRAM ARG...` runs in a registered run with TMP/TMPDIR, XDG, pip and npm caches bound to it and removes it on exit ([disposable CLI directory](references/project-cache-artifact-policy.md#disposable-cli-working-directory)).
- **Retries** use the allocator's [continuation command](references/project-cache-artifact-policy.md#separate-executions-and-continuation) with the exact previous run.
- Claude Code's own scratchpad is fine for conversation-only notes that belong to no project; project work keeps scratch in the project Cache so cleanup tools can find it.

## Cleanup

Run the [cleanup checkpoint](references/cache-cleanup.md#local-index-and-executable-checkpoints) at task start, [before each new request or work unit](references/task-resource-lifecycle.md#task-transition-cleanup-checkpoint), at delivery and at finish. Reclaim confirmed unused predecessors before new scratch, builds, packages or tests under the [standing authorization](#boundaries). A blocked resource stays pending while independent work continues.

```text
python3 -B "${CLAUDE_SKILL_DIR}/scripts/task_cache_cleanup.py" checkpoint --project-root ROOT --task-id ID --phase start --apply
python3 -B "${CLAUDE_SKILL_DIR}/scripts/task_cache_cleanup.py" checkpoint --project-root ROOT --task-id ID --phase delivery --current-run RUN --apply
```

- At the current project's start and finish, read its AI-index `cache/README.md` and optional `cache/owners.json`. After cleanup, run Management's `project_ai_index.py cache --project-root ROOT --apply` so the bounded ignored `cache/current.json` lists only current entries. Reference lookups skip cleanup and inventory writes.
- Process explicit owners first, then completed or obsolete runs and resumable deletions, then the oldest heartbeat. Resolve retention gaps and repair in-scope producers of obsolete or misnamed entries.
- Hand off requested final files to their real owner outside scratch first. Release consumed packages, exports, worktrees and intermediates through their native owners before delivery cleanup. After each verified and reported result, run the `delivery` checkpoint immediately and read back absence.
- Preserve only explicitly requested review/reuse deliverables, exact active or recovery inputs, and holds the user requested in conversation. Never mark a run retained because media was shown in chat, for generic reuse or as a backup. Release a hold through its owner after the user ends it.
- Abandoned runs of other tasks become eligible after 24 idle hours (newest heartbeat or descendant change) and fresh consumer checks. Resume an interrupted deletion only from its unchanged original proof.
- Before each commit: `task_cache_cleanup.py audit-staged --project-root ROOT`. `Cache/`, `Delivery/`, `Deliver/`, `Recordings/`, `Outputs/` and `Documentation/GameplayReview/` stay unstaged unless the user explicitly asks to commit an exact binary.
- Close everything else the task opened — processes, background shells, browser tabs, worktrees, simulators — through its owner ([resource lifecycle](references/task-resource-lifecycle.md#clean-up-each-step)), then run the [leftover check](references/ending-resource-audit.md#check-and-reclaim-task-leftovers) before reporting completion.
- Requested multi-project or whole-computer Cache cleanup: follow [Cache cleanup](references/cache-cleanup.md#select-the-requested-scope). Enumerate exact runs and consumers within the requested scope; release only confirmed disposable Skill-generated support, including eligible legacy `Cache/temp-*`, and preserve resources with live consumers.

## Git

Before editing any Git repository, check [branch ownership](references/git-delivery.md#git-branch-ownership). Read [Git delivery](references/git-delivery.md) for the operation at hand. A request to merge means integrating the changes with linear history, by rebase and fast-forward. The essentials:

- **Delivery policy per repository.** Choose it before branching or committing. A team workflow applies only where the user or the project's guidance assigns it to this repository. Otherwise follow this Skill and the repository's declared destination. ([Branch ownership](references/git-delivery.md#git-branch-ownership))
- **Branch from a fresh base.** New task branches and worktrees start at the SHA freshly fetched from the project's designated upstream base, otherwise upstream `master` (or the declared primary `main`), verified against `git ls-remote`. Existing work continues on its own branch. Default to the primary checkout when no active writer overlaps your paths; never create redundant branches or worktrees. ([Branch ownership](references/git-delivery.md#git-branch-ownership))
- **Immediate local commits.** Commit each coherent, verified unit of an authorized Git change locally as soon as it is saved, after auditing the staged paths. Report the commit ID. At start, resume and closeout, inspect the working tree, index and outgoing commits, even on a clean tree. ([Details](references/git-delivery.md#immediate-local-commits))
- **Linear history.** Fast-forward upstream-only updates; replay only unpublished local commits with `rebase --no-autostash --no-rebase-merges`; never create merge commits or force-push as ordinary recovery. Check the outgoing range with `scripts/check_linear_history.py` before a push. Land every pull request by rebase only (`gh pr merge --rebase`); when the user merges in the browser, tell them to pick **Rebase and merge**. Undo or straighten a mistaken landing without a trace, never with a revert or merge commit. ([Linear updates](references/git-delivery.md#linear-local-updates), [Undo a mistaken landing](references/git-delivery.md#undo-a-mistaken-landing))
- **Push** only when the user asked for delivery or the project declares push-on-verify; otherwise report the verified unpushed commits. Push the checked SHA to the exact permitted ref, never directly to a protected integration base. After every push, confirm the live remote tip with `check_linear_history.py --verify-remote REMOTE refs/heads/BRANCH`; a local commit, clean status or cached tracking ref does not prove delivery, and a pending push is never reported as delivered. Push permission alone never authorizes merging a PR, force-pushing or deploying.
- **Close merged work.** Once a task branch is merged and verified, remove its worktree, local branch, tracking ref and published head (lease-protected) in the same task, then read back `git worktree list` and `git branch`.
- Recover stopped merges, rebases and stash restores in this task ([Resolve conflicts](references/git-delivery.md#resolve-integration-conflicts)).

## Keep work moving

Start ready independent work through parallel tool calls, background commands or authorized subagents. For [parallel assignments](references/work-handoffs.md#define-one-assignment), separate writable paths, agree on a shared acceptance check and give integration to one owner. Two modules that regenerate the same manifest share a writer. Serialize prerequisites, shared mutations and authorization. Prepare downstream work during waits and [check the combined result](references/work-handoffs.md#check-the-combined-result) before releasing active inputs.

Prefer completion events (background-task notifications, Monitor) over polling. Use bounded checks with backoff while independent work proceeds. If a check budget expires or a client stays stale, record the job, latest authoritative state and next recovery action. Continue through service status, a supported wait or another viable recovery path. After a timeout, look up the original request by its job ID, commit or output identity. Resume an accepted job. Retry a write only after confirming it did not land or establishing that the same request can be replayed safely. Apply Task Analyze's blocker rule once no useful authorized action remains.

An authoritative receipt proves submission. If submission is the goal, allow one immediate and one bounded final readback. For backend completion, follow the job to its authoritative final state and verify its output. Start dependent work when its own evidence and authorization requirements are met. Release status tabs once another verified route supplies the result.

## Monitor mode

For requested monitoring or work needing ongoing supervision, follow [Monitor Mode](references/monitor-mode.md): this session stays the monitor; workers are background subagents or sessions for independently owned modules only. Check at least every five minutes or on completion events, steer only on concrete deviations, and verify the agreed result before closing supervision.

## Other surfaces

- Long text, build output and logs: [bounded reading](references/text-and-log-reading.md) — start at the last page of chronological logs and search specific terms with bounded context.
- UI and visual presentation, including websites, PDF reports, documents and slide presentations, even without code changes or when another Skill renders or exports: [readable UI rules](references/readable-ui.md).
- Image generation, edits or batches: [image generation and closure](references/image-generation.md).
- Browser tests: [Browser testing](#browser-testing).
- Run scripts and tests quietly without stealing focus ([portable, quiet execution](../code-skill/references/skill-platform-compatibility.md)); open a terminal, browser, report or app only when asked to show it.

## Browser testing

For any browser-based test, prefer the built-in browser pane the session provides (in the Claude desktop app). Use a named external browser only when the user explicitly requests that browser. If the built-in browser is unavailable, record that limitation and do not silently switch browsers or present a fallback as equivalent evidence. Keep task-created browser surfaces hidden unless the user asks to show them; retain user-opened and shared surfaces.

## Boundaries

Preserve unrelated work, agent-client storage and active, shared or user-opened resources. Obtain authorization for actions outside scope and messages to others. Report results with evidence and name any remaining owner and reason.

Standing authorization covers disposable task Cache, verified download duplicates and cloud files this task generated. Check exact ownership and consumers, hand off required outputs, use the provider's normal recovery flow and read back cleanup. Preserve originals, deliverables, active or shared resources and unrelated files. When a higher-priority rule or the host requires confirmation for an irreversible deletion, ask only for that batch, reuse an unchanged confirmation and report blocked targets.
