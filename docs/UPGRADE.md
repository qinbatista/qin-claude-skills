# Upgrading for a new Claude Code release

The procedure ships with the pack so that "update Claude Skills" works from any project:
[management-skill/references/claude-skills-upgrade.md](../plugin/skills/management-skill/references/claude-skills-upgrade.md).
This page is the maintainer checklist for one upgrade of this repository.

1. Record the installed Claude Code version and run `python3 -B tools/verify.py`.
   Check qin-llm-wiki as described in [Follow qin-llm-wiki](#follow-qin-llm-wiki).
2. Read the official documentation and changelog for Skills, plugins, hooks, subagents,
   memory and settings since the version in [COMPATIBILITY.md](COMPATIBILITY.md).
3. Walk the feature table in COMPATIBILITY.md: keep, adapt, adopt or retire each row.
4. Check new capabilities: adopt one only when it removes text, replaces prose with an
   enforced check, lowers always-on context or fixes an observed failure.
5. Remove anything the platform now provides natively. Keep the engineering rules unless
   evidence shows they are obsolete.
6. Update tests first for any behavior change, then the Skills, references and docs.
7. Run `python3 -B tools/verify.py`, `claude plugin validate plugin` and
   `claude plugin details qin-claude-skills@skills-dir` (always-on cost).
8. Install with `python3 -B tools/update.py`, run `python3 -B tools/verify.py --installed`
   and a fresh-session smoke test: one manual invocation and one natural-language trigger
   per changed Skill.
9. Add the change to the top CHANGELOG entry (Claude Code version verified, adopted and
   retired features, test results) and update COMPATIBILITY.md. The version follows Codex.
10. Commit locally. Push only when the owner asks.

## Follow qin-llm-wiki

[qin-llm-wiki](https://github.com/qinbatista/qin-llm-wiki) is one shared memory
infrastructure for every AI client. There is no Claude edition of it: this pack never forks,
vendors or patches it, and `project-memory-skill` only calls its generator and the vault's own
`AI Memory/ai_memory.py`. `tools/qin-llm-wiki.json` records the version this pack follows.

Every upgrade, and whenever qin-llm-wiki changes, update both together:

1. Compare the installed version (`python3 -B tools/status.py`, key `qin_llm_wiki`) and the
   repository head (`git ls-remote https://github.com/qinbatista/qin-llm-wiki HEAD`) with the pin.
2. When the owner wants qin-llm-wiki updated, update it from its own repository with its own
   README instructions, and back up the vault before `qin_llm_wiki update`. A change the vault
   needs belongs in qin-llm-wiki itself, never in this pack.
3. Run `python3 -B tools/verify.py`: the `qin-llm-wiki` suite round-trips a throwaway vault
   (init, write, recall, verify) with the installed version and reports `WARN` when it differs
   from the pin.
4. Adapt `project-memory-skill` in the same change if the vault contract moved, then update the
   pin, CHANGELOG and the interop note in COMPATIBILITY.md.

The Codex edition is not a source for a Claude Code upgrade. Its releases arrive through the
[daily alignment](CODEX_PARITY.md#daily-alignment).
