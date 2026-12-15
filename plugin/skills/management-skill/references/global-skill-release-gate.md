# Release validation

`global_skill_regression_gate.py` runs the current [capability catalog](../assets/global-skill-capability-catalog.json) for a pack repository. It saves exact results in the project Cache as `global-skill-regression/latest.json` and `history.jsonl`.

```text
python3 -B global_skill_regression_gate.py check --project-root REPO --mode source|deployed|release [--deployed-root PACK]
```

The three modes:

- **`source`** runs the checks in a copy of the repository: `plugin/`, `.claude/skills/testing-skill`, the pack tests and the project index.
- **`deployed`** copies the installed pack to `plugin/` and overlays the source tests, because the installer ships no tests. The same commands then exercise the installed scripts. The installed pack defaults to `<claude home>/skills/<plugin name>`; `--skills-dir` is an alias for `--deployed-root`.
- **`release`** runs both modes, plus parity of the shipped payload and a plugin manifest check.

The maintainer runs the gate beside `tools/verify.py` before a release commit or tag. Consumer installation (`tools/install.py`) only performs recoverable replacement and never runs this gate. The exit code is 0 only when every mapped capability passes.

On Windows, pass an existing publication run with `--layout-run-root RUN --layout-owner-project REPO` for shallow candidate copies. Each candidate's tests still use that candidate project's own Cache for execution output.

Maintain behavioral tests for current policy, isolation, portability and installer rollback. A requested workflow change retires its obsolete tests and claims together with their catalog checks; list retired capabilities in `retired_architectures`. Historical benchmarks and attestations are not evidence for the changed workflow. Do not invent replacements or require a whole application build for a Skill-only change.
