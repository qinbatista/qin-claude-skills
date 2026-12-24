# Optimization

Start at [SKILL.md](../../../plugin/skills/optimization-skill/SKILL.md). [skill_optimizer.py](../../../plugin/skills/optimization-skill/scripts/skill_optimizer.py), [audit_global_skills.py](../../../plugin/skills/optimization-skill/scripts/audit_global_skills.py), and [agent_text_eval.py](../../../plugin/skills/optimization-skill/scripts/agent_text_eval.py) are the relevant helper entry points; select the one matching the requested audit/optimization. Menu-path hints use the menu text from the instruction and work across applications.

For auditing, pruning, or ablating unstructured agent-facing text (`CLAUDE.md`, `AGENTS.md`, Skills, `.cursor/rules`, spec Markdown), follow [agent-text-ablation.md](../../../plugin/skills/optimization-skill/references/agent-text-ablation.md) with `agent_text_eval.py` (`agent-text-eval-inventory`, `agent-text-eval-blind`, `agent-text-eval-scorecard`): enforce mechanically checkable rules in types/lints/tests first, delete dead prose, isolate clean A/B/C commits in project Cache, audit transcripts for unread docs and leaks, blind diffs before separate-model judging, and apply pre-registered prune rules.

For a Skill entrypoint audit, compare discovery triggers, required steps, exceptions, permissions, evidence and owner links before and after. Use `skill_optimizer.py verify` for each affected Skill's references and scripts, and the [release checks](testing-release.md) for source and installed-copy acceptance when delivering the pack.

For repeatable tests, diagnostics, and multi-step work, select and verify a local command during task design. Reuse existing runners and scripts before considering a maintained helper. [Local execution guidance](../../../plugin/skills/optimization-skill/SKILL.md#run-repeatable-work-locally)

[unity-package-size.md](../../../plugin/skills/optimization-skill/references/unity-package-size.md) is a short copy of the Unity pack's `unity-code-skill/references/package-size.md`. Change the Unity pack first and keep both equal.

Keep changes within the requested scope. Preserve order, side effects, cancellation, failures and public contracts. Capture comparable baseline/output evidence for claimed gains; fewer words or repetition alone does not justify broader changes. One-off measurements use the current project Cache, and Ending never benchmarks or repairs the product. `validate_script` checks Python in memory and puts native AppleScript compiler output in an explicitly bound project Cache task run.

Tests live in `plugin/skills/optimization-skill/tests/` and the [project registry](../../../.claude/skills/testing-skill/SKILL.md). Use Management for Skill ownership/consolidation and Verify for measured acceptance. Load Code or Prompt only when that actual source type is affected.
