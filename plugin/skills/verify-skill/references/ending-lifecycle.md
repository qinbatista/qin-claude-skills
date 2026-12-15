# Ending migration

Finish verification and repairs in the active task. Follow [Project Memory's inline closeout](../../project-memory-skill/SKILL.md#inline-closeout) and [Workflow's resource audit](../../workflow-skill/references/ending-resource-audit.md) in that same session. Leave session creation, archival and deletion to the user unless they explicitly request an operation.

The retired `ending_verification_plan.py` and `ending_task_ledger.py` commands reject old plans. Use [task_verification.py](../scripts/task_verification.py) to choose a focused check and [ending_memory.py](../../project-memory-skill/scripts/ending_memory.py) to record durable results. If the vault is unavailable, report the pending write and continue cleanup.
