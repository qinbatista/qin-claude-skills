#!/usr/bin/env python3
"""Inspect a Claude Code Skill root for duplicate Skill names, broken links,
undiscoverable SKILL.md files and plugin directories that shadow each other.

Read-only by default. ``--apply`` repairs only deterministic cases: broken
symbolic links and standalone Skills that are byte-identical to another copy
that stays installed. Each repaired item is first moved into a timestamped
backup outside the Skill root, with a manifest of where it came from.
Everything else is reported for review. Standard library only; Python 3.9+.
"""

import argparse
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

PLUGIN_MANIFEST = Path(".claude-plugin") / "plugin.json"
INSTALL_MARKER = ".qin-pack.json"
SKIPPED_DIRECTORIES = {".git", "node_modules", "__pycache__", "tests", "Cache", ".pytest_cache", ".mypy_cache"}
MAX_DEPTH = 6


def claude_home():
    configured = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(configured).expanduser() if configured else Path.home() / ".claude"


def default_backup_root():
    # Never inside a Skill root: Claude Code does not scan qin-skill-packs for Skills.
    return claude_home() / "qin-skill-packs" / "doctor-backups"


def _broken_link(path):
    return path.is_symlink() and not path.exists()


def _frontmatter_name(skill_file):
    try:
        lines = skill_file.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, separator, value = line.partition(":")
        if separator and key.strip() == "name":
            return value.strip().strip("\"'") or None
    return None


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def tree_digest(path):
    """Content digest of a file or directory tree (relative paths, link targets and bytes)."""
    path = Path(path)
    digest = hashlib.sha256()
    if path.is_symlink() or path.is_file():
        entries = [(Path(""), path)]
    else:
        entries = []
        for directory, subdirectories, names in os.walk(path):
            subdirectories.sort()
            current = Path(directory)
            for name in sorted(names + [entry for entry in subdirectories if (current / entry).is_symlink()]):
                entries.append(((current / name).relative_to(path), current / name))
    for relative, item in entries:
        digest.update(relative.as_posix().encode("utf-8") + b"\0")
        if item.is_symlink():
            digest.update(b"link:" + os.readlink(item).encode("utf-8"))
        else:
            digest.update(hashlib.sha256(item.read_bytes()).digest())
    return digest.hexdigest()


def _nested_skill_files(top, allowed):
    """SKILL.md files under ``top`` (bounded depth, links not followed) that are not in ``allowed``."""
    found = []
    base_depth = len(top.parts)
    for directory, subdirectories, names in os.walk(top):
        current = Path(directory)
        subdirectories[:] = sorted(name for name in subdirectories if name not in SKIPPED_DIRECTORIES and len(current.parts) - base_depth < MAX_DEPTH)
        if "SKILL.md" in names and current / "SKILL.md" not in allowed:
            found.append(current / "SKILL.md")
    return found


def _marketplace_plugins(home):
    installed = _read_json(home / "plugins" / "installed_plugins.json") or {}
    plugins = installed.get("plugins", installed) if isinstance(installed, dict) else {}
    return sorted(plugins) if isinstance(plugins, dict) else []


def inspect_root(skills_root=None, *, home=None):
    """Return the findings for one Skill root without changing anything."""
    home = Path(home) if home is not None else claude_home()
    root = Path(skills_root).expanduser() if skills_root is not None else home / "skills"
    report = {"skills_root": str(root), "findings": []}
    if not root.is_dir():
        report["status"] = "missing"
        return report
    findings = report["findings"]
    providers, plugins = {}, {}

    def provide(name, kind, path, plugin=None):
        providers.setdefault(name, []).append({"kind": kind, "path": str(path), "plugin": plugin, "link": path.is_symlink()})

    for entry in sorted(root.iterdir(), key=lambda item: item.name):
        if entry.name.startswith("."):
            continue
        if _broken_link(entry):
            findings.append({"kind": "broken_symlink", "path": str(entry), "target": os.readlink(entry), "repair": "remove_broken_link"})
            continue
        if not entry.is_dir():
            continue
        if (entry / PLUGIN_MANIFEST).is_file():
            manifest = _read_json(entry / PLUGIN_MANIFEST)
            if not isinstance(manifest, dict) or not manifest.get("name"):
                findings.append({"kind": "invalid_plugin_manifest", "path": str(entry / PLUGIN_MANIFEST), "repair": None,
                                 "hint": "plugin.json must be valid JSON with a name; fix it or move the directory out of the Skill root"})
            plugin_name = (manifest or {}).get("name") if isinstance(manifest, dict) else None
            plugin_name = plugin_name or entry.name
            plugins.setdefault(plugin_name, []).append(entry)
            allowed = set()
            skills = entry / "skills"
            if skills.is_dir():
                for child in sorted(skills.iterdir(), key=lambda item: item.name):
                    if _broken_link(child):
                        findings.append({"kind": "broken_symlink", "path": str(child), "target": os.readlink(child), "repair": "remove_broken_link"})
                    elif (child / "SKILL.md").is_file():
                        allowed.add(child / "SKILL.md")
                        provide(_frontmatter_name(child / "SKILL.md") or child.name, "plugin", child, plugin_name)
            for stray in _nested_skill_files(entry, allowed):
                findings.append({"kind": "undiscoverable_skill", "path": str(stray), "repair": None,
                                 "hint": f"plugin {plugin_name} loads only skills/<name>/SKILL.md; move it there"})
            continue
        allowed = {entry / "SKILL.md"} if (entry / "SKILL.md").is_file() else set()
        if allowed:
            provide(_frontmatter_name(entry / "SKILL.md") or entry.name, "skill", entry)
        for stray in _nested_skill_files(entry, allowed):
            hint = ("Claude Code loads only <root>/<name>/SKILL.md; move the Skill up one level, "
                    "or make this directory a plugin with .claude-plugin/plugin.json and skills/<name>/SKILL.md")
            findings.append({"kind": "undiscoverable_skill", "path": str(stray), "repair": None, "hint": hint})

    for name, group in sorted(providers.items()):
        if len(group) < 2:
            continue
        ordered = sorted(group, key=lambda item: (item["kind"] != "plugin", Path(item["path"]).name != name, item["path"]))
        kept = [ordered[0]]
        kept_digests = {tree_digest(ordered[0]["path"])}
        for item in ordered[1:]:
            digest = tree_digest(item["path"]) if item["kind"] == "skill" and not item["link"] else None
            if digest is not None and digest in kept_digests:
                item["repair"] = "retire_identical_duplicate"
                item["sha256"] = digest
            else:
                kept.append(item)
                if item["kind"] == "skill" and not item["link"]:
                    kept_digests.add(tree_digest(item["path"]))
        repairable = [item for item in group if item.get("repair")]
        review = len(kept) > 1
        findings.append({"kind": "duplicate_skill_name", "name": name, "providers": group,
                         "repair": "retire_identical_duplicate" if repairable else None,
                         "needs_review": review,
                         "hint": "plugin Skills are namespaced (plugin:skill) but still load next to a standalone copy; keep one owner"})

    marketplace = _marketplace_plugins(home) if root == home / "skills" else []
    for plugin_name, directories in sorted(plugins.items()):
        same_name = [plugin_id for plugin_id in marketplace if plugin_id.split("@")[0] == plugin_name]
        if len(directories) > 1 or same_name:
            findings.append({"kind": "shadowed_plugin", "name": plugin_name, "repair": None,
                             "directories": [{"path": str(path), "installer_marker": (path / INSTALL_MARKER).is_file()} for path in directories],
                             "marketplace_plugins": same_name,
                             "hint": "keep one installation per plugin name; move stale copies out of the Skill root or uninstall the marketplace copy"})

    report["status"] = "clean" if not findings else "findings"
    return report


