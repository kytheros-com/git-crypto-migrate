# Design requirements

SHALL denotes a mandatory requirement, SHOULD a recommendation, and MAY a permission. Requirement IDs are stable. The [mathematical model](mathematical-model.md) defines the structural invariants. The [verification requirements](verification-requirements.md) define acceptance and traceability.

## Repository boundary and workflow

<a id="dr-001"></a>
**DR-001.** The Python utility SHALL accept an existing, accessible Git repository and construct a separate destination. It SHALL leave source objects, refs, configuration, index, working tree, and ancillary repository state untouched on every path, including failure. It SHALL reject source/destination aliasing and prevent indirect writes through shared stores, links, or Git environment settings.

<a id="dr-002"></a>
**DR-002.** The initial transformation profiles SHALL be SHA-1 → SHA-1, SHA-1 → SHA-256, and SHA-256 → SHA-256, each with signature migration. Object-format codecs and signing mechanisms SHALL be replaceable at defined interfaces. The utility SHALL use Git plumbing and established cryptographic tooling for Git and cryptographic operations.

<a id="dr-003"></a>
**DR-003.** The utility SHALL provide distinct ingestion, validation, execution, and independent verification stages. The provisional commands are `git-crypto-migrate plan`, `git-crypto-migrate validate`, `git-crypto-migrate execute`, and `git-crypto-migrate verify`. Ingestion SHALL emit a machine-readable plan for independent review and editing. Validation SHALL resolve refs, check scope and approved exceptions, and evaluate construction dependencies. Ambiguities, unsupported transformations, and blocking cycles SHALL return the plan to review without authorizing execution.

<a id="dr-004"></a>
**DR-004.** Execution SHALL consume the exact validated plan revision, confirm its source binding before construction, require a valid dependency order, and run without interactive prompts. It SHALL distinguish incomplete output, constructed output, and verified output. Publication is the operator's responsibility. Plan validity alone SHALL confer no verified status.

<a id="dr-005"></a>
**DR-005.** All stages SHALL treat repositories, plans, and manifests as hostile data. Source-controlled scripts, build systems, hooks, filters, and other repository-supplied executable content SHALL never run. Tools SHALL be invoked in a controlled environment with explicit command arguments, configuration, and trust inputs. Reads SHALL use the underlying object data without automatic fetching, replacement-object substitution, or history grafting. Unsupported or inconsistent inputs SHALL fail closed.

## Scope and preservation

<a id="dr-006"></a>
**DR-006.** The plan SHALL enumerate the selected named refs and any explicit additional object roots, and define the object scope by local native closure of those roots. It SHALL record direct tips without peeling annotated tags. Any admitted symbolic ref SHALL retain its symbolic target name and resolved tip, and its target SHALL fall within scope. Missing objects, unresolved source refs, and unsupported ref kinds or repository features SHALL block the affected scope. Semantic references alone SHALL add no objects to scope.

<a id="dr-007"></a>
**DR-007.** The utility SHALL construct a type-preserving bijection over the declared object sets and preserve every local native edge and its labels, multiplicity, and position. It SHALL preserve tree entry names as bytes, modes, and order, and preserve parent order and named-ref names and relationships. Validation SHALL reject malformed, unsupported, or unresolved native references. Tree serialization SHALL encode translated identifiers in the destination format.

<a id="dr-008"></a>
**DR-008.** Every blob SHALL retain its exact contents, including symlink targets, binary data, source code, documentation, and signed material. External references such as Gitlinks SHALL be represented separately from local object edges. Each SHALL have a supported, explicitly validated disposition. A Gitlink conversion SHALL require evidence binding the external source target to an external destination commit in the destination format. An unresolved or unsupported disposition SHALL block execution. Local resolution of an equal identifier SHALL confer no external evidence.

<a id="dr-009"></a>
**DR-009.** The utility SHALL preserve author, committer, and tagger fields byte-for-byte, including identity, timestamp, and timezone representation. It SHALL preserve the order and bytes of other fields and message text except for the specified structural translation, approved semantic substitutions, provenance insertion, and explicitly supported signature handling. Unclassified structures whose meaning or format cannot be preserved SHALL block execution.

## Semantic references and construction

