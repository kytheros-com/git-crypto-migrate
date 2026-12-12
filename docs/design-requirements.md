# Design requirements

SHALL denotes a mandatory requirement, SHOULD a recommendation, and MAY a permission. Requirement IDs are stable. The [mathematical model](mathematical-model.md) defines the structural invariants. The [verification requirements](verification-requirements.md) define acceptance and traceability. The [artifact formats](artifact-formats.md) define the versioned interchange formats and commitments. The [Git object codecs](git-object-codecs.md) and [runtime capability requirements](runtime-capability-requirements.md) define admissibility, physical formats and dependency gates.

## Repository boundary and workflow

<a id="dr-001"></a>
**DR-001.** The Python utility SHALL accept an existing, accessible Git repository and construct a separate destination. It SHALL leave source objects, refs, configuration, index, working tree, and ancillary repository state untouched on every path, including failure. It SHALL reject source/destination aliasing and prevent indirect writes through shared stores, links, or Git environment settings.

<a id="dr-002"></a>
**DR-002.** The initial transformation profiles SHALL be SHA-1 → SHA-1, SHA-1 → SHA-256, and SHA-256 → SHA-256, each with signature migration. Object-format codecs and signing mechanisms SHALL be replaceable at defined interfaces. The utility SHALL use Git plumbing and established cryptographic tooling for Git and cryptographic operations.

<a id="dr-003"></a>
**DR-003.** The utility SHALL provide distinct ingestion, validation, execution, and independent verification stages. The provisional commands are `git-crypto-migrate plan`, `git-crypto-migrate validate`, `git-crypto-migrate execute`, and `git-crypto-migrate verify`. Ingestion SHALL emit a machine-readable plan for independent review and editing. Validation SHALL resolve refs, check scope and approved exceptions, and evaluate construction dependencies. Ambiguities, unsupported transformations, and blocking cycles SHALL return the plan to review without authorizing execution.

<a id="dr-004"></a>
**DR-004.** Execution SHALL consume the exact validated and authorized plan revision and run without interactive prompts. Before construction or migration signing, it SHALL independently establish plan and bound-input validity, authorization signature authenticity, authority, algorithm and key authorization under external policy, equality with the authorized canonical plan digest, source snapshot and resolution inventory consistency, and satisfaction of all construction prerequisites, including stage-specific runtime capability tests under RC-002 and destination reference preflight under OC-017. It SHALL derive a valid prerequisite-respecting order from the augmented graph. Invalid, stale, modified, unsigned, incorrectly signed or unauthorized plans SHALL trigger no migration signer invocation. Authorization signing is a separate operation. Publication remains operator-controlled.

<a id="dr-005"></a>
**DR-005.** All stages SHALL treat repositories, plans, and manifests as hostile data. Source-controlled scripts, build systems, hooks, filters, and other repository-supplied executable content SHALL never run. Tools SHALL be invoked in a controlled environment with explicit command arguments, configuration, and trust inputs. Reads SHALL use the underlying object data without automatic fetching, replacement-object substitution, or history grafting. Unsupported or inconsistent inputs SHALL fail closed.

## Scope and preservation

<a id="dr-006"></a>
**DR-006.** The plan SHALL enumerate the selected named refs and any explicit additional object roots, and define the object scope by local native closure of those roots. It SHALL record direct tips without peeling annotated tags. Admitted symbolic refs SHALL retain immediate target names and terminal resolution. The selected namespace SHALL include existing symbolic targets. Only unborn HEAD may have an unresolved endpoint. Missing required objects, other unresolved refs and unsupported ref kinds or repository features SHALL block affected scope. Require an admissible actual source HEAD even when excluded, under the initial snapshot profile in OC-016. Preserve selected HEAD or bind an authorized administrative destination HEAD under OC-016. The native scope MAY be empty. Semantic references alone SHALL add no objects to scope.

