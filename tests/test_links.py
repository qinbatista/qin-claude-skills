import unittest
from urllib.parse import unquote

from support import PLUGIN, REPO, anchors, markdown_links

ROOTS = [PLUGIN, REPO / "docs", REPO / ".claude", REPO / "skills"]
TOP_LEVEL = ["README.md", "README.zh.md", "CHANGELOG.md", "CONTRIBUTING.md", "CLAUDE.md"]


def documents():
    for root in ROOTS:
        if root.is_dir():
            yield from sorted(path for path in root.rglob("*.md") if "tests" not in path.relative_to(REPO).parts[:-1] or root != PLUGIN)
    for name in TOP_LEVEL:
        if (REPO / name).is_file():
            yield REPO / name


class LinkTests(unittest.TestCase):
    def test_relative_links_and_anchors_resolve(self):
        broken = []
        cache = {}
        for document in documents():
            for line, target in markdown_links(document):
                if target.startswith(("http://", "https://", "mailto:", "app://")) or "${" in target:
                    continue
                path_part, _, fragment = target.partition("#")
                resolved = (document.parent / unquote(path_part)).resolve() if path_part else document
                if not resolved.exists():
                    broken.append(f"{document.relative_to(REPO)}:{line}: missing {target}")
                    continue
                if fragment and resolved.suffix == ".md":
                    known = cache.setdefault(resolved, anchors(resolved))
                    if fragment.lower() not in known and fragment not in known:
                        broken.append(f"{document.relative_to(REPO)}:{line}: missing anchor {target}")
        self.assertEqual(broken, [], "\n".join(broken))

    def test_installed_payload_links_stay_inside_plugin(self):
        escaping = []
        for document in sorted(PLUGIN.rglob("*.md")):
            if "tests" in document.relative_to(PLUGIN).parts:
                continue
            for line, target in markdown_links(document):
                path_part = target.partition("#")[0]
                if not path_part or path_part.startswith(("http://", "https://", "mailto:")) or "${" in path_part:
                    continue
                resolved = (document.parent / unquote(path_part)).resolve()
                if PLUGIN.resolve() not in resolved.parents and resolved != PLUGIN.resolve():
                    escaping.append(f"{document.relative_to(REPO)}:{line}: {target}")
        self.assertEqual(escaping, [], "installed Skills cannot link outside plugin/:\n" + "\n".join(escaping))


if __name__ == "__main__":
    unittest.main()
