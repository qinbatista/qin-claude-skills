#!/usr/bin/env python3
"""Resolve exact project identity and the shared Obsidian vault; search its history.

This module is the shared library behind Project Memory's writers and readers.
The Claude edition keeps no client-local memory store: durable history lives
only in the shared vault's `AI Memory/events.jsonl`, written and searched
through the vault's own `AI Memory/ai_memory.py` runtime.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
if os.name == "nt":
    import msvcrt
elif os.name == "posix":
    import fcntl
else:
    raise RuntimeError(f"Unsupported host OS for project memory locking: {os.name}")
from pathlib import Path, PurePosixPath


DEFAULT_VAULT = Path.home() / "Documents" / "Obsidian" / "LLM Memory"
VAULT_ENVIRONMENT = "CLAUDE_OBSIDIAN_VAULT"
SESSION_ENVIRONMENT = "CLAUDE_CODE_SESSION_ID"
VERIFICATION_STATUS_VALUES = ("passed", "partial", "failed", "not-run")
SESSION_ID_PATTERN = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE)
CLAUDE_SKILLS_OWNER = "Global Claude Skills"
# Owner names are shared vault data. Codex spellings stay so history written by
# the Codex edition of these Skills keeps resolving to its existing owner.
PROJECT_OWNER_ALIASES = {
    "global-claude-skills": CLAUDE_SKILLS_OWNER,
    "qin-claude-skills": CLAUDE_SKILLS_OWNER,
    "global-codex-skills": "Global Codex Skills",
    "qin-codex-skills": "Global Codex Skills",
}
SENSITIVE_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_-])(?:sk|rk|pk)-[A-Za-z0-9_-]{12,}"),
    re.compile(r"(?:api[_-]?key|secret|password|token)\s*[:=]\s*[^\s,;]{8,}", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"https?://[^\s/:]+:[^\s/@]+@", re.IGNORECASE),
    re.compile(r"(?<![A-Za-z0-9])/(?:Users|home)/[A-Za-z0-9._-]+/", re.IGNORECASE),
    re.compile(r"(?<![A-Za-z0-9])\\(?:Users|home)\\[A-Za-z0-9._-]+\\", re.IGNORECASE),
    re.compile(r"(?<![A-Za-z0-9])[A-Z]:[\\/]Users[\\/][^\s]+", re.IGNORECASE),
    re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
)


def claude_home():
    """Claude Code's configuration directory: CLAUDE_CONFIG_DIR, then ~/.claude."""
    configured = str(os.environ.get("CLAUDE_CONFIG_DIR", "")).strip()
    return Path(configured).expanduser() if configured else Path.home() / ".claude"


def claude_session_id(value=""):
    """Return a UUID session id from the argument or CLAUDE_CODE_SESSION_ID, else ''."""
    for candidate in (value, os.environ.get(SESSION_ENVIRONMENT, "")):
        text = str(candidate or "").strip()
        if SESSION_ID_PATTERN.fullmatch(text):
            return text.lower()
    return ""


def _acquire_file_lock(lock_handle):
    if os.name == "nt":
        lock_handle.seek(0, os.SEEK_END)
        if lock_handle.tell() == 0:
            lock_handle.write("\0")
            lock_handle.flush()
        lock_handle.seek(0)
        msvcrt.locking(lock_handle.fileno(), msvcrt.LK_LOCK, 1)
    else:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX)


def _single_line(value, field_name, required=True, max_length=1200):
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if required and not text:
        raise ValueError(f"{field_name} is required")
    if any(pattern.search(text) for pattern in SENSITIVE_PATTERNS):
        raise ValueError(f"{field_name} contains private or secret-like content")
    return text[:max_length]


def _canonical_project_owner(value):
    normalized = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    return PROJECT_OWNER_ALIASES.get(normalized, str(value or "").strip())


def _slug(value, fallback="item"):
    normalized = re.sub(r"[^a-z0-9._-]+", "-", str(value).strip().lower()).strip("-._")
    return normalized[:80] or f"{fallback}-{hashlib.sha256(str(value).encode()).hexdigest()[:10]}"


def _project_identity(project_root):
    root = Path(project_root).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError("project_root must be an existing directory")
    name = root.name or "project"
    path_hash = hashlib.sha256(str(root).encode()).hexdigest()[:10]
    return {
        "name": name,
        "root": ".",
        "key": f"{_slug(name, 'project')}-{path_hash}",
        "owner": _canonical_project_owner(_registered_owner(root, require_registration=True) or ""),
    }


