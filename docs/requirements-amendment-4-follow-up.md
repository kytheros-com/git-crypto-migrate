# Amendment 4 follow-up — authenticating a migrated repository

This ledger records the revised owner decisions. The linked current requirements govern. Preserve Amendments 1–4 and their follow-ups wherever compatible. The [grammar investigation at 929f212](amendment-5-grammar-investigation.md) remains advisory. No new grammar, signature exception, recovery facility or provider is admitted.

## Decisions and precedence

| Superseded provision or limitation | Governing decision |
| --- | --- |
| Direct detached signing of authorization, manifest or report bytes under the former AF-008 and Amendment 4 vectors | [AF-032](artifact-formats.md#canonical-signed-commitments), AF-015–016, AF-019 and AF-022 define three derived messages. The approval binds the source snapshot, logical inventory and physical census plus the plan and authorization. Migration binds exact approval evidence, logical destination and manifest. The final statement binds both exact signatures, both independent authorization findings, objective, success, report and logical destination. No signature feeds itself. |
| Amendment 4 report-only fallback under DR-052, AF-031 and PA-04/06 | [DR-053](design-requirements.md#dr-053) and [VR-026](verification-requirements.md#repository-authentication) require a fresh actual destination examination. Retire report authentication as a standalone success. Neither repository result satisfies DR-041. DR-036 independent exact still concerns selected state and requires DR-052. Exact-state authentication covers the entire logical destination. |
| Snapshot alone or later access to upstream evidence as a way to identify the construction population | [Logical destination commitment](mathematical-model.md#logical-destination-commitment) reuses snapshot framing and original roots. V embeds the full typed object inventory and original destination Snapshot. The four files V, a, m, v plus independent verifier trust configuration suffice with the actual repository. The relying party relies on the verifier for the two earlier authority decisions. |
| Persistent delivery, continued isolation through separate designation and any requirement for transactional or crash recovery | [DR-051](design-requirements.md#dr-051), AF-028, RC-011 and the [platform boundary](platform-requirements.md#3-kernel-and-filesystem-capabilities) assume working hardware and OS services. Maintain continuity through the publicly verified assertion. Complete migration by checked protected delivery. No separate designation. Ordinary errors, resource limits, DR-050 and fresh completion checks still apply. |
| Automatic preservation or inferred future availability | Users retain evidence, public material and repositories to meet their objectives. Optional private archival or manual commits follow signing to avoid self-reference. A new commit changes exact state. Review disclosure of identities, paths and diagnostics. Inventory entries give no protection against garbage collection. No automated intervention. |

Initial verification still requires original access, complete physical and logical evidence, authorized correspondence, independent signature evaluation, provenance, all 26 base T criteria plus applicable extensions and actual construction cleanliness. Preserve historical findings and reassessment rules, validation binding, computational independence and externally configurable separation of duties. Public VERIFY finishes before private ATTEST. Failed attestation or delivery leaves a genuine VERIFIED result intact but migration incomplete. Later successful authentication cannot prove prior delivery.

### Versions and compatibility

Advance AF-007 artifact and digest domains together. Authorization 7 → 8 selects the new approval statement. Manifest 8 → 9 adds the approval file digest and logical commitment. Verification report and transformation-verification 9 → 10 add VerifiedState and revised obligations. Remediation report 5 → 6 cites the revised graph. Runtime capability report 2 → 3 distinguishes VERIFY modes. Requalify affected profiles and dependencies. Reject old joins, relabeled signatures and cached qualifications. Plan and validation-report remain 7, collections retain their versions and snapshot remains v2. Logical destination and the three derived messages start at v1. AF-008 namespaces, OpenSSH SSHSIG P-384 parameters and native Git signing remain unchanged. Earlier examples remain historical for their versions. Reapply compatible earlier controls against the current graph.

## Specification vectors

VT-056 uses [these files](authentication-vectors/digests.json). All cryptographic approvals, trust decisions, qualification, execution, isolation and delivery premises are **simulated**. The mock files are invalid SSHSIG and must fail a real profile. These are specification oracles only.

### Reproduction

1. For construction use two isolated bare SHA-1 stores with exactly the ASCII paths and Base64-decoded bytes in [files.json](authentication-vectors/files.json) and their parent directories. Inflate each loose file completely. Check canonical type, size, NUL, payload and SHA-1 against its path. The direct release tag names tree T with bytes ASCII `100644 x`, NUL and the raw ID of blob X (ASCII X plus LF). Empty blob U is the sole explicit root and unreachable from the tag. HEAD is unselected and symbolic to unborn main. The mapping preserves all three objects and the tag. No native signature targets exist.
2. Independently enumerate, check all dispositions and recompute AF-007 artifact and collection digests from exact files including empty streams. The index gives those digests and raw SHA-512 for other files except itself. For mock external policies hash each individual JCS object in [policies.json](authentication-vectors/policies.json). Unlisted mock policy leaves with ID I and version 1 use JCS of `{"dependencies":[],"id":I,"version":"1"}` with I replaced by its JSON string. Resolve all twelve validation checks. Construction census has one item with ID `store` and exact store.json bytes under AF-028.
3. Sort objects by raw ID and reconstruct both model streams. Expect snapshot hex beginning `38ee4f47e4ea4971` and logical digest beginning `9c5ae0c62e7cf714`. Compare **all** bytes against [V](authentication-vectors/verification-report.json). Independently derive each AF-032 message in dependency order and compare to the corresponding *-message.json without LF. Mock signature bytes are ASCII `MOCK ` followed by `sha512:` and lowercase SHA-512 hex of that message without a trailing LF. Hash the whole resulting file for each signature binding. Message files and index are test answers only. Stipulate independent role grants for the shared approval and manifest key and a distinct locally trusted attester. Key identity and wire checks are separate simulated predicates.
4. For both authentication baselines expose only the actual destination represented by files.json, V, [a](authentication-vectors/approve.mock), [m](authentication-vectors/migrate.mock), [v](authentication-vectors/attest.mock) and the mock verifier trust decision. Deny all upstream lookups. Reconstruct only the final signed message. Derive object bytes from the store. Use V for historical roots, original refs and HEAD. Independently enumerate current state for exact comparison.

### Matched controls

Reset to the named passing baseline before each variation. For H and E, pass means HISTORICAL_STATE_AUTHENTICATED and EXACT_STATE_AUTHENTICATED respectively. Fail means AUTHENTICATION_FAILED for the stated established cause. Use a safe complete observation except where expressly varied.

| Baseline and single variation | Required result and discriminator |
| --- | --- |
| I — full independent construction as supplied | VERIFIED with 24 PASS and only VR-013-01 (single hop) and VR-016-01 (no applicable features) inapplicable. Publicly check v and deliver all four files successfully. Migration completes. |
| I — remove source, skip physical census, truncate result domain, or add an unexplained destination object | Each independently prevents VERIFIED and signer invocation. Missing proof cannot establish cleanliness or full coverage. |
| I — remove manifest role grant while retaining approval grant | Reject migration authority even on the shared key. Restore both grants to pass. |
| I — exhaust memory during inventory or fail final verification handoff | No positive attestation. Deliver OPERATIONAL_ERROR if possible. No consumable result on lost handoff. |
| I — signer refuses, v fails public verification, or delivery reports short write, flush or close failure | Each prevents completion. Retain completed independent result. Never infer success from leftover bytes. |
| H — default, E — explicit exact, unchanged store | Both pass without any approver or migrator trust material. A required upstream lookup fails this control. |
| H/E — recompress X at another level or repack all three objects including U into a supported validated pack | Both pass after fresh physical checks. Equal frame content and population. |
| H/E — add a loose blob with payload ASCII Y only | H passes. E fails population equality even without a new ref. |
| H/E — independently point release at X, delete release, add a direct tag pointing at T, or retarget HEAD to unborn other | H passes with original refs as history. E fails the corresponding current ref or HEAD comparison. |
| H/E — develop main with a valid root commit over T and then another valid commit, retaining all originals | H passes with no claim for either new commit or tip. E fails on additions and changed branch state. |
| H/E — after delivery commit V as a blob in a new tree and valid root commit on a new branch | H passes while originals survive. E fails on extra objects and ref. No signed inputs change. |
| H/E — remove X or separately remove U with complete absence proof | Both fail on the missing required member, including U even with every ref intact. |
| H/E — replace X under its old path with compressed frame for blob Y | Both fail native identity and original content. A read error alone is operational failure. |
| H/E — append LF to a or separately m, or substitute a different valid signature file for either | Both fail exact file binding regardless of signer identity. |
| H/E — replace V with another canonical report changing destination identity while holding v fixed, or replace v alone | Both fail signed message verification. Even a correctly signed unsuccessful or nonconstruction statement is ineligible. |
| H/E — substitute an intact empty destination of the same format, or supply a different complete bundle against a pinned report ID | Both fail on missing population or expected identity respectively. |
| H/E — withdraw verifier trust with unchanged evidence | Both fail independent trust. Earlier role grants cannot repair it. |
| H/E — destination unavailable, omit any one file, or offer recorded digests in place of retrieval | INDETERMINATE for absent evidence. No report-only or cached success. Unsupported safe interpretation likewise withholds the claim. |
| H/E — exhaust storage during sorting or lose delivery of current result | OPERATIONAL_ERROR if deliverable, otherwise no result. Never reuse earlier success or fall back from E to H. |

## Remaining obligations and limits

Qualify independent parsers and streaming bounds, source and current storage readers, complete ref discovery, supported repacks, identical and conflicting copies, SHA-1 and SHA-256 pairs, native codecs, real SSHSIG and role checks, isolation, protected delivery and fault injection for ordinary errors. Exercise AF-025 v3 for each operation and all three VERIFY modes. Repeat VT-056 with real qualified components before relying on those properties. Existing open implementation and qualification work remains.

No material unresolved contradiction identified. Authentication establishes logical content for the signed identity. A logically identical copy can satisfy the same claim. Without an independently expected identity a complete valid bundle and matching repository for a different migration identify that other migration. Report the authenticated identity explicitly. No path lineage or extra trust service is assumed.
