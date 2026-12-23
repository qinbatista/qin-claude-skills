---
name: project-memory-skill
description: >-
  Recall or record durable project knowledge in the shared Obsidian vault (qin-llm-wiki) —
  architecture, decisions, problems and solutions, verified outcomes and next steps — scoped by
  project, module, file or symbol and checked against current evidence before reuse, shared safely with Codex. 项目知识、长期记忆、历史决策、问题记录、跨会话恢复。
when_to_use: >-
  "What did we decide last time", "analyze the previous project's technical decisions", resuming work
  across sessions, recalling how a module works, or recording a verified outcome, failure or decision
  at the end of project work.
---

# Project Memory

Durable project knowledge lives in one Obsidian vault shared by Claude Code and Codex. This Skill is the Claude edition of the reader and writer; it never uses Codex files. Scripts: `${CLAUDE_SKILL_DIR}/scripts/` (`python3 -B`). Keep probes and staged outcomes in the project Cache, never in the vault or the repository.

## What goes where

| Knowledge | Owner |
| --- | --- |
| Project architecture, ownership, contracts, decisions, problems, failed attempts, verified outcomes, next steps | Shared vault: `Projects/<owner>/Memory.json` (current) + `AI Memory/events.jsonl` (history), via the writers below |
| Preferences the user states as general (any client, any project) | Shared vault `Preferences/`, client-neutral wording |
| How Claude Code itself should behave (tools, settings, Claude-only feedback) | Claude's own auto-memory or this Skill pack — **never the vault** |
| Codex-only operating rules | Codex's own files — never written by Claude |
| Stable project rules (how the project works) | Project CLAUDE.md / AGENTS.md / AI index, not memory |

Write durable prose in English, concise, with project-relative paths. Exclude raw prompts, transcripts, reasoning, credentials, absolute host paths and other projects' content (the writer rejects common secret and home-path patterns).

## Find the vault

```text
python3 -B "${CLAUDE_SKILL_DIR}/scripts/obsidian_vault_setup.py" --project-root ROOT --existing-only
```

Resolution order: `--vault`, `CLAUDE_OBSIDIAN_VAULT`, the vault open in Obsidian, then `~/Documents/Obsidian/LLM Memory`. With `--existing-only` a missing vault returns `pending` and nothing is created; always pass it for read-only work or when external creation is prohibited. When no vault exists at all, run the command without it to generate the first private vault from [qin-llm-wiki](https://github.com/qinbatista/qin-llm-wiki) outside agent-client folders and the project (`--vault PATH` chooses the location, `--source PATH` an offline generator), then report its path and remind the user to back up the whole vault regularly. On a replacement computer restore the whole existing vault instead; a registered vault that is unavailable or syncing stays pending and is never replaced by an empty one. If the vault is unavailable, skip recall and leave writes pending — no local fallback store.

## Recall before work

```text
python3 -B "${CLAUDE_SKILL_DIR}/scripts/project_knowledge.py" recall --project-root ROOT --vault VAULT --module M [--file F --symbol S] [--query TEXT]
python3 -B "${CLAUDE_SKILL_DIR}/scripts/project_knowledge.py" scopes --project-root ROOT --vault VAULT --query TERMS   # unknown module
python3 -B "${CLAUDE_SKILL_DIR}/scripts/project_knowledge.py" logic  --project-root ROOT --vault VAULT --module M        # shared principles and cases
```

- Use the selectors of what you are about to touch. Method recall needs a module, exactly one file and one or more symbols. Unfiltered calls skip; `--include-project-context` alone returns project facts and navigation only.
- Recall excludes stale and retired facts; methods without source hashes come back as unverified pointers. A note that conflicts with current source describes an older revision: verify active behavior before reuse. Current user intent and source take precedence.
- When a [handoff](../workflow-skill/references/work-handoffs.md#check-the-combined-result) cites a past fix, match the project, file and revision before relying on it. A passing result for an older implementation is historical evidence: check the current caller and record only what the new evidence supports.
- Follow project → task memory → underlying logic ([logic contract](references/project-knowledge.md#project-task-and-underlying-logic)); treat cross-project cases as references.
- **History and past decisions** ("what did we decide", "why was X chosen"): search dated history in the vault, e.g. `python3 -B "VAULT/AI Memory/ai_memory.py" search --project OWNER --query TERMS --compact` (use `--file PATH` for one file, `--event-id ID` without `--compact` for full evidence). Present decisions with their date, reason, evidence status and whether they are still current.
- Projects without `Memory.json` use the vault's generic `AI Memory/ai_memory.py recall`.
- qin-llm-wiki is the one memory infrastructure shared by every AI client; this Skill only calls its generator and the vault's own `AI Memory/ai_memory.py`. A vault contract change belongs upstream in qin-llm-wiki and is adopted here in the same update ([Claude Skills upgrade](../management-skill/references/claude-skills-upgrade.md)).
- A user-level vault hook may already have reported this project's memory status at session start; reuse that result instead of repeating the same lookup. Such hooks belong to the user's configuration: never edit or duplicate them.
- Moved checkout or second machine: [`register-alias`](references/project-knowledge.md#registered-root-aliases) with the exact owner, project key and index SHA.

## Inline closeout

Before the final response of project work (including questions and investigations), finish memory in this session:

1. Stage an outcome JSON in the task Cache with module, summary, reason, result, files, actual verification status and evidence, decisions, risks, and `source_hashes` captured at verification time (`ending_memory.snapshot_sources`). Use `memories` entries for precise method or module contracts. Failures and pauses are recorded too: the blocker, partial result, remaining risk and next step, each once. Give a repeated issue a stable ID with one revision per distinct outcome, and record its resolution explicitly, apart from check status.
2. Write it: `python3 -B "${CLAUDE_SKILL_DIR}/scripts/ending_memory.py" --outcome OUTCOME.json --project-root ROOT --vault VAULT`. With no eligible facts pass `{"durable": false}` so due synthesis is still checked.
3. Read back the same-project event and current entry. Report the exact reason for anything pending.
4. Consolidate the touched scopes, preserving history and unrelated knowledge, and refresh due project synthesis in the same closeout ([consolidation](references/project-knowledge.md#consolidation-in-ending)).
5. For every project change, run Management's `project_ai_index.py inspect --phase end --changed-path P`, update and read back the affected index routes even when memory has no new facts, and reconcile root guidance.
6. After verified handoff, run [Workflow's leftover check](../workflow-skill/references/ending-resource-audit.md#check-and-reclaim-task-leftovers), then refresh the bounded Cache inventory (`project_ai_index.py cache --apply`).

Do routine authorized housekeeping directly and quietly in this session, without separate closeout sessions, automations or workers. Honor first-index consent, read-only limits and holds; leave anything that needs new authorization pending with its reason.

## Concurrency and safety

- Codex and Claude may write at the same time. Writers serialize through the vault's lock files (`AI Memory/.lock` and the project lock) and reject stale preimages via `expected_index_sha256`; on `pending` re-read and retry instead of forcing.
- Never edit `events.jsonl`, `Memory.json` or generated `Knowledge.md` blocks by hand; use the writers or the vault's guarded repair commands. Record each fact once: update the existing entry instead of adding a duplicate.
- The vault is private: never copy its contents into a repository, test fixture, issue or public document. Tests use a throwaway vault generated with `qin-llm-wiki init`.
- Remind the user to back up the whole vault when you create or move it.

Detailed rules: [project knowledge](references/project-knowledge.md) (storage and identity, precise recall, [reporting memory used](references/project-knowledge.md#report-memory-used), AI-index triggered synthesis).
