"""Batch independent lines while checking every mypy diagnostic exactly."""

import tomllib
from collections import Counter
from itertools import permutations
from pathlib import Path

from ..qualification.dimensional_roles import CROSS_ROLE, ROLES
from .mypy_control import ROOT, check


def test_static_dimensions(tmp_path: Path):
    controls = tomllib.loads((ROOT / "tests/fixtures/dimensions.toml").read_text())
    header = [
        "from typing import assert_type",
        "from git_crypto_migrate.types.u64 import U64",
        "from git_crypto_migrate.types.dimensions import " + ", ".join(ROLES),
        "n = U64(value=0)",
        "vU64 = n",
        "vint = 0",
    ]
    for role in ROLES:
        header.extend(
            [
                f"v{role} = {role}(magnitude=n)",
                f"assert_type(v{role}, {role})",
                f"assert_type(v{role}.magnitude, U64)",
            ]
        )

    rows = []
    for role in ROLES:
        for template in controls["changes"]:
            rows.append({key: text.format(role=role) for key, text in template.items()})
    assert len(rows) == len({row["bad"] for row in rows}) == 28

    pairs = list(permutations(ROLES, 2))
    assert Counter(pairs) == Counter(CROSS_ROLE)
    for role in ROLES:
        for other in ("U64", "int"):
            pairs.extend(((role, other), (other, role)))
    for target, source in pairs:
        rows.append(
            {
                key: text.format(target=target, source=source)
                for key, text in controls["assignment"].items()
            }
        )
    assert len(rows) == len({row["bad"] for row in rows}) == 98

    passing = header + [row["good"] for row in rows]
    assert check(tmp_path / "valid.py", "\n".join(passing) + "\n", 0) == []
    negative = header + [row["bad"] for row in rows]
    path = tmp_path / "invalid.py"
    expected = [
        f"{path}:{line}: error: {row['diagnostic']}"
        for line, row in enumerate(rows, start=len(header) + 1)
    ]
    actual = check(path, "\n".join(negative) + "\n", 1)
    assert Counter(actual) == Counter(expected)
