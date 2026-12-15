"""The installed payload must not depend on Codex at runtime."""
import re
import unittest

from support import PLUGIN, REPO

FORBIDDEN = [
    (re.compile(r"~/\.codex|\.codex/|\"\.codex\"|'\.codex'|CODEX_HOME"), "Codex home"),
    (re.compile(r"~/\.agents|\.agents/skills/qin-|\.agents/skills/(?:qin-codex-skills|qin-unity-skills)"), "Codex Skill directory"),
    (re.compile(r"CODEX_[A-Z_]+"), "Codex environment variable"),
    (re.compile(r"\bcodex (?:exec|plugin|mcp)\b"), "Codex CLI"),
]
# Shared on-disk schema identifiers kept byte-compatible with the Codex edition (see docs/ARCHITECTURE.md).
ALLOWED = re.compile(r"BEGIN CODEX|END CODEX|codex_session_key|codex-project-result|CODEX_PARITY")
# A line ending in this marker names Codex paths only to detect or exclude them, never to use them.
DETECTION_ONLY = "isolation: detection-only"


def runtime_files():
    for path in sorted(PLUGIN.rglob("*")):
        relative = path.relative_to(PLUGIN).parts
        if path.is_file() and "tests" not in relative and path.suffix in {".py", ".md", ".json", ".sh", ".txt", ".yaml", ".yml"}:
            yield path


class IsolationTests(unittest.TestCase):
    def test_no_codex_runtime_coupling(self):
        hits = []
        for path in runtime_files():
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if DETECTION_ONLY in line:
                    continue
                cleaned = ALLOWED.sub("", line)
                for pattern, label in FORBIDDEN:
                    if pattern.search(cleaned):
                        hits.append(f"{path.relative_to(REPO)}:{number}: {label}: {line.strip()[:120]}")
        self.assertEqual(hits, [], "\n".join(hits))

    def test_no_private_paths_or_vault_content(self):
        private = re.compile(r"/Users/[A-Za-z0-9._-]+/|LLM Memory/Projects/")
        hits = [f"{path.relative_to(REPO)}" for path in runtime_files() if private.search(path.read_text(encoding="utf-8", errors="ignore"))]
        self.assertEqual(hits, [], "machine-specific paths in the payload:\n" + "\n".join(hits))


if __name__ == "__main__":
    unittest.main()
