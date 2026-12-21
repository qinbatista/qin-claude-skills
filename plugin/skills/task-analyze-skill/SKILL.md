---
name: task-analyze-skill
description: >-
  Start, resume or close project work. Identify the requested outcome, constraints and acceptance
  evidence, plan the steps, recover an interrupted task from evidence, and carry authorized actions to
  verified delivery with a final Skills and Memory report. 任务分析、验收标准、恢复未完成任务、任务收尾。
when_to_use: >-
  Multi-step project requests, vague requests that need scoping, "continue / resume the previous
  task", "what is left", or closing out a task. Skip for one-line lookups and unchanged commands.
---

# Task Analyze

Entry point for project work. The other Qin Skills link here for scope, completion and the final report. Pick domain Skills from the [routing table](references/global-skill-routing.md).

## Start or resume

1. **Current project.** Identify it from the user's main work scope, not the working directory alone. Reading another repository, dependency or document makes it a *reference*: no index prompts, writes or memory maintenance there. Only an explicit change of main project changes the scope.
2. **Project guidance first.** Follow CLAUDE.md, AGENTS.md and nested rules. When the project has an AI index (`skills/ai-index/SKILL.md`, else `.agents/skills/ai-index/SKILL.md`), read it and follow its routes before broad searching. Without one, offer once per session to create it and wait for consent before first creation; see [Management](../management-skill/SKILL.md#project-ai-index). Repair or extend an existing index without asking again.
3. **Recall memory** with [Project Memory](../project-memory-skill/SKILL.md) using the project, module, file or symbol you are about to touch. A miss is a normal skip. Fresh source and current instructions win over memory.
4. **Resume from evidence, not from a summary.** Rebuild the state from `git status`, `git log`, branches, worktrees and stashes; task Cache receipts (`Cache/temp-*`); the project memory's open issues and next steps; and the session transcript when it is available (`claude --resume`). List what is done, what is verified, and what remains, then continue the first unfinished step.

## Complete action requests

Distinguish a question, a review and a requested change. "Is this feasible?" calls for an assessment. "If it is feasible, implement it" includes the change and verification. Before a [handoff](../workflow-skill/references/work-handoffs.md#define-one-assignment), carry forward the user's exclusions and identify the observation that would prove each requested result.

State the concrete final result, what will prove it, and any required delivery before detailed execution. Say whether it is feasible given the known prerequisites. Include steps, qualitative difficulty, known models and real dependencies. Use one sentence for simple tasks. Name each parallel branch and where it joins. Say "inherited" or "model ID not exposed" when appropriate. Keep the steps in the native task list and update it as you go.

For repeatable work, choose a [local check](../optimization-skill/SKILL.md#run-repeatable-work-locally) with fixed inputs and an observable pass condition. For open-ended work, use the requested quality criteria and any stated time or cost limit.

An action request authorizes its necessary in-scope steps. Carry out every technically viable step within that authority. Use evidence and reasonable reversible assumptions to resolve routine choices without asking. Ask only for indispensable input, a decision only the user can make, or required authorization. When a follow-up narrows scope, remove excluded targets from pending reads, edits and delivery. Keep the original goal for the rest. Ask for the exact dependency once and continue independent work while waiting.

After a failure, diagnose the cause, repair it within scope, and retry the affected step or use another authorized approach. Use [Workflow's ready-work policy](../workflow-skill/SKILL.md#keep-work-moving) for external dependencies. Take the next useful action after failed attempts, unverified outcomes and expired check budgets. Share verified milestones and material changes. Never use an interim update to list unfinished work or hand back a step you can perform.

Before ending, check every requested outcome against actual evidence, including verification and delivery. Continue on every unmet requirement that still has a viable authorized path. End after verified completion, a user stop, or when relevant attempts or authoritative evidence show no further useful authorized work. Lead with verified results. State a blocker's exact cause and minimum external change needed. Keep the acceptance criteria unless the user changes them. Report only supported results.

## Mandatory visible Skill reporting

Record each exact Skill name actually used, the step or action and the reason in task context. Count Skills you read and applied, including Skills invoked automatically from their description. Delegated branches (subagents) return the same details. Give one combined inventory in the final response, including partial, failed or paused outcomes. Identify planned but unused, missing or unreadable Skills separately. If none applied, report `Skills: none` and why. Check for omissions and report outward actions and results without private chain-of-thought.

In the same final response, include **Memory used**. For each distinct entry that informed work, give project → module → file → function or symbol as available, the recall identifier and the decision or action it supported. Preserve this record across compaction and delegated branches under [Project Memory's evidence rules](../project-memory-skill/references/project-knowledge.md#report-memory-used). If none informed work, report `Memory used: none` and the reason.

## Correct task names

When the host offers a session-title control, name a session at most once. A creation title, user-chosen title or earlier confirmed rename uses that allowance; preserve the current title unless first naming is demonstrably pending. Use the shortest clear noun phrase for the main module, system, component or file, usually one to four words, such as `WeatherManager`, `Pantone Helper` or `BOM System`. Prefer exact identifiers; omit actions, status and request descriptions. Read back the result. Rename a titled session only when the user explicitly asks.

Resolve unambiguous spelling errors in function, feature or task names from authoritative source or context. Use the verified name in titles, plans, updates, labels and results. Clarify only ambiguous targets. Preserve literal quotations, data, proper names and exact identifiers. Show original spelling only for an exact reference or diagnostic.

## Carry out the task

- Run [Workflow's cleanup checkpoint](../workflow-skill/references/task-resource-lifecycle.md#task-transition-cleanup-checkpoint) before each request or work unit, at delivery and finish. Reclaim confirmed disposable completed or obsolete support; repair in-scope Cache naming violations.
- Before implementation, make [Workflow's unit cleanup plan](../workflow-skill/references/project-cache-artifact-policy.md#plan-before-producing-files). Keep support in project Cache from its first write, including delegated output and tool caches. [Release task resources](../workflow-skill/references/task-resource-lifecycle.md#clean-up-each-step) when each step finishes.
- Before any repository edit, select [the repository's delivery policy](../workflow-skill/references/git-delivery.md#git-branch-ownership) and follow [Workflow's Git rules](../workflow-skill/SKILL.md#git). [Linear updates](../workflow-skill/references/git-delivery.md#linear-local-updates) apply to merges as well as pulls and pushes. Announce the branch and upstream. Check for uncommitted and unpushed task commits at start, resume and finish, even on a clean tree. After a push, verify the remote tip or report the pending commit and blocker. Honor explicit read-only, hold, local-only and no-push scope.
- Start independent work promptly (parallel tool calls, subagents with disjoint writes) and join only when outputs are needed. Use [Monitor Mode](../workflow-skill/SKILL.md#monitor-mode) for supervision or repeated verification.
- [Verify](../verify-skill/SKILL.md) consequential changes here at the smallest real boundary.
- When AI-index inspection reports `compression.status: due`, follow [AI Index Compression](../management-skill/references/project-ai-index.md#ai-index-compression). Reconcile concise root guidance (CLAUDE.md or AGENTS.md) when a change needs it.

## Close out

For every identifiable project task, including questions and investigations, finish in this session: update the AI index for project changes, record durable facts with [Project Memory's inline closeout](../project-memory-skill/SKILL.md#inline-closeout), and release task resources ([Workflow](../workflow-skill/SKILL.md#cleanup)). Honor read-only, no-delete and hold limits and first-index consent. Read back each outcome and report real skips or pending causes. Then give the [Skill and memory report](#mandatory-visible-skill-reporting).