def _normalize_files(project_root, file_values):
    root = Path(project_root).expanduser().resolve()
    normalized = []
    for file_value in file_values:
        candidate = Path(file_value).expanduser()
        relative = candidate.resolve().relative_to(root) if candidate.is_absolute() else PurePosixPath(candidate.as_posix())
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError(f"file must be inside project_root: {file_value}")
        relative_text = relative.as_posix()
        if relative_text not in normalized:
            normalized.append(relative_text)
    if not normalized:
        raise ValueError("at least one --file is required")
    return normalized


def _readable_directory(value, require_absolute=False, require_memory=True):
    if not str(value or "").strip():
        return None
    candidate = Path(value).expanduser()
    if require_absolute and not candidate.is_absolute():
        return None
    try:
        resolved = candidate.resolve() if candidate.is_dir() and os.access(candidate, os.R_OK) else None
        if resolved is None or not require_memory:
            return resolved
        return resolved if (resolved / "AI Memory" / "ai_memory.py").is_file() and (resolved / "Projects").is_dir() else None
    except OSError:
        return None


def _obsidian_config_paths():
    home = Path.home()
    if os.name == "nt":
        return [home / "AppData" / "Roaming" / "obsidian" / "obsidian.json"]
    if sys.platform == "darwin":
        return [home / "Library" / "Application Support" / "obsidian" / "obsidian.json"]
    return [home / ".config" / "obsidian" / "obsidian.json"]


def _configured_open_vault():
    for config_path in _obsidian_config_paths():
        try:
            payload = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        vaults = payload.get("vaults", {}) if isinstance(payload, dict) else {}
        if not isinstance(vaults, dict):
            continue
        open_entries = [entry for entry in vaults.values() if isinstance(entry, dict) and entry.get("open") is True]
        for entry in sorted(open_entries, key=lambda candidate: str(candidate.get("path", ""))):
            resolved = _readable_directory(entry.get("path"), require_absolute=True)
            if resolved is not None:
                return resolved
    return None


def _resolve_vault(vault=None, project_root=None):
    if vault is not None:
        return _readable_directory(vault, require_memory=False)
    configured_path = os.environ.get(VAULT_ENVIRONMENT, "").strip()
    if configured_path:
        return _readable_directory(configured_path)
    return _configured_open_vault() or _readable_directory(DEFAULT_VAULT)


def _normalized_registered_root(project_root):
    root = _normalize_project_root(project_root)
    home = _normalize_project_root(Path.home())
    if root == home:
        return "/"
    if root.startswith(home + "/"):
        return root[len(home):]
    return root


def _normalize_project_root(value):
    path = Path(value)
    if str(value).startswith("~/"):
        path = Path.home() / str(value)[2:]
    return path.resolve().as_posix().lower().rstrip("/")


def _sorted_registered_owner_entries(entries):
    return tuple(sorted(entries, key=lambda item: len(item[0]), reverse=True))


def _home_project_owner_roots():
    """Claude's configuration roots; only the root and its skills/ subtree belong to the Skill owner."""
    roots = [(claude_home(), CLAUDE_SKILLS_OWNER)]
    default = Path.home() / ".claude"
    if roots[0][0] != default:
        roots.append((default, CLAUDE_SKILLS_OWNER))
    return tuple(roots)


# Paths are deliberately relative to the user's Documents folder. Old and
# current locations may coexist here so moving a repository does not split its
# durable change history. The Codex pack's source checkout keeps its Codex
# owner so both clients extend the same shared history for that repository.
DOCUMENT_PROJECT_OWNER_ROOTS = (
    ("ClaudeSkills/qin-claude-skills", CLAUDE_SKILLS_OWNER),
    ("AIProject/qin-codex-skills", "Global Codex Skills"),
    ("Muse/SVGDrawer", "SVGDrawer"),
    ("Muse/MuseAI", "MuseAI"),
    ("Muse/UserExamples", "MuseAI"),
    ("FilesManagement/Destiny", "Destiny"),
    ("PythonProject/XNews", "XNews"),
    ("Muse/taggingapilandingpage", "TaggingAPILandingPage"),
    ("PythonProject/Agent-ImageEdtior", "AgentImageEditor"),
    ("DockerProject/Docker-Mokozoo", "Mokozoo"),
)


