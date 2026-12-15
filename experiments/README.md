# Interoperability experiments

[Initial execution platform](../docs/platform-requirements.md) · [Isolated object capture](git-experiments/#isolated-object-capture)

[Git object storage and retrieval](git-experiments/) explores what a particular
executable does with independently specified inputs. A discrepancy calls for
review of the contract, fixture and environment. A passing run establishes
only the recorded observations.

The [assurance categories](../docs/verification-requirements.md) and
[runtime requirements](../docs/runtime-capability-requirements.md) give
different jobs to four other activities.

- Formal implementation qualification evaluates a specific utility version
  and configuration through review, broader fixtures and adversarial testing.
- Mandatory runtime capability tests gate each applicable stage on documented
  support and bounded probes of the actual dependency and environment.
- Per-operation verification checks each real action, such as reading back
  each written object and comparing its physical bytes.
- Independent transformation verification reconstructs the required evidence
  for one migration from repositories, artifacts and policies, without trusting
  the migration implementation or needing signing access.

Exploration can inform all four activities. Its results satisfy none of those
obligations by themselves.

[Historical Git object representations](git-experiments/#historical-object-representations)
extends the canonical storage work to RCT-004. It separates exact bytes,
Git's interpretation of native relationships, supplementary diagnostics and
the frozen application disposition. Even blocked inputs are deliberately
written inside isolated test repositories.

[Annotated-tag dereferencing](git-experiments/#annotated-tag-dereferencing)
explains the published macOS control failure and compares immediate targets,
physical headers, recursive peeling and traversal across Git versions.

[Complete Git inventory and packed storage](git-experiments/#complete-object-inventory)
extends RCT-003 and selected RCT-004 observations to RCT-005. It compares
all local objects with a separate named-root walk and checks pack entries,
including overlapping copies and both delta forms.

[Direct and symbolic reference state](git-experiments/#direct-and-symbolic-reference-state)
investigates RCT-006. It separates the immediate named graph, administrative
HEAD, recursive resolution and physical native endpoints. The depth sweep
tests whether the executable can support the application's eight-edge limit.

[HEAD and exact reference representations](git-experiments/#head-and-exact-reference-representations)
investigates RCT-007. It compares the intended graph with Git queries,
loose files and packed records, including names that can collide on the
destination filesystem. See the [VM observations](git-experiments/results/#reference-representation).

The [Unicode reference supplement](git-experiments/#unicode-reference-supplement)
compares both spellings through Git and the filesystem under three
repository configurations.

[Unicode symbolic resolution across storage representations](git-experiments/#unicode-symbolic-resolution)
follows the macOS Unicode failures through loose, retained and pruned
storage with independent reader evidence and a fresh pruning control.

The [v2 reader correction](git-experiments/#independent-unicode-readers-in-v2)
separates exact storage, path access, native resolution and verification.
It can replay the original MacBook supplement alongside a fresh live run.

[Complete physical reference discovery](git-experiments/#complete-physical-reference-discovery)
investigates RCT-009. It compares blind Git scans, supplied-name queries
and a bounded files-backend inspection against a predeclared inventory.

[Physical object read isolation](git-experiments/#physical-object-read-isolation)
compares physical object evidence with replacement and legacy graft
interpretation under independently controlled reader environments.
