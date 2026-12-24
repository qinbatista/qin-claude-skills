# Qin Skill routing (Claude Code)

Apply the current project's guidance (CLAUDE.md, AGENTS.md, AI index) first. Then open the Skill that owns the work, even when the user does not name it. A description alone does not load a workflow: invoke the Skill (or read its `SKILL.md`) before the corresponding work.

Manual invocation uses the plugin-qualified name, for example `/qin-claude-skills:code-skill`. Links below are relative, so every Skill comes from the same installation.

| Work | Owner |
| --- | --- |
| Start, scope, resume or close project work; final Skills/Memory report | [Task Analyze](../SKILL.md) |
| Edit any Git repository; commit, pull, push, merge or rebase; parallel assignments, monitoring, waits, task Cache and resource cleanup | [Workflow](../../workflow-skill/SKILL.md) |
| Diagnose, write, refactor, repair or review code, including code that constructs a prompt; architecture; Python and language-neutral rules | [Code](../../code-skill/SKILL.md) |
| Design or test reusable prompts and durable AI instructions: input authority and output formats | [Prompt](../../prompt-skill/SKILL.md) |
| Reproduce a finding, choose evidence and verify changed behavior or consequential outputs at the actual consumer | [Verify](../../verify-skill/SKILL.md) |
| Repeatable local checks, performance or workflow optimization, token/context cost, or auditing and ablating unstructured agent-facing text | [Optimization](../../optimization-skill/SKILL.md) |
| Recall or record project knowledge, decisions and issues in the shared Obsidian vault | [Project Memory](../../project-memory-skill/SKILL.md) |
| Create, install, update, release or repair Skills; Skill selection and packaging; project AI index and root guidance | [Management](../../management-skill/SKILL.md) |

## Combining Skills

- One task usually needs Task Analyze plus one domain owner plus Verify. Add a second domain only for a real dependency, change or proof.
- For mixed work, follow the requested result. A review stops at supported findings unless the user asks for changes. For a prompt embedded in code, check the instructions with Prompt, interpolation with Code and the parsed result with Verify. Use [independent assignments](../../workflow-skill/references/work-handoffs.md) only where the work can be separated.
- Code supplies shared writing rules; Verify supplies evidence standards; Workflow owns resources and Git; Project Memory owns durable knowledge. Link to the owner instead of copying its procedure.
- For a Unity package size question (包体大小), start with the [measured sizes](../../optimization-skill/references/unity-package-size.md).
- Language-, platform- or engine-specific packs add their own owners. When the Qin Unity pack (`qin-claude-unity-skill`) is installed, Unity, C# gameplay, Unity UI, assets, effects, animation, testing and performance work routes through its Skills, and every Unity change ends with its runtime cost review. General Skills still own scope, Git, Cache, memory and final reporting.
- If a matching Skill or pack is not installed, say so once and continue with the project's own workflow.

## Delegation

Subagents start with a clean context and do not inherit loaded Skills. When delegating, name the Skill the branch must follow (or use the bundled `qin-verifier` agent for independent verification) and collect the branch's actual Skill use for the final report.
