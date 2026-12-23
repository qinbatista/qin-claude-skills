---
name: verify-skill
description: >-
  Verify a change, investigate a reported defect or check a delivered result by actually running it —
  choose the smallest real test, automated regression check or output readback, and distinguish observed
  failures from unverified risks. 实际执行验证、自动化测试、回归检查、交付质量控制。
when_to_use: >-
  After a code, config, data, install or UI change; before claiming something works; "test this",
  "make sure it works", regression checks, checking a reported finding, release validation.
---

# Verify

Keep scratch and tool caches in a registered project Cache run from the first write; run disposable test commands through Workflow's [disposable CLI directory](../workflow-skill/references/project-cache-artifact-policy.md#disposable-cli-working-directory) and confirm the run disappears on exit, including after a failure. Keep maintained tests with their source owner. When a check fails or cannot run, apply [Task Analyze's completion rule](../task-analyze-skill/SKILL.md#complete-action-requests).

## Pick the level

Select the smallest level that supports the claim:

1. Focused function or syntax/code-error check. Consequential behavior still needs real evidence.
2. The affected case in its actual runtime — **default**.
3. All related code, when a structural change affects multiple paths.
4. Full-system or release validation, only when requested or required by the release contract.

Before adding a maintained Python test or starting extended project testing, look for the project's testing Skill (`.claude/skills/testing-skill`, `skills/testing-skill` or `.agents/skills/testing-skill`) and read it. If none exists, create `.claude/skills/testing-skill` (or the project's declared Skill owner) with a map of purpose, level, relative script path, runner and owner before adding maintained tests. Audit tests by purpose before widening a run; merge duplicates and keep distinct compatibility and release coverage.

## Choose evidence

- **Simple edits:** read back the changed value and exercise the affected consumer when one exists.
- **Logic or structure:** exercise the behavior and its consequential failure boundary with focused existing tests or a small isolated case.
- **Data, scripts, APIs, installation:** a bounded real input, output readback or state query that proves the promised result.
- **API, client, push/release:** workflow acceptance — contracts, job completion, save/reopen, artifact generation, downloads and valid bytes; decode images and check documents. Report quality as unassessed unless review was requested.
- **UI/layout:** apply the [readable UI rules](../workflow-skill/references/readable-ui.md); inspect actual renders at desktop and narrow widths (or intended reading size for PDFs, reports, slides). Use the [UI problem index](references/ui-problem-index.md) and [visual rubric](references/visual-verification-rubric.md).
- **Large logs:** [bounded reading](../workflow-skill/references/text-and-log-reading.md), starting at the latest page.
- **Browser-based checks:** read and apply [Workflow's browser testing policy](../workflow-skill/SKILL.md#browser-testing).
- **Device tests:** prefer an available authorized physical device. If none is available, run the supported tests in a compatible Android emulator or iOS Simulator without asking or waiting for a device. Label the runtime scope and distinguish real provider callbacks from fake, test-network and store evidence.

Use one real path through the affected behavior or its actual output. Syntax checks, mocks and smoke tests diagnose; keep claims within their evidence. Prefer existing runtimes and focused checks, run them [quietly](../code-skill/references/skill-platform-compatibility.md) with captured output, and name the platform branches actually tested. Whole-application startup, full builds, exhaustive suites and external costs need user authorization. If broader verification needs authorization, complete the authorized implementation and available focused checks first, then state the specific evidence gap.

## Bind evidence to the actual target

Choose an observation that would differ if the change were missing. Identify the caller, workspace and version actually serving the request. For a routing rule, resolve a matching and a neighboring case to their owners. Bind material evidence to the source revision or hash, the served process or installed artifact, the effective configuration, the runtime and the environment. Source review and hashes prove only the source; mocks and synthetic fixtures cover only the modeled contract; prove a runtime claim through the affected consumer. Read effective configuration and delivered bytes through the final consumer, and bind each log, preview or receipt to that exact result. Report the actual surface (browser, desktop app, simulator, physical device, store package, provider backend). Verify each claimed stage at its owner, from build and installation through submission, backend completion and provider acceptance; for remote side effects read the authoritative resulting state. Exercise failure and ordering boundaries that could invalidate the fix ([state and side effects](../code-skill/references/state-and-side-effects.md)). Keep secrets out of evidence.

For an independent check in a clean context, delegate to the bundled `qin-verifier` subagent with the claim, the change and the acceptance criteria.

## Review a reported finding

For a [review handoff](../workflow-skill/references/work-handoffs.md#check-the-combined-result), give the reviewer the target, user request and constraints. Let them assess the change independently. Keep review-only work read-only.

Check the claim against the caller, input and affected revision. Report severity, location, impact and the smallest supporting observation. Distinguish reproduced failures from source-only risks. Prioritize likely regressions and credible high-impact failures such as data loss or duplicate charges. If the evidence contradicts a finding, explain why.

For an authorized fix, replay the failing case and a nearby valid case. For example, verify a retry creates one order and two distinct requests still create two. State missing inputs, skipped checks and scope limits. An incomplete review cannot support a clean verdict.

## Finish

Map each requirement to its evidence. For each outcome, record the input, expected observation and actual result, and include a case that would expose a plausible failure. Add cases only for an uncovered requirement or an observed failure, and run moved tests from their final path. Turn recurring code or agent failure modes into automated tests, linters or typed checks rather than new prose; empirical multi-replicate LLM ablations for agent-facing text follow [Optimization's blinded ablation workflow](../optimization-skill/references/agent-text-ablation.md). For a review, report supported findings and coverage limits. When changes are authorized, fix failures within scope here and rerun only the affected checks, including any required visual review.

Read back final bytes and references in their durable owner. Never promote verification videos, recordings, frame dumps, comparison GIFs or disposable screenshots into tracked `Documentation/`, `Delivery/` or `Outputs/` folders; keep review media in the task Cache and run `task_cache_cleanup.py audit-staged` before committing. After reporting each result, apply the [unit cleanup plan](../workflow-skill/references/project-cache-artifact-policy.md#plan-before-producing-files): release unused surfaces and scratch, and keep only active inputs, necessary recovery state and explicit user holds. Finish with [inline closeout](../project-memory-skill/SKILL.md#inline-closeout) and [Workflow's resource audit](../workflow-skill/references/ending-resource-audit.md). Report counts, failures, skips, cleanup and limits concisely.

Helpers: `scripts/task_verification.py` selects a bounded verification scope; `scripts/generate_test_pdf_report.py` and `scripts/render_example_card_image.py` produce reports only when a visual/PDF report is requested. [Report manifest](references/report-manifest.md) · [Task cleanup examples](references/task-cleanup-examples.md) for demonstrating automatic cleanup.
