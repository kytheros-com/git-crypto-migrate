"""Reconcile the integrated run and enforce full coverage of current core subjects."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from coverage import Coverage

PACKAGE = Path("src/git_crypto_migrate")


def main(directory: Path) -> None:
    for name in ("run.status", "report.status"):
        if (directory / name).read_text().strip() != "0":
            raise SystemExit(f"Unsuccessful {name}")
    report = json.loads((directory / "coverage.json").read_text())
    if report["meta"]["branch_coverage"] is not True:
        raise SystemExit("Branch measurement is inactive")

    sources = {str(path) for path in PACKAGE.rglob("*.py")}
    measured = set(report["files"])
    if not sources or sources != measured:
        raise SystemExit(f"Coverage population mismatch: {sorted(sources ^ measured)}")

    counts = report["totals"]
    print(f"{len(sources)} files, {counts['num_statements']} statements "
          f"({counts['missing_lines']} missing), {counts['num_branches']} branch destinations "
          f"({counts['missing_branches']} missing), {counts['num_partial_branches']} partial, "
          f"{counts['excluded_lines']} excluded lines")
    if not counts["covered_lines"]:
        raise SystemExit("No production statements measured")

    # Reproduce the report from this run's branch data and the checkout.
    # A missing branch denominator must not look like a branchless module.
    data = directory / ".coverage"
    if not data.is_file():
        raise SystemExit("Missing coverage data")
    run = Coverage(data_file=str(data), config_file="pyproject.toml")
    run.load()
    if not run.get_data().has_arcs():
        raise SystemExit("Raw branch measurement is inactive")
    with TemporaryDirectory() as scratch:
        output = Path(scratch) / "review.json"
        run.json_report(outfile=str(output))
        review = json.loads(output.read_text())
    if review["files"] != report["files"] or review["totals"] != counts:
        raise SystemExit("Coverage report differs from raw measurement")

    # All current production subjects are deterministic. Review scope when
    # adding adapters. Never infer core coverage from a combined percentage.
    for name, record in report["files"].items():
        summary = record["summary"]
        if Path(name).name != "__init__.py" and not summary["num_statements"]:
            raise SystemExit(f"No executable statements in {name}")
        if record["excluded_lines"] or summary["excluded_lines"]:
            raise SystemExit(f"Unreviewed exclusions in {name}")
        if (record["missing_lines"] or summary["missing_lines"]
                or summary["covered_lines"] != summary["num_statements"]):
            raise SystemExit(f"Missing statements in {name}: {record['missing_lines']}")
        if (record["missing_branches"] or summary["missing_branches"]
                or summary["num_partial_branches"]
                or summary["covered_branches"] != summary["num_branches"]
                or len(record["executed_branches"]) != summary["num_branches"]):
            raise SystemExit(f"Missing branch destinations in {name}: {record['missing_branches']}")
    print("All current deterministic production statements and branch destinations covered.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
