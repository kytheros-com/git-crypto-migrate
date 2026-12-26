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

    def test_package_layout(self):
        packages = """
            types primitives construction assurance authorization attestation
            composition remediation cli external_read external_write external_sign
        """.split()
        expected = {PACKAGE, *(PACKAGE / name for name in packages)}
        self.assertEqual({p.parent for p in SRC.rglob("__init__.py")}, expected)
        self.assertTrue((PACKAGE / "types/u64.py").is_file())
        for module in SRC.rglob("*.py"):
            self.assertIn(module.parent, expected)

    def test_inert_initializers(self):
        for path in SRC.rglob("__init__.py"):
            with self.subTest(path=path):
                tree = ast.parse(path.read_bytes())
                self.assertIsNotNone(ast.get_docstring(tree))
                self.assertEqual(len(tree.body), 1)

    def test_types_resolution(self):
        self.assertNotIn(str(PACKAGE), sys.path)
        self.assertIsNone(PathFinder.find_spec("types", [str(SRC)]))
        spec = PathFinder.find_spec("git_crypto_migrate.types", [str(PACKAGE)])
        assert spec is not None
        self.assertEqual(spec.origin, str(PACKAGE / "types/__init__.py"))
