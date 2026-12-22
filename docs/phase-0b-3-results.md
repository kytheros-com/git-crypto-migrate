# Phase 0B.3 results

## Checkout and scope

Initial and final branch `main` tracked `origin/main` locally at HEAD
`82d9cc1461f2542912d843586b2e2384635925db7fd68febe424b1506f708e33`.
Initially clean. Final index unchanged. All changes remain unstaged.

- Added `scripts/test.sh` for startup control and `tests/conftest.py` for profiles.
- Modified `pyproject.toml` to configure pytest. Strict mypy and the 53 Ruff
  rules are unchanged. Existing unittest cases remain intact.
- Updated `docs/development.md`, `docs/software-architecture-part-2.md` and
  `docs/software-architecture-part-4.md`. Added this report.
- No production code, provisioned inputs, dependencies or historical reports
  changed. No coverage measurement, mutation run or release work.

The production ban on explicit and implicit `Any` now allows an external
interface declared to return `Any` only with immediate containment in an
`object` variable. Validate exact type where required, ranges, structure,
nested values and types, representation and semantics before reliance.
Exclude Booleans from mathematical integers. Checking a list alone establishes
nothing about its elements. Mypy accepts annotated assignments from `Any`,
including unjustified narrowing. Review compliance separately. An annotation,
cast or suppression supplies no runtime validation.

## Environment and selection

Repository `.venv`, CPython 3.15.3 (Dec 21 2026, GCC 13.3.0),
`Py_GIL_DISABLED=0`, GIL active. pytest 9.2.0, pluggy 1.7.0 and Hypothesis
6.177.1. Installed pytest entry points were `hypothesispytest` and
`gremlins` (pytest-gremlins 1.17.1). Coverage 7.18.0 is installed.

Use the [launcher and routine commands](development.md#running-tests).
The shell starts Python with an environment allowlist and `-IB` before
site initialization. Inherited `PYTEST_ADDOPTS`, `PYTEST_PLUGINS`,
`PYTHONOPTIMIZE`, `COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG`
are absent. Either coverage variable could otherwise trigger the executable
`a1_coverage.pth` before pytest starts. Plugin autoload is disabled by
environment and pytest options. Only `_hypothesis_pytestplugin` is explicitly
enabled among third-party pytest plugins. Hypothesis extension autoload and
pytest caching are disabled.

The following startup control exited 0 and collected eight cases despite
the deliberately invalid inherited options. The trace showed the Hypothesis
plugin, built-in unittest and subtests plugins and local conftest. Gremlins
was absent.

```bash
PYTEST_ADDOPTS=--no-such-option PYTEST_PLUGINS=no_such_plugin COVERAGE_PROCESS_START=invalid COVERAGE_PROCESS_CONFIG=invalid PYTHONOPTIMIZE=2 sh scripts/test.sh --trace-config --collect-only
```

Ordinary discovery starts in `tests/`, ignores `tests/fixtures/` and uses
importlib mode with `src/` as the application search root. Strict configuration
and marker checks catch mistakes. `-ra` exposes skips and expected failures.
Warnings become errors. Strict expected failures turn unexpected passes into
failures. Review reasons, removal conditions and exception constraints.
No skip or expected failure earns credit. Resolve applicable expected failures
before release qualification. Fail unexpected empty collection, collection
errors and setup or teardown errors. Investigate warnings, failures and XPASS.
No credit for crashes, interruptions or timeouts.

## Profiles and storage

Printed effective settings in disposable tests. Both used `derandomize=False`,
`deadline=None`, `database=None`, `suppress_health_check=()`, and explicit,
generate, target and shrink phases. Level 1 defaults to 100 examples and
Level 2 to 1000 per property. Fresh generation can repeat inputs and stop
early. Neither budget guarantees independence or proof. No Level 3 default.

The launcher uses a private temporary home, TMPDIR and Hypothesis storage
under `/tmp`, removed on normal exit. No persistent database or reuse phase.
Observability and explain tracing stay off to avoid incidental Git root
discovery. This is a configuration choice, without a system-wide claim about
Git or filesystem access. Forced termination can leave temporary data.
Trusted CLI arguments can override settings. Future integration tests needing
additional environment inputs will need explicit review.

## Disposable demonstrations

Created `tests/probe_Ki7nHxY0/test_demo.py` and adjacent empty and broken
collection files for these runs, then removed the temporary tree. Each row
used `sh scripts/test.sh -q --tb=short` with the indicated selections. The
nonzero results below were intentional. No unresolved warning remains.

| Selection or probe | Observation | Exit |
| --- | --- | ---: |
| `test_ok` and `test_square`, `-s --hypothesis-show-statistics` | Active assertions, 3 squared equals 9, explicit −1 and 100 passing generated nonnegative integers with nonnegative squares | 0 |
| Same with `--hypothesis-profile=level2` | Explicit −1 and 1000 passing generated cases | 0 |
| `test_bad` | Assertion rewriting showed 2 + 2 differs from 5 | 1 |
| `test_limit`, `-s --hypothesis-seed=2026` | Integer range 0 through 10000 falsified `n < 10`. First observed failure 107, final counterexample 10 | 1 |
| `test_replay` | Literal 10 reproduced the same assertion failure without generation | 1 |
| `test_known` and `test_skip` | One XFAIL constrained to AssertionError until ten is admitted and one skip for unavailable optional input | 0 |
| `test_fixed` | Admitting ten without removing the mark produced XPASS(strict) | 1 |
| `test_setup` | Fixture RuntimeError reported at setup | 1 |
| `test_warn` | Intentional UserWarning became a failure | 1 |
| `test_empty.py` | No tests ran | 5 |
| `test_collection.py` | Import-time RuntimeError stopped collection | 2 |

The observed failing sequence included 80, 16, 14, 12 and 10 during
reduction. The deterministic replay set `n = 10` and asserted `n < 10`.
Use a recorded seed for diagnosis with the same property and environment.
Preserve the actual input and expected behavior independently. For a real
defect, retain useful original and minimized cases as safe synthetic data
and commit a permanent regression with the corrected expectation during
the normal review workflow. These synthetic failures exposed no project bug.

## Routine and regression commands

Each command below exited 0. The first two choose Level 1 and Level 2.
The third selects a permanent deterministic regression.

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
sh scripts/test.sh --collect-only -q
sh scripts/test.sh -vv --hypothesis-profile=level2
```

- Both profiles passed eight unittest methods. Verbose Level 2 reported
  36 passing subtests. The selected FIFO case passed separately. No permanent
  generated properties exist yet. Profile budgets were exercised in the probes.
- Mypy 2.5.0 passed 13 production and five development files. Ruff 0.17.8
  passed lint and reported 16 files already formatted. Dependency inspection
  listed 13 modules. Direct unittest discovery passed three infrastructure and
  five architecture tests. Pip reported no broken requirements.
- All three amendment checks passed 27 graph files, 12 validation checks
  and 26 T results each. Amendment 6 passed 67 lexical cases, three pairs
  with 15 mutations each and 11 graphs. Its follow-up passed 33 review
  cases per pair and three proposal sets. Amendment 7 passed stale recognition,
  separate rejection, explicit revision and new VALID binding.

## Recommendation

Ready for Phase 0B.4 after owner review. No blocking decision or policy
exception identified. Review the ephemeral storage and environment choices
as future tests gain external dependencies. Residual tool defects remain
an accepted risk. Investigate observed malfunctions. Successful execution
does not establish tool correctness, independent mathematical assurance,
full Level 1 or 2 completion or release qualification.
