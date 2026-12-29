"""Require production dispatch to account for every declared algorithm."""

import ast
import subprocess
import sys
from pathlib import Path
from typing import Any

from .mypy_control import ROOT

PACKAGE = Path("src/git_crypto_migrate")
TYPES = PACKAGE / "types/hashing.py"
PROVIDER = PACKAGE / "primitives/hashing.py"


def test_algorithm_dispatch(tmp_path: Path):
    original = (ROOT / TYPES).read_text()
    shadow = tmp_path / "extended.py"
    for domains in (
        (),
        ("ObjectFormat",),
        ("DigestAlgorithm",),
        ("ObjectFormat", "DigestAlgorithm"),
    ):
        source = original
        decisions: dict[tuple[Path, str], tuple[str, ...]] = {}
        for domain in domains:
            header = f"class {domain}(Enum):"
            assert source.count(header) == 1
            source = source.replace(header, header + '\n    REVIEW_ONLY = "review_only"')
            width = "_object_width" if domain == "ObjectFormat" else "_digest_width"
            decisions[TYPES, width] = (domain,)
        if domains:
            decisions[PROVIDER, "_message_limit"] = domains
            decisions[PROVIDER, "_consume"] = domains
        shadow.write_text(source)
        result = subprocess.run(
            [
                sys.executable,
                "-IB",
                "-m",
                "mypy",
                "--no-incremental",
                "--no-error-summary",
                "--shadow-file",
                str(TYPES),
                str(shadow),
                str(PACKAGE),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == int(bool(domains)), (result.stdout, result.stderr)
        assert not result.stderr
        for line in result.stdout.splitlines():
            filename, number, diagnostic = line.split(":", 2)
            path = Path(filename)
            tree = ast.parse(source if path == TYPES else (ROOT / path).read_text())
            (function,) = (
                node.name
                for node in tree.body
                if isinstance(node, ast.FunctionDef)
                and node.end_lineno
                and node.lineno <= int(number) <= node.end_lineno
            )
            affected = decisions.pop((path, function))
            assert 'error: Argument 1 to "assert_never"' in diagnostic
            assert 'expected "Never"  [arg-type]' in diagnostic
            for domain in affected:
                assert f"{domain}.REVIEW_ONLY" in diagnostic
        assert not decisions


def test_impossible_selection(monkeypatch):
    import pytest

    from git_crypto_migrate.primitives import hashing
    from git_crypto_migrate.types import hashing as roles
    from git_crypto_migrate.types.dimensions import ByteLength
    from git_crypto_migrate.types.u64 import U64

    unknown: Any = object()
    for decision in (roles._object_width, roles._digest_width, hashing._message_limit):
        with pytest.raises(AssertionError, match="unreachable"):
            decision(unknown)
    # Isolate provider selection after a simulated faulty length decision.
    monkeypatch.setattr(hashing, "_message_limit", lambda _: 0)
    zero = ByteLength(magnitude=U64(value=0))
    with pytest.raises(AssertionError, match="unreachable"):
        hashing._consume(unknown, iter(()), zero, zero)