# Read data only from an installed Unity companion pack in Claude's skills root.
# Installed by the Unity pack's tools/install.py at <claude home>/skills/qin-claude-unity-skill/.
COMPANION_PACK_NAMES = ("qin-claude-unity-skill",)
COMPANION_OWNER_FILE = Path("skills/unity-code-skill/assets/project-memory-owners.json")
# These two general project owners historically share their name with a companion checkout.
SHARED_COMPANION_OWNERS = {"Destiny", "XNews"}
# This historical checkout has an owner different from its folder name. If its
# declaration disappears, deriving a new vault owner from the name splits history.
LEGACY_RENAMED_ROOT = "YofaGames/SpriteTamer"


class ProjectOwnerRegistryUnavailable(ValueError):
    """An established renamed checkout requires its installed owner declaration."""


def _companion_owner_catalogs():
    """Candidate installed companion catalogs under Claude's skills root, in precedence order."""
    return tuple(claude_home() / "skills" / pack / COMPANION_OWNER_FILE for pack in COMPANION_PACK_NAMES)


def _companion_project_owner_paths(home):
    home = home.resolve()
    documents = home / "Documents"
    catalog = next((candidate for candidate in _companion_owner_catalogs() if os.path.lexists(candidate)), None)
    if catalog is None:
        return ()
    try:
        if catalog.resolve() != catalog or not catalog.is_file() or catalog.stat().st_size > 65536:
            return ()
        data = json.loads(catalog.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError, RuntimeError):
        return ()
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        return ()
    rows = data.get("document_roots")
    if not isinstance(rows, list) or len(rows) > 256:
        return ()
    entries = []
    built_in_owners = {owner.casefold() for path, owner in (*_home_project_owner_roots(), *DOCUMENT_PROJECT_OWNER_ROOTS)}
    seen = {path.casefold() for path, owner in DOCUMENT_PROJECT_OWNER_ROOTS}
    for row in rows:
        if not isinstance(row, list) or len(row) != 2 or not all(isinstance(value, str) for value in row):
            return ()
        relative, owner = row
        parts = relative.split("/")
        if len(parts) != 2 or "cache" in (part.casefold() for part in parts) or relative.casefold() in seen:
            return ()
        if not all(re.fullmatch(r"[\w-]+(?:[ .][\w-]+)*", value) and len(value) <= 160 for value in (*parts, owner)):
            return ()
        if _canonical_project_owner(owner).casefold() in built_in_owners and not (owner in SHARED_COMPANION_OWNERS and owner == parts[1]):
            return ()
        candidate = documents / relative
        try:
            if candidate.resolve() != candidate:
                continue
        except (OSError, RuntimeError):
            continue
        seen.add(relative.casefold())
        entries.append((candidate, owner))
    return tuple(entries)


def _registered_project_owner_paths():
    home = Path.home()
    entries = list(_home_project_owner_roots())
    entries.extend((home / "Documents" / relative, owner) for relative, owner in DOCUMENT_PROJECT_OWNER_ROOTS)
    entries.extend(_companion_project_owner_paths(home))
    return tuple(entries)


def _registered_project_owners():
    return _sorted_registered_owner_entries(
        (_normalized_registered_root(prefix), owner)
        for prefix, owner in _registered_project_owner_paths()
    )


def _registered_owner(record_root, *, require_registration=False):
    if str(record_root or "").strip() in {"", "."}:
        return None
    root = _normalized_registered_root(record_root)
    home_roots = {_normalized_registered_root(path) for path, owner in _home_project_owner_roots()}
    for registered_root, owner in _registered_project_owners():
        # User configuration roots can host unrelated plugins, projects and sessions.
        # Only the root and its Skill directory share the global Skill owner.
        if registered_root in home_roots and root != registered_root and not (root == registered_root + "/skills" or root.startswith(registered_root + "/skills/")):
            continue
        if root == registered_root + "/cache" or root.startswith(registered_root + "/cache/"):
            continue
        if root == registered_root or root.startswith(registered_root + "/"):
            return owner
    if not require_registration:
        return None
    protected = _normalized_registered_root(Path.home() / "Documents" / LEGACY_RENAMED_ROOT)
    relative = PurePosixPath(root)
    if relative.is_relative_to(protected) and relative.relative_to(protected).parts[:1] != ("cache",):
        raise ProjectOwnerRegistryUnavailable(f"Restore the installed Unity companion owner registry ({COMPANION_OWNER_FILE.as_posix()}) before using this checkout's memory.")
    return None


