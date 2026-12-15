# RCT-012 subprocess failures

[Runner](subprocess_failures.py) · [Offline auditor](audit_subprocess_failures.py) ·
[Ubuntu evidence](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-subprocess-failures.json)

## Result and scope

Experimental execution passed on Ubuntu 24.04.5 LTS, Linux 7.0.0-1021-gcp
x86-64, Landlock ABI 8, Python 3.12.3 and the pinned Ubuntu Git 2.43.0.
The worker completed in 4.682 s. The independent watchdog also killed and
reaped a deliberately sleeping worker in 508 ms under a reduced 500 ms limit.
These are measured latencies. Scheduling and kernel waits preclude a hard
wall-clock claim.

This tests the reader slice of [RC-004–005, RC-007, RC-010 and
RCT-011–012/015](../../docs/runtime-capability-requirements.md), including
[DR-031, DR-038–040](../../docs/design-requirements.md) and
[VR-014-02, VR-022, VR-023-03/04 and VR-024](../../docs/verification-requirements.md).
It uses synthetic local bare repositories only. No production admission,
construction, signature or publication follows any outcome. A negative test
passes only when the expected failure is established. Unexpected failures
abort the run. Missing reports and partial files confer no evidence of success.
The JSON is experimental evidence separate from [AF-025](../../docs/artifact-formats.md).
A real stage must preserve mandatory failures and limitations in its own report.

## Reproduction

From this directory on the reference VM with the RCT-011 prerequisites
and a fresh output path, run

~~~sh
python3 -B subprocess_failures.py /tmp/rct012-new.json
python3 -B audit_subprocess_failures.py /tmp/rct012-new.json
python3 -B audit_subprocess_failures.py results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-subprocess-failures.json
~~~

Use a normal terminal with standard descriptors open. The audit targets the
recorded Python and Git identities, runner sources and local filesystem with
4096-byte fixture directories. Timings, temporary names, memory measurements
and signal races can vary. No installation, elevated privilege or host change
is needed on that VM. Do not substitute a real repository or bypass a failed
prerequisite.

