# Git Crypto Migrate | Implementation readiness

**Decision recommended for Jason Martin**  
Start the deterministic Python core and qualification experiments. Keep live repository admission, signing, migration completion, and production release gated.

**Reviewed baseline** [1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/README.md) on main, including the Amendment 6 SHA proximity follow-up. The scope is the initial Linux x86-64 profile and its three admitted object-format pairs. This is an engineering review of the specification and committed evidence. It confers no implementation or runtime qualification.

## 1. What is ready

| Area | Disposition | Engineering consequence |
| --- | --- | --- |
| Object and reference correspondence | Start now | Use typed full IDs, immutable frames, ordered native occurrences, and a separate name mapping. Reject duplicate keys before indexing and check both sides of the bijection. |
| Semantic references | Start now | Keep the full resolution inventory separate from selected closure. Bind original offsets, retain every translation support, and derive the review reasons independently. |
| Artifact encoding and commitments | Start now | Implement strict primitives, canonical bytes, framed digests, collection order and exact joins. Use fixtures before accepting operator data. |
| Verification decision | Start with synthetic evidence | Freeze the base criterion set independently of the producer. Separate the decision from delivery. Check denial and interruption before integrating authority. |
| Physical capture and external tools | Prototype under controlled conditions | A parser can work on supplied bytes. A live stage also requires qualified capture, observation, and Git corroboration. |
| Trust, generation, and acceptance | Design now, integrate after policy qualification | Declare externally approved inputs, role selection, provider outcomes, and protected delivery. Mock bindings grant no authority. |

