"""Strict mypy controls. Never import or execute the supplied texts."""

import tomllib
from pathlib import Path

from .mypy_control import ROOT, check


def test_static_contract(tmp_path: Path):
    controls = tomllib.loads((ROOT / "tests/fixtures/u64.toml").read_text())
    passing = controls["passing"]
    assert check(tmp_path / "passing.py", passing, 0) == []
    changes = controls["changes"]
    assert len({change["after"] for change in changes}) == len(changes) == 9
    for i, change in enumerate(changes):
        lines = passing.splitlines()
        assert lines.count(change["before"]) == 1
        index = lines.index(change["before"])
        lines[index] = change["after"]
        path = tmp_path / f"negative_{i}.py"
        assert check(path, "\n".join(lines) + "\n", 1) == [
            f"{path}:{index + 1}: error: {change['diagnostic']}"
        ]