<a id="dr-007"></a>
**DR-007.** The utility SHALL construct a type-preserving bijection over the declared object sets and preserve every local native edge and its labels, multiplicity, and position. It SHALL preserve tree entry names as bytes, modes, and order, and preserve parent order and named-ref names and relationships. Validation SHALL reject malformed, unsupported, or unresolved native references. Tree serialization SHALL encode translated identifiers in the destination format. Admit and report explicitly supported historical nonconformities under OC-003 when the applicable requirements are satisfied. Distinguish unsupported from unparseable scoped objects and block both without silent scope reduction. Qualify structural identifier spellings under OC-007–OC-008.

<a id="dr-008"></a>
**DR-008.** Every blob SHALL retain its exact contents, including symlink targets, binary data, source code, documentation, and signed material. External references such as Gitlinks SHALL be represented separately from local object edges. Each SHALL have a supported, explicitly validated disposition. A Gitlink conversion SHALL require evidence binding the external source target to an external destination commit in the destination format. An unresolved or unsupported disposition SHALL block execution. Local resolution of an equal identifier SHALL confer no external evidence.

<a id="dr-009"></a>
**DR-009.** The utility SHALL preserve author, committer, and tagger fields byte-for-byte, including identity, timestamp, and timezone representation. It SHALL preserve the order and bytes of other fields and message text except for the specified structural translation, approved semantic substitutions, provenance insertion, and explicitly supported signature handling. Unclassified structures whose meaning or format cannot be preserved SHALL block execution.

## Semantic references and construction

<a id="dr-010"></a>
**DR-010.** The initial recognition policy SHALL examine supported commit and annotated tag messages and any additional metadata fields explicitly admitted by a versioned policy. It SHALL recognize maximal ASCII hexadecimal runs and match case-insensitively from the configurable minimum length (initially seven digits) through the full source identifier width. Other runs SHALL remain intact. The resolution domain comprises all eligible, locally accessible source objects under the declared policy. The migration domain comprises the selected objects under DR-006 and SHALL be contained in the resolution domain. Eligibility for a particular occurrence follows the declared recognition policy.

<a id="dr-011"></a>
**DR-011.** For each eligible occurrence, the utility SHALL compute the repository-wide candidate set and its intersection with the migration domain.

| In-scope candidates | Repository-wide candidates | Action |
| --- | --- | --- |
| Zero | Any | Preserve the original bytes. |
| One | One | Automatically propose translation for eligible metadata. |
| One | More than one | Report ambiguity for explicit review. |
| More than one | More than one | Report ambiguity for explicit review. |

Ambiguities SHALL report the original token, source object, field, byte range, context, and all eligible repository-wide matches with scope membership. The reviewer SHALL be permitted to select an in-scope candidate for an ambiguous occurrence or explicitly preserve the original bytes, including for an automatically proposed substitution. Selecting an out-of-scope candidate SHALL require explicit scope expansion and revalidation. The utility SHALL never expand scope automatically. Unique resolution establishes identifier matching, while authorial intent remains uncertain.

The plan and signed manifest SHALL bind the recognition policy, version, eligibility and parameters, and individual recognition records exactly for eligible occurrences with at least one in-scope candidate. Each retained record SHALL include the exact token and both complete candidate sets. Decisions SHALL cover the retained metadata occurrences. Aggregate coverage SHALL distinguish examined and excluded regions. The verifier SHALL rescan applicable source regions and reject omitted required records, spurious records, incorrect sets and unauthorized decisions. Substitutions SHALL resolve unambiguously in the destination and SHALL use full destination identifiers under the initial policy. Substitutions SHALL preserve the commit subject paragraph boundaries and all unedited subject bytes.

<a id="dr-012"></a>
**DR-012.** The utility SHALL scan eligible text blobs under a versioned classification and encoding policy and report uniquely resolved in-scope occurrences with source blob ID, byte location, original token, source target, destination ID where available, and file locations where available. It SHALL preserve path contexts across shared blobs and SHOULD scan each distinct eligible blob once. Binary blobs SHALL be excluded by default. Blob recognition SHALL remain diagnostic only and SHALL create no edits or dependencies. Report ambiguous in-scope blob findings with the candidate evidence required by DR-011, without requiring a translation decision.

