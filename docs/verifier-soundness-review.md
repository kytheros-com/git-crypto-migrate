# Verifier soundness review

This change ledger is explanatory. The [model](mathematical-model.md#transformation-verification-acceptance),
[design](design-requirements.md#dr-041), [acceptance gate](verification-requirements.md#positive-completion)
and [artifact contract](artifact-formats.md#independent-verification-report)
are normative. No existing identifier or mandatory transformation criterion
was removed.

## Amendment 7 scope

The [decision ledger](requirements-amendment-7.md) updates the assumptions of this review. The soundness implication presupposes trustworthy execution and correct qualified dependencies, operator-controlled isolation, access and quiescence. Unknown flaws exploited by hostile data can invalidate those premises for both migration and verification. A VM may help containment but cannot restore a compromised verifier. Targeted interface controls and detection of violations remain mandatory. Comprehensive independent observation is outside Q and E. Below, containment and isolation refer to specific retained controls. Earlier version numbers describe historical changes.

Read-only validation and operator-controlled revision are E obligations tested under Q. Final artifacts cannot prove the absence of transient writes or forbidden access. VR-019-01 independently rederives validity, bindings and approval with public evidence. No T row, acceptance predicate or completion condition is removed.

## Relaxations and delegation

| Prior provision | Exact change and remaining safeguard |
| --- | --- |
| Mathematical acceptance equivalence and DR-022 | Remove any implication that a complete passing table alone suffices or compels success. Preserve the entire table as a necessary condition. A sound verifier can withhold success. Independent predicate coverage and delivery are additional obligations |
| DR-038, AF-023, VR-022-02/03 | Remove the blanket requirement to set, account for and enforce comprehensive stage memory, compute and storage budgets. Ordinary allocation, scheduling and capacity may be left to the environment. Enforce every safety bound and selected operational limit. Qualify exhaustion paths and reject incomplete work. Estimates and telemetry have no acceptance role |
| RC-005 and platform kernel controls | Replace mandatory separate stage-wide memory and storage budgeting for probes with demonstrably bounded demand across each probe and suite. Fixed fixture limits and checked expansion or qualified OS controls can supply it. Keep finite deadlines, process and byte bounds, termination, isolation and rejection of uncertainty. No stage-wide host quota is implied |
| RC-004–005, platform termination and storage checks | Limit reclamation guarantees to supported operating conditions. Retain controlled lifetimes, bounded cleanup attempts and containment independent of deletion. Leave availability and recovery from arbitrary host failure to the environment. No advance capacity guarantee, dedicated storage or reservation is necessary. Actual path, error and required persistence semantics still need qualification |
| DR-038 failure delivery rule, including DR-003, DR-022, DR-031, RC-002–003, AF-014, AF-019–020, AF-025, VR-014-02, VR-018-02, VR-020-01 and VR-022-02 | Qualify only the ability to deliver diagnostics, failure details, established results, status and reports when execution or output itself becomes impossible. Preserve and report them whenever possible. A failed attempt can leave no report. No completed artifact may omit required content and no successful stage may omit mandatory capability reporting. No failure artifact is required to survive arbitrary host loss |

The last rule applies across stages to impossible delivery only. It does
not waive any required finding, review, retention policy or blocker in
a completed operation. Source immutability still applies on every path.
DR-019 quiescence, DR-035 destination isolation, DR-039–040 inventory
equality and empty arrays, authorization before signing, RC-010 discovery,
diagnostic coverage and all historical evidence distinctions remain intact.

## Strengthening and consistency decisions

* DR-041, VR-025 and VT-038 separate truth, evaluation and delivery.
  DR-035 now requires a completed result for the bound state. Original
  operational assurance remains separate from transformation truth.
  Local mandatory execution failures prevent a positive decision.
* AF-007, AF-019, AF-022 and AF-028 use verification-report and
  transformation-verification v4 for revised semantics and input bindings.
  A detached signature or external trust input can change independently
  of the signed artifact bytes. Supplemental role digests close that gap
  without duplicating transitive commitments. Existing v3 reports retain
  their earlier meaning and cannot establish v4 completion. AF-021
  citations in this profile must identify the supported report version.
  No change to plan, authorization, manifest, snapshot, inventory or
  SSHSIG namespace versions is required.
* DR-021 permits a transient result. AF-028 makes completion mandatory
  on either channel. Report persistence, operator publication and optional
  attestation remain separate. Failure to complete delivery takes precedence
  over any provisional conclusion. Lack of a conclusion creates no new enum.
* OC-019 and RCT-012 make explicit the limits of failed reads. A valid
  negative for an independent absence probe cannot excuse a missing
  known member. The [corrected RCT-012 study](../experiments/git-experiments/subprocess-failures.md#corrective-review-after-publication)
  also shows why kill requests, status, observed bytes and cleanup are
  separate facts. The live overflows exited normally. The corrected
  timing audit counted a nested substage once and checked its lower bound.
  These are useful consistency checks, never proof of guaranteed delivery.

## Choices still requiring qualification

Start with an explicit immutable criterion registry, unresolved entries,
one final decision point and a private caller-controlled result channel.
An in-process return or fresh isolated output plus matched status can
avoid a transactional store. Compare complete key sets before indexing.
Use independent small byte and graph vectors to test shared primitives.
Retain separate derivations where a shared omission could escape detection.

Specify the policy extension registry and supplemental role encodings,
CLI status mapping, channel integrity and completion indication, persistence
requirements for selected outputs, operational defaults and any required
termination controls before integrating the corresponding subsystem. Establish the trusted host,
cryptographic and consistent-input assumptions for each supported profile.
Qualify the implication from actual checks to the mathematical proposition,
including historical evidence contracts. Prioritize stale-result and
late-output faults in the [bounded proposal](../experiments/git-experiments/verification-completion-proposal.md),
then registry failures and interrupted data paths. The proposal is unexecuted.
