"""Strict mypy controls. Never import or execute the supplied texts."""

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def check(path: Path, text: str, status: int) -> list[str]:
    path.write_text(text)
    result = subprocess.run(
        [
            sys.executable,
            "-IB",
            "-m",
            "mypy",
            "--no-incremental",
            "--no-error-summary",
            "src/git_crypto_migrate",
            str(path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == status, (result.stdout, result.stderr)
    assert not result.stderr
    return result.stdout.splitlines()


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
