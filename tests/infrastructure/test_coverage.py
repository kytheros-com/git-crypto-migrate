"""Black-box controls using real, isolated branch measurements of tiny subjects."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE = "src/git_crypto_migrate/types/subject.py"


def measure(root: Path, source: str, flags: tuple[bool, ...]):
    root.mkdir()
    shutil.copy(ROOT / "pyproject.toml", root)
    subject = root / MODULE
    subject.parent.mkdir(parents=True)
    for package in (subject.parent, subject.parent.parent):
        (package / "__init__.py").write_text('"""Synthetic package."""\n')
    subject.write_text(source)
    (root / "driver.py").write_text(
        f"import runpy\nfor flag in {flags!r}:\n"
        f"    runpy.run_path({MODULE!r}, init_globals={{'flag': flag}})\n"
    )
    for stage, args in (
        ("run", ["run", "driver.py"]),
        ("report", ["json", "-o", "coverage.json"]),
    ):
        subprocess.run(
            [sys.executable, "-IB", "-m", "coverage", *args],
            cwd=root,
            check=True,
            capture_output=True,
            timeout=15,
        )
        (root / f"{stage}.status").write_text("0\n")


def review(root: Path, error: str = ""):
    result = subprocess.run(
        [sys.executable, "-IB", ROOT / "scripts/check-coverage.py", root],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == int(bool(error)), (result.stdout, result.stderr)
    if error:
        assert result.stderr.startswith(error), result.stderr


@pytest.mark.parametrize(
    "source,flags,error",
    [
        ("x = 1\n", (), "No production statements"),
        ("if flag:\n    x = 1\ny = 2\n", (False,), "Missing statements"),
        ("if flag:\n    x = 1\ny = 2\n", (True,), "Missing branch destinations"),
    ],
)
def test_incomplete_measurements(tmp_path: Path, source: str, flags: tuple[bool, ...], error: str):
    good = tmp_path / "good"
    measure(good, source, (True, False))
    review(good)
    bad = tmp_path / "bad"
    measure(bad, source, flags)
    review(bad, error)


def test_report_integrity(tmp_path: Path):
    root = tmp_path / "run"
    measure(root, "if flag:\n    x = 1\ny = 2\n", (True, False))
    review(root)
    path = root / "coverage.json"
    original = path.read_text()
    report = json.loads(original)
    del report["files"][MODULE]
    path.write_text(json.dumps(report))
    review(root, "Coverage population mismatch")
    report = json.loads(original)
    report["meta"]["branch_coverage"] = False
    path.write_text(json.dumps(report))
    review(root, "Branch measurement is inactive")
    report = json.loads(original)
    record = report["files"][MODULE]
    record["executed_branches"] = []
    for summary in (record["summary"], report["totals"]):
        summary.update(num_branches=0, covered_branches=0)
    path.write_text(json.dumps(report))
    review(root, "Coverage report differs from raw measurement")
    path.write_text(original)
    (root / ".coverage").unlink()
    review(root, "Missing coverage data")
