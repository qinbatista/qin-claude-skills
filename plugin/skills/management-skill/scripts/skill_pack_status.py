#!/usr/bin/env python3
"""Report installed Qin Skill packs: version, source checkout, drift and duplicate installations.

Read-only. A pack installed by its ``tools/install.py`` lives at
``<claude home>/skills/<pack>/`` with an install marker; its receipt and backups
live in ``<claude home>/qin-skill-packs/``. Drift compares the installed files
with the recorded source checkout using the installer's digest. Duplicate and
shadowing problems come from ``skill_root_doctor.py``. Python 3.9+, standard
library only.
"""

import argparse
import fnmatch
import hashlib
import importlib.util
import json
import os
from pathlib import Path

# Must match tools/packlib.py in each pack, which writes the marker digest.
MARKER = ".qin-pack.json"
EXCLUDED_DIRS = {"tests", "__pycache__", ".git", "Cache", ".pytest_cache", ".mypy_cache"}
EXCLUDED_FILES = ("*.pyc", "*.pyo", ".DS_Store", "*.log")

_DOCTOR_SPEC = importlib.util.spec_from_file_location("qin_skill_root_doctor", Path(__file__).resolve().with_name("skill_root_doctor.py"))
DOCTOR = importlib.util.module_from_spec(_DOCTOR_SPEC)
_DOCTOR_SPEC.loader.exec_module(DOCTOR)


def payload_files(root):
    files = []
    for directory, subdirectories, names in os.walk(root):
        subdirectories[:] = sorted(entry for entry in subdirectories if entry not in EXCLUDED_DIRS)
        for filename in sorted(names):
            if filename == MARKER or any(fnmatch.fnmatch(filename, pattern) for pattern in EXCLUDED_FILES):
                continue
            files.append((Path(directory) / filename).relative_to(root).as_posix())
    return files


def tree_digest(root):
    digest = hashlib.sha256()
    for relative in payload_files(root):
        digest.update(relative.encode("utf-8") + b"\0" + hashlib.sha256((root / relative).read_bytes()).digest())
    return digest.hexdigest()


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def pack_status(target, home):
    marker = _read_json(target / MARKER) or {}
    name = marker.get("name") or target.name
    installed_digest = tree_digest(target)
    result = {"name": name, "target": str(target), "installed_version": marker.get("version"), "installed_at": marker.get("installed_at"),
              "source": marker.get("source"), "installed_git": marker.get("git"),
              "modified_since_install": installed_digest != marker.get("digest") if marker.get("digest") else None,
              "receipt": (home / "qin-skill-packs" / f"{name}.json").is_file()}
    source_plugin = Path(marker["source"]) / "plugin" if marker.get("source") else None
    manifest = _read_json(source_plugin / ".claude-plugin" / "plugin.json") if source_plugin else None
    if isinstance(manifest, dict):
        result.update(source_available=True, source_version=manifest.get("version"), installed_matches_source=tree_digest(source_plugin) == installed_digest)
    else:
        result.update(source_available=False, source_version=None, installed_matches_source=None)
    backups = home / "qin-skill-packs" / "backups" / name
    result["backups"] = sorted(path.name for path in backups.iterdir() if path.is_dir()) if backups.is_dir() else []
    return result


def status(home=None):
    home = Path(home) if home is not None else DOCTOR.claude_home()
    skills_root = home / "skills"
    packs = [pack_status(entry, home) for entry in sorted(skills_root.iterdir(), key=lambda item: item.name)
             if (entry / MARKER).is_file()] if skills_root.is_dir() else []
    doctor = DOCTOR.inspect_root(skills_root, home=home)
    return {"claude_home": str(home), "packs": packs, "skill_root": {"status": doctor["status"], "findings": doctor["findings"]}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args(argv)
    print(json.dumps(status(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
