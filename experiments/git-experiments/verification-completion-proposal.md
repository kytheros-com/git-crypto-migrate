# VT-038 verification completion investigation

**Proposed only.** This is a bounded qualification design for
[VR-025](../../docs/verification-requirements.md#positive-completion) and
[AF-028](../../docs/artifact-formats.md#independent-verification-report).
It is separate from the historical [RCT-012 measurements](subprocess-failures.md#corrective-review-after-publication).
It tests failure propagation and the consumer boundary. Simulated records
cannot establish live cryptographic, storage or OS capability.

## Independent oracle and limits

Use disposable synthetic inputs under the qualified Linux x86-64 isolation
profile. No network, production credentials, source writes or host exhaustion.
Start with a deterministic record-level model. Use at most 16 logical objects,
four refs, two policy variants and 64 KiB per input or injected output.
Use one fault per run except the stated paired cases. Budget at most 128 runs,
one worker at a time, 2 seconds per worker plus 1 second supervised teardown,
180 seconds overall, 8 MiB temporary data and 16 MiB retained evidence.
Apply stricter existing controls where applicable. Inject allocation, I/O,
quota and clock errors locally. Simulate abrupt termination by suppressing
further events and final status. Do not crash the host or consume real disk
capacity to provoke failures. Stop on loss of containment, evidence or budget
and report unexecuted coverage when possible.

Prepare by hand, before injection, a tiny graph with ordered repeated edges,
two distinct blobs, an unreachable abbreviation competitor, exact bytes,
expected closure, approved policy decisions and a second empty graph with
unborn HEAD. Independently tabulate every mandatory T ID, applicability,
instance keys, expected result, necessary evidence and allowable claims from
the specification. Include a variant with a mandatory policy extension.
Independently fix the exact expected bindings, request identity and preexisting
report bytes. Do not generate expected records from verifier decoders,
registries, serializers, result lists or the migration program.

A separate observer controls the request, fault schedule and destination
channel. Save bounded raw before/after output, actual bytes delivered,
collection identities, ordered injected events, worker status or its loss,
and the consuming caller's decision. Independently reconstruct the expected
decision from the fixed oracle and events. Fail on any usable VERIFIED
signal without a true proposition, full coverage, successful prerequisites
and a matching completed handoff, even transiently or through another
interface. Check each expected non-success class too. Loss of observer
evidence invalidates the test. A system that always rejects fails the
positive controls.

## Ordered matrix

Use SHA-1 to SHA-256 for the main set. Repeat the valid, missing-member and
stale-output controls for both same-format profiles. Select one representative
per listed variant, without a Cartesian product. At each priority include a
clean rerun. Substitute simulated stop immediately before and after each of
the eleven boundaries below. Once handoff really completed, a later
independent failure cannot revoke that completed observation.

| Priority and boundary | Fault or control | Independent expectation |
| --- | --- | --- |
| 1. Repeated invocation | Valid first report, then fail before opening reused location, leave old bytes, substitute a concurrent report, or change objective, policy or HEAD | No previous success for the second attempt, even with identical bytes. A fresh valid retry can pass |
| 1. Handoff | Lost final signal, success exit with failing report, failing exit with positive bytes, wrong request or missing collection | No consumable conclusion from conflicting or absent completion. An independently requested optional attestation failure after completion affects only attribution |
| 1. Serialization | Short write, space error on flush or close, truncation after the conclusion field, exception after all PASS | No positive release. Require separately delivered OPERATIONAL_ERROR if possible |
| 1. Evidence finalization | Fail last diagnostic, collection count, digest, mandatory capability output or required teardown | No success. Optional omitted diagnostics only within authorized disclosed coverage |
| 1. Aggregation | Delete, duplicate, corrupt or add a result, inject an unknown rule, interrupt after last PASS, drop an earlier FAIL during error handling | Detect invalid result set or operational error. Preserve known failures when deliverable |
| 2. Policy loading | Truncated registry, failed policy read, digest mismatch, fallback to weaker policy | Block before relying on reduced obligations |
| 2. Applicability | Unresolved historical completeness, unjustified inapplicability, empty scope, missing unconditional approval | Indeterminate for evidence gaps, reject waiver. Valid empty input still checks all unconditional criteria |
| 2. Evaluation | Valid signed but incorrect edge, absent historical evidence, exhausted evaluator, proven failure followed by allocation failure | Respectively NOT_VERIFIED, INDETERMINATE, OPERATIONAL_ERROR and OPERATIONAL_ERROR with the failure retained when reportable |
| 3. Inventory | Fail initial read or final iterator step, jointly omit the unreachable member from Git results | No false empty domain or equality. Check independent physical membership |
| 3. Retrieval and decoding | Known member reported missing in a mixed batch, failed negative response, truncated body, overflow or expansion stop | No accepted absence or partial decode. Preserve protocol, execution and resource distinctions |
| 3. Native graph | Drop last repeated edge, stop closure early, exhaust depth or candidate budget | Proven correspondence failure differs from incomplete traversal. Neither passes |

Include successful exact, empty and historical comparisons, a moved tip
that defeats exact comparison while historical comparison still succeeds,
and recorded-only historical evidence with and without required independent
census proof. Pair resource errors at the final report boundary with a
previous successful report. Check the last allowed unit and the first
refused unit for deterministic budgets. For nested timing observations
derive containment from event order and sum only disjoint intervals.
Preserve a separate limit for the observer. No extrapolation from sample
timings to host availability is justified.
