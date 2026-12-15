# Repair Claude Skill directories

Apply when installing or maintaining Skills, or when an active task meets a duplicate, broken or misplaced Skill. Diagnosis is read-only and needs no confirmation. The standing workflow authorizes routine repair of the task's own installation: explain the intended moves and proceed. Repairing anything else needs the user's request. A request to audit all projects expands the scan to each available project's `.claude/skills`. Report which roots were inspected, changed, already correct or inaccessible.

## Where Claude Code looks

- **Personal Skills:** `~/.claude/skills/<name>/SKILL.md` (`$CLAUDE_CONFIG_DIR/skills` when that variable is set). Only `<root>/<name>/SKILL.md` is discovered; a deeper SKILL.md is never loaded.
- **Skills-dir plugins:** `~/.claude/skills/<plugin>/.claude-plugin/plugin.json` with `skills/<name>/SKILL.md`, loaded as `<plugin>@skills-dir` with Skills named `<plugin>:<name>`. The Qin packs install this way through their own `tools/install.py`, which writes the `.qin-pack.json` marker and keeps receipts and backups in `~/.claude/qin-skill-packs/`.
- **Project Skills:** `<project>/.claude/skills/<name>/SKILL.md`. Preserve project scope; never promote a project Skill to the personal root during repair.
- **Marketplace plugins:** installed with `claude plugin install` and recorded in `~/.claude/plugins/installed_plugins.json`. Manage them only with `claude plugin` commands, never by moving files in the plugin cache.
- **Other agent clients:** never read, move or write their Skill or configuration directories. A Skill that exists only there is out of scope.

When a source change moves Skill locations, search maintained installers, path resolvers, wrappers, manifests, executable examples and instructions. Inspect each use instead of replacing every string. Avoid generated caches, dependencies, private memory and historical evidence.

## Diagnose

```text
python3 -B "${CLAUDE_SKILL_DIR}/scripts/skill_root_doctor.py" [--skills-root ROOT]
```

The default root is `$CLAUDE_CONFIG_DIR/skills`, else `~/.claude/skills`. Pass a project's `.claude/skills` to inspect project scope; marketplace state is consulted only for the personal root. Without `--apply` nothing is written. The JSON `findings[].kind` values:

- `broken_symlink`: a top-level entry or a plugin `skills/` entry whose link target is missing. Repairable.
- `duplicate_skill_name`: one name (frontmatter `name`, else the directory name) provided by more than one standalone Skill or plugin. A standalone copy that is byte-identical to a kept copy is repairable (`retire_identical_duplicate`). Differing copies set `needs_review: true`. Plugin copies are never moved.
- `undiscoverable_skill`: a SKILL.md that Claude Code will not load. Causes: nested below `<root>/<name>/`, a grouped pack without a plugin manifest, or a plugin Skill outside `skills/<name>/`. Move it up one level, or make the directory a plugin.
- `invalid_plugin_manifest`: an unreadable `.claude-plugin/plugin.json`, or one without a `name`.
- `shadowed_plugin`: two directories declaring the same plugin name, or a skills-dir plugin sharing a marketplace plugin's name. Keep one installation per plugin name; a directory carrying `.qin-pack.json` is the installer-owned copy. Move stale copies out of the root, or remove the marketplace copy with `claude plugin uninstall`.

The scan skips dot-entries, `.git`, `node_modules`, `__pycache__`, `tests` and `Cache`. It stops at depth 6 and never follows links.

## Repair

`--apply` repairs only the deterministic cases: it removes broken links and retires standalone duplicates identical to a kept copy. Before each move the doctor re-checks the item and skips it if it changed since inspection. It moves the item into `<claude home>/qin-skill-packs/doctor-backups/<timestamp>-<pid>/`, verifies the backup bytes and writes `manifest.json` with each original path and link target. `--backup-root PATH` chooses another location. A backup inside the Skill root is refused, because Claude Code would load it. To restore, move the item back from its backup.

Differing duplicates, undiscoverable or shadowed entries and invalid manifests stay reported for an explicit decision. Resolve them through their owner:

- reinstall with the pack's `tools/install.py`;
- uninstall with `claude plugin uninstall`;
- or make a reviewed manual move with a recoverable backup.

Never delete without a backup or follow links outside the declared root. Never rewrite ownership or permissions, or silently discard unreadable content. A permission failure stays pending.

Exit codes:

- `0`: `clean`, `missing` or `repaired`.
- `1`: `findings` or `needs_review`; findings remain.
- `2`: `refused`, because of an invalid backup root or an I/O failure.

## Verify

1. Rerun the doctor. An already-correct root stays `clean`, and a repeated `--apply` moves nothing.
2. Check the installed packs with `skill_pack_status.py`.
3. Start a new session, or run `/reload-plugins`, and read the actual Skill list.

Check default target selection with an isolated `CLAUDE_CONFIG_DIR`; a string search alone is insufficient for executable path changes. Report source, installed, retired and pending state separately.
