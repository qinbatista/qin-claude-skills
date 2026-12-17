# Contributing and maintenance

This repository is maintained locally by its owner. Push or open a pull request only when the
owner asks.

## Everyday change

1. Read [CLAUDE.md](CLAUDE.md) and the owning Skill. Follow [the authoring guidelines](docs/AUTHORING.md).
2. Make the change with its test. Keep scratch in ignored `Cache/temp-*` and remove it when done.
3. `python3 -B tools/verify.py` must pass.
4. `python3 -B tools/update.py` installs the new version; `python3 -B tools/verify.py --installed`
   checks the installed copy.
5. Add the change to the top section of [CHANGELOG.md](CHANGELOG.md) and commit with a message that
   names the Skill, the problem and the verification.

## Release

1. The [daily alignment](docs/CODEX_PARITY.md#daily-alignment) sets the version and the top CHANGELOG entry.
   Never bump the version by hand ([version policy](docs/COMPATIBILITY.md#version-policy)).
2. Add Claude-only changes to the top CHANGELOG entry.
3. `python3 -B tools/verify.py` and a fresh-session smoke test.
4. Commit, then tag `qin-claude-skills--v<version>` (`claude plugin tag plugin` creates the same form).

## Recovery

- `python3 -B tools/rollback.py` restores the most recent backup of the installed pack.
- `python3 -B tools/uninstall.py` removes the installed pack and keeps a backup;
  `--purge-backups` also deletes backups and receipts.
- `python3 -B tools/status.py` shows installed version, source version, drift and conflicts.

## Claude Code upgrades

Follow [docs/UPGRADE.md](docs/UPGRADE.md). It adapts the pack to Claude Code and is separate from
the alignment with the Codex edition.