<a id="dr-013"></a>
**DR-013.** Validation SHALL build an augmented dependency graph using native dependencies and metadata substitutions whose replacement needs a destination identifier. It SHALL report every cyclic strongly connected component, including singleton self-loops, with supporting occurrences and native edges. A reviewed decision MAY preserve selected semantic text, eliminating the corresponding construction dependencies. Native edges SHALL remain intact. Blob findings SHALL create no construction dependencies.

## Provenance and signature policy

<a id="dr-014"></a>
**DR-014.** Every destination object SHALL have exactly one authenticated source association within a migration. Commits and annotated tags SHALL carry their immediate source identifier in the newly signed bytes, independently of signature generation randomness. The signed manifest SHALL cover all objects and SHALL provide provenance for blobs, trees, and lightweight tags through object and named-ref mappings. The migration authority's signature attests to migration under the declared policy and conveys no claim of historical authorship, participation, intellectual ownership, or technical endorsement.

<a id="dr-015"></a>
**DR-015.** For unsigned commit and annotated-tag messages, preserve all original bytes in order except for explicitly authorized semantic substitutions. A new provenance block SHALL follow the complete ordinary subject when present and SHALL precede earlier blocks wherever compatible with byte preservation and subject placement. Preserve and report any valid pre-subject block without treating its position alone as a blocker. For messages without an ordinary subject apply OC-011. Authentication derives from the signed immediate-source citation and applicable authenticated migration evidence. Physical chronology is a presentation convention. The block SHALL have the following line structure, with a lowercase, algorithm-qualified full source identifier, an authority, and a UTC date using the displayed format.

```text
-- BEGIN REPOSITORY MIGRATION
-- source sha1:495c85549873d9a9e2b9a917beac07e16fd39d5d
-- migrator Kristoff Kringle <kris.kringle@northpole.org>
-- date 2026-12-24T17:00:00Z
-- END REPOSITORY MIGRATION
```

<a id="dr-016"></a>
**DR-016.** The message policy SHALL specify a byte-level grammar for locating the subject and earlier blocks, inserting separators, formatting fields, and handling empty messages, missing final newlines, nonstandard whitespace, unusual encodings, and ambiguous delimiters before implementation. Edits SHALL be byte splices with no normalization or re-encoding of untouched text. Earlier recognized blocks SHALL be preserved byte-for-byte and excluded from substitution. Apply the byte grammar and placement under OC-009–OC-011. Ambiguous placement or parsing SHALL block the initial plan. Block and report any authorized insertion that would turn an original isolated CR into part of a CRLF terminator, including at the applicable tag signature boundary. Delimiter recognition alone SHALL confer no historical authentication. Earlier claims require verification against appropriate signed evidence.

<a id="dr-017"></a>
**DR-017.** The utility SHALL sign every scoped commit and annotated tag. The initial new Git signature profile SHALL use OpenSSH SSHSIG ECDSA P-384 with SHA-512 internal hashing, Git namespace and native layouts as specified by OC-014, subject to qualification. Historical support SHALL cover unsigned objects and explicitly supported SSH and OpenPGP profiles. The profiles SHALL specify exact signed payloads, applicable commit headers (including detection of `gpgsig` and `gpgsig-sha256`), appended tag signatures, and dispositions for supported layouts, with repeated, dual-format and alternate-format-only signatures blocked initially under OC-012–OC-013. Signed `mergetag` structures SHALL be detected and inventoried. Unsupported embedded signatures and other unsupported signature layouts SHALL block the affected scope. The utility SHALL preserve the distinction between embedded signatures and ordinary text and SHALL never silently discard or modify an unsupported signature structure.

<a id="dr-018"></a>
**DR-018.** The proposed plan and, for admitted execution, the manifest SHALL inventory historical signature structures per object, recording object-level classifications including unsigned objects and malformed or unsupported structures. For each applicable individual signature, record location, algorithm, signer identity and key fingerprint where available, and outcome. Distinguish invalid, valid but untrusted, valid trusted, and unverifiable signatures. Retain individual observations for detected multiple signatures, with outcomes where established, including in blocked plans. Record reasons for missing evidence. Trust policy and evidence SHALL be identified independently of historical identity fields and hosting-service indicators. The manifest SHALL bind the same historical collection contents as the approved plan. Changed classifications, observations, outcomes or dispositions SHALL require a revised plan, independent validation and new signed authorization before execution, even when the proposed transformation is unchanged. Later verification MAY report findings from new public evidence and SHALL identify discrepancies under the applicable policy without altering the original bindings or attributing that evidence to the original migration.

