---
name: code-skill
description: >-
  Write, repair, refactor or review code in any language using Qin's ownership, architecture and
  maintainability rules: trace failures to their owner and preserve public contracts. Includes Python
  rules, a style checker and production Docker optimization with C++. 编码规范、架构设计、代码审查、重构、可维护性。
when_to_use: >-
  Implementing a feature, fixing a bug, refactoring, designing module structure, "check / review
  this code", or a maximally optimized production Docker service. Skip exact lookups and running an unchanged command.
---

# Code

Applies to every local code change, including tests, scripts and temporary code. Domain Skills add their APIs and rules on top. An unchanged command or exact read-only lookup skips this workflow. Name the caller, observable result and implementation steps before detailed execution. Follow [Task Analyze](../task-analyze-skill/SKILL.md#complete-action-requests) through recovery. Keep scratch in the project Cache from its first write ([Workflow](../workflow-skill/SKILL.md#task-resources-and-cache)) and run disposable commands in its [registered CLI directory](../workflow-skill/references/project-cache-artifact-policy.md#disposable-cli-working-directory). Before editing a Git repository, check [branch ownership](../workflow-skill/references/git-delivery.md#git-branch-ownership) and follow Workflow's [Git rules](../workflow-skill/SKILL.md#git) for each saved unit.

For every task, start independent work in parallel by default. Use the highest useful concurrency within available CPU, memory, storage, network and provider limits. As soon as one item is ready, start its dependent steps while other items continue. Serialize only actual dependencies, conflicting writes and required approvals. Apply [parallelization](references/parallelization.md) to both task execution and the code you change.

## Workflow

1. **Locate the owner.** Run the [project AI-index startup gate](../management-skill/references/project-ai-index.md) for the current project (reference projects skip it) and honor root and nested guidance. Route module → file → method or anchor ([code navigation](../management-skill/references/project-ai-index.md#code-navigation)). Recall [project memory](../project-memory-skill/SKILL.md) with the same project/module/file/symbol selectors; missing memory is a normal skip; fresh source and current user instructions take precedence. Read the implementation plus only the caller, callee, state and test contracts it needs. For a defect, trace one failing input from the caller to the first incorrect state or output; expand only when that trace crosses an ownership boundary.
2. **Design the change** with the [code-writing philosophy](references/code-writing-philosophy.md): [place code by responsibility](references/code-writing-philosophy.md#place-code-by-responsibility), choose [method boundaries](references/code-writing-philosophy.md#choose-method-boundaries-deliberately) deliberately, and [write the minimum coherent change](references/code-writing-philosophy.md#write-the-minimum-coherent-change).
3. **Structural refactors** need their own approval unless already authorized: name the coupling or duplicated flow, proposed ownership, how behavior is preserved and a before/after check. Continue the scoped requested work meanwhile.
4. **Check.** Verify changed code in this active task with a real readback or behavior check at the smallest relevant boundary ([Verify](../verify-skill/SKILL.md)); resolve in-scope failures before claiming a fix. New maintained Python tests follow Verify's [test levels](../verify-skill/SKILL.md#pick-the-level). Update touched AI-index routes after moves, renames, deletions or logic changes.
5. **Report** changed behavior, evidence and remaining limitations. Project Memory's inline closeout records durable contracts; it does not verify or repair code. Workflow's [leftover check](../workflow-skill/references/ending-resource-audit.md) releases completed scratch.

## Review

For "review / check this code", read the target and its real callers, then report findings ranked by severity with `file:line`, the failing input or scenario, and the fix:

1. Correctness: wrong results, unowned async results (`_ = Task()`), accidental recursion, broken error/cancellation contracts, ordering and thread affinity.
2. State and side effects: caches, pooled objects, retries and configuration handoffs ([state and side effects](references/state-and-side-effects.md)).
3. Ownership and structure: logic outside its owner, forwarding wrappers, speculative fallbacks, parameter-heavy merges of independent contracts.
4. Resource and performance costs: unbounded memory, repeated work, handles and subscriptions left open.
5. Style per language rules and the checker below.

Report only supported findings with their impact; separate defects from questions. A review does not edit. For an authorized fix, keep the failing input as a regression test when feasible. For a [split fix](../workflow-skill/references/work-handoffs.md#define-one-assignment), name the shared contract and verify affected callers after integration (a parser fix that preserves zero still handles a missing value).

## References

For Docker work requiring both production use and maximum optimization, follow the [C++ template](references/production-docker.md).

| Work | Read |
| --- | --- |
| Long source, build output or machine logs | [Bounded text and log reading](../workflow-skill/references/text-and-log-reading.md) |
| Python | [Python rules](references/python-rules.md) |
| UI, PDF/report layout or other visual presentation | [Coding approach and UI preferences](references/coding-approach.md) |
| Prompts embedded in code | [Prompt Skill](../prompt-skill/SKILL.md), then [prompt strings](references/prompt-generation.md) |
| Independent work, downloads and processing | [Parallelization](references/parallelization.md) |
| Async results, pooled reuse, caches, configuration handoffs, external retries | [State and side effects](references/state-and-side-effects.md) |
| Helper scripts, subprocesses, tests, cross-platform execution | [Portable, quiet execution](references/skill-platform-compatibility.md) |

For other languages, use the [installed Skill routing guide](../task-analyze-skill/references/global-skill-routing.md) to find their writing rules and source checkers. For C# and Unity, also follow `unity-code-skill` when `qin-claude-unity-skill` is installed.

## Checks

- Python style on added lines: `python3 -B "${CLAUDE_SKILL_DIR}/scripts/code_rule_guard.py" --diff-from HEAD <changed-files>`.
- Helper/script portability: `python3 -B "${CLAUDE_SKILL_DIR}/scripts/skill_platform_check.py" --help`.
- Use focused tests, direct-reference checks or a small real fixture. Syntax checks and mocks diagnose; runtime claims need runtime evidence. Inspect rendered UI at desktop and narrow widths.
- Do not start the whole project or run a full build unless the user requests it. Avoid costly, destructive or external side effects for routine checks.

## Guardrails

Preserve public contracts, serialization, execution order, exceptions, cancellation and thread affinity unless the request changes them. Publish only when authorized.
