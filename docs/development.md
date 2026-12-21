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
"$python" -IB scripts/rebuild-dev.py --rebuild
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

- Strict mypy checking can report Any expressions on pytest fixtures and Hypothesis
  decorators. Resolve these at reviewed test interfaces while retaining the core rules.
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

Provisioning demonstrates availability. Formal tool, platform and release
qualification remain outstanding.