## Snapshot, manifest, and verification

<a id="dr-019"></a>
**DR-019.** The plan SHALL record source identity or location, format, scope, named refs and IDs, recognition policy and version, and the SHA-512 [source snapshot commitment](mathematical-model.md#source-snapshot-commitment). The plan SHALL separately bind the complete eligible local resolution inventory. Validation and execution SHALL each recompute both commitments and check the candidate sets. Any commitment discrepancy SHALL invalidate the plan, including changes unrelated to scoped objects or recognized candidates. For the initial profile the operator SHALL maintain a quiescent source from ingestion through completion of execution. The utility SHALL neither lock nor modify the source to establish quiescence and SHALL abort execution on detected violations. Matching commitments do not conclusively establish quiescence. Execution SHALL consume the exact checked source bytes and resolution evidence through isolated capture or equivalent enforceable consistency. Rejection SHALL return stale plans for review. Resolution SHALL require no implicit network retrieval.

<a id="dr-020"></a>
**DR-020.** The utility SHALL produce a deterministically serialized, machine-readable manifest and a signature over its exact canonical bytes. The manifest SHALL include schema and tool versions or identities, source snapshot and scope, destination identity and scoped refs, both object formats, migration authority and asserted UTC date, signature mechanism and key identification, a digest of the approved plan, the complete object and named-ref mappings, historical signature results, approved substitutions and exceptions, diagnostics, and applicable verification evidence. A signed date SHALL be interpreted as an authenticated assertion by the authority.

<a id="dr-021"></a>
**DR-021.** The initial manifest placement SHALL be external to the mapped object graph, with a detached signature and an authenticated binding to the destination format, scoped object identifiers and bytes, and refs. The binding SHALL cover refs by name, kind, and target and include a destination snapshot commitment covering actual destination HEAD even when administratively configured outside the mapping. Manifest storage and any verification evidence SHALL avoid circular content dependencies. A final verification report MAY be a separate artifact keyed to the signed manifest. The utility SHALL require neither an archive nor republication of the source. Full later verification can require original source and destination objects, collections and historical public verification evidence. Reports SHALL disclose retention limitations. External manifests do not prevent Git garbage collection of unreachable objects.

<a id="dr-022"></a>
**DR-022.** Verification SHALL require public evidence only and SHALL independently parse, resolve, and compare the source, approved plan, destination, and manifest. It SHALL recompute the mandatory invariants and diagnostic coverage. The [formal acceptance condition](mathematical-model.md#transformation-verification-acceptance) SHALL govern the individual transformation result. Any applicable mandatory failure or missing mandatory transformation evidence SHALL preclude verified success. A compatible verifier SHALL work with the public evidence and applicable specifications without the original executable. Utility qualification and operational compliance claims SHALL remain distinct, and every original execution requirement continues to apply. The verifier SHALL distinguish identical output serialization for distinct source objects, distinct serializations under one object ID, malformed input, evidence of source corruption, and implementation failures where evidence supports that distinction. It SHALL surface indeterminate causes explicitly.

<a id="dr-023"></a>
**DR-023.** Successive migrations SHALL preserve immediate provenance and support tracing and composing successive signed mappings when intermediate scopes and snapshots agree. Historical citations SHALL be preserved. Structural composition SHALL be supported across admitted algorithms. Direct and successive migrations may serialize differently due to signatures, dates, and provenance. Verified migration establishes the declared correspondence and provides no assurance about historical software security, correctness, or executability.

## Git feature contracts

<a id="dr-024"></a>
**DR-024.** Each admitted Git feature SHALL have a documented contract covering detection, object relationships and metadata, construction dependencies, permitted transformations, historical provenance, independent verification, effects on the core invariants, and functional limitations and remediation. The utility SHALL detect relevant unsupported features and reject affected scope unless an explicitly supported preservation policy applies. It MAY report features outside scope without blocking, provided they do not affect interpretation of scoped objects. The following sets the initial support boundary. The extension order is an engineering priority.

| Initial mandatory feature | Contract boundary |
| --- | --- |
| Ordinary and bare complete repositories, SHA-1 and SHA-256 | Detect repository and object formats through controlled Git plumbing. Support DR-002 profiles and require locally available native closure. Read packed and loose objects, delta compression and packed refs through Git plumbing. Apply the same physical object, snapshot and verification rules across storage representations. |
| Blobs, trees, executable files and symbolic links | Detect object types and entry modes. Preserve blob bytes and entry names, modes and order. Translate native tree targets after prerequisites are constructed. Verify exact bytes and complete edges and authenticate the mappings under DR-007, DR-008 and DR-014. |
| Complete commit DAGs | Parse physical tree and ordered parent fields. Cover disconnected histories, multiple roots and ordered merges. Apply DR-009–DR-018 and construct in prerequisite order. Verify ancestry, provenance and signatures. |
| Annotated and lightweight tags | Distinguish stored tag objects from refs and preserve immediate targets including nested tags. Construct target objects first and verify the mappings, provenance and signatures under DR-007 and DR-014–DR-018. |
| Ordinary branches, supported symbolic refs and applicable HEAD | Detect direct and symbolic refs and resolve admitted chains. Apply DR-006 and DR-007, preserving names and symbolic targets. Finalize refs after construction and verify the resulting ref records. Apply OC-015–OC-018 to exact ref discovery, namespaces, representability and symbolic, detached or unborn HEAD. |
| Historical and new signatures | Apply the detection, dispositions, provenance, authentication and limitations of DR-014–DR-018 and DR-034. |
| LFS pointers | Treat pointer files as ordinary blobs and preserve their bytes. Report recognized external storage dependencies where supported. An LFS content ID SHALL be treated as external even when its width matches a Git ID. External storage migration is outside default scope. LFS clean and smudge filters SHALL never run. |

The functional limits in DR-029 apply throughout.

<a id="dr-025"></a>
**DR-025.** Gitlink translation is a high-priority extension after the tested core. Initial execution SHALL reject Gitlinks requiring a disposition without explicit support. Future translation SHALL independently authenticate mapping evidence for the applicable external source repository and commit, destination repository and commit, and destination format compatibility. The external migration MAY be a construction prerequisite. Same-format migrations can also change external commit IDs through provenance and signatures. External mappings SHALL preserve distinctions needed for injectivity of scoped trees. The utility SHALL preserve every blob, including `.gitmodules`, and report recognized potentially obsolete submodule URLs and configuration. External identity, manifest interfaces and complex dependency handling remain deferred.

<a id="dr-026"></a>
**DR-026.** The initial structural Git notes profile SHALL preserve applicable notes refs, historical notes commits under the ordinary commit transformation, note blob bytes, native tree relationships, entry names and fanout structure. Translate native targets normally and preserve entry names even when they encode source IDs. Reports SHALL disclose possible loss of functional notes associations and identify recognized obsolete associations with actionable diagnostics. Runtime and implementation qualification of the structural profile remains required. Separate remediation MAY use authenticated mappings to restore associations through new commits on the applicable `refs/notes/*` refs.

<a id="dr-027"></a>
**DR-027.** Ingestion, execution and verification SHALL apply the physical-read rules of DR-005 even when replacement refs or grafts exist. Future replacement support SHALL specify transformation of ID-bearing ref names and verify physical and effective relationships separately while preserving ordinary named refs. Legacy grafts MAY be excluded unless separately specified and verifiable. Future signed `mergetag` support SHOULD apply existing provenance and signature principles to embedded tag representations, which may need separate provenance identities. Its migrated target SHALL correspond to the applicable migrated merge parent. Embedded-tag serialization and signing remain deferred.

<a id="dr-028"></a>
**DR-028.** Required native closure SHALL be available locally. Missing required objects SHALL cause rejection without fetching, pruning parents or changing roots. Authorized preparation of complete isolated inputs from shallow or partial repositories MAY be specified separately. Worktrees, indexes, uncommitted changes, hooks, remotes, hosting issues and pull requests, and other administrative state are outside default historical scope. The utility SHALL never automatically copy or execute source hooks, filters, repository-controlled programs or unsafe configuration. Reflogs and stashes MAY be handled through separately specified scope policies. Linked worktrees, alternates, shared stores and other special storage arrangements SHALL require explicit support and enforceable isolation.

## Reporting and authorization

<a id="dr-029"></a>
**DR-029.** Migration SHALL guarantee blob content integrity and native structural integrity under the declared correspondence. Functional equivalence is outside the guarantee. Each major stage SHALL produce concise human-readable results alongside structured artifacts and SHOULD derive them from the structured results. Reports SHALL explain that preserved references to source IDs, repository locations or external resources may lose their usefulness. Reports SHALL direct operators to review the signed manifest and diagnostics and consider applicable remediation tools. Recognized remediation findings SHALL include actionable locations, original IDs and corresponding destination IDs where available. Reports SHALL disclose scan coverage and limitations, including that absence of findings provides no assurance that obsolete references are absent. The final report SHALL identify construction and independent verification status separately, integrity actually verified, cryptographic profiles, warnings and unsupported features, remediation findings, coverage limits and manifest and verification artifact locations or identifiers.

<a id="dr-030"></a>
**DR-030.** Migration and semantic remediation SHALL be independently attributable. Remediation MAY change content and derived relationships through subsequent development and SHALL preserve the verified migrated historical objects without rewriting them. Remediation tools SHALL be logically separate. They MAY prepare changes for review and SHALL never automatically commit, sign or publish those changes. Successful migration is independent of remediation. Future tools MAY use authenticated mappings for notes, embedded IDs, documentation links, build or test references, pinned dependencies, submodule configuration and other admitted semantic dependencies.

<a id="dr-031"></a>
**DR-031.** The utility SHALL provide documented, versioned machine-readable schemas, stable diagnostic IDs, severity and status, applicable object IDs and locations, candidate resolutions and blockers where applicable, documented exit statuses, noninteractive operation and explicit authorization boundaries. All required judgments and operator decisions SHALL be representable explicitly. Analysis SHOULD be deterministic under identical inputs, policy and external evidence, with nondeterministic fields declared and equivalent analysis independent of incidental iteration order, environment and formatting. The utility SHALL classify unresolved ambiguity, invalid input, unsupported features, stale plans, authorization failure, resource exhaustion, construction failure and verification failure distinctly. AI-assisted review, plan preparation and remediation proposals MAY use these interfaces. Core algorithms and correctness SHALL be independent of AI and its assertions. Untrusted content SHALL confer no execution or modification authority. AI integrations, review applications and agent adapters remain deferred.

<a id="dr-032"></a>
**DR-032.** Every executable plan SHALL have a digitally signed authorization record binding its exact canonical SHA-512 digest. The initial profile SHALL use OpenSSH SSHSIG with ECDSA P-384 in the artifact authorization namespace. The signature SHALL be detached. The signed manifest SHALL bind the authenticated authorization record and approved plan. The independent verifier SHALL check the authorization signature, exact plan binding and external authorization using public evidence. The signature authenticates the approval statement. Plan validity SHALL be established independently. Command syntax remains deferred.

<a id="dr-033"></a>
**DR-033.** Historical authors, committers, taggers and signers and operational plan, migration, verification and remediation authorities are separate roles. Authorized entities MAY hold any combination of roles. The utility SHALL support common or distinct identities and keys without an intrinsic separation requirement. One appropriately authorized key SHALL suffice for plan authorization, migrated objects and the manifest. External policy MAY require separation of duties or constrain keys and algorithms per role. Trust SHALL come from explicit external public inputs and authorization policies. An artifact's own key SHALL confer no trust. Verification SHALL require no private key, signing service or SSH agent. The utility SHALL support optional signing of independent verification reports as a separate attestation operation binding the manifest, evaluated snapshot, verification policy and results.

| Artifact or operation | Signature requirement |
| --- | --- |
| Plan authorization | Mandatory |
| Migrated commit or annotated tag | Mandatory |
| Migration manifest | Mandatory |
| Plan validation report | No signature required |
| Independent verification report | Optional separate attestation |
| Subsequent remediation | Separately authorized under applicable policy |

<a id="dr-034"></a>
**DR-034.** The utility SHALL distinguish capabilities for historical object reading and signature verification, new object ID generation and signing, and authentication of plans, manifests and reports. The utility SHALL apply algorithm and key authorization independently for each role and operation under supported profiles. Historical capability SHALL confer no authority to generate new material. Reports SHALL identify the profiles used and security limitations, including SHA-1's inadequate collision resistance against adversarial input. Interfaces SHOULD accommodate future signing mechanisms including post-quantum mechanisms. Support claims SHALL be limited to implemented and verified profiles.

## Construction and snapshot verification

<a id="dr-035"></a>
**DR-035.** The destination SHALL be newly created or explicitly designated empty. The utility SHALL construct in isolated staging or under equivalent enforceable isolation. It SHALL finalize destination refs only after required objects are successfully constructed. It SHALL distinguish incomplete or failed construction, completed construction, failed verification and verified migration. Only successful independent verification SHALL permit verified designation. Failed artifacts MAY be retained. DR-001 applies on all paths. Publication remains separate and operator-controlled. Resume, staging, finalization, recovery and retention mechanisms remain deferred.

<a id="dr-036"></a>
**DR-036.** Exact verification SHALL compare current selected destination refs, roots, objects and evidence to the authenticated migrated snapshot. Historical verification SHALL reconstruct that snapshot using authenticated historical ref names, root IDs, mappings and commitments, independently of current reference tips. Reports SHALL identify the objective, exact snapshot, unavailable evidence and claim scope, distinguishing authenticated historical ref records from current refs. Subsequent development SHALL neither invalidate the historical attestation by itself nor be included in its claims. Missing historical source or destination objects, manifest, resolution evidence or public trust inputs SHALL preclude claims that depend on them. The utility SHALL require no source archive or republication.

<a id="dr-037"></a>
**DR-037.** Independent verification SHALL check resolution evidence and recompute candidate sets when necessary source evidence is available. Distinguish completeness of candidate sets relative to the authenticated recorded inventory from completeness of that inventory relative to the actual historical environment. Establish the latter from sufficient independent evidence wherever the claim requires it. A current scan of an evolving repository MAY reveal differences, but SHALL be distinguished from proof of historical coverage. Where historical completeness cannot be established, the verifier SHALL report the evidence gap and withhold any verified claim requiring that check. The approved plan and signed manifest SHALL bind resolution evidence separately from the existing scoped snapshot commitment.

<a id="dr-038"></a>
**DR-038.** All stages SHALL enforce documented resource limits and fail safely with a distinct resource exhaustion classification. Limits SHALL address object sizes and counts, edge counts, traversal depth, candidate sets, metadata scanning, artifact parsing, diagnostics, tool invocation, and memory, compute and storage budgets. Required verification and diagnostics SHALL never be silently truncated while claiming complete coverage. If policy permits partial diagnostics, report unscanned coverage and limitations explicitly. Defaults and configuration remain deferred.

## Decisions required before implementation

- Resolve the [runtime interoperability investigations](runtime-capability-requirements.md#outstanding-investigations), including supported versions, safe exact plumbing, complete reference discovery and representability.
- Specify semantic recognition and destination resolution, eligible fields and blobs, coverage and byte/path diagnostics, historical environment evidence and revalidation.
- Specify signature profiles, payloads, multiple-signature layouts, signer interoperability, external trust, role authorization and revocation.
- Specify isolated source capture and execution, lifecycle, destination finalization, recovery, retention and verified artifact handoff.
- Specify command-line interfaces, exit statuses, structured diagnostics and resource policies.
- Specify later external repository mappings, signed mergetags, replacement references, functional Git notes associations and remediation interfaces. Remediation algorithms remain separate.
