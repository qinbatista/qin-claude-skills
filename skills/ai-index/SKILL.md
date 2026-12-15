---
name: ai-index
description: Route qin-claude-skills maintenance to its eight plugin Skill owners, pack release tooling, project testing map and focused operating rules; maintain this repository's concise root contract.
---

# qin-claude-skills AI index

Start with `python3 -B plugin/skills/management-skill/scripts/project_ai_index.py route --project-root .` to read only the compact module menu. Select `--module ID`, then `--target TARGET` to read the current method or bounded key-line fragment. [index.json](index.json) owns the maintained metadata; do not load the whole manifest for routine navigation. For every local code edit, including tests, use [code navigation](../../plugin/skills/management-skill/references/project-ai-index.md#code-navigation), exact-scope memory and only necessary related contracts. Reuse unchanged context and refresh touched targets after edits. `plugin/skills/` holds the shipped Skills; this index is project-only and is never installed or bundled into the plugin.

For Skill selection or overlap, start with [Management](modules/management.md) and check the nearest competing route. For an installed-copy mismatch, compare the source with its [pack release](modules/pack-release.md) and run the [release checks](modules/testing-release.md).

Choose shared rules by the action.

| Action | Read |
| --- | --- |
| Source changes, installation, Git delivery or release | [Repository and assets](rules/repository.md) |
| Creating/moving code, instructions or routes | [Structure](rules/structure.md) |
| Tests, evidence or release acceptance | [Verification](rules/verification.md) |
| Task coordination, writes, tools or cleanup | [Execution and resources](rules/execution.md) |
| Recall, durable knowledge or Ending | [Memory and Ending](rules/memory.md) |

Use Management's [automatic project AI index](../../plugin/skills/management-skill/references/project-ai-index.md) at start/resume and before delivery. Every task that changes this project must update relevant index guidance or metadata to reflect the actual change, then validate and read it back. Follow [AI Index Compression](../../plugin/skills/management-skill/references/project-ai-index.md#ai-index-compression) when inspection or apply reports it due. Repair missing routes with a bounded lookup and verified anchor; follow dependencies only for their stated reason.

Keep detailed policies in their linked owning Skill. This map records stable responsibilities. Its [Cache management](cache/README.md) sub-index is the bounded operational exception: stable owners plus ignored current.json, replacing current rows rather than keeping task history. Repeated unrelated context is evidence to explain a proposed module split; source restructuring still needs the user's direction. Preserve existing scoped guidance and user decisions.