The [RCT-011 boundary](README.md#defensive-execution-isolation) remains in
force. Before Git, six controls require an allowed inside read, denied outside
read, write and inert execute, and fatal SIGSYS for an endpoint-free socket
and fork. The same no-new-privileges, Landlock and seccomp restrictions
apply to Git and fixed forked Python emitters. Only the file and storage
emitters receive writable fixture directories. The separate blocked socket
control tests classification of a prevented attempt. There is no general
observation of denied attempts or proof of all syscall paths. Python emitters
inherit trusted worker memory and run fixed code without executing fixture
content. Git receives the recorded explicit environment, disabled hooks,
replacements and lazy fetching, no protocols, and read-only fixture access.
Executable hashing around each call leaves a check-to-use interval and does
not bind all loaded libraries.

## Live observations and interpretation

Per format, independently hash and compress two unreferenced blobs including
binary and newline bytes. Inspect actual loose paths, inflation, canonical
frames, IDs, types, lengths and multiplicities before access. Repeat with an
empty store. Compare **both** complete batch-check enumeration and ordered
batch readback requested from the inspected IDs against this independent
oracle. Recompute native IDs and demand exact bytes. All four inventory
pairs agreed, including empty stdin and stdout on empty inventory. These
fixtures establish no universal discovery guarantee. Require E = F = D = L
on each admitted input and empty disposition arrays. The earlier RCT-015
storage and omission controls remain necessary.

The [cat-file batch contract](https://git-scm.com/docs/git-cat-file/2.43.0)
provides per-request framing. This experiment accepts only lowercase
full-width hexadecimal IDs with one LF per request. In all 28 Git calls,
including version and build queries, status was zero with empty stderr.

* A known absent blob ID outside the census yielded the exact ID followed by
  a space and `missing\n` in both empty and populated stores. Only a valid,
  completely observed independent negative probe can count this as success.
* For each populated fixture, a real mixed response ended in the same negative
  frame after two valid bodies. The **injected** requirement that the absent
  ID also be retrieved failed reconciliation. The fixture's physical census
  never contained that ID. This is no observation of Git losing a stored object.
* Short, long, nonhex, blank, extra-field and opposite-format tokens failed
  local validation before the separate deliberate live probes. Git echoed
  each token followed by the same missing suffix, including the blank token.
  The invalid-request classification stands. This behavior is build-specific.
* A tree naming the absent blob established a missing required native target
  independently. An alternates file established unsupported storage. Neither
  fixture reached Git. A disagreement, timeout or ambiguous tool failure
  alone cannot establish repository damage.

## Synthetic handling

For each hash, 15 malformed replies exercise truncated header and body,
missing and extra delimiter, wrong ID and type, duplicate, omitted, reordered
and extra records, changed bytes at fixed length, partial missing frame,
wrong length, signed numeric text and 2^64. Exact expected headers avoid
allocating or converting an attacker-selected size. All 30 failed protocol
validation. Two clean controls passed. These are tests of a fixed blob
grammar and the experimental handler. They make no claim about malformed
output produced by Git.

Status and observation completeness gate interpretation. Six execution
failures cover status 7 after complete output with a secondary diagnostic,
a failed apparent negative and premature signal termination in each format.
A successful exit with a warning or interleaved 64 KiB on each pipe remained
indeterminate in four cases. Both pipes were drained concurrently. The meter
controls alone expect arbitrary stderr. Four stalls covered partial output
and closed pipes with a live process. Ten resource failures include these
stalls, both stream overflows, aggregate file storage, file size, descriptors
and address space. The remaining synthetic results were 16 completed meter
or budget controls and one isolation violation. Errno 12, 24 and 27 are
resource evidence here only because fixed child operations and reduced
limits establish their context. Unknown OS errors, failed creation and
preflight errors abort without inferring a repository defect.

## Limits and coverage

The following reviews the predecessor subprocess controls and their measurement
points. MiB and KiB are binary units. Numeric values are experimental.

| Scope | Mechanism and observed failure boundary | Unobserved interval or residual risk |
|---|---|---|
| Early storage, nonconformance and tag runners | Fixed input, temporary stdin, selector reads capped at 16 KiB per output plus one detection byte, 10 s per command, reject excess or expiry | Setup, spawning and final blocking wait can escape the timer. No comparable aggregate containment |
| Reference runners | 300 s stage checks, 10 s commands, 512 KiB streams, Linux child limits and temporary checks as below. Representation and discovery use 6,000 calls and 16 MiB evidence accounting at retention or after return | Counter checks stop further work. Already produced data and intermediate allocations precede aggregate checks |
| Reference fixture inspection | State traversal bound 8, representation file checks 64 files of 8192 bytes, HEAD 512 and packed fixture 8192 bytes. Discovery samples up to 128 entries, depth check at 12 separators, 8192 bytes per file | Fixture-specific checks reject excess or mark incomplete. They do not bound filesystem activity between scans |
| RCT-005 and successors | 180 s stage for inventory, 360 s and 7,000 calls for RCT-010, 180 s and 256 Git calls for RCT-011 capture and RCT-015 lineage. Count before invocation, reject expiry at checkpoints | A deadline check cannot interrupt synchronous setup, parsing, teardown or blocked creation |
| Git stdin and pipes | 512 KiB input checked before temporary write. Each pipe read limited to remaining allowance plus one byte, excess aborts. Selector and exit share 10 s capped by remaining stage | Input already exists in memory. Kernel pipe buffering and producer writes precede detection. No guarantee of complete diagnostics on overflow |
| RCT-010/011 lineage command volume | 32 MiB aggregate input and both outputs, checked after invocation. RCT-012 also charges synthetic outputs | Up to one bounded command beyond remaining credit before rejection. Metadata, compression copies and supervisor memory separate |
| Linux child hard limits | RLIMIT_AS 512 MiB virtual space, RLIMIT_FSIZE 2 MiB per regular file, zero core limit in RCT-011. Kernel rejection or signal blocks use. Seccomp forbids creating descendants | Applies after child setup installs controls. No total process-tree RSS, CPU or disk quota. File reads separately check 2 MiB plus one detection byte in inventory. Capture inflation is bounded at 512 KiB |
| Temporary tree | 512 entries and 8 MiB apparent sizes including directories, checked by traversal at snapshots and after commands. Excess aborts | Sampling misses transient, deleted-open and anonymous stdin space, filesystem overhead and writes between checks. Intermediate report and final output are separate |
| Cleanup | Later Git runner signals its own process group and waits up to 2 s on failure. Preflight polls at 10 s per child | Popen context exit, preflight post-kill wait, recursive removal and filesystem calls can still block. Earlier runners also used blocking waits |
| Evidence | RCT-015 and this report use a 32 MiB serialized cap. RCT-012 checks both intermediate and final JSON before exclusive write | Allocation precedes checking. Final write, parent serialization and outer temporary cleanup lie outside the worker timer |

### Reduced boundaries and reclamation

* Test 4095, 4096 and 4097 bytes for pre-write input, stdout, stderr,
  per-file size, two-file apparent storage and serialized retention. Input
  and retention reject before the selected sink. The raw control input is
  separately retained for audit. Storage is post-exit detection. The file
  stopped at 4096 with EFBIG on continuation. Both stream overflows retained
  the detection byte and requested SIGKILL. Both wait statuses were zero.
  The resource failure remains primary even when the process already exited.
* Three successful outputs of 4095, 1 and 1 bytes crossed the aggregate
  limit. A separate two-command gate ran the first two and refused the
  third. RLIMIT_NOFILE 12 allowed 11 and 12 occupied slots including the
  three standard descriptors and rejected the thirteenth with EMFILE.
  Seccomp's zero-child policy is exercised by the fork probe. No user-wide
  process limit was modified.
* Under a reduced 64 MiB virtual limit a 1 MiB mapping succeeded and a
  65 MiB request failed with ENOMEM. Only the first byte of the successful
  mapping was touched. Existing mappings prevent a portable exact allocation
  boundary. No attempt was made to exhaust physical RAM.
* Injected clock values 4095, 4096 and 4097 test individual, stage and
  cleanup decisions with expiry at equality. Real monotonic checks are
  separate. A deliberately delayed aggregate stage measured 53.45 ms
  against 10 ms. Delayed removal after the SHA-1 status-7 failure measured
  12.41 ms against 10 ms, preserving the secondary cleanup failure despite
  eventual removal. These short overruns are detection controls.
* Synthetic timers start before fork. Both pipes and nonblocking wait are
  supervised through exit. Four timeouts were observed at 500.35–501.39 ms
  and reaped in under 3 ms following the stop decision. The 2 s reap and
  removal budget is checked separately. Each trial checks the directory is
  gone and compares descriptor numbers before and after, including the
  transient proc listing descriptor. This cannot identify reuse of a number.
  Worker tree removal took 7.98 ms. All 69 children returned wait records.
* An independent parent polls a separate worker session under 180 s,
  including preflight, setup, creation, execution, worker cleanup and
  intermediate serialization. It signals the group on timeout and bounds
  its own reap polling by another 2 s. Git starts its own session and gets
  a parent-death signal with a parent identity check in child setup.
  The reduced watchdog test exercised a sleeper only. The parent fork,
  pre-signal setup interval, uninterruptible I/O, scheduler delay and
  orphaned temporary data after forced termination remain gaps. A watchdog
  failure blocks publication of a successful run. No guarantee of cleanup
  after crashes follows.

## Evidence and audit limits

The 227,144-byte subprocess-failures-v1 report retains 107 distinct
SHA-512 keyed base64 zlib streams, 299,169 command-stream bytes and
105 child creations including six prerequisite probes and two watchdog
children. The highest recorded temporary sample was 148,534 bytes.
Linux peak RSS observations in KiB were 30,692 for the parent before final
encoding, 26,616 for the worker before removal and encoding, and 24,644
for its largest waited child. They cannot be summed to derive concurrent
peak usage. No hard supervisor memory or CPU bound was measured.

Commands are in Git invocation order with effective environments, elapsed
nanoseconds, decoded exit codes, stdin, stdout and stderr references,
snapshot pairs and temporary samples. Fixtures distinguish inspection from
expected outcomes. Faults are in emitter order with raw wait words, EOF
flags, stop reasons, kill requests, times, file samples, descriptor listings,
expected and actual classifications. The runner interleaves each format's
live series with its synthetic series, then runs common budgets. Gates
describe smaller independent decisions. A missing EOF during forced stop
denotes incomplete coverage. No such record establishes absence.

The auditor imports no experimental decoder. It rebuilds the fixed native
frames, loose files, directory and byte counts, expected commands and exact
reply bytes. It validates stream termination, digests, references, module
hashes, probes, timing inequalities, wait states and failure precedence.
It rejected 23 mutations including missing commands, wrong order, false
success, changed status, omitted physical membership, stream substitution,
incorrect measurements, lost cleanup failure and inconsistent termination.
It checks internal consistency against this fixture specification. It cannot
attest that the run happened, authenticate timing, recover unobserved effects,
or prove historical cleanup. Audit requires the corresponding runner sources.

## Implications for qualification

No normative conflict was found. DR-038 and RC-005 require more than this
experiment establishes. Keep invalid input checks, simultaneous draining,
strict expected frames, independent full census reconciliation, separate
diagnostic and cleanup results, and fail-closed deadlines. Reserve cumulative
credit before writes and reads, including evidence and cleanup headroom.
Share a bounded transport across commands with separate protocol validators.
A known expected frame avoids a general numeric parser for these lookups.
Keep both ordinary interfaces required by RC-007 and RC-010.

Before qualification, cover real failure paths of every selected interface,
including failed spawn, setup stalls, diagnostic loss, failed removal and
crash recovery of disposable state. Qualify effective executable binding,
resource accounting for the supervisor, worst-case expansion, CPU, filesystem
and cleanup bounds, and all remaining VR-022/023 obligations. Fixed fixtures
and post-return checks alone cannot qualify general workloads.

A supervised worker with explicit reservations and existing Linux limits
may suffice for bounded single-child stages if those properties can be
established. A delegated cgroup could provide aggregate memory, CPU and
process controls at the cost of delegation, lifecycle management and
qualification. A dedicated quota-backed workspace could bound transient
storage but adds provisioning and filesystem semantics to qualify. Neither
solves uninterruptible waits. Neither is assumed mandatory or introduced
here. No new production dependency is proposed.

## Corrective review after publication

This offline review supersedes the original auditor count above. The
published JSON and all five digest-bound runner modules remain unchanged.
The historical runner's classify function can accept a missing known member
when required is false. The original live negative controls used independently
absent IDs, so they did not exercise that defect. Use the separate
[corrected classifier](subprocess_responses.py) and
[record-level tests](test_subprocess_responses.py) for the revised rule.
No new subprocess observations or production capability are claimed.

### Time containment

All recorded durations must be positive integer nanoseconds. For each
synthetic trial let T = elapsed + reap + cleanup. Spawn is a prefix of
elapsed. The reap measurement begins at the end of elapsed, and directory
cleanup starts after reap and inspection. Time between these intervals
is unmeasured. The delayed cleanup observation aliases the SHA-1 nonzero
trial's cleanup exactly and includes its 12 ms sleep. Count it once.
The separate watchdog sleeper precedes the worker watch and contributes
nothing to its duration. Injected clock values are decision inputs only.

* The substage covers three sequential trials and then a 12 ms sleep.
  Its duration S must satisfy S ≥ T(sum0) + T(sum1) + T(sum2) + 12,000,000.
  The recorded trials total 25,160,425 ns. The minimum is 37,160,425 ns
  and the measurement was 53,450,638 ns.
* The worker watch W covers sequential Git envelopes, synthetic trials
  outside the substage, S itself and final worker cleanup. W must be at
  least their sum. Replacing the nested trial subtotal in the old flat
  bound gives 3,789,887,528 − 25,160,425 + 53,450,638 = 3,818,177,741 ns.
  The measurement was 4,682,149,103 ns.

The revised auditor accepted both exact minima in separate temporary
records. It rejected each minimum minus one nanosecond and the reported
12,000,000 and 3,789,887,529 ns substitutions. Four further mutations
cover spawn containment, reap plus cleanup at the exclusive deadline,
inconsistent duplicate cleanup measurements and fractional nanoseconds.
All 31 mutations were rejected. These inequalities establish internal
consistency only. They cannot authenticate a clock, reconstruct gaps or
distinguish all coordinated changes to durations.

### Response controls

Run the original offline audit command above and then run
`python3 -B test_subprocess_responses.py -v` from this directory.

All 27 checks per format passed. A missing independently present ID or
a missing required result causes disagreement even alongside a valid
negative. Only a complete independent census can support a negative for
an absent ID. An empty census is distinct from unavailable evidence.
Validate the whole reply before accepting a negative or disagreement.
Malformed frames fail protocol checks. Failed execution takes precedence
over apparent output, and missing observations or unexpected diagnostics
preclude a conclusive lookup. No lookup alone establishes a dangling
native target. That conclusion still requires independent physical and
structural evidence. The corrected model assumes validated blob inputs
and separate isolation, resource and cleanup gates.
