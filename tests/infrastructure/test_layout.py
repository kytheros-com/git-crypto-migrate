"""Phase 0B.1 checkout and development interpreter controls."""

import ast
import sys
import sysconfig
import tomllib
import unittest
from importlib.machinery import PathFinder
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
PACKAGE = SRC / "git_crypto_migrate"


class Layout(unittest.TestCase):
    def test_baseline(self):
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text())
        baseline = metadata["tool"]["git-crypto-migrate"]["development-python"]
        self.assertEqual(sys.implementation.name, "cpython")
        self.assertEqual(sys.version.split()[0], baseline)
        self.assertEqual(sysconfig.get_config_var("Py_GIL_DISABLED"), 0)
        self.assertTrue(sys._is_gil_enabled())

    def test_inert_scaffold(self):
        paths = list(SRC.rglob("*.py"))
        self.assertEqual(len(paths), 13)
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(path.name, "__init__.py")
                tree = ast.parse(path.read_bytes())
                self.assertIsNotNone(ast.get_docstring(tree))
                self.assertEqual(len(tree.body), 1)

    def test_types_resolution(self):
        self.assertNotIn(str(PACKAGE), sys.path)
        self.assertIsNone(PathFinder.find_spec("types", [str(SRC)]))
        spec = PathFinder.find_spec("git_crypto_migrate.types", [str(PACKAGE)])
        assert spec is not None
        self.assertEqual(spec.origin, str(PACKAGE / "types/__init__.py"))
