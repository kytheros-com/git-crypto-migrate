# Software architecture, Part III

## Resource management, storage and failure handling

This document records the owner-approved v1 design. It develops the [computation and resource boundaries](software-architecture.md#computation-and-resource-boundaries) of Part I and the [capability contracts](software-architecture-part-2.md#capability-contracts-and-composition) of Part II. The current specifications govern. Examples illustrate possible implementations. Qualification cases describe future work.

Three questions govern a resource decision. Can the implementation represent and process the next value safely? Does the applicable contract permit the operation? Can the environment supply the necessary resources? Failure on the third question alone establishes no fact about repository validity.

## Resource accounting

### Kinds of limit

| Control under [DR-038](design-requirements.md#dr-038) | v1 treatment |
| --- | --- |
| Representation and correctness | Check conversions, arithmetic, ranges, cumulative counts, indexing, depth, lengths and expansion before allocation or reliance. Reject overflow, truncation and incomplete parsing. Python integer precision does not remove format, indexing or allocation limits. |
| Operational | Enforce mandatory profiles and selected utility or operator limits. Document scope, units, measurement points, enforcement, permitted overshoot and response to excess. A tighter limit cannot change policy, waive protection or shrink the required population. |
| Environmental availability | Leave general memory, computation and storage availability to the host. Allocation, scheduling or storage may fail. Capacity estimates cannot prove availability. Qualify any environmental mechanism relied upon for a required protection before use. |

V1 introduces no general CPU-time, elapsed-time or cumulative computational-work budget. There is no arbitrary repository-size limit or independent object or disposition count cutoff. Representation limits and specific work bounds still apply. For example, constrain physical copies, index and delta expansion, graph edges and supports, candidate fanout, complete scans and rescans, diagnostic generation and artifact parsing. Bound physical and unfolded signature data, decoded envelopes, nested lengths, provider channels, aggregate processing and output expansion separately under the [platform requirements](platform-requirements.md). Do not derive production maxima from experiment sizes.

Preserve controlled subprocess lifetimes, bounded concurrent input and output, framing, status, applicable deadlines, termination and reaping. Under [RC-005](runtime-capability-requirements.md#isolation-and-test-protocol) bound **each probe and the aggregate stage suite**, including setup, fixtures, process count, execution, memory and storage demands, responses, evidence, termination attempts and cleanup. Enforce these controls even for public readers. Synthetic fixture writes confer no destination authority. A stalled child cannot consume unbounded time on the grounds that the operation has no general deadline.

### What to measure

Prefer pure mathematical functions that return applicable resource consumption alongside typed results and findings. Pass any necessary remaining allowance explicitly. Keep ownership of live handles and supervision at effect boundaries. Avoid threading a mutable accounting service through every function or introducing continuations merely to collect counters.

| Quantity | Example | Composition |
| --- | --- | --- |
| Cumulative consumption | Bytes processed including repeat reads | Add checked increments within the declared scope. Releasing a buffer does not reverse work. |
| Current occupancy | Logical bytes held in live buffers or temporary files | Account for acquisitions and releases over the same population. A transfer changes the responsible owner without duplicating the allocation. |
| Peak occupancy | Largest simultaneous live footprint in a defined domain | Take the maximum of current occupancy over the relevant lifetime. Include retained inputs and outputs that overlap later work. |

For example, two successive equal buffers can process twice one buffer's capacity while only one is live. Retaining the first during the second changes the peak. A sum of local peaks need not describe the actual peak, and a maximum of local peaks can omit overlapping allocations. Distinguish logical payload size, allocated capacity, filesystem consumption and process residency. Cumulative processed bytes cannot measure resident memory. Python object overhead, allocator retention, shared values and external processes further limit such estimates. No comprehensive host accounting is implied.

### Prospective and deferred checks

Enforce hard limits prospectively wherever required. Check the largest permitted increment against the remaining allowance before performing a bounded action. For variable expansion constrain the production of output itself. Checking after an unbounded decompression or allocation cannot protect the allocation. At a boundary require independent evidence of exact completion. Reaching the limit never establishes end-of-input.

Where the governing contract permits deferred accounting, bound the interval between checks conservatively. For example, with a checked total at most $L$ and at most $B$ additional units across **all** outstanding work before the next check, the total is at most $L+B$. Document that bound, verify the sum is representable and stop on detected excess. A buffer size alone proves no such bound if retries, expansion or nested calls can add more. Where no overshoot is allowed, restrict the action to the remaining allowance or reject before it begins. Never defer a protection check.

Include work already performed on adverse returns. When an exception prevents a normal return, use established measurements or a justified conservative bound where possible. For example, an owner can reserve a maximum before calling and reconcile actual use on return. Do not treat lost accounting as zero or assume an attempted release succeeded. If a required bound can no longer be established, stop affected work. Preserve known findings and disclose uncertainty where safe. An abrupt stop can prevent any final accounting.

## Materialization and streaming

Keep dependency graphs, primary indexes and correspondence mappings in memory. They may live throughout an operation when this simplifies repeated access and avoids reconstruction. Retain them only within their useful lifetime and applicable controls. This choice makes some migrations dependent on substantial available memory. Exhaustion stops the affected operation. V1 has no automatic disk-backed graph fallback. Defer published hardware recommendations until measurements cover representative and adverse workloads.

Compact homogeneous collections are permissible behind checked interfaces. For example, a family could assign dense local vertex indexes and store adjacency in packed neighbor arrays with checked offset ranges. Validate widths, products, endpoints, role, inventory membership and index-to-ID correspondence. Keep every supporting occurrence and coincident native relationship required by DR-013. A dense index has meaning only within its owning interpretation. It cannot stand in for a nominal source or destination identifier, define canonical order or authorize reuse of a producer's graph by assurance. Layout and index widths remain open.

Prefer streaming large object contents, pack data, hash preimages, serialized outputs and large artifact collections. Use protected spooling for additional passes, late classification or ordered output where necessary. Streaming an inline artifact does not permit externalizing a required field. Preserve AF-006 record order and exact LF framing, AF-007 domains and bytes, AF-032 messages and the complete inline VerifiedState inventory where required.

Apply [partition independence](software-architecture.md#streaming-and-materialization) to every successful computation. Identical complete bytes and other inputs with sufficient resources yield the same mathematical result and required canonical bytes across partitions. Carry partial lengths, delimiters, UTF-8 sequences, armor, qualifiers, hexadecimal runs and SHA proximity windows across reads. Preserve original coordinates. A late NUL or malformed UTF-8 can exclude an otherwise complete blob from scanning. A failed read cannot establish that exclusion. Distinguish a complete empty collection from a missing, interrupted or partially consumed stream.

Keep dependent findings, digests and output provisional until applicable end conditions, status, coverage, order, counts and bindings have been checked. Never treat truncation as absence, act on a partial candidate index or infer success from a valid prefix. Diagnostic display limits may mark omissions in permitted presentations. Only explicit policy can permit partial diagnostics with disclosed unscanned coverage. Exhaustion itself never grants that permission or discharges mandatory work.

## Storage classes and protection

| Storage | Authority and lifetime | Disposition |
| --- | --- | --- |
| Invocation-owned temporary storage | Ordinary working files for spools, scratch data and temporary views. Keep associated indexes, offsets and lengths in memory where appropriate. | Attempt automatic cleanup when no longer needed. No checkpoint or independent evidentiary authority. |
| Durable migration artifacts | Retained plans, collections, reports, signatures and other evidence subject to their own identity, completion and trust rules. | Preserve exact protected bytes through handoff and use. Reassess applicability before later reliance. |
| Destination repository | Separately controlled construction state, including partially written objects and refs. | Retain incomplete repositories for operator disposition. Never classify the destination as disposable scratch space. |

V1 requires neither a database engine nor a general-purpose custom storage system. A spool may preserve an exact capture for checked re-reading. Its file name, presence or in-memory index proves neither origin nor completeness. Check offsets and lengths against the established capture and preserve identity through each use. Durable here describes intended retention. AF-028 permits controlled delivery without persistent files and provides no power-loss recovery, forced synchronization or transactional durability guarantee.

### Sensitive working material

Temporary bytes may expose blobs, raw pseudorefs, paths, configuration evidence, credentials embedded in repository data or diagnostic context. Apply [DR-050](design-requirements.md#dr-050) disclosure before capture, including unattended use, explaining retention and potential recipients. Establish protected result and error channels first. Public verification evidence can still be sensitive. No automatic publication or transmission is authorized.

Apply the [actual filesystem controls](platform-requirements.md#3-kernel-and-filesystem-capabilities) from creation through use and cleanup, including partial files, spills, logs and crash outputs.

* Create owner-only private directories with mode 0700 or stricter and evidence files exclusively with mode 0600 or stricter. Enforce a creation mask of 0077 or more restrictive. Verify ownership, ancestors, effective access, inherited and access ACLs, mount behavior and stable identity. A later permission repair cannot close an initial exposure.
* Confine retrieval and cleanup to established objects. Reject direct and indirect aliases, path substitution, escapes and unintended descriptor inheritance. Protect memory, pipes and other channels equivalently. Preserve AF-006 literal locator rules and AF-023 check-to-use consistency. Never alter source permissions or use submitted inputs as workspace.
* Keep scratch, protected evidence, source, destination and preflight state distinct. Qualify RC-006 preflight setup, cleanup and equivalence on intended storage. Keep VALIDATE read-only even during interruption and cleanup. Never overwrite an existing evidence file or fall back to an unprotected output.
* Stop unsafe processing immediately if protection is lost or uncertain. Limit any warning to safe recipients and bounded inert presentation. Maintain protection of remaining sensitive material. Ordinary removal offers no secure-erasure guarantee. No general deletion, redaction, encryption or archival service is implied.

## Ownership and teardown

Give each acquired resource an explicit responsible owner. Distinguish borrowed access from transfer. Transfer responsibility deliberately, with a defined handoff point and a responsible party if handoff fails. Keep the object and its protections live through the last required consumption. Release resources promptly when their useful lifetimes end. No correctness or security property depends on garbage collection or finalizers.

Prefer Python context managers and `contextlib.ExitStack` for scoped ownership and partial acquisition. For example, register cleanup as each resource is acquired and unwind dependents before their providers. Arrange child supervision, stream handling and evidence finalization in the order their contracts require. Blindly closing all descriptors first can lose status or disrupt completion. Keep the protected error path available for teardown failures. A context manager cannot guarantee execution after process death.

| Event | Owner response |
| --- | --- |
| Normal return or anticipated adverse result | Finish required observations, supervise children, check required releases and deliver the matching sealed result. Attempt reclamation of remaining owned scratch. |
| Exception or cancellation | Stop dependent actions, prevent pending success, terminate and reap controlled children as required, unwind acquired resources and retain established evidence safely. Cancellation cannot silently detach work or count as a completed negative evaluation. |
| Secondary cleanup failure | Preserve the initiating cause and known findings. Record the additional failure separately where safe. Continue independent safe cleanup without hiding either fault or releasing a stale result. |
| Abrupt termination | Reporting, final status and cleanup may be impossible. Leave no inferred completion. Treat residual files as potentially sensitive and incomplete until their status is independently established. |

Separate **mandatory teardown** from **best-effort reclamation**. Required termination, reaping, protection, checked output closure, probe cleanup and completion cannot be excused as housekeeping. Reject uncertain RC-005 termination or cleanup. A failed write, flush, close or protected delivery cannot be discounted because bytes appear present. Failure to reclaim unrelated scratch is not itself evidence of a transformation defect. Assess its effect on all required controls before relying on any result. Never claim cleanup that was not established.

Preserve operator-maintained source quiescence from ingestion through establishment of the publicly checked signed assertion or termination of the attempt. Never obtain it by modifying or locking the source. Maintain exclusive destination isolation and stability under DR-035 and DR-043 through the required independent verification and signed assertion. The end of an inner library call does not end these wider obligations. Protect evidence through delivery and consumption.

## Failure, restart and reliance

### Result boundaries

Keep anticipated adverse findings, insufficient evidence, operational failures, internal defects and abrupt termination distinct. Apply [Part I failure precedence](software-architecture.md#decision-and-failure-handling) and [Part II explicit results](software-architecture-part-2.md#outcomes-and-control-flow). A demonstrated grammar violation remains a finding even if a later allocation fails. An inability to allocate space to examine an object establishes no violation of its grammar.

Where reporting remains possible, classify exhaustion distinctly. A preventing operational fault or implementation defect takes precedence over a completed negative conclusion. Deliver the applicable operational failure result, including OPERATIONAL_ERROR where defined, with established findings and limits when safe. A missing fact without proven failure or evaluator fault may instead warrant an indeterminate result. Never manufacture dependent findings. No diagnostic code or cleanup handler can establish success.

Apply [VR-025 precedence](verification-requirements.md#positive-completion) and [AF-028](artifact-formats.md#independent-verification-report) to each operation and its consumers. Finalize required evidence, diagnostics and stage-local AF-025 observations. Check actual outgoing bytes, mandatory teardown, the sealed decision, invocation identity, status and protected handoff. If release fails, a separately complete error response may still be possible. A lost, inconsistent or unsafe handoff leaves **no consumable conclusion** at that boundary. Preserve an earlier completed inner result only for its own scope. Neither an old file nor a successful process status alone suffices.

### Public results and runtime confidentiality

Across all operations, expose intermediate state through ordinary API results
only when the operation's contract expressly authorizes it. Apply failure
atomicity at each result boundary. An operation that fails to finish must
never publish its requested result as complete. Authorized streaming output,
diagnostic evidence and explicitly defined partial progress retain their
specified status and protection. None establishes completion of the enclosing
operation.

Python provides no general confidentiality guarantee against inspection of
interpreter-managed state. A retained exception can keep traceback frames,
local variables and intermediate objects alive. Debuggers and process memory
inspection can also reveal them. Returning, raising or dropping a reference
does not guarantee unreachability, destruction or zeroization.

This limitation grants no permission to disclose sensitive intermediates.
Keep unnecessary values out of exception messages, diagnostics, logs,
serialized reports and other external channels. All credential, private-key,
signing-provider, access and [sensitive material protections](#sensitive-working-material)
continue to apply, as do the [diagnostic restrictions](software-architecture-part-2.md#diagnostics-as-evidence-and-presentation).

### Restart unit

V1 has no persistent intermediate cache, checkpoint or intra-operation resume. Restart the interrupted operation from its beginning with fresh invocation association, protected outputs, applicable RC-011 gates and independent evaluation. Never resume from a spool, graph, partial collection, previous counter, partially populated result table or destination under construction. Exclude stale and concurrent outputs even when a new attempt fails before its first write.

An earlier completed operation need not be repeated solely because its successor failed. Before relying on retained artifacts, independently establish the required completed handoff, exact identities, current policy and profile bindings, freshness, validity, signatures, authorization, continuity and protection. Recheck applicable source and destination evidence. Never borrow prior runtime gates. If a prerequisite cannot be reestablished, withhold dependent action and repeat earlier work as necessary. In particular, a changed bound plan needs fresh validation and approval.

| Illustrative interruption | Consequence |
| --- | --- |
| VALIDATE stops after reading some collections | Restart validation against the complete submission. Preserve inputs unchanged even on cleanup. A revision remains an explicit PLAN operation. |
| EXECUTE stops after writing objects | Retain the incomplete destination. Restart EXECUTE only after independently satisfying every fresh-destination and preconstruction gate. No reuse of written images as progress. |
| Construction completed but VERIFY lost its final response | No usable verification conclusion from that attempt. Repeat VERIFY in full if the necessary original evidence, isolation and continuity still hold. Apparent destination completeness cannot replace them. |
| ATTEST or final delivery fails after a genuine VERIFIED handoff | No migration completion. Any new ATTEST invocation starts afresh and must establish the exact completed handoff and applicable continuity again. Never promote a residual signature file. |

### Incomplete destinations

Retain incomplete destination repositories under protection for operator disposition. Do not automatically delete an operator-specified destination recursively, clear it for retry or treat it as an invocation-owned temporary directory. Where safe reporting remains possible, identify the affected destination unambiguously, state the last established lifecycle outcome, warn against reliance or publication and explain the operator's responsibility to secure, inspect and dispose of residual material. Preserve required failure evidence separately from disposable working files.

Every new EXECUTE requires a newly created or explicitly designated empty destination. Independently check nonaliasing, exclusivity, intended storage, RC-006 namespace preflight and all DR-004 prerequisites before dependent work. Account for initialization-created HEAD and OC-017 transitions. Check complete proposed images before storage and after retrieval. Finalize refs only after required objects succeed. A nonempty remnant fails the fresh-destination requirement regardless of the apparent validity of its contents.

Distinguish failed construction, completed construction, failed verification, successful verification and completed migration. [DR-051](design-requirements.md#dr-051) requires the full successful chain including independent construction verification, checked attestation and protected delivery of the exact canonical report and three detached signatures. No repository inspection alone proves that history. Later DR-052 verification has its own original-state requirements. Neither DR-053 authentication objective repairs an interrupted migration or proves earlier delivery. Publication remains operator-controlled.

## Diagnostic catalog disposition

The owner has resolved the [Part II catalog question](software-architecture-part-2.md#specification-review-of-catalog-authentication) for v1. Distribute the versioned diagnostic catalog with the corresponding software release and publish the SHA-512 digest of its specified canonical machine-readable representation. Retain [identifier stability and release qualification](software-architecture-part-2.md#published-identifiers-and-catalog), generated reference documentation, synchronization checks, compatibility review and historical release snapshots. Continue to recommend archiving the applicable catalog with protected migration evidence.

Recomputing the digest checks correspondence with an expected content identifier. Authenticating that expectation requires an independently trusted basis for associating the digest with the intended release. An attacker able to replace both a catalog and its accompanying digest can preserve their agreement. Digest publication alone establishes neither provenance nor applicability to a particular historical invocation.

Defer additional authenticated catalog bindings through migration artifacts or policy dependencies. Preserve all schemas, existing diagnostic commitments, AF-029 dictionary scope, AF-032 signed messages and the restricted AF-031 and DR-053 inputs. No catalog retrieval becomes a repository-authentication prerequisite. The earlier analysis remains applicable to any future reconsideration.

## Consistency review and qualification

No substantive conflict was identified with the current clauses or preceding architecture. The distinctions below constrain implementation and review.

* DR-038 permits environmental exhaustion while RC-005 and the platform still require specific finite controls. Qualification must cover aggregate work within those contracts. The absence of a global budget cannot excuse an unbounded required interface.
* Best-effort reclamation applies only outside mandatory protection, supervision and completion checks. Retention under VR-020 includes failure artifacts. DR-050 supplies no general automatic deletion authority. Establish which files remain evidence before disposing of temporary copies.
* An in-memory graph or compact representation cannot narrow the [mathematical acceptance domain](mathematical-model.md#transformation-verification-acceptance). VR-022 distinguishes qualification of limits (Q), enforcement in this invocation (E) and independently checked diagnostic coverage (T). An earlier resource failure alone cannot refute the transformation. A current verifier failure prevents positive completion.
* [Amendment 7](requirements-amendment-7.md) retains actual control and delivery obligations under the trusted host assumptions. No comprehensive isolation experiment, host-wide quota or guarantee of cleanup following host failure is added.

### Future qualification cases

Use passing counterparts, isolated changes and independently expected reasons under the [verification test requirements](verification-requirements.md#test-requirements). These are proposed applications of existing controls, without changes to the vector sets.

| Boundary and trace | Exercise and expected observation |
| --- | --- |
| DR-038, AF-023, VR-022, VT-027 | For each applicable inclusive limit test one unit below, at and above where representable. Check exact end at the limit, overflow before allocation, overlapping buffers, exceptional exits and bounded deferred overshoot. Inject memory, compute and storage exhaustion. No inferred invalidity or smaller success domain. |
| DR-011–013, OC-022–025, VT-057–059, VT-061–066 | Split streams across length, armor, token and lookaround boundaries. Exercise expansion, late exclusion, skewed candidate sets, repeated graph supports and interrupted reads. Compare successful results and canonical bytes across partitions. |
| RC-004–006, RC-011, RCT-011–012, VT-035, VT-044, VT-067 | Exceed individual and aggregate probe bounds separately. Stall concurrent streams, lose child status or fail termination, reaping or cleanup after correct-looking bytes. Reject the affected stage and block dependent signers. |
| DR-001, DR-050, AF-023, VT-054, VT-068–069 | Inject inherited access, aliases, path replacement, lost protection and cancellation during cleanup. Require safe cessation, unchanged inputs, no unsafe fallback and protected residual material. |
| DR-035, DR-043, OC-017, VR-020, VT-024 | Interrupt around object writes and ref finalization. Retain failure evidence and destination, reject reuse of a partial target and verify a fresh attempt repeats preflight. No source changes or automatic publication. |
| DR-041, DR-051–053, AF-028, VR-025–026, VT-014, VT-038, VT-060 | Combine a known adverse finding with teardown failure. Inject short writes, failed flush or close, abrupt death and stale handoff substitution. Check precedence, retained findings, separate inner and outer outcomes and absence of false completion. |
| DR-031, AF-009, AF-031–032 | Compare a release catalog to its published digest, then change both together to illustrate the trust limit. Check historical definitions, unchanged artifact bindings and repository authentication without a catalog. |

### Recommendations for the next discussion

Before subsystem integration, define the resource contracts for each bounded producer and consumer, including where aggregate bounds are checked and how outstanding work is counted on failure. Specify ownership transfer across operation boundaries, required teardown versus optional reclamation, and how a retry establishes continuity after losing an outer handoff. These details need owner review under the [implementation and release gates](design-requirements.md#implementation-and-release-gates).

Defer detailed layouts, streaming and supervision mechanisms, numeric resource defaults, hardware guidance pending measurements, catalog encoding and tooling, development dependencies, testing infrastructure and implementation sequencing. Existing limits, profiles and qualification obligations remain in force.

[Part IV](software-architecture-part-4.md) records the subsequent tooling and testing decisions and proposes an implementation sequence.
