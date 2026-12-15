# Structure and instruction ownership

Each Skill folder under `plugin/skills/` owns one reusable responsibility. Read its selected module route for actual entry files; do not place product-specific implementations in a pack Skill. The project testing Skill owns the registry, while each Skill keeps its clean-clone tests in its own `tests/` and pack-level checks stay in `tests/`.

Apply [Management's authoring rules](../../../plugin/skills/management-skill/SKILL.md#authoring-rules): preserve intent and authorization, reuse the existing owner, keep deterministic mechanics in reusable code, and remove superseded or duplicate procedures. Link authoritative policies rather than copying whole Skills. Keep concise module/system/component/file names for chats under [Task Analyze](../../../plugin/skills/task-analyze-skill/SKILL.md#correct-task-names).

All local code edits, including tests, use reviewed module/file/method targets and necessary logic-chain links under [code navigation](../../../plugin/skills/management-skill/references/project-ai-index.md#code-navigation). Keep stable contracts and routes in the index, current source as implementation authority, and dated results in memory. Refresh only touched routes; never persist source copies or line-only locations.

Root `CLAUDE.md` holds the project contract; `skills/ai-index` holds focused routing and stable rules. Update the relevant project index for every task that changes this project through [the AI-index owner](../../../plugin/skills/management-skill/references/project-ai-index.md); reconcile root guidance when needed. Preserve nested scopes and tool-required guidance rather than adding more `CLAUDE.md` or `AGENTS.md` files for navigation. Other Skill edits retain their existing authorization requirements.

Task Analyze owns goals, previews and action completion; Workflow owns coordination and cleanup; Verify owns active-task evidence; Project Memory owns scoped knowledge and Ending. Keep history, results, pending queues, coverage records and memory locations out of project instructions and Skills. Follow [memory ownership](memory.md) for durable knowledge.
