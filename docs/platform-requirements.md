# Initial execution platform and dependency policy

## Approved boundary

The initial qualification target is **Linux on x86-64**. Physical hosts
and virtual machines face the same applicable qualification, runtime and
per-operation gates. Native macOS and Windows execution and Linux ARM64
qualification are deferred. Earlier Apple observations remain useful
interoperability evidence. No additional CPU instruction extension,
hardware-backed confidential computing, hypervisor or container runtime
is required by this decision.

Trust the operating system and execution host, including the applicable
virtualization and storage boundary, to enforce the declared controls.
Treat repositories and all source-controlled metadata as hostile data.
Host compromise and a malicious hypervisor are outside this initial
model. Host trust does not waive dependency identity, isolation,
independent verification or hostile-input checks.

Repository origin is independent of execution platform. Establish a
supported, accurate capture before relying on a repository from any
platform. Keep the source quiescent from ingestion through establishment of the DR-051 signed assertion or termination of the attempt. Never lock or modify it to obtain quiescence. Require independent original layout and files-backend evidence under DR-049. A controlled Git view needs a per-operation fidelity check even on the same host. Isolate
destination construction under exclusive control, including staging,
failure cleanup and preflight. Prevent direct and indirect aliasing.
A matching digest cannot establish continuing quiescence.

Prefer ordinary unprivileged operation and engineer for network-independent
operation with locally provisioned dependencies, evidence and trust
material. The prohibitions on implicit retrieval, remote access in probes
and source-provided execution remain binding. Failure to establish a
mandatory capability blocks the affected stage. No fallback to weaker
isolation is authorized.

This decision supplements the [design](design-requirements.md),
[capability gates](runtime-capability-requirements.md), [codecs](git-object-codecs.md)
and [verification criteria](verification-requirements.md). The inventories
and proposals below describe engineering work and grant no qualification.

## Reference installation and observed configuration

