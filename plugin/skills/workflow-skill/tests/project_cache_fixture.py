"""Fixture owner for tests that write scratch: one registered run in the repository's own Cache."""

import os
import shutil
import sys
import tempfile
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import task_artifact_paths as ARTIFACTS

SKILLS_ROOT = SCRIPTS.parents[1]
# plugin/skills/<skill> lives two levels below the repository root, whose ignored Cache owns test scratch.
PROJECT_ROOT = SKILLS_ROOT.parents[1]
NATIVE_FIXTURE_CLEANUP = (sys.platform == "darwin" or sys.platform.startswith("linux")) and all(shutil.which(tool) for tool in ("lsof", "ps"))


@contextmanager
def external_fixture(task_name="external-policy-test", *, cache_root=None):
    configured = cache_root if cache_root is not None else os.environ.get("QIN_PROJECT_CACHE_ROOT")
    if not configured and not NATIVE_FIXTURE_CLEANUP:
        raise RuntimeError("Fixture-owned runs need the supported native cleanup probe; supply an existing QIN_PROJECT_CACHE_ROOT so its caller retains the outer lifecycle")
    task_id = f"{task_name}-{uuid.uuid4().hex}"
    task_root = None
    try:
        task_root = ARTIFACTS.validate_task_directory(configured, PROJECT_ROOT) if configured else ARTIFACTS.resolve_task_artifact_root(PROJECT_ROOT, task_id, create=True)
        if not task_root.is_dir():
            raise ValueError("The configured fixture owner must already exist")
        with tempfile.TemporaryDirectory(prefix="p-", dir=task_root) as directory:
            yield Path(directory)
    finally:
        if not configured and task_root is not None:
            cleanup = ARTIFACTS.task_cache_cleanup
            result = cleanup.checkpoint(PROJECT_ROOT, task_id, phase="finish", current_run=task_root, apply=True, requested_only=True)
            record = cleanup._registry(task_root.parent, PROJECT_ROOT) / "runs" / (cleanup._key(task_root) + ".json")
            if not result.get("requested_complete") or task_root.exists() or record.exists():
                own = [item for item in result["results"] if item.get("path") == str(task_root) or item.get("record") == str(record)]
                diagnostic = {key: str(value)[:600] for key, value in (own[0] if own else {"reason": "Exact owner not reached before checkpoint budget"}).items() if key in {"action", "reason", "path", "record"}}
                raise AssertionError(f"Fixture owner cleanup pending; root or registry still exists: {task_root}; {diagnostic}")


class ProjectCacheTestCase(unittest.TestCase):
    fixture_task_name = "skill-fixture-tests"

    def run(self, result=None):
        with external_fixture(self.fixture_task_name) as fixture:
            self.fixture_root = fixture
            with mock.patch.object(tempfile, "tempdir", str(fixture)), mock.patch.dict(os.environ, {name: str(fixture) for name in ("TMP", "TEMP", "TMPDIR")}):
                try:
                    return super().run(result)
                finally:
                    # unittest skips doCleanups when KeyboardInterrupt escapes run().
                    # Drain callbacks before this fixture's owning context closes.
                    self.doCleanups()
