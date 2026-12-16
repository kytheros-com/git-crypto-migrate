# Artifact formats

## Scope and normative references

SHALL denotes a requirement, SHOULD a recommendation, and MAY a permission. AF identifiers are stable. The [design requirements](design-requirements.md), [mathematical model](mathematical-model.md), and [verification requirements](verification-requirements.md) govern migration and acceptance. This document defines the initial implementation interchange profile, using the AF-007 registry for amendment 1. Earlier versions retain their meanings. Reject superseded versions for changed kinds, including authorization of an older plan.

- Structured JSON and canonical bytes follow [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) and [RFC 8785 JCS](https://www.rfc-editor.org/rfc/rfc8785).
- Schema constraints use [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12).
- Byte strings and asserted timestamps use the profiles below of [RFC 4648](https://www.rfc-editor.org/rfc/rfc4648) and [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339).
- Detached signatures follow [OpenSSH SSHSIG](https://github.com/openssh/openssh-portable/blob/master/PROTOCOL.sshsig) under the applicable signature profile.

## Namespaces and schema notation

**AF-001.** Common logical types belong to the project namespace, conceptually `git_crypto_migrate.types` in the proposed Python package `git_crypto_migrate`. These are application types with no registration or OID semantics. In the registry below, expand each purpose and version to `git-crypto-migrate/<purpose>/v<version>`, using the registry version for the applicable role. The expanded string identifies an artifact or collection schema where designated. Schema identifiers select locally supported schemas and SHALL cause no retrieval. Hash domains and SSHSIG namespaces have separate roles even when their text coincides. Git object formats and OpenSSH algorithm names use their respective external vocabularies.

**AF-002.** The field tables and object declarations below specify logical types and their JSON projection. Each declared object corresponds to a schema with `type: object`, the listed `properties`, all unmarked fields in `required`, and `additionalProperties: false`. A question mark marks an optional property, omitted when absent or unavailable as specified. JSON null is prohibited. A literal denotes `const`, alternatives denote `enum`, and `[T]` denotes an array with `items` of type T, allowing zero elements unless constrained. All arrays represent ordered lists or sets serialized in the declared order. The default set order is lexicographic unsigned UTF-8 for text, raw unsigned bytes for ByteString, algorithm name then raw bytes for ObjectIdentifier, and componentwise for tuples. Numeric components compare numerically. Array keys compare lexicographically with a proper prefix first. Set keys SHALL be unique. Siblings that describe the same entity across artifacts SHALL agree by logical value. Text is a Unicode scalar string and is nonempty unless specified otherwise. Text comparisons are case-sensitive and use no normalization. JSON Boolean represents Boolean. JSON numbers are prohibited in all defined schemas. Standalone schema files are deferred.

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
| ArtifactIdentifier | Object with `kind: expanded artifact kind, schema_version: registry version, digest: SHA-512 Digest`. Kind and version SHALL match the identified object. |
| KeyIdentifier | Object with `scheme: "openssh-public-key-blob", key_algorithm: "ecdsa-sha2-nistp384", fingerprint: SHA-256 Digest` for the initial new signature profile. Hash the SSH wire-format public key blob, excluding textual key decoration. Verify the declared scheme and public-key algorithm against the actual decoded key, recompute its fingerprint and check authorization for the operation under external policy. The public-key algorithm, signature algorithm, SSHSIG internal hash algorithm and fingerprint algorithm are distinct fields or profile choices. Other historical fingerprint schemes require a signature profile. |
| ByteRange | Object with `offset: U64, length: U64`, measured in bytes from zero. |
| FieldSelector | Version-1 enum `content` or `message`, subject to object-type constraints below. |
| OccurrenceIdentifier | Object with `source: OID, field: FieldSelector, range: ByteRange`. Key is the tuple (source, field, offset, length). |
| Tool | Object with `name: Text, version: Text`. |
| PolicyRef | Object with `id: Text, version: Text, digest: SHA-512 Digest`. The applicable policy specification SHALL define its committed bytes. Resolve against explicit policy inputs, checking all three fields. |
| ProfileRef | Object with `id: Text, version: Text`. Selects a supported immutable profile of that version. |
| CollectionReference | Object with `kind: expanded collection kind, schema_version: registry version, count: U64, digest: SHA-512 Digest, locator: Locator`. |

The U64 pattern is `^(0|[1-9][0-9]*)$`. Patterns denote whole-value matches, including at line endings. ByteString fields SHALL preserve raw Git bytes regardless of character encoding. Human-readable displays, including replacement characters and Unicode normalization, SHALL have no effect on authoritative byte values.

## General artifact encoding and validation

**AF-004.** Each structured artifact is a JSON object with required `kind` (expanded artifact schema identifier) and `schema_version` (the registry version as a string). These properties are implicit in every artifact schema below. Reject unsupported kind/version pairs, invalid UTF-8, BOM, invalid JSON, duplicate decoded names at any depth, and lone surrogates before relying on schema or canonicalization. Valid escaped surrogate pairs decode to scalar values. Reject unknown properties, missing required fields, invalid enums and noncanonical primitives even in editable input. For example, an OID schema uses `type: string` and an anchored alternation `^(sha1:[0-9a-f]{40}|sha256:[0-9a-f]{64})$` together with complete-match validation. A decision schema uses disjoint `oneOf` closed branches, requiring `target` exclusively on the `TRANSLATE` branch. Range bounds, canonical Base64 pad bits, ordering, and all cross-record conditions SHALL receive explicit checks.

**AF-005.** Canonical artifact bytes are exactly JCS in UTF-8, without BOM or trailing LF. Authenticated and archived interchange artifacts SHALL match these bytes exactly, including the approved plan copy presented as canonical evidence. An explicitly editable plan input MAY be parsed, schema-checked and canonicalized before approval, or supplied at execution under the same editable-input rules if its resulting canonical bytes match the exact approved identity. Presentation-only changes then preserve identity. Execution SHALL use the validated logical revision represented by those canonical bytes. Authentication, schema validation, semantic validity and authorization are separate checks. Reject incorrect digests or counts, missing mandatory collections, and inconsistent bindings for any claim that requires them.

## External record collections

**AF-006.** Every designated collection field is a single CollectionReference of the indicated kind, with no inline alternative. Inline arrays elsewhere are the sole representation of those fields. Each record is a schema-valid JSON object serialized as JCS UTF-8 without BOM followed by exactly one LF byte (hex `0a`), including the final record. Empty collections have zero bytes. Reject CRLF, blank lines, missing final LF, noncanonical records, out-of-order records, duplicate logical keys, count mismatches and digest mismatches. The record tables define ascending key order. Within a single format, OIDs compare by raw ID bytes. Repeated nonkey values are allowed unless forbidden by a semantic invariant. Readers SHOULD support streaming commitment and ordering checks. Completeness, non-key uniqueness and cross-record checks still apply.

A Locator is a case-sensitive, single relative filename in an explicitly supplied local collection directory. Each name SHALL consist of 1–128 ASCII characters, start with an ASCII letter or digit, and continue with letters, digits, period, underscore or hyphen. Trailing periods and platform-reserved names SHALL be rejected. Resolve literally, without URL decoding, case folding, shell expansion, or network access. Require exact unambiguous directory entry identity on the host, reject symlinks, reparse points, nonregular files and escapes, and read through a confined, race-safe handle. If the platform cannot enforce these conditions, reject retrieval. Locator text is bound as part of the parent JSON. It is a retrieval hint. Collection identity is the kind, version and verified digest, with count independently checked. An operator MAY supply the same verified bytes from another trusted local location without editing the parent.

## Commitments and signatures

**AF-007.** For ASCII domain D, define `frame(b) = u64be(len(b)) || b`, where length counts bytes and is limited to U64. For a structured artifact use `SHA-512(frame(D) || JCS_UTF8(artifact))` over the entire object. For a collection use `SHA-512(frame(D) || collection_bytes)` over the entire LF-terminated stream, without a count prefix or per-record binary length. Store the result as a SHA-512 Digest. Use the [binary snapshot v2 commitment](mathematical-model.md#source-snapshot-commitment) for both repositories. It binds the actual HEAD and the selected scope with the new snapshot domain. The draft v1 framing remains distinct. The digest binds canonical content. External artifact locations and editable presentation formatting have no effect. Relative storage names inside AF-026 are committed data.

| Purpose | Schema role | Schema and SHA-512 domain version | SSHSIG namespace version |
| --- | --- | --- | --- |
| snapshot | Binary profile | 2 |  |
| plan | Artifact | 4 |  |
| validation-report | Artifact | 4 |  |
| authorization | Artifact | 4 | 1 |
| manifest | Artifact | 4 | 1 |
| verification-report | Artifact | 5 | 1 |
| remediation-report | Artifact | 4 |  |
| runtime-capability-report | Artifact | 1 |  |
| resolution-inventory | Collection | 1 |  |
| physical-inventory | Collection | 1 |  |
| recognition | Collection | 1 |  |
| transformation-decision | Collection | 1 |  |
| object-mapping | Collection | 1 |  |
| named-reference-mapping | Collection | 2 |  |
| historical-signature | Collection | 1 |  |
| applied-substitution | Collection | 1 |  |
| diagnostic | Collection | 3 |  |
| remediation-finding | Collection | 3 |  |

Schema and domain versions use identical suffixes in this registry. Keep SSHSIG namespaces at v1. Diagnostic and remediation-finding v3 replace v2 because both embed AF-009. Plan, validation-report, manifest and remediation-report v4 require the new collection bindings. Authorization v4 binds only plan v4. Verification-report v5 requires the revised criteria and objective. Require these exact versions throughout AF-022 including optional citations. No legacy approval, preservation finding or report may be upgraded by relabeling. All other collection encodings, snapshot v2 and runtime report v1 retain their meanings.

Domain separation distinguishes purposes using public constants. No digest or signature over an artifact or collection occurs inside its own committed bytes.

**AF-008.** Associate detached SSHSIG evidence by supplying the canonical artifact and its detached signature together as separate inputs for the expected artifact identity and role. The verifier SHALL check the artifact identity, SSHSIG signature over the exact canonical artifact bytes, namespace, algorithm, key identifier where declared, and authorization under explicit external public trust and role policy. SSHSIG performs its own hashing. The initial new signing mechanism is ECDSA P-384 (`ecdsa-sha2-nistp384`) under the applicable profile. Detailed SSHSIG interoperability and role-specific authorization remain deferred. No additional cryptographic envelope is defined. Plan authorization and manifest signatures are mandatory. Verification report signing is an optional separate attestation. Git commit and annotated tag signatures SHALL follow Git interoperability conventions and their applicable profile. A key supplied by an artifact conveys no trust by itself.

## Shared record schemas

**AF-009.** The following declarations also apply when used as inline objects. An object type in a location is derived and checked against repository evidence.

| Logical record | JSON properties | Constraints |
| --- | --- | --- |
| Ref | `name: Bytes, kind: direct/symbolic, resolution: RESOLVED/UNBORN, resolved?: OID, target?: Bytes` | Nonempty exact names. Require `resolved` only for RESOLVED. Require `target` only for symbolic and record its immediate exact name. UNBORN requires symbolic HEAD and an absent immediate local branch, with no `resolved`. All direct refs are RESOLVED and record their immediate tip. |
| HeadIntent | `source_selected: Boolean, disposition: PRESERVE/CONFIGURE_SYMBOLIC/CONFIGURE_DETACHED, branch?: Bytes, branch_state?: RESOLVED/UNBORN, source_commit?: OID` | PRESERVE requires true and no optional properties. CONFIGURE_SYMBOLIC requires false, branch and branch_state only. CONFIGURE_DETACHED requires false and source_commit only. |
| Scope | `refs: [Ref], roots: [OID]` | Refs keyed by name bytes. Roots keyed by OID. Scope is native closure of selected resolved ref tips and explicit roots. Selected symbolic relationships satisfy OC-015–OC-016. An administrative HEAD is outside this table. |
| Snapshot | `repository: RepositoryIdentifier, format: ObjectFormat, scope: Scope, head: Ref, snapshot: SHA-512 Digest` | All IDs use format. Head has literal name bytes HEAD, equals the scope record if selected and records actual state even if outside scope. Digest uses binary snapshot v2. An excluded source HEAD still requires an admitted Ref under OC-016. No alternative malformed-HEAD encoding is defined. |
| EvidenceRequirement | `id: Text, purpose: Text, policy: PolicyRef, artifact?: ArtifactIdentifier` | Any supplied artifact binds exact required evidence. Otherwise resolve from explicit inputs under policy. No automatic retrieval. |
| FeatureDisposition | `feature: Text, status: SUPPORTED/PRESERVE/UNAFFECTED/BLOCKED, contract: ProfileRef, reason: Text, evidence: [Text]` | Feature identifiers selected by applicable contract. Evidence entries are prerequisite IDs when used in a plan or manifest. Unsupported affected scope blocks. |
| Location | `object: OID, field?: FieldSelector, range?: ByteRange, paths: [[Bytes]]` | Range requires field. Paths are unique component sequences sorted by raw component bytes, with each path and component nonempty. Empty paths array means no supplied path contexts. Applies to source or destination as named by enclosing field. |
| Diagnostic | `sequence: U64, code: Text, severity: INFO/WARNING/ERROR, status: OBSERVED/UNRESOLVED/UNAVAILABLE/BLOCKING, message: Text, source?: Location, destination?: Location, original_ids: [OID], mapped_ids: [OID], occurrence?: OccurrenceIdentifier, context?: Bytes, conformance?: ConformanceFinding, reference?: ReferenceFinding, affected_refs?: [Bytes], affected_roots?: [OID], attribution?: COMPLETE/PARTIAL/UNAVAILABLE` | Stable code denotes diagnostic type. Sequence is zero-based within collection and contiguous. All locations and IDs SHALL agree with applicable object evidence. Render messages as inert text. For ambiguity, join the occurrence to its recognition record for the original token and both candidate sets, and include raw source context under the recognition policy. |
| Coverage | `check: Text, state: COMPLETE/PARTIAL/UNAVAILABLE, detail: Text` | One per check. Detail identifies the covered extent and, if limited, excluded/unavailable extent and cause. |

A ConformanceFinding is `{rule: Text, classification: CONFORMING/NONCONFORMING/PARSEABLE_UNSUPPORTED/UNPARSEABLE/INSUFFICIENT_EVIDENCE, disposition: BLOCKED/NONBLOCKING, source?: ObjectEvidence, destination?: ObjectEvidence, verification?: FindingVerification, guidance?: Text}`. Use OC-003 outcomes. ObjectEvidence is `{object: OID, type: ObjectType, range?: ByteRange, representation?: Bytes}`. Require exactly one evidence field for the assessed side. Source findings use `source`. Destination findings use `destination`. A blocked source finding carries no destination location or mapped IDs in its enclosing record. Record distinct assessments separately. For an unconstructed image never assert destination evidence or a mapping. Range addresses the raw payload with checked bounds, including a zero-length known missing-field position. Supply meaningful established ranges and their exact available bytes. Representation requires range. Use object-level evidence if no position applies. Use no false message selector for a header. Where even object identity or type is unavailable use a general diagnostic with available details and limitations instead of fabricating ObjectEvidence.

Use the stable diagnostic code and profile rule identifier, with specific violation or uncertainty in message (nature in AF-021). Record applicable guidance. Require BLOCKED for every adverse or unknown required assessment, including any condition compromising DR-028. Otherwise require NONBLOCKING. On Diagnostic require ERROR and BLOCKING for BLOCKED. For NONBLOCKING require OBSERVED for established conformity or observed unrelated defects and UNAVAILABLE for unrelated evidence gaps. Never use CONFORMING to waive separate blockers. For conformance diagnostics require affected_refs and affected_roots in set order with all established selected names and explicit roots and `attribution: COMPLETE/PARTIAL/UNAVAILABLE` on Diagnostic (attribution required exactly with conformance). State limitations in message. Empty sets prove no affected roots only with COMPLETE. For failures before plan creation give all established information under DR-003 and DR-038 without requiring plan joins.

FindingVerification is `{outcome: PASS/FAIL/INDETERMINATE, reason: Text}`, permitted only for independent verifier assessment of a finding. Check evidence, attribution and disposition independently. For later review of unrelated observations, check recorded identity, scope exclusion, candidate membership and consistency against all available evidence under VR-024. Disclose unavailable original bytes and withhold any claim of reinspection. Where underlying proof is required, its absence prevents success. Accurate reporting of a defect cannot discharge the conformance gate. Preserve informational pre-subject and blocking insertion-induced CR diagnostics with OC-011 locations. Report noncanonical structural spelling as a violation with exact original bytes.

A ReferenceFinding is `{name?: Bytes, disposition: EXCLUDED/UNSUPPORTED/MALFORMED, target?: Bytes}`. Use exact observed name and immediate target bytes when reliably extractable, preserving malformed spellings as evidence. If no name can be recovered, include the backend location in the diagnostic message. Inventory unsupported and excluded refs through these diagnostics. Report affected selected names and explicit roots as ordered sets on blocking diagnostics where applicable.

Records with the same diagnostic code MAY describe distinct locations or conditions. Each diagnostic-producing stage SHOULD assign sequence numbers in deterministic analysis order. A diagnostic collection uses the Diagnostic schema ordered by sequence. Scope, diagnostic locations and raw names SHALL agree with observed evidence under the applicable codec or ref contract. Diagnostic byte fields MAY record malformed spellings that would be rejected in operational fields.

## Migration plan

**AF-010.** The plan schema includes the following required properties.

| Field | Logical type and constraints |
| --- | --- |
| `producer` | Tool. |
| `source` | Snapshot, including the original actual HEAD. |
| `head_intent` | HeadIntent. Source selection agrees with source scope membership. A configured RESOLVED branch SHALL name a selected local branch. An UNBORN branch SHALL be absent from the intended destination names. A detached source_commit SHALL be a scoped source commit. |
| `codec_profile` | ProfileRef with id `git-crypto-migrate/scoped-codec` and version `"1"` selecting OC-020, native and ref rules. |
| `diagnostics` | Diagnostic CollectionReference with all required conformance diagnostics, including blockers and observed unrelated findings. |
| `inventory` | Resolution-inventory CollectionReference. |
| `physical` | Physical-inventory CollectionReference under AF-026. |
| `dispositions` | Required literal `[]` under the initial AF-027 restriction. |
| `recognition_policy` | Object `{profile: ProfileRef, policy: PolicyRef, minimum_hex_digits: U64}`. Minimum is positive and at most the source format width in hex digits, initially seven. Other eligibility and parameters are bound through the policy. |
| `recognition`, `decisions`, `historical_signatures` | CollectionReferences of kinds recognition, transformation-decision and historical-signature respectively. |
| `recognition_coverage` | [Coverage], keyed by check. Report examined and excluded original regions under the applicable scan policy and disclose any unavailable regions. |
| `destination` | Object `{repository: RepositoryIdentifier, format: ObjectFormat}`. Pair SHALL be admitted by DR-002. |
| `signature_profile` | ProfileRef for the intended migration signature profile. |
| `features` | [FeatureDisposition], keyed by feature. |
| `policies` | Object `{trust: PolicyRef, authorization: PolicyRef, resources: PolicyRef}`. |
| `prerequisites` | [EvidenceRequirement], keyed by id. Includes required external evidence and construction prerequisites. |

Among the prerequisites require exactly one with id and purpose `scoped-conformance`, no artifact, and PolicyRef id `git-crypto-migrate/scoped-conformance`, version `"1"`. Its digest is SHA-512 of the exact immutable rule document bytes supplied under the approved profile. Require a unique externally approved digest for that version covering both formats, input and output roles and stable rules. Reject missing, conflicting, unresolved or substituted definitions at every stage. Identifiers are reserved pending OC-020 grammar approval and qualification. Any later semantic change requires a new version. No repository flag or additional source inventory commitment is needed.

Apply DR-003. A duplicate-name tree with all edges known can support a blocked proposal if every required field is established. A missing required parent or indeterminate native target preventing complete closure cannot. Never substitute UNRESOLVED semantic choices for missing structural evidence. A complete blocked proposal SHALL record every identified blocker in diagnostics and retain all mandatory evidence, including AF-018 observations. Classify any proposal with an outstanding blocking decision as blocked. The plan binds the complete applicable historical signature inventory and observations under AF-018. The plan binds the source of native dependencies, every approved semantic dependency and required external prerequisites. Destination IDs, a completed mapping and a prescribed topological order are absent. Proposed plans MAY carry unresolved decisions or blocked feature dispositions. Before construction or migration signing, execution SHALL independently validate the exact plan and its bound inputs, verify authorization, reject blockers and derive a valid prerequisite-respecting order from the augmented graph. Reject all blocking cycles, including self-loops. Any valid order is acceptable and recording it is optional. Validation SHALL check source closure, feature contracts, eligibility, record coverage and dependencies independently. Stale, modified, invalid or unauthorized plans SHALL trigger no migration signing.

## Resolution inventory and source consistency

**AF-011.** A resolution-inventory record is `{object: OID, type: ObjectType}`, keyed by object. The inventory SHALL contain exactly the (object, type) projection of all AF-026 OBJECT records, one per logical ID, including all out-of-scope IDs. The initial profile rejects any undiscoverable ID. The general projection also retains IDs excluded under a future disposition profile. Scope membership is derived from native closure. Out-of-scope payloads need no retention solely for prefix matching. This projected inventory, the scoped snapshot and the physical inventory have separate SHA-512 domains.

For the initial profile the operator SHALL establish and maintain source quiescence from ingestion through completion of execution. The utility SHALL leave the source untouched, including refraining from source locking to enforce quiescence. Validation and execution SHALL each recompute the source snapshot, resolution inventory and physical inventory commitments from independent source observations under DR-019. Any discrepancy in any of them invalidates the plan, including an unrelated out-of-scope inventory change. Execution SHALL abort on detected inconsistency or loss of quiescence and SHALL consume the exact validated source bytes through isolated capture or equivalent enforceable consistency. Matching observations cannot conclusively establish quiescence. Live migration and relaxed staleness policies are deferred.

Historical verification SHALL distinguish authentication of the recorded inventory, candidate completeness relative to that inventory, and completeness of capture against the actual historical environment. Independently rescan source regions and recompute candidate sets against the authenticated inventory if available. Establish historical capture completeness independently with sufficient evidence under the applicable policy, or disclose the gap and withhold claims that require it. A current scan of an evolving source is evidence about that scan's environment.

## Physical evidence and individual dispositions

**AF-026.** Commit the physical-inventory collection under AF-006–007 using `git-crypto-migrate/physical-inventory/v1`. Emit exactly one HEADER, then FILE records in raw path order, then OBJECT records in OID order. Count all records. Even an empty logical store requires the header and applicable file evidence. Use the closed branches below. Digests in this collection are SHA-512.

| Record | Fields |
| --- | --- |
| HEADER | `record: "HEADER", repository: RepositoryIdentifier, format: ObjectFormat, snapshot: Digest, inventory: Digest, inspection: PolicyRef, ordinary: PolicyRef, base_roots: [OID]` |
| FILE | `record: "FILE", path: Bytes, role: LOOSE/PACK/INDEX/METADATA, length: U64, digest: Digest` |
| OBJECT | `record: "OBJECT", object: OID, type: ObjectType, length: U64, frame_digest: Digest, enumerated: Boolean, lookup: FOUND/MISSING, base_reachable: Boolean, reachable: Boolean, copies: [Copy]` |

Match header identity, format, snapshot v2 digest and AF-011 digest to the plan source and inventory. The policy references select immutable, digest-checked specifications of the exact storage boundary, source layout, dependencies, evidence encoding, access interfaces, ordinary view, supported implementations and result interpretation. The inspection policy covers ordinary independent physical validation. The ordinary access policy covers Git discovery on a faithful view. Reject evidence dependent on reconstructed indexes, repaired storage or speculative interpretation. Bind all additional profile-required evidence through AF-010 prerequisites. Keep transient stage observations in AF-025.

FILE covers every original object container, pack index and other file relevant to format, storage or ordinary discovery, including redundant copies. Use unique, nonempty, repository-relative raw path bytes under the inspection policy. Require unambiguous literal component boundaries, no traversal or aliasing. These evidence names supply no access authority. Hash exact file bytes without framing. The complete path set commits presence and absence under the bound census rules. Require profile-defined accounting of directories, pack/index associations, non-object bytes and all dependencies. Reject an unrepresentable state.

A Copy is `{path: Bytes, offset: U64, length: U64, encoding: LOOSE/WHOLE/OFS_DELTA/REF_DELTA, base?: Extent}`. An Extent is `{path: Bytes, offset: U64}`. Require a nonempty copies array for each OBJECT, keyed by (path, offset), unique also across objects. Require positive in-bounds nonoverlapping encoded extents in the matching FILE, the full file for LOOSE and complete entries for PACK. Require base exactly for deltas, identifying the actual independently verified base occurrence. Reconcile all physical entries and indexes, reject unresolved or cyclic bases. Storage dependencies confer no native reachability.

OBJECT binds one logical native ID, type, uncompressed length and SHA-512 of the exact native Git frame under OC-001. Independently recompute the Git hash and this digest from each decoded copy, comparing frames byte for byte before consolidation. Require complete ordinary observations under RC-010. For initial-release plan and manifest evidence require `enumerated: true` and `lookup: FOUND` on every OBJECT. Require identical base_reachable and reachable values, independently checked against closure. Reject `enumerated: false`, `lookup: MISSING` or omitted discovery observations, including on unselected objects. Both reachability flags are false for objects outside scope. The general record grammar also describes false/MISSING for synthetic tests and a possible future separately qualified profile. MISSING denotes a completed ordinary negative lookup for this independently identified object. It cannot stand for unavailable evidence. Derive the two reachability flags from the [base and final closures](mathematical-model.md#physical-inventory-and-disposition). Validate all source OIDs in the declared format. Recompute the entire canonical collection and its projection during validation and execution. A repack, dropped index or changed discovery status can invalidate approval with unchanged snapshot and resolution digests.

**AF-027.** The initial profile requires the `dispositions` property in both plan and manifest with exactly the JSON array `[]` (zero items). Reject omission, null, non-array and nonempty values during artifact processing, including validation, execution and independent verification. Never default or silently clear this property. Independently require DR-039 equality and an empty decision domain. Require HEADER base_roots in unique source OID order, equal to the full source.scope.roots set, and check all their mapped images. If physical evidence cannot be completed, report a blocking ingestion failure without fabricating an inventory or executable plan. Canonical plan authorization and manifest signing bind the literal array even when scope is empty. Other disposition fields retain their own schemas.

The following general semantics describe the model for synthetic controls and a future separately qualified profile. They cannot authorize nonempty arrays in the initial release. An ObjectDisposition is `{object: OID, action: INCLUDE/EXCLUDE}`. Use full source OIDs in ascending order. Reject duplicate keys even for identical actions. Require a corresponding independently validated AF-026 OBJECT under the ordinary inspection contract. The HEADER base_roots set is in unique source OID order and records the model's ordinary explicit roots before disposition. Derive base scope also using the selected resolved refs in the plan. For an executable plan the disposition keys SHALL equal exactly the set of false/MISSING objects outside that base scope. An empty array is valid for execution exactly when that set is empty. Proposed incomplete decisions block validation.

Recompute the final root set as base_roots union every INCLUDE object. Compare it to source.scope.roots and independently reconstruct both closures, classification flags and the EXCLUDE disjointness check. Enforce DR-040 and AF-013 before authorization and repeat before execution. Each ID and its action are canonical plan content covered by AF-015. Changing either requires fresh authorization. The signed manifest repeats the exact individual records and inventory references. Check total mapping on the final closure, mapped INCLUDE roots and absence of any EXCLUDE source key in mappings, substitutions as selected targets or destination root derivations. Excluded IDs may still occur as repository candidates. No destination counterpart or global absence proof is implied for an excluded object.

## Recognition and transformation decisions

**AF-012.** Occurrence keys address original source bytes. A range is half-open and an occurrence requires positive length. Check `offset <= region_length` and `0 < length <= region_length - offset` before addition. This applies under the U64 range; ranges with unrepresentable endpoints are invalid. A `blob` admits only `content` (diagnostic), `commit` and annotated `tag` admit only `message` (substitution eligible), and `tree` admits neither selector. The annotated-tag region excludes its appended signature representation. Exact extraction and preserved provenance exclusions are governed by OC-006–OC-013. Native structural references use the native graph. Reject unknown or incompatible selectors, ambiguous extraction, invalid ranges and original-byte mismatches. Locatability alone confers no substitution authority.

| Collection | JSON record | Key |
| --- | --- | --- |
| recognition (RecognitionRecord) | `{occurrence: OccurrenceIdentifier, token: Bytes, repository_candidates: [OID], scope_candidates: [OID]}` | Occurrence |
| transformation-decision (TransformationDecision) | `{occurrence: OccurrenceIdentifier, action: PRESERVE/TRANSLATE/UNRESOLVED, target?: OID}` | Occurrence |

**AF-013.** Candidate arrays are sets in OID order. Apply DR-010–012 to the complete AF-011 projection for every eligible token through full width. Join candidates to AF-026 by OID for discovery and reachability. Scope selection never removes a repository candidate. In the general model this also applies to EXCLUDE and ordinary absence. The scope set SHALL equal the intersection of the complete repository candidate set with source scope. The decoded token SHALL exactly equal the selected source range. The recognition collection SHALL retain an individual record if and only if an eligible recognized occurrence has a nonempty in-scope candidate set. An empty repository candidate set and a nonempty repository set containing only out-of-scope candidates both produce no record. Every retained record includes both complete sets, including eligible out-of-scope matches. Independently rescan the applicable original regions and reject omitted required records, spurious records, incorrect sets and unauthorized decisions. Aggregate coverage SHALL distinguish examined and excluded regions even when the collection is empty. Strict inventory equality under AF-011 applies even when changes affect no retained records. A metadata occurrence with at least one in-scope candidate SHALL have exactly one decision. A zero in-scope occurrence is unconditionally preserved and SHALL have no decision record. Blob records SHALL have no decision record or dependency. The reviewer MAY preserve an automatic proposal. Only TRANSLATE requires and admits target, which SHALL be an in-scope candidate. UNRESOLVED blocks execution. Reject incompatible or overlapping substitutions in one original field. Replace each recognized hex token authorized for translation with all lowercase hex digits of the destination ID, without algorithm prefix unless a separately specified field grammar calls for it. Preserve surrounding bytes. The recognition specification defines detailed token and splice algorithms.

## Validation report

**AF-014.** A validation report SHALL provide these fields.

| Field | Type and meaning |
| --- | --- |
| `validator` | Tool. |
| `plan` | Plan ArtifactIdentifier. A report of this kind requires an identifiable canonical plan. Parse failures before identification are stage diagnostics. |
| `source_snapshot?`, `inventory_digest?`, `physical_digest?` | Independently recomputed SHA-512 Digests, omitted only when recomputation did not yield a value with the cause reported. |
| `policies` | Object `{validation: PolicyRef, trust: PolicyRef, authorization: PolicyRef, resources: PolicyRef}`. Authorization policy is an input to consistency checks. |
| `results` | [ObligationResult], keyed by `id`, as defined below. Validation policy SHALL identify the complete required check set, including schema/binding, source, unfiltered closure and affirmative DR-042 membership, physical discovery, dispositions, resolution, recognition, feature and dependency checks. |
| `diagnostics` | Diagnostic CollectionReference. |
| `conclusion` | VALID, INVALID, INDETERMINATE, or OPERATIONAL_ERROR. |

Use INVALID for established blocking invalidity, INDETERMINATE for insufficient evidence without established invalidity, and OPERATIONAL_ERROR for internal or operational failure preventing a completed validation. Record known check failures even when the validator stops in error. Report blockers via individual results and blocking diagnostics. VALID requires all mandatory checks accounted for and passing or established inapplicable. Validation reports need no signature and confer no authorization. Execution SHALL independently establish validity.

## Plan authorization evidence

**AF-015.** The authorization schema is `{plan: plan ArtifactIdentifier, authority: AuthorityIdentifier, mechanism: "SSHSIG", policy: PolicyRef, approved_at: Timestamp, key: KeyIdentifier}`, plus the artifact header. All fields are required. The record identifies the approver independently of the migration authority. Its signed plan binding covers AF-027, including the mandatory empty array. It grants no exception to DR-039–040. Any future profile admitting individual choices must require explicit operator approval of each action and authority under external policy. No separate unsigned list conveys approval. The detached SSHSIG signature under AF-008 is mandatory evidence and is supplied separately. The initial profile uses ECDSA P-384 under `git-crypto-migrate/authorization/v1`. Future versions MAY admit other authorized signature profiles.

Execution SHALL independently establish all of the following before invoking the migration signer or constructing migrated objects.

1. Validity of the exact plan and all its bound inputs including affirmative DR-042 assessment.
2. Authenticity of the canonical authorization record and detached signature.
3. Authorization of the approving authority, algorithm and actual key under the applicable external policy, with policy binding consistent with the plan.
4. Equality of the authorized plan digest and the exact canonical plan digest supplied for execution.
5. Independent consistency of all three source commitments and exact AF-027 disposition coverage with the approved plan.
6. Satisfaction of all applicable construction prerequisites, including this stage’s mandatory RC probes and isolated OC-017 namespace preflight.

The migration signer SHALL remain uninvoked if any gate fails. Signing the authorization record is a separate operation and authenticates the approval statement. A correctly signed invalid plan remains ineligible for execution. The independent verifier SHALL check the signature, exact plan binding and applicable external authorization using public evidence. External policy MAY impose separation of duties. A single appropriately authorized key MAY serve all the relevant roles.

## Migration manifest

**AF-016.** The manifest SHALL be stored external to the mapped object graph, have a valid detached signature and contain the following properties.

| Field | Logical type and constraints |
| --- | --- |
| `producer` | Tool. |
| `plan`, `authorization` | ArtifactIdentifiers of plan and authorization respectively. Authorization SHALL bind the same plan and satisfy external policy. |
| `source`, `destination` | Snapshot each. Source equals plan source. Destination matches intended repository and format, and its scope follows from mapped roots and refs. Its actual HEAD SHALL match the authorized intent and the applicable preserved or administrative relationship. |
| `inventory`, `physical`, `dispositions` | Same types and exact values as AF-010. Require `dispositions: []` even if both inventories have no logical objects. |
| `head_intent` | HeadIntent identical to the plan. Source and destination snapshots contain original source HEAD and actual destination HEAD respectively. PRESERVE indicates a mapped HEAD and CONFIGURE dispositions indicate administrative configuration. |
| `provenance_identity` | Object `{name: Text, email: Text}`, restricted byte-for-byte by OC-010 and attributed to the manifest authority under external policy. Use these bytes and migrated_at to reconstruct each inserted block at the position specified by OC-011. |
| `authority`, `key`, `migrated_at` | AuthorityIdentifier, KeyIdentifier and Timestamp respectively. Compare authority and time with declared provenance under applicable profile. |
| `profiles` | Object `{objects: ProfileRef, git_signature: ProfileRef, artifact_signature: ProfileRef, historical_signatures: [ProfileRef]}`. Profile set keyed by (id, version). Record actual profiles and check against plan. |
| `features` | [FeatureDisposition], keyed by feature. Report actual authorized dispositions. |
| `object_mapping`, `ref_mapping`, `substitutions`, `historical_signatures`, `diagnostics`, `findings` | CollectionReferences of kinds object-mapping, named-reference-mapping, applied-substitution, historical-signature, diagnostic and remediation-finding respectively. |
| `coverage` | [Coverage], keyed by check. Disclose limitations and include functional limitations under DR-029. |
| `validation?` | A pre-execution validation-report ArtifactIdentifier, if cited. It SHALL bind the same plan. |

Require profiles.objects equal to plan.codec_profile and enforce its bound conformance policy. Record construction accounting under coverage check `construction-cleanliness` with extent and result. Require complete successful DR-043 finalization for a completed migration manifest. This signed assertion cannot substitute for independent verification or bind a subsequent report. The plan additionally binds recognition, preservation decisions and prerequisite policies. The manifest SHALL record applicable recognition coverage in its coverage field. It binds applied substitutions directly and SHALL use the same historical signature collection content as the approved plan. AF-018 governs any change to the approved historical signature evidence. The manifest gives no assurance of correctness without independent verification.

**AF-017.** Mapping and application records use these keys and schemas.

| Collection | JSON record | Key |
| --- | --- | --- |
| object-mapping | `{source: OID, destination: OID, type: ObjectType}` | Source |
| named-reference-mapping | `{source: Ref, destination: Ref}` | Source name bytes |
| applied-substitution | `{occurrence: OccurrenceIdentifier, token: Bytes, source_target: OID, destination_object: OID, destination_target: OID, replacement: Bytes}` | Occurrence |

Under DR-043 compare the complete independently established destination inventory to the mapping range and require exactly mapped refs plus authorized administrative HEAD where applicable. Later apply AF-020. Object mapping SHALL be total over source scope, injective, surjective onto destination scope, and type-preserving. Check both key spaces before accepting a keyed representation. Derive native edge mappings from vertex mappings and exact native labels, positions and relationships. Ref records SHALL cover each selected name exactly once on each side, equal the corresponding scope records, preserve name, kind and symbolic target, and resolve to mapped objects or preserve UNBORN exactly. Administrative HEAD SHALL have no mapping record and SHALL be verified against the plan and actual committed HEAD. Additional roots SHALL map exactly. The initial profile maps all ordinary explicit roots. The general rule also covers every INCLUDE object in a future qualified profile. Enforce AF-027 against mapping keys and applied substitutions. Applied substitution records SHALL cover exactly TRANSLATE decisions, repeat the authoritative original token, resolve targets and containing objects through the mapping, and encode exactly the required replacement bytes. The verifier SHALL derive and check all destination bytes, including unchanged spans, under the codec, splice, provenance and signature profiles.

**AF-018.** Historical-signature records are `{source: OID, classification: UNSIGNED/SIGNED/MALFORMED/UNSUPPORTED, signatures: [SignatureObservation]}`, keyed by source and covering every scoped commit and annotated tag plus any other scoped object with detected signature structures under the applicable profile. A SignatureObservation has `{ordinal: U64, location: ByteRange, layout: Text, algorithm?: Text, signer?: AuthorityIdentifier, key?: KeyIdentifier, outcome: INVALID/VALID_UNTRUSTED/VALID_TRUSTED/UNVERIFIABLE, disposition: PRESERVE/REPLACE/BLOCKED, reason?: Text}`. The array is in zero-based contiguous ordinal order determined by the signature profile. Location addresses the original raw object payload and has positive length and checked bounds. UNSIGNED requires an empty array, SIGNED requires one or more records. MALFORMED or UNSUPPORTED MAY have no individually recoverable records and SHALL block affected scope under the initial profile. Apply OC-012–OC-013 to admitted layouts and classify unsupported or malformed representations separately from verification outcomes. Individual blocked dispositions prevent execution. Omit algorithm, signer or key only when inapplicable or unavailable under the historical profile. A missing value due to unavailable evidence or an UNVERIFIABLE result requires a reason. Verify layout, outcomes, trust and authorized dispositions independently, including signed mergetag detection. Exact layouts, key schemes outside AF-003 and historical evidence requirements belong to the signature profiles.

Execution SHALL use the historical evidence bound by the plan. Any change to a classification, observation, outcome or disposition requires a revised plan, independent validation and new digitally signed authorization, even if destination semantics would be unchanged. For example, a change from UNVERIFIABLE to VALID_TRUSTED before execution requires these steps. The manifest SHALL bind the same canonical historical signature collection contents as the approved plan. A later verifier MAY acquire additional public evidence and report new findings without changing the original plan or manifest or attributing the new evidence to migration time. It SHALL disclose contradictions with authenticated original assertions under applicable verification policy. Detailed treatment of later evidence and historical trust-policy changes remains deferred to the signature and independent verification profiles.

## Independent verification report

**AF-019.** An ObligationResult is `{id: Text, outcome: PASS/FAIL/INDETERMINATE/NOT_APPLICABLE, reason: Text}`. PASS establishes satisfaction, FAIL establishes non-satisfaction, INDETERMINATE identifies insufficient evidence, and NOT_APPLICABLE records an independently established inapplicability with explicit justification. Applicability SHALL be evaluated by the verifier independently of migration assertions.

| Field | Logical type and constraints |
| --- | --- |
| `verifier` | Tool. |
| `supplemental_inputs` | Array of `{role: Text, digest: SHA-512 Digest}` keyed by role under AF-028. Include the empty array when all inputs are otherwise bound. |
| `manifest`, `plan` | Manifest and plan ArtifactIdentifiers respectively. Bind the evaluated inputs, including when claimed identities cannot be authenticated. |
| `specification` | ProfileRef with `id: "git-crypto-migrate/transformation-verification/v5"` and `version: "5"`, identifying the criterion registry and acceptance condition in this specification. |
| `objective` | `construction`, `exact` or `historical`. |
| `inventory_digest?`, `physical_digest?` | Independently checked collection digests. Report any missing value and cause. Use coverage entries keyed by `recorded-inventory` and `historical-census` to distinguish the two claims under VR-024. |
| `source_snapshot?`, `destination_snapshot?` | SHA-512 Digests of the independently evaluated snapshots. Omit a value only if unavailable, with cause recorded. |
| `policies` | Object `{verification: PolicyRef, trust: PolicyRef, authorization: PolicyRef, resources: PolicyRef}`. |
| `results` | [ObligationResult], keyed by criterion ID (`VR-NNN-NN`). Include exactly one result per mandatory T criterion in the applicable specification and policy for a completed evaluation. External policy SHALL preserve mandatory specification criteria. The verifier derives this set and determines applicability independently. Manifest assertions cannot select or waive criteria. An incomplete result set precludes VERIFIED. For a completed evaluation record unresolved applicability as INDETERMINATE. For interrupted evaluation preserve available results in any deliverable error report. |
| `diagnostics` | Diagnostic CollectionReference. Includes unavailable evidence and operational causes. |
| `coverage` | [Coverage], keyed by check. Includes retention limitations and delimits each claim. |
| `findings` | [ObligationResult], keyed by id, for narrower labeled transformation claims. These SHALL be independently checked with reasons stating their precise scope. |
| `qualification_findings?`, `execution_findings?` | [AssuranceFinding] each, keyed by criterion ID. Omit when not reported. These are separate optional claims and have no effect on transformation acceptance. |
| `conclusion` | VERIFIED, NOT_VERIFIED, INDETERMINATE or OPERATIONAL_ERROR. |

An AssuranceFinding is `{id: Text, outcome: PASS/FAIL/INDETERMINATE/NOT_APPLICABLE, reason: Text, evidence: [Text]}`. Use a Q criterion for qualification and an E criterion for execution. Evidence entries uniquely identify supporting materials or observations under the applicable policy and are ordered as a text set. Qualification reasons SHALL identify the evaluated implementation, version and applicable configuration or environment.

Apply the [VR-025 precedence and completion rules](verification-requirements.md#positive-completion). Under the [formal transformation acceptance condition](mathematical-model.md#transformation-verification-acceptance), VERIFIED requires a complete set of mandatory results, every applicable one PASS, and independently established inapplicability for the rest. NOT_VERIFIED requires an established applicable mandatory failure. INDETERMINATE applies in the absence of such failure when missing evidence, results or unresolved applicability preclude success. OPERATIONAL_ERROR classifies an internal or operational verifier failure preventing completion. Preserve established failures in its results. An optional detached verification attestation may accompany a completed report. It authenticates attribution and conclusions under AF-008. It changes neither the criteria nor the evidence needed to establish them. Verification SHALL require only public evidence and no signing access or original migration executable. Human-readable reports SHALL state that VERIFIED covers the declared transformation and objective. Utility qualification, original operational compliance and functional equivalence are outside that conclusion.

**AF-028.** Apply the following completion contract to verification producers and consumers, including calls without persistent output.

1. Establish the expected invocation and claim independently of the result. Match AF-019 fields and AF-022 dependencies to the exact evaluated inputs, including construction evidence under AF-020 when applicable, approval and manifest, repository identities and formats, authorized roots and scope, both evaluated snapshots, all three source commitments, objective, historical claim limits, external policies and trust material. Require all applicable bindings for VERIFIED. Under the selected immutable verification policy assign a unique stable role to each additional input affecting the decision that lacks a transitive binding, including detached evidence, external mappings and historical observations. Bind each by SHA-512 of its exact bytes under a policy-defined unambiguous representation. Check the complete role set independently. Reject ambiguous roles, substitutions and unsupported representations. Record missing inputs and reasons in non-success reports. Never invent unavailable required fields. Where even the required report identifiers or policies cannot be represented, a documented invocation error may be delivered without claiming an AF-019 artifact.
2. Treat all intermediate bytes and conclusions as provisional. Before release finalize mandatory evidence and diagnostic collections, check counts, ordering, coverage, digests and references, finish required serialization and validate the actual outgoing result against the sealed evaluation. Check required writes, flushes, closes and delivery operations for errors including short writes and space exhaustion. A failure after checks pass still prevents success. If possible deliver a separately complete OPERATIONAL_ERROR with established results and limitations. If the required schema or delivery cannot be completed, there is no completed report. Never expose an intermediate positive decision as a success signal. Never promote a fragment.
3. Require a trusted completion indication bound to the same invocation, exact result and required outputs. For a process require normal termination with the documented matching exit status and complete matching output. For an in-process call require an explicit successful handoff of the finalized result and consistent status. A structured in-memory result may carry the equivalent AF-019 facts without a file. Canonicalize any artifact used for interchange or attestation. A failed call without a valid conclusion may signal operational failure only. Consumers SHALL independently check this binding and consistency before accepting any conclusion. Neither exit status, a log line, a valid-looking file nor a report digest alone suffices.
4. Start each attempt with no accepted result. Use a fresh controlled channel or equivalent association, for example a request-specific private output location and checked final report identity returned to its caller. If a path is reused, exclude previous and concurrent output even on failure before the first write. Protect against aliasing and substitution through consumption. Interruption, inconsistent signals, lost handoff or unresolved finalization leave no consumable conclusion for that invocation. No particular durable log, rename, transaction or persistent invocation identifier is required.
5. A previously completed report remains evidence about its bound observation only. To claim current verification perform a fresh exact evaluation. Historical verification also requires its own completed evaluation for the requested historical claim. A detached AF-008 attestation may authenticate only the exact completed report under its own authorized role. Check its binding and all relied-on collections before attribution. It supplies no freshness, proof of current invocation, missing evidence or upgrade of conclusion. Reject invalid or missing requested attestations for that separate claim. Failure of optional attestation after completion leaves the underlying completed result unchanged.

**AF-020.** Construction verification includes exact verification plus DR-043. Require AF-019 coverage keyed by `construction-cleanliness` for every objective, identifying observation, extent, limitations and whether assessed. Bind the complete independent construction observations under AF-028 supplemental roles where not already bound. Require policy-defined unambiguous bytes covering repository and format, observation identity and stable capture, inspection and access profiles, container, index, file, extent, dependency and copy accounting with frame and file digests, discovery and retrieval results, complete ref evidence and actual HEAD. Compare against actual checked storage and refs. AF-026 remains source-only. A snapshot, mapping, digest or prior result alone cannot establish absence of extras. Exact verification evaluates current selected destination refs, actual destination HEAD and closure with mapped additional roots. Historical verification reconstructs authenticated historical ref, HEAD and root records and recomputes closure and commitments with available physical objects independently of current tips. Distinguish those observations explicitly. Reports SHALL disclose unavailable source or destination objects, physical census, disposition, prior resolution or authentication evidence, and evidence retention limitations. Later exact and historical objectives impose no continuing whole-store equality. Neither establishes past cleanliness. Any separate retrospective cleanliness finding requires independent contemporaneous evidence sufficient to repeat VR-004-02 including complete original bytes and proof of boundary and timing. Withhold it and disclose gaps on evidence loss. Later changes fall outside historical claims. An external manifest does not keep unreachable Git objects alive. Neither archive creation nor source or destination republication is required.

## Remediation report

**AF-021.** The schema is `{producer: Tool, manifest: manifest ArtifactIdentifier, verification?: verification-report ArtifactIdentifier, destination_snapshot: SHA-512 Digest, findings: remediation-finding CollectionReference, coverage: [Coverage]}`, plus the artifact header. Authenticate the manifest before attributing its destination snapshot. Check equality with that commitment and consistency with any cited verification report. Coverage is keyed by check.

A remediation-finding record is `{sequence: U64, code: Text, nature: Text, occurrence?: OccurrenceIdentifier, relationship?: Text, source?: Location, destination?: Location, original_ids: [OID], mapped_ids: [OID], ambiguity?: Text, coverage: [Coverage], conformance?: ConformanceFinding}`. Sort by contiguous zero-based sequence, as for diagnostics. Code is a stable diagnostic identifier. Supply occurrence and/or relationship when applicable and corresponding locations and identifiers where established. Include ambiguity and coverage limits when present, with coverage keyed by check. The nature describes a potential problem. Apply AF-009 evidence and disposition rules to conformance, with applicable guidance and attribution through corresponding manifest diagnostics by code, rule and object for reported migration findings. This report cannot represent failed ingestion. Determining the appropriate remediation requires separate analysis. The report grants no authority to change, commit, sign or publish remediation.

## Runtime capability report

**AF-025.** Each applicable stage SHALL finalize and emit a canonical runtime-capability-report artifact before stage success and SHALL emit one on failure whenever possible under DR-038. Its schema is an object with `{producer: Tool, stage: PLAN/VALIDATE/EXECUTE/VERIFY/REMEDIATE, executables: [ExecutableObservation]}` plus the header. The array is keyed by (path, profile.id, profile.version, dependency). Record each attempted external dependency. Identify revised RC-005 profiles distinctly and separate physical access, rejection and admitted transformation results in probe reasons. ExecutableObservation is `{path?: Bytes, dependency: Text, version?: Text, build?: Text, digest?: SHA-512 Digest, profile: ProfileRef, environment: [EnvironmentObservation], results: [CapabilityResult], limitations: [Text]}`. Where path is unavailable use the empty byte sequence for key comparison only. Path is the actual resolved native path in the path byte encoding identified in environment. Digest is SHA-512 of exact executable bytes, without framing. Required facts unavailable at a gate SHALL be evidenced by an explicit limitation. EnvironmentObservation is `{name: Text, value: Text}`, sorted uniquely by name. Record relevant controlled environment facts without secrets. CapabilityResult is `{id: Text, outcome: PASS/FAIL/INDETERMINATE/NOT_APPLICABLE, reason: Text}` keyed by RCT identifier or applicable profile-specific probe identifier. Justify inapplicability and omissions due to failures. Stage success requires independently established success of every applicable mandatory capability probe. Preserve individual failures. Emission may use a controlled transient channel. These reports are separate operational evidence, with no signature requirement and no mandatory artifact dependency. They confer no authority and SHALL NOT substitute for independently establishing local capabilities.

## Dependencies and safe processing

**AF-022.** The following arrows run from consumers to bound inputs. Brackets indicate optional inputs. Each CollectionReference adds a required edge to its collection bytes, including empty collections.

```text
plan          -> source snapshot, resolution and physical inventories, dispositions,
                 recognition, decisions,
                 historical signatures, diagnostics, policies, declared prerequisites
validation    -> plan, validation policies, available recomputed commitments
authorization -> exact canonical plan, authorization policy
manifest      -> plan, authorization, source and destination snapshots,
                 both inventories, dispositions, manifest collections, [validation]
verification  -> manifest, plan, policies, evaluated commitments when available,
                 supplemental inputs, report collections
remediation   -> manifest, destination snapshot, findings, [verification]
```

Source availability and quiescence, successful independent plan validation and authorization, applicable local runtime tests and representability preflight, external trust and construction prerequisites are operational gates. Verification binds the applicable codec and HEAD policy through the plan and manifest and uses only its local capability results. They cannot be discharged solely by a digest edge. Detached authorization and manifest signatures are required evidence over completed artifact bytes. Runtime reports have no back-edge into the plan or migration manifest. A verification report signature is optional. Prohibit self-reference, cycles through explicit prerequisite artifacts and back-edges from the manifest to a report that evaluates that manifest. Historical or external evidence references SHALL resolve acyclically under their applicable contracts.

**AF-023.** Treat every artifact, record, locator, historical byte and diagnostic string as hostile. Apply duplicate-name and duplicate-key rejection, strict decoding and version dispatch before granting claims. Check expected kind, schema, role, policy, scope and digest at each binding to prevent substitution and downgrade. Reject parser discrepancies, overflows, missing evidence, ambiguous locators and ordering errors. Never grant execution or modification authority from data. For check-to-use consistency, consume immutable checked captures or use an equivalent enforceable method that prevents switching bytes after verification, including when streaming. Enforce checked representation, byte, count, depth, traversal, candidate, scan, parser and invocation bounds and applicable operational budgets under DR-038. Handle exhaustion and failed delivery under DR-038 and AF-028. Partial diagnostic coverage requires policy permission and explicit limits. Mandatory incomplete evidence or checks preclude success.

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
{"approved_at":"2000-02-29T23:59:59Z","authority":{"scheme":"example","value":"reviewer"},"key":{"fingerprint":"sha256:0101010101010101010101010101010101010101010101010101010101010101","key_algorithm":"ecdsa-sha2-nistp384","scheme":"openssh-public-key-blob"},"kind":"git-crypto-migrate/authorization/v4","mechanism":"SSHSIG","plan":{"digest":"sha512:00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000","kind":"git-crypto-migrate/plan/v4","schema_version":"4"},"policy":{"digest":"sha512:00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000","id":"example","version":"1"},"schema_version":"4"}
```

Authorization artifact B is A with the exact ASCII substring `2000-02-29T23:59:59Z` replaced by `2000-03-01T00:00:00Z`.

Each input to SHA-512 is the listed 8-byte hex length, immediately followed by the ASCII expansion of the purpose and its version in the registry, immediately followed by the indicated bytes. For example the complete framed inventory domain in hex is `000000000000002a6769742d63727970746f2d6d6967726174652f7265736f6c7574696f6e2d696e76656e746f72792f7631`. Output is lowercase hex.

| Domain suffix | Length (hex) | Payload | Expected SHA-512 |
| --- | --- | --- | --- |
| resolution-inventory | `000000000000002a` | Empty | `2d9543b2ba8f9c525e11f845694fa69c094453bb493b7ce58a3b3d9454583a3b0c30e56f596baf5586fda891b169b07c2535219f25f238ad803e33244f5176c8` |
| resolution-inventory | `000000000000002a` | I1 + LF | `98dfc191783dde35d77da4ede4612001ebdca0335bb44076c2f3c4d161d01b072f368a985021853ef6c4f50422e6087e5a44b536c9c81f4a3a6ecb7aeab98d21` |
| resolution-inventory | `000000000000002a` | I1 + LF + I2 + LF | `eb6cc73fea00d6d03855e62fd3ae5e915a21558983e6f8965b8c05867ef943edd18f42468b49326cde6d1079692aeab3e4cfa4ff7c80cf29e75d2b80affef1da` |
| object-mapping | `0000000000000024` | Empty | `2d9771ec4c5716ec2c75ff4dd830d34f26ec3ac8077d7cfa72f91542515ca83cd1f1986901746dc38a32de708ebeaef5d1d051a7062f1d0cb3446544af49ec51` |
| object-mapping | `0000000000000024` | M1 + LF | `426e524e191433a1e051230c200e13102f0e4b2a6a2079c8bed95ed6c07731afc65a466f1e6f5b2b7554e409adebfc067f93b319a6aa731041e3b091fd7d4103` |
| authorization | `0000000000000023` | A | `f03bd931ca63f7ab6213d55adbfe00c8f8e60d17c9d7272b4d9251b03f9568f4a3704baa3cada75c2040c291ee0fb6b166cee32f8819b90666392c58908849b6` |
| authorization | `0000000000000023` | B | `d96c50e54684a0b645d4d74d79f73468c51e97c40d215e736d0249ac21412ca6b6166dc6ef8a55f472dac81709e076ce8dd49e8d45fc41f9b3e1f62cfe8abf1a` |

The empty stream is valid for collections with zero expected records. For an empty repository AF-026 still requires HEADER and applicable FILE records. Reject a zero-count physical-inventory, a v3 plan presented under a v4 authorization, any missing or nonempty initial disposition array, or an OBJECT with false/MISSING even when the two inventories agree on the ID. General-model controls also reject duplicate disposition IDs, collective actions or a manifest that drops an excluded object. In the table, empty inventory and empty mapping isolate domain separation on identical payloads. An I1 record with final LF removed, replaced with CRLF, or followed by an additional LF SHALL fail. I2 followed by I1 fails ordering, and I1 twice fails uniqueness. A reference to I1 with count `"2"`, or with the empty inventory digest and count `"1"`, fails. A missing referenced decision collection prevents plan validity even with an expected count of zero.

For a seven-byte commit message `abcdef0`, offset `"0"` and length `"7"` with `message` address the full token. Reject length `"0"`, offset `"1"` with length `"7"`, or offset `"18446744073709551615"` with length `"1"`. Reject commit `content`, tree `message`, and unknown selector `subject`. Reject a record with an empty in-scope set and detect any omitted required record by rescanning. Reject a TRANSLATE target outside the recorded in-scope set, a scope candidate absent from the repository set, a decision on a blob occurrence, and overlapping approved edits. Verify emitted IDs and token bytes against actual evidence. Reject authorization with a missing detached signature, correct fingerprint and incorrect declared public-key algorithm, or an otherwise valid signature under an unauthorized key or algorithm. Reject a manifest prerequisite on its own completed verification report and a manifest containing its own signature property.

Accept a diagnostic v3 NONCONFORMING/BLOCKED for a scoped duplicate name with source-only evidence and complete root attribution. With independently established disjoint scope use NONBLOCKING and empty affected sets. Reject PRESERVED, a fictitious destination, missing attribution, a v2 collection even when empty, or a scoped defect labeled NONBLOCKING. Reject a v4 verification report or omitted construction criterion for v5 acceptance.

### Snapshot v2 and unborn HEAD vectors

Canonical Ref JSON for unborn HEAD naming ASCII `refs/heads/main` is `{"kind":"symbolic","name":"SEVBRA==","resolution":"UNBORN","target":"cmVmcy9oZWFkcy9tYWlu"}`. Reject a `resolved` property on this branch, UNBORN on any other name, or an existing target branch.

Let F denote the exact frame function in the mathematical model and U the eight-byte big-endian count. Let H(t) = F(HEAD) || F(symbolic) || F(empty) || F(t), where the strings are ASCII and empty is zero bytes. P = F(git-crypto-migrate/snapshot/v2) || F(sha1) || U(0). Hash exactly the following inputs, with no added terminators.

| Vector | Scenario | Exact framed input | Expected SHA-512 |
| --- | --- | --- | --- |
| S1 | Selected unborn HEAD, empty object scope | `concat(P, U(1), H(refs/heads/main), U(0), H(refs/heads/main))` | `c6fa0190d02041a175b74f816ac67348403484f08f68ee7792811f54cc17bd94752012c4e14bb727c39926dd65ba137c446a7bf3e0f365617069bd23b8c7a930` |
| S2 | HEAD outside mapping, empty object scope | `concat(P, U(0), U(0), H(refs/heads/main))` | `28ddf2041b73b309a83ce3a840227d0e9101730812a45bd81c2cc91293319fec5efac7c59315dafeba81149364d2c57c6a5abad0de02632585354f78d83e5bca` |
| S3 | As S2, with unborn target refs/heads/other | `concat(P, U(0), U(0), H(refs/heads/other))` | `2338448231eb16c00099f94e589872d8af9b41a97d06cac5927cac03ba9b5e3b293f6def303b0611a2ce91fee74f34559688f0c5b057868e7a202eb052388820` |

S2 and S3 have identical empty ref and object mappings. Changing administrative HEAD changes the commitment. S1 binds selected membership as well as actual HEAD.

## Traceability and remaining dependencies

| Detailed requirements | Architectural requirements | Verification and proposed tests |
| --- | --- | --- |
| AF-007, AF-009–010, AF-014–017, AF-019–021, AF-024–025, AF-028 | DR-003, DR-035–036, DR-042–043 | VR-004, VR-018, VR-020–021, VR-023–025, VT-031, VT-039–041 |
| AF-001–AF-006 | DR-002, DR-005, DR-009, DR-020, DR-031, DR-038 | VR-002, VR-006, VR-012, VR-018, VR-022; VT-005, VT-009, VT-013, VT-027 |
| AF-007–AF-008 | DR-014–DR-017, DR-019–DR-023, DR-032–DR-034 | VR-003, VR-010–VR-014, VR-019; VT-006, VT-007, VT-009, VT-012, VT-013, VT-022, VT-023 |
| AF-009–AF-011 | DR-001–DR-006, DR-008, DR-013, DR-019, DR-024–DR-028, DR-037 | VR-001–VR-003, VR-009, VR-015–VR-017, VR-019; VT-004, VT-008, VT-011, VT-016–VT-020 |
| AF-012–AF-013 | DR-009–DR-013, DR-016 | VR-006–VR-010, VR-017; VT-002–VT-005, VT-010, VT-015, VT-021 |
| AF-014–AF-015 | DR-003–DR-004, DR-029, DR-031–DR-035 | VR-002, VR-009, VR-014, VR-018–VR-020; VT-008, VT-014, VT-022, VT-024, VT-029 |
| AF-016–AF-018 | DR-006–DR-009, DR-011, DR-014–DR-029, DR-034 | VR-003–VR-013, VR-015–VR-019; VT-001, VT-002, VT-006, VT-007, VT-009, VT-010, VT-012, VT-017–VT-021, VT-028–VT-029 |
| AF-019–AF-021 | DR-021–DR-023, DR-029–DR-031, DR-033–DR-038 | VR-013–VR-014, VR-017–VR-022; VT-012, VT-014, VT-021, VT-023–VT-027, VT-030 |
| AF-022–AF-024 | DR-001, DR-004–DR-005, DR-019–DR-023, DR-031, DR-035–DR-038 | VR-001–VR-004, VR-012–VR-014, VR-017–VR-022; VT-008, VT-009, VT-011, VT-013, VT-016, VT-022–VT-027 |
| AF-026–AF-027 | DR-004, DR-006, DR-010–012, DR-019–022, DR-037, DR-039–040 | VR-003, VR-007, VR-017, VR-024, VT-036–037, RCT-015 |
| AF-028 | DR-021–022, DR-031, DR-035–038, DR-041 | VR-014, VR-018–019, VR-022, VR-025, VT-038 |
| AF-025 | DR-002, DR-004–DR-005, DR-022, DR-031, DR-034, DR-038–040 | VR-023–024, VT-035–036, RCT-001–RCT-015 |

Remaining specifications cover the [runtime interoperability investigations](runtime-capability-requirements.md#outstanding-investigations), remaining feature contracts, token recognition and blob coverage, historical signature profiles and tag boundaries, SSHSIG interoperability, policy document bindings, trust and key authorization, historical environment evidence and later verification evidence policy, execution isolation and finalization, complete resource defaults, CLI and exit statuses, external repository mapping, remediation algorithms and AI integrations. The diagnostic code registry and exact profile/policy identifiers depend on those specifications. Provisional schema examples and vectors do not constitute implementation acceptance testing.
