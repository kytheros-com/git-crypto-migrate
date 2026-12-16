# Second requirements reconciliation amendment

This ledger records the approved cryptographic decisions following [Amendment 1](requirements-amendment-1.md) and the [historical review](requirements-reconciliation-review.md). The linked specifications govern. The [generation follow-up](#generation-follow-up) updates the original version decisions and role checks. No experiment, implementation, signature or provider qualification is asserted. All Amendment 1 scope, isolation, physical inspection, destination cleanliness and completion obligations remain in force.

## Amendments ledger

| Normative provisions | Superseded provision and replacement |
| --- | --- |
| [Design](design-requirements.md) DR-014, DR-017–018 | RR-04. Define contemporary baseline acceptance and required disclosures without retroactive authentication. Separate historical assessments, add X.509/CMS and distinguish both SSH hashes. |
| DR-020 | RR-08. Limit manifest evidence to prior and construction inputs. Later verification cannot be a prerequisite. |
| New DR-044–046 | Delegate primitive operations, retain independent interpretation, require affirmative new signature checks, permit controlled historical exceptions and define operator retention and later evidence limits. Replace the open signature work item with qualification against these rules. |
| [Model](mathematical-model.md#signature-predicates) signature predicates and acceptance proposition item 1 | Replace the possible reading that all source signatures must be authentic with total observation coverage, exact invalid acknowledgment domain and separate mandatory new signature predicates at every hop. |
| [Codecs](git-object-codecs.md#historical-and-new-signatures) OC-012–014, OCV-013 | Replace X.509 exclusion and the misplaced OC-018 signature dependency. Require four marker pairs, independent physical and message boundaries, rejection of ambiguous layouts and exact new hashes. OC-018 remains a ref requirement. |
| [Artifacts](artifact-formats.md) AF-003, AF-007–008 | Restrict KeyIdentifier to new operations. Correct hash roles, freeze namespace use, update schema and digest dispatch. |
| AF-010, AF-014–016 | Bind the entire crypto set and operator actions in the plan. Validate exact evidence, permissions and warnings before approval and execution. Repeat bindings in the manifest directly or through its exact plan reference. |
| AF-018, new AF-029–030 | RR-04–05. Replace the combined historical enum and restricted key with occurrence records, evidence commitments, extensible descriptions, separate assessments, complete immutable roles and precise invalid-signature actions. |
| AF-019, AF-028 | Separate original observations from subsequent reassessment. Bind evidence once by authoritative role. Preserve mandatory coverage, failure precedence and invocation-specific completion. |
| AF-022, AF-024 | RR-08–09. Replace partial dependency diagram with producer and consumer rules, typed acyclic closure and evidence ownership. Update A/B and add [graph, occurrence, action, reassessment and mutation vectors](signature-vectors.md). |
| [Platform §4](platform-requirements.md#4-stage-specific-direct-cryptographic-dependencies), [runtime](runtime-capability-requirements.md) RC-005, RC-009, RCT-013–014, new RCT-016 | Replace tentative provider choices with stage-specific contracts. Distinguish absence of algorithm capability from local failure. Expand qualification and outstanding investigations. |
| [Verification](verification-requirements.md) VR-011-01 through VR-011-03 and boundary text, VR-012-01, VR-019-01 | Independently reproduce historical classifications and disposition, verify new signatures, check dependency closure, profiles and authority. Keep all 26 T criteria including construction applicability. |
| VT-007, VT-028, VT-033, new VT-042–044 | Replace obsolete outcomes and signature cross-reference. Test historical permissions, warning and action coverage, provider isolation and failure, evidence changes, cross-version rejection, exact bytes and invalid new signatures. |

Artifact, codec, runtime and verification crosswalks include the new dependencies. No stable requirement was retired. AF-021 citations follow AF-007 dispatch. The historical review has a status pointer only.

## Version decisions before the generation follow-up

| Schema or profile | Change and reason |
| --- | --- |
| historical-signature | v1 → v2. Incompatible observation structure and meaning. |
| plan | v4 → v5. New mandatory crypto and acknowledgment arrays and collection generation. |
| validation-report and authorization | v4 → v5. Explicitly pin plan v5 and its new mandatory validation and approval semantics in the existing generation-specific chain. |
| manifest | v4 → v5. Changed historical, plan, approval and optional validation bindings, explicit crypto agreement and baseline attestation meaning. |
| verification-report and transformation-verification | v5 → v6. New reassessment field, input roles, coverage and changed predicate semantics. |
| historical-signature-span, historical-signed-payload and invalid-ack | New v1 SHA-512 domains only. No new standalone archive, signature namespace or partial-plan kind. |

Schema and artifact or collection digest domains advance together. Earlier approvals and results retain historical meanings and cannot be upgraded. The unchanged remediation-report v4 uses generic versioned identifiers, with manifest v5 and report v6 citations in the original amendment, superseded below. Keep snapshot v2, both inventory v1 encodings, diagnostic and remediation-finding v3, runtime report v1, other collections, provenance and SSHSIG namespace versions. Scoped-codec and scoped-conformance v1 were reserved pending qualification. Keep those reservations and bind the additional layout and algorithm contracts separately under AF-029. Require distinct immutable provider capability profiles for changed probes. Never substitute new content for any previously frozen version.

## Provider inventory and evidence boundary

| Linux provider | Applicable work | Required qualification |
| --- | --- | --- |
| OpenSSH ssh-keygen | Historical SSH verification, all new signing and public verification, optional report attestation | RCT-013. Exact SSHSIG message, prehash and ECDSA hash, namespace, key blob, principal, revocation and role checks. |
| GnuPG gpg | Historical OpenPGP verification | RCT-014. Packet structure, detached binary semantics, fingerprint and subkey correlation, unavailable key, expiry, revocation and failure status. |
| GnuPG gpgsm | Historical X.509/CMS verification | RCT-016. Signed attributes, detached content, signer certificate, chain ambiguity, trust, revocation and offline behavior. |

Require the qualified executable, libraries, helpers, configuration, local public material and isolation controls only where applicable. Historical verification does not require signing access. The original repository remains the operator's source for future byte reinspection. No signature archive is introduced.

## Open decisions and qualification

- Freeze the AF-029 dictionary and the approved historical algorithm and parameter matrix. Resolve legacy OpenPGP versions and fingerprint encodings, SSH certificate and principal variants, CMS issuer and serial versus subject key identifiers, canonical parameter encodings, composite ordering and standardized extension locators. Description alone grants no support.
- Select external anchors, permitted adverse combinations, evidence sufficiency and freshness, trusted time sources, credential path and revocation rules, operator acknowledgment authority and current reliance policy. These choices cannot waive any mandatory new signature, required observation or Amendment 1 gate.
- Qualify each version's exact native commit and tag bytes in both object formats. Test continuation spaces, final LF, trailing data, dual layouts, marker-like message text and whether either PGP armor label actually carries an admitted detached signature. Compare independent byte oracles to qualified Git behavior.
- Establish bounded status and exit contracts for each provider, including negative results, unsupported mechanisms, ambiguous key sets, simultaneous credential conditions, missing or conflicting evidence and effects of local configuration. Verify no implicit network or unauthorized helper access. Test every approved migration pair and interruption through AF-028 handoff. Documentation is a starting point for these future tests.

## Contradictions and limits

A single SSH fingerprint type could not accurately represent historical mechanisms. An issuer hint may exist when no key can be found. A revoked credential can accompany mathematically valid bytes. The old combined outcome lost both distinctions. An armor prefix also cannot settle detached semantics. The split AF-018 evidence and OC-012 gates address these cases.

A blanket authenticity reading of the previous mathematical proposition contradicted permitted invalid history. The new predicates authenticate the migration assertions and require accurate handling of historical defects. A trust-oriented provider failure can conceal the mathematical result. Where a required distinction cannot be established, qualification remains blocked.

The previous manifest verification wording risked a digest cycle. AF-022 separates construction checks from subsequent independent evaluation and keeps the optional attestation downstream. AF-028 resolves previously ambiguous detached and supplemental ownership. A later public key can change a present assessment without proving that the key was available at approval. No other initial-release feature decision changes.

## Generation follow-up

The previous AF-016 key could describe either a native signer or a manifest signer, leaving a distinct-key migration ambiguous and a signature-free native scope prone to a false assertion. The following corrections supersede that interpretation. They add no signing mechanism.

| Provisions | Decision |
| --- | --- |
| DR-002, DR-017, DR-020, DR-033–034, DR-044, new DR-047 | Separate purpose, mechanism, container, key selection, provider capability, exact message, encoding, placement and independent acceptance. Require one actual native key per migration when applicable. Keep the four signing authorities independently evaluated. |
| AF-003, AF-008, AF-015–016, AF-022, AF-029 | Two closed manifest fields authenticate the common native key or explicit NONE and the manifest key. Bind key selection per role through existing policy references. Recover approval and optional attestation identities separately. No implicit reuse or fallback. |
| Model signature predicates, OC-014, platform §4, RC-009 and RCT-013 | The utility controls serialization. Derive the native domain and check every actual key and purpose. The only initial generator remains qualified ssh-keygen using the exact AF-008 SSHSIG profile. |
| VR-011-01, VR-012-01, VR-019-01, AF-024 and new VT-045 | Check distinct keys, permitted reuse, context-specific selection, substitutions, no native signing, future-profile rejection and failure paths against the [role vectors](signature-vectors.md#generation-roles). Crosswalks updated. |

AF-007 advances manifest schema and digest domain from v5 to v6 for the incompatible fields. AF-019 advances verification-report and transformation-verification from v6 to v7 for changed mandatory predicates and manifest generation, retaining all criterion IDs. AF-021 remediation-report v4 now cites manifest v6 and optional report v7 by versioned identifier. The empty graph and digest index reflect those bindings. Plan, validation-report and authorization remain v5 because their fields and binding structure already support independent policy selection. Existing immutable policies must actually establish these rules or be replaced under new identities with fresh approval. No changes to collections, snapshot, historical mechanisms or SSHSIG namespaces.

Qualification still requires provider-specific proof of key selection and returned key identity, exact bytes and authenticated purpose separation, including no fallback after failure. Observe absence of native signing separately from checking the resulting empty domain. Future gpg and gpgsm generation would need new profiles, closed schemas and independently qualified primary/subkey or certificate/public-key bindings. No such capability is approved or demonstrated.
