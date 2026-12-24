---
name: optimization-skill
description: >-
  Optimize code performance, workflows and token/context cost; audit and prune agent instructions and
  Skills; plan repeatable local checks; and prove each gain with matched measurements or blinded
  ablation. 性能优化、工作流优化、Token 优化、指令精简与效果验证。
when_to_use: >-
  "Make this faster / cheaper / use less memory", reducing context or token use, shrinking CLAUDE.md
  or Skills, comparing before/after, or turning a repeated manual procedure into one local command.
---

# Optimization

Optimize only the requested code, prompt, Skill or process. Keep benchmarks, fixtures, reports and tool caches in a registered project Cache run ([Workflow](../workflow-skill/SKILL.md#task-resources-and-cache)). Identify the requested gain, baseline and behavior to preserve before detailed work. Use current evidence and scoped [project memory](../project-memory-skill/SKILL.md). Store only explicitly global preferences globally.

## Run repeatable work locally

For repeatable tests, diagnostics or other multi-step work with explicit inputs and checkable results, prefer one local command using an existing runner, CLI or script. Add a small parameterized helper in the owning project or Skill only when authorized and justified by reuse; keep one-run adapters in task Cache. Document the command, inputs, output and failure signal, and run it here with a representative input. For a routing change, replay the same requests against both versions and check missed matches, unintended matches and whether the right consumer receives the instructions.

## Workflow

1. Identify the owner, output and behavior to preserve — order, side effects, cancellation, failures, public contracts. Capture a representative baseline for any performance or preservation claim.
2. Make the smallest useful authorized change, applying the code or prompt rules and [Management's authoring rules](../management-skill/SKILL.md#authoring-rules) for Skill revisions.
3. Verify with identical inputs and the smallest real comparison or readback. Use an independent reviewer (the `qin-verifier` subagent) for complex or high-risk changes. Whole-project startup or builds require a request.
4. Report verified results, measured gains and limits. Finish testing, repair and measurement in the active task, then use [Project Memory's inline closeout](../project-memory-skill/SKILL.md#inline-closeout) and [Workflow's resource audit](../workflow-skill/references/ending-resource-audit.md).

## Measure

- Compare outputs and the relevant behavior first: order, side effects, errors and cancellation.
- Comparable inputs, scope, configuration and acceptance criteria on both sides; repeated, preferably alternating trials for speed or cost claims.
- End-to-end time and resource use, including retry overhead; component timings only explain the totals. For parallel changes, keep deterministic collection and isolated writes and measure the critical path.
- Measure text size, token use and runtime separately. Count cached input and reasoning output separately without double-counting.
- For a [benchmark handoff](../workflow-skill/references/work-handoffs.md#check-the-combined-result), bind baseline and candidate to the same input, environment and correctness check. If only the candidate used a warm cache, repeat under matched conditions. Report a missed budget with both values and units, and keep the original threshold unless the user changes it.
- State any missing comparison or independent verification. Do not start unrelated infrastructure to fill an evidence gap.

## Unity package size

For the size of an empty Unity player or how much a package adds on iOS, Android and WebGL (包体大小), read the [measured sizes](references/unity-package-size.md) before building anything.

## Token and context cost (Claude Code)

| Question | Measure with |
| --- | --- |
| Always-on cost of a plugin's Skills, agents and hooks | `claude plugin details <plugin>` (projected always-on and per-invoke tokens) |
| What fills the current context | `/context`; `/skill-doctor` for Skill usage and listing cost |
| Size, broken links and duplicate rules in instruction files | `python3 -B "${CLAUDE_SKILL_DIR}/scripts/agent_text_eval.py" inventory <repo-root>` |
| Skill structure, repetition and tool candidates | `python3 -B "${CLAUDE_SKILL_DIR}/scripts/skill_optimizer.py" scan|audit|verify <path>` |
| Installed Skill catalogue health | `python3 -B "${CLAUDE_SKILL_DIR}/scripts/audit_global_skills.py" --help` |

`skill_optimizer.py` resolves a `<skill>/`, `$SKILL_DIR/`, `${SKILL_DIR}/` or `${CLAUDE_SKILL_DIR}/` prefix to the entry directory; it verifies Python in memory and binds AppleScript compiler scratch to the current project's `Cache/temp-*`.

Levers, in order: delete text that restates code or types; convert enforceable rules into checks; move detail from `SKILL.md` into linked references; tighten descriptions (key use first, they are truncated in the listing); set `disable-model-invocation: true` for Skills that should run only on request; let hooks print nothing when there is nothing to report.

## Audit and ablate agent-facing text

For auditing or shrinking CLAUDE.md, AGENTS.md, Skills, rules or spec docs, follow [agent-text audit and blinded ablation](references/agent-text-ablation.md):

1. `agent_text_eval.py inventory <repo-root>` — sizes, broken links, duplicate rules. Compare source, package and active (installed) entry. Check each trigger, its nearest competing request and the result a consumer can observe. Classify every claim: restates code (delete), mechanically enforceable (convert to a check first, verify it rejects a violation, then delete the prose), or irreducible judgment (keep only if concise).
2. Try one broad instruction at a time on the same tasks and settings. Remove duplication and code restatements before any ablation. Preserve project conventions, permission boundaries and required output formats.
3. For the remaining text, and only with external-cost authorization for live runs: pre-register a prune rule; prepare isolated conditions that differ only in agent-facing text (`prepare-conditions`); run at least three isolated `claude -p` replicates per condition with user settings and plugins disabled; audit transcripts (`audit-transcript`), blind outputs (`blind`) and grade with automated probes plus a separate judge model.
4. Score with `scorecard`, report never-opened docs and where text helped or hurt, and report untested behavior separately. A smaller file alone proves only a size change. Delete text that fails the pre-registered rule within scope and convert recurring failures into tests or lints.

## Guardrails

Preserve untested judgment calls and unrelated behavior unless the user changes the goal or authorizes enforce-first replacement and pre-registered pruning; replacing prose with an equivalent verified check preserves behavior. Leave incidental optimization ideas out of the current task. Publish only when authorized.
