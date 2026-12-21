# Software architecture, Part I

## Architectural principles, independence and assurance boundaries

This document records owner-approved implementation decisions at [Amendment 7](requirements-amendment-7.md). The current specifications linked under [Traceability](#traceability) govern acceptance. This design changes no mathematical predicate, policy, artifact, release gate or historical observation. Examples illustrate the decisions without fixing internal interfaces. No implementation or qualification is claimed.

Correctness and assurance take priority over throughput. Split work into independently testable contracts with explicit inputs, established outputs, failure conditions, resource bounds and permitted effects. Use strong types and immutable mathematical values. Keep external dependencies few, authority narrow and failure closed. Prefer independent derivations using different algorithms where practical, then different implementations where the algorithm is dictated by the specification. Concentrate unavoidable sharing in small qualified primitives.

### Three different claims

| Category | Question | Limit |
| --- | --- | --- |
| Q — utility qualification | Does evidence support reliance on this implementation, configuration and its dependencies within specified bounds? | A passing fixture does not establish correct operation on this input. |
| E — execution assurance | Did this invocation establish its own required controls, observations and protected completion? | Final bytes cannot prove procedural history or exclude transient violations. |
| T — transformation verification | Do independent checks establish the authorized transformation for these inputs, scope and objective? | VERIFIED implies the [model proposition](mathematical-model.md#transformation-verification-acceptance) under its trust premises. It certifies neither Q nor E nor functional equivalence. |

A past Q or E failure alone cannot refute T. A current verifier that loses a mandatory protection cannot deliver success even with a passing T table. Repository authentication has separate predicates.

### Trusted computing base

Both families rely on the shared primitives, interpreter, standard library and native extensions, loaders, compression and hash implementations, actual Git plumbing and applicable provider stacks. Positive reliance also depends on the assurance implementation, policy and trust loaders, aggregation and delivery path. A defect in a common decoder or byte reader can hide the same evidence from both families. Distinct algorithms still share specification interpretation, runtime behavior and cryptographic assumptions, including the limitations of SHA-1. Agreement cannot detect a compromised host.

Assume a trustworthy OS, storage and execution environment, correct qualified interfaces and operator control of isolation, access, public evidence, credentials and source quiescence. Maintain an independently protected original. Prefer a dedicated controlled Linux x86-64 VM for containment. Physical Linux x86-64 is eligible. A hostile repository exploiting an unknown dependency flaw can compromise even the verifier inside a VM. The owner accepts that residual exposure for the initial release.

Apply the [platform boundary](platform-requirements.md#approved-boundary) and RC-001–011. Inspect original storage and configuration independently before use. Synthesize controlled views, exclude operational influence from repository settings, prohibit retrieval, use literal reads and reconcile physical copies, ordinary enumeration and full-ID retrieval. Protect stable source access and exclusive destination creation. Reject aliases and detected violations. Give the DR-050 sensitivity notice before capture and control recipients even for public evidence.

For every invocation, including nested operations, qualify and check actual executables, configuration, arguments, environment, descriptors, bounds, framing, status, timeouts and child completion. Use fresh immutable controlled-interfaces v1 profiles and local AF-025 v5 evidence without artifact back-edges. Never borrow another invocation's gates. Comprehensive attempt observation, sandbox qualification and proof of network isolation are outside the admission gates. No additional isolation experiment is required. Historical experiments retain their original limitations.

## Operation ownership and results

The primary product is a Python library usable without the CLI. Each operation accepts an explicit typed request and returns its own discriminated union of immutable variants. The following descriptions identify outcomes and capabilities. Only specification literals denote interchange values. No universal status with a collection of optional evidence fields can represent these contracts safely.

| Operation | Responsibility and authority | Distinct results |
| --- | --- | --- |
| PLAN | Construction interprets source bytes, generates proposals, evidence and operator-directed revisions. Public access only. | Complete eligible proposal, complete blocked proposal, proven SOURCE_EMPTY informational stop or inspection failure. No partial AF-010 or approval. |
| VALIDATE | Assurance independently checks the submitted revision, source, choices, evidence and prerequisites. Public and read-only. | AF-014 VALID, INVALID, INDETERMINATE or OPERATIONAL_ERROR. Only VALID carries a validated transition. Use stage diagnostics if a report cannot be formed. |
| AUTHORIZE | Check exact completed VALID handoff, continuity, warnings, actions, operator and external authority. Use only the approval key and independently check the signature publicly. | AF-015 and checked detached approval, or rejection, insufficient evidence or operational failure without approval. |
| EXECUTE | Construction gates and builds an isolated destination, mappings and evidence. Use native and manifest keys only at their respective steps. | Checked output and authenticated manifest, or blocked prerequisites, insufficient evidence, construction, signing or operational failure. Execution alone cannot complete migration. |
| VERIFY | Assurance independently interprets evidence and evaluates the fixed objective with public capabilities only. | Objective-specific results described below. No signing or publication authority. |
| ATTEST | Accept only a completed sealed VERIFIED handoff. Recheck objective, identity, assertions and continuity. Use only the report key, then independently check the signature publicly. | Checked attestation with required delivery, or rejected handoff, evidence gap, signing, checking or operational failure. Leave the report unchanged. |
| REMEDIATE | Separate public analysis of authenticated manifest and applicable AF-021 evidence. | Attributed findings and limits, or rejection, missing evidence or operational failure. No widening of the scan, automatic edits or signing. |

Every operation distinguishes substantive rejection, insufficient proof and operational failure where applicable, with matching terminal statuses. Only the corresponding positive variant can carry a value witnessing the successful transition. Findings and diagnostics can survive failure. Failure to deliver a consumable result leaves **no conclusion** at that boundary, even for SOURCE_EMPTY. This absence is outside the delivered union.

### Two implementation families

Construction owns PLAN and EXECUTE, including transformation, serialization and production of migration evidence. Assurance owns VALIDATE and VERIFY, including independent admissibility, correspondence and predicate evaluation. Families exchange specified evidence through checked boundaries. Producer graphs, representations, caches, counters, conclusions and candidate lists are claims to test.

VALIDATE and VERIFY may use the same assurance implementations. Every invocation reads and evaluates applicable inputs afresh. VERIFY derives logical validity and authorization even after VALID. This avoids a third complete plan validator. A shared assurance policy error could let both stages accept an invalid plan. A construction error could propagate from proposal through execution. Repetition addresses stale inputs but provides little defense against a repeated interpretation defect.

EXECUTE independently reestablishes validity and all bound inputs before construction or migration signing. Check canonical revision, authentic approval and actual authorized role, algorithm and key, source continuity, snapshot, resolution and physical inventories, every required disposition, codec admission, choices, dependencies, capabilities and destination ref preflight. Derive a prerequisite order and check actual mappings and emitted bytes. Never fill gaps from proposal defaults. Failed gates prohibit dependent signer use.

### Immutable values and artifact lifecycle

Use checked immutable types throughout Python, favoring frozen, slotted dataclasses. Validate format, widths, ranges and invariants at construction and reliance. Keep object IDs separate from cryptographic digests even with identical bytes. Share fundamental types for formats, object kinds, byte ranges and signature algorithm identifiers. Use distinct SourceObjectId and DestinationObjectId types and directional mappings from the former to the latter. Composition requires an explicit checked transition from one destination to the next source, establishing repository, format, snapshot, hop and object correspondence. Role wrappers alone prove none of these.

Keep parsed objects, repository interpretations, graphs and indexes independent across families. Freeze constituent values too. A frozen reference to a mutable list still admits changes through aliases.

Use typestate to express established properties. An illustrative path is

```text
ParsedPlan -> ConformingPlan -> ValidatedPlan -> AuthorizedPlan
           schema           VALID            checked approval
```

Each successful transition produces a new immutable value. Apply analogous distinctions to parsed and authenticated manifests, provisional and completed reports, supplied and checked attestations. Python annotations, union matching and frozen classes cannot enforce exhaustive handling, provenance or continuing external validity. Check discriminators, payload consistency, signatures, authority, freshness, bindings and environmental continuity at runtime on creation and consumption.

VALIDATE uses the fresh AF-014 policy incorporating read-only-validation v1. Compare policy identity and digest at every reliance boundary. No write, temporary replacement, repair, cleanup through an alias or revision output is permitted even on malformed inputs. Report causes, evidence and advisory remedies separately through protected disjoint channels. Only explicit operator direction starts a separate PLAN revision with regenerated evidence in separate storage. Resubmit and require fresh validation and approval for bound changes. Earlier policies and approvals cannot be relabeled.

## Shared primitives and independent interpretation

**A primitive operates on supplied values. Each family independently decides which values belong to the mathematical domain, how they relate and what proves the population complete.**

Share only narrowly specified and independently qualified elementary operations. These include standard hash invocation, checked integer conversions and arithmetic, primitive length framing, hexadecimal, Base64 and strict UTF-8 conversion, fundamental immutable values, bounded byte and file operations, controlled subprocess launch and bounded response capture, basic diagnostic representation and safe rendering, strict JSON decoding and canonical serialization.

No shared primitive chooses policy or scope, enumerates the required evidence population, decides native relationships, admits transformations, accepts authority or reaches a verification conclusion. For example, both sides may decode a length. Each decides independently which field it bounds and whether the entire record and required record set were consumed.

### Git bytes and native closure

Construction parses originals into structured values for transformation and serialization. Assurance parses original and destination bytes independently and synchronizes two byte cursors. Establish grammar, field limits, native targets, order, repeated occurrences, provenance, signature placement and payloads independently. Compare unchanged spans verbatim, account for each permitted insertion, deletion or replacement at original coordinates, check actual mapped targets and consume both ends exactly. Reject residual bytes or missing edits. Reusing construction's parse or regenerating output with its transformer could reproduce its omission.

Derive direct unpeeled tips and explicit roots, symbolic chains, types and actual HEAD independently. Preserve the distinction between selected HEAD and administrative HEAD, including unborn absence. Establish native dependencies even where conformance separately fails. Construction uses iterative depth-first search with explicit storage. Assurance uses iterative breadth-first search with its own queue and discovered set until independently exhausted. Never stop at a claimed count or restrict traversal to claimed members.

For roots $R$, claimed scope $S$ and native successor relation $N$, establish

$$
R \subseteq S, \qquad N(S) \subseteq S, \qquad
S \subseteq \operatorname{Reach}_N(R).
$$

The first two contain the least closure but also admit unrelated closed components. Reachability from roots gives minimality. Compare sets both ways. Semantic references never expand scope. Require nonempty executable scope. Only a complete successful physical and logical census with no independent blocker can establish DR-048 emptiness. Unreachable objects may require explicit roots.

### Construction dependencies

Rebuild the augmented graph for every proposal and revision. An edge $u \to v$ means construct $v$ first. Retain all native occurrences and each supporting translation, including identity substitutions. Preserving one occurrence removes only its support. Keep a dependency while any support remains, including coincident native edges. Blob findings create none.

Construction uses iterative Tarjan with explicit traversal frames and component stack. Report every cyclic strongly connected component (SCC), including singleton self-loops, internal native edges and every supporting semantic occurrence. Recommend review without choosing a break.

Assurance independently reconstructs vertices, edges and supports. Kahn's algorithm counts distinct outstanding prerequisites per vertex and keeps reverse adjacency from prerequisite to dependents. Emit zero-count vertices, decrement each dependent once per discharged relation and enqueue at zero. Check complete coverage and order. Full elimination proves every SCC is a loop-free singleton.

A stalled pass can leave acyclic dependents of cycles. Never report the whole residue as cyclic. Complete VR-009 SCC analysis independently on the residue, accounting for eliminated singleton components, and establish exact DR-013 evidence. An illustrative second analysis is iterative Kosaraju traversal with separately derived transpose and finishing order. Unresolved choices and blocking cycles prevent approval.

### Semantic recognition and resolution

Construction uses bounded compiled byte regexes with explicit lexical checks. Assurance uses a separately written deterministic finite-state machine with direct byte classification. This is chiefly implementation diversity given the overlap between regular languages and finite automata. Qualify matching costs on long hostile runs.

Both implement [OC-025](git-object-codecs.md#semantic-reference-regions) exactly under semantic-reference v1 and semantic-execution v2.

1. Scan original scoped unsigned commit and annotated-tag messages and eligible blob content. Preserve original byte coordinates. Exclude headers, signatures and strict provenance blocks with their final LF. Retain the LF before a tag opener. Never join regions. Require complete NUL-free strict UTF-8 for blob scanning. Only a whole matching LFS v1 pointer reserves its external ID span. Report it separately and still scan other regions including the size. Blob findings are diagnostic only.
2. Take maximal ASCII hexadecimal runs. Give immediate ASCII case-insensitive `sha1:` or `sha256:` precedence. Test ASCII word boundaries including underscore around the whole expression, source algorithm and token length $n$ against authenticated minimum $m$, requiring $7 \le m \le n \le w$ with default minimum seven and source width 40 or 64. Consume rejected qualified runs without bare retry or shortening. Malformed prefixes lacking exact qualification leave normal bare lexing applicable.
3. Resolve against the complete validated logical source inventory, without type or reachability filters. Keep every case-insensitive prefix match (full width requires equality) and its separate intersection with final scope. An empty intersection means silent preservation with aggregate coverage only.
4. For retained metadata independently collect all review reasons. Multiple repository matches, bare decimal-only abbreviations and bare SHA proximity each trigger UNRESOLVED. Check for ASCII case-insensitive `sha` even inside words on either side with zero through seven intervening bytes in the same region. Ten bytes each way suffice. Give SHA_PROXIMITY context and warning about a possible stale qualifier. Require explicit review of every flagged occurrence, including in bulk. Otherwise propose translation to the sole scoped match. Reestablish reasons independently. Final choices cannot prove actual warning delivery.
5. Use only approved edits. Translate the complete expression to full lowercase actual destination digits with lowercase destination algorithm and colon only when qualified. Preserve intervening bytes, apply OC-011 ordering, reparse destination grammar and never rescan generated bytes for decisions.

Construction sorts full identifiers and uses standard-library `bisect` to locate the matching interval. Assurance independently indexes the complete inventory in hash buckets keyed by the first $m$ hexadecimal digits. Compare **every** applicable bucket member with the entire token. Compare by digits or mask the final half-byte correctly for odd lengths. Never round to whole bytes.

With $N$ logical IDs a bucket can contain all $N$, subject to identifier width. A query can examine the entire inventory and many queries can repeat that cost. Budget for linear index entries, bucket overhead, sorting workspace and potentially much larger cumulative candidate evidence. Benchmark skew, long common prefixes, memory and throughput before reliance. No uniformity assumption, custom radix tree or external indexing dependency is required.

## Artifacts and providers

### Strict JSON boundary

Wrap Python's standard-library `json` in a qualified shared codec. Never use pickle for artifacts. Bound bytes, lengths, nesting and allocations before vulnerable decoding or encoding steps. Decode strict UTF-8 explicitly, reject BOM, invalid syntax, extra documents and lone surrogates in keys or values. Accept valid escaped scalar pairs. Detect duplicate decoded names at every depth before dictionary collapse, for example with `object_pairs_hook` rejecting repeated names including alternate escapes. Reject integer and floating tokens and nonstandard constants via rejecting hooks. Reject null recursively. Preserve Boolean identity and scalar text without normalization.

Each family separately enforces AF-002–007 closed schemas, kinds, versions, required and forbidden fields, exact variants, decimal strings and bounds, qualified IDs, digest spelling, canonical Base64 including pad bits, array order, uniqueness, reference bindings, cross-record consistency, semantic validity, completeness and policy. A generic decoded value grants no artifact authority.

Qualify exact RFC 8785 JCS escaping and compact UTF-8 serialization. Property order is lexicographic by UTF-16 code units, whereas ordinary Python string ordering compares code points. For example U+10000 sorts before U+E000 under JCS. Closed ASCII property names make both orders coincide after validation. Numeric rendering is unnecessary. Neither simplification justifies a general JCS claim or sorting arrays as properties.

Require byte equality to canonical reserialization for authenticated and archived interchange, without trailing LF. Only explicitly editable plans allow presentation differences under AF-005 with identical canonical identity where approval applies. AF-006 records each require exactly one terminating LF including the last. Require literal confined retrieval, complete ordered records, counts and digests even for a zero-byte collection.

For admissible logical values $x$ and canonical bytes $b$, with encoder $E$ and decoder $D$, require $D(E(x))=x$ and $E(D(b))=b$. Editable bytes need not survive unchanged through that composition. Inverse functions can share incorrect escaping or ordering, so compare both directions against independently specified bytes.

### Commitment independence

Share hash invocation, primitive framing and canonical serialization only for this work. Each family independently selects domain and version, fields, ordering, complete population and inputs, assembles preimages and compares authenticated commitments. Preserve [AF-007](artifact-formats.md#commitments-and-signatures) exactly. Frame the ASCII domain with its unsigned 64-bit big-endian byte length and hash that frame followed by the whole JCS artifact or exact collection stream with SHA-512. No collection count prefix or extra record framing.

Independently implement the model's [snapshot v2](mathematical-model.md#source-snapshot-commitment) and [logical-destination v1](mathematical-model.md#logical-destination-commitment) binary streams from actual evidence. Keep source resolution and physical inventory commitments separate from snapshot identity. Independently construct or reconstruct each closed [AF-032 message](artifact-formats.md#canonical-signed-commitments) with its exact purpose, authenticated fields and namespace. A common preimage builder could silently omit the same HEAD, member or signed field on both sides.

Bind the exact approval and migration signature files in independent verification under AF-028. Hash each whole detached file as supplied without framing, decoding or newline changes where AF-032 calls for its digest. Migration binds the earlier approval signature and attestation binds both earlier files. Even a second valid signature on the same message changes the input. Check the exact supplied attestation against the reconstructed statement. Never feed a report's own signature into its evaluation.

### Provider boundaries

Keep established OpenSSH and GnuPG interfaces under the approved profiles. Prefer qualified BoringSSL where practical and permit qualified OpenSSL. Disclose the actual implementation and transitive dependencies for each operation. OpenSSH primitives need not share a backend. Favor maintained interfaces and allow profile-controlled algorithm and provider changes with fresh qualification. Introduce neither custom cryptographic primitives nor a C or Rust adapter.

Share controlled invocation and bounded capture. Independently select signed payload, purpose and namespace, interpret complete provider responses, check signature validity, identify actual full keys, enforce role and algorithm authorization, establish historical trust and credential findings and verify evidence applicability and completeness. Bind each check to its precise signature occurrence and bytes. Exit status alone cannot establish these facts.

Support a verifier-only distribution with generation modules absent. VERIFY has no import, runtime, probe or configuration dependency on generation, private key inputs or signing agents. Keep secrets confined to the selected authorized signing step. Apply RC-009 and RC-011 synthetic probes and independent public checks. ATTEST remains a separate consumer.

## Evaluation and reliance

### Facts, policy and authorization

Initially evaluate sequentially. Represent each check's prerequisites explicitly. First establish observations and factual assessments, then determine permissible dispositions under approved policy, then establish explicit authority for the chosen action. Neither policy nor approval can change a fact. Repository data determines instances within mandatory domains and cannot remove criteria.

For example, an unambiguous INVALID historical signature can coexist with sound structural parsing, graph closure and recognition. Continue these independent checks when safe. If signature boundaries are unknown, dependent message checks lack a prerequisite. Do not manufacture a mismatch for each unavailable observation. A failed criterion requires evidence of its failure.

Keep distinct immutable original assessment and subsequent reassessment types. Preserve AF-018 observations, original evidence, evaluation time, dictionary, policy closure, limitations and authorized disposition through approval and manifest. Under AF-019 bind each reassessment by source ID, ordinal, unchanged extents and AF-030 digest of the complete original observation with source, even for non-INVALID. Resolve the new authorized policy, dictionary and evidence closure separately under AF-029. Check reused meanings and collisions across closures. Record new inputs, time, comparison and conflicts without revising the original. A later disposition grants no retroactive authority.

Identical complete inputs including evidence, policy and time yield the same deterministic assessment. Changed evidence, time or rules may legitimately change findings. Neither Git dates nor current credentials prove historical signing time. Commitments cannot recover missing evidence or establish historical authenticity. Retain the original and applicable public material without requiring a separate signature archive.

Apply DR-045 to all simultaneous conditions. Warn prominently for every established INVALID including blocked cases and reassessment. Require unambiguous admission and permission before requesting acknowledgment. For each eligible INVALID replacement require the exact AF-030 action before approval and repeat warnings in validation, execution and final reporting. Never credit actions for forbidden replacements. Missing historical capability or key under an established permitted exception differs from operational failure. A correctly reported permitted adverse assessment can coexist with VERIFIED.

### Five typed VERIFY objectives

Fix operation, objective, destination and expected context before inspection. Pair each request below with its own immutable result union. For example, ConstructionVerificationResult can represent outcomes for ConstructionVerificationRequest. Missing evidence never selects a weaker objective.

| Request | Required comparison | Positive conclusion |
| --- | --- | --- |
| ConstructionVerificationRequest | Original source and entire new isolated destination including DR-043 cleanliness, actual construction evidence and complete population equality | VERIFIED for construction |
| ExactVerificationRequest | Original source and current selected destination refs, roots, objects and evidence against authenticated migrated snapshot | VERIFIED for exact selected scope |
| HistoricalVerificationRequest | Original source and reconstructed migrated snapshot using authenticated historical refs, roots, mappings, commitments and required destination objects independently of current tips | VERIFIED for historical scope |
| ExactAuthenticationRequest | Entire current logical destination population, effective refs, symbolic chains, resolutions, HEAD and required absences equal signed state | EXACT_STATE_AUTHENTICATED |
| HistoricalAuthenticationRequest | Every migrated frame present in actual destination under the authenticated historical refs, roots and HEAD, including now unreachable members | HISTORICAL_STATE_AUTHENTICATED |

The first three require DR-052 access to the original repository, proven continuity or authenticated complete original state as applicable, all three recomputed commitments, independent historical coverage, plan, authorization, manifest, policies, public signatures and applicable evidence. A recorded inventory alone cannot prove historical completeness. Neither later comparison requires whole-store equality or establishes original cleanliness. Use AF-019 with alternatives NOT_VERIFIED, INDETERMINATE and OPERATIONAL_ERROR.

The last two use only the actual current destination, canonical construction VERIFIED report, three exact detached signatures and independent verifier trust configuration. Historical state is the default only within authentication. Verify the trusted attestation and earlier file bindings, without independently repeating earlier signer checks, historical crypto, semantic discovery or T. Establish fresh current access gates, physical inspection, retrieval, grammar including required signature structure, typed traversal, bidirectional inline inventory reconciliation and both commitments from actual frames. Historical authentication excludes current tips and later additions from its claim. Exact authentication also enumerates the whole current logical state. Equivalent supported storage changes alone do not matter. Neither proves continuous preservation or prior delivery. Apply AF-031 and VR-026 with alternatives AUTHENTICATION_FAILED for established mismatch or trust rejection, INDETERMINATE and OPERATIONAL_ERROR. Neither produces an AF-019 result.

### Decision and failure handling

Start each transformation evaluation without success. Independently load the exact 26 base T criteria and all mandatory supported extensions. Reject collisions, substitutions or incomplete loading. Determine applicability and enumerate each instance domain independently through verified end conditions. Reconcile records both ways. Include VR-004-02 and both sides of VR-023-01. Empty subdomains cannot waive unconditional checks.

Require exactly one justified result per ID. Detect duplicates before indexing and reject surplus, missing or malformed rows for success. PASS covers every applicable instance. NOT_APPLICABLE needs independent proof. Unknown applicability remains INDETERMINATE. Check AF-032 VerifiedState and both affirmative assertions independently. Seal inputs, coverage, results and evidence together. Only the reviewed VR-025 acceptance path may release VERIFIED.

Internal exceptions may convey low-level failures. Never use Python `assert` for production correctness, security, authority or acceptance. Distinguish implementation defects from operational faults in diagnostics. Both block positive conclusions. Accumulate independent findings while safe, preserving established failures. Stop unsafe processing immediately on loss of protection.

Apply DR-038, VR-025 and AF-028 in descending precedence.

1. A preventing internal defect, I/O fault, exhaustion, failed local gate or broken finalization yields OPERATIONAL_ERROR where safely deliverable or the corresponding stage failure. Evaluator failure proves no repository defect.
2. Completed evaluation with a proven mandatory violation gives the operation's negative conclusion even with other evidence gaps.
3. Otherwise insufficient evidence gives INDETERMINATE where defined. A failed lookup does not prove absence.
4. Only complete affirmative evidence, satisfied local gates and successful release permit positive reliance.

### Library and external delivery

The CLI parses arguments, constructs typed requests, invokes the library, presents results, coordinates protected delivery and returns documented exit statuses. The library owns correctness, policy, authority, evidence and completion. The CLI cannot repair plans in validation, implement separate policy or decide acceptance.

Establish protected result and error channels before capture. Use fresh exclusive outputs, prevent substitution and never overwrite evidence or fall back to unsafe logs. Match the exact invocation, mode, identities, supplemental roles, outputs, AF-025, diagnostics, human summary and status to one sealed decision. Check actual serialization, writes, flushes, closes, teardown and delivery. Consumers independently check the same binding.

A library call completes through explicit successful handoff of finalized results and consistent status. Internal verification may transfer equivalent structured facts. Interchange and attestation require canonical artifacts. A process consumer additionally requires complete matching output and normal termination with matching exit status. A lost response, stale file or interrupted delivery grants no external conclusion. A later caller failure leaves a completed inner result valid only within its own boundary.

For initial migration require successful validation, approval, execution with authenticated manifest and independent construction verification. Hand off the sealed canonical VERIFIED report before ATTEST. Require authorized attestation, independent public verification and protected delivery of that report and all three detached signatures. Only this completes migration. Keep success signals distinct for each operation, authentication objective, informational termination and migration completion. Publication remains operator-controlled.

## Computation and resource boundaries

Favor pure functions in the deterministic core. Supply timestamps, policies, identities and established evidence explicitly. Isolate filesystem and storage operations, subprocesses, provider calls, credential access, clocks, entropy and protected delivery at explicit effect boundaries. Observationally pure computations never modify caller-owned inputs, depend on hidden mutable globals or environment, leak mutable aliases or produce external effects. Local mutable stacks, queues, buffers and indexes can compute immutable mathematical results without copying every intermediate structure.

Use iterative representations whenever repository or artifact data determines depth. This includes graph and tree walks, symbolic ref chains, delta reconstruction and nested artifacts. Never depend on tail-call elimination or raising Python's recursion limit. Qualify library-internal recursion and depth limits, especially JSON decoding and encoding. For example, a bounded iterative lexical pass can check nesting outside quoted strings before decoding. Check encoder inputs separately. Block unsupported depth and handle unexpected runtime limits as failures without partial acceptance.

Check conversions, length arithmetic, ranges, products, expansion and cumulative work before allocation or reliance. Document selected limits, units, measurement points, scope and permitted overshoot. Preserve mandatory probe bounds. No arbitrary independent object or disposition count cutoff, sampling or reduced coverage on exhaustion. Environmental availability may limit completion.

### Streaming and materialization

Design for streaming from the start. Prefer materializing bounded IDs, types, graph relationships, prerequisite counts, candidate indexes and individual review decisions. Prefer streaming blobs, pack data, large artifact and diagnostic collections, hash inputs and serialized output. These preferences remain subject to representation and resource limits. Use protected, confined, disjoint temporary storage for spooling or multiple passes and preserve input identity through consumption.

For complete partitions $p$ and $q$ of the same bytes, with identical other inputs and sufficient resources, successful evaluation requires $F(p)=F(q)$ for mathematical results and identical canonical bytes wherever deterministic. Buffer boundaries have no semantic meaning.

| Crossing or late event | Required behavior |
| --- | --- |
| UTF-8 split or late NUL | Preserve decoder state and finalize at true end. Withhold blob findings until whole-blob eligibility and pointer classification are settled. |
| Partial qualifier, hex run or SHA context | Carry lexical state, original offsets, neighbors and bounded lookaround across reads. Wait for the maximal run and right context. Reset only at real region boundaries. |
| Armor, signature, record delimiter or split length | Preserve partial markers, integer bytes and remaining lengths. Check exact terminators, declared extents, final LF where required and absence of residue. |
| Incremental hash or output | Feed each prescribed byte once in order without chunk framing. Keep intermediate digests, records and success provisional through all checks. |
| Truncation, read error or lost final status | Require verified end, framing, counts and producer completion. Never substitute an empty stream. A successfully consumed empty collection still has a domain-specific commitment. |

A late failure invalidates dependent provisional results. Never act on a partial index, authorize a prefix, sign incomplete evidence or expose provisional success. Preserve independently established findings where safe.

## Qualification strategy

Use independent reference vectors and independently derived expectations for bytes, domains, graphs, signatures, findings and conclusions. Start with a passing counterpart and isolate each mutation with its expected reason. Combine positive and negative fixtures, property-based generation and differential testing across families. Compare sets, supports and order constraints where multiple traversals are valid. Two implementations can agree on a mistaken specification interpretation. Withhold qualification if independent evidence cannot resolve a common failure mode.

* Prioritize shared hash and framing vectors, integer limits, role and range constructors, byte conversions, duplicate-key handling, JCS escaping and ordering, bounded reads, subprocess completion, protected capture and diagnostic rendering. Inject faults below both families and check against independent oracles.
* Exercise both serialization identities, malformed primitives, excessive depth, alternate encodings, incorrect domains, omitted fields, wrong ordering, altered preimages and substituted detached bytes. Check independent expected intermediate bytes as well as digests.
* Randomize partitions, split every short vector at every byte and test empty, truncated, late-invalid and limit-adjacent inputs. Include long chains, skewed buckets, odd prefixes, repeated edges, self-loops, blocked dependents and coincident support.
* Swap source and destination roles and repository contexts, attempt invalid typestate transitions, mutate caller inputs through aliases and check input integrity after success and failure. Test read-only opens and cleanup as well as final bytes. Exercise revision and stale approval.
* Supply false producer conclusions, omitted members and forged coverage. Drop, duplicate or add criterion results and vary unknown applicability. Require fresh assurance even after a successful VALIDATE. Verify the public distribution with generation modules absent and reject attempts to introduce signer imports, private inputs or agent access.
* Inject evaluator defects, exhausted budgets, failed probes, short writes, failed closes, lost responses and stale outputs. Check retained independent findings, precedence, absence of unsafe fallback and distinct inner and outer completion.

Use targeted controlled-interface tests under Amendment 7. Existing offline vectors constrain the design but cannot qualify a future runtime or implementation.

## Traceability

Read the following as selected anchors into the current [design requirements](design-requirements.md), [artifact formats](artifact-formats.md), [object codecs](git-object-codecs.md), [runtime requirements and probes](runtime-capability-requirements.md) and [verification criteria and tests](verification-requirements.md). Each row identifies related obligations and representative controls, without narrowing their applicability.

| Decision | Design and interchange | Codec and runtime | Verification and qualification |
| --- | --- | --- | --- |
| Trust, controlled effects and protected delivery | DR-005, DR-038, DR-041, DR-050–051, AF-025, AF-028 | OC-021–023, RC-001–011, RCT-011–012 | VR-001, VR-022–025, VT-054, VT-067 |
| Families, read-only validation and revision | DR-003–004, DR-031–032, AF-004–006, AF-010, AF-014–015 | RC-011, RCT-004 | VR-002–003, VR-018–019, VT-068–069 |
| Native closure, correspondence and physical coverage | DR-006, DR-039–043, DR-048, AF-009–011, AF-017 | OC-001–024, RC-006–010, RCT-001–009 | VR-004–006, VR-010, VR-024, VT-031–037, VT-050, VT-057 |
| Recognition, candidates and SCCs | DR-010–013, DR-029, AF-009–014 | OC-011, OC-025, RC-011, RCT-004 | VR-007–009, VT-004, VT-061–066 |
| Providers, authority and history | DR-034, DR-044–046, AF-008, AF-018–019, AF-029–030 | OC-012–014, OC-024, RC-009, RCT-013–014, RCT-016 | VR-011–013, VR-019, VT-043–044, VT-058–059 |
| Independent encoding, commitments and acceptance | DR-022, DR-036–037, DR-041, DR-051–053, AF-002–007, AF-019–020, AF-028, AF-031–032 | OC-016–024, RC-011, RCT-012–013, RCT-015 | VR-012–014, VR-020–021, VR-025–026, VT-009, VT-030, VT-056, VT-060 |

## Review and deferred decisions

No substantive incompatibility was identified with the current clauses. Kahn elimination requires the additional SCC analysis described above on stalled runs. Shared JSON facilities require independent qualification and schema interpretation. Provider preferences remain subordinate to actual profile support. None of these decisions establishes release readiness.

Reserve Python package and module hierarchy, detailed internal interfaces, dependency injection, concurrency and parallelism, intermediate storage and indexing architecture, persistent caching and recovery, detailed testing infrastructure, development dependencies and implementation milestones for subsequent owner review. Initial sequential evaluation and the selected lookup algorithms leave those choices open. The [implementation and release gates](design-requirements.md#implementation-and-release-gates) continue to apply.

[Part IV](software-architecture-part-4.md) records the subsequent tooling and testing decisions and proposes an implementation sequence.
