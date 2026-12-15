# Project testing and release

Start at the [project testing Skill](../../../.claude/skills/testing-skill/SKILL.md), [test registry](../../../.claude/skills/testing-skill/references/test-registry.json) and [audit_registry.py](../../../.claude/skills/testing-skill/scripts/audit_registry.py). They own stable test purpose, goal, level, relative path, runner and Skill ownership; results remain in the current project Cache run.

The project testing Skill owns the opt-in [Python writing cases](../../../.claude/skills/testing-skill/references/python-writing.md) and [replay command](../../../.claude/skills/testing-skill/scripts/replay_python_writing.py); the live replay spends model budget only with explicit authorization. Its [Git closeout case](../../../.claude/skills/testing-skill/references/git-closeout.md) checks delivery, branch cleanup and repository ownership.

The [resource ledger tests](../../../plugin/skills/workflow-skill/tests/test_task_resource_ledger.py) replace an ownership marker with a distinct file carrying the original bytes and timestamp.

[Verify's ordinary-task examples](../../../plugin/skills/verify-skill/references/task-cleanup-examples.md) cover two research tabs with a loopback CLI preview and a failing JSON command. The observer checks live output, native closure, control survival and scratch registration.

Each Skill's clean-clone tests stay in that Skill's `tests/`. Pack-level tests in `tests/` cover structure and manifest/CHANGELOG agreement, link and anchor resolution, runtime isolation from other agent clients (`isolation-test`), the SessionStart hook (`hook-index-test`) and the installer (`installer-lifecycle-test`, `installer-refusal-test`) and preservation of unrelated Skills. Project-only tests stay under the project testing Skill. Consolidate by purpose before adding cases; retain distinct compatibility and release coverage. Apply [verification rules](../rules/verification.md).

`python3 -B tools/verify.py` runs every suite and is the delivery check; there is no CI yet. Iterate with `python3 -B -m unittest discover -s <tests>` for the affected suite. Python 3.9 is the syntax floor for host scripts ([compatibility](../../../docs/COMPATIBILITY.md)).

Release acceptance is executed by Management's [global_skill_regression_gate.py](../../../plugin/skills/management-skill/scripts/global_skill_regression_gate.py) against its [capability catalog](../../../plugin/skills/management-skill/assets/global-skill-capability-catalog.json). The [release contract](../../../plugin/skills/management-skill/references/global-skill-release-gate.md) distinguishes candidate verification from consumer installation. The maintainer validates the source and installed candidates before a release commit; do not invent attestations or replace real behavior with a mock.

This project-only registry/index is source guidance, not an installable Skill. Management owns exact candidate selection; Verify owns evidence interpretation.
