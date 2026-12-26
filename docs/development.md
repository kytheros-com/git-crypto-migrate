# Offline development environment

This checkout uses a conventional GIL-enabled CPython 3.15.3 on Linux x86-64.
The [six direct tools](../requirements/dev.in) and their
[complete wheel lock](../requirements/dev-cp315-linux-x86_64.txt) are for development only.
The lock covers 16 distributions with one accepted artifact per version.
Keep them out of the library, CLI and verifier runtime requirements.
[Part IV](software-architecture-part-4.md) governs qualification.

## Developer quick start

From the repository root with the accepted `.venv`, run either command.

```bash
sh scripts/check.sh level1
sh scripts/check.sh level2
```

- **Level 1** is the routine edit and test cycle. It checks the local
  interpreter and required tool versions, architectural dependencies,
  production and development mypy, Ruff lint and format, then runs the full
  pytest population once under coverage with the Level 1 Hypothesis profile.
  It reconciles coverage status, raw branch data, files and counts and
  enforces complete deterministic production coverage.
- **Level 2** is the comprehensive run. It substitutes the Level 2 profile,
  then adds all three offline amendment checks, pip consistency and local
  documentation checks. The same discovery includes integration, negative,
  separation and fault-injection tests as they are added. Review scope and
  coverage under [Part IV](software-architecture-part-4.md#coverage-acceptance).
  [Mutation experiments](#optional-mutation-experiments) are separate and optional.

Use `sh scripts/check.sh --help` for usage. The runner prints diagnostics,
stage exits, the fresh `coverage/runs/` directory and approximate elapsed
time. Independent checks continue after failures. Any failed or incomplete
mandatory check makes the run fail. Inspect the first failing stage, warnings,
pytest summary, `run.status`, `report.status` and `coverage.json`. A failed
test run yields diagnostic reports only. Exit zero covers applicable automated
checks only. Review exclusions, skipped work and mathematical obligations
separately.

The opening Git status describes the files checked, including untracked
development files. The first column indicates index changes, the second
working tree changes, and `??` untracked files. Checks read files directly from the working tree.
Keep it quiescent. A dirty run describes development
against the named HEAD and cannot establish results for that commit.

**Before pushing**, use the controlled Linux VM to check the exact proposed
commit in a clean checkout. Verify HEAD and status before and after. Run
Level 2 for the cumulative automated checks and complete all applicable
Level 1 and Level 2 reviews and additional selections for that revision.
Include both construction and assurance consumers of changed shared
primitives when implemented. Preserve the output, selections, revision,
configuration and relevant reports. Investigate failures and rerun affected
checks on the revision actually proposed for publication.

See [static checks](#static-checks), [pytest selection](#running-tests),
[coverage review](#coverage-measurement) and [checkout checks](#phase-0b1-checkout-checks)
for diagnosis. The [Phase 0 review](phase-0b-6-results.md) lists deferred work.

## Reconstruct from the local snapshot

Use a controlled checkout with no competing writers. Review the script and
declarations before running them. A writable parent can allow replacement of a
directory even when that directory has private permissions. Verify the installation
inventory and native libraries against the protected interpreter evidence. This
procedure assumes that the reviewed prefix, local pip, operating system, snapshots
and checkout remain trustworthy throughout the run.

The following identities are SHA-256 digests.

| Input | Digest |
| --- | --- |
| `bin/python3.15` | `20fd1cd781c3bc16dd7315dc1e44ca6d37ba588a2ffef6b35ef7e1151e74106f` |
| Bundled `pip-26.3-py3-none-any.whl` | `f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13` |
| Snapshot identity, SHA-256 of `WHEELS.sha256` | `0e5c43bc541e8e7232dcc6eaac7a0bd27d5ff378bbb8f1f8a1e96ef1fc34d8f1` |

From the repository root in Bash, check the protected snapshot and create the
permanent environment **only when `.venv` is absent**.

```bash
umask 077
base="$HOME/.local/git-crypto-migrate"
python="$base/interpreters/cpython-3.15.3-gil/bin/python3.15"
snapshot=0e5c43bc541e8e7232dcc6eaac7a0bd27d5ff378bbb8f1f8a1e96ef1fc34d8f1
store="$base/wheelhouse/cp315-linux-x86_64/$snapshot"
(cd "$store" && sha256sum -c CONTENTS.sha256 && cd wheels && sha256sum -c ../WHEELS.sha256) &&
    "$python" -IB scripts/rebuild-dev.py
```

Use the same base interpreter for an independent rebuild into an absent
`.venv-rebuild`, even when `.venv` already exists.

```bash
"$python" -IB scripts/rebuild-dev.py --rebuild &&
    .venv-rebuild/bin/python -IB -m pip check
```

The [reconstruction script](../scripts/rebuild-dev.py) rejects existing targets.
On failure, inspect any partial environment and retain its logs before disposing
of it. Never reuse a partial installation. The script verifies the exact wheel
population and both declarations before creating a fresh venv without pip.
It uses the accepted base pip to install only the bundled pip wheel, then uses
the environment's pip with `--no-index --no-cache-dir --only-binary=:all:
--require-hashes --no-compile` and one local wheel directory. It clears inherited
settings for children, uses a private short temporary directory, checks report
origins, hashes and versions, runs `pip check` and checks the installed population.
It prints a fresh directory under `$base/evidence/` for both pip reports.
The script does not provide OS network isolation. For the provisioning demonstration,
strace denied socket and connect calls in the traced process trees.

Compare both installation reports, module locations, plugin registrations and
actual file inventories. Account for the venv path in activation scripts,
`pyvenv.cfg`, generated script shebangs and their verified RECORD digests.
Compare symlink targets, permissions and all other bytes directly. Do not infer
byte-identical installations from a matching package list.

## Storage and updates

The snapshot holds `wheels/`, `requirements.txt`, `inventory.json`, `licenses/`,
`provenance/`, `review/` and checksum lists. It uses owner-only read and directory
traversal permissions. The owner can restore write access or replace files. Keep
independently protected evidence for comparison. Local checksum lists are unsigned.

For each change, acquire binary wheels into a new private directory and review
direct and transitive constraints, markers, tags, startup files, plugins, native
libraries, licenses, provenance and current advisories. Check every filename and
digest independently. Sort exact wheel basenames in ASCII byte order and concatenate
one record per wheel with lowercase SHA-256, two spaces, basename and LF.
Name the new snapshot after the SHA-256 of these bytes. Preserve prior snapshots.
Review changes to the script's identity, count and target checks together with
both declarations. Repeat clean offline installation and rejection controls before
switching. Changing Python, pip or native inputs also requires renewed review.

PyPI hashes establish equality with published bytes. Ten wheels had matching
attestation subjects, six lacked artifact-specific provenance. No independent
publisher authentication was established. The local review records identify each
case. Repeat the advisory review at update time.

## Outstanding qualification work

- During the CPython build tests a 114-character temporary path exceeded the
  108-byte Unix socket limit. Multiprocessing selected a fallback location,
  affecting permission tests. Short private paths resolved the failures. Inspect
  actual child storage, socket paths, caches and shared memory during qualification.
  Setting TMPDIR alone does not establish confinement.

Provisioning demonstrates availability. Platform and release qualification remain outstanding.

## Static checks

From the checkout root run each command and inspect its status and diagnostics.

```bash
.venv/bin/python -IB -m mypy --no-incremental
MYPYPATH=src .venv/bin/python -IB -m mypy --config-file= --check-untyped-defs --exclude '^tests/fixtures/' tests scripts
.venv/bin/ruff check --no-fix src/git_crypto_migrate tests
.venv/bin/ruff format --diff src/git_crypto_migrate tests
```

The first command uses the production root in `pyproject.toml`. Supplying
paths overrides that selection. The second deliberately loads no mypy
configuration. It resolves production imports through `MYPYPATH=src`
and checks development code with ordinary defaults plus body checking. It cannot satisfy the production gate. Tests and scripts may use
`Any` and assertions. Encourage annotations. Ruff is required for production
and tests, optional for scripts. Review diffs and edit sources manually.

Annotate production functions and methods. Prohibit production assertions
and explicit or implicit `Any` with one narrow typing exception. Immediately
contain an external interface's declared `Any` return as `raw: object = read()`.
Before relying on a narrower type or property, validate applicable exact types,
ranges, structure, nested element types and values, representation and semantics.
A list check alone cannot establish `list[int]`. Reject Boolean values where
mathematical integers are required. Mypy permits `Any` on the right of explicitly
annotated assignments, even to more specific types. Review compliance manually.
Justify casts and narrow coded suppressions locally. No annotation, cast or
suppression can replace validation. Keep instrumentation outside production.

The owner accepts residual development-tool risk. Investigate suspected
malfunctions and warnings before relying on results. Document corrections,
reasoned acceptance or outstanding issues. Repeat representative discovery
and diagnostic examples after material changes to tools, layout or settings.
See [Part IV](software-architecture-part-4.md#static-development-and-release-gates)
and the [Phase 0B.2 report](phase-0b-2-results.md).

## Running tests

Run from the checkout root. Use the first command for routine Level 1
testing and the second for Level 2. The next commands select the permanent
FIFO regression, list tests and display registered plugins.

```bash
sh scripts/test.sh
sh scripts/test.sh --hypothesis-profile=level2
sh scripts/test.sh tests/architecture/test_dependencies.py::Dependencies::test_named_pipe
sh scripts/test.sh --collect-only -q
sh scripts/test.sh --trace-config --collect-only
```

The [launcher](../scripts/test.sh) starts the local Python with `-IB` and a
fresh environment. It sets a short private home and temporary directory,
a system PATH and UTF-8 locale. It drops inherited `PYTEST_ADDOPTS`,
`PYTEST_PLUGINS`, optimization and Hypothesis settings. Clearing
`COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG` before Python starts
keeps `a1_coverage.pth` from starting measurement. Clear both for direct
Python commands too. Assertions remain active. Use trusted arguments only.

`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and pytest's autoload switch disable
third-party discovery. Explicitly load only `_hypothesis_pytestplugin`.
`HYPOTHESIS_NO_PLUGINS=1` disables Hypothesis extension discovery.
Ordinary tests omit gremlins, coverage and pytest's cache. Pytest uses
importlib mode with `src/` on the path, collects from `tests/` and ignores
`tests/fixtures/`. Directly supplied paths can change discovery.

### Properties and replay

[Profiles](../tests/conftest.py) `level1` (default) and `level2` budget 100
and 1000 examples per property. Both enable explicit cases, randomized
generation, targeting, shrinking and health checks without a per-example
deadline. Budgets do not guarantee distinct or independent examples.
Adjust for domain and cost. Level 3 settings remain property-specific.

Disable the example database. Direct incidental Hypothesis storage to the
temporary tree and remove it on shell exit. Leave observability and the
explain phase off to avoid unnecessary tracing and Git discovery. This
does not confine arbitrary tests. Record concrete inputs before discarding
failure output. For a short-term replay, substitute the failing node ID,
profile and recorded seed, or use a fixed seed to investigate a new run.

```bash
node=tests/implementation/test_example.py::test_property
sh scripts/test.sh --hypothesis-profile=level1 --hypothesis-seed=2026 "$node"
```

Seeds depend on versions and strategies. Save the original and minimized
inputs where useful, settings, expected result and failure mechanism.
For every genuine defect add a deterministic regression using literal inputs
or a reviewed fixture. An explicit `@example` also runs before generation.
Replace sensitive data with safe synthetic counterparts before tracking it.
Run a permanent case by node ID as for the FIFO regression above.

Use unit tests for individual contracts and properties for mathematical
invariants. Retain independently derived known answers, explicit boundaries
and negative cases. Matching encoder and decoder mistakes can pass a round
trip. Randomized results prove no general theorem.

### Outcomes

Accept passes within scope and investigate failures. Use strict
`pytest.mark.xfail` only for understood development failures. State the
reason and removal condition, constrain with `raises=` where practical and
keep the marked case narrow. Never override strictness. Unexpected passes
fail. Explain skips. Neither skips nor expected failures earn assurance
credit. Resolve expected failures affecting release requirements before
qualification. Inspect the short summary even after exit zero.

Treat collection, setup and teardown errors and unexpected empty collections
as failures. Interruptions, crashes and timeouts earn no credit. Pytest
treats warnings as errors to surface issues at their origin. Investigate
any other warnings too. Correct or explicitly document a justified acceptance
before reliance. See the [Phase 0B.3 results](phase-0b-3-results.md).

## Coverage measurement

Run from the checkout root. The first command runs ordinary tests. Each
`--coverage` invocation starts a **fresh measurement**, prints a terminal
report with missing lines and branches, and writes JSON. Place optional
`--html` immediately after `--coverage`. Remaining arguments select pytest
cases or a Hypothesis profile.

```bash
sh scripts/test.sh
sh scripts/test.sh --coverage
sh scripts/test.sh --coverage --hypothesis-profile=level2
sh scripts/test.sh --coverage --html
sh scripts/test.sh --coverage tests/architecture/test_dependencies.py::Dependencies::test_named_pipe
```

The launcher uses the same controlled environment for pytest and each
coverage.py command. It drops inherited coverage settings, including startup,
config and data paths. No pytest coverage plugin is needed. The printed
`coverage/runs/run.*` directory survives scratch cleanup. It holds `.coverage`,
`coverage.json`, optional `html/index.html`, and two exit codes. Use the exact
printed directory. To inspect a run without executing tests again, enter its
path at the prompt. Regenerate reports only with unchanged sources and config.

```bash
read -r -p 'Coverage directory: ' run
cat "$run/run.status" "$run/report.status"
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 .venv/bin/python -IB -m coverage report --rcfile=pyproject.toml --data-file="$run/.coverage"
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 .venv/bin/python -IB -m coverage json --rcfile=pyproject.toml --data-file="$run/.coverage" -o "$run/review.json"
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 .venv/bin/python -IB -m coverage html --rcfile=pyproject.toml --data-file="$run/.coverage" -d "$run/review-html"
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 .venv/bin/python -IB -m json.tool "$run/coverage.json" | less
```

`run.status` records coverage run with pytest. `report.status` records zero
if all requested reports succeeded, otherwise the last reporting failure.
The launcher preserves a failed run's exit even when reports succeed. Treat
partial results as diagnostic only. Missing status files indicate incomplete
work. Inspect pytest outcomes, collection warnings and reports independently.
Archive necessary evidence with source, tool identities, profile, command
and selections before deleting individual ignored run directories. No
automatic retention policy applies.

### Interpreting results

Branch mode measures Python in `src/git_crypto_migrate/` in the pytest
process. Directory discovery includes eligible never-imported modules in
regular packages. Tests, scripts, third-party environments, experiments
and fixture data are outside that tree. No subprocess startup hook or
multiprocessing capture is configured. Do not credit child execution.
Before relying on other contexts, arrange controlled collection, verify
child completion and reconcile their data within the intended run only.

Check JSON `meta.branch_coverage`, the file list, each applicable `summary`
and the corresponding missing line and arc arrays. Compare `num_statements`
with `missing_lines`, and `num_branches` with `missing_branches`. Review
`excluded_lines`, `num_partial_branches` and actual `executed_branches`.
An arc identifies a source and destination. Terminal BrPart alone cannot
count all missing destinations. Investigate missing files and unexplained
zero counts. The integrated checker requires positive production execution,
active branch measurement in JSON and raw data, and agreement between
the independently enumerated source tree and the JSON file population.
It regenerates the report from the run's `.coverage` and current sources
in a temporary directory and compares file records and totals. Keep the
checkout and run directory together and unchanged during review.

All current executable production code is deterministic. The checker
requires executable statements in each non-initializer module, no exclusions,
and complete statement and branch counts per file, including actual branch
destinations. A branchless file can have zero destinations with branch
measurement active. Initializers remain docstring-only and earn no coverage
credit. The infrastructure controls exercise branchless success, missing
execution, statement and branch gaps, lost files and inconsistent reports.
Review scope explicitly when introducing environment-dependent code.

Require zero missing statements and zero missing branch destinations for
deterministic mathematical code, shared primitives, mathematical types and
checked constructors, deterministic artifact codecs and canonical serialization,
including such code beside adapters. Measure and review environment-dependent
operations, platform adapters, filesystem and subprocess handling, external
interfaces, CLI and presentation without arbitrary percentages. No combined
percentage enforces these obligations.

When family tests exist, run each family's selection separately using the
same launcher with its own test paths. Keep separate reports and review
shared code in each. Reconcile expected subjects, tests and contexts at
integration and release. A combined run cannot fill either family's gaps.
Final subject assignments remain open.

### Exclusions and mathematical cases

The project retains coverage.py 7.18.0 defaults. Review `pragma: no cover`,
ellipsis bodies and `if TYPE_CHECKING:` (including `typing.TYPE_CHECKING`).
An exclusion can remove a clause or definition and eliminate a decision
from the branch count. Abstract declarations have no blanket exemption.
`pragma: no branch` can excuse an untaken destination without reducing the
denominator. The tool also recognizes structurally partial constructs such
as constant `if` and `while` tests. Inspect source even when counts are clean.
Never infer execution from an exclusion. Review defensive paths including
`typing.assert_never()` individually. Retain useful checks. Document approved
exceptions, why the path cannot occur, affected counts and residual limitations.
Difficulty alone never justifies omission.

Prefer separate validation branches for independent requirements. Test both
sides of domain and representation limits, including adjacent values. For
consequential decisions use modified condition/decision coverage (MC/DC)
reasoning. Seek pairs where one condition changes the outcome with the others
held fixed where practical. Manually examine coupled predicates for necessary
dependencies or ineffective logic and record consequential exceptions.
See [Part IV](software-architecture-part-4.md#coverage-acceptance) and the
[measured examples](phase-0b-4-results.md).

## Optional mutation experiments

Use pytest-gremlins opportunistically on small deterministic subjects,
especially mathematical boundaries and consequential decisions. No score,
execution, engine qualification or exhaustive survivor review is required
for development or release. Mandatory vectors, negative tests, fault injection,
independent derivation and structural coverage still apply. See
[Part IV](software-architecture-part-4.md#mutation-analysis).

From the checkout root run this example in Bash. It uses a private working
tree, the repository launcher and its accepted interpreter. Only the explicit
mutation command loads gremlins. The ordinary replay deliberately fails at
256. All edits and generated reports stay in the disposable tree.

```bash
(
    set -eu
    umask 077
    repo=$PWD
    work=$(mktemp -d /tmp/gcm-mut.XXXXXXXX)
    echo "$work"
    cd "$work"
    mkdir -p src/git_crypto_migrate tests
    cp "$repo/pyproject.toml" .
    cp "$repo/tests/conftest.py" tests/
    touch src/git_crypto_migrate/__init__.py
    target=src/git_crypto_migrate/octet.py
    cat > "$target" <<'PY'
def accepts(n: int) -> bool:
    if n < 0:
        return False
    if n >= 256:
        return False
    return True
PY
    cat > tests/test_octet.py <<'PY'
from git_crypto_migrate.octet import accepts

def test_sparse():
    assert accepts(-1) is False
    assert accepts(1) is True
    assert accepts(257) is False

def test_edges():
    assert accepts(0) is True
    assert accepts(255) is True
    assert accepts(256) is False
PY
    sh "$repo/scripts/test.sh" -q tests/test_octet.py
    timeout -k 5s 90s sh "$repo/scripts/test.sh" -p pytest_gremlins.plugin \
        --gremlins --gremlin-no-coverage-filter --gremlin-coverage-timeout=15 \
        --gremlin-mutant-timeout=10 --gremlin-report=console,json \
        --gremlin-operators=comparison --gremlin-targets="$target" \
        tests/test_octet.py::test_sparse
    cat coverage/gremlins/gremlins.json
    sed -i 's/n >= 256/n > 256/' "$target"
    sh "$repo/scripts/test.sh" -q tests/test_octet.py
)
```

For the improved experiment start fresh and replace the sparse node ID with
`tests/test_octet.py`. For actual work copy reviewed source and tests with
their required local dependencies into a new private tree. Avoid links back
to originals. Select a small source file with `--gremlin-targets`, one
operator such as `comparison`, `return` or `arithmetic`, and relevant pytest
paths or node IDs. Use trusted deterministic tests without live authority.
The temporary tree is not a sandbox.

Caching is off in the project configuration. The plugin can pre-scan coverage
and uses subprocesses with instrumented imports. Disabling coverage filtering
selects the collected tests for each edit. The plugin's data cannot supply
ordinary coverage evidence. Preserve interesting JSON results before another
run overwrites them. After review, enter only the printed directory to remove
the example, including reports and child caches.

```bash
read -r -p 'Disposable mutation directory: ' work
if [[ $work =~ ^/tmp/gcm-mut\.[[:alnum:]]{8}$ ]]; then
    rm -rf -- "$work"
fi
```

Inspect the edit, selected tests and outcome. Replay consequential changes
on a copy to check the responsible assertion. Investigate interesting
survivors where practical. A survivor can be inconsequential or reveal a
missing case or weak expectation. Correct genuine defects and substantive
test gaps. No general equivalence analysis is required.

Phase 0A observed a 100% score with a timeout and fixture setup error
without assertions, and exit zero with all mutants errored. Treat scores
and labels as leads only. Give no credit for timeouts, fixture or collection
failures, infrastructure errors, unexplained results or process success
alone. See the [Phase 0B.5 findings](phase-0b-5-results.md).

## Level 2 diagnostics

The integrated runner starts tools with a minimal environment and private
scratch storage. For individual Python commands clear inherited coverage
startup inputs first. Run the following commands separately to diagnose
the additional Level 2 stages.

```bash
unset COVERAGE_PROCESS_START COVERAGE_PROCESS_CONFIG
.venv/bin/python -IB docs/amendment-6-vectors/check.py
.venv/bin/python -IB docs/amendment-6-follow-up-vectors/check.py
.venv/bin/python -IB docs/amendment-7-vectors/check.py
.venv/bin/python -IB -m pip --no-cache-dir check
.venv/bin/python -IB scripts/check-docs.py
```

The local checker examines README and Markdown under `docs/` for balanced
triple-backtick fences and simple inline file links, headings and explicit
IDs. It does not contact external sites or validate every Markdown construct.
Review semantic consistency separately. To repeat basic report checks on
the unchanged checkout, set `run` to the printed directory and run
`.venv/bin/python -IB scripts/check-coverage.py "$run"`.

## Phase 0B.1 checkout checks

Run the dependency checker separately. The unittest commands remain available
for focused diagnosis. Use pytest above for ordinary testing.

```bash
.venv/bin/python -IB scripts/check-dependencies.py
.venv/bin/python -IB -m unittest discover -s tests/infrastructure -v
.venv/bin/python -IB -m unittest discover -s tests/architecture -v
```

Check each exit status. Discovery is explicit so historical experiments stay
separate. Isolated mode ignores PYTHONPATH. The checker locates `src/` relative
to the script and reads files directly. The original tests locate the checkout relative to
their own files. No installation is needed. Adding
`src/git_crypto_migrate/` or executing files inside it directly risks shadowing
standard-library `types`. The layout test checks finder resolution without relying
on the interpreter's already loaded modules.

[pyproject.toml](../pyproject.toml) records the development version consumed by
the layout test under a local tool table. Part IV targets 3.15 syntax. The
qualified production range remains open. There is no installable project declaration
or selected build system. Review distribution names, version source, backend,
package selection, entry points, licensing metadata, interpreter constraints and
verifier-only contents before adding packaging. Keep using the declarations above.

### Source and test ownership

The regular packages in `src/git_crypto_migrate/` follow the
[Part II table](software-architecture-part-2.md#package-boundaries).
Layout tests check the package inventory and docstring-only initializers
separately from implementation modules. Import values from their defining
modules. Keep the source inventory in sync when adding packages.

- `tests/infrastructure/` checks development metadata, layout and name resolution.
- `tests/architecture/` exercises dependency enforcement. Add runtime authority
  and injected capability checks here as operation paths become available.
- `tests/fixtures/` stores tool controls as data. The checker tests materialize
  TOML strings only in temporary trees and never execute those sources. Keep
  defective examples out of importable modules and production measurement.
- `tests/qualification/` holds independent fixtures and oracles without
  production imports.
- `tests/implementation/` checks actual subjects. Separate construction
  and assurance expectations and derivations. Reserve integration tests for
  assembled operations, qualification vectors for independent evidence, and
  distribution tests for isolated installed artifacts without checkout fallback.
  Preserve the existing specification vectors in `docs/`.

### Checked values and U64

Import `U64` from `git_crypto_migrate.types.u64`. Construct with
`U64(value=n)`. The keyword names the stored mathematical magnitude.
An exact built-in integer is required before either range comparison.
Wrong types raise `TypeError` without conversion or formatting the input.
Integers outside 0 through 18446744073709551615 raise `ValueError`.
These are internal constructor failures. Classify external failures where
their context is known. Units, host sizes and narrower limits remain
consumer obligations under the [Phase 1A design](Phase-1A-Mathematical-Values.md).

The frozen slotted dataclass supplies same-class equality, hashing and
keyword pattern matching. It provides no positional pattern fields,
ordering or numeric conversions. Replacement via `dataclasses.replace`
or `copy.replace` invokes checked construction. Static finality still
allows runtime subclasses. Class patterns and `isinstance` can accept
those subclasses. Check exact classes at substitution-sensitive inputs.
Only rely on values with established construction and integrity. Restoration
via generated `__setstate__` can bypass validation. Directly reinitializing
an existing instance can write a slot before validation fails. Copying
does not qualify untrusted state. Freezing protects ordinary use within
the trusted interpreter.

Run `sh scripts/test.sh tests/implementation` for focused runtime and
typing controls. The optimized child checks explicit rejection with
assertions disabled. Its execution contributes no coverage. The typing
test materializes [paired controls](../tests/fixtures/u64.toml) as separate
temporary files and invokes strict mypy with the production root and
one file at a time. It checks the entire diagnostic and source line.
Mypy accepts Boolean and integer subclasses for an int parameter.
Runtime controls cover those exclusions.

### Dimensional values

Import a nominal role from `git_crypto_migrate.types.dimensions`. For example,
`ByteLength(magnitude=U64(value=7))` carries a byte length. Each role has
one keyword-only constituent and requires its exact type to be U64.
Subclasses and raw integers raise `TypeError`. The constructor relies on
trusted U64 construction for range integrity. The same interpreter and
reliance assumptions apply to both layers. A shared magnitude supplies
no coordinate origin, membership or conversion between roles.

The [qualification inventory](../tests/qualification/README.md#phase-1c2-nominal-values)
describes the separate runtime and batched static controls. Keep checks
of operation arguments and results with their eventual interfaces.

### Import policy and limits

The [checker](../scripts/check-dependencies.py) walks regular Python source
under `src/`. Each module depends on its parent initializer. Import statements
add edges to named project modules, including the base of a from-import and
any matching child modules. A name without a matching child is treated as an
attribute of the base. This captures ordinary re-exports through the base's own
imports and can overestimate dependencies when attributes mask submodules.
All syntax branches count, including type-only, conditional, lazy and local
imports. Breadth-first traversal follows cycles safely and reports witness paths.
A package does not automatically load every sibling module.

Apply the following Part II boundaries to direct and reachable project modules.
Same-family imports and the common namespace initializer are included in traversal.

- `types` has no other family. `primitives` may additionally use `types`.
- Each of `external_read`, `external_write` and `external_sign` may additionally
  use only those two foundations. Their respective powers are public reading
  and checking, destination writing and private signing.
- `construction` (PLAN and EXECUTE) and `assurance` (VALIDATE and VERIFY)
  exclude each other. Assurance also excludes writing and signing packages.
  Apply those last two exclusions to the named `composition.verify` entry
  module under Part I's verifier distribution requirement and Part II's table.
- Authorization and attestation consume distinct handoffs. Remediation stays
  deferred. Composition selects operation capabilities and CLI handles delivery.
  These roles and the remaining operation ceilings require review. They do
  not specify a complete module allowlist. An unflagged edge grants no authority.

Exit 0 lists the checked population with no detected forbidden path. Exit 1
reports forbidden paths. Exit 2 signals bad invocation or incomplete inspection,
including invalid syntax, missing packages, unclassified Python files, symlinks,
non-regular `.py` candidates (including FIFOs),
unknown explicit project module targets, wildcard imports and selected names
associated with loading, reflection or registration (see `REVIEW`). Treat any
unexpected failure as inconclusive. Keep the checkout quiescent during checks. Name matching can flag unrelated code.
It cannot reliably identify indirect aliases, computed lookups, custom decorators,
plugin configuration, callbacks, closures, generated code or import hooks.
The graph excludes non-project internals, native code, stubs and non-Python
files. It does not validate attribute existence, runtime resolution or injected
objects. Inspect these separately as the source population grows.

Part I requires independent interpretation even when imports pass. Shared
operations must never decide scope, policy or acceptance. Review actual loading,
configuration, privileges and effects, including Part III resource lifetimes.
Exercise all five VERIFY objectives through library and CLI with writing and
generation physically absent, including failure paths, before claiming stripped
distribution qualification. Later work includes real-subject coverage review
and applicable gate evidence under Part IV. See the
[Phase 0B.1 report](phase-0b-1-results.md).