def _repair_targets(report):
    for finding in report["findings"]:
        if finding["kind"] == "broken_symlink":
            yield finding, finding["path"], None
        elif finding["kind"] == "duplicate_skill_name":
            for provider in finding["providers"]:
                if provider.get("repair") == "retire_identical_duplicate":
                    yield finding, provider["path"], provider["sha256"]


def apply_repairs(report, backup_root=None):
    """Move each repairable item into a fresh backup directory, verifying it first."""
    root = Path(report["skills_root"])
    backup_base = Path(backup_root).expanduser() if backup_root is not None else default_backup_root()
    resolved_root, resolved_backup = root.resolve(), backup_base.resolve()
    if resolved_backup == resolved_root or resolved_root in resolved_backup.parents:
        raise ValueError("the backup root must be outside the Skill root, or Claude Code would load the backups")
    targets = list(_repair_targets(report))
    if not targets:
        return {"backup": None, "applied": []}
    destination = backup_base / f"{time.strftime('%Y%m%dT%H%M%S')}-{os.getpid()}"
    destination.mkdir(parents=True, exist_ok=False)
    applied = []
    for finding, source_text, expected in targets:
        source = Path(source_text)
        action = {"kind": finding["kind"], "path": source_text}
        if finding["kind"] == "broken_symlink":
            if not _broken_link(source):
                applied.append({**action, "status": "skipped", "reason": "no longer a broken link"})
                continue
            action["target"] = os.readlink(source)
        elif not source.is_dir() or source.is_symlink() or tree_digest(source) != expected:
            applied.append({**action, "status": "skipped", "reason": "changed since inspection"})
            continue
        backup = destination / source.relative_to(root)
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(backup))
        if expected is not None and tree_digest(backup) != expected:
            applied.append({**action, "status": "failed", "backup": str(backup), "reason": "backup readback mismatch; the original is in the backup"})
            continue
        applied.append({**action, "status": "moved", "backup": str(backup)})
    (destination / "manifest.json").write_text(json.dumps({"skills_root": str(root), "applied": applied}, indent=2) + "\n", encoding="utf-8")
    return {"backup": str(destination), "applied": applied}


def diagnose(skills_root=None, *, apply=False, backup_root=None, home=None):
    report = inspect_root(skills_root, home=home)
    if not apply or report["status"] != "findings":
        return report
    outcome = apply_repairs(report, backup_root)
    after = inspect_root(skills_root, home=home)
    after.update(outcome)
    after["status"] = "repaired" if after["status"] == "clean" else "needs_review"
    return after


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skills-root", type=Path, help="Skill root to inspect (default: $CLAUDE_CONFIG_DIR/skills or ~/.claude/skills; a project's .claude/skills also works)")
    parser.add_argument("--apply", action="store_true", help="Repair broken links and identical duplicate Skills after backing them up")
    parser.add_argument("--backup-root", type=Path, help="Where backups go (default: <claude home>/qin-skill-packs/doctor-backups)")
    args = parser.parse_args(argv)
    try:
        result = diagnose(args.skills_root, apply=args.apply, backup_root=args.backup_root)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "refused", "reason": f"{type(error).__name__}: {error}"}, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in {"clean", "missing", "repaired"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