The [design's final section](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/design-requirements.md#decisions-required-before-implementation) currently groups pre-implementation decisions, empirical qualification, and later extensions together. I recommend explicitly splitting those categories in the next work order. Preserve every mandatory gate. Gitlink translation, new remediation algorithms, and functional notes repair do not need designs before work on the core. DR-003 and RC-011 still call for the public, analysis-only REMEDIATE operation.

## 2. Evidence checked

I reviewed the current design, mathematical model, artifact formats, codecs, platform and runtime requirements, verification specification, soundness review, and amendment history. I used GitHub files pinned to the commit above and ran the two published checkers from a temporary copy. No repository files were changed.

| Check | Result |
| --- | --- |
| Design traceability | All 53 DR numbers represented, expanding stated ranges |
| Verification criteria | 26 transformation, 16 execution, and 17 qualification rows |
| Mandatory transformation IDs | Exact agreement between the T rows, mandatory catalogue, and both example verification reports |
| Test inventories | 66 VT rows, 16 RCT rows, and 22 OCV rows. Counts describe coverage specified, not tests executed |
| Original Amendment 6 checker | 27 graph files, 12 validation checks, 26 transformation results, three mock bindings, 67 lexical cases, three format pairs with 15 mutations each, and 11 graphs passed |
| Current follow-up checker | Updated graph passed, along with 33 review cases per pair and all three updated proposal sets |

Reproduce from the repository root.

```sh
python3 -B docs/amendment-6-vectors/check.py
python3 -B docs/amendment-6-follow-up-vectors/check.py
```

The follow-up imports the original checker. These runs share an oracle. The complete artifact example uses two blobs, one tree, a lightweight tag, an explicit root, and unborn HEAD. There is no native signing target. The three-pair semantic streams exercise a different layer. They cannot establish that a signed commit and annotated tag will survive a real migration.

I counted 25 distinct policy IDs paired with versions in the current flat example. Five documents appear in policies.json. The other 20 use the [specified synthetic leaf convention](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/requirements-amendment-6.md#current-artifact-graph), including the 14 crypto roles. This is intentional. A production resolver must reject an absent required document even when the example checker can reconstruct a mock preimage.

## 3. Decisions and evidence needed before integration

### A. Stage completion and continuity

[DR-035, DR-041, DR-050–053](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/design-requirements.md#completion-and-later-reliance), [AF-028](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/artifact-formats.md#independent-verification-report), [VR-025](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/verification-requirements.md#positive-completion)

Define one invocation contract for each operation. Include requested mode and objective, checked input identities, required products, runtime observations, terminal status, and the receiving party's acceptance check. Use fresh private output for each attempt. Give the public verifier no signing capability. Pass a sealed report to a separately authorized attester.

Recommended v1 lifecycle: fresh isolated staging, no resume of partially written destinations, explicit retention of protected failed evidence under operator policy, and separate publication. Do not overwrite or automatically delete an operator's prior attempt. Specify termination, cleanup, and the exact scope of any retry.

**Acceptance example.** VERIFY succeeds and hands off V. ATTEST then fails delivering one detached signature. Preserve the successful verification for its own claim. Migration remains incomplete. A later run cannot treat the surviving files as its own successful handoff. Exercise [VT-038](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/experiments/git-experiments/verification-completion-proposal.md) through a real consumer, including a lost final response.

### B. Original storage and child-process supervision

[Platform boundary](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/platform-requirements.md#reference-installation-and-observed-configuration), [runtime investigations](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/runtime-capability-requirements.md#outstanding-investigations)

The [committed RCT-011 observation](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-execution-isolation.json) records admission as reject. It identifies partial isolation, incomplete observation of attempts, and unqualified storage and resource bounds. The [RCT-012 correction](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/experiments/git-experiments/subprocess-failures.md#corrective-review-after-publication) also distinguishes a known member reported missing from an independently absent control. Use the corrected expectations.

Select one private guest filesystem and Linux x86-64 toolchain for the first experiment. Document precisely how the operator maintains quiescence from ingestion through the publicly checked assertion. Specify what independently establishes stability, loss of observation, and source/destination separation. Recomputing equal hashes alone cannot establish continuity.

Require effective control and observable results for every applicable probe, including bounded startup, concurrent streams, termination, reaping, and cleanup attempts. Demonstrate rejection on lost observations. DR-038 allows reliance on the host for general capacity. It does not waive probe bounds or representation limits. A particular tracing package or global disk quota is not inherently required.

**Acceptance example.** Repack a synthetic source between approval and execution while preserving the logical objects. Changed physical evidence must prevent migration signing. Separately remove a known object from both Git outputs while retaining it in the independent census. The matching omissions must fail.

### C. Closed policy inputs and provider contracts

[AF-014 and AF-029](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/artifact-formats.md), [RC-009](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/runtime-capability-requirements.md#per-operation-gates-and-storage)

Freeze exact policy document bytes and dependency grammar, external approval roots, accepted identity schemes, validation check membership, feature and diagnostic identifiers, and the evidence dictionary. Include inspection and ordinary access, resource profiles, construction census serialization, subsequent evidence, and time rules. Require unambiguous resolution and reject cycles, substitution, missing dependencies, and conflicting versions. Keep operational authority separate from example data.

Specify one tested provider contract per applicable operation. Cover key identity, principals, purpose, public trust, credential conditions, revocation, status transcripts, and failure outcomes. Establish an approved historical capability matrix before treating a missing verifier as a policy exception. Keep native, authorization, manifest, and attestation purposes separate even when independently authorized to reuse a key.

**Acceptance example.** An operator may acknowledge an established, permitted invalid historical signature. A failed provider invocation cannot be converted into that disposition. Wrong-purpose signing must fail even with the intended public key.

### D. Editable plan revisions and command semantics

[AF-005–006, AF-010–015](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/artifact-formats.md), [RC-011](https://github.com/kytheros-com/git-crypto-migrate/blob/1631edd0a36d1c7a254f3258b45527641ea4750d15f0a1083450975212ad814c/docs/runtime-capability-requirements.md#operation-ownership)

Define how a reviewer changes one decision and obtains a coherent new plan. An edited decision stream changes its commitment and can invalidate cycle diagnostics, coverage statements, and approval. I recommend an explicit PLAN revision path that regenerates derived evidence, shows changed decisions, and requires a fresh independent VALID handoff. VALIDATE should inspect the supplied revision without silently correcting it.

Give independent transformation verification and destination authentication distinct command forms. Map statuses to process exits and machine-readable outcomes, including SOURCE_EMPTY, blocked proposals, operational errors, and incomplete delivery. Document which input identities and authority each command requires.

**Acceptance example.** Add an unrelated valid object after migration with all original refs and HEAD unchanged. Under supported inspection rules, independent exact verification of selected scope can still pass with the original source. Historical-state authentication can pass. Exact-state authentication must fail because the whole logical destination changed. This distinction deserves a CLI regression test.

## 4. First coding assignment

Build a small, deterministic, offline evidence reader and commitment library. Start with AF-002–007, the current version table, and the two binary commitments. Use explicit mock input only. Keep production acceptance and signing inaccessible.

1. Decode strict UTF-8 and reject duplicate decoded names at every depth, prohibited JSON numbers and nulls, malformed Base64, noncanonical U64, wrong domains and unexpected fields. Distinguish editable input from authenticated canonical interchange.
2. Check ordering, record counts, trailing LF, key uniqueness, and every required collection including zero-byte streams. Test a nonempty logical record duplicated with otherwise consistent outer metadata.
3. Independently reconstruct the binary snapshot and logical destination commitment from supplied original frames. Show that the same population gives different commitments under the two domains.
4. Compare against the original and follow-up fixtures without importing the checkers as production code. Preserve historical decoding as test evidence. Refuse semantic-execution v1 for current proposals. Add negative tests for mock policy fallback and stale bindings.
5. Implement the unresolved-by-default decision aggregator as a separate test component. Omit, duplicate, or contradict one mandatory result at a time. Confirm that an interrupted consumer cannot obtain a completed positive result. A synthetic component test must never confer a real VERIFIED claim.

Then add graph construction, semantic scanning, and original-coordinate edits over supplied bytes. In parallel, prioritize the isolation experiment because it has the highest risk of delaying live integration. Before extending to large repositories, demonstrate a small signed migration with a commit, annotated tag, shared blob, explicit unreachable root, and a reviewed substitution. Use qualified synthetic authorities, fresh independent reconstruction, all three detached signatures, and both subsequent authentication modes. Repeat across all admitted pairs before claiming their support.

## 5. Review limits

I found no reason to reopen the accepted semantic-reference rules or structural model to begin this work. This review did not prove the implementation sound, run the Linux VM experiments again, establish provider behavior, verify real signatures, or qualify the platform. The next decision is whether to adopt staged implementation gates and the proposed lifecycle. Neither has been silently added to the normative specification.

