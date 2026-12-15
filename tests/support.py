"""Shared helpers for the pack-level regression tests (standard library only)."""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / "plugin"
SKILLS = PLUGIN / "skills"
sys.path.insert(0, str(REPO / "tools"))

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^(```|~~~)")


def manifest():
    return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


def skill_dirs():
    return sorted(path for path in SKILLS.iterdir() if (path / "SKILL.md").is_file())


def frontmatter(path):
    """Parse the simple YAML subset used by this pack: scalars and folded (>-) blocks."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError(f"{path}: missing frontmatter")
    fields, key, folded = {}, None, []
    for line in match.group(1).split("\n"):
        if line.startswith("  ") and key:
            folded.append(line.strip())
            fields[key] = " ".join(folded)
            continue
        name, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"{path}: cannot parse frontmatter line {line!r}")
        key, folded = name.strip(), []
        value = value.strip()
        fields[key] = "" if value in (">-", ">", "|", "|-") else value.strip('"')
    return fields, text[match.end():]


def slug(heading):
    text = re.sub(r"[`*_]|\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors(path):
    found, in_fence = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.startswith("#"):
            found.add(slug(line.lstrip("#")))
        for explicit in re.findall(r"<a (?:name|id)=\"([^\"]+)\"", line):
            found.add(explicit)
        for block in re.findall(r"\^([A-Za-z0-9-]+)\s*$", line):
            found.add(block)
    return found


def markdown_links(path):
    """Yield (line number, target) for Markdown links outside fenced code blocks and inline code."""
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            yield number, target
