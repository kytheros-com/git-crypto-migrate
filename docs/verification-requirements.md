# Verification requirements

## Assurance categories

- **Utility qualification (Q)** evaluates an implementation and version under its applicable configuration and environment. Review, engineering fixtures, adversarial tests, fault injection and interoperability tests SHALL establish the specified implementation properties. Qualification evidence applies to the evaluated implementation and environment.
- **Execution (E)** constrains the utility during a particular operation. These requirements remain mandatory where applicable. Operational evidence MAY support separate claims when sufficient. Snapshot equality cannot establish absence of transient writes, and a correct output cannot establish that no prohibited program ran. DR-051 report signing requires no tracing infrastructure or certification of unobserved operations.
- **Transformation verification (T)** evaluates an individual migration against the [formal acceptance condition](mathematical-model.md#transformation-verification-acceptance). The verifier SHALL independently derive its results from repositories, artifacts, approved policies and public evidence. It SHALL be able to verify without the original migration executable or signing access. Qualification and execution evidence confer no automatic transformation result. Functional equivalence is outside the transformation claim.

## Verification obligations and criteria

Each parent VR identifier is retained. The subordinate form `VR-NNN-NN` identifies a stable criterion of that parent. The category column determines whether the criterion contributes to transformation acceptance. Every T criterion is mandatory in the applicable specification and policy's criterion set, with independent determination of applicability. Q and E criteria have no transformation result entry. VR-026 concerns repository authentication outside the transformation registry. Mandatory runtime probes under RC-002 are E prerequisites for each invoking stage. Their passed outcomes cannot override a T failure or establish Q. The evidence column identifies applicable evidence and requires no extra instrumentation during ordinary migration. The [artifact formats](artifact-formats.md) define the structured results and commitments.

<a id="vr-001"></a>

### VR-001 Source isolation

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-001-01 | E | Keep the source and verification inputs read-only, isolate the destination, prevent direct and indirect aliasing, prohibit source-controlled execution and implicit network retrieval. Establish DR-050 disclosure and effective protection before capture and through all temporary and final uses. Control descriptors and distribution. | Where available, observed tool calls, storage isolation and execution records. | No |
| VR-001-02 | Q | Inspect and test successful, rejected, interrupted and retried operations. Test aliasing through paths, links, environment overrides and shared stores. Exercise restrictive creation, effective ACLs, descriptor confinement and unsafe delivery under VT-054. Observe tool calls and compare source state before and after. | Code review, instrumented fixtures and state comparisons. | No |

<a id="vr-002"></a>

### VR-002 Profiles and stage boundaries

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-002-01 | T | Check that the declared transform uses an admitted format pair and that actual destination format and signature profile match the plan and manifest. | Plan, manifest, destination objects and public profiles. | Yes |
| VR-002-02 | E | Maintain all seven distinct RC-011 operations, noninteractive execution, revalidation after plan edits, refusal of unsupported plans and operator-controlled publication. | Observed stage behavior and execution records, where available. | No |
| VR-002-03 | Q | Exercise all three format pairs with the initial signer. Inspect replaceable codec and signing interfaces and use of Git plumbing and established cryptographic tools. Test editable plan round-trips, revalidation, unsupported plans, noninteractive operation, lifecycle status and absence of automatic publication. | Design and code review, Git-compatible fixtures and tool observations. | No |

<a id="vr-003"></a>

### VR-003 Plan and source binding

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-003-01 | T | Reconstruct the recorded OC-018 named graph independently from AF-026 raw layers, including shadows and excluded intermediates. Resolve scoped refs and roots from the applicable current or authenticated historical source records, enumerate complete unfiltered local closure without treating parse failures as leaves, validate object IDs and types, and recompute the SHA-512 commitment using the [specified framing](mathematical-model.md#source-snapshot-commitment). Require equality with the approved plan and manifest. Check plan digest, schema, recognition version, repository identifier, scope, and refs. | Plan, manifest, original repository, destination and applicable authenticated historical refs and roots, and public recognition policy. | Yes |
| VR-003-02 | Q | Test stale-input rejection before construction and exact checked-byte consumption under source ref or object changes. | Mutation fixtures and observed execution inputs. | No |

<a id="vr-004"></a>

### VR-004 Destination integrity and mapping

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-004-01 | T | Independently enumerate the destination closure from the reference records applicable to the verification objective and approved mapped additional roots. Recompute IDs from typed payloads and recompute the destination snapshot binding. Require the manifest mapping's domain and range to equal the enumerated sets exactly, with one entry per source and one per destination and correct object types. Assess duplicate source and destination rows before materializing a keyed representation. Only in later comparisons may policy permit additional unrelated state outside the authenticated scope. Never add roots to the authenticated mapping. Extra objects reachable within scope SHALL fail this check if unmapped. | Actual scoped repositories, plan, manifest and mapping. | Yes |
| VR-004-02 | T | For the construction objective independently establish DR-043 on the complete isolated destination. Reject any OC-023 file in actual construction output even if omitted from a reader view. Require OC-019 and RC-010 accounting and discovery equality, exact frame equality to the independently verified image set and complete OC-015–018 ref discovery matching authorized names, kinds, immediate targets, endpoints, actual HEAD and required absences. Reject an empty mapped domain. Include every physical copy even when no native signing is required. Reject unauthorized shadow records and pseudorefs even when the effective names match. | Actual stable whole destination and AF-020 evidence, authorized plan, manifest and independently reconstructed images and refs. | Yes |

Justify inapplicability only from a subsequent exact or historical objective. Evidence loss or a smaller observed set cannot change the requested objective. Require VR-004-01 for every objective.

<a id="vr-005"></a>

### VR-005 Native relationships and named refs

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-005-01 | T | For each mapped object compare the entire ordered edge list with mapped targets. Compare commit trees and parents, ordered tree entries including raw names and modes, and annotated tag immediate targets and declared types. Check every scoped ref for exact name, kind, target name if symbolic, and expected resolved vertex or the independently established unborn HEAD endpoint. Check immediate target byte names and scope closure without flattening. Verify lightweight tag provenance through the signed mapping. Check Gitlink entries against the approved external evidence, retaining their positions and verifying their disposition separately from local graph traversal. | Actual native edges and ref records, approved scopes, mapping and applicable external evidence. | Yes |

<a id="vr-006"></a>

### VR-006 Blob and historical field integrity

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-006-01 | T | Compare every mapped blob byte for byte. Compare every admitted author, committer, and tagger field as raw bytes, including timestamp and timezone spelling. Parse the remaining bytes by field and account for each difference using native translation, signature disposition, approved substitution, or provenance insertion. Unexplained changes SHALL fail verification. | Actual source and destination payloads, plan, mappings and public codec and signature profiles. | Yes |

<a id="vr-007"></a>

### VR-007 Semantic recognition and substitutions

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-007-01 | T | Rescan the applicable original regions under the declared policy and recompute candidate sets under VR-017-01 and VR-024, including all out-of-scope matches through full width. Any ordinarily absent logical object blocks initial admission under VR-024. Check stable locations, exact token bytes and retention exactly when the in-scope set is nonempty. Reject omitted required or spurious records, incorrect sets and unauthorized decisions. Check ambiguity resolution, preservation overrides, in-scope selection and approval of expanded scope. Reconstruct authorized splices with full mapped destination IDs, preserving subject structure, prior provenance and untouched bytes. | Source regions, inventory, scope, recognition and decision records, applicable policies, actual destination objects and mappings. | Yes |

<a id="vr-008"></a>

### VR-008 Blob diagnostics

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-008-01 | T | Recompute blob eligibility and coverage and verify required diagnostics for retained occurrences, including ambiguity, mapped IDs and shared path contexts where available. Check excluded or unavailable coverage and confirm that blob recognition creates no edits, decisions or construction dependencies. | Source and destination blobs, path evidence, scan policy, recognition records, diagnostics and mappings. | Yes |

<a id="vr-009"></a>

### VR-009 Dependency validation

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-009-01 | T | Recompute native and approved semantic dependencies and SCCs. Reject blocking cycles including self-loops, unsupported transformations and unresolved choices. Check that approved preservation removes only the corresponding semantic edge and blob findings add none. Check outputs against the valid plan. | Source graph, canonical plan, decisions, prerequisite evidence and completed outputs. | Yes |
| VR-009-02 | E | Derive and use a prerequisite-respecting order before construction or migration signing. | Where available, observed dependency analysis and construction behavior. | No |
| VR-009-03 | Q | Exercise plans without a recorded construction order and verify the executor derives a valid order and rejects blocking graphs. | Acyclic and cyclic fixtures with observed construction and signer calls. | No |

<a id="vr-010"></a>

### VR-010 Provenance

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-010-01 | T | Reconstruct the expected insertion with the OC-011 byte-preservation and subject-placement priority. Check the placement and source algorithm and ID against the mapping. Verify the informational finding for valid pre-subject provenance and reject insertions that would turn an original isolated CR into a CRLF terminator, including a tag boundary LF. Compare the authority and asserted UTC date with the signed manifest. Verify that the new block lies inside the new signed payload and older blocks are byte-identical and in their original relative order. Require separate authenticated evidence to accept previous migration claims. Verify attachment of signed manifest associations to blobs, trees, and named refs. | Mapped source and destination payloads, signed manifest, message policy and authenticated evidence of earlier claims. | Yes |

<a id="vr-011"></a>

### VR-011 Signatures

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-011-01 | T | Independently reconstruct every occurrence and exact signed message under OC-012–014. Check AF-018 coverage including unsigned objects, blocked structures and signed mergetags, both commitments, algorithms, identity, key evidence, credential conditions, time, trust, validity, reasons, warnings and policy-permitted disposition. Require identical plan and manifest historical evidence. Independently establish every new Git signature valid, trusted and authorized. Derive the entire native signing domain and check AF-016 state, cardinality and exact common key on every image. Prove absence for NONE. | Original and destination bytes, bound policies, public material and provider determinations. | Yes |
| VR-011-02 | E | Apply DR-044–046, present prominent warnings before approval, enforce exact AF-030 actions and unchanged approved evidence. Require revalidation and fresh authorization on change. | Operator outputs, approved plan, evidence and signer observations where available. | No |
| VR-011-03 | Q | Qualify structural, provider and evidence interpretation independently including all adverse branches, status conflicts, synthetic substitutions and later evidence. | VT-007, VT-028, VT-033, VT-042–044 and RCT-013–014, RCT-016. | No |

**Historical assessment boundary.** Reproduce original determinations under the approved evidence and rules. Independently establish a missing-key determination relative to the bound complete key set, or the applicable algorithm matrix result, without requiring a successful historical signature. For VALID or INVALID require actual cryptographic proof using the corresponding original message and key. Require the exact authorized acknowledgment set even when empty. Check recovery of claimed and independently evidenced identities, fingerprint and credential associations, explicit algorithm and parameter evidence, every acknowledgment digest and all individual signature dispositions. Verify warning content and action bindings as T evidence. Actual operator presentation is an E obligation. Check original trust separately from subsequent public evidence and current reliance. A correctly handled INVALID or UNVERIFIABLE can coexist with VERIFIED. Missing mandatory source bytes, commitments, policy, key evidence necessary for a claimed determination or other transformation evidence cannot be excused. Authentication of an observation alone permits only a labeled recorded finding. Apply VR-025 precedence to unsupported claims, proved errors, missing proof and operational failures.

<a id="vr-012"></a>

### VR-012 Manifest

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-012-01 | T | Validate canonical schemas, exact bytes, collection bindings, AF-022 dependency closure and AF-029 agreement. Require both closed AF-016 signing fields and valid, trusted and authorized manifest authentication matching manifest_signing.key including when native signing is NONE. Reject duplicate fields and inconsistent encodings. Reconstruct the exact AF-032 migration message including the supplied approval signature digest. Independently derive the full original destination inventory, reference state, mapped roots and logical commitment, and check AF-016 and AF-019 agreement. Verify the detached manifest signature and authorized key, source and destination bindings, consistency with recomputed evidence and approved plan, and exclusion of the manifest from the committed object set. Treat the asserted date as an authority claim. | Canonical artifacts and collections, detached signature, public trust policy and actual repository evidence. | Yes |
| VR-012-02 | Q | Test manifest substitution across destinations and correctly signed false assertions. | Tampered and recomputed artifact fixtures with independent expected results. | No |

<a id="vr-013"></a>

### VR-013 Composed migrations

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-013-01 | T | Require DR-052 original repository proof for each link. Verify each link with its own bound source and image conformance rules, algorithm and public trust inputs, compare the intermediate snapshot and scope, and compose the verified mappings. Check resulting type and native-edge preservation, ref correspondence, blob equality, and historical citations. A direct migration can have different object IDs and signed bytes while satisfying the same structural constraints. A missing or incompatible link SHALL prevent a verified chain claim. | Signed manifests, intermediate scopes and snapshots, mappings and public trust inputs. Applicable to a composed claim. | Yes |

<a id="vr-014"></a>

### VR-014 Failure classification and acceptance

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-014-01 | T | Distinguish evidenced serialization collapse, hash collision, malformed objects and source corruption. Report uncertainty where causes lack evidence and withhold claims requiring missing evidence. Narrower independently established findings MAY be reported. | Actual object bytes, mapping and available source or public trust evidence. | Yes |
| VR-014-02 | E | Apply the transformation acceptance condition and distinguish operational errors from established transformation failures. Verify independently using public evidence without signing access. | Verifier inputs and results, and observable availability of signing facilities. | No |
| VR-014-03 | Q | Exercise collision and collapse, malformed input, source corruption and injected implementation failure and inspect reported classifications. | Fixtures and fault injection with known causes. | No |

<a id="vr-015"></a>

### VR-015 Feature contracts and safe ingestion

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-015-01 | T | Verify complete required local native closure under DR-028, including noninterference of known unrelated defects. Check applicable physical object interpretation and feature dispositions. Reject unsupported effects on scoped interpretation. Check detection and reporting of unaffected features as required. Check applicable LFS pointer bytes, external ID treatment and supported dependency disclosure. | Physical objects and refs, plan and manifest feature dispositions, applicable contracts and diagnostics. | Yes |
| VR-015-02 | E | Use physical reads with safe ingestion, independently prove OC-021 and OC-023 exclusion, exact authoritative retention and RC-010 view fidelity for every verifier use, exclude out-of-scope administrative state and prohibit LFS filters. | Where available, storage and tool observations and execution inputs. | No |
| VR-015-03 | Q | Inspect each feature contract for all eight DR-024 subjects. Exercise ordinary and bare repositories, packed and loose or delta storage, replacements and grafts, scope exclusions, special storage, LFS and unsupported feature rejection. | Contract review, fixtures and observed tool invocations. | No |

<a id="vr-016"></a>

### VR-016 Conditional feature semantics

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-016-01 | T | For admitted Gitlink translation, authenticate external repository and commit evidence at both ends, check format compatibility and applicability, verify entry order and tree injectivity, and check unchanged blobs and remediation diagnostics. For the initial structural notes profile, compare notes refs, commits, fanout, entry names and note contents, and require diagnostics and disclosure for obsolete associations. For replacement support, check specialized names and physical and effective mappings under the admitted contract. For signed mergetags, verify supported embedded provenance and signature disposition and the mapped merge-parent target. Apply VR-015-01 to unsupported cases. | Approved feature contracts and external evidence, physical objects, refs, mappings and diagnostics. Applicable to structural notes and any other admitted feature extensions. | Yes |

<a id="vr-017"></a>

### VR-017 Resolution environment

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-017-01 | T | Check the authenticated plan and manifest resolution binding and independently recompute candidate sets for every objective. Distinguish inventory authentication, completeness of candidate sets relative to that inventory, and inventory completeness relative to the applicable source environment. Distinguish current observations from historical capture and identify unavailable evidence. | Inventory, candidate sets, original source bytes and current or historical local environment evidence. | Yes |
| VR-017-02 | E | Require operator-maintained source quiescence through the publicly checked DR-051 assertion or termination. Independently recompute and compare all three DR-019 commitments at validation and execution, reject any difference even outside retained recognition, consume exact checked inputs and abort on detected violation without source locks or mutation. | Where available, captured input bytes, operator records, recomputation and execution observations. | No |
| VR-017-03 | Q | Exercise source changes, strict staleness including irrelevant inventory changes, and detected violations of quiescence. | Mutation fixtures and observed gates and abort behavior. | No |

<a id="vr-018"></a>

### VR-018 Reports and interfaces

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-018-01 | T | Check mandatory transformation diagnostics, including AF-009 and AF-021 finding correlation, classifications, violations, affected roots, dispositions, guidance, machine-readable locations, identifiers, candidate evidence, limitations, coverage and blockers, and consistency with independently determined scope, features and bytes. | Recomputed diagnostics, coverage and actual repositories, plan and manifest. | Yes |
| VR-018-02 | E | Distinguish DR-048 informational termination from all three DR-003 outcomes and retain recoverable diagnostics including signatures on failure. Report stage status, integrity claims, profiles, warnings, available source and destination IDs, remediation locations, coverage and artifact identities. Disclose functional limitations and direct operators to review diagnostics and consider remediation. Keep human and structured results consistent and inert. Apply DR-050 and AF-023 even to failure diagnostics. | Stage outputs, status and CLI/interface behavior where observable. | No |
| VR-018-03 | Q | Check schemas, exit statuses, stable diagnostic IDs and machine-readable decisions. Compare human and structured outputs and equivalent analyses across incidental order and environment, allowing declared nondeterminism. Exercise noninteractive operation without AI and hostile content. | Interface inspection and positive, negative and hostile fixtures. | No |

<a id="vr-019"></a>

### VR-019 Plan approval, roles and capability

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-019-01 | T | Independently rederive AF-014 plan validity under the exact bound validation policy and dependencies and check any AF-016 citation. Rebuild the AF-032 approval message from all three checked source commitments, plan and authorization. Verify validity, trust and role authorization of the mandatory authorization record signature and exact canonical plan digest, including the manifest bindings. A missing or unauthenticated approval prevents verified success. Verify actual keys against declared identifiers and authorized roles, algorithms and keys under explicit external policy independently of historical identities. Check DR-047 purpose separation, AF-008 namespaces, hashes, AF-029 profiles and role-specific selection rules including constraints on reuse, AF-030 acknowledgment authority and limitations. | Canonical plan, authorization and manifest, detached signatures, decoded public keys and external policies. | Yes |
| VR-019-02 | E | Establish all DR-004 and AF-015 gates independently before migration signing. Apply authorization per operation, role, algorithm and key. Enforce RC-011 and DR-051 including mandatory initial ATTEST and public AF-031 checks. Keep VR-026 repository authentication distinct. | Where available, gate outcomes and signer invocation evidence. A supplied report attestation can be checked with public inputs. | No |
| VR-019-03 | Q | Exercise valid and rejected signed approval, shared and distinct roles, separation of duties, historical-only capabilities, and mandatory initial and optional subsequent report attestation. Observe zero migration signing for rejected plans and independent verification without signing access. | Authorization and capability fixtures, signer observations and public-only verifier inputs. | No |

<a id="vr-020"></a>

### VR-020 Construction lifecycle

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-020-01 | E | Require a new or explicitly empty, nonaliasing destination and isolated construction. Account for initialization-created HEAD and enforce OC-017 absence and transition checks. Finalize refs only after required objects succeed. Enforce DR-043 finalization and exclusive control through independent construction verification and public checking of the signed assertion. Require DR-051 delivery for completion. Distinguish lifecycle outcomes and retain failure artifacts without granting success, subject to DR-038 on impossible delivery. Keep source immutability and operator-controlled publication. | Where available, observed staging, state changes and execution outcomes. | No |
| VR-020-02 | Q | Test valid and unsuitable destinations, interrupted construction before finalization, retained failure artifacts, distinct statuses and absence of source writes or automatic publication. | Fault-injected execution fixtures, state and tool observations. | No |

<a id="vr-021"></a>

### VR-021 Snapshot objectives and remediation boundary

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-021-01 | T | Apply exact checks plus VR-004-02 at construction. Evaluate current selected destination refs and closure for subsequent exact verification. For historical verification recompute commitments using authenticated historical refs, roots and available physical objects and authenticated historical HEAD. For exact verification inspect actual HEAD, including administrative configuration, separately from mapped refs. Check AF-020 limits on retrospective cleanliness findings. Identify objective, evaluated snapshots, missing evidence and retention limits. Exclude later changes from the original claim and evaluate correspondence independently of remediation. | Current or historical ref and root evidence, physical objects, plan, manifest and evaluated report. | Yes |
| VR-021-02 | E | Where remediation tooling is admitted, preserve and separately attribute migrated history and keep corrective changes separately authorized without automatic commit, signing or publication. | Where available, historical and later snapshots and observed remediation behavior. | No |
| VR-021-03 | Q | Exercise later development, moved refs, missing historical evidence, and conditional remediation independence and attribution. | Historical and exact comparison fixtures and observed remediation operations. | No |

<a id="vr-022"></a>

### VR-022 Resource exhaustion

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-022-01 | T | Check disclosed diagnostic limits against approved scan policy and available coverage evidence. Mandatory incomplete evidence precludes verified success. | Required diagnostic evidence, resource and scan policies, report coverage and original inputs. | Yes |
| VR-022-02 | E | Enforce DR-038 safety bounds and selected budgets, including RC-005 probe bounds. Reject on exhaustion and classify it distinctly when reporting remains possible. Permit partial diagnostics only under explicit policy with unscanned coverage disclosed. | Where available, policy, budget observations and stage diagnostics. | No |
| VR-022-03 | Q | Review checked arithmetic, operational limits, environmental assumptions and failure paths. Exercise exhaustion for sizes and counts, edges, depth, candidates, scanning, parsing, reports, external tools, memory, compute and storage. | Budget documentation, boundary fixtures and fault injection. | No |

<a id="vr-023"></a>

### VR-023 Codec admissibility, HEAD and runtime capability

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-023-01 | T | Authenticate and independently apply AF-010 and OC-020 under DR-042 to the entire unfiltered source closure and every actual final image in its own format. Check physical extraction, round trips, fields, native targets, lowercase spellings and layout admission. Require positive proof even for unusual forms. Verify OC-003 distinctions, evidence, ranges and root attribution. Fail proven violations including faithfully reproduced defects and unsupported scoped structures. Missing proof cannot justify inapplicability. Reject a claimed empty migration under VR-024-02. Prove any empty type-specific domain and retain profile checks. | Exact original and destination bytes, native occurrences, profiles, plan, manifest and diagnostics. | Yes |
| VR-023-02 | T | Check selection and symbolic closure, exact immediate targets, nonempty migration scope even with unborn HEAD, and required preservation or administrative configuration of HEAD. Require the recorded actual source HEAD to satisfy the initial admitted profile even when excluded from scope. Verify actual HEAD in the applicable snapshot and exact plan intent. Verify the admitted unresolved endpoint separately from the object mapping. | Physical or authenticated historical reference evidence, snapshots, approved plan and mapping. | Yes |
| VR-023-03 | E | Run mandatory capability probes for each stage, including independent verification, bind results to actual use, and block failures. Require RC-006 isolated complete-namespace rehearsal before migration signing, RC-008 writer and applicable conditional gates, and independent full physical and logical readback in addition to every literal write check. | Local capability reports, environment and isolated preflight observations, and read-back evidence where available. | No |
| VR-023-04 | Q | Qualify exact Git and cryptographic interfaces and the files backend, including mandatory sequential creation controls and RCT-008 when applicable. Exercise codec round trips, physical reads independent of admission, rejected forms and unusual conforming transformations, exact signature boundaries and interoperability, symbolic and administrative HEAD, hostile runtimes and representability failures. | Independently specified fixtures, documented interfaces and controlled observations. | No |

<a id="vr-024"></a>

### VR-024 Physical inventory and disposition assurance

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-024-01 | T | Always authenticate the exact approved plan, all three source commitments and signed manifest bindings. Recompute the canonical AF-026 collection digest and AF-011 projection. Check OC-018–019 and OC-021–023 against the recorded domain, including original format and layout, directories, ref bytes, exclusion evidence, exact extent partitions, identity, every recorded copy and same-pack selector associations. Check both immutable policy identities, METADATA path roles, pair joins, MTME length from recorded counts and every ordinary and cruft occurrence. Check discovery equality independently of Git-selected copies. Require recorded $E=F=D=L$ and true/FOUND for every logical object. Reject even matching omissions. Compare scoped frames with their records. Reject unsupported arrangements, unknown storage or contradictions evidenced by the record or independently established for that historical input. | Plan, authorization, manifest, collections, profiles, scoped bytes and available corroboration. | Yes |
| VR-024-02 | T | Always derive unfiltered base closure from selected tips and ordinary explicit roots. Require $H=A=I=X=\varnothing$, identical base and final reachability, exact explicit roots, mapped roots and mapping domain. Require `dispositions` present and exactly `[]` independently in the authorized plan and signed manifest. Reject nonempty values even when identical. Recompute recognition and ambiguity over all logical candidates regardless of conformance. Require nonempty L and nonempty selected native domain under DR-048 even for fully signed evidence. A proved empty migration fails, never NOT_APPLICABLE. | AF-026–027, native graph, DR-011 decisions, public approval, manifest and actual destination scope. | Yes |
| VR-024-03 | T | For every independent objective access the original source under DR-052 and independently establish the historical boundary, original configuration and layout, directories, all ref layers, file and copy bytes, identity, exact physical dependencies, faithful views, discovery outcomes and absence of further objects. Repeat OC-018–019, OC-021–023 and RC-008 and RC-010 reader comparisons on that evidence. Recompute original file commitments and MTME structure and independently prove the permitted view differences. Recompute both inventories and disposition coverage against that evidence. | Original repository with independently established complete original state and applicable continuity and historical evidence. | Yes |
| VR-024-04 | E | At ingestion, validation and execution independently establish complete storage by ordinary qualified inspection without repair or recovery, enforce DR-039 equality, block unsupported states, require the applicable empty arrays, and reject stale evidence before construction or migration signing. Require DR-048 outcomes, original OC-021 inspection, RC-010 view fidelity, OC-023 exclusion, configuration and replacement isolation, OC-018 physical discovery and RC-008 corroboration. Preserve source and original ordinary view. | Inspection, checked capture and stage-local capability evidence where available. | No |
| VR-024-05 | Q | Exercise the supported census and rejection paths, absence of recovery attempts, ambiguity, rejection of missing and nonempty arrays, stale plans and historical evidence loss. | VT-036–037, VT-046–054, RCT-001, RCT-005–012, RCT-015 and independent fixture oracles. | No |

All three objectives require VR-024-01–03. For each original file repeat raw byte, identity, dependency selector, association, config and MTME checks, even for excluded paths. Never interpret opaque acceleration data semantically or infer age truth. Independently compare each actual view under RC-010. Distinguish syntax and recorded membership from proof of edges and physical completeness. For OC-018 parse every original layer and verify every required target and packed peel, including shadowed and excluded records, using the actual tag chain bytes through the final target. An ID, type or digest alone proves no edge. Report record checks separately from reinspection. Missing mandatory original proof prevents VERIFIED, even for a later scoped destination. An established original omission or false peel fails. Distinguish later changes and unavailable proof under VR-025. Require actual complete destination inspection at construction. Never infer prior process behavior or global later absence from evidence of exclusion.

<a id="vr-025"></a>

### VR-025 Sound acceptance and delivery

| Criterion | Category | Property to evaluate | Applicable evidence | Transformation acceptance |
| --- | --- | --- | --- | --- |
| VR-025-01 | E | Independently establish the claim, criterion registry, applicability, instance coverage and complete justified result set. Enforce the positive completion gate below. | Requested claim, policies, stable inputs, independent derivations and results. | No |
| VR-025-02 | E | Deliver and consume only an invocation-bound result under AF-028. Enforce DR-050 through final delivery. Prevent stale, partial, exceptional or inconsistent success. | Finalized outputs and trusted completion channel. | No |
| VR-025-03 | Q | Establish coverage of the authorized proposition by the predicates, review common failure modes and acceptance logic, and inject faults through final consumption. | Traceability arguments, implementation review, independent oracles and VT-038. | No |

These requirements govern the verifier itself. They do not add self-referential transformation criteria or require the original migration's execution logs.

## Mandatory transformation catalogue

Transformation-verification v10 uses exactly the 26 T rows above plus applicable policy additions. Read each property and evidence cell conjunctively with the corresponding entry below. Derive domains independently from the requested claim and underlying inputs before comparison to supplied records. Each row includes its global checks. Only the stated exceptions permit whole-row NOT_APPLICABLE. Prove empty subdomains by closed enumeration and positively verify corresponding absences and global rules. For every row missing required evidence means INDETERMINATE absent established failure, subject to operational precedence below. Every falsifier assumes a matching positive control and independent recomputation of incidental bindings.

| Criterion | Independent domain and required positive witness | Permitted inapplicability | Falsifier |
| --- | --- | --- | --- |
| VR-002-01 | Both actual stores and selected profiles agree with DR-002 and approved pair | Never | Wrong destination format |
| VR-003-01 | All original layers, roots, tips and reachable frames yield exact plan scope and snapshot | Never | Drop shadow layer |
| VR-004-01 | Both closures and raw mapping rows prove type-preserving bijection and destination commitment | Never | Duplicate destination row |
| VR-004-02 | Entire constructed store, physical copies, refs and absences equal authorized images and namespace | Subsequent exact or historical | Extra unreachable blob |
| VR-005-01 | Every native position and named relationship has the ordered mapped counterpart, including external evidence where admitted | Never | Exchange parents |
| VR-006-01 | All paired payload spans match bytewise after only approved changes | Never | Change timezone spelling |
| VR-007-01 | Complete scan regions and candidate universe yield exactly retained occurrences, choices and output splices | Never | Omit ambiguous match |
| VR-008-01 | All scoped blobs classified, eligible regions and paths reconciled with diagnostics, zero blob edits | Never | Drop shared path |
| VR-009-01 | All vertices, native edges and decision dependencies yield complete acyclic SCC analysis and satisfied prerequisites | Never | Semantic self-loop |
| VR-010-01 | Every association covered by manifest and each required insertion at exact signed position with earlier blocks intact | Never | Alter prior block |
| VR-011-01 | All scoped structures, unsigned cases, messages and images establish AF-018 assessments, dispositions and native signing state | Never | NONE with commit |
| VR-012-01 | Entire typed artifact closure and actual manifest signature satisfy canonical commitments and public policy | Never | Substitute manifest key |
| VR-013-01 | Every requested hop and intermediate boundary independently verified and composed in order | Single hop | Change intermediate root |
| VR-014-01 | All input and image identities, frame equivalence classes and anomalies reconciled with evidenced classifications | Never | Hide serialization collapse |
| VR-015-01 | Complete native closure and feature survey establish local availability, admitted effects and exclusions | Never | Omit required parent |
| VR-016-01 | All applicable special features and external endpoints satisfy their contracts including notes diagnostics | Proven absence of all applicable special features | Rename notes entry |
| VR-017-01 | Entire original resolution environment and all candidate queries agree with authenticated inventory and actual census | Never | Miss out-of-scope candidate |
| VR-018-01 | All expected diagnostics, locations and joins match independently derived violations and coverage | Never | Swap guidance |
| VR-019-01 | Complete validation check set, approval message, all role constraints and required actions pass under bound policies | Never | Substitute validation policy |
| VR-021-01 | Requested observation, both snapshots, HEAD and retention limits agree with actual objective | Never | Use old tips for exact |
| VR-022-01 | All required scan regions and limitations reconcile with approved bounds and completed coverage | Never | Hide skipped region |
| VR-023-01 | Every original scoped frame and final image independently meets pinned codec rules | Never | Preserve duplicate tree name |
| VR-023-02 | All selected names, symbolic steps, roots and both HEAD states satisfy closure and intent | Never | Flatten symbolic hop |
| VR-024-01 | All recorded files, copies, discovery and projection facts reconcile with three authenticated commitments | Never | Redirect delta selector |
| VR-024-02 | Independently traversed base and final sets agree, both nonempty, all logical objects visible and both arrays empty | Never | Remove dispositions |
| VR-024-03 | Entire original repository boundary including every unselected copy and ref layer independently reestablished under DR-052 | Never | False shadowed peel |

Reserve all VR identifiers for the specification. The independently approved verification PolicyRef SHALL commit the complete ordered extension list, including empty, with unique IDs of form `ext/<owner>/<name>/<version>` (each segment one or more lowercase ASCII letters, digits or hyphens, owner assigned by external policy), sorted by ID. Bind each definition by immutable PolicyRef including dependencies, obligation, independent domain, evidence, applicability, missing-proof rule and matched falsifier. Each listed criterion requires a result even when inapplicable. Reject duplicate IDs before indexing any registry or results, collisions, aliases, substitutions, additions outside the approved list and weakened base rules.

For composition request a fixed ordered list of hop plan and manifest identities, objectives and boundaries. Require fresh completed independent evaluations for every hop with each original source and all corresponding destination bytes. Require equal intermediate repository identity, format, scope, roots, refs, HEAD, snapshot and typed bytes on each compared boundary. For explicitly requested compatible restrictions independently derive the common closed scope and its commitments on both sides, prove closure and agreement, and label the restricted result. Still verify every entire authorized hop. Check composed object and ref maps explicitly. No implicit restriction or extrapolation. Deliver earlier hop reports in order and use the final hop AF-019 with VR-013-01 covering the composite in addition to its local checks. Pin the request in its verification policy and bind earlier completed canonical reports by indexed AF-028 external-mappings items. Use item IDs `hop-` followed by the zero-based AF-003 U64 in request order and commit the exact canonical AF-019 bytes. The policy fixes item membership and ordering. Independently resolve each earlier report and evidence closure. No report cites itself. A failed boundary blocks the composite even when single hops pass. Repository authentication yields separate outcomes for actual destinations only.

## Positive completion

Apply this gate to independent transformation verification. Only VERIFIED for the requested objective may signal independent verification success. For AF-031 repository authentication require its separate positive gate and status. For ATTEST and migration completion apply the [distinct acceptance predicates](mathematical-model.md#distinct-acceptance-predicates). Bind separate operation and terminal outcome discriminators to each trusted handoff. Never alias the success signals of verification, each repository authentication objective, attestation, migration completion or SOURCE_EMPTY. Require matching operation-specific failure statuses for substantive rejection, insufficient proof and operational failure. A completed call conveying a negative decision grants no positive authority.

The verifier SHALL implement the following small decision boundary or an equivalent independently reviewable mechanism. Every invocation starts without a success value. No failure counter, empty error list, default return, exception handler or cleanup path may confer success.

1. Fix the requested claim and immutable input identities independently of the producer. Resolve and authenticate the supported specification and all required policies and profiles before relying on them. Load the complete registry of T rows, plus mandatory external criteria with unique supported IDs and definitions. Require exact registry integrity against the selected specification. Reject collisions, unsupported versions, incomplete loading, weaker defaults and policy downgrades. A manifest, previous report or set of callbacks that happened to run cannot define this registry.
2. Derive applicability for every ID and independently enumerate each required instance domain, including all objects, occurrences, refs, decisions, mappings, signatures and evidence relevant to that criterion. Require successful traversal through validated end conditions and reconcile both directions against required records before closing a domain. Require complete parsing, successful reads and valid framing. Failed lookup proves no absence. A missing independently known member is a disagreement. Exhaustion may stop evaluation but cannot reduce scope, sample required instances or change the claim. Include VR-004-02 in every result set and cover both sides of VR-023-01. Reject empty migration domains. Empty subdomains cannot waive canonical binding, approval, manifest authentication, inventory reconciliation, empty dispositions, closure, HEAD or other unconditional checks.
3. Start each criterion unresolved. Accept one final result per required ID only from the corresponding independent evaluation on these inputs. Check duplicates before indexing. Require PASS to cover every applicable instance, with no outstanding work, errors or contradictions. Require an evidence-backed reason for NOT_APPLICABLE. Unknown applicability stays INDETERMINATE. Never treat an unsupported mandatory rule, omitted instance, partial parse, failed iterator, malformed, missing, duplicate, surplus or unresolved result as successful. Optional findings and diagnostics cannot discharge a mandatory result.
4. Check AF-032 VerifiedState and both affirmative assertions against the independent evidence for any proposed success. Seal the evaluated inputs, complete results and coverage together before the sole positive decision. Independently check exact key equality, permitted outcomes, applicability justifications and completeness under the [model](mathematical-model.md#transformation-verification-acceptance). Ensure all applicable local execution gates, including capability, isolation and required teardown checks, are satisfied. A provisional positive decision SHALL remain internal until AF-028 completion. Recheck bindings and derive the delivered status from that same sealed decision. Any intervening failure invalidates pending success. No branch can resume from a previous positive decision.

Apply this precedence when a valid completed response can be delivered.

| Condition in precedence order | Conclusion |
| --- | --- |
| Internal or operational failure prevents required evaluation or finalization, including unsafe evidence capture or delivery, detected exhaustion, failed local capability, policy loader failure or a broken result aggregator | OPERATIONAL_ERROR. Preserve established results including any proven failures when possible. An undeliverable error report yields no conclusion. |
| Evaluation completes with an established applicable transformation violation | NOT_VERIFIED, even if other evidence is unavailable. |
| No established violation and required evidence, applicability or results remain insufficient | INDETERMINATE. Identify each unresolved claim. |
| Every positive prerequisite holds and release succeeds | VERIFIED, limited to the bound claim. |

An unavailable historical record can be an evidence gap. An I/O error preventing its evaluation is an operational failure. Neither implies repository damage. A failed assertion in the migration differs from a malfunction of the evaluator. A failure confined to original Q or E evidence cannot by itself refute the transformation. Failure of this verifier's own mandatory E gate blocks its success. If no consistent completed response reaches the consumer, the invocation has **no conclusion**. This is an absence of result, never a fifth conclusion or an implied OPERATIONAL_ERROR report.

### Independence review

Qualification SHALL trace each conjunct of the proposition to checks and independent fixture expectations, including the sound interpretation of policy extensions. Review shared decoder, inventory, graph traversal, policy, canonical serialization and aggregation defects that could make producer and verifier agree on the same wrong answer. Independently derive expected domains, edges, transformations and commitments from authoritative bytes and policy. Do not trust producer caches, generated mappings, decoded graphs, candidate lists or counters as oracles. Require targeted counterexamples for omitted objects, swapped repeated edges, ambiguous policy rules, duplicate keys and alternate encodings. Shared primitives are permissible where qualified with independent specifications, known-answer vectors and fault tests. Use separate derivations or a second implementation where remaining common-mode risk cannot otherwise be resolved. Withhold qualification if the case for soundness fails.

## Repository authentication

<a id="vr-026"></a>
**VR-026.** This separate VERIFY mode has two state predicates under [DR-053](design-requirements.md#dr-053) and the [model](mathematical-model.md#distinct-acceptance-predicates). Neither is a T criterion or an AF-019 transformation result. Fix the intended operation, objective and destination before inspection. Historical-state is the default within this mode. Never downgrade an exact request on failure.

1. Establish AF-031 trust, construction result and all signed bindings including the two exact earlier file digests, using only the four supplied evidence files and independent verifier trust configuration. Require valid canonical V under the fixed specification. Identify the migration by signed source and destination identities, plan, authorization and manifest identifiers and report digest. Check any expected context independently supplied. Do not infer trust from an embedded key or a report's assertion of its own validity.
2. Require RC-011 current-reader qualification, isolation, stable protected access and actual physical inspection, independent retrieval and discovery. A missing destination cannot pass. Check the actual format. Validate original scope, names, immediate symbolic chains, resolved types, authorized roots and actual historical HEAD including unborn absence within the original table. Determine selected HEAD membership from V. Require complete typed traversal from every original tip and explicit root. Reconcile closure both ways with every inline inventory row. Reject extra, duplicate or missing rows even if counts match.
3. Obtain every required original frame from the **current repository**, including unreachable objects. Recompute native ID, check type, exact length, physical copies and dependencies, parse all native occurrences independently and check targets, order, identity and closure. Apply the supported destination codec. Recompute both snapshot and logical commitments per the model from actual bytes. Check every byte including signed object contents without repeating signer authority or historical crypto evaluation. A cache, recorded digest, inventory listing or ref walk alone is insufficient.
4. For HISTORICAL_STATE use the authenticated original reference inventory, roots and HEAD. Permit current changes and additions outside the required population subject to safe inspection. Do not compare historical absence to current branch existence. Report **HISTORICAL_STATE_AUTHENTICATED** only for that migrated population and historical reference statement. Explicitly exclude current tips, later additions and development history.
5. For EXACT_STATE additionally compare the entire independently enumerated current logical key set for equality and all effective names, kinds, direct IDs, symbolic targets, resolutions, HEAD and required absences for exact equality. Account for every ref layer and reject extra logical records. Recompute both commitments over the whole actual logical state with original explicit roots and HEAD membership. Report **EXACT_STATE_AUTHENTICATED** only on complete equality. Identical validated copies, compression, supported repacking, equivalent ref storage and supported acceleration changes alone do not change either logical claim.
6. Require fresh AF-028 completion, including capability evidence, checked outputs and matching operation-specific status. Apply VR-025 precedence. A preventing execution, access I/O, resource or delivery failure gives OPERATIONAL_ERROR if deliverable, otherwise no result. On completed evaluation use AUTHENTICATION_FAILED for proven mismatch (including established corruption, missing member after complete inspection or altered signature bytes) or rejected trust, identifying which failed. Use INDETERMINATE for insufficient evidence without established failure, including unavailable repository, missing input or unsupported current interpretation. Failed lookup alone proves no absence. Preserve known findings. Neither failure nor uncertainty by itself establishes an incorrect original migration.

Qualify both predicates independently of the producer with VT-056. Separate safe physical access from the scope of the authenticated historical claim. An untrusted earlier signer need not be independently assessed by this consumer. Mandatory initial verification still requires actual proof of both earlier authorizations.

## Design traceability

Each range is inclusive. Design identifiers refer to the [normative requirements](design-requirements.md). A parent VR link traces to its criterion rows above. The proposed fixtures link to those parents and identify which categories they exercise.

| Design requirements | Verification obligations |
| --- | --- |
| DR-001 | VR-001, VR-020 |
| DR-002 | VR-002, VR-015, VR-019 |
| DR-003 | VR-002, VR-003, VR-009, VR-018 |
| DR-004 | VR-002, VR-003, VR-009, VR-017, VR-019, VR-020 |
| DR-005 | VR-001, VR-014, VR-015, VR-018 |
| DR-006 | VR-003, VR-004, VR-005, VR-015 |
| DR-007 | VR-004, VR-005, VR-023 |
| DR-008 | VR-005, VR-006, VR-016 |
| DR-009 | VR-006 |
| DR-010–DR-011 | VR-007, VR-009, VR-012, VR-017 |
| DR-012 | VR-006, VR-008, VR-018 |
| DR-013 | VR-009 |
| DR-014–DR-016 | VR-004, VR-005, VR-006, VR-007, VR-010, VR-011 |
| DR-017–DR-018 | VR-002, VR-011, VR-012, VR-015 |
| DR-019 | VR-003, VR-017 |
| DR-020–DR-021 | VR-004, VR-012, VR-014, VR-019, VR-021 |
| DR-022 | VR-003–VR-012, VR-014, VR-017, VR-019, VR-021, VR-025 |
| DR-023 | VR-010, VR-013, VR-014, VR-018 |
| DR-024 | VR-005, VR-006, VR-011, VR-015 |
| DR-025–DR-026 | VR-005, VR-006, VR-015, VR-016 |
| DR-027 | VR-001, VR-005, VR-011, VR-015, VR-016 |
| DR-028 | VR-001, VR-003, VR-015 |
| DR-029 | VR-006, VR-008, VR-018, VR-021 |
| DR-030 | VR-018, VR-021 |
| DR-031 | VR-002, VR-014, VR-018 |
| DR-032–DR-034 | VR-011, VR-012, VR-014, VR-018, VR-019 |
| DR-035 | VR-001, VR-004, VR-014, VR-020–021 |
| DR-050 | VR-001, VR-018, VR-022, VR-025 |
| DR-048–049 | VR-002–005, VR-015, VR-017–020, VR-023–025 |
| DR-047 | VR-002, VR-011–012, VR-019, VR-023 |
| DR-044–046 | VR-002, VR-011–014, VR-018–019, VR-021, VR-023, VR-025 |
| DR-042 | VR-002–007, VR-009, VR-013–015, VR-017–019, VR-023–025 |
| DR-043 | VR-004–005, VR-012, VR-018, VR-020–021, VR-023, VR-025 |
| DR-036 | VR-003, VR-004, VR-014, VR-021 |
| DR-053 | VR-026, AF-031–032, RC-011, VT-056 |
| DR-051–052 | VR-001, VR-003–004, VR-011–013, VR-017–021, VR-024–025, RC-011, AF-031 |
| DR-037 | VR-007, VR-017, VR-021 |
| DR-038 | VR-014, VR-018, VR-022, VR-023, VR-025 |
| DR-041 | VR-014, VR-018–019, VR-021–025 |
| DR-039–040 | VR-003, VR-007–009, VR-015, VR-017, VR-019, VR-024 |
| DR-001–DR-009, DR-015–DR-022, DR-024–DR-028, DR-031–DR-035 | VR-023 and detailed traceability below |

Apply VR-024 also to DR-004, DR-006, DR-010–012, DR-019–022 and DR-037.

## Codec and runtime traceability

| Requirements | Criteria | Vectors and proposed fixtures |
| --- | --- | --- |
| OC-003, OC-005–008, OC-020, RC-005–007, AF-009–010 | VR-003-01, VR-018-01–VR-018-03, VR-023-01, VR-023-04, VR-024 | OCV-002–005, OCV-014, OCV-018–019, RCT-004–005, VT-031, VT-039–040 |
| OC-015–019, RC-007–008, RC-010, AF-017, AF-019–020, AF-028 | VR-004-01–VR-004-02, VR-020, VR-021, VR-025 | RCT-005–009, RCT-015, VT-025, VT-041 |
| OC-012–014, AF-008, AF-018, AF-022, AF-028–030, RC-009 | VR-011, VR-012, VR-019, VR-023, VR-025 | OCV-013, VT-007, VT-028, VT-033, VT-042–044, RCT-013–014, RCT-016 |
| OC-014, RC-009, AF-003, AF-008, AF-015–016, AF-029 | VR-011, VR-012, VR-019, VR-023 | VT-045, RCT-013 |
| AF-008, AF-015–016, AF-019–020, AF-022, AF-025, AF-028, AF-031–032, RC-009, RC-011 | VR-012-01, VR-019-01, VR-025, VR-026 | RCT-013, VT-055–056 |
| DR-050, AF-023, AF-028, RC-004–005, platform §3 | VR-001-01–VR-001-02, VR-018-02, VR-022, VR-025 | VT-054, RCT-011–012 |
| OC-021–023, AF-026, AF-029, RC-004–005, RC-007–010 | VR-001, VR-004-02, VR-011, VR-015, VR-024-01–VR-024-05 | OCV-020–022, VT-051–053, RCT-005–007, RCT-009–012, RCT-015 |
| OC-015–019, OC-021–023, AF-026, RC-005–008, RC-010 | VR-003–004, VR-015, VR-020, VR-023–024 | OCV-011–012, VT-046–050, RCT-001, RCT-005–010, RCT-015 |
| OC-001–OC-005 | VR-004-01, VR-006-01, VR-014-01, VR-023-01, VR-023-04 | OCV-001–OCV-004, VT-002, VT-013, VT-031 |
| OC-006–OC-011 | VR-005-01, VR-006-01, VR-007-01, VR-010-01, VR-023-01 | OCV-005–OCV-009, OCV-015–OCV-018, VT-005, VT-031–VT-032 |
| OC-012–OC-014 | VR-011-01–VR-011-03, VR-019-02, VR-023-04 | OCV-013–OCV-014, VT-007, VT-028, VT-033 |
| OC-015–OC-018 | VR-003-01, VR-005-01, VR-015-01, VR-016-01, VR-020-01, VR-021-01, VR-023-02–VR-023-04 | OCV-010–OCV-012, VT-019, VT-034–VT-035 |
| OC-019, RC-010, AF-026–027 | VR-024-01–VR-024-05, VR-017-01–VR-017-03 | RCT-015, VT-036–037 |
| RC-001–RC-009, AF-025 | VR-001-01–VR-001-02, VR-002-03, VR-014-02, VR-019-02, VR-022-02–VR-022-03, VR-023-03–VR-023-04 | RCT-001–RCT-014, RCT-016, VT-011, VT-027, VT-033–VT-035 |

## Test requirements

Use independently specified fixture expectations for exact bytes, expected graph, ref mappings, policy decisions, and diagnostics. Include real Git-compatible artifacts for supported profiles. Controlled fault injection MAY exercise otherwise impractical collision conditions, with simulated results clearly identified. All fixtures are proposed qualification activities. The criteria column identifies the properties each fixture exercises. For each negative fixture first verify its own unmodified valid baseline through the same applicable checks. Isolate the targeted difference, preserving unrelated facts and recomputing dependent digests and bindings unless testing staleness. Assert the affected criterion, exact expected reason, failure classification and source integrity. Require the identity mutation to leave the positive outcome intact. A different baseline, unrelated rejection or no-op cannot satisfy a negative test. Assert absence of verified success for a failed or incomplete mandatory transformation criterion. Failures confined to original Q or E support only their respective assurance findings. The current verifier must also pass its own mandatory gates under VR-025. Fixtures exercise the initial implementation unless expressly marked conditional. Future feature fixtures become applicable only when the corresponding feature is admitted.

| Test ID | Criteria exercised | Class and fixture | Required outcome and obligations |
| --- | --- | --- | --- |
| VT-001 | Q/T | Positive. All format pairs with multiple roots, disconnected histories, ordered merge parents, branches, admitted symbolic refs and applicable HEAD, annotated and lightweight tags, and a nested tag. | Verify complete scoped object and ref mappings, tag nesting, and tree relationships. Reordering parents or peeling a tag ref fails. VR-002, VR-004, VR-005 |
| VT-002 | T | Positive and boundary. Empty, binary, and symlink blobs, shared blob paths, raw tree entry names, and executable entries. | Preserve all bytes and modes, report intended path contexts, including executable entries. VR-005, VR-006, VR-008 |
| VT-003 | T | Boundary. Full and abbreviated IDs, minimum length minus one, the exact threshold, mixed case, longer hex runs, out-of-scope candidates, and zero, one, or multiple candidates. | Resolve exactly under policy, preserve unmatched text, and require review for ambiguity. Check both approved candidate selection and approved preservation. VR-007, VR-008 |
| VT-004 | Q/E/T | Negative and recovery. Self-reference, a metadata-only cycle, and a cycle involving an ancestor's metadata reference to a descendant. | Report SCC members and implicated occurrences and native edges. For acyclic inputs without a recorded order, verify derivation of a prerequisite-respecting order. A reviewed semantic preservation can permit construction. A changed native edge cannot clear the failure. VR-009 |
| VT-005 | T | Boundary and adversarial. Empty and unusual messages, missing final newline, unusual whitespace, non-UTF-8 metadata, earlier blocks, and spoofed or ambiguous delimiters. | Apply exact byte splices for admitted cases, retain subjects and historical blocks, reject unsupported forms, and distinguish claims from authenticated earlier provenance. VR-006, VR-007, VR-010 |
| VT-006 | Q/T | Positive and negative. Two commits or tags with otherwise identical payloads and distinct historical signatures, including a deterministic signing fixture. | Require distinct authenticated destination provenance and IDs. Detect a deliberately omitted discriminator or simulated output collision. VR-004, VR-010, VR-011, VR-014 |
| VT-007 | Q/T | Positive and negative. Unsigned input, invalid signatures, valid trusted and untrusted signatures, unavailable verification material, blocked repeated signatures, and inventory and rejection of unsupported signed mergetags. | Report individual historical results and exact dispositions or reject unsupported structures. Tampering with a new signature, its payload, or trusted key input fails verification. VR-011 |
| VT-008 | Q/E/T | Negative and adversarial. Stale refs, changed payload under a declared ID, edited plan, concurrent source changes, missing objects, and malformed but correctly hashed objects. | Reject inconsistent binding or unsupported scope, and distinguish available evidence of corruption from malformed serialization. VR-001, VR-003, VR-014 |
| VT-009 | Q/T | Adversarial. Tampered manifest, duplicate fields, numerically or textually noncanonical encodings, and correctly signed but false mapping or diagnostics. | Reject bad signature or schema, or fail independent consistency checks. A genuine manifest copied from another destination fails its binding. VR-004, VR-008, VR-012 |
| VT-010 | T | Adversarial. Modify a blob, identity field, preserved metadata span, tag ref, or tree mode and rebuild affected objects and signatures. | Reject unauthorized changes even when destination objects and signatures are internally valid. VR-005, VR-006, VR-007, VR-011 |
| VT-011 | Q/E | Adversarial and failure. Hostile Git configuration, hooks, filters, replacement refs, missing objects in a promisor store, directory aliases, and an interrupted signer. | Source-controlled code never runs. No implicit fetching, source mutation, publication, or verified status occurs. VR-001, VR-002, VR-014 |
| VT-012 | T | Positive and negative. Compose SHA-1 → SHA-256 → SHA-256 and compare structural correspondence with a direct migration. Swap an intermediate manifest or remove the original source. | Verify compatible links and preserved citations. Reject mismatched links and withhold full equivalence when mandatory inputs are missing. VR-010, VR-013, VR-014 |
| VT-013 | T | Boundary and adversarial. Empty encoding controls rejected for execution, single-object scope, independently generated commitment vectors, truncated frames, and swapped record order. | Match the specified commitments, enforce exact record encoding and order, and reject scope or snapshot inconsistencies. VR-003, VR-004, VR-012 |
| VT-014 | Q/E/T | Negative. Keep the completed destination and inject an internal serialization, comparison, or subprocess failure. | Report the failed stage and preserve evidence for diagnosis. A construction success indicator cannot override an independent verification failure. VR-002, VR-014 |
| VT-015 | T | Resolution matrix. No matches, only out-of-scope matches, one globally unique in-scope match, one in-scope and another out-of-scope match, and multiple in-scope matches. | Require records exactly when an in-scope candidate exists. Exercise diagnostic-only blobs with retained and omitted occurrences. Reject spurious records, omitted required records and incomplete sets. Verify aggregate scan coverage and diagnostic-only blob handling. Check both sets for retained records, exact bytes for ignored occurrences, automatic proposal only for the unique case, complete ambiguity reports, in-scope selection and explicit preservation of both ambiguous and automatically proposed substitutions. Unresolved ambiguity and an out-of-scope selection block execution. VR-007, VR-017 |
| VT-016 | Q/E/T | Staleness and scope changes. Introduce an eligible out-of-scope match after approval, leaving scoped bytes and refs intact. In another variant, add an eligible out-of-scope ID that affects no retained recognition record. Separately expand scope explicitly. | Reject the old plan as stale at validation and execution. Recompute sets, closure and dependencies after expansion and require approval of the new revision. Historical proof uses evidence of the old environment and discloses gaps where only current observations exist. VR-003, VR-007, VR-009, VR-017, VR-019 |
| VT-017 | Q/E/T | Core boundaries. Ordinary and bare repositories with packed refs, loose and packed/delta objects, LFS pointers and external IDs that resemble eligible Git IDs. Include scoped unsupported Gitlinks, notes semantics, grafts, replacements, isolated-storage violations and incomplete native closure. | Verify core contracts and equivalent scoped results across admitted storage. Preserve pointer bytes, exclude recognized LFS content IDs from Git resolution, and skip LFS filters. Detect affected unsupported features and reject absent a supported policy. Report unaffected features as applicable. Never infer local Gitlink targets or fetch missing objects. VR-001, VR-005, VR-006, VR-015 |
| VT-018 | T | Conditional Gitlink translation. Same-format changed external commits, an unrelated manifest with a coincident commit ID, incompatible format, and a mapping that collapses trees. | Require authentic applicable external evidence, preserved tree distinctions and unchanged blobs including .gitmodules. Check recognized URL diagnostics. Reject incorrect repository association, unsupported format and collapse. VR-005, VR-006, VR-014, VR-016 |
| VT-019 | T | Initial structural notes. Fanout names encode source IDs that change. | Verify historical notes commits, refs, note bytes and native tree structure. Disclose lost functional associations and report actionable obsolete associations. Reject rewritten entry names. VR-005, VR-006, VR-016, VR-018 |
| VT-020 | T | Conditional replacement and signed mergetag support. Exercise each extension when admitted, including incorrect effective mapping or embedded target. | Verify physical invariants separately from the effective replacement relation, and admitted embedded signature disposition, provenance and migrated parent correspondence. Reject incorrect associations. VR-005, VR-011, VR-016 |
| VT-021 | Q/E/T | Reporting and automation. Eligible obsolete blob references, shared paths, excluded content, functional limitations, blockers and hostile instructions in content. | Preserve blobs, disclose coverage and remediation locations, and check structured versus human results and documented statuses through all stages. Equivalent analysis remains stable without AI, and untrusted instructions confer no authority. VR-006, VR-008, VR-018 |
| VT-022 | Q/E/T | Approval and trust. Valid signed authorization, missing authorization record or detached signature, malformed or incorrect signature, correctly signed invalid or stale plan, and authorization for another digest. Exercise shared and distinct authorized roles, separation of duties and self-asserted or unauthorized keys or algorithms. | Reject every invalid or unauthorized execution with zero migration signer invocations. Verify valid authorization publicly and independently. Correct manifest binds the exact approved digest. Exercise permitted historical reading or verification with prohibited generation and report SHA-1 limits. VR-002, VR-012, VR-019 |
| VT-023 | Q/E | Required initial and requested subsequent attestation. Sign the AF-032 commitment for a completed independent report separately and substitute its manifest, snapshot, policy or results. | Verify with external public trust and reject substitutions. Independent verification requires no signing access. VR-014, VR-019 |
| VT-024 | Q/E | Interrupted construction and failed verification. Interrupt before ref finalization, keep failure artifacts and try an unsuitable target. | Check distinct lifecycle states, no premature ref finalization, unchanged source and no successful completion or publication. VR-001, VR-014, VR-020 |
| VT-025 | Q/T | Exact and historical snapshots. Verify immediately, then add ordinary and remediation commits and move refs. Remove historical source or destination objects, resolution or public evidence, or tamper with historical manifest evidence in negative variants. | Initial construction verification passes. Subsequent exact verification passes with unrelated development alone under policy. Moved scoped refs prevent exact equivalence. Historical verification succeeds with intact evidence and excludes later changes. Missing or tampered evidence prevents claims that depend on it. VR-003, VR-004, VR-012, VR-014, VR-017, VR-021 |
| VT-026 | Q/E | Conditional remediation tooling. Propose new notes associations or content fixes. | Preserve original migrated history, verify it independently, attribute later changes separately and confirm no automatic commit, signing or publication. VR-018, VR-021 |
| VT-027 | Q/E/T | Budget exhaustion and partial diagnostic coverage. Exercise the limits in VR-022 and a policy permitting partial scanning if supported. | Distinguish exhaustion from malformed input, unsupported features and verification failure. Fail safely on incomplete mandatory checks and report permitted partial scans with precise coverage limits. VR-014, VR-018, VR-022 |
| VT-028 | Q/E/T | Approved historical signature evidence unchanged, then change a classification, an outcome such as UNVERIFIABLE to VALID with independent TRUSTED status, or a disposition after authorization. Also provide additional public evidence only at later verification. | Accept unchanged binding when other checks pass. Reject substituted evidence before migration signing. Require revalidation and new signed authorization. Report later findings and discrepancies without altering the approved artifacts. VR-011-01–VR-011-03, VR-019-02 |
| VT-029 | Q/E/T | Correct key metadata, correct fingerprint with incorrect algorithm, correct algorithm with incorrect fingerprint, profile mismatch, and valid signatures using unsupported or externally unauthorized algorithms or keys. | Compare declarations to the actual decoded key, verify the fingerprint and enforce the applicable policy for each operation. Reject metadata mismatch and unauthorized signatures. VR-011-01, VR-012-01, VR-019-01–VR-019-03 |
| VT-030 | Q/E/T | Independently verify a valid migration without the original executable or qualification evidence. Use a qualified implementation's fixture with incorrect correspondence and internally valid Git objects and signatures. Exercise a valid transform with unobserved operations, a missing mandatory T result, false inapplicability, and reports claiming functional equivalence or complete historical execution assurance. | Accept the valid transformation on public evidence alone and limit the human-readable claim. Reject the incorrect correspondence, withhold VERIFIED for missing results, reject unjustified inapplicability and detect overclaims. Exercise mandatory initial and optional subsequent report attestation separately with public-only verification. VR-004-01, VR-005-01, VR-014-01–VR-014-03, VR-018-02, VR-019-03, VR-021-01 |
| VT-031 | Q/E/T | Both widths and all three admitted pairs. OCV-001–005, OCV-014, OCV-018–019, eight-byte mode boundary, empty messages, nested tags, shared targets, distinct ordered parents, admitted unusual identities and binary blobs. Vary fsck silence and warnings. | Require exact frames and recoverable spans even for physical positives rejected in scope. Preserve admitted bytes and positions. Block each OC-005–008 defect alone and combined, unsupported modes, Gitlinks, missing and wrong-type targets. Reject signed claims preserving defects or introducing one solely in a destination image. Verify failure even with recomputed hashes. VR-004–006, VR-023-01, VR-023-04 |
| VT-032 | Q/T | LF, CRLF, mixed, isolated CR, raw non-UTF-8, empty, blank and unterminated messages, successive and illustrative provenance, ambiguous delimiters, original-coordinate splices and splice-created delimiter or signature ambiguity. | Reconstruct exact bytes and expected block positions under OCV-006–OCV-009 and OCV-015–OCV-017. Preserve valid pre-subject blocks through successive migrations and report the informational finding. Reject an insertion-induced CR role change, including at the tag signature boundary, while preserving existing CRLF and unaffected isolated CR. Reject ambiguous reconstructions. VR-006-01, VR-007-01, VR-010-01 |
| VT-033 | Q/E/T | Unsigned and supported native historical signatures for both formats, blocked historical layouts and unsupported tag signatures. Construct and independently recover exact native SSHSIG signed payloads. Include missing tag LF boundary, nested tags, trailing or multiple candidate envelopes and non-native headers. | Inventory before rejection, verify precise payload and identifier and test documented interoperability. No unsupported case may trigger migration signing. Qualify all OC-012 armor pairs through RCT-013–014 and RCT-016. VR-011, VR-019-02, VR-023-04 |
| VT-034 | Q/E/T | Direct refs, symbolic chains and cycles including bound edges, detached, symbolic and unborn HEAD with additional roots, blocked empty selection, independently authorized administrative destination HEAD, unsupported namespaces, malformed ref discovery and representability failures. | Preserve immediate relationships and independently recompute actual and historical snapshot HEAD. Exclude an admissible source HEAD without adding roots. Reject a malformed or unsupported actual source HEAD even when excluded and paired with a valid administrative destination request. Authenticate administrative HEAD without a mapping entry. Reject incomplete discovery and storage name conflicts before migration signing. VR-003-01, VR-005-01, VR-021-01, VR-023-02–VR-023-04 |
| VT-035 | Q/E | Run applicable RCT probes with valid and defective executables/environments, changed executable or configuration, malformed output, timeout, unsafe fixtures and a verifier environment differing from execution. Include literal-write read-back mismatches. | Require stage-local evidence, exact read-back and rejection of unsupported dependency contracts. Reject reuse across changed environment and authorization bypass. Observe no source, network or real signer side effects during probes. VR-001, VR-019-02, VR-022, VR-023-03–VR-023-04 |
| VT-036 | Q/E/T | Indexed and unindexed packs, orphan indexes, duplicate and conflicting copies, unknown storage, ordinary enumeration/lookup differences and changed physical evidence with fixed logical IDs. | Reject unindexed packs and orphan indexes before disposition. For supported storage require complete independent physical accounting. Distinguish confirmed absence from failed observation. Invalidate stale approvals. Exercise mandatory original completeness and unavailable original files. VR-003, VR-017, VR-024 |
| VT-037 | Q/E/T | Inject unilateral and joint Git omissions, missing or nonempty object disposition arrays, ordinary additional roots, out-of-scope prefix ambiguity, full identifiers and empty scope. | Reject all omissions and invalid arrays even with consistent signatures. Reject empty migration claims. Verify complete discovery, equal base and final closure, mapped explicit roots and conservative resolution. Retain synthetic general-model controls for per-object decisions, inclusion conflicts and exclusions separately. They grant no initial-release admission and require no nonempty disposition implementation or UI. VR-007–009, VR-019, VR-024 |
| VT-038 | Q/E | [Inject verification failures](../experiments/git-experiments/verification-completion-proposal.md) from inventory and policy resolution through publication, attestation and replay. | Check the independent proposition and actual consumer outcome, including absence of a conclusion. Reject false success even after all checks pass if finalization fails. VR-014, VR-018–019, VR-021–025 |
| VT-039 | Q/E/T | Switch scope for a packed defective competitor sharing a seven-digit prefix with a selected object. Include a full-width token naming only the competitor. Separately vary an unreachable missing parent and a missing delta base. | Allow safe unrelated defects under DR-028. Require both prefix candidates, untouched full token without individual record and complete inventories. Select via ref or ordinary root and require fresh checks, blocking on defect or missing native target. Missing storage base always blocks. Reject filtered closure and stale authorization. VR-003, VR-007–009, VR-015, VR-017, VR-019, VR-023–024 |
| VT-040 | Q/E/T | Complete eligible proposal, duplicate-name tree shared through ancestor, merge, tag and explicit root, unreadable target with recoverable historical signature, missing tip, insufficient rule evidence and signed profile substitution. | Require reviewable plan for the positive and complete blocked proposal for the known tree with exact attribution. Dropping one path cannot clear it. Fail ingestion without plan for unestablished closure or missing mandatory evidence. Keep recoverable signature observations. Check AF-009 and AF-024 negatives, zero migration signing on rejection and VR-025 precedence including unavailable proof and interrupted delivery. VR-002–003, VR-011, VR-018–019, VR-023–025 |
| VT-041 | Q/E/T | Construction with identical validated copies, one mapped blob and authorized unborn HEAD in separate controls. Inject extra unreachable blob, missing image, conflicting copy, unknown storage, unauthorized direct or symbolic ref, wrong HEAD, incomplete census, change before public attestation verification or omitted VR-004-02. | Accept clean controls. No successful migration completion on any mutation, even with matching scoped snapshot. Distinguish proved violation, insufficient evidence and operational error. Later unrelated additions may pass scoped exact verification. Moved tips require historical comparison for the old state. Loss of old destination cleanliness evidence cannot prove past cleanliness or alone defeat later scoped checks with complete original source proof. VR-004, VR-020–021, VR-025 |
| VT-042 | Q/E/T | Historical SSH, OpenPGP and CMS, missing key, unsupported versus prohibited algorithm, expired and revoked together, untrusted, proven invalid and ambiguous evidence. | Permit accurate authorized outcomes under DR-045 including INVALID with explicit warning and action. Reject missing, duplicated, shifted, stale or unauthorized actions and wrong historical commitments. Test positive migration with absent original public key and negative with absent required source bytes. VR-011, VR-018–019 |
| VT-043 | Q/E/T | Mutate AF-024 vectors, profiles, policy closure, anchors, current evidence, credentials, new signature parameters, role and attestation bytes. | Reject cycles, substitutions, duplicate and omitted occurrences and incompatible versions. Reject any invalid or unverifiable mandatory new signature. Report later assessments separately. Attestation failure blocks required completion and cannot upgrade or change the underlying conclusion. VR-011–014, VR-019, VR-025 |
| VT-044 | Q/E/T | Exercise applicable and irrelevant missing providers, substituted executables, failed or partial status, unexpected retrieval, algorithm matrix errors, isolation loss and exhaustion. | Require only applicable tools. No accepted historical fallback from operational faults, no migration signing after failed prerequisites, no verifier success after a mandatory local failure. Preserve diagnostics and completion precedence. VR-001, VR-011, VR-019, VR-022–023, VR-025 |
| VT-045 | Q/E/T | [Generation role vectors](signature-vectors.md#generation-roles) across all format pairs, multiple commits and tags, nonempty blob-only scope with no native targets and injected signer failures. | Check actual key bytes, role selection and domain separation independently. Require one common native key when applicable and no native signer invocation otherwise. Reject substitutions, unsupported generation and fallback. Observe attempts separately from verification of resulting bytes. VR-011–012, VR-019, VR-023 |
| VT-046 | Q/E/T | Bare and ordinary, versions 0 and 1, both hashes, omitted SHA-1 default, no objects and unreachable-only stores. Mutate config, hash, layout or isolated view alone. | Check original bytes independently even when a generated view agrees with itself. Reject conflicting keys, includes, unsupported extensions, redirection, wrong widths and lost evidence. Qualify harmless inert exclusions. Reject shallow, partial, promisor, shared, alternate, linked, graft-dependent or unidentified effects. Contrast isolated replacements with an enabled substitution returning the requested header. VR-001, VR-015, VR-024 |
| VT-047 | Q/E/T | Both widths and pack versions, index v2, whole, loose, mixed, overlapping, later REF bases, multibyte OFS distances, large offsets and mixed delta chains. | Verify exact occurrence multiplicity and index joins. Mutate fanout, CRC, offset slots, delta sizes and instructions, counts, trailer, zlib end, filename, missing mate, sidecar and directory coverage separately. Reject cross-pack equivalent REF base, duplicate or missing local bases, cycles, OFS into header or entry interior and fabricated base redirection retaining the copied prefix. Rehash outer evidence and test independent byte comparison. VR-004, VR-024 |
| VT-048 | Q/E/T | Loose override of a packed direct by another ID or symbolic record, raw suffix bytes 80 and c3 a9, nested tag peel, pseudorefs, excluded return path, dangling alias, depth loss and terminal symref display. | Preserve both layers and immediate hops. Reject malformed shadow, duplicate, false sorted claim, wrong, orphan or missing required peel, lock, hidden file, aliasing, unknown root record, reftable and silent listing omission. Exclude a proven independent custom name but reject selection through it even on return to a valid tip. VR-003–005, VR-015, VR-023–024 |
| VT-049 | Q/E/T | Both writer strategies, initialization HEAD, detached, preserved and configured HEAD, absent topic versus topic/sub, case, Unicode, reserved name, lock path and component conflicts. | Demonstrate failure before migration signing on preflight conflict. Require exclusive sequential creation without RCT-008 when unused. Test stale and matching conditions when used. Reject unexpected existing equal tips, dereferenced writes, synthetic leftovers, failed readback and changed final namespace without successful migration completion. VR-004, VR-019–020, VR-023 |
| VT-050 | Q/E/T | Empty L, failed listing or incomplete census, nonempty L with only unborn HEAD selected, then add an explicit unreachable blob or tree. Submit signed empty mappings. | Distinguish SOURCE_EMPTY, inspection failure and SELECTION_EMPTY. No approval, migration signing, construction or manifest for either empty case. Reject empty claims even with consistent hashes. Require fresh validation and approval on correction. Accept a complete nonempty closure with NONE, no named branches and actual unborn HEAD. VR-002–004, VR-018–020, VR-023–025 |
| VT-051 | Q/E/T | Each OCV-020 location alone and combined at both widths. Include fresh absence, arbitrary content under an exact existing stem, mismatched internal data and byte-identical overlapping authoritative copies. | Pass with complete authenticated census, enforced exclusion and exact independent readback. Reject missing required pair, wrong-width or unmatched stem, unclassified neighbor, split graph, MIDX, unsafe access, alternate path, lost copy or construction leakage. Against a frozen baseline reject addition, disappearance, relabeling, same-length mutation and omitted record even when both logical commitments agree. Reject old policy substitution. VR-004, VR-015, VR-024 |
| VT-052 | Q/E/T | OCV-021 plus ordinary packs without sidecars, multiple overlapping cruft and ordinary packs, loose duplicates and unreachable resolution candidates. Vary times including 0, 2147483648 and 4294967295. | Independently confirm exact copies, selectors, all logical IDs, full and abbreviated candidate sets and both discovery channels. Fresh valid timestamp variants preserve closure and resolution but require new physical binding. Reject stale commitment, orphan, wrong same-count pack, magic, version, algorithm, count disagreement, length overflow, truncation, surplus, either checksum error or validator using physical instead of index positions. Recompute outer checksums for inner faults. Reject omitted reachable or unreachable IDs and dropped redundant occurrences independently. VR-015, VR-024 |
| VT-053 | Q/E/T | OCV-022 individually and together with existing local identity, branch and remote settings. Exercise both formats, all relying stages and distinct external role policies. Compare each literal `~/` form with the same value without the prefix under different synthetic home settings. | Require distinct exact AF-026 config commitments but identical controlled configuration and independently authorized keys, algorithms, providers and trust. Observe no expansion, home or environment lookup for the value, named-path access or inheritance. Reject each OCV-022 syntax mutation before operational use. Block any injected attempt to resolve or use an admitted value. Reject includes, redirects, promisor, partial clone, unknown extension or key and stale original bytes. Inject attempted inheritance of program, command, agent, hook, helper, filter, transport, anchor or signing selection. Detect and block unsafe operation even on identical Git output. VR-001, VR-011, VR-015, VR-024 |
| VT-054 | Q/E | Protected capture through completion with sensitive synthetic FETCH_HEAD, paths, control bytes, private temporary files and authorized local handoff. | Verify advance disclosure, exclusive restrictive creation, effective access, inert bounded displays and exact authenticated bytes. Separately inject missing disclosure, unsafe mask, mode, ACL, shared temporary path, link, existing file, inherited descriptor, ambiguous rendering, unintended distribution and failed secure delivery. Fail closed without leaking diagnostics or granting success. For verifier failure require OPERATIONAL_ERROR if safely deliverable, otherwise no conclusion. VR-001, VR-018, VR-022, VR-025 |
| VT-055 | Q/E/T | [Amendment 4 controls](requirements-amendment-4.md#specification-vectors) as revised by VT-056 on all RC-011 operations and real consumers | Require each stated disposition and reason, including signer call counts, distinct result types, coverage, confidentiality and final handoff. Apply VR-025, AF-028 and AF-031. |
| VT-056 | Q/E/T | [Follow-up controls](requirements-amendment-4-follow-up.md#specification-vectors) for AF-032 commitments, DR-051 delivery and both VR-026 objectives | Independently derive each signed input and each population. Test with no upstream artifacts or keys for repository authentication. Require objective-specific outcomes and fail closed on substitutions and incomplete evidence. No new T result for authentication. |
