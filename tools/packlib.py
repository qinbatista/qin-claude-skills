"""Install, update, roll back and uninstall this Skill pack for Claude Code.

The pack is installed as a skills-dir plugin: a filtered copy of ``plugin/`` at
``<claude home>/skills/<pack name>/``, which Claude Code loads in place for every
project as ``<pack name>@skills-dir``. Receipts and backups live in
``<claude home>/qin-skill-packs/`` (never scanned for Skills). Nothing outside
those two locations is written. Standard library only; Python 3.9+.
"""
import fnmatch
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN_SOURCE = REPO / "plugin"
EXCLUDED_DIRS = {"tests", "__pycache__", ".git", "Cache", ".pytest_cache", ".mypy_cache"}
EXCLUDED_FILES = ("*.pyc", "*.pyo", ".DS_Store", "*.log")
MARKER = ".qin-pack.json"
KEEP_BACKUPS = 3
# Present only in a pack that uses the shared qin-llm-wiki vault; it records the version this pack follows.
WIKI_PIN = REPO / "tools" / "qin-llm-wiki.json"


class PackError(RuntimeError):
    """A refused or failed pack operation; the message says what to do."""


def manifest(plugin_root=PLUGIN_SOURCE):
    data = json.loads((plugin_root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    if not data.get("name") or not data.get("version"):
        raise PackError(f"{plugin_root}/.claude-plugin/plugin.json needs name and version")
    return data


def claude_home():
    configured = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(configured).expanduser() if configured else Path.home() / ".claude"


def locations(name, home=None):
    home = home or claude_home()
    state = home / "qin-skill-packs"
    return {"home": home, "target": home / "skills" / name, "state": state, "receipt": state / f"{name}.json",
            "backups": state / "backups" / name, "staging": state / "staging"}


def find_claude():
    configured = os.environ.get("CLAUDE_BIN", "").strip()
    if configured and Path(configured).is_file():
        return configured
    found = shutil.which("claude")
    if found:
        return found
    pattern = str(Path.home() / "Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude")
    candidates = sorted(glob.glob(pattern), key=lambda path: [int(part) if part.isdigit() else 0 for part in Path(path).parts[-6].split(".")])
    return candidates[-1] if candidates else None


def claude_version():
    binary = find_claude()
    if not binary:
        return None
    try:
        result = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
        return result.stdout.strip().split(" ")[0] or None
    except (OSError, subprocess.SubprocessError):
        return None


def git_revision():
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "plugin"], capture_output=True, text=True, timeout=10).stdout.strip()
        return {"commit": head or None, "plugin_dirty": bool(dirty)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "plugin_dirty": None}


def payload_files(root):
    """Relative paths of the installable files under ``root``, sorted."""
    files = []
    for directory, subdirs, names in os.walk(root):
        subdirs[:] = sorted(entry for entry in subdirs if entry not in EXCLUDED_DIRS)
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


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def conflicts(name, skill_names, home):
    """Duplicate or shadowing installations that would load the same Skills twice."""
    found = []
    skills_root = home / "skills"
    for skill in skill_names:
        if (skills_root / skill / "SKILL.md").exists():
            found.append(f"standalone Skill {skills_root / skill} duplicates {name}:{skill}")
    installed = read_json(home / "plugins" / "installed_plugins.json") or {}
    plugins = installed.get("plugins", installed) if isinstance(installed, dict) else {}
    for plugin_id in plugins if isinstance(plugins, dict) else []:
        if plugin_id.split("@")[0] == name:
            found.append(f"marketplace plugin {plugin_id} has the same name; uninstall it first (claude plugin uninstall {plugin_id})")
    return found


def skill_names(plugin_root):
    skills = plugin_root / "skills"
    return sorted(entry.name for entry in skills.iterdir() if (entry / "SKILL.md").is_file()) if skills.is_dir() else []


def copy_payload(source, destination):
    for relative in payload_files(source):
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, target)


def prune_backups(backups):
    entries = sorted(path for path in backups.iterdir() if path.is_dir()) if backups.is_dir() else []
    for stale in entries[:-KEEP_BACKUPS]:
        shutil.rmtree(stale)


def carry_cache(source, target):
    """Keep a live local Cache/ (independent checkouts, user data) at the installed path."""
    if (source / "Cache").is_dir():
        target.mkdir(exist_ok=True)
        os.replace(source / "Cache", target / "Cache")


def only_cache(target):
    """True for what an uninstall leaves behind when the pack had a local Cache/."""
    return target.is_dir() and [entry.name for entry in target.iterdir()] == ["Cache"]


