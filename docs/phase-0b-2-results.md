# Phase 0B.2 results

## State and changes

Initial and final HEAD `98d3c947e342e68056e2a9e53f148f0df40f34fc12671c063e273d206266df6e`
on `main` tracking `origin/main` locally. Initially clean. Final index unchanged,
seven modified files and this new report, all unstaged. No production changes,
installation, provisioning, network access, commit or publication.

- `pyproject.toml` establishes the static checks.
- `scripts/check-dependencies.py` retains symlink rejection and checks
  `is_file()` before accepting a Python source candidate.
- `tests/architecture/test_dependencies.py` adds the FIFO regression and manual
  layout and import edits. `tests/infrastructure/test_layout.py` groups imports
  and explicitly checks that the package finder returned a spec before using it.
- `docs/development.md`, `docs/software-architecture-part-2.md` and
  `docs/software-architecture-part-4.md` document commands and revised scope.
- Created `docs/phase-0b-2-results.md`.

## Environment and commands

From the repository root, each command below exited 0 on final execution.
The first four commands in the second block are the routine static checks.
The next three run the existing checkout checks.

```bash
git status -sb
git rev-parse HEAD
git diff --cached --stat
.venv/bin/python -IB -VV
.venv/bin/python -IB -m mypy --version
.venv/bin/python -IB -m mypy --help
.venv/bin/ruff --version
```

The repository interpreter reported CPython 3.15.3 (Dec 21 2026,
18:14:10, GCC 13.3.0), active GIL and `Py_GIL_DISABLED=0`.
Installed mypy 2.5.0 (compiled) and Ruff 0.17.8 matched the accepted pins.

```bash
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
```

| Check | Final observation |
| --- | --- |
| Production mypy | 13 files clean |
| Development mypy | 4 files clean across tests and scripts |
| Ruff | Lint clean, 15 files already formatted |
| Dependency checker | 13 modules checked |
| Infrastructure and architecture | 3 and 5 tests passed respectively |
| Amendment 6 | 67 lexical cases, three format pairs with 15 mutations each, 11 graphs |
| Amendment 6 follow-up | 33 review cases per pair and three updated proposal sets |
| Amendment 7 | Stale recognition, separate rejection, explicit revision and new VALID binding passed |
| Environment and Git | No broken requirements, tracked whitespace problems or staged changes |

Local file and heading links in the changed documents resolved in a one-off check.
All three vector scripts also passed 27 graph files, 12 validation checks
and 26 T results each. The FIFO test creates `types/pipe.py` without a writer
in a temporary package tree. The checker completed within the 10-second
subprocess limit with exit 2, the non-regular source diagnostic and filename,
and no checked population. A timeout fails the test. The check assumes a
quiescent checkout and does not address replacement races.

## Mypy decisions

Python 3.15 production checking defaults to recursive discovery under
`src/git_crypto_migrate`. The installed help lists these strict switches.

- `disallow_any_generics`, `disallow_subclassing_any`, `disallow_untyped_calls`,
  `disallow_untyped_defs`, `disallow_incomplete_defs`, `check_untyped_defs`,
  `disallow_untyped_decorators`
- `warn_redundant_casts`, `warn_unused_ignores`, `warn_return_any`,
  `no_implicit_reexport`, `strict_equality`, `extra_checks`

Add `disallow_any_unimported`, `disallow_any_explicit`, `disallow_any_expr`
and `disallow_any_decorated` to cover missing import types, declarations,
expressions and resulting decorated signatures. Require unreachable and
unused configuration warnings, exhaustive matches and coded ignores.
Disable incremental operation for the production check to surface unused
configuration warnings. Revisit the strict bundle on version changes.

The separate `--config-file=` invocation uses ordinary defaults with body
checking, permitting untyped functions, development-only `Any` and assertions.
It cannot change the production configuration. Encourage annotations.
Neither third-party packages nor development instrumentation belong in
the release population. Check original release code independently.

## Ruff decisions

Stable Python 3.15 mode, 100 columns (prefer 80 where practical), four spaces,
double quotes and LF. Check-only commands print diagnostics and diffs.
The initial format diff exited 1 for the architecture test. Manual edits
resolved it. No automatic fixes or import rewrites ran.

| Purpose | Individual rules |
| --- | --- |
| Conventions, comparisons, imports and file errors | E401 E402 E711 E712 E713 E714 E721 E731 E741 E902 I001 |
| Names, bindings, malformed expressions and control statements | F401 F403 F405 F541 F601 F602 F631 F632 F634 F701 F702 F704 F706 F722 F811 F821 F822 F823 F841 F901 |
| Exception handling and chaining | E722 BLE001 B012 B013 B014 B025 B029 B904 |
| Defaults, captured loop values, zip lengths and returns | B006 B008 B023 B905 RET503 |
| Assertions, dynamic execution and shell invocation | S101 S102 S307 S602 S605 |
| Simple cleanup and unused suppressions | UP004 UP008 C408 RUF100 |

S101 is waived only for Python tests under `tests/` in the checked populations.
Scripts are outside the required Ruff command. B905 makes truncation choices
explicit. BLE001 may need a justified narrow suppression at a future outer
failure boundary. Preserve exact type identity checks where contracts demand
them. Avoid blanket security or modernization families, comprehension
rewrites and extra style constraints that could obscure specification logic.
No hard line-length lint duplicates the formatter target.

## Disposable demonstrations and limitations

Used the routine commands above with temporary untracked files at the
package root, in a new regular subpackage beneath `types/`, and in `tests/`.
`git status --short -uall` confirmed untracked status (0). Removed all probes.
Explicit paths keep experiments and installations outside the runs. Ruff
uses Python and stub globs without Git ignore filtering. Both development
checks exclude synthetic fixture data. Use conventional importable module
names and regular packages. Recheck discovery on material changes.

| Probe | Observed status and evidence |
| --- | --- |
| Typed exhaustive literal match with `assert_never`, nested integer and test using `Any` and `assert` | All four commands 0, mypy checked 16 production and 5 development files, Ruff found 19 files already formatted |
| Defective ordinary and nested modules | Production mypy 1, 12 errors across both files including assignment mismatches in both, missing annotation, explicit Any, implicit JSON return and expression, bare list, incomplete match, unreachable return and undefined name |
| Same defective files | Ruff lint 1, S101 in both, nested F821 and root I001 for spacing. Format diff 1, both files identified |
| Decorator returning a callable containing Any and an uncoded ignore | Production mypy 1, four errors including the decorated signature and ignore-without-code |
| Annotated assignment from JSON | Production mypy 0 despite `n: int = json.loads(s)` |

The last observation is an enforcement gap. The installed mypy source in
`mypy/checker.py` explicitly allows Any on the right of a typed assignment.
Review incomplete interfaces, annotations, casts and suppressions. Require
local reasons for casts and coded suppressions. None may conceal Any or
replace runtime validation. No new exception is requested. Passing checks
cannot prove absence of Any, runtime type safety or complete discovery.

An initial disposable driver used a path method on a file handle and exited
1 before checks. Two exploratory mypy `-c` attempts exited 2 because the
configured file population conflicts with command text. Corrected the driver
and used temporary source files for the evidence above. No credit was taken
for these failed attempts. No unresolved warnings or suspected tool failures
remain.

## Recommendation

Proceed to Phase 0B.3 after owner review of the rule selection and documented
mypy limitation. No blocking decision identified. The owner accepts residual
development-tool risk. Investigate future malfunctions and repeat representative
checks after material changes. Independent construction and assurance tests,
coverage, mutation and verification obligations remain. No broader assurance
level or tool correctness claim is made.
