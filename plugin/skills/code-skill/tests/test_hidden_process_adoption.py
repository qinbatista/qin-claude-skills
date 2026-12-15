"""Keep maintained runtime and test launches on the same invisible process policy."""
import ast
import os
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = ROOT.parents[1]
SHARED_HELPER = ROOT / 'code-skill' / 'scripts' / 'hidden_process.py'


def pack_skills():
    return sorted(path for path in ROOT.iterdir() if path.is_dir() and not path.name.startswith('.') and (path / 'SKILL.md').is_file())


def standalone_policy_copies():
    """Python files in this repository that define their own top-level hidden_process_options."""
    copies = []
    for directory, names, files in os.walk(REPOSITORY):
        names[:] = sorted(name for name in names if name not in {'.git', 'Cache', 'node_modules', '__pycache__'} and not name.startswith('.venv'))
        for name in sorted(files):
            path = Path(directory) / name
            if path.suffix != '.py' or path == SHARED_HELPER:
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
            if 'def hidden_process_options' in text:
                tree = ast.parse(text)
                copies.extend((path, node) for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'hidden_process_options')
    return copies
LAUNCHES = {'run', 'Popen', 'call', 'check_call', 'check_output', 'getoutput', 'getstatusoutput'}


def uncovered_launches(source):
    tree = ast.parse(source)
    modules = {'subprocess'}
    functions = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.asname or alias.name for alias in node.names if alias.name == 'subprocess')
        elif isinstance(node, ast.ImportFrom) and node.module == 'subprocess':
            functions.update(alias.asname or alias.name for alias in node.names if alias.name in LAUNCHES)
    failures = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        launch = (isinstance(func, ast.Name) and func.id in functions) or (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id in modules and func.attr in LAUNCHES)
        if not launch:
            continue
        guarded = any(keyword.arg is None and isinstance(keyword.value, ast.Call) and (isinstance(keyword.value.func, ast.Name) and keyword.value.func.id == 'hidden_process_options' or isinstance(keyword.value.func, ast.Attribute) and keyword.value.func.attr == 'hidden_process_options') for keyword in node.keywords)
        if not guarded:
            failures.append(node.lineno)
    return failures


class HiddenProcessAdoptionTests(unittest.TestCase):
    def test_every_managed_runtime_and_test_launch_uses_hidden_options(self):
        failures = []
        count = 0
        for skill in pack_skills():
            for area in ('scripts', 'tests'):
                for path in sorted((skill / area).rglob('*.py')):
                    count += 1
                    try:
                        failures.extend(f'{path.relative_to(ROOT)}:{line}' for line in uncovered_launches(path.read_text(encoding='utf-8')))
                    except SyntaxError as error:
                        failures.append(f'{path.relative_to(ROOT)}:{error.lineno}: not parseable by this interpreter')
        self.assertGreater(count, 0)
        self.assertEqual(failures, [])

    def test_guard_detects_aliases_and_allows_shared_helper(self):
        self.assertEqual(uncovered_launches('import subprocess as sp\nsp.run(cmd)'), [2])
        self.assertEqual(uncovered_launches('from subprocess import Popen as launch\nlaunch(cmd)'), [2])
        self.assertEqual(uncovered_launches('import subprocess as sp\nsp.run(cmd, **hidden_process_options())'), [])
        self.assertEqual(uncovered_launches('import subprocess\nsubprocess.run(cmd, **hidden_process.hidden_process_options())'), [])

    def test_standalone_policy_copies_match_shared_helper(self):
        tree = ast.parse(SHARED_HELPER.read_text(encoding="utf-8"))
        shared = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'hidden_process_options')
        for path, copy in standalone_policy_copies():
            with self.subTest(path=path.relative_to(REPOSITORY).as_posix()):
                self.assertEqual(ast.dump(copy), ast.dump(shared))


if __name__ == '__main__':
    unittest.main()
