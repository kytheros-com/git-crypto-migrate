"""Review basic collection evidence, leaving production scope decisions to Part IV."""

import ast
import json
import sys
from pathlib import Path


def inert(path: Path) -> bool:
    tree = ast.parse(path.read_bytes())
    return path.name == "__init__.py" and len(tree.body) == 1 and ast.get_docstring(tree) is not None


def main(directory: Path) -> None:
    for name in ("run.status", "report.status"):
        if (directory / name).read_text().strip() != "0":
            raise SystemExit(f"Unsuccessful {name}")
    report = json.loads((directory / "coverage.json").read_text())
    if report["meta"]["branch_coverage"] is not True:
        raise SystemExit("Branch measurement is inactive")

    sources = set(Path("src/git_crypto_migrate").rglob("*.py"))
    measured = {Path(name) for name in report["files"]}
    if not sources or sources != measured:
        raise SystemExit(f"Coverage population mismatch: {sorted(sources ^ measured)}")

    counts = report["totals"]
    print(f"{len(sources)} files, {counts['num_statements']} statements "
          f"({counts['missing_lines']} missing), {counts['num_branches']} branch destinations "
          f"({counts['missing_branches']} missing), {counts['num_partial_branches']} partial, "
          f"{counts['excluded_lines']} excluded lines")
    if not counts["covered_lines"]:
        # Retire together with Layout.test_inert_scaffold when implementation starts.
        if (len(sources) == 13 and not counts["num_statements"] and not counts["num_branches"]
                and all(inert(path) for path in sources)):
            print("Accepted empty scaffold only. No production coverage credit.")
            return
        raise SystemExit("No production statements measured outside the inert scaffold")
    print("Review applicable scopes, exclusions and missing paths under Part IV.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
