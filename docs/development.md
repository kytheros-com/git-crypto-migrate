# Offline development environment

This checkout uses a conventional GIL-enabled CPython 3.15.3 on Linux x86-64.
The [six direct tools](../requirements/dev.in) and their
[complete wheel lock](../requirements/dev-cp315-linux-x86_64.txt) are for development only.
The lock covers 16 distributions with one accepted artifact per version.
Keep them out of the library, CLI and verifier runtime requirements.
[Part IV](software-architecture-part-4.md) governs qualification.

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

- Control pytest plugin discovery explicitly. The preliminary checks used
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` with `-p _hypothesis_pytestplugin -p pytest_gremlins.plugin`.
  Control coverage.py's executable `a1_coverage.pth` startup behavior and its
  `COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG` inputs.
- Account for Hypothesis storage and incidental Git discovery. Preserve concrete
  counterexamples and boundary examples.
- pytest-gremlins 1.17.1 remains conditional. A timeout and fixture setup error
  produced a 100% score without assertions. Exit zero also occurred with all
  mutants errored. Require independent population reconciliation, exclusion
  records, evidence of the responsible assertion and durable source and edit
  identities. Keep caching disabled for qualification.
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
.venv/bin/python -IB -m mypy --config-file= --check-untyped-defs --exclude '^tests/fixtures/' tests scripts
.venv/bin/ruff check --no-fix src/git_crypto_migrate tests
.venv/bin/ruff format --diff src/git_crypto_migrate tests
```

The first command uses the production root in `pyproject.toml`. Supplying
paths overrides that selection. The second deliberately loads no mypy
configuration and checks development code with ordinary defaults plus body
checking. It cannot satisfy the production gate. Tests and scripts may use
`Any` and assertions. Encourage annotations. Ruff is required for production
and tests, optional for scripts. Review diffs and edit sources manually.

Annotate production functions and methods. Prohibit assertions and all
`Any` in release code. Review values from incomplete interfaces even if mypy
accepts an annotated assignment. Justify casts and narrow, coded suppressions
at the site. Neither may hide `Any` or replace runtime validation. Keep
instrumentation separate and check uninstrumented production code.

The owner accepts residual development-tool risk. Investigate suspected
malfunctions and warnings before relying on results. Document corrections,
reasoned acceptance or outstanding issues. Repeat representative discovery
and diagnostic examples after material changes to tools, layout or settings.
See [Part IV](software-architecture-part-4.md#static-development-and-release-gates)
and the [Phase 0B.2 report](phase-0b-2-results.md).

## Phase 0B.1 checkout checks

Run each command from the checkout root with the accepted environment.

```bash
.venv/bin/python -IB scripts/check-dependencies.py
.venv/bin/python -IB -m unittest discover -s tests/infrastructure -v
.venv/bin/python -IB -m unittest discover -s tests/architecture -v
```

Check each exit status. Discovery is explicit so historical experiments stay
separate. Isolated mode ignores PYTHONPATH. The checker locates `src/` relative
to the script and reads files directly. Tests locate the checkout relative to
their own files. No installation or application import is needed. For future
library tests expose only `src/` as the application search root. Adding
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
All initializers currently contain only docstrings. Update the temporary
13-file scaffold control deliberately when adding implementations.

- `tests/infrastructure/` checks development metadata, layout and name resolution.
- `tests/architecture/` exercises dependency enforcement. Add runtime authority
  and injected capability checks here as operation paths become available.
- `tests/fixtures/` stores tool controls as data. The checker tests materialize
  TOML strings only in temporary trees and never execute those sources. Keep
  defective examples out of importable modules and production measurement.
- Create `tests/implementation/` with actual subjects. Separate construction
  and assurance expectations and derivations. Reserve integration tests for
  assembled operations, qualification vectors for independent evidence, and
  distribution tests for isolated installed artifacts without checkout fallback.
  Preserve the existing specification vectors in `docs/`.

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
distribution qualification. Later work includes test execution, coverage and mutation
configuration and applicable gate evidence under Part IV. See the
[Phase 0B.1 report](phase-0b-1-results.md).
