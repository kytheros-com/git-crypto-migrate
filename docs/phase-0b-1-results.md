# Phase 0B.1 results for owner review

## Checkout and scope

Initial and final branch `main` tracked `origin/main` at local HEAD
`8066c994e0317c5e8c755a3117273690075d27a9a34d46687f5d64a7f2d98fa5`.
No remote refresh. Initially clean, index unchanged throughout. Final work
is unstaged. No provisioning, protected input changes, installations, production
code, commits or publication. No material baseline discrepancy found.

Modified `docs/development.md` for the reconstruction chain and
[checkout procedure and policy](development.md#phase-0b1-checkout-checks).
The permanent example already chains snapshot checks to creation.
The independent example now runs pip only after reconstruction succeeds.
The script already checks child process success. No other independent example
was found. Tested shell short-circuit behavior only, without rebuilding.

New files, with one docstring-only `__init__.py` at the package root and one
in each listed child, are shown below.

```text
docs/phase-0b-1-results.md
pyproject.toml
scripts/check-dependencies.py
src/git_crypto_migrate/
    types/ primitives/ external_read/ external_write/ external_sign/
    construction/ assurance/ authorization/ attestation/ remediation/
    composition/ cli/
tests/
    architecture/test_dependencies.py
    infrastructure/test_layout.py
    fixtures/imports.toml
```

The project tool table supplies a testable development baseline. Omitting
`[project]` and `[build-system]` avoids guessing version policy or selecting
packaging machinery. No runtime dependencies or support range declared.
Owner review remains for build and distribution choices listed in development.md,
the temporary scaffold census and the static interpretation below.

## Environment

Linux x86_64, Git 2.43.0, checkout `.venv/bin/python`, CPython 3.15.3
(main, Dec 21 2026, 18:14:10), GCC 13.3.0, GIL enabled,
`Py_GIL_DISABLED=0`. Base prefix
`/home/jason_kytheros_com/.local/git-crypto-migrate/interpreters/cpython-3.15.3-gil`.
Executable SHA-256
`20fd1cd781c3bc16dd7315dc1e44ca6d37ba588a2ffef6b35ef7e1151e74106f`.

Installed metadata showed pip 26.3 plus the 16 locked distributions.
Direct tools were mypy 2.5.0, Ruff 0.17.8, pytest 9.2.0, Hypothesis 6.177.1,
coverage 7.18.0 and pytest-gremlins 1.17.1. Transitives were ast-serialize
0.13.1, iniconfig 2.3.1, librt 0.17.0, mypy-extensions 1.2.0,
packaging 26.4, pathspec 1.1.1, pluggy 1.7.0, Pygments 2.21.0,
sortedcontainers 2.4.0 and typing-extensions 4.16.0. The two declarations
under `requirements/` remain authoritative. These are inventory observations.
No renewed wheel, native library, tool behavior or installation qualification.

## Commands and observations

Each line below exited 0 on final execution from the checkout root.

```bash
git status --short --branch
git diff --cached --stat
git rev-parse HEAD
git --version
uname -sm
.venv/bin/python -IB -VV
sha256sum .venv/bin/python
.venv/bin/python -IB -c 'import sys,sysconfig,importlib.metadata as m;print(sys.executable,sys.base_prefix,sys._is_gil_enabled(),sysconfig.get_config_var("Py_GIL_DISABLED"));print(sorted((d.name,d.version) for d in m.distributions()))'
.venv/bin/python -IB -m pip check
.venv/bin/python -IB -m pip --no-cache-dir check
.venv/bin/python -IB scripts/check-dependencies.py
.venv/bin/python -IB -m unittest discover -s tests/infrastructure -v
.venv/bin/python -IB -m unittest discover -s tests/architecture -v
.venv/bin/python -IB docs/amendment-6-vectors/check.py
.venv/bin/python -IB docs/amendment-6-follow-up-vectors/check.py
.venv/bin/python -IB docs/amendment-7-vectors/check.py
git diff --check
git diff --cached --exit-code
git status --short -uall
```

Both pip checks reported no broken requirements. The first warned that the
cache was unavailable and disabled it. `bash -c 'false && echo stale-check'`
exited 1 as intended with no marker. Git diff checks cover tracked changes.

The amendment scripts each reported 27 graph files, 12 validation checks
and 26 T results. Amendment 6 also passed 67 lexical cases, 15 mutations
per format pair across three pairs and 11 graphs. Its follow-up passed 33
review cases per pair and three proposal sets. Amendment 7 passed the three
AF-032 messages and stale recognition, rejection, revision and binding checks.
Historical interoperability experiments were outside this change.

## Assurance evidence and limits

Three layout tests passed for the baseline, inert population and resolution of
`types`. The checker named all 13 actual modules. With only docstrings this
provides little evidence about real application dependencies.

Four architecture tests passed. Each synthetic subprocess used the same
interpreter with `-IB scripts/check-dependencies.py --src` and a fresh temporary
source directory. The initial architecture run exited 1 because a test expected
the words “invalid syntax” where CPython supplied a specific missing-name
message. The checker now labels the exception class and the test requires
SyntaxError and incomplete status. Final subprocess outcomes follow.

| Control | Count | Exit and required observation |
| --- | ---: | --- |
| Allowed arrangement | 1 | 0, exact 21-module population including separate VERIFY and EXECUTE modules, empty stderr |
| Forbidden fixtures | 10 | 1, expected full witness line, only forbidden diagnostics |
| Ordered external pairs | 6 | 1, expected direct path for each direction |
| Incomplete inspections | 8 | 2, expected reason and no checked population |

The fixtures exercise absolute, relative, aliased, conditional, local and
type-only imports, initializer effects including root loading, and re-exports.
Indirect controls cross CLI or composition and include VERIFY reaching writing
through EXECUTE. The graph applies Part II's foundation and external limits,
mutual construction and assurance exclusion and assurance's writing and
signing exclusions transitively. The named VERIFY module also excludes those
two packages. Other role descriptions remain subject to authority review.
Incomplete controls cover syntax, wildcard, missing explicit module, aliased
dynamic import, builtin import, reflection, registration and missing package.

This evidence supports an initial source check only. Name heuristics can miss
runtime loading and overreport benign uses. No claim of semantic independence,
capability confinement, complete discovery across future file formats or
verifier-only distribution qualification. No Level 1, 2 or 3 completion claim.
The [remaining work](development.md#outstanding-qualification-work) includes
tool calibration, independent population and coverage checks, mutation outcome
attribution and eventual real-path and stripped distribution tests.

Recommend proceeding to Phase 0B.2 after owner review of this scope.
Packaging decisions can remain open until installation work depends on them.