<a id="dr-010"></a>
**DR-010.** The initial recognition policy SHALL examine supported commit and annotated tag message text and any additional metadata fields explicitly admitted by a versioned policy. It SHALL recognize maximal ASCII hexadecimal runs, compare case-insensitively, and consider runs of the exact source identifier width and prefixes shorter than that width with at least the configured minimum length (initial default seven). Longer runs SHALL be left intact. Candidates SHALL be eligible scoped objects under the recorded policy. Zero matches SHALL preserve the original text. A single match SHALL be treated as a probable reference. Unique resolution establishes identifier matching only. Authorial intent remains uncertain.

<a id="dr-011"></a>
**DR-011.** Ambiguous occurrences SHALL include the original token, source object, field, byte range, context, and candidate identifiers. The reviewed plan SHALL select a candidate or explicitly preserve the original bytes. The plan and manifest SHALL record the recognition policy, version, eligible set rule, parameters, substitutions, and approved exceptions, including approved preservation of uniquely resolved occurrences. Substitutions SHALL resolve unambiguously in the destination. The initial policy SHOULD use full destination identifiers. An approved substitution SHALL preserve the commit's subject paragraph boundaries and all unedited subject bytes.

<a id="dr-012"></a>
**DR-012.** The utility SHALL scan eligible text blobs and report uniquely resolved occurrences with source blob ID, original token, source target, destination ID, and file locations where available. It SHALL preserve locations across shared blobs and SHOULD scan each distinct eligible blob once. Binary blobs SHALL be excluded by default. The versioned classification and encoding policy SHALL be specified before implementation.

<a id="dr-013"></a>
**DR-013.** Validation SHALL build an augmented dependency graph using native dependencies and metadata substitutions whose replacement needs a destination identifier. It SHALL report every cyclic strongly connected component, including singleton self-loops, with supporting occurrences and native edges. A reviewed decision MAY preserve selected semantic text, eliminating the corresponding construction dependencies. Native edges SHALL remain intact. Blob findings SHALL create no construction dependencies.

## Provenance and signature policy

<a id="dr-014"></a>
**DR-014.** Every destination object SHALL have exactly one authenticated source association within a migration. Commits and annotated tags SHALL carry their immediate source identifier in the newly signed bytes, independently of signature generation randomness. The signed manifest SHALL cover all objects and SHALL provide provenance for blobs, trees, and lightweight tags through object and named-ref mappings. The migration authority's signature attests to migration under the declared policy and conveys no claim of historical authorship, participation, intellectual ownership, or technical endorsement.

<a id="dr-015"></a>
**DR-015.** A new provenance block SHALL follow the subject paragraph of the unsigned commit message and precede the remainder and any earlier provenance blocks. For annotated tag messages the initial design uses the same placement rule. The block SHALL have the following line structure, with a lowercase, algorithm-qualified full source identifier, an authority, and a UTC date using the displayed format.

```text
-- BEGIN REPOSITORY MIGRATION
-- source sha1:495c85549873d9a9e2b9a917beac07e16fd39d5d
-- migrator Kristoff Kringle <kris.kringle@northpole.org>
-- date 2026-12-24T17:00:00Z
-- END REPOSITORY MIGRATION
```

<a id="dr-016"></a>
**DR-016.** The message policy SHALL specify a byte-level grammar for locating the subject and earlier blocks, inserting separators, formatting fields, and handling empty messages, missing final newlines, nonstandard whitespace, unusual encodings, and ambiguous delimiters before implementation. Edits SHALL be byte splices with no normalization or re-encoding of untouched text. Earlier recognized blocks SHALL be preserved byte-for-byte and excluded from substitution. Ambiguous placement or parsing SHALL require a supported explicit resolution or block the plan. Delimiter recognition alone SHALL confer no historical authentication. Earlier claims require verification against appropriate signed evidence.

