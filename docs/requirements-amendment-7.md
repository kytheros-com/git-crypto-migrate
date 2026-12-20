# Amendment 7 — Execution assurance and plan validation

This ledger applies after `1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c` and the [implementation-readiness review](Git_Crypto_Migrate_Readiness_Review.md). The linked current clauses govern. Earlier records describe their own baselines. The recommendation to prioritize another comprehensive isolation experiment is superseded.

## Decision ledger

| Owner decision | Superseded obligation | Retained obligation and trace |
| --- | --- | --- |
| Accept residual execution risk | Comprehensive observation of attempted accesses or execution, OS sandbox qualification and independent proof of network isolation as admission gates | [DR-005](design-requirements.md#dr-005), [platform boundary](platform-requirements.md#approved-boundary), RC-001–005, VR-001, VR-023. Check the actual selected dependencies, views, arguments, configuration, descriptors, environments, responses and failures. Reject detected violations. |
| Keep untrusted data separate from operational authority | A requirement to enumerate even hidden prohibited attempts under RCT-011 | DR-001, DR-019, DR-035, DR-039–043, DR-049–050, [OC-021–023](git-object-codecs.md), RC-006–010, VR-015, VR-017, VR-024. Preserve independent original inspection, view exclusion, literal reads, inventory equality, source immutability, alias rejection, credential and evidence protection and exclusive construction. |
| Bound and supervise actual operations | Treating lack of general tracing as a lost response in RCT-012 | DR-038, DR-051, AF-023, AF-025, AF-028, [RC-004–005 and RC-011](runtime-capability-requirements.md), VR-022–025. Enforce checked bounds, exact framing, status, completion and protected handoff. |
| Make VALIDATE strictly read-only | Any interpretation of editing, canonicalization, recomputation or return to review as authority to correct inputs | [DR-003–004](design-requirements.md#dr-003), DR-011–013, DR-031–032, [AF-004–006, AF-009–015](artifact-formats.md#validation-report), VR-002, VR-018–019. Separate actionable rejection from operator-directed PLAN revision, resubmission and authorization. |

### Trust and limits

Assume a trustworthy operating system and execution environment, correct dependencies within qualified interfaces, operator-maintained source quiescence, environmental isolation and controlled access to repositories, evidence, credentials and other sensitive resources. Recommend a dedicated, tightly controlled Linux x86-64 VM for containment and quiescence. Physical Linux x86-64 remains eligible. Maintain an independently protected original for comparison and future verification. See [operator guidance](../README.md#preparing-a-migration).

A deliberately malicious repository may exploit unknown defects in Git, a cryptographic provider, Python, the OS or another dependency despite these defenses. The owner accepts this exposure for the initial release. A compromised host or guest can subvert the verifier too. A VM does not establish correctness inside it. Silence, unchanged bytes and valid signatures cannot establish absence of transient execution violations.

The [earlier installation and rejected admission](platform-requirements.md#reference-installation-and-observed-configuration) tested partial kernel controls and attempt observation. Its incomplete observation remains a limitation of that experiment. The historical failure is unchanged. Neither the experiment nor this amendment qualifies the installation. Landlock, libseccomp, seccomp, tracing and equivalent observation are optional. Remaining storage, interface, bounds and [subprocess completion](../experiments/git-experiments/subprocess-failures.md#corrective-review-after-publication) obligations still need qualification.

### Assurance and version impact

* **Q.** VR-001-02, VR-002-03, VR-018-03, VR-019-03, VR-022-03 and VR-023-04 focus on controlled interface tests, input integrity, advisory diagnostics, revision and stale handoffs. Use targeted instrumentation or doubles. No further isolation experiment gates development.
* **E.** VR-001-01, VR-002-02, VR-015-02, VR-017-02, VR-018-02, VR-019-02, VR-022-02, VR-023-03 and VR-024-04 require applicable run controls, read-only validation, current evidence and rejection on observed loss of protection. A current verifier must pass its own gates. An earlier E violation alone does not establish a false transformation.
* **T.** Keep all 26 base criteria and transformation-verification v12 unchanged. VR-019-01 rederives logical validity and authorization. VR-025 requires complete independent predicate coverage and delivery. The [verification implication](mathematical-model.md#transformation-verification-acceptance) remains conditional on the declared trust premises. The [soundness review](verifier-soundness-review.md) explains why procedural history cannot be inferred from the resulting state. No signing access during verification and no expansion of DR-053.
* **Bindings.** Use fresh immutable capability profiles incorporating `git-crypto-migrate/controlled-interfaces` v1 for the revised probes and stage contracts. AF-025 v5 already carries the executable-specific ProfileRef, outcomes and limits. It stays local, without an artifact back-edge. Require fresh immutable validation policies incorporating `git-crypto-migrate/read-only-validation` v1 under AF-014. Compare policy identity and digest at every applicable reliance boundary. Earlier policies, qualifications and approvals cannot be relabeled. Actual procedure compliance is an E obligation, never a new T result.
* **Compatibility.** Keep AF-007 schemas and domains, collection meanings, AF-032 purposes, snapshot v2 and logical-destination v1. Keep semantic-execution v2 and semantic-reference v1. Neither policy change alters the object, recognition, signature or interchange grammar. The existing policy and profile slots distinguish the contracts. No inference about execution isolation may be made from an earlier signed artifact.

## Current artifact graph

[Indexed fixtures](amendment-7-vectors/digests.json) rebase the [previous graph](requirements-amendment-6-follow-up.md#current-artifact-graph) for VT-056. In the mock validation policy change the ID to `validation-a7`, version string `1`, and include `"procedure":{"id":"git-crypto-migrate/read-only-validation","version":"1"}`. This clause identifies the procedure within the policy document. Keep the same twelve logical checks and dependencies. Bind the raw SHA-512 of the new JCS document in the plan and both applicable reports.

Regenerate the validation report and authorization for the new plan, the approval message and mock, manifest, migration message and mock, verification report, attestation message and mock, remediation report and index. Including policies and plan, 13 of 27 indexed files change. The fourteen unchanged files include every base collection. The three real Git frames, snapshots and logical destination are unchanged. Apply the [original mock and digest recipe](requirements-amendment-6.md#current-artifact-graph). Mock evidence grants no authority.

## Specification controls

Run the three offline checks from the checkout with Python 3.10 or later.

```sh
python3 -B docs/amendment-6-vectors/check.py
python3 -B docs/amendment-6-follow-up-vectors/check.py
python3 -B docs/amendment-7-vectors/check.py
```

These finite oracles check expected bytes, references and consequences. The [test matrix](verification-requirements.md#test-requirements) requires implementation tests separately. Establish a passing counterpart before each isolated mutation and assert the intended reason. Reject incomplete safety evidence independently of whether the output bytes match.

### VT-067 controlled execution

| Change to an otherwise passing synthetic invocation | Expected outcome |
| --- | --- |
| Remove syscall observation, optional sandbox facilities and independent network monitoring separately and together | No failure for those omissions. Require every applicable controlled invocation, response and protection check. Record limits without claiming complete containment. |
| Supply an inert source hook, filter, program or remote in a supported fixture | Inspect original evidence. Verify independently synthesized settings, excluded paths, disabled retrieval, selected executable, exact argument list and allowed descriptors. Reject unsupported configuration or promisor state under OC-021. Never contact a remote. |
| Inject an inherited helper, attempted transport, secret descriptor or unauthorized launch at the tested boundary with otherwise correct output | Block under RC-004 and RCT-011 even for a denied attempt. No downstream signer, stage success or positive verifier result. |
| Truncate a batch by one byte, corrupt length, omit status, stall a stream, exhaust a bound or fail reaping | RCT-012 blocks for the respective framing, status, timeout, resource or supervision error. Never infer absence. Independently known missing members remain disagreements. |
| Lose stable source access, alias source through a shared store or fail to establish exclusive destination creation | Block the affected operation before unsafe use. No mutation of source, unintended destination or migration signing on failed preflight. |
| Drop one mandatory T result or substitute a stale policy despite perfect Q and E evidence | Reject under VR-025 or VR-019-01. No verified success. Conversely a correct table cannot override a failed current verifier gate. |

### VT-068 and VT-069 validation and revision

Use the [submitted plan](amendment-7-vectors/revision/submitted.json) with all six original input collections. Only the minimum has changed from 7 to 8. Every collection still matches its submitted count and digest. The sole seven-digit blob record is now spurious. Its diagnostic and coverage are stale. Require [INVALID](amendment-7-vectors/revision/rejection-report.json) and a separate [blocking diagnostic](amendment-7-vectors/revision/rejection.jsonl) identifying the submitted record, original blob and range, cause and advisory next step. This reports defective submitted evidence and creates no new semantic finding.

Only on explicit operator direction use PLAN to retain 8 and regenerate the [revised plan](amendment-7-vectors/revision/revised.json) into separate storage. Supply zero bytes for `recognition.jsonl` and `plan-diagnostic.jsonl` in its own collection directory and the original bytes for the other four input streams. Recompute both domain-specific empty commitments and counts. Two blobs still scan completely, with zero retained occurrences. No decisions or dependencies arise. Resubmit for a [fresh VALID result](amendment-7-vectors/revision/resubmitted-report.json). Use the original empty validation diagnostic stream for that result. The original VALID report and authorization bind neither changed revision. Require new approval before execution. The example stops before authorization of the revision.

For each path compare exact input bytes and directory entries before and after. Check the utility's open modes, write destinations, rename, replacement and cleanup paths with test doubles. A temporary write followed by restoration fails. Require protected disjoint output and no automatically generated revision. Include the following independent controls.

| Input or event | Expected result |
| --- | --- |
| Add insignificant JSON whitespace to explicitly editable valid input | Same canonical identity in memory. No rewrite. Reject the same bytes presented as canonical interchange. |
| Duplicate a decoded key, supply an invalid primitive or omit a required plan field | Reject before reliance. Use stage diagnostics if identity cannot be established. No normalization or fabricated plan ID. |
| Delete a required collection, change a count or substitute a different record without rebinding | Block for missing required input or established binding mismatch. Never regenerate evidence inside VALIDATE. |
| Submit a properly bound UNRESOLVED choice, a blocked cycle or a stale snapshot | INVALID for the established blocker. Never pick a target, switch to preservation, remove an edge, change roots or refresh commitments. |
| Fail to establish required evidence without a proved defect or operational fault | INDETERMINATE where reportable. Identify the gap. No inferred negative or VALID. |
| Fail an input read, interrupt output, alias a report to an input or lose protected delivery | Operational failure. Report OPERATIONAL_ERROR when safely possible, retaining established failures. No positive handoff or unsafe fallback. |
| Change a bound collection and update its plan reference but reuse the old VALID result or approval | Reject stale handoff and authorization even if the new proposal independently passes. Require validation of the exact revision, current prerequisites and fresh approval. |

## Readiness

The [five readiness classes](design-requirements.md#implementation-and-release-gates) govern. After completion and review, no outstanding decision blocks the deterministic core. Integrate each affected subsystem only after defining its applicable contracts. Qualify actual storage, process supervision, Git and provider interoperability, evidence and access controls, revision handling and the verifier before production reliance. Release still requires applicable qualification and acceptance. Deferred features remain separate. No production implementation, readiness certification or new isolation measurement is supplied.
