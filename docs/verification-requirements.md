# Verification requirements

The verifier SHALL use the supplied source, approved plan, destination, signed manifest, and explicit public trust inputs. It SHALL derive comparison inputs from the artifacts and independently check the conditions below. Shared low-level codecs and cryptographic tools are permissible. Execution's precomputed mappings, diagnostics, and success indicators are claims to check. Each obligation is mandatory where applicable. An inapplicable obligation requires a recorded reason. The [artifact formats](artifact-formats.md) define the structured results and commitments. These are acceptance specifications and proposed tests.

## Verification obligations

<a id="vr-001"></a>
**VR-001. Source isolation.** Demonstrate read-only source access and a separate destination through inspection and before-and-after comparison of repository state on successful, rejected, interrupted, and retried operations. Test aliasing through paths, links, environment overrides, and shared object stores. Instrument the tool boundary to establish that source-provided executable content is never invoked and missing objects trigger no network retrieval. Verification also uses read-only inputs.

<a id="vr-002"></a>
**VR-002. Profiles and stage boundaries.** Exercise all three admitted format pairs with the initial signer and check the declared destination format, signature mechanism, and noninteractive operation. Inspect separation of codecs, signing, and cryptographic tooling. Demonstrate independently editable plan round-tripping, revalidation after edits, refusal of unsupported plans, and distinct constructed and verified states. Verify absence of automatic publication.

