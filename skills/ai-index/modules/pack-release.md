# Pack release

The [plugin manifest](../../../plugin/.claude-plugin/plugin.json) names the pack and its version; the [CHANGELOG](../../../CHANGELOG.md) records each version, and the pack structure test keeps them in step. The [marketplace catalog](../../../.claude-plugin/marketplace.json) lists the same plugin with source `./plugin` for `claude plugin` clients.

Local delivery runs `tools/install.py`, `update.py`, `uninstall.py`, `rollback.py` and `status.py` through [packlib.py](../../../tools/packlib.py). `pack-install` copies the payload, without tests, caches or bytecode, to `<claude home>/skills/qin-claude-skills/` as the skills-dir plugin `qin-claude-skills@skills-dir`. It writes the `.qin-pack.json` marker and a receipt in `<claude home>/qin-skill-packs/`, keeps bounded backups, leaves the installed pack's local `Cache/` in place and reads back the installed digest. Unowned targets and duplicate Skill names are refused unless explicitly adopted or forced. Uninstall and rollback recover through the same backups. Start a new session or run `/reload-plugins` to load an update. Never edit the installed copy.

[verify.py](../../../tools/verify.py) runs every suite: pack tests, each Skill's tests, the testing Skill, the registry audit and `claude plugin validate`. `--installed` adds drift, receipt and hook smoke checks.

The [SessionStart hook](../../../plugin/hooks/session_start.py), registered in [hooks.json](../../../plugin/hooks/hooks.json), emits the standing rules, the AI-index pointer (`hook-index-signal`) and idle Cache signals; it never fails a session. The verifier agent ships in the same payload.

The second hook, [codex_align.py](../../../plugin/hooks/codex_align.py), starts [tools/codex_align.py](../../../tools/codex_align.py) in the background. Once per local day it merges new `qin-codex-skills` commits from the [pin](../../../tools/codex-upstream.json), verifies them in a worktree and installs them, or hands an open port to the session ([daily alignment](../../../docs/CODEX_PARITY.md#daily-alignment)).

Commits stay local, including automatic alignment commits. Push only on the owner's explicit request. Public documents are the [README](../../../README.md), [Chinese README](../../../README.zh.md), [contributing guide](../../../CONTRIBUTING.md) and [architecture notes](../../../docs/ARCHITECTURE.md); update them with the behavior they describe. Installer behavior evidence lives in the [testing/release module](testing-release.md).
