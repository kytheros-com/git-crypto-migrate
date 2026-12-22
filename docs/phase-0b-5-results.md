# Phase 0B.5 results

**Retain pytest-gremlins for optional, focused experiments.** In seconds it
identified two missing boundary inputs and a weak Boolean assertion. The
reports described the edits but did not identify the responsible assertions.
Ordinary pytest replay supplied that evidence.

## State and policy

Initial and final HEAD `d93abc336280d3662b427830295e15bef918818a2d2d21dbf35479ac3aaac5d2`
on `main` tracking `origin/main` locally. Initially clean, index unchanged.
Five modified files and this new report remain unstaged.

- `docs/software-architecture-part-4.md` revises tool expectations, the
  assurance-first cycle, mutation guidance, Levels 2 and 3, roadmap and
  bootstrap guidance. No implementation or release gate depends on mutation
  execution, a score, exhaustive accounting, engine qualification, survivor
  disposition or equivalence proofs. Investigate consequential survivors
  where practical. Correct real defects and substantive test deficiencies.
- `docs/development.md` gives a [runnable experiment and cleanup procedure](development.md#optional-mutation-experiments).
  `scripts/test.sh` resolves the interpreter relative to the launcher so a
  private working tree can use the same environment without copying the venv.
- `pyproject.toml` explicitly disables incremental gremlin caching.
  `requirements/dev.in` changes only the outdated qualification comment.
  All six direct pins and 16 locked versions match installed metadata.
  No installation, protected evidence changes or production work.
- Created `docs/phase-0b-5-results.md`.

No normative conflict found. [Verification fixtures](verification-requirements.md#test-requirements)
and [Amendment 5](requirements-amendment-5.md) include controlled variations
of inputs with mandatory expected results. Preserve those tests, applicable
fault injection, independent derivation, substantive assertions and full
structural coverage requirements. Historical phase reports retain their
original context.

## Execution

Repository `.venv`, CPython 3.15.3 (Dec 21 2026, GCC 13.3.0),
`Py_GIL_DISABLED=0`, active GIL. pytest 9.2.0, pluggy 1.7.0,
Hypothesis 6.177.1, pytest-gremlins 1.17.1 and coverage.py 7.18.0.

In a private directory under `/tmp` I copied the project TOML and test
conftest and wrote three synthetic modules and their tests. The launcher
kept its environment allowlist, isolated interpreter, active assertions,
private scratch storage and explicit Hypothesis plugin. Only the optional
invocation added gremlins. With `repo` the absolute checkout root, these
baseline commands exited 0.

```bash
sh "$repo/scripts/test.sh" -q
sh "$repo/scripts/test.sh" --coverage -q tests/test_octet.py::test_sparse
```

Five unmodified tests passed. The sparse case covered all six executable
statements and four branch destinations of the octet module alone.
The following command shows the first run. Subsequent selections are below.

```bash
timeout -k 5s 90s sh "$repo/scripts/test.sh" -p pytest_gremlins.plugin \
    --gremlins --gremlin-no-coverage-filter --gremlin-coverage-timeout=15 \
    --gremlin-mutant-timeout=10 --gremlin-report=console,json \
    --gremlin-operators=comparison --gremlin-targets=src/git_crypto_migrate/octet.py \
    tests/test_octet.py::test_sparse
```

The installed plugin prepares temporary instrumented syntax trees and
bootstrap code. An import finder supplies changed code in pytest subprocesses.
The plugin can perform a private coverage pre-scan. Disabling its filter
selects all collected node IDs for the edit. Selected IDs do not prove every
assertion ran. The runs were serial, with no cache flag, fresh results and
no score threshold. I saved each `coverage/gremlins/gremlins.json` before
the next run reused that path.

## Observations

Each row uses `src/git_crypto_migrate/NAME.py` and
`tests/test_NAME.py` with the indicated node suffix, if any. Times are
approximate wall seconds including startup. All five commands exited 0.
Labels are the plugin's reported outcomes.

| NAME | Operator | Selection | Zapped | Survived | Seconds |
| --- | --- | --- | ---: | ---: | ---: |
| octet | comparison | `::test_sparse` | 2 | 2 | 8.2 |
| octet | comparison | whole file | 4 | 0 | 5.7 |
| result | return | `::test_weak` | 1 | 1 | 4.2 |
| result | return | `::test_strong` | 2 | 0 | 4.2 |
| offset | arithmetic | whole file | 1 | 0 | 3.6 |

- **Unsigned octet.** Sparse inputs −1, 1 and 257 missed both `n < 0`
  becoming `n <= 0` and `n >= 256` becoming `n > 256`. The tool also
  reversed those comparisons to `>` and `<` respectively. Adding exact
  checks at 0, 255 and 256 removed both survivors.
- **Boolean result.** Replacing `return False` with `return None` survived
  `assert not rejects()`. The exact `is False` check detected it. The tool
  also generated `return True`. Integer zero was not generated here.
- **Arithmetic.** The tool replaced `n + 3` with `n - 3`. Input 4 gave
  1 instead of the independently expected 7.
- No naturally equivalent survivor was observed. A survivor alone cannot
  distinguish a missing test from an inconsequential change.

JSON gave paths, lines, descriptions, selections and verdicts but reported
`killing_test: "unknown"` for zapped edits. In a separate replay copy I
manually applied the upper-bound, None and subtraction edits to their
respective independent modules. Ordinary pytest produced the following
results. The final command used the lower-bound edit alone in the octet file.

```bash
sh "$repo/scripts/test.sh" -q tests/test_octet.py::test_sparse tests/test_result.py::test_weak
sh "$repo/scripts/test.sh" -q --tb=short tests/test_octet.py::test_edges tests/test_result.py::test_strong tests/test_offset.py
sh "$repo/scripts/test.sh" -q --tb=short tests/test_octet.py
```

The first exited 0 with both survivors reproduced. The second exited 1
with `True is False` at 256, `None is False` and `1 == 7`. The third
exited 1 with the sparse case passing and `False is True` at 0. These
failures establish what the assertions detect in replay. They cannot
recover missing subprocess attribution. The developer example was also
run separately and ended with its intended assertion failure at 256.

No timeout, fixture failure or tool error was reported in these small runs.
Phase 0A observed a 100% score despite a timeout and fixture setup failure
without assertions, and exit zero with all mutants errored. The installed
scoring logic includes confirmed timeouts in its numerator. Neither score
extreme establishes test quality. Give no credit for unexplained outcomes,
timeouts, collection or fixture errors, infrastructure failures or exit zero
alone. No attempt was made to qualify the engine independently.

SHA-256 comparisons of the disposable source, tests and TOML passed after
the experiments. The plugin created child bytecode and reports in the
disposable tree. Both temporary workspaces were removed after inspection.
The workflow assumes trusted test code and provides no general sandbox.

## Regression checks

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
sh scripts/test.sh --trace-config --collect-only
sh scripts/test.sh --coverage --trace-config
sh scripts/test.sh --coverage --hypothesis-profile=level2
sh -n scripts/test.sh
```

Both ordinary profiles and both coverage runs passed eight tests each.
Plugin traces showed Hypothesis and no gremlins registration. The separate
FIFO test passed. Direct unittest runs passed three infrastructure and five
architecture tests. The accepted empty-scaffold warning remains applicable
to the same 13 docstring-only files with zero executable statements and
branches. No production coverage credit.

Mypy 2.5.0 passed 13 production and five development files. Ruff 0.17.8
passed lint and found 16 files already formatted. Dependency inspection
listed 13 modules. Pip found no broken requirements. All three amendment
checks passed 27 graph files, 12 validation checks and 26 T results each,
plus the respective lexical, review and revision controls.

**Recommendation.** Proceed to Phase 0B.6 after owner review. No blocking
decision or unresolved warning identified. Keep experiments small and
inspect consequential edits manually. Real implementation costs and
interactions remain untested. No exhaustive fault detection, tool correctness,
mathematical correctness or release qualification claim.
