# Amendment 6 — Semantic Git references

This ledger applies over the corrected Amendment 5 baseline `b31ed2565cff6bff89bab70612b51f3bccd66c8912f63c86a14bd19d6c7fe6a2`. The current clauses linked below govern. Earlier reports, examples and signed generations keep their original meanings. Supersede only the affected semantic rules, bindings and current test expectations. No change to admission, historical cryptography, production signing, provenance, delivery or the DR-051 and DR-053 assurance limits.

## Decision ledger

| Decision and supersession | Current requirements | Independent check |
| --- | --- | --- |
| Replace open recognition choices with maximal runs, whole-expression boundaries, qualifier priority, authenticated minimum and original disjoint regions. Keep subject, separator and splice gates. | [DR-010–011](design-requirements.md#dr-010), [OC-025](git-object-codecs.md#semantic-reference-regions), AF-010–013 | VR-006–007, VT-061–062 |
| Classify every scoped blob once. Replace semantic path and stored context requirements with object coordinates and derived presentation. Separate positively recognized external content. | DR-012, DR-024, DR-029, DR-050, [AF-009–014 and AF-017](artifact-formats.md#recognition-and-transformation-decisions), AF-021 | VR-008, VR-015, VT-063 |
| Retain exactly nonempty scope intersections. Review every repository ambiguity and bare short decimal. Authorize independent final actions. Replace whole expressions using actual mapped IDs, including equal bytes. | DR-011, DR-039–040, OC-011, OC-025, AF-011–017 | VR-007, VR-017–018, VT-002, VT-064 |
| Preserve every native edge and translation support. Recheck all cyclic components and revised decisions. | DR-013, [model](mathematical-model.md#semantic-graphs-and-construction-dependencies), AF-009, AF-013–014 | VR-009, VT-065 |
| Rebind complete evidence and capability profiles, including empty streams and optional citations. | AF-007, AF-014–022, AF-024–025, AF-032, [RC-011](runtime-capability-requirements.md), [platform](platform-requirements.md) | [VR-025 and VT-056, VT-061–065](verification-requirements.md) |

### Version impact

All numbers below are previous → current under AF-007. Advance the corresponding digest domains together with schema versions.

| Subject | Version | Reason |
| --- | --- | --- |
| recognition, transformation-decision, applied-substitution | 1 → 2 | Qualification, original ranges, exact decision domain and complete substitutions |
| diagnostic, remediation-finding | 4 → 5 | Object-only joins, cycle and external evidence where applicable |
| plan, validation-report | 8 → 9 | Policies, decisions, coverage and independent validation |
| authorization | 9 → 10 | Exact new plan reference |
| manifest | 10 → 11 | Plan, approval, collections and scan coverage |
| verification-report, transformation-verification | 11 → 12 | New mandatory semantics within existing criteria and exact input references |
| remediation-report | 7 → 8 | Current findings, coverage and input bindings |
| runtime-capability-report | 4 → 5 | Revised stage obligations and current profile qualification |

Under `git-crypto-migrate/` introduce immutable semantic-reference, lfs-pointer and semantic-execution v1. Bind through AF-010 and the dependent validation, authorization, construction and verification chain. Requalify changed policies under fresh identifiers. Keep scoped object admission separate. Snapshot v2, logical-destination v1, inventory, mappings, historical-signature and AF-032 message purposes and namespaces retain their versions. Recompute the actual messages and bindings whenever inputs change. Reject old generations even with fresh outer digests. Never relabel earlier approvals. Runtime observations remain stage evidence.

## Operator choices and limits

Use the [review guidance](../README.md#reviewing-semantic-references) before approving the exact plan. Raising the threshold discards shorter evidence. A unique prefix can still be accidental. Review the original line, candidate dispositions and cycle reports. Preserve an occurrence if translation would misrepresent its use. Revising scope can turn a silent occurrence into a retained one. Rebuild the complete plan and obtain new approval. Neither approval nor a DAG proves authorial intent. In a finite DAG, repeatedly construct a vertex with no remaining prerequisites. Each translated target is then available even when its ID happens to stay unchanged. Removing an edge on predicted equality would invalidate that argument.

**Owner review.** The [LFS profile](git-object-codecs.md#git-lfs-pointer-subset) selects the current three-line subset of the [official specification](https://github.com/git-lfs/git-lfs/blob/main/docs/spec.md#the-pointer). Legacy URLs and extensions can describe real LFS data but get ordinary scanning here. Only the recognized content expression is reserved. A long decimal size can independently produce a diagnostic. A syntactically identical example blob also qualifies. No fetch or attribute lookup resolves intent. Broadening the subset or reserving the entire pointer would change recognition. Similarly, in `sha-1:a12b34c` or `sha1: a12b34c`, a bare translation can leave a stale prefix across formats. In `xsha1:a12b34c` the exact qualifier fails its left boundary and consumes the run. No heuristic suppression. Review these tradeoffs before freezing the profile.

Archive the original repository, artifacts, signatures and relevant public verification material. Original bytes are needed for contextual review, rescanning and source-dependent remediation. Source-independent authentication cannot reproduce those checks or establish transformation correctness.

## Current artifact graph

Run `python3 -B docs/amendment-6-vectors/check.py` from the checkout with Python 3.10 or later. The offline checker uses only the standard library. It reads the AF-007 table, reserializes the finite ASCII fixtures, reconstructs expected commitments and compares exact files. [digests.json](amendment-6-vectors/digests.json) indexes the flat data files with domain-bound artifact and collection hashes and raw SHA-512 otherwise. Exclude the index and checker. Use JCS without final LF for JSON and one LF per JSONL record. Empty collections are zero bytes.

For VT-056 rebase the [earlier mutation controls](requirements-amendment-4-follow-up.md#specification-vectors) on this SHA-1 same-format graph. Decode [files.json](amendment-6-vectors/files.json) for exact repository files. The unborn HEAD names main. The direct release tag selects a tree with one regular entry x pointing to a blob containing ASCII `e69de29` followed by LF. This is the actual prefix of the empty blob, independently selected as a pathless root. Use Git framing and raw target bytes. The three realizable objects map identically. Both blobs qualify, eight bytes scanned, one retained content occurrence, one diagnostic each in plan and manifest, one finding and zero decisions, substitutions or historical signatures. Compare physical evidence and the supplemental store census separately. The snapshot and logical commitments use different domains.

Use [policies.json](amendment-6-vectors/policies.json) for mock policy preimages. Unlisted leaves use JCS `{"dependencies":[],"id":I,"version":V}` with the referenced strings. Hash each raw preimage. Rebuild plan, validation and authorization, then the AF-032 approval message. Each mock is ASCII `MOCK ` followed by the raw message's lowercase `sha512:` digest string without LF. Bind the mock bytes by raw SHA-512. Repeat through manifest and migration message, then report and attestation message. Check all 12 validation results and all 26 base T results, with only VR-013-01 and VR-016-01 inapplicable. No real keys, signature verification or runtime probes are represented.

Change a policy dependency without updating its reference, exchange the empty decision and substitution digests, change a mock byte or omit a criterion. Require rejection at the affected join, domain, signature binding or result set respectively. For semantic controls recompute outer bindings first or compare decoded evidence independently so stale checksums cannot stand in for the intended failures.

## Specification vectors

[Semantic index](amendment-6-vectors/semantic/index.json) gives AF-007 collection references and raw SHA-512 for auxiliary JSON. Auxiliary case indices and numbers are test notation only. These fixtures use synthetic bytes, inventories and graphs. They make no claim that chosen IDs are hashes of realizable Git objects.

* **VT-061, VT-063.** [Lexical cases](amendment-6-vectors/semantic/lexical.json) use Base64 original bytes, half-open protected cuts and expected expressions before resolution. Invalid thresholds fail configuration. Excluded blobs remain accounted for. An initial BOM leaves the first following byte at offset 3. For the SHA-256 pointer equality control assume the exact H in scope. Expect an external diagnostic and zero Git records for H. In ordinary qualified prose with that inventory retain the occurrence. Repeat across every chunk split with identical results.
* **VT-062, VT-064.** [Format pairs](amendment-6-vectors/semantic/pairs.json) supply sorted inventory, scope, assumed verified mapping and expected edited bytes before provenance and signature operations. Split each original message on literal ` / ` for the independent oracle. Number expressions from zero. In SHA-1 input expression 0 occupies [0,7), expression 1 [10,22) with digits [15,22), and expression 2 starts at 25 regardless of prior output growth. For SHA-256 the second expression ends at 24 and digits start at 17. Reconstruct by reverse splicing as a cross-check on forward emission.
* Only 3 (bare short decimal), 6 (mixed ambiguity) and 7 (two in scope) start unresolved. Qualified decimal 4 and full decimal 5 follow ordinary defaults. Select the last sorted in-scope candidate for translations. Preserve 2 and 9. The equal spellings at 0 and 2 have different actions, as do 8 and 9. In equal-width fixtures 8 translates identically and still requires a substitution. At 10 only excluded matches exist and at 11 none exist. Expect ten recognitions, ten decisions and eight substitutions per pair. Compare each exact JSONL stream.
* **VT-065.** [Graphs](amendment-6-vectors/semantic/graphs.json) use vertices A, B, C in timestamp array order. AB means A requires B. AB1 is one supporting occurrence, independent of AB2. Each sorted string in cycles is one complete cyclic component. Report every internal native edge and every internal support. In two-components report AB with BA1 and BA2, and separately CC3. In the separate two-vertex revision sequence, removing BA1 alone leaves the AB cycle. Removing both leaves native AB. Coincident supports never delete native AB. The identity case treats AB1 as byte-identical. Equal and inverted times both permit C, B, A for AB and BC.

### Additional rejection and coverage controls

Apply one change at a time. The checker compares independently derived streams and exercises fifteen mutations per pair including missing and repeated keys, changed ranges, qualifier, sets, action, target and output. Also require the following implementation controls.

| Controlled input | Expected result |
| --- | --- |
| Use expression 1 digit range as replacement, include expression 0, overflow U64, change qualifier case or shift digits into excluded bytes | Reject range, containment, spelling or key mismatch before emission |
| Omit the excluded candidate at 6, add it to scope, target it, leave 3 unresolved or insert a record or action at 10 | Reject incomplete sets, scope, selection, unresolved action or excess domain respectively |
| Drop the equal substitution at 8, add one at 9, emit bare digits at 1 or move a later edit by prior growth | Reject substitution domain, representation or original-coordinate reconstruction even if final bytes look plausible |
| Reference the same blob from two trees and an explicit root, then remove tree associations retaining the root | One classification, one scan and the same object-only findings in both runs. Recompute structural evidence |
| Interrupt a valid blob just before final NUL, fail a read inside a UTF-8 character or exhaust budget before candidate enumeration finishes | No complete classification for incomplete bytes. No complete scan or positive validation on any interruption. Complete NUL-bearing input counts as excluded |
| Hide CC3, omit BA2, remove coincident native AB or reuse approval after preservation | Reject incomplete component or support evidence, native graph mismatch or stale plan. Independently revalidate the entire revised graph |

## Remaining qualification

These are specification checks. Implement and independently qualify region extraction, streaming classification, inventory equality, proposal and review UI, bounds and interruption behavior, full graph and support reconstruction, object emission and retrieval, policy and signer integration and verification over all admitted pairs. Exercise positive and intended-failure cases under actual platform and resource profiles. Keep proposal behavior and presentation under execution evidence. The transformation proof retains complete instance coverage and authenticates final choices without certifying human attention. No production implementation or remediation tooling is supplied.
