# Software architecture, Part IV

## Development tooling, testing, qualification and implementation strategy

This document records the owner-approved development strategy. The [roadmap](#implementation-roadmap) proposes a dependency order for review. The current specifications and [implementation and release gates](design-requirements.md#implementation-and-release-gates) govern. Selecting a tool establishes neither its fitness for a particular build nor the correctness of the software it examines.

Preserve [Part I's three claims](software-architecture.md#three-different-claims). Development evidence contributes to utility qualification (Q) for identified versions and conditions. Every invocation still owns execution assurance (E). Only completed independent transformation verification (T) can establish the [bound transformation claim](mathematical-model.md#transformation-verification-acceptance). Neither a green build nor an earlier qualification substitutes for these decisions.

## Interpreter and dependencies

Adopt CPython 3.15 as the development baseline. Prefer a separate installation alongside the operating system's Python. Earlier Python compatibility is unnecessary for production development. Preserve existing offline specification scripts and their own documented prerequisites.

| Claim | Evidence and limit |
| --- | --- |
| Source compatibility | Syntax, language features and declared interfaces target Python 3.15. A type check cannot establish runtime behavior. |
| Development compatibility | The selected interpreter, wheels, native components, tools and plugins install and execute the intended checks together. |
| Qualified execution | Initially qualify one specific conventional GIL-enabled CPython build on Linux x86-64 under the [platform boundary](platform-requirements.md#approved-boundary). Bind executable, build options, standard library, extensions, loader, libraries, environment and actual interfaces. No inference to another build or free-threaded execution. |

Document interpreter update review, changed dependencies and behavior, affected claims and regression qualification before transferring reliance. Include parsing and serialization, typing behavior, subprocess and filesystem semantics, provider interfaces, measurement and instrumentation. The historical VM configuration is evidence about its own experiments. Preserve RC-001–011 admission, executable identity and fresh per-operation gates on both VM and eligible physical hosts.

Prefer the standard library where adequate. Presume against third-party Python runtime packages. Each exception needs technical justification and owner review. Retain qualified Git plumbing, native platform interfaces, cryptographic providers and their actual transitive dependencies under [Part I](software-architecture.md#provider-boundaries). A standard-library call can still depend on native code. Development tools confer no production capability and must not be required to run the library, CLI or verifier-only distribution.

### Rebuilding a development environment

Use `venv` and `pip`, with project metadata and reviewable tool configuration in `pyproject.toml`. No additional environment manager is required for v1. Maintain an explicit direct dependency list containing **mypy, Ruff, pytest, Hypothesis, coverage.py and pytest-gremlins**. The last selection is conditional on qualification. Keep a fully version-pinned, hashed requirements file covering the direct and transitive installation set.

Review updates deliberately, including changes in resolution, supported interpreter and platform tags, artifacts, native dependencies, tool defaults and results. Record the installer and bootstrap environment. Prefer binary-only installation. Prepare a local wheelhouse with the complete reviewed set for the target. Demonstrate a fresh offline installation with index access disabled, only local inputs and required hash checks. Reject missing or substituted distributions and unintended network or build dependencies. Exclude virtual environments, downloaded distributions, caches and incidental generated files from version control. Retain controlled qualification evidence separately.

A matching hash establishes equality with the expected content identifier. Establish trust in the expected distribution, digest source and provenance separately. Reproducing Python packages alone cannot reproduce a qualification environment. Record the interpreter build, OS, architecture, filesystem and mount semantics, Git, providers, native libraries, policies, profiles, effective controls and relevant configuration alongside the source revision and tool identities.

## Static development and release gates

The owner accepts residual risk from defects in the selected development tools. Demonstrate the initial configuration on representative passing and failing examples, including ordinary and nested discovery. Repeat affected demonstrations after material configuration, layout or version changes. Use ordinary recursive discovery. No independent infrastructure for proving tool correctness or reconciling every routine static run is required.

Investigate observed or suspected malfunctions and all warnings. Correct the issue, explicitly accept an understood warning with reasons, or record it as outstanding and withhold affected credit. Crashes and configuration errors cannot count as passes. Preserve independent domain expectations, substantive coverage and mutation requirements, and all execution and verification gates.

### Type checking

Apply [Part II static qualification](software-architecture-part-2.md#static-qualification) using the [project configuration](../pyproject.toml). Require strict mypy for production, including checks on explicit, imported, expression and decorated `Any`, omitted generic arguments, annotations, unreachable code, uncoded ignores and exhaustive matches. Review the effective strict options on upgrades. Review the narrow Part II exception for immediate containment of external `Any` returns as `object` and subsequent runtime validation. Mypy can accept even an unjustified more specific assignment. Enforce exhaustive handling beyond match statements where necessary. Static types cannot establish actual authority.

Check tests separately with ordinary mypy where practical. Allow `Any` from fixtures, decorators, instrumentation and other test code. Ordinary checking of internal scripts is desirable. Encourage annotations in both populations. Keep third-party dependencies outside project source gates. Development instrumentation must neither enter production dependencies nor relax production checking.

### Formatting and linting

Require stable Ruff formatting and lint checks for production and tests. Internal tool linting and formatting are optional. Follow PEP 8 with Python 3.15 syntax, a 100-character target, 80 where practical, four spaces, double quotes and LF. Use the individual rules in project configuration. Check import order and formatting without rewriting sources. Review diagnostics and edit deliberately.

Prohibit production `assert` statements with S101. Require explicit checks and appropriate failure results. Permit assertions in tests and internal tools and preserve `typing.assert_never()` for closed alternatives. See the [developer commands](development.md#static-checks).

## Assurance-first development

Apply this cycle to each mathematical subsystem, including early phases.

1. Review definitions, representation rules, invariants, failure classes and acceptance predicates. Identify shared primitives and the independently derived domains.
2. Derive positive, negative, boundary and adversarial fixtures and expected outcomes independently. Establish a passing counterpart before each isolated mutation.
3. Implement the assurance interpretation and applicable acceptance predicates.
4. Test and qualify that scope against independent fixtures, properties, coverage, mutations and negative controls. Record limits of synthetic evidence.
5. Implement construction directly from the governing specifications.
6. Submit constructed results to established assurance and compare both interpretations with independent expectations.
7. Investigate discrepancies from authoritative bytes, mathematics and policy. Treat either implementation or the test oracle as a possible source of error. Preserve regressions.

Ordinarily assign corresponding construction and assurance work to separate development contexts without consulting the other family's implementation. Derive the test inputs and oracles separately from both. Permit explicit subsequent cross-review and discrepancy investigation. Share [qualified elementary operations](software-architecture.md#shared-primitives-and-independent-interpretation) and [fundamental vocabulary](software-architecture-part-2.md#shared-vocabulary) where justified. Reimplementing an elementary operation solely for duplication adds review cost without establishing independence.

Let $C:X \to Y$ construct evidence, and let $A \subseteq Y$ be the admissible set for a fixed claim. Tests of a verifier only on $C(x)$ observe at most $\operatorname{im}(C)$. Two verifiers can agree there and disagree everywhere else. A sound constructor may omit admissible alternatives and produce no inadmissible inputs at all. Exercise valid representations outside its output where available and directly supply malformed, unauthorized, incomplete and contradictory evidence. For example, remove a mandatory T row from an otherwise correct result population and independently require rejection for the omission.

Separate contexts, AI assistance, common specifications, synthetic fixtures, differential agreement and mutation analysis cannot prove mathematical independence or exclude common-mode errors. Review shared assumptions, omitted populations and oracle mistakes under the [independence review](verification-requirements.md#independence-review). Withhold qualification when soundness remains unsupported.

## Test evidence

Use pytest for organization and execution and Hypothesis for generated properties. Use the [controlled developer commands](development.md#running-tests). Initial Level 1 and 2 budgets are 100 and 1000 examples per property respectively, with fresh randomized generation, shrinking, health checks and no per-example deadline. Adjust to the property and cost. Set Level 3 controls individually during qualification. Generation supplements deterministic cases and independently derived expectations. A round trip can preserve a shared specification error.

Accept passing cases within their scope. Investigate failures and strict unexpected passes. During development allow documented expected failures with an explicit removal condition and a narrow failure mechanism where practical. They and justified skips earn no credit. Resolve all expected failures affecting applicable release requirements before release qualification. Fail collection and fixture errors and unexpected empty runs. Investigate warnings before acceptance. Crashes, interruptions and timeouts earn no credit. A successful process exit alone cannot establish qualification.

| Category | Purpose and examples |
| --- | --- |
| Unit | Exercise one checked contract and its failure paths. |
| Property-based | Vary valid and invalid inputs, partitions, graph shape and boundary values. Check independently stated invariants. |
| Independently derived known-answer | Check exact frame bytes, candidate sets, graph supports, preimages, commitments and decisions against reviewed expectations. |
| Differential | Compare family results, accounting for permissible differences such as valid traversal orders. Resolve agreement against an external oracle. |
| Negative | Isolate a violation and require its intended cause, classification and safe disposition. |
| Integration | Exercise production composition, actual adapters and handoffs across operations. |
| Qualification | Map reviewed evidence to the specified claims for the exact build, configuration and supported environment. |
| Regression | Retain minimized failures and their original context, expected result and reason. |

Record versions, profiles, settings, seeds or replay data, explicit environmental inputs and the realized failing example. Preserve original and minimized counterexamples where needed. Replay concrete cases deterministically without depending solely on a seed, local example database or generator internals. Turn genuine defects into permanent deterministic regressions. Protect sensitive inputs and use safe synthetic counterparts for public runs. For qualification, compare test discovery with the required cases. Skipped, uncollected or aborted work cannot supply evidence of a pass.

### Coverage acceptance

Require **100% statement coverage and 100% branch coverage** with coverage.py for the deterministic mathematical core, shared mathematical primitives, mathematical types and checked constructors, deterministic artifact codecs and canonical serialization. Measure construction and assurance independently with distinct test selections and reports. Account explicitly for shared code and each covered scope. A merged report cannot compensate for a missing family result.

* Reconcile the expected source inventory to measured files, including never-imported modules. Check branch measurement is active, all required execution contexts are captured and collection and reporting completed. Reject missing files, unexplained empty denominators, path mismatches, stale data and accidental exclusions.
* Inspect raw statement and branch counts separately. Require zero missing in each applicable population. Rounded displays and combined percentages cannot establish either gate. Review omitted lines, implicit tool exclusions and partial branches. Difficulty of testing never justifies exclusion. Require explicit review and reasoning for genuinely unreachable defensive code. Record the treatment and residual limitation.
* Require meaningful assertions on success and failure, including exact result variant, value, evidence, side effects and rejection reason. Measure platform adapters, filesystem and subprocess handling, other external interfaces, CLI and presentation. Review uncovered branches there without imposing an arbitrary percentage. A deterministic core function remains in scope even if placed beside an adapter.
* Preserve machine-readable measurements, configurations, source and test inventories and review dispositions for qualification. Exercise the measurement path with a deliberately unexecuted file and a missing branch to demonstrate detection.

The [measurement procedure](development.md#coverage-measurement) scopes production evidence separately from development tools, tests, dependencies, historical experiments and synthetic fixtures. Review environment-dependent operations without imposing arbitrary thresholds. Account for default and explicit exclusions, including the effect on destinations and denominators. Never credit an excluded path as executed. Preserve useful defensive checks and review the mathematical or operational reason for any claimed unreachability.

Prefer separate validation branches for independently specified acceptance, rejection, verification or diagnostic requirements. Exercise explicit mathematical boundaries, adjacent values inside and outside each applicable domain, representation limits and other consequential transitions. For consequential compound decisions, especially acceptance, rejection, authorization, execution permission and verification, use modified condition/decision coverage (MC/DC) reasoning to demonstrate each condition's independent influence where practical. Select pairs that change the decision by varying that condition while holding other conditions fixed where possible.

When independence is difficult or infeasible, manually examine the predicate and its dependencies. Distinguish necessary mathematical coupling from redundant, ineffective or defective conditions. Document consequential exceptions and reasoning proportionately. Recommend independent condition testing for ordinary computational flow. No universal automated MC/DC measurement, exhaustive Boolean enumeration, solver or additional coverage tool is required. Preserve mathematical clarity over restructuring for a statistic.

Structural coverage supplements independently derived expectations, deterministic boundaries, known-answer vectors, generated properties and substantive assertions. Execution coverage records what ran. Correctness depends on the predicates and oracles, requirements coverage on traceability to obligations and fault detection on whether tests distinguish erroneous behavior. None follows from a percentage.

### Mutation analysis

Apply mutation testing to the deterministic mathematical core. Initially select pytest-gremlins subject to qualification against the selected CPython build and actual implementation. The [published package metadata](https://pypi.org/project/pytest-gremlins/) reviewed for this design lists classifiers through Python 3.14. That leaves 3.15 compatibility unestablished. Demonstrate actual mutation, execution, outcome attribution, report completeness and cache controls before reliance. Disable mutation-result caching during formal qualification and verify fresh evaluation.

Start from passing unmodified tests. Demonstrate the configuration with representative known kills and survivors. Verify the intended changed code actually ran in the relevant environment. Reconcile generated, selected, executed, excluded and unresolved mutants by identity with machine-readable reports. If tool categories conflate outcomes, retain the underlying observations and classify explicitly before crediting evidence.

| Outcome | Required treatment |
| --- | --- |
| Genuine kill | Establish that the test detected the injected fault through the intended contract. |
| Survivor | Examine and disposition every case. Add regressions for deficiencies and rerun the relevant population. |
| Equivalent | Document why behavior agrees throughout the applicable domain, including adverse outcomes and effects. Passing tests alone cannot demonstrate equivalence. |
| Timeout or execution error | Record separately, diagnose and repeat as needed. Infrastructure failure earns no kill credit. |
| Excluded or incomplete | Identify excluded mutants and rationale separately from interrupted, missing or unevaluated work. Withhold completion for outstanding required evaluations. |

Retain deliberate domain-specific mutations alongside generated ones. Examples include swapping repeated tree targets, dropping coincident dependency support, changing a commitment domain, shortening a SHA review window or admitting a stale approval. Require independently specified results. No initial numerical mutation-score threshold applies.

In a preliminary synthetic example, full statement and branch coverage left an incorrect comparison boundary and a change from `False` to `None` undetected. Exercise equality at the threshold and check exact result contracts. When the required result is the Boolean false, a test such as `assert result is False` distinguishes it from `None` and integer zero. A truthiness test accepts all three and equality with false also accepts zero. This example motivates stronger oracles. It qualifies no tool version, environment or subsystem.

## Continuous integration and release qualification

Maintain the substantive procedures in the repository, independently runnable from the command line. Each level includes all preceding levels. Preserve the distinction between introducing a gate, measuring an implementation and satisfying the gate.

| Level | Required work | Evidence |
| --- | --- | --- |
| 1 — Routine development | Ruff checks for production and tests, strict production typing, ordinary test typing where practical, unit and regression suites, selected properties and coverage measurement | Exact revision, tool versions, selections, results and measured scope |
| 2 — Comprehensive integration | All Level 1 checks, comprehensive properties, mutation testing of affected components, dependency and capability separation checks, integration and negative cases, fault injection, documentation consistency and link checks | Independent expectations, complete test inventory, coverage reconciliation, mutant dispositions for the evaluated scope and explanations of applicability |
| 3 — Release qualification | All Level 2 checks, complete applicable mutation testing and survivor disposition, all applicable normative vectors, runtime capability qualification, verifier-only distribution, offline installation and execution, exhaustion and interruption testing, dependency, executable and environment identity checks | Reviewed claim-to-evidence record, full machine-readable reports, failures and dispositions, reproducible procedures and protected qualification archive |

Before pushing changes to GitHub, require all applicable Level 1 and Level 2 checks to pass on the controlled Linux VM for the proposed revision. Determine applicability from the changed contracts and their consumers. Include both families when a shared primitive changes. A missing tool, broken measurement or failing applicable test cannot make work inapplicable.

After pushes, use GitHub Actions for additional publicly visible independent execution of applicable Level 1 and Level 2 checks. Keep orchestration minimal and use the same repository procedures. Enumerate unsupported hosted checks and their reasons visibly. An incomplete hosted run cannot be presented as a full pass. Any README indicator must describe its actual scope. Use publishable fixtures and no production signing credentials. The operator controls commits, signing and publication. Hosted CI grants no release authority.

Conduct Level 3 under explicitly controlled conditions. Record source and distribution identities, interpreter and dependency closure, exact executables and profiles, commands, test and vector populations, configuration, independent expected results, observations, limitations and review decisions. Protect and archive qualification evidence without embedding private credentials or exposing sensitive material. This is distinct from automatic archival of user migrations. Require the [diagnostic catalog release checks](software-architecture-part-2.md#published-identifiers-and-catalog) and [v1 publication decision](software-architecture-part-3.md#diagnostic-catalog-disposition).

Apply the complete [verification test matrix](verification-requirements.md#test-requirements), codec and signature vectors, current amendment controls and [runtime investigations](runtime-capability-requirements.md#outstanding-investigations). Retain required interoperability work and negative controls. Check applicability explicitly, including conditional probes. Retain historical evidence with its original scope. The three [offline specification checks](requirements-amendment-7.md#specification-controls) are useful finite oracles. They cannot qualify production code, replace investigations or demonstrate a live gate. No additional comprehensive isolation experiment is required.

## Implementation roadmap

The following is a preliminary engineering sequence. The numbers group deliverables and allow overlapping independent work. Each mathematical row follows the assurance-first cycle above. Phase 6 assembles predicates already developed and qualified within their respective scopes. Complete operational handoffs arrive later.

Use **L1** for routine checks, **L2** for the cumulative integration gate and **L3** for controlled release qualification. Each row requires the applicable levels through the indicated gate, including coverage and mutation obligations for implemented domains. Completion means the listed evidence has been reviewed and the exit condition established for that scope. No row waives the VM pre-push rule. The final column identifies open matters for review when relevant, without adding blanket prerequisites.

| Phase and objective | Prerequisites and principal deliverables | Independent evidence, gate and exit condition | Specification anchors and remaining decisions |
| --- | --- | --- | --- |
| 0. Development environment, repository structure and testing | Use the selected baseline and Part II boundaries. Establish a reproducible tool environment, reviewed metadata, pins, wheelhouse procedure, test layout, dependency checks and command-line gates. | L2 for available infrastructure. Demonstrate clean offline setup, passing and failing controls, file discovery, coverage reconciliation and representative mutation controls. Identify unsupported capabilities explicitly. | DR-001, RC-001, VR-025-03. Select exact development build, pins, reviewed lint rules and procedures during this work. |
| 1. Mathematical types and shared primitives | Use Phase 0 checks as they become available. Build checked nominal values, arithmetic, framing, conversions, elementary hashing and bounded byte operations. | L2. Independent boundary and known-answer vectors, role swaps, malformed encodings and fault tests establish each narrow contract. Require full core coverage and mutation review. | DR-038, AF-002–007, VR-022. No further policy decision for supplied values. |
| 2. Git codecs and native structure | Use Phase 1 values and supplied frames. Develop assurance byte checks, then construction representations. Include trees, commits, tags, signature boundaries, provenance, native edges and supplied ref records. | L2. Independent grammar, rejection, repeated-edge, round-trip and byte-accounting cases pass for both widths and all admitted pairs. Distinguish structural tests from provider validity. | DR-002, DR-042, OC-001–020, OC-024, VT-031–034, VT-057–058. Live interoperability remains later. |
| 3. Reference recognition and resolution | Use Phase 2 regions, independently supplied complete logical inventories and scoped sets. Develop separate scanners, indexes, review predicates and candidate evidence. | L2. Check original offsets, maximal runs, odd prefixes, out-of-scope competitors, LFS, decimal and SHA review, late classification and partition independence against expected records. | DR-010–012, OC-025, AF-012–013, VT-061–066. No new recognition policy. |
| 4. Graph and transformation mathematics | Use Phase 2 edges and Phase 3 decisions. Build native closure, prerequisite support, cycle diagnostics, mappings, ordered edits and correspondence checks. | L2. Independently derived closures, SCCs, repeated supports, self-loops, valid orders and edited bytes agree. Recheck Phase 3 with derived scope. | DR-006, DR-013–014, OC-011, VR-004–010, VT-004, VT-064–065. Defer packed layout choices. |
| 5. Canonical artifacts and commitments | Use Phase 1 framing and typed records from Phases 2–4. Build strict JSON primitives, independent schema interpretations, collection checks, snapshot and logical streams and signed-message reconstruction. | L2. Independent exact bytes and digests, wrong domains, duplicate keys, omissions, order changes and substituted signature files exercise both families. | AF-002–009, AF-010–032 as applicable, VT-009, VT-056, VT-060. Actual policy documents needed before live reliance. |
| 6. Independent validation and verification mathematics | Compose earlier checks over supplied evidence. Establish validation registry, policy and fact dependencies, complete T registry and instance coverage, result precedence and distinct authentication predicates. | L2. Inject omitted, duplicate and surplus results, stale revisions, false producer claims, unavailable evidence and objective substitutions. Demonstrate independent decisions for all five requests without live authority. | DR-022, DR-032, DR-041, DR-052–053, AF-014, AF-019, AF-031, VR-025–026. Resolve supported extensions and policy contracts for integration. |
| 7. Platform and controlled interfaces | Use Phase 1 bounds, Part III lifetimes and earlier mathematical contracts. Integrate supervision and protected channels, physical readers, controlled views, Git reconciliation, public providers, destination preflight and writing in separately qualified steps. | L2 plus applicable interface qualification before reliance. Compare real storage and retrieval to independent censuses. Exercise malformed responses, aliases, missing status, storage faults and public-only paths. | DR-039–043, DR-048–050, OC-017–023, RC-001–011, RCT-001–016 as applicable. Fix builds, limits, storage semantics, plumbing and access profiles. |
| 8. Signing, authorization and attestation | Use Phases 5–7 and approved external policies. Integrate approval, authorized native and manifest generation, attestation and independent public checks through separate capabilities. | L2 plus applicable provider qualification. Use controlled test keys, independent role and payload vectors and denied-action controls. Prove no dependent signer invocation on failed gates and no signer dependency in VERIFY. | DR-033–034, DR-044–047, DR-051, AF-008, AF-015–018, AF-029–032, RC-009, VT-042–045. Fix keys, trust, credential, evidence and provider policies before affected use. |
| 9. Complete operations and CLI | Assemble all seven Part II composition paths and thin CLI with revision, diagnostics, catalog generation, lifecycle, status and delivery contracts. Integrate the separately bounded public REMEDIATE interface. | L2. Compare library and process outcomes, read-only rejection and revision, protected delivery, interrupted construction, retry and verifier-only installation. Demonstrate complete positive and adverse paths. | DR-003–005, DR-029–032, DR-035, DR-050–053, AF-021, AF-025, AF-028, RC-011, VT-054–056, VT-067–069. Finalize applicable interfaces, status mappings and catalog encoding before use. |
| 10. Integration, qualification and release preparation | Use identified candidate distributions, supported environments, approved profiles and accumulated independent evidence. Reproduce the complete applicable matrix and prepare the release evidence archive. | L3. Reconcile every applicable Q obligation, independently review soundness, complete interoperability and failure testing, verify offline distributions and disposition all findings before acceptance. | DR-041, DR-051, VR-001–026, all applicable VT, OCV and RCT controls. Owner retains acceptance, signing and publication decisions. |

### Dependency adjustments for review

* **Split Phase 0 into bootstrap and continuing configuration review.** Use representative configuration controls first. Real-code mutation and coverage qualification require later subjects. Keep outstanding checks visible and withhold affected gate credit. Do not delay unrelated deterministic work pending final release infrastructure.
* **Move foundational checks forward where consumed.** Native closure depends on parsed edges and is needed for scoped recognition. Develop it after Phase 2 or use independently supplied scope in Phase 3 and reconcile in Phase 4. Semantic edges cannot expand native scope. Start canonical primitives after Phase 1 and bring in artifact slices when needed. Do not share either family's higher-level interpretation.
* **Separate public evidence from live authority.** Phase 6 can evaluate supplied observations and synthetic policies without a signer. Qualify physical census, controlled access, public signature checks and evidence interpretation before relying on them. Phase 8 integrates authorized generation. ATTEST still consumes an already completed, sealed VERIFIED handoff. Assembly order creates no backward artifact dependency.
* **Start integration contracts before the final assembly phase.** Specify applicable diagnostic, resource, supervision, staging, retry and handoff contracts before integrating each affected subsystem. Begin verifier-only dependency checks in Phase 0 and exercise actual stripped distributions as soon as possible. Carry forward [Part III failure cases](software-architecture-part-3.md#future-qualification-cases) throughout development.

## Consistency and readiness review

No direct conflict was identified between these decisions and the current specifications. The [Amendment 7 readiness decision](requirements-amendment-7.md#readiness) permits deterministic implementation with supplied bytes and synthetic evidence. The historical Python installation and the minimum interpreter for existing vector scripts do not fix the new implementation baseline. The controlled VM pre-push requirement governs development. It leaves the eligible production platform boundary unchanged.

The following issues require evidence or later decisions.

* **Tool compatibility.** Pin and test the actual 3.15 environment, including wheels, plugins, typing of test interfaces, coverage instrumentation and mutation behavior. A classifier, successful import or sample report is insufficient. If the selected mutation tool cannot discharge its role, bring the limitation and alternatives to owner review before claiming the affected gate. Keep the mutation obligation intact.
* **Measurement scope.** Review production and test discovery, core boundaries, each family's independent measurements, shared code, unreachable defenses and machine-readable evidence. Validate that an omitted file, skipped control or infrastructure fault cannot improve the apparent outcome.
* **Release limits.** Tools cannot establish mathematical soundness, physical completeness, executable provenance, source continuity, authority, real provider interoperability or protected completion alone. Require independent review, actual interface qualification and the full applicable Q, E and T distinctions under the [verification requirements](verification-requirements.md#assurance-categories). The [runtime gates](runtime-capability-requirements.md#operation-ownership) remain mandatory at every applicable invocation.
* **Deferred matters.** Final supported builds, numerical limits, detailed internal interfaces, storage layouts, policy documents, catalog encoding, operational procedures and release evidence formats can be decided at their applicable gates. The existing deferred feature set stays separate.

### Recommended first assignment

No additional architectural decision is required to begin Phase 0. Start with a controlled VM development bootstrap. Identify the candidate GIL-enabled CPython 3.15 build, review direct and transitive pins, prepare the wheelhouse and demonstrate a clean offline rebuild. Establish repository-local check commands with small synthetic passing and deliberately failing cases for mypy, Ruff, pytest, Hypothesis, coverage and mutation reporting. Record exact tool identities, observed limitations and unresolved qualification work. Keep production implementation, release signing and hosted orchestration outside that first assignment.