For reproduction use the existing Ubuntu development VM, its system
Python, installed Git, loader and libraries, libseccomp and private local
temporary storage. Run the [RCT-011 recipe](../experiments/git-experiments/#defensive-execution-isolation)
without elevation. These are facts from the [committed isolation report](../experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-execution-isolation.json)
at fed143a.

| Observation | Recorded value |
| --- | --- |
| Distribution, architecture, kernel release | Ubuntu 24.04.5 LTS, x86_64, 7.0.0-1021-gcp |
| Python | 3.12.3, GCC 13.3.0 build |
| Git | /usr/bin/git 2.43.0, x86_64, 8-byte long and size_t, shell path /bin/sh, no build commit reported |
| Executable SHA-512 | `85c02d849dca27bef5e3afc80477c85616b33860330778c0b00a16358dec3dbc1469817d7227734c700e7d8ea5363ba71976fea64b1be8a2286899e025c5c7e6` |
| Child controls | Landlock ABI 8 observed, ABI 5 floor in this adapter for handled rights through device ioctl, libseccomp.so.2 binding, no_new_privs, resource limits |
| Runtime read grants | /lib64/ld-linux-x86-64.so.2, libc.so.6, libz.so.1 and libpcre2-8.so.0 under /lib/x86_64-linux-gnu, /etc/ld.so.cache, /dev/null, /dev/urandom |

Read grants describe permitted paths. The archive does not identify
every mapped library by digest, establish the exact libseccomp package
version or demonstrate that every path is necessary. The shell path is
build metadata and conveys no permission to run a shell. None of the
observed package or kernel releases determines a supported minimum.

An installation recipe identifies how to reproduce an environment.
A qualified profile binds specific implementations and dependencies,
documented contracts, effective controls, storage semantics, tested
limits, positive and negative probes and failure dispositions. Recheck
the actual executable and relevant environment at each applicable stage
under RC-001–005. Changed bindings invalidate previous measurements.
Neither a VM, container, distribution name nor kernel version establishes
effective controls. The reference run rejected application admission.

## Preliminary dependency inventory

### 1. Proposed direct runtime dependencies

| Dependency | Purpose, capability and stages | Existing alternative, design status and removal | Outstanding qualification |
| --- | --- | --- | --- |
| Python with standard library | All stages. Byte parsing, native hashing and framing, bounded file and subprocess I/O, orchestration and evidence. | DR-001 specifies Python. Prefer hashlib, zlib, struct, json, os, resource and selectors where adequate. No extra Python package proposed. Git cannot provide independent checks of its own output. | Bind interpreter and modules, byte and path fidelity, hash provider and policy, canonical encoding, memory and cleanup bounds, error paths and verifier independence. |
| Git plumbing | Planning, validation, construction, independent transformation verification and any stage using repository access. Both AF-031 authentication objectives require actual Git access. Format checks, physical object access, literal storage and qualified ref operations. | DR-002, DR-024, OC-001, OC-017 and RC-007–008 require plumbing. Python can independently inspect bytes but cannot replace these obligations. Some supplementary commands can be omitted. | Bind executable, loader, libraries and configuration to actual use. Qualify exact commands, formats, backend, operation limits, physical completeness, side effects and readbacks including OC-018. |
| libseccomp via standard-library ctypes, candidate Linux adapter | Install child syscall policy before external tools in each invoking stage. | The assurance property is required by DR-005 and RC-004. This library is an experimental implementation choice. Python has no equivalent high-level standard API. A separately reviewed kernel interface could replace it only with equivalent architecture handling and tested enforcement. | Bind actual library and ABI, syscall and compatibility coverage, failure handling and interaction with existing filters. Qualify observation separately. Handwritten filters would add review costs. |

### 2. Transitive runtime dependencies

Account for the dynamic loader, C runtime, Git compression and regex
libraries, Python extension modules and their compression, hash and
cryptographic providers, and applicable crypto-tool dependencies. Resolve
the actual closure on each installation. Keep identities, executable
permissions, trust inputs and change detection bound to the qualified
profile. A stable path or a digest of the main binary alone cannot do
this. A library already used transitively needs a separate interface
review if called directly.

### 3. Kernel and filesystem capabilities

Require enforceable read and write separation, process and executable
control, network and descriptor confinement, independent observation of
prohibited attempts and evidence loss, DR-038 safety bounds and RC-005
supervision of termination and cleanup. Qualify the actual controls relied
upon, including fail-closed handling of lost control. The reference adapter uses Linux
[Landlock](https://docs.kernel.org/userspace-api/landlock.html),
[seccomp](https://docs.kernel.org/userspace-api/seccomp_filter.html),
process groups, wait status and rlimits. Its x86-64 syscall numbers and
rights masks belong to this adapter. Probe the actual ABI and effective
policy. Equivalent implementations require separate qualification.
Incomplete observation, startup and teardown deadlines and any
required aggregate bounds remain open. Do not require a particular tracing
utility or permission to create namespaces on the strength of this VM.

Verify literal path bytes, case and Unicode distinctions, safe traversal,
link and mount alias handling, file types, lock and rename semantics,
exclusive creation, error handling, delivery and
cleanup semantics on the actual storage. Capacity estimates are optional. Preflight the complete intended namespace there under OC-017 and RC-006 with the qualified writer, including absent targets and initialized HEAD. Exclusive sequential creation still requires exact physical readback. VM shared
folders may translate names, merge case variants, project links, cache
writes or expose host-side changes. Prefer private guest storage. Reject
unestablished semantics even on a local disk.

Establish DR-050 on the actual filesystem before capturing sensitive evidence.
Use owner-only directories created with mode 0700 or stricter and exclusively
create each evidence file with mode 0600 or stricter. Enforce a creation mask
of 0077 or more restrictive, without any wider initial access window. Check
ownership, ancestors, effective permissions, inherited and access
[ACLs](https://man7.org/linux/man-pages/man5/acl.5.html), mount behavior and
stable file identity. Neither a mask nor a later permission change suffices.
Apply this also to temporary directories, spills, logs, crash outputs,
partial files and final handoff. Prevent unintended descriptor inheritance
from creation, allow only the exact descriptors required by each controlled
child and protect pipes, memory and other non-file channels equivalently.
Reject unproved or lost protection, including insecure fallback output.
No new platform or dependency is required.

The host may schedule, deny allocations, impose quotas or terminate work.
Require no exclusive host, dedicated filesystem, delegated cgroup, reserved
memory or guaranteed cleanup after arbitrary host failure. Exclusive
destination control, source quiescence, stable checked inputs and isolation
remain mandatory. Neither a VM nor free-space sampling establishes these.
Protect incomplete artifacts from reuse and require a trustworthy AF-028
completion channel. Assume correctly functioning hardware and operating-system services. Assurance ends at successful generation, independent public checking and protected delivery of the DR-051 evidence. Check actual output, including reported write, flush, close, resource and transport failures. No power-loss recovery, hardware or OS failure tolerance, transactional durability, forced storage synchronization or post-delivery preservation guarantee is required. A missing or inconsistent handoff confers no success.

Transfer a quiescent source with byte-preserving names, contents and
relevant relationships. Independently compare physical inventories,
format, HEAD, loose and packed refs, objects including unreachable ones
and any local storage dependencies before relying on the transfer.
Never follow a redirected store during untrusted discovery. A normal
[clone](https://git-scm.com/docs/git-clone/2.43.0) can select advertised
history, rewrite ref layout and omit unreachable data. Local cloning can
share inodes or borrow objects. Even disabling hard links cannot attest
to complete original metadata. An object-only capture serves one reader
and cannot replace the authoritative source snapshot and resolution
inventory or the AF-026 physical inventory of DR-019. Preserve pack
and required index presence, exact bytes, duplicate occurrences and all
OC-023 evidence across guest transfer. A transfer of originals must preserve
excluded bytes for inspection. Independently construct the operational view
only after inspection, preserving every authoritative file and preventing
access to all excluded files under RC-010. Establish discovery relative to the original storage under the
bound access profile. A transfer that reindexes or normalizes the source
cannot stand in for that evidence. Apply DR-039–040 on physical and
virtualized Linux x86-64 alike. Repository recovery is outside the initial release. Reject storage
that ordinary qualified physical inspection cannot establish in full.
Require the per-repository equality of DR-039 independently on either
host type. Reject any failure of ordinary enumeration or exact full-ID
retrieval to cover the complete logical inventory.
Do not add dependencies, rebuild indexes or repair a transferred copy
to obtain admission.

### 4. Stage-specific direct cryptographic dependencies

| Provider | Applicable operations | Qualification requirements |
| --- | --- | --- |
| OpenSSH `ssh-keygen` | SSHSIG for all new signing and checking roles, plus applicable historical SSH verification | Public-only verification. Isolate signing keys and separate ATTEST from public evaluation. Qualify message prehash and underlying ECDSA separately under RCT-013. |
| GnuPG `gpg` | Historical OpenPGP verification only | Qualify isolated public key sets, detached message semantics and status interpretation under RCT-014. |
| GnuPG `gpgsm` | Historical X.509/CMS verification only | Qualify detached CMS, certificate stores, chain and revocation evidence and disabled retrieval under RCT-016. |

These are the initial external open-source Linux provider families under DR-044. Require a provider only at a stage performing its operation, including applicable probes. Qualify the actual transitive closure including any helpers, IPC, configuration and stores. Disable implicit agent use, discovery and network services. Reject an interface requiring unauthorized effects. Repository configuration, user defaults and inherited sockets cannot select providers or modify anchors or authority. No separate signature primitive implementation is required. DR-047 permits only the qualified OpenSSH generation path initially. Neither GnuPG interface may serve as a signing fallback. Keep Git serialization and artifact canonicalization outside provider adapters.

Qualify the [OC-024 branches](git-object-codecs.md#closed-signature-grammar) independently. Provision only the applicable RC-009 provider closure, including DSA when required. A qualified unavailable historical operation has no universal installation requirement. No Node.js, embedded OpenSSL, general ASN.1 implementation, obsolete provider suite or experimental composite build is a production prerequisite. A qualified schema-specific decoder may enforce the CMS subset.

Document separate checked bounds for physical lines and folds, unfolded bytes, decoded packets and envelopes, certificates and other public material, native frames, nested lengths and depth, occurrence counts, temporary storage and each provider channel. Include aggregate work and output expansion. Check arithmetic before allocation, slicing or conversion. Stream or spool safely under DR-050. Require exact end conditions even at the limit. Never truncate into success. Size profiles must consider the demonstrated 16,802-byte armor and potentially larger composites. Neither classical sizes nor experiment budgets fix production maxima. Apply DR-038 and AF-028 without extending DR-051.

For OC-025 bound complete reads and rescans, UTF-8 state, qualifier lookbehind and boundary lookahead, original-coordinate arithmetic, expansion, candidate fanout, graph supports and SCC work, protected storage and safe presentation. For DR-011 retain or recover up to ten original bytes on each side within the region. Defer proposal completion until both windows are established, even across reads. Chunking must preserve results, including split UTF-8, BOM, LFS, provenance, qualifier, line and overlong runs. Do not release provisional matches before final eligibility. Do not treat a cutoff as EOF, negative evidence or a smaller domain. Report resource and I/O failures under DR-038 and VR-025. Display limits alone may truncate marked presentation, never authenticated data or mandatory work. No LFS client, checkout, external classifier, filter or network service is required or invoked.

### 5. Development and experimental dependencies

The Python fixture programs, pinned Ubuntu installation, fixed paths,
build digests and numeric experiment budgets support repeatability.
The follow-up generates v2 packs and indexes with the standard library.
Earlier pack-objects and verify-pack calls served fixture construction
and cross-checks. No new utility, package, privileged service or container
runtime is needed. Earlier strace and namespace availability checks
conferred no assurance.

### 6. Optional future dependencies

Other signing providers, hardware key custody, confidential computing,
specialized storage adapters, stronger observation or sandbox facilities
and other architecture adapters need their own review if selected.
Optional implementations do not make their required assurance properties
optional. No installation or production dependency resolver is specified.
