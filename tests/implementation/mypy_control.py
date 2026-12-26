"""Strict mypy controls. Never import or execute the supplied texts."""

import subprocess
import sys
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
