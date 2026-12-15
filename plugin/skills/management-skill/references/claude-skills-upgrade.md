# Upgrade the Qin Claude Skill packs

Use this when the user asks to "update / upgrade Claude Skills". Work on each pack repository separately (`~/Documents/ClaudeSkills/qin-claude-skills`, `~/Documents/ClaudeSkills/qin-claude-unity-skill`); each has its own version, changelog and tests.

## 1. Establish the baseline

- Installed Claude Code: `claude --version` (in the desktop app the bundled CLI lives under `~/Library/Application Support/Claude/claude-code/<version>/`).
- Pack state: `python3 -B <pack>/tools/verify.py` and `skill_pack_status.py` — versions, drift, test status.
- Read each pack's `docs/COMPATIBILITY.md`: the minimum and last-verified Claude Code versions and the list of Claude features each pack depends on.
- Shared memory: qin-llm-wiki (https://github.com/qinbatista/qin-llm-wiki) is one infrastructure for every AI client and has no Claude edition. The general pack follows it (`tools/qin-llm-wiki.json`); compare the installed version and the repository head with that pin. When it changed, or the owner wants it updated, update it at its source with its own instructions (vault backed up first) and update the general pack's `project-memory-skill`, pin and tests in the same upgrade. Never fork or patch qin-llm-wiki inside a pack.

## 2. Learn what changed

- Read the official docs for Skills, plugins, plugin reference, hooks, subagents, memory, settings and the changelog (code.claude.com/docs). Fetch pages instead of relying on memory.
- List new, changed and removed capabilities between the last-verified version and the installed one. Run `claude plugin validate --strict` on each pack's `plugin/` to catch new schema warnings.

## 3. Decide per feature

For each dependency in `COMPATIBILITY.md` and each new capability: keep, adapt, adopt or retire. Adopt a new capability only when it removes text, replaces prose with an enforced check, lowers always-on context or fixes a real failure. Remove implementations the platform now provides. Keep the engineering rules (ownership, verification, Cache, memory, Git) unless evidence shows they are obsolete.

## 4. Implement and verify

- Make scoped commits per decision. Update affected tests first when behavior changes.
- `python3 -B tools/verify.py` (unit tests, structure, links, isolation, plugin validation), `claude plugin details <plugin>@skills-dir` for always-on cost, and a fresh-session smoke test of manual invocation and one natural-language trigger per changed Skill.
- Install with `tools/install.py` and re-run `tools/verify.py --installed`.

## 5. Record

- Bump `plugin/.claude-plugin/plugin.json` version (semver: breaking routing or interface change = major, new capability = minor, fixes = patch).
- Add a CHANGELOG entry: Claude Code version verified, adopted/retired features, behavior changes, test results.
- Update `docs/COMPATIBILITY.md` (last-verified version and feature table).

Never synchronize from the Codex packs as part of an upgrade. A Codex comparison happens only when the user explicitly asks; then diff the named Codex revision against `docs/CODEX_PARITY.md`, port selected changes deliberately, and record them in the CHANGELOG.
