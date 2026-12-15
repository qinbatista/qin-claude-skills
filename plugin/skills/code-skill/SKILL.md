---
name: code-skill
description: >-
  Write, repair, refactor or review code in any language using Qin's ownership, architecture and
  maintainability rules, with Python-specific rules and a style checker. 编码规范、架构设计、代码审查、重构、可维护性。
when_to_use: >-
  Implementing a feature, fixing a bug, refactoring, designing module structure, or "check / review
  this code". Skip exact lookups and running an unchanged command.
---

# Code

Applies to every local code change, including tests, scripts and temporary code. Domain Skills (for example the Unity pack) add their APIs and rules on top. Running an unchanged command or an exact read-only lookup skips this workflow. Briefly explain the intended result, acceptance criteria and implementation steps before detailed execution. Apply [Task Analyze's action completion rule](../task-analyze-skill/SKILL.md#complete-action-requests) through failure recovery. Keep scratch in the project Cache ([Workflow](../workflow-skill/SKILL.md#task-resources-and-cache)).

## Workflow

1. **Locate the owner.** Run the [project AI-index startup gate](../management-skill/references/project-ai-index.md) for the current project (reference projects skip it) and honor root and nested guidance. Route module → file → method or anchor ([code navigation](../management-skill/references/project-ai-index.md#code-navigation)). Recall [project memory](../project-memory-skill/SKILL.md) with the same project/module/file/symbol selectors; missing memory is a normal skip, and fresh source and current user instructions take precedence over it. Read the implementation plus the caller, callee, state and test contracts it needs — not every neighbor. For a defect, trace one failing input from the caller to the first incorrect state or output; expand only when that trace crosses an ownership boundary.
2. **Design the change** with the [code-writing philosophy](references/code-writing-philosophy.md): [place code by responsibility](references/code-writing-philosophy.md#place-code-by-responsibility), choose [method boundaries](references/code-writing-philosophy.md#choose-method-boundaries-deliberately) deliberately, and [write the minimum coherent change](references/code-writing-philosophy.md#write-the-minimum-coherent-change).
3. **Structural refactors** need their own approval unless already authorized: name the concrete coupling or duplicated flow, the proposed ownership and boundaries, how behavior is preserved, and a before/after acceptance check. Continue the scoped requested work meanwhile.
4. **Check.** Verify changed code in this active task with a real readback or behavior check at the smallest relevant boundary ([Verify](../verify-skill/SKILL.md)); fix failures before claiming completion. Update touched AI-index routes after moves, renames, deletions or logic changes.
5. **Report** changed behavior, evidence and remaining limitations. Project Memory's inline closeout then records durable architecture, module and method contracts; it does not verify or repair code. Workflow's [leftover check](../workflow-skill/references/ending-resource-audit.md) releases completed scratch.

## Review

For "review / check this code", read the target and its real callers, then report findings ranked by severity with `file:line`, the failing input or scenario, and the fix:

1. Correctness: wrong results, unowned async results (`_ = Task()`), accidental recursion, broken error/cancellation contracts, ordering and thread affinity.
2. State and side effects: caches, pooled objects, retries and configuration handoffs ([state and side effects](references/state-and-side-effects.md)).
3. Ownership and structure: logic outside its owner, forwarding wrappers, speculative fallbacks, parameter-heavy merges of independent contracts.
4. Resource and performance costs: unbounded memory, repeated work, handles and subscriptions left open.
5. Style per language rules and the checker below.

Report only findings you can support from the code; separate confirmed defects from questions. Fix them only when asked. Claude Code's built-in `/code-review` is a complementary diff reviewer; these rules decide what counts as a defect here.

## References

| Work | Read |
| --- | --- |
| Long source, build output or machine logs | [Bounded text and log reading](../workflow-skill/references/text-and-log-reading.md) |
| Python | [Python rules](references/python-rules.md) |
| UI, PDF/report layout or other visual presentation | [Coding approach and UI preferences](references/coding-approach.md) |
| Prompts embedded in code | [Prompt Skill](../prompt-skill/SKILL.md), then [prompt strings](references/prompt-generation.md) |
| Authorized parallel implementation | [Parallelization](references/parallelization.md) |
| Async results, pooled reuse, caches, configuration handoffs, external retries | [State and side effects](references/state-and-side-effects.md) |
| Helper scripts, subprocesses, tests, cross-platform execution | [Portable, quiet execution](references/skill-platform-compatibility.md) |

C# and Unity code: when `qin-claude-unity-skill` is installed, also follow its `unity-code-skill` C# rules and checker.

## Checks

- Python style on added lines: `python3 -B "${CLAUDE_SKILL_DIR}/scripts/code_rule_guard.py" --diff-from HEAD <changed-files>` alongside behavior checks.
- Helper/script portability: `python3 -B "${CLAUDE_SKILL_DIR}/scripts/skill_platform_check.py" --help`.
- Use focused tests, direct-reference checks or a small real fixture. Syntax checks and mocks diagnose; runtime claims need runtime evidence. Inspect rendered UI at desktop and narrow widths.
- Do not start the whole project or run a full build unless the user requests it. Avoid costly, destructive or external side effects for routine checks.

## Guardrails

Preserve public contracts, serialization, execution order, exceptions, cancellation and thread affinity unless the request changes them. Publish only when authorized.
