# Phase 0B.4 coverage infrastructure results

## State and scope

Initial and final HEAD `4ad66c51652b395667cb86e19269cacc05de050cd18c31a8c51997729c1893b6`
on `main`, tracking `origin/main` locally. Initially clean. Final index unchanged,
five modified files and this new report, all unstaged.

- `pyproject.toml` enables branch measurement, directory discovery and missing
  line reporting. No omit patterns, custom exemptions or percentage gate.
- `scripts/test.sh` shares a single startup environment between ordinary tests,
  instrumented tests and reporting. `.gitignore` adds only `/coverage/runs/`.
- `docs/development.md` and `docs/software-architecture-part-4.md` document
  measurement, exclusions, independent populations and decision testing.
- Added `docs/phase-0b-4-results.md`. Disposable subjects lived outside the
  checkout. No production code, test population, dependencies, protected
  inputs or historical evidence changed. No mutation or coverage plugin added.

Repository `.venv` reported CPython 3.15.3 (Dec 21 2026, GCC 13.3.0),
active GIL and `Py_GIL_DISABLED=0`. Installed coverage.py 7.18.0,
pytest 9.2.0, pluggy 1.7.0 and Hypothesis 6.177.1 matched the baseline.

**No production coverage claim.** The 13 scaffold files contain only
docstrings. Instrumented infrastructure tests pass without executing
production statements. Coverage warned `no-data-collected` and displayed
100% with zero statements and zero branches. This warning is understood
and accepted solely for the scaffold demonstration. It remains visible.
Investigate any such result before relying on a real measurement.

## Routine commands and isolation

From the checkout root use the following commands. Each coverage invocation
reports missing code in the terminal and writes JSON to a unique directory.
The HTML option adds an interactive report.

```bash
sh scripts/test.sh
sh scripts/test.sh --coverage
sh scripts/test.sh --coverage --hypothesis-profile=level2
sh scripts/test.sh --coverage --html
sh scripts/test.sh --coverage tests/architecture/test_dependencies.py::Dependencies::test_named_pipe
```

