# Proposed physical inventory investigation

Design only. No runs or new observations accompany this proposal.
The [execution-capture study](results/#execution-capture-v1) required an
index in its independent inspector. Its missing-index and orphan-index
fixtures were rejected **before Git**. That archive demonstrates neither
a Git negative lookup nor recovery. Its full-body comparison used an
independently known logical set. It cannot establish discovery outside
that storage grammar.

Use [DR-039–040](../../docs/design-requirements.md#physical-inventory-and-authorized-omission),
[the sets and admission rules](../../docs/mathematical-model.md#physical-inventory-and-disposition),
[AF-026–027](../../docs/artifact-formats.md#physical-evidence-and-individual-dispositions),
OC-019, RC-010/RCT-015 and [VR-024](../../docs/verification-requirements.md#vr-024).
Keep capability probes separate from qualification and policy-level tests.

## Bounds and evidence

Propose twelve rows per native format on the existing Linux x86-64 VM.
Use one primary fixture per row with bounded in-memory mutations. Alternate
ordinary and bare layouts. The 24 planned fixtures and their small
synthetic catalogs bound the study only. Fixture sizes and experiment
budgets impose no repository admission thresholds under DR-038.
Retain all [RCT-011 child prerequisites](README.md#safety-boundary-before-git)
and the capture study limits including six prerequisite children, 256 Git
calls, 180 seconds, 512 KiB per command stream, 32 MiB aggregate streams,
512 MiB child address space, 2 MiB per file, 512 entries and 8 MiB sampled
temporary storage. Cap retained evidence separately at 32 MiB. Stop and
report unmet coverage on any limit. No new dependencies or host changes.

Construct expected frames, native edges, physical copies and roots in
Python. Keep original synthetic subjects frozen. Exercise only independently
safe conditions on disposable isolated views. Never repair storage, rebuild indexes or
try to extract objects from rejected storage. Use no real source, remote,
source commands or migration signer. Changes after approval use distinct
frozen variants and simulated authorization bindings. Label synthetic
outcomes separately from actual Git observations. Cryptographic
authorization qualification remains separate.

Record raw bounded evidence, file and frame digests, copy accounting,
inspection and access bindings, per-ID enumeration and lookup results where applicable,
base and final closures, individual dispositions, candidate sets
and expected rejection stage. Use independent copies of a known indexed
baseline when withholding an index. Treat the original expected catalog
as an oracle only. Stop at inspection for unsupported storage. Only measure Git on
a safely contained equivalent synthetic view of supported storage.
If a required condition cannot be established, record that limitation
and exercise the independent rejection path.

## Priority matrix

| Priority | Case | Required distinction or negative control |
| --- | --- | --- |
| 1 | Indexed complete pack, selected and unreferenced objects | Reconcile all three inventories. An ordinarily visible unreachable object needs no special disposition. |
| 1 | Intact pack without index, reachable tip elsewhere | Reject before Git or disposition, even when all selected tips are accessible. Use the indexed baseline to establish what was withheld. |
| 1 | Orphan index, truncated pack or unresolved delta | Reject even with a signed ignore instruction or another accessible copy. |
| 1 | Identical loose, indexed and unindexed copies | With only supported copies require one candidate and full physical multiplicity. Adding an unindexed copy blocks admission even if the same bytes remain accessible. |
| 1 | Conflicting copies or claimed ID mismatch | Reject before disposition. Inject a simulated same-ID conflict separately from a genuine wrong declared ID. |
| 1 | Enumeration differs from lookup, partial output or timeout | Reject unknown or contradictory evidence. No absence inference. |
| 2 | Independently validated unreachable blob and required parent absent from Git discovery | Require complete ordinary physical evidence before any choice. A required parent cannot be excluded. Reject unexpected absence. Exercise confirmed absence with synthetic records if no qualified live case exists. |
| 2 | Excluded ID shares a prefix with a scoped ID | Use a test-policy minimum of one digit and a fixed verified pair, with no unbounded hash search. Check metadata and blob ambiguity, mixed case, full IDs, an excluded-only match and over-width runs. |
| 2 | INCLUDE commit reaches another proposed EXCLUDE | Reject conflict and omission. Reauthorize both as explicit roots, verify shared closure once, then revise base roots and reject surplus actions. |
| 2 | Individual decision mutations | Reject missing, repeated, contradictory, unknown, collective or wildcard decisions, an action changed under old approval, an excluded mapping and an altered manifest. |
| 2 | Empty scope and independently validated hidden objects | Require complete explicit exclusion for empty output. INCLUDE expands scope. Missing evidence remains blocking even with zero selected refs. |
| 3 | New state after authorization | Add a duplicate, repack, remove an index, change access policy or change discovery with stable IDs. Reject at both gates. Compare recorded-only verification with sufficient and missing historical proof. |

First establish the physical and discovery boundary. For priority 2,
use independent record-level controls for decision logic whenever ordinary
qualified inspection and Git access cannot establish a supported live
case. Such controls confer no repository admission or access capability.
No result from these proposed cases is assumed by the initial profile.
