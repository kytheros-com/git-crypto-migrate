"""Black-box controls for discovery, graph paths and incomplete inspections."""

import itertools
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = tomllib.loads((ROOT / "tests/fixtures/imports.toml").read_text())
PACKAGES = """
types primitives external_read external_write external_sign construction
assurance authorization attestation remediation composition cli
""".split()


def qualified(name: str) -> str:
    return "git_crypto_migrate" + ("." + name if name else "")


class Dependencies(unittest.TestCase):
    def check_tree(self, files, status, *, missing=None, fifo=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "git_crypto_migrate"
            for name in ["", *PACKAGES]:
                if name != missing:
                    (root / name).mkdir()
                    (root / name / "__init__.py").touch()
            for name, source in files.items():
                (root / name).write_text(source)
            if fifo:
                os.mkfifo(root / "types" / "pipe.py")
            result = subprocess.run(
                [sys.executable, "-IB", ROOT / "scripts/check-dependencies.py", "--src", directory],
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(result.returncode, status, result.stderr)
            if status == 2:
                self.assertTrue(result.stderr.startswith("incomplete: "), result.stderr)
                self.assertEqual(result.stdout, "")
            return result

    def test_population(self):
        result = self.check_tree(FIXTURES["valid"], 0)
        expected = [
            "",
            *PACKAGES,
            "types.id",
            "external_read.api",
            "external_sign.api",
            "external_write.api",
            "assurance.check",
            "construction.build",
            "composition.verify",
            "composition.execute",
        ]
        self.assertCountEqual(
            result.stdout.splitlines(), ["checked " + qualified(name) for name in expected]
        )
        self.assertEqual(result.stderr, "")

    def expect_route(self, files, route):
        result = self.check_tree(files, 1)
        expected = "forbidden: " + " -> ".join(map(qualified, route))
        self.assertIn(expected, result.stderr.splitlines())
        self.assertTrue(all(line.startswith("forbidden: ") for line in result.stderr.splitlines()))

    def test_routes(self):
        for case in FIXTURES["negative"]:
            with self.subTest(route=case["route"]):
                self.expect_route(case["files"], case["route"])

    def test_external_pairs(self):
        names = ["external_read", "external_write", "external_sign"]
        for origin, target in itertools.permutations(names, 2):
            with self.subTest(origin=origin, target=target):
                self.expect_route(
                    {f"{origin}/__init__.py": f"from .. import {target}"}, [origin, target]
                )

    def test_named_pipe(self):
        result = self.check_tree({}, 2, fifo=True)
        self.assertIn("unsupported non-regular source", result.stderr)
        self.assertIn("pipe.py", result.stderr)

    def test_incomplete(self):
        for reason, source in FIXTURES["incomplete"].items():
            with self.subTest(reason=reason):
                result = self.check_tree({"assurance/check.py": source}, 2)
                self.assertIn(reason, result.stderr)
        for source in ["__import__('x')", "getattr(x, y)", "@registry.register\ndef f(): pass"]:
            with self.subTest(source=source):
                result = self.check_tree({"assurance/check.py": source}, 2)
                self.assertIn("unsupported loading", result.stderr)
        result = self.check_tree({}, 2, missing="cli")
        self.assertIn("missing package git_crypto_migrate.cli", result.stderr)