See [report inspection and regeneration](development.md#coverage-measurement)
for copyable commands. With coverage enabled the launcher runs
`coverage run -m pytest`, then `report`, `json` and optionally `html`, each
with `--rcfile=pyproject.toml` and the same new private data path.
The ignored `coverage/runs/run.*` directory survives scratch cleanup.
No append or cross-run combination. Separate run and reporting statuses
survive with the data. A run failure takes precedence. A reporting failure
also fails the launcher after an otherwise successful run.

Both modes retain isolated Python, active assertions, pytest warning errors,
explicit Hypothesis integration, disabled plugin autoload, profiles and
temporary storage. The allowlist removes inherited coverage settings before
`a1_coverage.pth` can act. This control exited 0 with eight passing tests,
the scaffold warning above, and terminal, JSON and HTML reports. Regenerating
all three from the saved file with the documented commands also exited 0.

```bash
COVERAGE_PROCESS_START=bad COVERAGE_PROCESS_CONFIG=bad COVERAGE_FILE=/invalid COVERAGE_RCFILE=bad PYTEST_ADDOPTS=--bad sh scripts/test.sh --coverage --html
```

The Level 2 and selected FIFO coverage commands exited 0 with eight and one
passing tests respectively and the same empty scaffold warning. Test success,
capture of relevant execution, report generation and acceptance are separate
judgments. Missing status files, errors or incomplete runs supply no credit.

## Disposable observations

Temporary checkouts used copies of the launcher, pytest and coverage settings,
and profile registration with the accepted venv. Synthetic subjects occupied
`src/git_crypto_migrate/` only within those temporary trees. JSON metadata
reported branch measurement. The following are actual counts. Columns S and B
give **total / missing** executable statements and branch destinations.
P counts partial branches and X counts reported excluded lines. Function
summaries omit the definition line counted at file level.

| Subject and selection | S | B | P | X |
| --- | ---: | ---: | ---: | ---: |
| A. Standalone sign module, −1 and 1 | 4 / 0 | 2 / 0 | 0 | 0 |
| B, I. Sign function, negative only | 3 / 1 | 2 / 1 | 1 | 0 |
| B, I. Same function, positive only next | 3 / 1 | 2 / 1 | 1 | 0 |
| I. Same function, both cases together | 3 / 0 | 2 / 0 | 0 | 0 |
| C. Conditional increment, positive only | 3 / 0 | 2 / 1 | 1 | 0 |
| D. Never-imported nested/unused.py | 2 / 2 | 0 / 0 | 0 | 0 |
| E. Compound, 0 and −1 | 3 / 0 | 2 / 0 | 0 | 0 |
| E. Compound, add 255 and 256 | 3 / 0 | 2 / 0 | 0 | 0 |
| F. Separate, 0 and −1 | 5 / 1 | 4 / 1 | 1 | 0 |
| F. Separate, add 255 and 256 | 5 / 0 | 4 / 0 | 0 | 0 |
| G. Incorrect 257 threshold, −1, 0 and 257 | 5 / 0 | 4 / 0 | 0 | 0 |
| G, J. Same defect with 256 included, failed | 5 / 0 | 4 / 0 | 0 | 0 |

Standalone A used `sh scripts/test.sh --coverage --html --hypothesis-profile=level2`
(exit 0). The other subjects shared a second tree. These commands selected
tests in that tree. Exit codes refer to the launcher.

```bash
sh scripts/test.sh --coverage -q -k negative
sh scripts/test.sh --coverage -q -k positive
sh scripts/test.sh --coverage -q -k 'not upper and not exact'
sh scripts/test.sh --coverage -q -k 'not exact'
sh scripts/test.sh --coverage --html -q
```

- The first two exited 0. Sign returned −1 for a negative input and 1
  otherwise. The first missed line 4 and arc 2→4, the next missed line 3
  and arc 2→3. Prior execution did not fill the second gap. Both wider
  passing selections included both signs. The combined function result
  obscures the two independent omissions.
- The next two exited 0 with five and six passing cases. Increment executed
  `if n > 0`, the increment and the final return. The bypass arc 7→9 was
  missing. The unimported module in a nested regular package appeared with
  both its definition and return missing. Zero branches there is legitimate.
- The single-line `n >= 0 and n < 256` decision returned true or false.
  Both destinations executed without ever observing the upper comparison
  fail. The separate `n < 0` and `n >= 256` rejection checks exposed the
  missing upper rejection at line 20 and arc 19→20. Adding 255 and 256
  closed that gap. The compound counts did not change.
- The defective separate check rejected from 257 instead of 256. Sparse
  testing covered every destination while admitting 256 incorrectly. The
  last command added an explicit rejection assertion at 256. Six passed,
  one failed with `True is False`. The launcher and `run.status` returned
  1, `report.status` was 0 and all reports were diagnostic only.

For independent influence, compare −1 with 0 and 255 with 256, accounting
for short-circuit evaluation. Prefer separate branches for independent
requirements. Manually examine coupled conditions for genuine mathematical
dependency, redundancy or defects. Record consequential exceptions. No
universal automated MC/DC requirement follows. Preserve explicit limits,
known answers, independent oracles, generated properties and substantive
assertions even when structural counts are complete.

## H. Exclusions and partial branches

`.venv/bin/python -IB -m coverage debug config` exited 0. Defaults match
`pragma: no cover`, ellipsis bodies and `if TYPE_CHECKING:` with optional
`typing.` qualification. Partial handling includes `pragma: no branch` and
constant `if` and `while` forms using True, False, 1 or 0.

In a third tree the same positive inputs exercised three functions.
Each `sh scripts/test.sh --coverage -q` exited 0. Only the disposable
comparison changed the report configuration.

| limits.py treatment | S | B | P | X |
| --- | ---: | ---: | ---: | ---: |
| Defaults, no pragmas | 13 / 2 | 6 / 3 | 3 | 7 |
| Defaults plus two pragmas | 12 / 1 | 4 / 1 | 1 | 8 |
| Same pragmas, disposable empty exclude_lines and partial_branches lists | 17 / 4 | 8 / 4 | 4 | 0 |

Default exclusions spanned lines 2–8 around a TYPE_CHECKING import and
ellipsis stub, including blank lines. Seven excluded lines did not mean
seven executable statements. A no-cover comment on the negative return
removed that statement and both destinations from its decision count.
A no-branch comment on a conditional increment retained two destinations
and reported zero missing despite only one recorded outgoing arc.
The `assert_never` call remained missing in every variant. Neither defensive
checks nor abstract declarations receive a blanket waiver. Review actual
default matches and any explicit exemptions for reachability, count changes
and remaining limitations. Difficulty exercising a path is insufficient.

## Existing checks and limits

All commands below exited 0.

```bash
sh scripts/test.sh
sh scripts/test.sh --hypothesis-profile=level2
sh scripts/test.sh tests/architecture/test_dependencies.py::Dependencies::test_named_pipe
.venv/bin/python -IB -m mypy --no-incremental
.venv/bin/python -IB -m mypy --config-file= --check-untyped-defs --exclude '^tests/fixtures/' tests scripts
.venv/bin/ruff check --no-fix src/git_crypto_migrate tests
.venv/bin/ruff format --diff src/git_crypto_migrate tests
.venv/bin/python -IB scripts/check-dependencies.py
.venv/bin/python -IB -m unittest discover -s tests/infrastructure -v
.venv/bin/python -IB -m unittest discover -s tests/architecture -v
.venv/bin/python -IB docs/amendment-6-vectors/check.py
.venv/bin/python -IB docs/amendment-6-follow-up-vectors/check.py
.venv/bin/python -IB docs/amendment-7-vectors/check.py
.venv/bin/python -IB -m pip --no-cache-dir check
git diff --check
git diff --cached --exit-code
sh -n scripts/test.sh
```

Both ordinary profiles passed eight tests. Direct unittest discovery passed
three infrastructure and five architecture cases. Mypy 2.5.0 passed 13
production and five development files. Ruff 0.17.8 passed lint and found
16 files already formatted. Dependency inspection listed 13 modules.
Pip reported no broken requirements. Each amendment checker passed 27 graph
files, 12 validation checks and 26 T results. The respective additional
lexical, review, revision and binding checks passed.

Directory scope excludes development, tests, fixtures, experiments and
installed dependencies. Only pytest-process measurement is established.
No child execution credit, including checker subprocesses. Before adding
other contexts, verify startup, capture, completion and within-run data
reconciliation. At integration and release reconcile intended sources,
tests, exclusions and contexts. Use independent selections and reports for
construction and assurance, reviewing shared code in each. Neither family
can borrow the other's results.

Require zero missing statements and destinations in each applicable
deterministic scope under [Part IV](software-architecture-part-4.md#coverage-acceptance).
Measure and review environment-dependent operations without arbitrary
thresholds. Actual family populations and subject-level exceptions await
implementation and review. No new exclusion or blocking owner decision is
proposed. Residual development-tool risk remains accepted. Investigate
suspected malfunctions. No tool correctness or release qualification claim.

**Recommendation.** Proceed to Phase 0B.5 after owner review of the
infrastructure and the scaffold warning disposition.