def install(force=False, adopt=False, home=None):
    data = manifest()
    name, version = data["name"], data["version"]
    where = locations(name, home)
    target, receipt_path = where["target"], where["receipt"]
    previous = read_json(receipt_path)
    if target.is_symlink():
        raise PackError(f"{target} is a symlink; remove it or point it elsewhere before installing")
    if target.exists() and previous is None and not (target / MARKER).is_file() and not only_cache(target) and not adopt:
        raise PackError(f"{target} exists but was not installed by this tool; inspect it, then rerun with --adopt to replace it (it will be backed up)")
    duplicates = conflicts(name, skill_names(PLUGIN_SOURCE), where["home"])
    if duplicates and not force:
        raise PackError("duplicate installations found:\n  " + "\n  ".join(duplicates) + "\nresolve them or rerun with --force")
    stamp = time.strftime("%Y%m%dT%H%M%S")
    where["staging"].mkdir(parents=True, exist_ok=True)
    staging = where["staging"] / f"{name}-{os.getpid()}-{stamp}"
    if staging.exists():
        shutil.rmtree(staging)
    copy_payload(PLUGIN_SOURCE, staging)
    digest = tree_digest(staging)
    revision = git_revision()
    marker = {"name": name, "version": version, "source": str(REPO), "git": revision, "digest": digest, "installed_at": stamp}
    (staging / MARKER).write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
    backup = None
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        if target.exists():
            old_version = (read_json(target / MARKER) or previous or {}).get("version", "unknown")
            where["backups"].mkdir(parents=True, exist_ok=True)
            backup = where["backups"] / f"{stamp}-v{old_version}"
            os.replace(target, backup)
        os.replace(staging, target)
        if backup is not None:
            carry_cache(backup, target)
            _remove_empty(backup)
    except OSError as error:
        if backup is not None and backup.exists():
            shutil.rmtree(target, ignore_errors=True)
            os.replace(backup, target)
        shutil.rmtree(staging, ignore_errors=True)
        raise PackError(f"install failed and the previous state was restored: {error}")
    if tree_digest(target) != digest:
        raise PackError(f"readback mismatch in {target}; run rollback")
    prune_backups(where["backups"])
    _remove_empty(where["staging"])
    receipt = {**marker, "target": str(target), "backup": str(backup) if backup and backup.exists() else None, "claude_code_version": claude_version(),
               "files": len(payload_files(target)), "skills": skill_names(target)}
    where["state"].mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    action = "updated" if previous or backup else "installed"
    return {"status": action, "name": name, "version": version, "previous_version": (previous or {}).get("version"),
            "target": str(target), "backup": receipt["backup"], "skills": receipt["skills"], "warnings": duplicates,
            "plugin_id": f"{name}@skills-dir", "note": "Start a new Claude Code session (or run /reload-plugins) to load it."}


def uninstall(purge_backups=False, home=None):
    name = manifest()["name"]
    where = locations(name, home)
    target = where["target"]
    owned = where["receipt"].is_file() or (target / MARKER).is_file()
    if not target.exists() and not where["receipt"].exists():
        purged = purge_backups and where["backups"].exists()
        if purged:
            shutil.rmtree(where["backups"])
            _remove_empty(where["backups"].parent)
            _remove_empty(where["state"])
        return {"status": "not_installed", "name": name, "purged_backups": purged}
    if target.exists() and not owned:
        raise PackError(f"{target} was not installed by this tool; refusing to remove it")
    backup = None
    if target.exists():
        where["backups"].mkdir(parents=True, exist_ok=True)
        version = (read_json(target / MARKER) or {}).get("version", "unknown")
        backup = where["backups"] / f"{time.strftime('%Y%m%dT%H%M%S')}-v{version}-uninstalled"
        os.replace(target, backup)
        carry_cache(backup, target)
    if where["receipt"].exists():
        where["receipt"].unlink()
    if purge_backups and where["backups"].exists():
        shutil.rmtree(where["backups"])
        backup = None
    _remove_empty(where["backups"].parent)
    _remove_empty(where["state"])
    return {"status": "uninstalled", "name": name, "removed": str(target), "backup": str(backup) if backup else None}


def rollback(home=None):
    name = manifest()["name"]
    where = locations(name, home)
    backups = sorted(path for path in where["backups"].iterdir() if path.is_dir()) if where["backups"].is_dir() else []
    if not backups:
        raise PackError("no backup to roll back to")
    latest = backups[-1]
    if where["target"].exists():
        if not (where["target"] / MARKER).is_file():
            raise PackError(f"{where['target']} was not installed by this tool")
        carry_cache(where["target"], latest)
        shutil.rmtree(where["target"])
    os.replace(latest, where["target"])
    marker = read_json(where["target"] / MARKER) or {}
    where["state"].mkdir(parents=True, exist_ok=True)
    where["receipt"].write_text(json.dumps({**marker, "target": str(where["target"]), "restored_from": str(latest)}, indent=2) + "\n", encoding="utf-8")
    return {"status": "rolled_back", "name": name, "version": marker.get("version"), "restored_from": str(latest)}


def wiki_status():
    """Compare the installed shared qin-llm-wiki with the version this pack was verified against."""
    pin = read_json(WIKI_PIN)
    if not pin:
        return None
    try:
        from importlib import metadata
        installed = metadata.version("qin-llm-wiki")
    except Exception:  # not installed, or no package metadata
        installed = None
    state = "not_installed" if installed is None else "verified" if installed == pin["verified_version"] else "changed"
    return {"repository": pin["repository"], "verified_version": pin["verified_version"],
            "verified_commit": pin["verified_commit"], "installed_version": installed, "state": state}


def status(home=None):
    data = manifest()
    where = locations(data["name"], home)
    target = where["target"]
    marker = read_json(target / MARKER) if target.is_dir() else None
    installed_digest = tree_digest(target) if target.is_dir() else None
    source_digest = tree_digest(PLUGIN_SOURCE)
    wiki = wiki_status()
    return {"name": data["name"], "source_version": data["version"], "source": str(REPO), "git": git_revision(),
            "installed": bool(marker), "installed_version": (marker or {}).get("version"), "target": str(target),
            "installed_matches_source": installed_digest == source_digest if marker else None,
            "installed_modified_since_install": (installed_digest != marker.get("digest")) if marker else None,
            "backups": sorted(path.name for path in where["backups"].iterdir()) if where["backups"].is_dir() else [],
            "conflicts": conflicts(data["name"], skill_names(PLUGIN_SOURCE), where["home"]),
            "claude_code_version": claude_version(), **({"qin_llm_wiki": wiki} if wiki else {})}


def _remove_empty(path):
    try:
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    except OSError:
        pass


def run(action, **kwargs):
    try:
        result = action(**kwargs)
    except PackError as error:
        print(json.dumps({"status": "refused", "reason": str(error)}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0