def _project_key_for_root(project_root):
    root = Path(project_root).expanduser().resolve()
    path_hash = hashlib.sha256(str(root).encode()).hexdigest()[:10]
    return f"{_slug(root.name or 'project', 'project')}-{path_hash}"


def _registered_owner_project_keys(owner):
    if not owner:
        return set()
    return {
        _project_key_for_root(root)
        for root, registered_owner in _registered_project_owner_paths()
        if registered_owner == owner
    }


def _vault_runtime(vault_path):
    runtime_path = Path(vault_path) / "AI Memory" / "ai_memory.py"
    if not runtime_path.is_file():
        raise ValueError("configured Obsidian vault has no AI Memory runtime")
    spec = importlib.util.spec_from_file_location("project_change_memory_vault_runtime", runtime_path)
    if spec is None or spec.loader is None:
        raise ValueError("configured Obsidian vault runtime cannot be loaded")
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    return runtime


def search_history(project_root=None, module="", files=None, query="", max_results=5, vault=None, task_name="", session_id="", task_group="", all_projects=False):
    """Search the shared vault's event history for one exact project owner (read-only)."""
    if project_root is None and not all_projects:
        raise ValueError("project-root is required; all_projects is for explicit audits only")
    if project_root is not None and all_projects:
        raise ValueError("use project-root or all_projects, not both")
    owner = ""
    selected = []
    if project_root is not None:
        project = _project_identity(project_root)
        owner = project.get("owner") or project["name"]
        selected = _normalize_files(project_root, files) if files else []
    elif files:
        raise ValueError("file filters require project-root")
    if len(selected) > 1:
        raise ValueError("search accepts at most one --file")
    vault_path = _resolve_vault(vault, project_root)
    if vault_path is None or not (vault_path / "AI Memory" / "ai_memory.py").is_file():
        return {"status": "pending", "reason": "obsidian_vault_unavailable", "matches": []}
    runtime = _vault_runtime(vault_path)
    search = getattr(runtime, "search_events", None)
    if not callable(search):
        return {"status": "pending", "reason": "vault_search_unavailable", "matches": []}
    arguments = {"project": owner, "module": module, "query": query, "limit": max(1, min(int(max_results), 25)), "task_name": task_name, "session_id": claude_session_id(session_id), "task_group": task_group, "all_projects": all_projects}
    if selected:
        arguments["file_path"] = selected[0]
    result = search(**arguments)
    return {**result, "project": owner, "vault": vault_path.name, "history_document": "AI Memory/events.jsonl"}


def memory_status(vault=None):
    vault_path = _resolve_vault(vault)
    available = vault_path is not None and (vault_path / "AI Memory" / "ai_memory.py").is_file()
    return {"status": "ready", "obsidian": {"status": "available" if available else "unavailable", "vault": vault_path.name if available else ""}}


def main():
    parser = argparse.ArgumentParser(description="Search exact-project history in the shared Obsidian vault")
    parser.add_argument("--vault", type=Path)
    subparsers = parser.add_subparsers(dest="command", required=True)
    search_parser = subparsers.add_parser("search")
    search_parser.add_argument("--project-root", type=Path)
    search_parser.add_argument("--all-projects", action="store_true", help="Explicit cross-project audit only")
    search_parser.add_argument("--module", default="")
    search_parser.add_argument("--file", action="append", default=[], help="One exact project-relative file")
    search_parser.add_argument("--query", default="")
    search_parser.add_argument("--max-results", type=int, default=5)
    search_parser.add_argument("--task-name", default=os.environ.get("QIN_TASK_NAME", ""))
    search_parser.add_argument("--task-group", default=os.environ.get("QIN_TASK_GROUP", ""))
    search_parser.add_argument("--session-id", default="", help=f"Defaults to {SESSION_ENVIRONMENT}")
    subparsers.add_parser("status")
    args = parser.parse_args()
    if args.command == "search" and args.project_root is None and not args.all_projects:
        parser.error("search needs --project-root (use --all-projects only for an explicit cross-project audit)")
    if args.command == "search":
        output = search_history(args.project_root, args.module, args.file, args.query, args.max_results, args.vault, args.task_name, args.session_id, args.task_group, args.all_projects)
    else:
        output = memory_status(args.vault)
    print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