<a id="vr-003"></a>
**VR-003. Plan and source binding.** Resolve scoped refs and roots from the applicable current or authenticated historical source records, enumerate local closure, validate object IDs and types, and recompute the SHA-512 commitment using the [specified framing](mathematical-model.md#source-snapshot-commitment). Require equality with the approved plan and manifest. Check plan digest, schema, recognition version, repository identifier, scope, and refs. Tests SHALL demonstrate rejection before construction for stale inputs and show that bytes consumed in construction correspond to the validated snapshot even when source refs or objects change during operation.

<a id="vr-004"></a>
**VR-004. Destination integrity and mapping.** Independently enumerate the destination closure from the reference records applicable to the verification objective and approved mapped additional roots. Recompute IDs from typed payloads and recompute the destination snapshot binding. Require the manifest mapping's domain and range to equal the enumerated sets exactly, with one entry per source and one per destination and correct object types. Assess duplicate source and destination rows before materializing a keyed representation. Extra refs or roots are permitted only outside the authenticated migration scope under the declared policy. Extra objects reachable within scope SHALL fail this check if unmapped.

<a id="vr-005"></a>
**VR-005. Native relationships and named refs.** For each mapped object compare the entire ordered edge list with mapped targets. Compare commit trees and parents, ordered tree entries including raw names and modes, and annotated tag immediate targets and declared types. Check every scoped ref for exact name, kind, target name if symbolic, and expected resolved vertex. Verify lightweight tag provenance through the signed mapping. Check Gitlink entries against the approved external evidence, retaining their positions and verifying their disposition separately from local graph traversal.

<a id="vr-006"></a>
**VR-006. Blob and historical field integrity.** Compare every mapped blob byte for byte. Compare every admitted author, committer, and tagger field as raw bytes, including timestamp and timezone spelling. Parse the remaining bytes by field and account for each difference using native translation, signature disposition, approved substitution, or provenance insertion. Unexplained changes SHALL fail verification.

<a id="vr-007"></a>
**VR-007. Semantic recognition and substitutions.** Rerun the declared recognition policy on source bytes and compute repository-wide and in-scope candidate sets and stable occurrence locations under VR-017. Check the four candidate-count cases, complete candidate reporting with scope flags, explicit preservation (including overridable automatic proposals), and in-scope selection. Reject scope expansion without explicit approval and revalidation. Reconstruct the allowed message and metadata changes from exact byte ranges and verify full replacement IDs against actual destination objects. Require unique resolution and preserved subject structure. Exclude previous provenance ranges and preserve unmatched text.

<a id="vr-008"></a>
**VR-008. Blob diagnostics.** Recompute eligibility and scan coverage for distinct blobs under the declared text and encoding policy. Verify required diagnostics against each recognized occurrence and the mapped target, including relevant paths where available and coverage across shared locations. Check candidate evidence for ambiguous blob findings and confirm diagnostics introduce no blob edits, translation decisions or dependencies. Verify reporting of unscanned categories or unavailable locations according to the applicable policy.

<a id="vr-009"></a>
**VR-009. Dependency validation.** Recompute native and approved semantic dependencies, find SCCs, and check that execution derives a valid prerequisite-respecting order from the graph before construction or signing. Exercise plans with no recorded construction order. Reject nontrivial cycles, self-loops, unsupported transformations, and unresolved choices. Confirm that an authorized preserve decision removes only the corresponding semantic dependency and that blob findings add none. Independently check completed outputs under the validated plan.

<a id="vr-010"></a>
**VR-010. Provenance.** Reconstruct the expected insertion using approved message rules, and verify exact placement and source algorithm and ID against the mapping. Compare the authority and asserted UTC date with the signed manifest. Verify that the new block lies inside the new signed payload and older blocks are byte-identical and in their original relative order. Require separate authenticated evidence to accept previous migration claims. Verify attachment of signed manifest associations to blobs, trees, and named refs.

<a id="vr-011"></a>
**VR-011. Signatures.** Independently extract and verify every required destination commit and tag signature against its exact payload, format profile, and authorized public key. Require coverage of every scoped commit and tag. Inventory object-level classifications, including unsigned, malformed and unsupported structures, and check individual signature outcomes, algorithm, identity, fingerprint and available verification evidence. Detect and inventory signed mergetags and reject unsupported layouts. Validate trust using the stated public policy and account for missing inputs. Check all historical signature dispositions and reject unhandled cases. Treat platform indicators as outside the acceptance evidence.

<a id="vr-012"></a>
**VR-012. Manifest.** Parse the versioned schema unambiguously, reject duplicate fields and inconsistent encodings, compare exact bytes with the required canonical form, and validate the detached signature using the authorized key. Cross-check all required fields against source, approved plan, destination, and recomputed evidence as applicable. Verify the destination binding and test artifact substitution across destinations. Inspect that the signed manifest is external to the committed object set and that its asserted date is treated as an authority claim. A signed incorrect manifest SHALL fail consistency checks.

<a id="vr-013"></a>
**VR-013. Composed migrations.** Verify each link with its own algorithm and public trust inputs, compare the intermediate snapshot and scope, and compose the verified mappings. Check resulting type and native-edge preservation, ref correspondence, blob equality, and historical citations. A direct migration can have different object IDs and signed bytes while satisfying the same structural constraints. A missing or incompatible link SHALL prevent a verified chain claim.

<a id="vr-014"></a>
**VR-014. Failure classification and acceptance.** Require explicit results for every applicable obligation and an overall verified status only after all mandatory criteria pass. Exercise detection of output serialization collapse, object-ID collision, malformed objects, source corruption, and implementation failures. Check that a failure with insufficient causal evidence is reported as indeterminate and that missing source or public evidence blocks any claim requiring it. Permit narrower, labeled findings such as manifest signature validity when full equivalence cannot be checked. Verification SHALL require no private key, signing service, or SSH agent.

<a id="vr-015"></a>
**VR-015. Feature contracts and safe ingestion.** Inspect each admitted contract for all eight DR-024 subjects. Exercise core feature handling across complete ordinary and bare repositories and supported packed, loose and delta representations. Require complete local native closure. Compare physical reads in the presence of replacements and grafts and confirm rejection when unsupported interpretation affects scope. Check excluded administrative state, enforceable isolation for admitted special storage, and reporting for detected unaffected features. For LFS, check exact pointer bytes, external ID treatment, dependency reports where supported, and absence of clean and smudge invocations.

<a id="vr-016"></a>
**VR-016. Conditional feature semantics.** For admitted Gitlink translation, authenticate external repository and commit evidence at both ends, check format compatibility and applicability, verify entry order and tree injectivity, and check unchanged blobs and remediation diagnostics. For structural notes support, compare notes refs, commits, fanout, entry names and note contents, and require diagnostics and disclosure for obsolete associations. For replacement support, check specialized names and physical and effective mappings under the admitted contract. For signed mergetags, verify supported embedded provenance and signature disposition and the mapped merge-parent target. Apply VR-015 to unsupported cases.

<a id="vr-017"></a>
**VR-017. Resolution environment.** Check plan and manifest binding of occurrence decisions and both candidate sets. Require snapshot and inventory recomputation at validation and execution. Reject any mismatch, including an eligible inventory change that affects no candidates. Exercise the operator-maintained quiescence precondition and abort on detected violations without source locking or mutation. Require consumption of the checked snapshot and resolution environment. Independently recompute historical candidate sets where sufficient source evidence exists and distinguish inventory authentication, candidate completeness relative to that inventory, and historical inventory completeness relative to the actual environment. Distinguish current source observations from historical findings and identify any missing evidence needed for full verification.

<a id="vr-018"></a>
**VR-018. Reports and interfaces.** Check documented schemas, exit statuses, severity, status, diagnostic IDs, object and occurrence locations, candidates and blockers, and machine-readable decisions. Compare structured and human-readable results at every major stage, including distinct construction and verification statuses, actual integrity claims, profiles, warnings, remediation locations and source and mapped IDs where available, coverage limits and artifact identifiers. Require the functional limitation disclosure and direction to review diagnostics and consider remediation. Compare equivalent analyses across incidental order and environment, allowing declared nondeterminism. Exercise noninteractive operation without AI and confirm that untrusted inputs and AI assertions confer no authority.

<a id="vr-019"></a>
**VR-019. Plan approval, roles and capability.** Validate without inferring approval. Exercise explicit unsigned approval and optional signed exact-plan approval, and verify the SHA-512 canonical plan digest bound into the signed manifest. Verify that modified, stale, invalid or unauthorized plans trigger no execution signing. Require the same mandatory validation and independent verification with unsigned and signed approval, irrespective of verification report attestation. Exercise common and distinct operational authorities and external separation-of-duties policies. Reject self-asserted or incorrect trust, independently of historical identities. Check authorization per operation, role, algorithm and key, and verify reported profiles and limitations. Exercise optional report signing separately, check its binding to manifest, snapshot, policy and results, and perform independent verification with public inputs alone.

<a id="vr-020"></a>
**VR-020. Construction lifecycle.** Test new and explicitly empty destinations and reject unsuitable targets and aliasing. Inspect isolation and interrupt construction before required objects are complete. Confirm refs are finalized only after object construction, explicit construction and verification states are accurate, retained failure artifacts confer no success, source state is unchanged, and publication remains operator-controlled.

<a id="vr-021"></a>
**VR-021. Snapshot objectives and remediation boundary.** Check current selected destination refs and closure for exact verification. For historical verification reconstruct refs, roots and closure from authenticated historical records and objects, recompute commitments, and check the original invariants and resolution evidence. Require explicit objective, evaluated snapshot, missing inputs and claim scope. Exercise subsequent development and reference movement and reject assertions that later objects belong to the original migration. Where remediation tooling is admitted, inspect independence and attribution, require preserved migrated history, and confirm proposals do not automatically commit, sign or publish. Establish migration success independently of remediation.

<a id="vr-022"></a>
**VR-022. Resource exhaustion.** Inspect documented budgets across all stages and exercise exhaustion for object size and count, edges, depth, candidates, scanning, parsing, report generation, external tools, and memory, compute and storage. Require safe failure classification or an explicitly allowed partial diagnostic result with disclosed unscanned coverage. Mandatory incomplete verification precludes verified success.

## Design traceability

Each range is inclusive. Design identifiers refer to the [normative requirements](design-requirements.md).

| Design requirements | Verification obligations |
| --- | --- |
| DR-001 | VR-001, VR-020 |
| DR-002 | VR-002, VR-015, VR-019 |
| DR-003 | VR-002, VR-003, VR-009, VR-018 |
| DR-004 | VR-002, VR-003, VR-009, VR-017, VR-019, VR-020 |
| DR-005 | VR-001, VR-014, VR-015, VR-018 |
| DR-006 | VR-003, VR-004, VR-005, VR-015 |
| DR-007 | VR-004, VR-005 |
| DR-008 | VR-005, VR-006, VR-016 |
| DR-009 | VR-006 |
| DR-010–DR-011 | VR-007, VR-009, VR-012, VR-017 |
| DR-012 | VR-006, VR-008, VR-018 |
| DR-013 | VR-009 |
| DR-014–DR-016 | VR-004, VR-005, VR-006, VR-007, VR-010, VR-011 |
| DR-017–DR-018 | VR-002, VR-011, VR-012, VR-015 |
| DR-019 | VR-003, VR-017 |
| DR-020–DR-021 | VR-004, VR-012, VR-014, VR-019, VR-021 |
| DR-022 | VR-003–VR-012, VR-014, VR-017, VR-019, VR-021 |
| DR-023 | VR-010, VR-013, VR-014, VR-018 |
| DR-024 | VR-005, VR-006, VR-011, VR-015 |
| DR-025–DR-026 | VR-005, VR-006, VR-015, VR-016 |
| DR-027 | VR-001, VR-005, VR-011, VR-015, VR-016 |
| DR-028 | VR-001, VR-003, VR-015 |
| DR-029 | VR-006, VR-008, VR-018, VR-021 |
| DR-030 | VR-018, VR-021 |
| DR-031 | VR-002, VR-014, VR-018 |
| DR-032–DR-034 | VR-011, VR-012, VR-014, VR-018, VR-019 |
| DR-035 | VR-001, VR-014, VR-020 |
| DR-036 | VR-003, VR-004, VR-014, VR-021 |
| DR-037 | VR-007, VR-017, VR-021 |
| DR-038 | VR-014, VR-018, VR-022 |

## Test requirements

Use independently specified fixture expectations for exact bytes, expected graph, ref mappings, policy decisions, and diagnostics. Include real Git-compatible artifacts for supported profiles. Controlled fault injection MAY exercise otherwise impractical collision conditions, with simulated results clearly identified. For each negative fixture, assert the failing obligation, the applicable documented failure classification, absence of verified success for that attempt, and source integrity. Fixtures exercise the initial implementation unless expressly marked conditional. Future feature fixtures become applicable only when the corresponding feature is admitted.

| Test ID | Class and fixture | Required outcome and obligations |
| --- | --- | --- |
| VT-001 | Positive. All format pairs with multiple roots, disconnected histories, ordered merge parents, branches, admitted symbolic refs and applicable HEAD, annotated and lightweight tags, and a nested tag. | Verify complete scoped object and ref mappings, tag nesting, and tree relationships. Reordering parents or peeling a tag ref fails. VR-002, VR-004, VR-005 |
| VT-002 | Positive and boundary. Empty, binary, and symlink blobs, shared blob paths, raw tree entry names, and executable entries. | Preserve all bytes and modes, report intended path contexts, including executable entries. VR-005, VR-006, VR-008 |
| VT-003 | Boundary. Full and abbreviated IDs, minimum length minus one, the exact threshold, mixed case, longer hex runs, out-of-scope candidates, and zero, one, or multiple candidates. | Resolve exactly under policy, preserve unmatched text, and require review for ambiguity. Check both approved candidate selection and approved preservation. VR-007, VR-008 |
| VT-004 | Negative and recovery. Self-reference, a metadata-only cycle, and a cycle involving an ancestor's metadata reference to a descendant. | Report SCC members and implicated occurrences. A reviewed semantic preservation can permit construction. A changed native edge cannot clear the failure. VR-009 |
| VT-005 | Boundary and adversarial. Empty and unusual messages, missing final newline, unusual whitespace, non-UTF-8 metadata, earlier blocks, and spoofed or ambiguous delimiters. | Apply exact byte splices for admitted cases, retain subjects and historical blocks, reject unsupported forms, and distinguish claims from authenticated earlier provenance. VR-006, VR-007, VR-010 |
| VT-006 | Positive and negative. Two commits or tags with otherwise identical payloads and distinct historical signatures, including a deterministic signing fixture. | Require distinct authenticated destination provenance and IDs. Detect a deliberately omitted discriminator or simulated output collision. VR-004, VR-010, VR-011, VR-014 |
| VT-007 | Positive and negative. Unsigned input, invalid signatures, valid trusted and untrusted signatures, unavailable verification material, multiple signatures where supported, and inventory and rejection of unsupported signed mergetags. | Report individual historical results and exact dispositions or reject unsupported structures. Tampering with a new signature, its payload, or trusted key input fails verification. VR-011 |
| VT-008 | Negative and adversarial. Stale refs, changed payload under a declared ID, edited plan, concurrent source changes, missing objects, and malformed but correctly hashed objects. | Reject inconsistent binding or unsupported scope, and distinguish available evidence of corruption from malformed serialization. VR-001, VR-003, VR-014 |
| VT-009 | Adversarial. Tampered manifest, duplicate fields, numerically or textually noncanonical encodings, and correctly signed but false mapping or diagnostics. | Reject bad signature or schema, or fail independent consistency checks. A genuine manifest copied from another destination fails its binding. VR-004, VR-008, VR-012 |
| VT-010 | Adversarial. Modify a blob, identity field, preserved metadata span, tag ref, or tree mode and rebuild affected objects and signatures. | Reject unauthorized changes even when destination objects and signatures are internally valid. VR-005, VR-006, VR-007, VR-011 |
| VT-011 | Adversarial and failure. Hostile Git configuration, hooks, filters, replacement refs, missing objects in a promisor store, directory aliases, and an interrupted signer. | Source-controlled code never runs. No implicit fetching, source mutation, publication, or verified status occurs. VR-001, VR-002, VR-014 |
| VT-012 | Positive and negative. Compose SHA-1 → SHA-256 → SHA-256 and compare structural correspondence with a direct migration. Swap an intermediate manifest or remove the original source. | Verify compatible links and preserved citations. Reject mismatched links and withhold full equivalence when mandatory inputs are missing. VR-010, VR-013, VR-014 |
| VT-013 | Boundary and adversarial. Empty admitted scope if supported, single-object scope, independently generated commitment vectors, truncated frames, and swapped record order. | Match the specified commitments, enforce exact record encoding and order, and reject scope or snapshot inconsistencies. VR-003, VR-004, VR-012 |
| VT-014 | Negative. Keep the completed destination and inject an internal serialization, comparison, or subprocess failure. | Report the failed stage and preserve evidence for diagnosis. A construction success indicator cannot override an independent verification failure. VR-002, VR-014 |
| VT-015 | Resolution matrix. No matches, only out-of-scope matches, one globally unique in-scope match, one in-scope and another out-of-scope match, and multiple in-scope matches. | Check both sets, exact bytes for ignored occurrences, automatic proposal only for the unique case, complete ambiguity reports, in-scope selection and explicit preservation of both ambiguous and automatically proposed substitutions. Unresolved ambiguity and an out-of-scope selection block execution. VR-007, VR-017 |
| VT-016 | Staleness and scope changes. Introduce an eligible out-of-scope match after approval, leaving scoped bytes and refs intact. In another variant, add an eligible out-of-scope ID that affects no candidate set. Separately expand scope explicitly. | Reject the old plan as stale at validation and execution. Recompute sets, closure and dependencies after expansion and require approval of the new revision. Historical proof uses evidence of the old environment and discloses gaps where only current observations exist. VR-003, VR-007, VR-009, VR-017, VR-019 |
| VT-017 | Core boundaries. Ordinary and bare repositories with packed refs, loose and packed/delta objects, LFS pointers and external IDs that resemble eligible Git IDs. Include scoped unsupported Gitlinks, notes semantics, grafts, replacements, isolated-storage violations and incomplete native closure. | Verify core contracts and equivalent scoped results across admitted storage. Preserve pointer bytes, exclude recognized LFS content IDs from Git resolution, and skip LFS filters. Detect affected unsupported features and reject absent a supported policy. Report unaffected features as applicable. Never infer local Gitlink targets or fetch missing objects. VR-001, VR-005, VR-006, VR-015 |
| VT-018 | Conditional Gitlink translation. Same-format changed external commits, an unrelated manifest with a coincident commit ID, incompatible format, and a mapping that collapses trees. | Require authentic applicable external evidence, preserved tree distinctions and unchanged blobs including .gitmodules. Check recognized URL diagnostics. Reject incorrect repository association, unsupported format and collapse. VR-005, VR-006, VR-014, VR-016 |
| VT-019 | Conditional structural notes. Fanout names encode source IDs that change. | Verify historical notes commits, refs, note bytes and native tree structure. Disclose lost functional associations and report actionable obsolete associations. Reject rewritten entry names. VR-005, VR-006, VR-016, VR-018 |
| VT-020 | Conditional replacement and signed mergetag support. Exercise each extension when admitted, including incorrect effective mapping or embedded target. | Verify physical invariants separately from the effective replacement relation, and admitted embedded signature disposition, provenance and migrated parent correspondence. Reject incorrect associations. VR-005, VR-011, VR-016 |
| VT-021 | Reporting and automation. Eligible obsolete blob references, shared paths, excluded content, functional limitations, blockers and hostile instructions in content. | Preserve blobs, disclose coverage and remediation locations, and check structured versus human results and documented statuses through all stages. Equivalent analysis remains stable without AI, and untrusted instructions confer no authority. VR-006, VR-008, VR-018 |
| VT-022 | Approval and trust. Unsigned approval and signed plan with shared or distinct authorized roles, external separation-of-duties policy, modified plan and self-asserted or incorrect keys. | Validation alone grants no approval. Reject unauthorized execution. Correct manifest binds the exact approved digest. Exercise permitted historical reading or verification with prohibited generation and report SHA-1 limits. VR-002, VR-012, VR-019 |
| VT-023 | Optional verification attestation. Sign a completed independent report separately and substitute its manifest, snapshot, policy or results. | Verify with external public trust and reject substitutions. Independent verification requires no signing access. VR-014, VR-019 |
| VT-024 | Interrupted construction and failed verification. Interrupt before ref finalization, keep failure artifacts and try an unsuitable target. | Check distinct lifecycle states, no premature ref finalization, unchanged source and no verified designation or publication. VR-001, VR-014, VR-020 |
| VT-025 | Exact and historical snapshots. Verify immediately, then add ordinary and remediation commits and move refs. Remove historical source or destination objects, resolution or public evidence, or tamper with historical manifest evidence in negative variants. | Initial exact verification passes. Moved scoped refs prevent exact equivalence. Historical verification succeeds with intact evidence and excludes later changes. Missing or tampered evidence prevents claims that depend on it. VR-003, VR-004, VR-012, VR-014, VR-017, VR-021 |
| VT-026 | Conditional remediation tooling. Propose new notes associations or content fixes. | Preserve original migrated history, verify it independently, attribute later changes separately and confirm no automatic commit, signing or publication. VR-018, VR-021 |
| VT-027 | Budget exhaustion and partial diagnostic coverage. Exercise the limits in VR-022 and a policy permitting partial scanning if supported. | Distinguish exhaustion from malformed input, unsupported features and verification failure. Fail safely on incomplete mandatory checks and report permitted partial scans with precise coverage limits. VR-014, VR-018, VR-022 |
