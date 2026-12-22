# Software architecture, Part II

## Packages, authority, types and diagnostics

This document records the second round of owner-approved implementation decisions. [Part I](software-architecture.md) remains the basis for independent derivation, qualification (Q), execution assurance (E) and transformation verification (T). The current specifications govern. This design neither changes acceptance nor establishes qualification. Examples illustrate interfaces and leave their signatures open. The [catalog binding review](#specification-review-of-catalog-authentication) separates findings and recommendations from approved decisions.

## Package boundaries

Organize conceptual Python packages beneath `git_crypto_migrate` by assurance responsibility and available authority. A reader should be able to identify what an operation can change by examining its composition and the capabilities passed to it.

| Package | Responsibility | Dependency boundary |
| --- | --- | --- |
| `types` | Fundamental immutable mathematical vocabulary | No other project package |
| `primitives` | Qualified elementary operations under [Part I](software-architecture.md#shared-primitives-and-independent-interpretation) | May use `types` |
| `external_read` | Controlled repository reading and public cryptographic checks through distinct interfaces | May use primitives and types |
| `external_write` | Controlled destination creation and modification | May use primitives and types |
| `external_sign` | Controlled private signature generation | May use primitives and types |
| `construction` | PLAN and EXECUTE, proposal and transformation | Own interpretations and injected capabilities |
| `assurance` | VALIDATE and VERIFY, independent admissibility and correspondence | Own interpretations and injected public capabilities |
| `authorization` | Plan approval | Exact validation handoff and approval authority |
| `attestation` | Verification report attestation | Sealed verification handoff and report authority |
| `remediation` | Separately bounded post-migration analysis | Public capabilities within approved scope |
| `composition` | Operation-specific assembly and control coordination | Select only the required implementation and capabilities |
| `cli` | Thin adapter to the library | Request construction, invocation, presentation, protected delivery coordination and exit status |

The three external packages are mutually independent. Neither construction nor assurance may import the other or obtain its implementation through an intermediary. Assurance has no dependency on repository writing or private signing. Shared vocabulary and primitives must stay within their contracts. Moving a scope selector into a common helper would breach independence even if every import passed inspection. The CLI owns no mathematical interpretation, migration or authorization policy, or verification acceptance logic.

### Enforcing the dependency graph

Require automated checks of direct and transitive dependencies. Inspect source including package initializers, re-exports, conditional and local imports, type-only edges under `TYPE_CHECKING`, dynamic loading and registrations. Check actual loading and injected objects along production paths as well. A runtime trace alone misses dormant branches. A static graph alone can miss reflective loading, callbacks and capabilities captured by closures. Exercise forbidden paths with negative fixtures. Keep root and composition package initialization free of eager imports of unrelated operations.

Qualify a verifier-only distribution with repository-writing and signature-generation implementations physically absent. Import and exercise all five VERIFY objectives through supported library and CLI entry points, including probes, diagnostics and failures. Check dependency metadata, annotations, configuration loading and indirect initialization for accidental requirements on absent components. No signing configuration, private credentials or agent access may be needed. Public verification still needs the applicable public profiles, keys, trust and qualified readers.

These checks constrain application dependencies. Python imports and type declarations cannot prevent arbitrary malicious code from calling the OS. Retain the [Amendment 7 trust assumptions](requirements-amendment-7.md#trust-and-limits), actual credential restrictions, controlled interfaces and loss-of-protection gates. Package separation supplies no comprehensive isolation claim or new isolation experiment.

## Capability contracts and composition

Prefer explicit typed keyword arguments carrying the narrowest capabilities each function needs. Use structural `Protocol` definitions where appropriate. A small immutable group may express closely related capabilities. Avoid general execution contexts, global service locators, hidden mutable registries, implicit tool access and unnecessary injection frameworks. Keep deterministic mathematics substantially pure. Pass established observations to computations that need no external authority.

Protocols ordinarily belong to their consumers. Construction and assurance may independently describe the same elementary read. One external adapter can satisfy both structurally without importing either consumer. Duplicate a contract when this prevents coupling. Share a protocol only with a specific justification that its semantics are fundamental.

For example, an assurance-owned view of a bounded read might expose only this operation.

```python
class SourceReader(Protocol):
    def read_chunk(
        self, *, object_id: SourceObjectId, offset: int, limit: int
    ) -> ReadOutcome: ...
```

Here `ReadOutcome` stands for an illustrative elementary transport contract distinguishing data, verified end and failures. Any shared transport values must remain elementary. Neither the reader nor structural type matching establishes inventory completeness, fidelity, authority or correct use. Check ranges, framing, provenance, completion and actual permissions independently. Avoid injecting a combined client whose other methods confer write or signing powers. A shared adapter can misreport bytes to both families. Preserve independent inspection, reconciliation and provider response interpretation.

### Operation-specific assembly

Each composition module instantiates and injects capabilities and coordinates the required controls. These are authority ceilings. Grant only applicable access at each step after its gates. Composition never interprets policy or invents acceptance tests.

| Module | Implementation | Repository and cryptographic authority |
| --- | --- | --- |
| `composition.plan` | construction | Read and public verification |
| `composition.validate` | assurance | Read and public verification, stable read-only submission |
| `composition.authorize` | authorization | Read, public verification and approval signing only |
| `composition.execute` | construction | Read, public verification, exclusive destination writing and authorized native and manifest signing at their respective steps |
| `composition.verify` | assurance | Read and public verification for the fixed objective |
| `composition.attest` | attestation | Read, public verification and authorized report signing only |
| `composition.remediate` | remediation | Read and public verification within AF-021 scope |

Each invocation owns RC-011 probes, AF-025 evidence and AF-028 completion, including nested calls. Preserve EXECUTE's independent preconstruction checks and VERIFY's fresh evaluation even after VALID. AUTHORIZE and ATTEST consume the exact applicable completed handoffs. Neither handoff grants general signing power. VALIDATE never edits inputs or produces revisions. Only explicitly directed PLAN may regenerate them separately.

Repository modification is distinct from creating protected artifacts, spooling temporary bytes and delivering diagnostics or results. Control each effect separately under DR-038, DR-050 and AF-023 and AF-028. A read-only operation still needs disjoint protected outputs and error channels. No output, cleanup or temporary path may alias protected inputs. Preserve [library and external delivery](software-architecture.md#library-and-external-delivery) checks through consumption.

The same qualified executable may support public checks and private signing behind separate Python interfaces and controlled invocations. Keep independent payload selection, namespace, response interpretation, key identification and authorization. Preserve [provider policy](software-architecture.md#provider-boundaries), including maintained OpenSSH and GnuPG interfaces, preference for qualified BoringSSL where practical, permission for qualified OpenSSL and disclosure of actual backends. Qualify real production assembly and authority restrictions in addition to unit tests with synthetic capabilities.

## Mathematical values and interfaces

### Shared vocabulary

Use nominal classes for values whose substitution could affect correctness. Shared examples include hash and signature algorithm identifiers, `SourceObjectId`, `DestinationObjectId`, cryptographic digests, immutable byte ranges and basic diagnostic severities. A shared artifact term can name a primitive field or represent its checked scalar value. A common object that decides which records form a conforming plan would couple the two interpretations.

Keep parsed Git objects, dependency graphs, reference resolutions, plan interpretations, commitment preimages and verification conclusions in their responsible implementations. Each family independently establishes applicable schema branches, populations, field relationships and meaning. Transporting an authenticated claim does not establish it. Keep lifecycle transitions and conclusion-producing logic out of `types`.

Ordinary aliases cannot distinguish roles. `NewType` alone cannot supply runtime identity or constructor checks. Avoid inheritance that permits accidental substitution, especially a common `ObjectId` parameter accepting either role. Share elementary validation functions where justified. Require checked role transitions and repository correspondence when composing migrations.

### Construction and identity

Prefer `@dataclass(frozen=True, slots=True, kw_only=True)` for mathematical values. Explicit fields and nominal identity support review. Slots reduce instance overhead, freezing prevents ordinary reassignment and generated equality and hashing often match value semantics. Justify exceptions for representation, performance or other requirements. Check inheritance and exceptional construction mechanisms. Slots and freezing provide neither deep immutability nor a security boundary. Exclude mutable constituents and escaping aliases.

Every successful construction establishes all invariants decidable from the constituents through `__post_init__` or equivalent checked construction.

| Intrinsic checks | Contextual checks by the relying operation |
| --- | --- |
| Exact constituent types, permitted algorithm and digest length | Actual repository format, object existence and correspondence |
| Ordered byte endpoints and nonnegative occurrence index | Extent within this object and identity of this occurrence |
| Well-formed directional identifiers and artifact fields | Authorized mapping membership, freshness and validity for this invocation |

Constructors never consult files, external commands, clocks, global configuration or other hidden inputs. A valid range can still lie outside the particular payload. Recheck contextual facts at each applicable reliance boundary.

Use generated equality and hashing only where they implement mathematical equality. Preserve distinct roles for equal bytes. An explicit operation such as `same_identifier_bytes` compares representations without establishing identity across roles. Prohibit `unsafe_hash=True`. Disable generated ordering by default and specify explicit keys for canonical or mathematical order. Python hashes may index transient sets and dictionaries only. Exclude them from commitments, persistent identities, serialization and persistent ordering. Neither insertion order nor set iteration defines mathematical output.

### Interface conventions

Use a small vocabulary at significant boundaries.

| Term | Meaning | Term | Meaning |
| --- | --- | --- | --- |
| parse | Interpret an external representation | serialize | Produce a specified external representation |
| validate | Establish specified conformance | verify | Establish a claim against independent evidence |
| derive | Compute from established inputs | resolve | Determine candidates or relationships within a domain |
| compare | Establish a specified relationship | commitment | A specified cryptographic commitment |
| sign | Invoke authorized signature generation | authenticate | Establish authenticity under a specified trust policy |

Illustrative names include `compute_git_object_id`, `verify_detached_signature`, `validate_migration_plan`, `derive_destination_object_id` and `compute_source_snapshot_commitment`. Prefer clarity over an elaborate naming grammar.

Require keyword-only arguments for multi-field mathematical constructors, same-typed parameters with different roles, authority, policy and cryptographic operations, public library operations and injected dependencies. Simple unambiguous operations may use conventional positional arguments. Keywords supplement role types.

Require explicit algorithms, authority and trust policies, objectives, repository identities, scope, interpretation rules, injected capabilities and every other conclusion-sensitive input. Resolve specification defaults at the responsible policy boundary and pass the resolved choice explicitly. Preserve DR-010's seven-digit default, DR-011 review and translation defaults and the historical-state default within repository authentication. Never downgrade an exact request. Permit neutral internal tuning and presentation defaults only where semantics remain unchanged. Prohibit mutable defaults.

### Static qualification

Require strict mypy checking for release code under `src/git_crypto_migrate/`. Annotate functions and methods. Prohibit explicit and implicit `Any` throughout production with one exception. An external interface declared to return `Any` may be called if its result is immediately assigned to a variable annotated as `object`. Before relying on any more specific type or mathematical property, validate exact type identity where required, numeric ranges, structure, nested element types and values, representation and semantics as applicable. A list check cannot establish `list[int]`. Exclude Booleans where mathematical integers are required.

Mypy permits an `Any` expression on the right of an explicitly annotated assignment. Passing static checks cannot establish compliance. An annotation does not validate the value. Justify each cast and diagnostic suppression locally, naming the specific diagnostic where applicable. Neither can bypass the prohibition on `Any` or replace runtime validation. Production execution requires no checker.

For project tests and internal tools encourage annotations and use ordinary checking where practical. Both may use `Any` and assertions. Keep development instrumentation outside production dependencies and check the original production implementation strictly. See [Part IV](software-architecture-part-4.md#static-development-and-release-gates) for the gate boundaries.

Maintain deliberately failing typing fixtures with expected rejection reasons and passing counterparts. Swap source and destination IDs, replace an ID with a digest, supply a parsed plan where authorization is required and exchange authority-specific capabilities where types distinguish them. Test that extending a closed alternative exposes incomplete consumers. Structural matches that cannot be distinguished statically require composition and behavioral checks.

## Outcomes and control flow

Use Booleans for genuine binary facts. Model named alternatives with enumerations, differing payloads with discriminated unions, distinct authorities with separate interfaces and substantially different operations with separate functions. Avoid flag combinations that admit impossible states. Preserve the [five VERIFY request and result families](software-architecture.md#five-typed-verify-objectives) for construction, exact and historical transformation verification and exact-state and historical-state authentication.

Allow `None` only for one documented meaning of absence in a domain. Represent a complete empty collection, unavailable evidence, incomplete inspection and unknown applicability separately. Failure, unsupported input and uncertainty need explicit alternatives. Internal absence never licenses JSON null.

Require static exhaustiveness wherever behavior depends on a closed enumeration or union. Pattern matching and `typing.assert_never()` can expose unhandled alternatives. The latter is a callable for an unreachable type and raises if reached. It differs from the removable Python `assert` statement, which cannot enforce production correctness, security or authority. Never silently default an unknown case. Validate unknown external values under the governing schema before constructing internal alternatives. An impossible internal variant indicates a defect.

Use domain-specific discriminated unions initially. Defer generic `Result[T, E]` until a compelling need arises. Avoid Rust-style propagation machinery or a functional framework for this purpose. A computation can complete correctly with an adverse or indeterminate conclusion. Only the corresponding affirmative result establishes a successful lifecycle transition.

Return anticipated outcomes explicitly, including malformed objects, invalid plans, unsupported formats, ambiguous references, invalid signatures and insufficient evidence. Exceptions may represent low-level I/O, computation or resource failures, violated contracts, invalid constructor arguments and internal invariant failures. Translate them at the boundary that can distinguish their cause. For example, a parser recognizing a prohibited length supplied by the repository reports malformed input. A constructor rejecting a supposedly checked internal length calls for defect handling. A blanket exception translation could hide either case.

Continue independent checks while their prerequisites and protections hold. Stop dependent work when a required fact is unavailable. Preserve known findings safely. Apply [Part I precedence](software-architecture.md#decision-and-failure-handling) under DR-038 and VR-025. Preventing operational failures and defects block success even after a proven mismatch. A completed violation takes precedence over a remaining gap. Loss of protected completion can leave no consumable result at all.

## Diagnostics as evidence and presentation

Mathematical functions explicitly return structured findings alongside typed results. Prefer immutable results with locally owned mutable buffers or lists during accumulation to avoid repeated copying and quadratic work. Large populations may stream through protected storage under [Part I](software-architecture.md#streaming-and-materialization). Establish complete coverage, framing, order and commitments before reliance. Preserve evidence for evaluation independently of rendering.

Keep three responsibilities separate.

1. Establish observations from evidence. Construction and assurance each determine what occurred and which instances require examination.
2. Apply the governing policy and operational context to determine severity and permissible disposition. The same observation may support different authorized dispositions without altering history.
3. Render structured facts and assessments for the applicable audience at the required time.

Control flow follows typed outcomes and established prerequisites. Never search messages, severity or codes to infer success or continued admissibility. VR-018 still requires independent checks of the actual mandatory diagnostics, classifications, joins, guidance and coverage. Failure of that check is an explicit criterion result. The absence of a diagnostic cannot prove the underlying condition.

The presentation boundary can precede an operator decision. Deliver DR-029 review context and DR-045 INVALID warnings before the relevant choice or approval, preserve AF-030 acknowledgments and repeat required warnings. Never postpone them to final reporting. Keep AF-014 advice separate from revision and authorization.

Preserve required AF-009 `message` and AF-021 `nature` fields in the exact serialized and committed records. Render in time to seal those records. Use existing fields and prescribed joins, including AF-012 for occurrence diagnostics. Omit occurrence context where required and derive the display from original bytes. Escape hostile data as bounded inert text with encoding, origin, extents and omissions under AF-023. Keep protected evidence intact. Summaries cannot replace records or bypass protected delivery.

### Reproducible ordering

Apply normative ordering first. AF-009 diagnostic and AF-021 finding collections use contiguous zero-based sequence order. For newly produced records assign sequence deterministically within those constraints. Validate received order without rewriting it. Do not derive structural occurrence ordinals or conformance joins from diagnostic sequence.

For example, where the specification leaves freedom, order by operation and stage, category, repository role, full qualified ID, byte location and extent, occurrence ordinal and remaining distinguishing evidence. Define explicit treatment of absent components and ties for each domain. Preserve repeated observations and their original identities even when values coincide. Neither discovery order, choice of traversal nor future worker scheduling may decide the output. A deterministic human view may group by cause or urgency while keeping every required record and timely warning.

### Published identifiers and catalog

Externally visible diagnostic identifiers form a versioned public interface under DR-031. Prefer descriptive codes. Preserve existing meanings such as `SHA_PROXIMITY` and `SOURCE_EMPTY`. Keep diagnostic identifiers separate from requirement and criterion IDs. Link each category explicitly to applicable obligations. Never reassign retired codes. A material change of meaning requires a new identifier. Compatible explanatory prose may evolve separately.

Handle unknown codes explicitly according to the applicable schema and reliance rule. Preserve unknown text safely where permitted, disclose limits and never infer a known meaning or successful mandatory check. A Text field alone does not establish semantic support. Respect AF-031's limited treatment of upstream evidence.

Maintain one authoritative machine-readable descriptive catalog of externally reportable diagnostics. Generate the user-facing diagnostic reference from it. Each entry describes the stable identifier, precise meaning, structured evidence schema, applicable operations, specification trace, potential causes, suggested corrections, introduction version and deprecation or retirement status. Catalog descriptions cannot extend closed artifact schemas. They determine neither observations, criteria, applicability, policy dispositions, authority nor acceptance. A shared catalog error may mislead both audiences. Test observations and assessments against independent expectations.

Require automated qualification of catalog coverage, correspondence of active definitions to implementation, evidence schema conformance, stable identifiers, per-diagnostic tests and current generated documentation. Synchronization of published documentation and diagnostic definitions is a mandatory release gate.

Preserve a published snapshot for each release and compare against historical catalogs, including retired entries. Distinguish additions, compatible prose improvements, permitted additive evidence, incompatible schema changes, semantic changes, retirement and prohibited reuse. Check closed-schema and version rules even for a proposed optional field. Require human review whenever automation cannot establish semantic equivalence. Retain old definitions to interpret archived evidence.

Identify each published catalog by a human-readable version and cryptographic digest of its specified canonical machine-readable representation. Distribute it with the corresponding release. Recommend archiving that snapshot with protected migration evidence for offline interpretation without the original installation, repository or website. See the [v1 catalog decision](software-architecture-part-3.md#diagnostic-catalog-disposition) for digest publication and deferred authentication. Encoding and tooling remain open.

## Specification review of catalog authentication

This review concerns the general diagnostic catalog. It is distinct from the T criterion registry, historical cryptographic dictionary and AF-028 evidence item dictionary. The following findings describe the current specification. No new dependency, policy, role, field or acceptance rule is adopted here.

### Findings on identity and evidence

**A. Current bindings do not uniquely establish a general catalog.** [DR-031](design-requirements.md#dr-031) requires stable identifiers and documented interfaces. [AF-009](artifact-formats.md#shared-record-schemas) records the actual code, message, assessment and applicable evidence. AF-006 and AF-007 commit the ordered collection bytes through a typed reference in the parent. Two catalogs can describe the same emitted records and differ on an unused code. All these commitments could then remain identical. Neither a tool version nor a collection schema version selects a unique catalog by specification.

Distinguish four questions. Does a trusted statement commit an identity through an exact digest path? Are all referenced bytes available? Does the approved policy assign that catalog to this operation, release and evidence? Has the consumer independently checked the path, bytes and applicable meaning? A bundled file provides availability. Its digest identifies content only relative to a trusted expectation. Even a valid signature over a reference cannot recover missing bytes or prove that a producer followed the definitions.

**B. Evidence paths differ by operation.** The table traces [AF-022 dependencies](artifact-formats.md#dependencies-and-safe-processing) and [AF-032 signed messages](artifact-formats.md#canonical-signed-commitments). No row currently guarantees catalog identity. A conditional path below would require an explicit applicable pin and its checked closure, or a separately trusted external association.

| Operation or archive | What can be established and where the chain ends |
| --- | --- |
| PLAN | AF-010 binds plan diagnostics, prerequisites and policy references. A draft alone has no approval signature. Early inspection failure and SOURCE_EMPTY can lack a plan entirely. |
| VALIDATE | AF-014 binds its own diagnostic collection, plan identity and policies. Its validation reference must equal the plan's. Protected delivery establishes an invocation result. The report needs no signature. Pre-identification diagnostics may have no report. |
| AUTHORIZE | With the exact plan, AF-015, detached approval and applicable trust and policy evidence, check the approval over both identifiers and source commitments. This reaches plan diagnostics and any properly pinned plan dependencies. It does not sign the AF-014 report or the authorizer's own stage diagnostics. |
| EXECUTE | The checked migration signature binds AF-016, exact approval signature digest and logical digest. The manifest binds plan and authorization identifiers, its own diagnostics and findings, historical evidence and crypto references. Only an actual optional validation citation reaches that exact AF-014 report through the manifest. |
| Independent VERIFY | AF-019 binds plan and manifest identifiers, its own diagnostics, validation and verification policies, applicable evidence and reassessments. Full independent reliance resolves the required original and current closures. A report alone, including a negative report, supplies no attester signature. |
| ATTEST | The trusted AF-032 attestation binds the exact VERIFIED report identifier, both prior signature file digests and specified assertions. This reaches references inside that report. The report cannot bind later attestation diagnostics. AF-031 initial delivery need not include the referenced bodies. |
| Repository authentication | The restricted initial report and three signatures with destination and trust configuration support the two DR-053 objectives. Upstream references remain authenticated statements with no independent catalog lookup or new AF-019 report. |
| REMEDIATE | AF-021 cites the authenticated manifest and optionally a verification report. These upstream references cannot authenticate the subsequent remediation report, its findings or the analyst's catalog. Manifest findings committed earlier remain distinct. |

The same limitation applies to operation-local AF-025 evidence, protected stage outputs and interrupted runs. AF-028 binds delivery to an invocation without creating a durable signature over every output. An archive needs the applicable parent, exact collections, trusted bindings and policy documents to check any proposed indirect path. A digest without the target permits comparison if the target is later supplied.

**C. Dictionary scope is insufficient.** AF-018 binds historical assessments, policy and public inputs. AF-019 reassessment preserves the original observation commitment and binds its own dictionary and policy closure. [AF-029](artifact-formats.md#migration-manifest) fixes the crypto role set and defines dictionary responsibilities for cryptographic interpretation and AF-018 and AF-028 evidence roles and encodings. AF-019's verification policy also binds its evidence item dictionary. None defines a general mapping from every stage's diagnostic codes to a published catalog. Do not expand the dictionary or add a crypto role by analogy.

### Findings on possible specification changes

**D. An indirect path is technically possible for covered artifacts.** A PolicyRef binds identifier, version and SHA-512 digest of bytes defined by its policy specification. AF-014 requires the validation policy's exact immutable bytes and externally approved typed dependencies. It ties plan, validation and independent verification references together. AF-019 also requires resolution of the verification policy and dependencies. A future approved policy could explicitly commit a typed catalog identity and define its applicability. For example, the following is a possible dependency path, with the final edge currently unspecified.

```text
checked approval -> plan ID -> plan.policies.validation
                -> exact validation policy -> proposed catalog pin
checked attestation -> report ID -> report.policies.verification
                    -> exact verification policy -> proposed catalog pin
```

Such a path could reuse existing artifact fields if the relevant policy format supports it. The paths have different scopes. A later verifier may use a different release from the plan producer. A validation policy pin would not automatically describe that verifier, the attester or a remediation tool. A plan prerequisite can reference already independent evidence, but no general catalog semantics follow from an EvidenceRequirement. Avoid future-stage dependencies and cycles.

AF-028's supplemental roles are closed. Neither a new catalog role nor repurposing current trust, census or mapping evidence is available. Already transitively bound inputs cannot be redundantly supplied. Local capability evidence cannot introduce an artifact back-edge. No extra dependency may introduce private tooling or signing access into verification.

**E. A project-wide authenticated applicability guarantee would require normative action.** Existing digest machinery could carry a policy-specific association without changing an artifact schema. Making catalog selection, scope, verification, compatibility and missing-catalog behavior interoperable obligations would require an explicit amendment even in that case. Mere release distribution and descriptive archival guidance do not require such a claim. Whether a schema change is needed depends on which outputs must stand alone.

**F. Restricted archives have a hard limit.** Under [DR-053](design-requirements.md#dr-053), [AF-031](artifact-formats.md#verification-attestation-and-repository-authentication) and [VR-026](verification-requirements.md#repository-authentication), use the actual destination, canonical construction report, exact approval, migration and attestation files and independent verifier trust configuration. Check the attestation and prior file bindings. Earlier signatures are opaque in this mode. No policy traversal, external dictionary, diagnostic collection retrieval or catalog sidecar may be required. Even a future indirect pin behind a policy digest would be invisible without opening that policy. Separate archival investigation could check additional material if available. Neither state predicate establishes independent diagnostic interpretation.

**G. Changes can propagate through commitments.** Altering unbound reference prose alone leaves existing artifact bytes intact, though changed canonical catalog bytes change its digest. Changing an authenticated pin changes the containing policy bytes and digest. Under AF-014 a changed validation binding or pinned dependency requires revision, validation and fresh approval, with downstream commitments regenerated. A new verification-only policy affects the corresponding new report and any attestation without retroactively authorizing changes to the original plan. Never relabel historical policies or silently substitute a current catalog.

Changing a serialized message, nature, ordering or evidence changes the collection commitment and its parent identity even with a stable code. Follow actual dependent signatures and citations. For example, changing an uncited validation message changes the validation report but does not by itself change the signed plan bytes. Historical evidence must remain byte-exact. A later explanatory improvement cannot rewrite a past finding.

### Recommendations for owner review

Decide whether the goal is offline descriptive reference, authenticated definitions for selected evidence, or independent identification for every stage including failures. For authenticated coverage, review a versioned policy dependency for stages with an existing trusted path. Specify how to distinguish original and later releases, authenticate the expected digest, handle missing definitions and separate stable semantics from editorial changes. Consider the costs of binding every prose revision before selecting the committed representation.

For outputs lacking a signed parent, separately consider whether release provenance and archival practice suffice. If identity must be recoverable from DR-053 inputs alone, review that requirement explicitly against the fixed report and reliance contract. Do not add a required input to repository authentication. The owner deferred additional bindings for v1.

## Consistency and traceability

| Decision | Normative anchors | Part I |
| --- | --- | --- |
| Package and authority separation | [DR-003–005](design-requirements.md#dr-003), [RC-009–011](runtime-capability-requirements.md#operation-ownership), [platform boundary](platform-requirements.md#approved-boundary), VR-001–003, VT-067–069 | [Families](software-architecture.md#two-implementation-families) |
| Nominal types and independent interpretation | AF-002–007, [OC-025](git-object-codecs.md#semantic-reference-regions), DR-010–013, VR-007–009, [model](mathematical-model.md#transformation-verification-acceptance) | [Values and lifecycle](software-architecture.md#immutable-values-and-artifact-lifecycle) |
| Explicit alternatives and delivery | DR-038, DR-041, DR-050–053, AF-019, AF-023, AF-028, [VR-025](verification-requirements.md#positive-completion), VR-026 | [Evaluation and reliance](software-architecture.md#evaluation-and-reliance) |
| Diagnostic identity, evidence and ordering | DR-029–031, DR-045, AF-009, AF-014, AF-021, AF-030, [VR-018](verification-requirements.md#vr-018-reports-and-interfaces), VT-054, VT-066 | [Facts and policy](software-architecture.md#facts-policy-and-authorization) |

No direct incompatibility was identified for the approved implementation decisions within these limits. The v1 decision retains the authentication limits described above. Treating a shared catalog as a decision engine, requiring an extra authentication input or depending on signing modules for public checks would conflict with existing boundaries. Static checks cannot establish semantic independence, deep immutability or continuing authority. Qualify behavior and production composition independently, including wrong-capability injection, alias mutation, exception paths, reordered observations, mandatory warnings and failed protected delivery.

## Deferred decisions

Detailed internal module hierarchy beyond the named composition modules, exact function and protocol signatures and future tooling revisions remain open. Defer resource accounting and management design, streaming details, intermediate storage, persistent caching and recovery, concurrency and parallelism, detailed testing infrastructure, catalog encoding and generation tools, implementation milestones and sequencing. Existing resource, deterministic computation, initial sequential evaluation, independence and release constraints continue to apply.

[Part IV](software-architecture-part-4.md) records the subsequent tooling and testing decisions and proposes an implementation sequence.