<a id="dr-017"></a>
**DR-017.** The utility SHALL sign every scoped commit and annotated tag using the destination profile. The initial target SHALL be OpenSSH ECDSA P-384. It SHALL account for `gpgsig` in SHA-1 commits, `gpgsig-sha256` in SHA-256 commits, appended tag signatures, multiple signatures, and signed `mergetag` headers. The profile SHALL describe the signed payload and disposition of each supported historical signature field, including embedded signed tag data. Unsupported signature-related structures SHALL block execution and SHALL never be silently dropped. See [Git signature format](https://git-scm.com/docs/gitformat-signature) and [Git hash function transition](https://git-scm.com/docs/hash-function-transition).

<a id="dr-018"></a>
**DR-018.** The plan and manifest SHALL inventory original signatures with location, algorithm, signer identity, public-key fingerprint, and verification result where available. Per-signature conclusions SHALL distinguish unsigned objects, invalid signatures, valid signatures under an untrusted key, valid signatures under a trusted key, and unverifiable signatures. Multiple signatures SHALL retain individual results. Missing evidence SHALL be recorded with a reason. The trust policy and inputs SHALL be identified independently of author fields and hosting-service verification indicators.

## Snapshot, manifest, and verification

<a id="dr-019"></a>
**DR-019.** The plan SHALL record the source location or identifier, object format, declared scope, named refs and IDs, recognition policy and version, and a SHA-512 source commitment using the [snapshot construction](mathematical-model.md#source-snapshot-commitment). Validation and execution SHALL reject a stale or inconsistent plan. Construction SHALL consume the exact bytes checked against the commitment, through an isolated capture or an equivalent consistency mechanism.

<a id="dr-020"></a>
**DR-020.** The utility SHALL produce a deterministically serialized, machine-readable manifest and a signature over its exact canonical bytes. The manifest SHALL include schema and tool versions or identities, source snapshot and scope, destination identity and scoped refs, both object formats, migration authority and asserted UTC date, signature mechanism and key identification, a digest of the approved plan, the complete object and named-ref mappings, historical signature results, approved substitutions and exceptions, diagnostics, and applicable verification evidence. A signed date SHALL be interpreted as an authenticated assertion by the authority.

<a id="dr-021"></a>
**DR-021.** The initial manifest placement SHALL be external to the mapped object graph, with a detached signature and an authenticated binding to the destination format, scoped object identifiers and bytes, and refs. The binding SHALL cover refs by name, kind, and target and include a destination snapshot commitment. Manifest storage and any verification evidence SHALL avoid circular content dependencies. A final verification report MAY be a separate artifact keyed to the signed manifest. The utility SHALL require neither an archive nor republication of the source. Full later verification can require access to the original source and historical public verification evidence.

<a id="dr-022"></a>
**DR-022.** Verification SHALL require public evidence only and SHALL independently parse, resolve, and compare the source, approved plan, destination, and manifest. It SHALL recompute the mandatory invariants and diagnostic coverage. Any mandatory failure or missing evidence for a mandatory check SHALL preclude verified success. The verifier SHALL distinguish identical output serialization for distinct source objects, distinct serializations under one object ID, malformed input, evidence of source corruption, and implementation failures where evidence supports that distinction. It SHALL surface indeterminate causes explicitly.

<a id="dr-023"></a>
**DR-023.** Successive migrations SHALL preserve immediate provenance and support tracing and composing successive signed mappings when intermediate scopes and snapshots agree. Historical citations SHALL be preserved. Structural composition SHALL be supported across admitted algorithms. Direct and successive migrations may serialize differently due to signatures, dates, and provenance. Verified migration establishes the declared correspondence and provides no assurance about historical software security, correctness, or executability.

## Decisions required before implementation

- Define the versioned plan and manifest schemas, canonical serialization and signature domains, byte-string representation, exact plan digest profile, and artifact handoff conventions.
- Define message splice grammar for commits and tags, field validation, empty and nonstandard messages, non-UTF-8 metadata, and delimiter handling. Specify how machine-readable provenance ranges and earlier evidence are identified.
- Define text and binary classification, supported encodings, eligible metadata fields, diagnostic path representation and coverage for shared histories, and limits for scanning hostile inputs.
- Define supported Git versions and repository features, including symbolic refs and HEAD, replacement refs, shallow and partial repositories, alternates, noncanonical tree modes, and external Gitlink mapping evidence. Unsupported cases follow the fail-closed rules.
- Define supported historical signature layouts, multiple-signature and `mergetag` disposition, verifier and signer interoperability, key authorization, revocation, and historical trust evaluation.
- Define snapshot capture and revalidation, resource limits, destination finalization and recovery after failure, and how verified status is linked to the exact verified artifacts.
