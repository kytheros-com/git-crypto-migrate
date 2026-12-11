# Artifact formats

## Scope and normative references

SHALL denotes a requirement, SHOULD a recommendation, and MAY a permission. AF identifiers are stable. The [design requirements](design-requirements.md), [mathematical model](mathematical-model.md), and [verification requirements](verification-requirements.md) govern migration and acceptance. This document defines v1 interchange and bindings.

- Structured JSON and canonical bytes follow [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) and [RFC 8785 JCS](https://www.rfc-editor.org/rfc/rfc8785).
- Schema constraints use [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12).
- Byte strings and asserted timestamps use the profiles below of [RFC 4648](https://www.rfc-editor.org/rfc/rfc4648) and [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339).
- Detached signatures follow [OpenSSH SSHSIG](https://github.com/openssh/openssh-portable/blob/master/PROTOCOL.sshsig) under the applicable signature profile.

## Namespaces and schema notation

**AF-001.** Common logical types belong to the project namespace, conceptually `git_crypto_migrate.types` in the proposed Python package `git_crypto_migrate`. These are application types with no registration or OID semantics. In the registry below, expand each purpose to the literal `git-crypto-migrate/<purpose>/v1`. The expanded string identifies an artifact or collection schema where designated. Schema identifiers select locally supported schemas and SHALL cause no retrieval. Hash domains and SSHSIG namespaces have separate roles even when their text coincides. Git object formats and OpenSSH algorithm names use their respective external vocabularies.

**AF-002.** The field tables and object declarations below specify logical types and their JSON projection. Each declared object corresponds to a schema with `type: object`, the listed `properties`, all unmarked fields in `required`, and `additionalProperties: false`. A question mark marks an optional property, omitted when absent or unavailable as specified. JSON null is prohibited. A literal denotes `const`, alternatives denote `enum`, and `[T]` denotes an array with `items` of type T, allowing zero elements unless constrained. All arrays represent ordered lists or sets serialized in the declared order. The default set order is lexicographic unsigned UTF-8 for text, raw unsigned bytes for ByteString, algorithm name then raw bytes for ObjectIdentifier, and componentwise for tuples. Numeric components compare numerically. Array keys compare lexicographically with a proper prefix first. Set keys SHALL be unique. Siblings that describe the same entity across artifacts SHALL agree by logical value. Text is a Unicode scalar string and is nonempty unless specified otherwise. Text comparisons are case-sensitive and use no normalization. JSON Boolean represents Boolean. JSON numbers are prohibited in v1. Standalone schema files are deferred.

## Common types and canonical primitives

**AF-003.** The following encodings apply wherever the logical type occurs. Compare and validate the complete decoded value.

| Logical type | JSON representation and constraints |
| --- | --- |
| ObjectFormat | `sha1` or `sha256`. |
| ObjectIdentifier (OID) | `sha1:` followed by 40 lowercase hex digits or `sha256:` followed by 64. The logical space is the disjoint union of the two full-width Git ID spaces. Format is explicit and SHALL match its context. |
| ObjectType | `blob`, `tree`, `commit`, `tag`. |
| Digest | `sha512:` followed by 128 lowercase hex digits or `sha256:` followed by 64 where specified. A digest and an OID have distinct types and meanings even with identical serialized values. Algorithm SHALL be checked explicitly. |
| ByteString (Bytes) | Standard RFC 4648 Base64, empty string for zero bytes. Only the standard alphabet and correctly placed required padding are admitted. Decode strictly and require equality with standard padded re-encoding to check pad bits, length, padding and alphabet. Whitespace and alternative alphabets are prohibited. |
| U64 | Canonical decimal string matching the pattern below and bounded by `18446744073709551615`. No sign, leading zero, fraction, exponent, or whitespace. The string representation preserves precision through binary64 JSON tooling. |
| Timestamp | Exactly `YYYY-MM-DDTHH:MM:SSZ` in ASCII, proleptic Gregorian years 0001–9999 inclusive, valid month and day including Gregorian leap-year rules, hour 00–23 and minute and second 00–59. Reject leap seconds, offsets including unknown local offset, lowercase separators, fractional seconds, year 0000, and end-of-day 24:00:00. An asserted time conveys no independent proof of historical time. |
| RepositoryIdentifier | Object with `scheme: Text, value: Text`, interpreted under an explicitly supported naming scheme. A URL or locator alone confers no cryptographic repository identity. |
| AuthorityIdentifier | Object with `scheme: Text, value: Text`, interpreted under an explicitly supported naming scheme. The declaration confers no authority. |
| ArtifactIdentifier | Object with `kind: expanded artifact kind, schema_version: "1", digest: SHA-512 Digest`. Kind and version SHALL match the identified object. |
| KeyIdentifier | Object with `scheme: "openssh-public-key-blob", key_algorithm: "ecdsa-sha2-nistp384", fingerprint: SHA-256 Digest` for the initial new signature profile. Hash the SSH wire-format public key blob, excluding textual key decoration. Verify the declared scheme and public-key algorithm against the actual decoded key, recompute its fingerprint and check authorization for the operation under external policy. The public-key algorithm, signature algorithm, SSHSIG internal hash algorithm and fingerprint algorithm are distinct fields or profile choices. Other historical fingerprint schemes require a signature profile. |
| ByteRange | Object with `offset: U64, length: U64`, measured in bytes from zero. |
| FieldSelector | Version-1 enum `content` or `message`, subject to object-type constraints below. |
| OccurrenceIdentifier | Object with `source: OID, field: FieldSelector, range: ByteRange`. Key is the tuple (source, field, offset, length). |
| Tool | Object with `name: Text, version: Text`. |
| PolicyRef | Object with `id: Text, version: Text, digest: SHA-512 Digest`. The applicable policy specification SHALL define its committed bytes. Resolve against explicit policy inputs, checking all three fields. |
| ProfileRef | Object with `id: Text, version: Text`. Selects a supported immutable profile of that version. |
| CollectionReference | Object with `kind: expanded collection kind, schema_version: "1", count: U64, digest: SHA-512 Digest, locator: Locator`. |

The U64 pattern is `^(0|[1-9][0-9]*)$`. Patterns denote whole-value matches, including at line endings. ByteString fields SHALL preserve raw Git bytes regardless of character encoding. Human-readable displays, including replacement characters and Unicode normalization, SHALL have no effect on authoritative byte values.

## General artifact encoding and validation

**AF-004.** Each structured artifact is a JSON object with required `kind` (expanded artifact schema identifier) and `schema_version` (string literal `"1"`). These properties are implicit in every artifact schema below. Reject unsupported kind/version pairs, invalid UTF-8, BOM, invalid JSON, duplicate decoded names at any depth, and lone surrogates before relying on schema or canonicalization. Valid escaped surrogate pairs decode to scalar values. Reject unknown properties, missing required fields, invalid enums and noncanonical primitives even in editable input. For example, an OID schema uses `type: string` and an anchored alternation `^(sha1:[0-9a-f]{40}|sha256:[0-9a-f]{64})$` together with complete-match validation. A decision schema uses disjoint `oneOf` closed branches, requiring `target` exclusively on the `TRANSLATE` branch. Range bounds, canonical Base64 pad bits, ordering, and all cross-record conditions SHALL receive explicit checks.

**AF-005.** Canonical artifact bytes are exactly JCS in UTF-8, without BOM or trailing LF. Authenticated and archived interchange artifacts SHALL match these bytes exactly, including the approved plan copy presented as canonical evidence. An explicitly editable plan input MAY be parsed, schema-checked and canonicalized before approval, or supplied at execution under the same editable-input rules if its resulting canonical bytes match the exact approved identity. Presentation-only changes then preserve identity. Execution SHALL use the validated logical revision represented by those canonical bytes. Authentication, schema validation, semantic validity and authorization are separate checks. Reject incorrect digests or counts, missing mandatory collections, and inconsistent bindings for any claim that requires them.

## External record collections

**AF-006.** Every designated collection field is a single CollectionReference of the indicated kind, with no inline alternative. Inline arrays elsewhere are the sole representation of those fields. Each record is a schema-valid JSON object serialized as JCS UTF-8 without BOM followed by exactly one LF byte (hex `0a`), including the final record. Empty collections have zero bytes. Reject CRLF, blank lines, missing final LF, noncanonical records, out-of-order records, duplicate logical keys, count mismatches and digest mismatches. The record tables define ascending key order. Within a single format, OIDs compare by raw ID bytes. Repeated nonkey values are allowed unless forbidden by a semantic invariant. Readers SHOULD support streaming commitment and ordering checks. Completeness, non-key uniqueness and cross-record checks still apply.

A Locator is a case-sensitive, single relative filename in an explicitly supplied local collection directory. Each name SHALL consist of 1–128 ASCII characters, start with an ASCII letter or digit, and continue with letters, digits, period, underscore or hyphen. Trailing periods and platform-reserved names SHALL be rejected. Resolve literally, without URL decoding, case folding, shell expansion, or network access. Require exact unambiguous directory entry identity on the host, reject symlinks, reparse points, nonregular files and escapes, and read through a confined, race-safe handle. If the platform cannot enforce these conditions, reject retrieval. Locator text is bound as part of the parent JSON. It is a retrieval hint. Collection identity is the kind, version and verified digest, with count independently checked. An operator MAY supply the same verified bytes from another trusted local location without editing the parent.

## Commitments and signatures

**AF-007.** For ASCII domain D, define `frame(b) = u64be(len(b)) || b`, where length counts bytes and is limited to U64. For a structured artifact use `SHA-512(frame(D) || JCS_UTF8(artifact))` over the entire object. For a collection use `SHA-512(frame(D) || collection_bytes)` over the entire LF-terminated stream, without a count prefix or per-record binary length. Store the result as a SHA-512 Digest. The [binary snapshot commitment](mathematical-model.md#source-snapshot-commitment) remains unchanged and applies to both repositories. The digest binds canonical content. Physical storage paths outside the content and editable presentation formatting have no effect.

| Purpose suffix (expand as in AF-001) | Schema role | SHA-512 domain | SSHSIG namespace |
| --- | --- | --- | --- |
| snapshot | Binary snapshot profile | Yes | |
| plan | Artifact | Yes | |
| validation-report | Artifact | Yes | |
| authorization | Artifact | Yes | Yes |
| manifest | Artifact | Yes | Yes |
| verification-report | Artifact | Yes | Yes |
| remediation-report | Artifact | Yes | |
| resolution-inventory | Collection | Yes | |
| recognition | Collection | Yes | |
| transformation-decision | Collection | Yes | |
| object-mapping | Collection | Yes | |
| named-reference-mapping | Collection | Yes | |
| historical-signature | Collection | Yes | |
| applied-substitution | Collection | Yes | |
| diagnostic | Collection | Yes | |
| remediation-finding | Collection | Yes | |

Domain separation distinguishes purposes using public constants. No digest or signature over an artifact or collection occurs inside its own committed bytes.

**AF-008.** Associate detached SSHSIG evidence by supplying the canonical artifact and its detached signature together as separate inputs for the expected artifact identity and role. The verifier SHALL check the artifact identity, SSHSIG signature over the exact canonical artifact bytes, namespace, algorithm, key identifier where declared, and authorization under explicit external public trust and role policy. SSHSIG performs its own hashing. The initial new signing mechanism is ECDSA P-384 (`ecdsa-sha2-nistp384`) under the applicable profile. Detailed SSHSIG interoperability and role-specific authorization remain deferred. No additional cryptographic envelope is defined. Plan authorization and manifest signatures are mandatory. Verification report signing is an optional separate attestation. Git commit and annotated tag signatures SHALL follow Git interoperability conventions and their applicable profile. A key supplied by an artifact conveys no trust by itself.

## Shared record schemas

**AF-009.** The following declarations also apply when used as inline objects. An object type in a location is derived and checked against repository evidence.

| Logical record | JSON properties | Constraints |
| --- | --- | --- |
| Ref | `name: Bytes, kind: direct/symbolic, resolved: OID, target?: Bytes` | Nonempty names. Target required only for symbolic refs and within selected names. Resolve the complete admitted chain, reject cycles and record immediate direct tips without peeling. |
| Scope | `refs: [Ref], roots: [OID]` | Refs keyed by name bytes. Roots keyed by OID. Scope is native closure of resolved ref tips and explicit roots. |
| Snapshot | `repository: RepositoryIdentifier, format: ObjectFormat, scope: Scope, snapshot: SHA-512 Digest` | All IDs use format. Digest uses binary snapshot profile. |
| EvidenceRequirement | `id: Text, purpose: Text, policy: PolicyRef, artifact?: ArtifactIdentifier` | Any supplied artifact binds exact required evidence. Otherwise resolve from explicit inputs under policy. No automatic retrieval. |
| FeatureDisposition | `feature: Text, status: SUPPORTED/PRESERVE/UNAFFECTED/BLOCKED, contract: ProfileRef, reason: Text, evidence: [Text]` | Feature identifiers selected by applicable contract. Evidence entries are prerequisite IDs when used in a plan or manifest. Unsupported affected scope blocks. |
| Location | `object: OID, field?: FieldSelector, range?: ByteRange, paths: [[Bytes]]` | Range requires field. Paths are unique component sequences sorted by raw component bytes, with each path and component nonempty. Empty paths array means no supplied path contexts. Applies to source or destination as named by enclosing field. |
| Diagnostic | `sequence: U64, code: Text, severity: INFO/WARNING/ERROR, status: OBSERVED/UNRESOLVED/UNAVAILABLE/BLOCKING, message: Text, source?: Location, destination?: Location, original_ids: [OID], mapped_ids: [OID], occurrence?: OccurrenceIdentifier, context?: Bytes` | Stable code denotes diagnostic type. Sequence is zero-based within collection and contiguous. All locations and IDs SHALL agree with applicable object evidence. Render messages as inert text. For ambiguity, join the occurrence to its recognition record for the original token and both candidate sets, and include raw source context under the recognition policy. |
| Coverage | `check: Text, state: COMPLETE/PARTIAL/UNAVAILABLE, detail: Text` | One per check. Detail identifies the covered extent and, if limited, excluded/unavailable extent and cause. |

Records with the same diagnostic code MAY describe distinct locations or conditions. Each diagnostic-producing stage SHOULD assign sequence numbers in deterministic analysis order. A diagnostic collection uses the Diagnostic schema ordered by sequence. Scope, diagnostic locations and raw names SHALL satisfy the applicable codec or ref contract beyond JSON validation.

## Migration plan

**AF-010.** The plan schema includes the following required properties.

| Field | Logical type and constraints |
| --- | --- |
| `producer` | Tool. |
| `source` | Snapshot. |
| `inventory` | Resolution-inventory CollectionReference. |
| `recognition_policy` | Object `{profile: ProfileRef, policy: PolicyRef, minimum_hex_digits: U64}`. Minimum is positive and at most the source format width in hex digits, initially seven. Other eligibility and parameters are bound through the policy. |
| `recognition`, `decisions`, `historical_signatures` | CollectionReferences of kinds recognition, transformation-decision and historical-signature respectively. |
| `recognition_coverage` | [Coverage], keyed by check. Report examined and excluded original regions under the applicable scan policy and disclose any unavailable regions. |
| `destination` | Object `{repository: RepositoryIdentifier, format: ObjectFormat}`. Pair SHALL be admitted by DR-002. |
| `signature_profile` | ProfileRef for the intended migration signature profile. |
| `features` | [FeatureDisposition], keyed by feature. |
| `policies` | Object `{trust: PolicyRef, authorization: PolicyRef, resources: PolicyRef}`. |
| `prerequisites` | [EvidenceRequirement], keyed by id. Includes required external evidence and construction prerequisites. |

The plan binds the complete applicable historical signature inventory and observations under AF-018. The plan binds the source of native dependencies, every approved semantic dependency and required external prerequisites. Destination IDs, a completed mapping and a prescribed topological order are absent. Proposed plans MAY carry unresolved decisions or blocked feature dispositions. Before construction or migration signing, execution SHALL independently validate the exact plan and its bound inputs, verify authorization, reject blockers and derive a valid prerequisite-respecting order from the augmented graph. Reject all blocking cycles, including self-loops. Any valid order is acceptable and recording it is optional. Validation SHALL check source closure, feature contracts, eligibility, record coverage and dependencies independently. Stale, modified, invalid or unauthorized plans SHALL trigger no migration signing.

## Resolution inventory and source consistency

**AF-011.** A resolution-inventory record is `{object: OID, type: ObjectType}`, keyed by object. The inventory SHALL contain the complete eligible locally accessible source ID set under the bound policy, one record per ID, including eligible out-of-scope IDs. Scope membership is derived from native closure. Out-of-scope payloads need no retention solely for prefix matching. Inventory and snapshot are separate SHA-512 commitments.

For v1 the operator SHALL establish and maintain source quiescence from ingestion through completion of execution. The utility SHALL leave the source untouched, including refraining from source locking to enforce quiescence. Validation and execution SHALL each recompute the source snapshot and resolution inventory commitments. Any discrepancy in either invalidates the plan, including an unrelated out-of-scope inventory change. Execution SHALL abort on detected inconsistency or loss of quiescence and SHALL consume the exact validated source bytes through isolated capture or equivalent enforceable consistency. Matching observations cannot conclusively establish quiescence. Live migration and relaxed staleness policies are deferred.

Historical verification SHALL distinguish authentication of the recorded inventory, candidate completeness relative to that inventory, and completeness of capture against the actual historical environment. Independently rescan source regions and recompute candidate sets against the authenticated inventory if available. Establish historical capture completeness independently with sufficient evidence under the applicable policy, or disclose the gap and withhold claims that require it. A current scan of an evolving source is evidence about that scan's environment.

## Recognition and transformation decisions

**AF-012.** Occurrence keys address original source bytes. A range is half-open and an occurrence requires positive length. Check `offset <= region_length` and `0 < length <= region_length - offset` before addition. This applies under the U64 range; ranges with unrepresentable endpoints are invalid. A `blob` admits only `content` (diagnostic), `commit` and annotated `tag` admit only `message` (substitution eligible), and `tree` admits neither selector. The annotated-tag region excludes its appended signature representation. Exact extraction is governed by the object codec. Native structural references use the native graph. Reject unknown or incompatible selectors, ambiguous extraction, invalid ranges and original-byte mismatches. Locatability alone confers no substitution authority.

| Collection | JSON record | Key |
| --- | --- | --- |
| recognition (RecognitionRecord) | `{occurrence: OccurrenceIdentifier, token: Bytes, repository_candidates: [OID], scope_candidates: [OID]}` | Occurrence |
| transformation-decision (TransformationDecision) | `{occurrence: OccurrenceIdentifier, action: PRESERVE/TRANSLATE/UNRESOLVED, target?: OID}` | Occurrence |

**AF-013.** Candidate arrays are sets in OID order. The scope set SHALL equal the intersection of the complete repository candidate set with source scope. The decoded token SHALL exactly equal the selected source range. The recognition collection SHALL retain an individual record if and only if an eligible recognized occurrence has a nonempty in-scope candidate set. An empty repository candidate set and a nonempty repository set containing only out-of-scope candidates both produce no record. Every retained record includes both complete sets, including eligible out-of-scope matches. Independently rescan the applicable original regions and reject omitted required records, spurious records, incorrect sets and unauthorized decisions. Aggregate coverage SHALL distinguish examined and excluded regions even when the collection is empty. Strict inventory equality under AF-011 applies even when changes affect no retained records. A metadata occurrence with at least one in-scope candidate SHALL have exactly one decision. A zero in-scope occurrence is unconditionally preserved and SHALL have no decision record. Blob records SHALL have no decision record or dependency. The reviewer MAY preserve an automatic proposal. Only TRANSLATE requires and admits target, which SHALL be an in-scope candidate. UNRESOLVED blocks execution. Reject incompatible or overlapping substitutions in one original field. Replace each recognized hex token authorized for translation with all lowercase hex digits of the destination ID, without algorithm prefix unless a separately specified field grammar calls for it. Preserve surrounding bytes. The recognition specification defines detailed token and splice algorithms.

## Validation report

**AF-014.** A validation report SHALL provide these fields.

| Field | Type and meaning |
| --- | --- |
| `validator` | Tool. |
| `plan` | Plan ArtifactIdentifier. A report of this kind requires an identifiable canonical plan. Parse failures before identification are stage diagnostics. |
| `source_snapshot?`, `inventory_digest?` | Independently recomputed SHA-512 Digests, omitted only when recomputation did not yield a value with the cause reported. |
| `policies` | Object `{validation: PolicyRef, trust: PolicyRef, authorization: PolicyRef, resources: PolicyRef}`. Authorization policy is an input to consistency checks. |
| `results` | [ObligationResult], keyed by `id`, as defined below. Validation policy SHALL identify the complete required check set, including schema/binding, source, resolution, recognition, feature and dependency checks. |
| `diagnostics` | Diagnostic CollectionReference. |
| `conclusion` | VALID, INVALID, INDETERMINATE, or OPERATIONAL_ERROR. |

Use INVALID for established blocking invalidity, INDETERMINATE for insufficient evidence without established invalidity, and OPERATIONAL_ERROR for internal or operational failure preventing a completed validation. Record known check failures even when the validator stops in error. Report blockers via individual results and blocking diagnostics. VALID requires all mandatory checks accounted for and passing or established inapplicable. Validation reports need no signature and confer no authorization. Execution SHALL independently establish validity.

## Plan authorization evidence

**AF-015.** The authorization schema is `{plan: plan ArtifactIdentifier, authority: AuthorityIdentifier, mechanism: "SSHSIG", policy: PolicyRef, approved_at: Timestamp, key: KeyIdentifier}`, plus the artifact header. All fields are required. The record identifies the approver independently of the migration authority. The detached SSHSIG signature under AF-008 is mandatory evidence and is supplied separately. The initial profile uses ECDSA P-384 under `git-crypto-migrate/authorization/v1`. Future versions MAY admit other authorized signature profiles.

Execution SHALL independently establish all of the following before invoking the migration signer or constructing migrated objects.

1. Validity of the exact plan and all its bound inputs.
2. Authenticity of the canonical authorization record and detached signature.
3. Authorization of the approving authority, algorithm and actual key under the applicable external policy, with policy binding consistent with the plan.
4. Equality of the authorized plan digest and the exact canonical plan digest supplied for execution.
5. Consistency of the source snapshot and complete resolution inventory with the approved plan.
6. Satisfaction of all applicable construction prerequisites.

The migration signer SHALL remain uninvoked if any gate fails. Signing the authorization record is a separate operation and authenticates the approval statement. A correctly signed invalid plan remains ineligible for execution. The independent verifier SHALL check the signature, exact plan binding and applicable external authorization using public evidence. External policy MAY impose separation of duties. A single appropriately authorized key MAY serve all the relevant roles.

## Migration manifest

**AF-016.** The manifest SHALL be stored external to the mapped object graph, have a valid detached signature and contain the following properties.

| Field | Logical type and constraints |
| --- | --- |
| `producer` | Tool. |
| `plan`, `authorization` | ArtifactIdentifiers of plan and authorization respectively. Authorization SHALL bind the same plan and satisfy external policy. |
| `source`, `destination` | Snapshot each. Source equals plan source. Destination matches intended repository and format, and its scope follows from mapped roots and refs. |
| `authority`, `key`, `migrated_at` | AuthorityIdentifier, KeyIdentifier and Timestamp respectively. Compare authority and time with declared provenance under applicable profile. |
| `profiles` | Object `{objects: ProfileRef, git_signature: ProfileRef, artifact_signature: ProfileRef, historical_signatures: [ProfileRef]}`. Profile set keyed by (id, version). Record actual profiles and check against plan. |
| `features` | [FeatureDisposition], keyed by feature. Report actual authorized dispositions. |
| `object_mapping`, `ref_mapping`, `substitutions`, `historical_signatures`, `diagnostics`, `findings` | CollectionReferences of kinds object-mapping, named-reference-mapping, applied-substitution, historical-signature, diagnostic and remediation-finding respectively. |
| `coverage` | [Coverage], keyed by check. Disclose limitations and include functional limitations under DR-029. |
| `validation?` | A pre-execution validation-report ArtifactIdentifier, if cited. It SHALL bind the same plan. |

The plan transitively binds the inventory, recognition, preservation decisions and prerequisite policies. The manifest SHALL record applicable recognition coverage in its coverage field. It binds applied substitutions directly and SHALL use the same historical signature collection content as the approved plan. AF-018 governs any change to the approved historical signature evidence. The manifest gives no assurance of correctness without independent verification.

**AF-017.** Mapping and application records use these keys and schemas.

| Collection | JSON record | Key |
| --- | --- | --- |
| object-mapping | `{source: OID, destination: OID, type: ObjectType}` | Source |
| named-reference-mapping | `{source: Ref, destination: Ref}` | Source name bytes |
| applied-substitution | `{occurrence: OccurrenceIdentifier, token: Bytes, source_target: OID, destination_object: OID, destination_target: OID, replacement: Bytes}` | Occurrence |

Object mapping SHALL be total over source scope, injective, surjective onto destination scope, and type-preserving. Check both key spaces before accepting a keyed representation. Derive native edge mappings from vertex mappings and exact native labels, positions and relationships. Ref records SHALL cover each selected name exactly once on each side, equal the corresponding scope records, preserve name, kind and symbolic target, and resolve to mapped objects. Additional roots SHALL map exactly. Applied substitution records SHALL cover exactly TRANSLATE decisions, repeat the authoritative original token, resolve targets and containing objects through the mapping, and encode exactly the required replacement bytes. The verifier SHALL derive and check all destination bytes, including unchanged spans, under the codec, splice, provenance and signature profiles.

**AF-018.** Historical-signature records are `{source: OID, classification: UNSIGNED/SIGNED/MALFORMED/UNSUPPORTED, signatures: [SignatureObservation]}`, keyed by source and covering every scoped commit and annotated tag plus any other scoped object with detected signature structures under the applicable profile. A SignatureObservation has `{ordinal: U64, location: ByteRange, layout: Text, algorithm?: Text, signer?: AuthorityIdentifier, key?: KeyIdentifier, outcome: INVALID/VALID_UNTRUSTED/VALID_TRUSTED/UNVERIFIABLE, disposition: PRESERVE/REPLACE/BLOCKED, reason?: Text}`. The array is in zero-based contiguous ordinal order determined by the signature profile. Location addresses the original raw object payload and has positive length and checked bounds. UNSIGNED requires an empty array, SIGNED requires one or more records. MALFORMED or UNSUPPORTED MAY have no individually recoverable records and SHALL block affected scope absent a supported disposition under the signature profile. Individual blocked dispositions prevent execution. Omit algorithm, signer or key only when inapplicable or unavailable under the historical profile. A missing value due to unavailable evidence or an UNVERIFIABLE result requires a reason. Verify layout, outcomes, trust and authorized dispositions independently, including signed mergetag detection. Exact layouts, key schemes outside AF-003 and historical evidence requirements belong to the signature profiles.

Execution SHALL use the historical evidence bound by the plan. Any change to a classification, observation, outcome or disposition requires a revised plan, independent validation and new digitally signed authorization, even if destination semantics would be unchanged. For example, a change from UNVERIFIABLE to VALID_TRUSTED before execution requires these steps. The manifest SHALL bind the same canonical historical signature collection contents as the approved plan. A later verifier MAY acquire additional public evidence and report new findings without changing the original plan or manifest or attributing the new evidence to migration time. It SHALL disclose contradictions with authenticated original assertions under applicable verification policy. Detailed treatment of later evidence and historical trust-policy changes remains deferred to the signature and independent verification profiles.

## Independent verification report

**AF-019.** An ObligationResult is `{id: Text, outcome: PASS/FAIL/INDETERMINATE/NOT_APPLICABLE, reason: Text}`. PASS establishes satisfaction, FAIL establishes non-satisfaction, INDETERMINATE identifies insufficient evidence, and NOT_APPLICABLE records an independently established inapplicability with explicit justification. Applicability SHALL be evaluated by the verifier independently of migration assertions.

| Field | Logical type and constraints |
| --- | --- |
| `verifier` | Tool. |
| `manifest`, `plan` | Manifest and plan ArtifactIdentifiers respectively. Bind the evaluated inputs, including when claimed identities cannot be authenticated. |
| `specification` | ProfileRef with `id: "git-crypto-migrate/transformation-verification/v1"` and `version: "1"`, identifying the criterion registry and acceptance condition in this specification. |
| `objective` | `exact` or `historical`. |
| `source_snapshot?`, `destination_snapshot?` | SHA-512 Digests of the independently evaluated snapshots. Omit a value only if unavailable, with cause recorded. |
| `policies` | Object `{verification: PolicyRef, trust: PolicyRef, authorization: PolicyRef, resources: PolicyRef}`. |
| `results` | [ObligationResult], keyed by criterion ID (`VR-NNN-NN`). Include exactly one result per mandatory T criterion in the applicable specification and policy for a completed evaluation. External policy SHALL preserve mandatory specification criteria. The verifier derives this set and determines applicability independently. Manifest assertions cannot select or waive criteria. An incomplete result set precludes VERIFIED. |
| `diagnostics` | Diagnostic CollectionReference. Includes unavailable evidence and operational causes. |
| `coverage` | [Coverage], keyed by check. Includes retention limitations and delimits each claim. |
| `findings` | [ObligationResult], keyed by id, for narrower labeled transformation claims. These SHALL be independently checked with reasons stating their precise scope. |
| `qualification_findings?`, `execution_findings?` | [AssuranceFinding] each, keyed by criterion ID. Omit when not reported. These are separate optional claims and have no effect on transformation acceptance. |
| `conclusion` | VERIFIED, NOT_VERIFIED, INDETERMINATE or OPERATIONAL_ERROR. |

An AssuranceFinding is `{id: Text, outcome: PASS/FAIL/INDETERMINATE/NOT_APPLICABLE, reason: Text, evidence: [Text]}`. Use a Q criterion for qualification and an E criterion for execution. Evidence entries uniquely identify supporting materials or observations under the applicable policy and are ordered as a text set. Qualification reasons SHALL identify the evaluated implementation, version and applicable configuration or environment.

Under the [formal transformation acceptance condition](mathematical-model.md#transformation-verification-acceptance), VERIFIED requires a complete set of mandatory results, every applicable one PASS, and independently established inapplicability for the rest. NOT_VERIFIED requires an established applicable mandatory failure. INDETERMINATE applies in the absence of such failure when missing evidence, results or unresolved applicability preclude success. OPERATIONAL_ERROR classifies an internal or operational verifier failure preventing completion. Preserve established failures in its results. An optional detached verification attestation may accompany a completed report. It authenticates attribution and conclusions under AF-008. It changes neither the criteria nor the evidence needed to establish them. Verification SHALL require only public evidence and no signing access or original migration executable. Human-readable reports SHALL state that VERIFIED covers the declared transformation and objective. Utility qualification, original operational compliance and functional equivalence are outside that conclusion.

**AF-020.** Exact verification evaluates current selected destination refs and closure with mapped additional roots. Historical verification reconstructs authenticated historical ref and root records and recomputes closure and commitments with available physical objects independently of current tips. Distinguish those observations explicitly. Reports SHALL disclose unavailable source or destination objects, prior resolution or authentication evidence, and evidence retention limitations. Later changes fall outside historical claims. An external manifest does not keep unreachable Git objects alive. Neither archive creation nor source or destination republication is required.

## Remediation report

**AF-021.** The schema is `{producer: Tool, manifest: manifest ArtifactIdentifier, verification?: verification-report ArtifactIdentifier, destination_snapshot: SHA-512 Digest, findings: remediation-finding CollectionReference, coverage: [Coverage]}`, plus the artifact header. Authenticate the manifest before attributing its destination snapshot. Check equality with that commitment and consistency with any cited verification report. Coverage is keyed by check.

A remediation-finding record is `{sequence: U64, code: Text, nature: Text, occurrence?: OccurrenceIdentifier, relationship?: Text, source?: Location, destination?: Location, original_ids: [OID], mapped_ids: [OID], ambiguity?: Text, coverage: [Coverage]}`. Sort by contiguous zero-based sequence, as for diagnostics. Code is a stable diagnostic identifier. Supply occurrence and/or relationship when applicable and corresponding locations and identifiers where established. Include ambiguity and coverage limits when present, with coverage keyed by check. The nature describes a potential problem. A finding may omit corrective advice. Determining the appropriate remediation requires separate analysis. The report grants no authority to change, commit, sign or publish remediation.

## Dependencies and safe processing

**AF-022.** The following arrows run from consumers to bound inputs. Brackets indicate optional inputs. Each CollectionReference adds a required edge to its collection bytes, including empty collections.

```text
plan          -> source snapshot, inventory, recognition, decisions,
                 historical signatures, policies, declared prerequisites
validation    -> plan, validation policies, available recomputed commitments
authorization -> exact canonical plan, authorization policy
manifest      -> plan, authorization, source and destination snapshots,
                 manifest collections, [validation]
verification  -> manifest, plan, policies, evaluated commitments when available,
                 report collections
remediation   -> manifest, destination snapshot, findings, [verification]
```

Source availability and quiescence, successful independent plan validation and authorization, external trust and construction prerequisites are operational gates. They cannot be discharged solely by a digest edge. Detached authorization and manifest signatures are required evidence over completed artifact bytes. A verification report signature is optional. Prohibit self-reference, cycles through explicit prerequisite artifacts and back-edges from the manifest to a report that evaluates that manifest. Historical or external evidence references SHALL resolve acyclically under their applicable contracts.

**AF-023.** Treat every artifact, record, locator, historical byte and diagnostic string as hostile. Apply duplicate-name and duplicate-key rejection, strict decoding and version dispatch before granting claims. Check expected kind, schema, role, policy, scope and digest at each binding to prevent substitution and downgrade. Reject parser discrepancies, overflows, missing evidence, ambiguous locators and ordering errors. Never grant execution or modification authority from data. For check-to-use consistency, consume immutable checked captures or use an equivalent enforceable method that prevents switching bytes after verification, including when streaming. Enforce documented byte, count, depth, traversal, candidate, scan, parser, invocation, time, memory and storage budgets. Classify exhaustion distinctly and fail safely. Partial diagnostic coverage requires policy permission and explicit limits. Mandatory incomplete evidence or checks preclude success.

## Serialization and commitment vectors

**AF-024.** These are specification vectors. Code spans representing bytes contain the literal UTF-8 spelling unless stated otherwise. In collection vectors, append one hexadecimal `0a` after each displayed record. Inputs below are isolated encoding or semantic test cases, with the otherwise applicable context assumed.

| Input | Expected result |
| --- | --- |
| Editable JSON fragment `{"z":"last","a":"first"}` | Canonical `{"a":"first","z":"last"}`. |
| JSON fragment `{"x":"\u000a\u0022\u005c\/"}` | Canonical `{"x":"\n\"\\/"}`. |
| Property names U+E000 and U+1F600 | U+1F600 sorts first by JCS UTF-16 code units. |
| Strings `"\u00e9"` and `"e\u0301"` | Distinct canonical string bytes `22c3a922` and `2265cc8122`. |
| `{"a":true,"\u0061":false}`, `"\ud800"` | Reject duplicate decoded name and unpaired surrogate respectively. |
| `"0"`, `"18446744073709551615"` | U64 minimum and maximum. |
| `0`, `"00"`, `"+1"`, `"-1"`, `"1.0"`, `"1e0"`, `"1 "`, `"18446744073709551616"` | Reject as U64. |
| `sha1:0000000000000000000000000000000000000001`, `sha256:0000000000000000000000000000000000000000000000000000000000000001` | Complete OID encodings. |
| `sha1:1234567`, `sha1:000000000000000000000000000000000000000A`, 40 digits with `sha256:`, 40 digits without prefix | Reject as OIDs. |
| `"/wA="`, `""` | Bytes `ff00` and empty. |
| `"/wA"`, `"/wA=="`, `"/wB="`, `"_wA="`, `"/w A="` | Reject missing/extra padding, nonzero pad bits, alternate alphabet and whitespace respectively. |
| `0001-01-01T00:00:00Z`, `2000-02-29T23:59:59Z`, `9999-12-31T23:59:59Z` | Accept. |
| `0000-01-01T00:00:00Z`, `1900-02-29T00:00:00Z`, `2016-12-31T23:59:60Z`, `2000-01-01T24:00:00Z`, `2000-01-01T00:00:00.0Z`, `2000-01-01T00:00:00+00:00`, `2000-01-01T00:00:00-00:00`, `2000-01-01t00:00:00z` | Reject under timestamp profile. |

Inventory records I1 and I2 in order:

```json
{"object":"sha1:0000000000000000000000000000000000000001","type":"blob"}
{"object":"sha1:0000000000000000000000000000000000000002","type":"tree"}
```

Object mapping record M1:

```json
{"destination":"sha256:0000000000000000000000000000000000000000000000000000000000000001","source":"sha1:0000000000000000000000000000000000000001","type":"blob"}
```

Authorization artifact A is the following exact UTF-8 line without LF. A and B are encoding and digest vectors for signed-authorization record contents. Their plan and policy digests and key fingerprint are synthetic. Detached signatures are absent, so neither vector is authenticated authorization.

```json
{"approved_at":"2000-02-29T23:59:59Z","authority":{"scheme":"example","value":"reviewer"},"key":{"fingerprint":"sha256:0101010101010101010101010101010101010101010101010101010101010101","key_algorithm":"ecdsa-sha2-nistp384","scheme":"openssh-public-key-blob"},"kind":"git-crypto-migrate/authorization/v1","mechanism":"SSHSIG","plan":{"digest":"sha512:00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000","kind":"git-crypto-migrate/plan/v1","schema_version":"1"},"policy":{"digest":"sha512:00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000","id":"example","version":"1"},"schema_version":"1"}
```

Authorization artifact B is A with the exact ASCII substring `2000-02-29T23:59:59Z` replaced by `2000-03-01T00:00:00Z`.

Each input to SHA-512 is the listed 8-byte hex length, immediately followed by the ASCII expansion of the domain suffix, immediately followed by the indicated bytes. For example the complete framed inventory domain in hex is `000000000000002a6769742d63727970746f2d6d6967726174652f7265736f6c7574696f6e2d696e76656e746f72792f7631`. Output is lowercase hex.

| Domain suffix | Length (hex) | Payload | Expected SHA-512 |
| --- | --- | --- | --- |
| resolution-inventory | `000000000000002a` | Empty | `2d9543b2ba8f9c525e11f845694fa69c094453bb493b7ce58a3b3d9454583a3b0c30e56f596baf5586fda891b169b07c2535219f25f238ad803e33244f5176c8` |
| resolution-inventory | `000000000000002a` | I1 + LF | `98dfc191783dde35d77da4ede4612001ebdca0335bb44076c2f3c4d161d01b072f368a985021853ef6c4f50422e6087e5a44b536c9c81f4a3a6ecb7aeab98d21` |
| resolution-inventory | `000000000000002a` | I1 + LF + I2 + LF | `eb6cc73fea00d6d03855e62fd3ae5e915a21558983e6f8965b8c05867ef943edd18f42468b49326cde6d1079692aeab3e4cfa4ff7c80cf29e75d2b80affef1da` |
| object-mapping | `0000000000000024` | Empty | `2d9771ec4c5716ec2c75ff4dd830d34f26ec3ac8077d7cfa72f91542515ca83cd1f1986901746dc38a32de708ebeaef5d1d051a7062f1d0cb3446544af49ec51` |
| object-mapping | `0000000000000024` | M1 + LF | `426e524e191433a1e051230c200e13102f0e4b2a6a2079c8bed95ed6c07731afc65a466f1e6f5b2b7554e409adebfc067f93b319a6aa731041e3b091fd7d4103` |
| authorization | `0000000000000023` | A | `f9e2fc28f99aaf2cdef553554eea20c1ef19e806966b65a297da7acc9a4c665fcd10c89ba6d5081b4728a3e36f438e5f2d300a8940258ef459bcc20284a71243` |
| authorization | `0000000000000023` | B | `8577da20641e5bc6c0dad3f63475ad84bece88c64dbd13c8c22d15acf64e4d44dcc00cb1db2be3c6afb8d2b061de392e56875e1e916f882204964517d75d7271` |

The empty stream is valid for collections with zero expected records. In the table, empty inventory and empty mapping isolate domain separation on identical payloads. An I1 record with final LF removed, replaced with CRLF, or followed by an additional LF SHALL fail. I2 followed by I1 fails ordering, and I1 twice fails uniqueness. A reference to I1 with count `"2"`, or with the empty inventory digest and count `"1"`, fails. A missing referenced decision collection prevents plan validity even with an expected count of zero.

For a seven-byte commit message `abcdef0`, offset `"0"` and length `"7"` with `message` address the full token. Reject length `"0"`, offset `"1"` with length `"7"`, or offset `"18446744073709551615"` with length `"1"`. Reject commit `content`, tree `message`, and unknown selector `subject`. Reject a record with an empty in-scope set and detect any omitted required record by rescanning. Reject a TRANSLATE target outside the recorded in-scope set, a scope candidate absent from the repository set, a decision on a blob occurrence, and overlapping approved edits. Verify emitted IDs and token bytes against actual evidence. Reject authorization with a missing detached signature, correct fingerprint and incorrect declared public-key algorithm, or an otherwise valid signature under an unauthorized key or algorithm. Reject a manifest prerequisite on its own completed verification report and a manifest containing its own signature property.

## Traceability and remaining dependencies

| Detailed requirements | Architectural requirements | Verification and proposed tests |
| --- | --- | --- |
| AF-001–AF-006 | DR-002, DR-005, DR-009, DR-020, DR-031, DR-038 | VR-002, VR-006, VR-012, VR-018, VR-022; VT-005, VT-009, VT-013, VT-027 |
| AF-007–AF-008 | DR-014–DR-017, DR-019–DR-023, DR-032–DR-034 | VR-003, VR-010–VR-014, VR-019; VT-006, VT-007, VT-009, VT-012, VT-013, VT-022, VT-023 |
| AF-009–AF-011 | DR-001–DR-006, DR-008, DR-013, DR-019, DR-024–DR-028, DR-037 | VR-001–VR-003, VR-009, VR-015–VR-017, VR-019; VT-004, VT-008, VT-011, VT-016–VT-020 |
| AF-012–AF-013 | DR-009–DR-013, DR-016 | VR-006–VR-010, VR-017; VT-002–VT-005, VT-010, VT-015, VT-021 |
| AF-014–AF-015 | DR-003–DR-004, DR-029, DR-031–DR-035 | VR-002, VR-009, VR-014, VR-018–VR-020; VT-008, VT-014, VT-022, VT-024, VT-029 |
| AF-016–AF-018 | DR-006–DR-009, DR-011, DR-014–DR-029, DR-034 | VR-003–VR-013, VR-015–VR-019; VT-001, VT-002, VT-006, VT-007, VT-009, VT-010, VT-012, VT-017–VT-021, VT-028–VT-029 |
| AF-019–AF-021 | DR-021–DR-023, DR-029–DR-031, DR-033–DR-038 | VR-013–VR-014, VR-017–VR-022; VT-012, VT-014, VT-021, VT-023–VT-027, VT-030 |
| AF-022–AF-024 | DR-001, DR-004–DR-005, DR-019–DR-023, DR-031, DR-035–DR-038 | VR-001–VR-004, VR-012–VR-014, VR-017–VR-022; VT-008, VT-009, VT-011, VT-013, VT-016, VT-022–VT-027 |

Remaining specifications cover Git codecs and exact admitted ref forms, feature contracts, byte-level message and provenance grammar, token recognition and blob coverage, signature extraction and dispositions, SSHSIG interoperability, policy document bindings, trust and key authorization, historical environment evidence and later verification evidence policy, execution isolation and finalization, complete resource defaults, CLI and exit statuses, external repository mapping, remediation algorithms and AI integrations. The diagnostic code registry and exact profile/policy identifiers depend on those specifications. Provisional schema examples and vectors do not constitute implementation acceptance testing.
