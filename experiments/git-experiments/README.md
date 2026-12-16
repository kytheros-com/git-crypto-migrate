[Corrected acceleration controls and cruft packs](cruft.md) · [Ubuntu v2 evidence](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-acceleration-v2.json)

[Acceleration metadata and local configuration after Amendment 3](acceleration.md) · [Ubuntu evidence](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-acceleration.json)

[Verification completion proposal (VT-038)](verification-completion-proposal.md)

[Subprocess failures (RCT-012)](subprocess-failures.md) · [Ubuntu results](results/#subprocess-failures-v1)

[Physical inventory (RCT-015)](#physical-inventory) · [Ubuntu results](results/#physical-inventory-experiment-v1)

[Isolated object capture (RCT-011 follow-up)](#isolated-object-capture) · [Results](results/#execution-capture-v1) · [Platform](../../docs/platform-requirements.md)

[Defensive execution isolation (RCT-011)](#defensive-execution-isolation) · [Results](results/#execution-isolation-v1)

[Physical object read isolation (RCT-010)](#physical-object-read-isolation)

[Complete physical reference discovery (RCT-009)](#complete-physical-reference-discovery)

[HEAD and exact reference representations (RCT-007)](#head-and-exact-reference-representations)

[Direct and symbolic reference state (RCT-006)](#direct-and-symbolic-reference-state)

[Complete object inventory (RCT-005)](#complete-object-inventory)

[Annotated-tag dereferencing supplement](#annotated-tag-dereferencing)

[Historical object representations (RCT-004)](#historical-object-representations) · [Results](results/)

# Native object storage and retrieval

Run from the project root with Python 3.9+ on Linux or macOS and a trusted
Git executable. No installation or source repository is needed.

```sh
python3 experiments/git-experiments/object_storage.py --help
python3 experiments/git-experiments/object_storage.py --output experiments/git-experiments/results/macbook-run01.json
```

Optionally append `--git /absolute/path/to/git`. Choose a fresh filename in
an existing directory. Exit 0 means all required observations passed, 1
means failure or unavailable required evidence, and 2 indicates CLI or
output-file error. Inspect stderr and the [JSON report](results/) for details.
Build details are optional. A failure stops dependent checks for that format.
Both formats are attempted independently when Git is available.

## Scope and contracts

At baseline `e40b30b17b670bcabcbda32fd88a7b6efe88a5394bebd4d2bca05c0b72666a28`,
see [RC-001–005 and RC-007](../../docs/runtime-capability-requirements.md),
[OC-001, OC-004–008 and OCV-001](../../docs/git-object-codecs.md),
[DR-002 and DR-028](../../docs/design-requirements.md) and
[VR-023](../../docs/verification-requirements.md).

The reference manuals are the upstream Git **v2.43.0** sources and the
development VM's installed Git 2.43.0 manual pages. Review the corresponding
manuals for each additional build before drawing compatibility conclusions.
The program does not select commands by version or fall back to alternatives.

- RCT-001 uses [git-init](https://github.com/git/git/blob/v2.43.0/Documentation/git-init.txt)
  for bare initialization, template selection and explicit object format.
  Command-local `-c init.defaultBranch=main` avoids default-branch hints.
  Check the C-locale success line, absence of hooks and info directories,
  [git-rev-parse](https://github.com/git/git/blob/v2.43.0/Documentation/git-rev-parse.txt)
  storage format (default for `--show-object-format`) and bare flag.
  Require empty stdout from `cat-file --batch-all-objects --batch-check`.
  This samples only the initial empty state.
- RCT-002 uses [git-hash-object](https://github.com/git/git/blob/v2.43.0/Documentation/git-hash-object.txt)
  with `-w --stdin --literally -t TYPE`. Standard input without a path
  implies no filters. Literal mode permits unvalidated data. Only the fixed
  canonical fixtures below are supplied. Check the full lowercase ID plus
  exactly one LF, then immediately read the object back with a one-ID batch.
- RCT-003 uses [git-cat-file](https://github.com/git/git/blob/v2.43.0/Documentation/git-cat-file.txt)
  (BATCH OUTPUT) for default records and missing responses. Send full IDs
  with LF. Compare the complete output and independently parse each record
  using the declared byte count. Require exact identity, type, canonical
  decimal size, contents, separate LF and final exhaustion.

The manuals do not fully specify empty-string template suppression, the
initialization message, exact hash and format line terminators or missing
batch process status. These checks record local behavior. The hash-object
synopsis also shows file operands even though the stdin option describes
reading in place of a file. We exercise stdin alone. A difference warrants
review even when the documented contract may still hold.

## Independent fixtures

Before writing, hash ASCII type, space, decimal byte count, NUL and payload
with hashlib for the requested format. Require 40 or 64 lowercase hex digits,
distinct IDs and both published OCV-001 answers. Use these calculated IDs
throughout, including in every request.

1. In order, blobs contain empty bytes, hex `00ff0d0a`, bytes 0 through 255
   ascending, ASCII `hello` and ASCII `hello` plus LF.
2. The tree contains ASCII `100644 binary.dat`, NUL and the binary blob's
   complete raw ID (20 or 32 bytes).
3. The root commit and annotated tag use the following ASCII templates.
   Replace angle-bracketed ID placeholders with full lowercase hex. Keep
   the identity addresses literal. Every line ends in LF, including the last.

```text
tree <tree-id>
author Experiment Author <author@example.invalid> 1700000000 +0000
committer Experiment Committer <committer@example.invalid> 1700000000 +0000

Experimental root commit
```

```text
object <commit-id>
type commit
tag experimental-tag
tagger Experiment Tagger <tagger@example.invalid> 1700000000 +0000

Experimental annotated tag
```

Request all eight in construction order, then in reverse followed by another
all-byte blob. Expect 1100 and 1407 bytes for SHA-1, 1352 and 1683 for SHA-256.
The missing ID is all digit ones, checked against every fixture. Expect only
the ID, space, `missing` and LF. Repeat between empty and binary blobs.
Accept any normal exit for these two batches with exact bytes and no stderr.
All other Git operations expect status zero and empty stderr.

Synthetic parser tests mutate the binary response to check information line,
ID, type, invalid and excessive size, truncation, delimiter, trailing data
and changed payload. Each must raise a parsing error. Git never receives these
mutations.

## Isolation and limits

Resolve Git once via the operator's path or PATH. No parent environment
variables are copied to Git. Use only the following settings.

- HOME and TMPDIR point at a private temporary root. GIT_CEILING_DIRECTORIES
  limits upward discovery. Metadata runs in its own child directory.
  Each repository uses another new child as cwd and GIT_DIR set to dot.
- LC_ALL=C fixes message locale. GIT_CONFIG_NOSYSTEM=1 and GIT_CONFIG_GLOBAL
  set to the null device exclude system and global settings.
  GIT_ATTR_NOSYSTEM=1 excludes system attributes.
- GIT_NO_REPLACE_OBJECTS=1 disables replacement. GIT_TERMINAL_PROMPT=0 and
  empty GIT_ALLOW_PROTOCOL suppress prompts and transport. No inherited
  configuration injections, alternates, namespaces, agent sockets, signing
  settings or credential helpers are passed. Use explicit `--template=`.
  No external hooks, signing, named ref operations or remote commands are needed.

Each direct process uses shell-free argv, binary temporary stdin, a 10-second
deadline for output and exit, and selector reads capped at 16,384 bytes per
stream plus one overflow detection byte. Information lines are read up to
128 bytes. Check size against the fixture before reading payload bytes.
Kill a still-running direct child on errors and clean up temporary state on
ordinary exit. Process creation, reaping, descendants, filesystem use and
system resources have no hard sandbox bounds. This assumes a trusted local
installation and OS. Endpoint SHA-512 checks cannot detect every replacement,
launcher target or dynamic dependency change.

No OS sandbox, implementation qualification, stage gate or migration result
is established. No RCT-005 inventory qualification, RCT-010–012 isolation
or fault qualification, historical irregularities, shallow history, packed
or delta forms, grafts, replacement refs, ref discovery or signatures are
tested. SHA-1 is used solely for interoperability.

## Historical object representations

[object_nonconformance.py](object_nonconformance.py) is a standalone RCT-004
exploration under [RC-001–007](../../docs/runtime-capability-requirements.md).
The [frozen codec rules](../../docs/git-object-codecs.md) govern each
disposition. No experiment qualifies a spelling, changes admission or
establishes physical ref completeness under OC-018.

Run from the project root with the same prerequisites as above. For the
planned MacBook run use a new destination.

```sh
python3 experiments/git-experiments/object_nonconformance.py \
  --output experiments/git-experiments/results/macos-27.2.1-macbook-arm64-apple-git-2.50.1-nonconformance.json
```

Use `--git PATH` to select a trusted executable explicitly. Check the actual
version in the result. Exit 0 means the observations completed and controls
passed, 1 indicates failed execution or failed required comparisons, and 2
indicates CLI or output-file error. Existing files are refused. See the
[result conventions](results/#object-nonconformance-v1).

### Construction and controls

Each format starts with OCV-001. Each fixture gets a new temporary directory,
home and bare repository, the same environment and per-process limits as
above, and only its recursively required prerequisites. Quiet initialization
uses `init --quiet --bare --template= --object-format=FORMAT`. Check format,
bare state and empty inventory. All payloads and IDs originate in Python.
Use the same literal write and exact single-record batch comparison as above
for every prerequisite and fixture. No signature generation or external
inputs are involved.

X is ASCII X followed by LF, Y is ASCII Y alone. Neither raw X identifier
contains NUL, which keeps T12 unambiguous. E is the empty tree. P and Q
are distinct root commits on E with messages `P\n` and `Q\n`. I is a tag
named inner pointing to P with message `inner\n`. Commit identities are
`author Example <a@example.invalid> 1700000000 +0000` and
`committer Example <c@example.invalid> 1700000000 +0000`. Tags use
`tagger Example <t@example.invalid> 1700000000 +0000`. All headers end in
LF. A blank line precedes the fixture message `fixture\n`. Commit fixtures
default to a root on E. Tag fixtures default to outer targeting P.
The JSON gives every exact construction including damaged fields.

| IDs | Construction in ID order |
| --- | --- |
| K01–K05 | Ordered tree (100644 a X, 100755 z X), root, merge P Q, direct tag, nested tag targeting I |
| T01–T03 | 0100644 a X, 00040000 with single byte ff naming E (OCV-002), 100644 with ff naming X |
| T04–T07 | z X then a Y, duplicate a with X and Y, duplicate a with X under 100644 and 100755, OCV-003 exact 100755 z X then 100644 a Y then 120000 a X |
| T08–T11 | 000040000 to E, 100648 to X, 100664 to X, Gitlink 160000 to locally present P |
| T12–T14 | Omit name NUL, truncate X by one raw byte, use 100644 with tree E (OCV-004 covers T08–T13) |
| C01–C06 | P Q P, omit author, omit committer, omit both, repeat author, repeat committer |
| C07–C09 | Substitute `host!user` inside author angle brackets, replace author name with hex 4578ff, insert SP LF after author |
| O05 | Combined OCV-005 with P Q P and `author opaque\n \n` alone before separator |
| C10–C13 | Duplicate tree E, parent P after author, first 12 digits of E, split E after 12 digits using LF SP |
| C14–C18 | Append `unknown value`, `x_extra value`, or `x_extra` after identities, prepend orphan continuation, omit separator |
| A01–A03 | OCV-014 outer targeting I without tagger, repeated tagger, opaque tagger value ASCII opaque! plus ff with no timestamp |
| A04–A05 | Put type before object, declare P a blob |
| H01–H06 | Uppercase then mixed case for tree E, parent P and tag object P respectively (OCV-018 also covers C14–C16) |

Mixed case changes the first hex letter only. Assertions check changed bytes,
remaining lowercase letters and intended target. The unusual identities are
synthetic examples with no claim about historical prevalence.
T03 covers opaque bytes without presuming invalid UTF-8 is a defect.
OC-003 preservation candidates still require all applicable gates. T08–T14,
C10–C18 and A04–A05 block for the recorded reasons. All H cases remain
blocked pending documented and demonstrated OC-007/008 support.

### Structural views and supplementary checks

The following links pin Git v2.43.0 alongside the four storage manuals above.
Recheck the relevant contracts for other builds. OID always denotes the
full independently calculated lowercase **fixture** ID. The H mutations
occur inside stored objects, never in command-line identifiers.

- [git-ls-tree](https://github.com/git/git/blob/v2.43.0/Documentation/git-ls-tree.txt)
  `ls-tree -z OID` returns NUL-delimited records. Compare ordered names,
  multiplicities, IDs and types against known targets. Compare numeric mode
  rendered with six digits separately from raw spelling. A mode-derived type
  does not prove the actual target type.
- [git-rev-list](https://github.com/git/git/blob/v2.43.0/Documentation/git-rev-list.txt)
  `rev-list --parents --no-walk OID` compares the complete commit and
  parent list. [Parent rewriting](https://github.com/git/git/blob/v2.43.0/Documentation/rev-list-options.txt)
  can affect this view. K03 checks distinct parents, C01 and O05 check repeats.
  `rev-parse --verify OID^{tree}` exposes one tree and cannot establish
  duplicate tree headers. Neither query validates identity fields.
- [Revision syntax](https://github.com/git/git/blob/v2.43.0/Documentation/revisions.txt)
  gives `rev-parse --verify OID^{}` recursive peeling. After fsck, use
  [git-update-ref](https://github.com/git/git/blob/v2.43.0/Documentation/git-update-ref.txt)
  `update-ref --no-deref refs/tags/probe OID` only in the disposable repo.
  [git-for-each-ref](https://github.com/git/git/blob/v2.43.0/Documentation/git-for-each-ref.txt)
  `for-each-ref --format='%(objectname) %(*objectname) %(*objecttype)' refs/tags/probe`
  tests the immediate target against independently known identity and type.
  K05 distinguishes I from P. A failed ref setup leaves this view unavailable.
- [git-fsck](https://github.com/git/git/blob/v2.43.0/Documentation/git-fsck.txt)
  `fsck --full --strict --no-reflogs --no-dangling --no-progress ROOT...`
  runs first with every prerequisite as a root, then with the fixture as
  sole root (prerequisites again if storage rejects it). No fsck overrides.
  Keep raw diagnostics including warnings and reachability messages.
  Severity, diagnostic IDs and statuses may vary.

### Ubuntu VM observations

The [Git 2.43.0 run](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-nonconformance.json)
returned identical physical bytes for all 49 fixtures per format. C01 and
O05 retained P Q P in the parent view. H01–H06 exposed the intended targets.
T10 rendered 100644, T14 rendered blob despite E, and C11 omitted the late
parent. C10 exposed only one tree. A05 exposed P as a commit via the ref
but recursive peeling failed. T09, T12, T13, C12, C13, C17 and A04 lacked
successful relationship views. A05 fsck differed across formats. Compare
additional builds and vary object IDs before attributing that difference
to the hash algorithm. Successful edge observations leave other header
semantics and portability unresolved.

## Annotated-tag dereferencing

The preceding RCT-004 experiment expected a single dereference from starred
format fields. Keep that expectation and its original results intact.
The [Ubuntu report](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-nonconformance.json)
and [macOS report](results/macos-27.2.1-macbook-arm64-apple-git-2.50.1-nonconformance.json)
have identical program hashes. For K05 and A01 in both native formats,
Git 2.43.0 returned the inner tag while Apple Git 2.50.1 (Apple Git-155)
returned the final commit. K05 consequently failed its canonical control.
A01 recorded a different view without failing execution. The macOS FAIL
documents a real incompatibility in the original observation method.

Victoria Dye authored [188782ecb1d326ff724e41a77ea8ccb72f21ad44](https://github.com/git/git/commit/188782ecb1d326ff724e41a77ea8ccb72f21ad44)
on November 14, 2023. The change replaced one level of dereferencing with
recursive peeling for starred fields. It appeared in
[2.44.0-rc0](https://lkml.rescloud.iu.edu/hypermail/linux/kernel/2402.1/02264.html)
and first shipped in stable [2.44.0](https://lkml.iu.edu/2402.2/10771.html).
Compare the [2.43.0 format option](https://github.com/git/git/blob/v2.43.0/Documentation/git-for-each-ref.txt)
with the peeled field descriptions in
[2.44.0](https://github.com/git/git/blob/v2.44.0/Documentation/git-for-each-ref.txt)
and [2.50.1](https://github.com/git/git/blob/v2.50.1/Documentation/git-for-each-ref.adoc).
Upstream manuals provide the comparison baseline. Vendor builds still need
their own observations.

### Repeat the supplement

Run [tag_dereferencing.py](tag_dereferencing.py) from the repository root.
The previous isolation settings, 10-second per-process deadline, 16,384-byte
per-stream limit, optional `--git PATH`, exclusive output and exit conventions
apply. Each fixture has a fresh bare repository and one disposable probe ref.

```sh
python3 experiments/git-experiments/tag_dereferencing.py \
  --output experiments/git-experiments/results/macos-27.2.1-macbook-arm64-apple-git-2.50.1-tag-dereferencing.json
```

Use the actual build and a fresh filename on other systems. No original
experiment module or report is needed to run the program.

The six shared cases reproduce the preceding experiment's E, P, I and
applicable outer tag bytes. K04 targets P, K05 targets I, A01 omits the
outer tagger on K05, A05 declares P a blob, and H05/H06 use uppercase
and mixed-case P identifiers. Triple inserts a middle tag pointing to I
with name and LF-terminated message `middle`. Upper-nested and mixed-nested
mutate the spelling of I in K05. Mixed case capitalizes the first hex letter.
All expected IDs, types and chains come from construction before Git runs.

### What the commands establish

1. Immediately after each literal write, `cat-file --batch` requests the
   independent ID and checks every response byte. This verifies the physical
   tag and separately the target's actual type, including the A05 conflict.
2. After `update-ref --no-deref refs/tags/probe OUTER`, run
   `for-each-ref --format='%(objectname) %(*objectname) %(*objecttype)' refs/tags/probe`.
   Compare against both the immediate object and the final physical endpoint.
   A direct tag cannot distinguish these alternatives.
3. Run `for-each-ref --format='%(objectname) %(object) %(type)' refs/tags/probe`.
   These documented header fields expose the immediate ID and declared type.
   Compare both literal and lowercase spelling. This projection alone proves
   neither exact source spelling nor successful target traversal.
4. `rev-parse --verify OUTER^{}` tests recursive resolution. For A05 the
   physical chain leads to P but the declaration is invalid. Record rejection
   separately. Never substitute a peeled ID for an immediate edge.
5. From **each** tag ID separately, run `rev-list --objects --no-object-names ID`.
   Compare all full IDs against the independently known reachable objects,
   ignoring order and rejecting duplicates. See the
   [2.43.0](https://github.com/git/git/blob/v2.43.0/Documentation/rev-list-options.txt)
   and [2.50.1](https://github.com/git/git/blob/v2.50.1/Documentation/rev-list-options.adoc)
   traversal options. In these isolated one-target chains the outer walk
   must include every intervening tag. Removing the outer ID must give
   precisely the independently checked walk of the next tag. This provides
   native traversal evidence independent of starred formatting. Reachability
   in general does not identify individual edges or their source spelling.

### Linux findings and migration implications

In the [supplemental Linux result](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-tag-dereferencing.json)
both formats agreed. The starred view returned the immediate object on
all five nested cases. All eight type-consistent cases per format peeled
to P and matched every traversal. For A05 the unstarred fields reported
the declaration blob, the physical target was a commit, and peeling and
traversal failed. Unstarred IDs were lowercase even for all four mutated
spellings. Batch reads preserved the original bytes.

For OC-008, retain the exact physical object header and verify the direct
target independently. A peeled commit would skip one or more tag objects.
The unstarred fields are useful for cross-checking the header. Combine them
with independently verified target bytes and separate relationship probes.
No general one-hop interpretation guarantee was established across builds.
These observations leave OC-007/008 case admission blocked and RCT-004
unqualified. The supplemental Apple run is pending.

## Complete object inventory

Run the standalone Python 3.9+ experiment on Linux or macOS with a trusted
Git and a fresh destination. The default executable comes from PATH.

```sh
python3 experiments/git-experiments/object_inventory.py --git /usr/bin/git --output /tmp/inventory-run01.json
```

Exit 0 means the experiment completed, 1 indicates failure and 2 indicates
a CLI or file error. Inspect coverage separately in the [results](results/#object-inventory).
This explores RC-001–007, RCT-003–005 and OC-001–008. It neither qualifies
an executable nor changes historical admission policy.

### Fixtures and controls

Before invoking Git, construct both catalogs in dependency order. Check
the two OCV-001 blobs. For variant i (0 through 5), take 16,384 bytes of
SHAKE256 of ASCII `RCT-005` and replace 64 bytes starting at 1024i with
byte i. Hash the exact native frame of every payload. Follow immediate
edges from main and the outer annotated tag. The latter reaches the first
commit through a second tag. Keep the detached commit, unused annotated
tag and their private closures, and variant5 outside both roots.

Every trial starts with a fresh bare repository, empty template, explicit
format, no alternates and two update-ref writes. Seed loose paths directly
with zlib-compressed native frames, checking their exact compressed bytes
before removing only verified packed copies selected for removal. This
isolates read and pack behavior from writer admission. Feed pack-objects
sorted full IDs on stdin without revision expansion. Disable reverse
indexes to restrict the file set to pack/idx pairs. Use one packing thread,
depth 10 and window zero except for S04/S05 (12). S02 and S04 both allow
offset bases. S02 shows why this flag alone cannot establish delta coverage.

The contract baseline is the installed Git 2.43.0 manuals and the following
upstream sources. Review the corresponding manuals for each additional build.
The report lists the supporting setup and traversal references as well.

- [pack-objects](https://github.com/git/git/blob/v2.43.0/Documentation/git-pack-objects.txt)
  accepts explicit lists. Its compatibility default favors object names.
  Delta selection, base and depth depend on the packer.
- [verify-pack](https://github.com/git/git/blob/v2.43.0/Documentation/git-verify-pack.txt)
  verifies the pair and reports offsets, spans, depths and bases. Its manual
  uses SHA-1 terminology. Native-width SHA-256 output is an observation here.
  The reported delta size matched the inflated delta instruction size in
  the entry header. Use cat-file for the reconstructed payload size.
- [gitformat-pack](https://github.com/git/git/blob/v2.43.0/Documentation/gitformat-pack.txt)
  defines entry headers and checksums. Check contiguous spans, type codes,
  bounded backward distances or full raw base IDs, chain depth to whole
  objects, native pack checksum and both index trailers. Git verifies the
  compressed contents. Python neither inflates pack entries nor applies deltas.
- [cat-file](https://github.com/git/git/blob/v2.43.0/Documentation/git-cat-file.txt)
  covers all objects including alternate stores, in hash order by default.
  The unordered option documents one visit even for multiple copies and
  leaves order unspecified. Require uniqueness and default order here.
  No unordered or alternate-store trial was run. Compare binary batch
  frames in ascending, descending and twice-consecutive list order.

Compare rev-list --objects --no-object-names --all separately to the
independent closure. In the mathematical model, the eligible resolution
domain V_R may strictly contain migration scope V_S. An unreachable or
excluded object may supply a second prefix match, or the only match.
Restricting lookup to a walk or migration scope can therefore manufacture
uniqueness or erase a valid candidate. No abbreviation policy is tested.

### Execution limits

One sequential run uses 12 temporary repositories per format, one at a
time, with at most 23 objects and two packs each. Only controlled argv,
environment and fixture data reach Git. The temporary parent replaces
`<root>` in the environment. No inherited configuration, hooks, filters,
transports, signing or source repository are needed. Each Git process has
10 seconds within a 180-second command budget. The harness kills the process
group on timeout or stream overflow. Each stream allows 512 KiB (one extra
detection byte on output). The largest repeated VM response was 204,734
bytes. Git file writes are limited to 2 MiB per file and Linux child address
space to 512 MiB. The macOS run omits the address-space limit. After Git
calls, check the temporary tree against 512 entries and 8 MiB of apparent
sizes. This allows loose staging plus two uncompressed-size packs with
ample overhead. These checks are sampled, with no filesystem quota, hard
process-count limit, parent memory cap or OS sandbox. Cleanup and process
creation rely on the host. Executable hashes do not bind dynamic dependencies
or exclude transient changes.

## Direct and symbolic reference state

Run the standalone Python 3.9+ program with a trusted Git on Linux or macOS.
Choose a new file in an existing directory. Omit `--git` for PATH lookup.

```sh
python3 experiments/git-experiments/reference_state.py --git /usr/bin/git \
  --output /tmp/reference-state-run01.json
```

Exit 0 means execution completed including recognized limitations, 1 means
a failed check or harness failure and 2 indicates CLI or file error. Read
the [depth results](results/#reference-state) separately. This explores
RC-001–008, RCT-006, OC-015–018, VR-005-01, VR-023-02/04 and VT-034.
No execution establishes admission, backend completeness or qualification.

### Fixture design

Each format gets 30 fresh bare repositories. R01–R05 cover a direct branch,
shared tips, lightweight blob/tree/commit tags, a commit tag and a nested
tag. R06–R09 cover remote HEAD, one and two local aliases and administrative
HEAD through both aliases. Keep main and an attached HEAD in each control.
D00-named is direct. D01–D10 each run twice. The named family starts at
an ordinary alias with administrative HEAD separately on main. The head
family counts HEAD as the first edge. A terminal direct ref costs zero
edges. The expected graph resolver permits ten for measurement and applies
eight separately for the application. The same resolver checks the graph
reconstructed from observed single hops and direct IDs.

Independently frame and hash two blobs, a tree, parent and child commits
and two nested annotated tags. Verify each literal hash-object write by
ID and exact cat-file batch read including type, size, payload, delimiter
and rehash. The catalog's ordered edges preserve native tag targets.
The separate rev-parse peel control uses `^{}` only on R04 and R05.
No starred format fields are used given the
[version-dependent peeling behavior](#annotated-tag-dereferencing).

### Reference contracts

The installed 2.43.0 manuals and linked upstream versions are the baseline.
JSON records both upstream documentation sets. Vendor behavior and the
empirical recursion boundary require separate measurements.

- [update-ref](https://github.com/git/git/blob/v2.43.0/Documentation/git-update-ref.txt)
  with --no-deref writes the exact direct name. After R01 observations,
  a separate control creates an alias, updates through it by default,
  then replaces it with a direct tip using --no-deref. Check both files.
- [symbolic-ref](https://github.com/git/git/blob/v2.43.0/Documentation/git-symbolic-ref.txt)
  writes terminal-first. Query each name with -q --no-recurse for the
  immediate edge and -q alone for the terminal name. Quiet status 1 needs
  an independent existence check. Status 128 indicates an error.
- [for-each-ref](https://github.com/git/git/blob/v2.43.0/Documentation/git-for-each-ref.txt)
  uses NUL-separated refname, objectname, objecttype and symref fields
  with LF termination. Compare symref with both immediate and terminal
  names. The manual's description leaves multi-hop behavior unclear.
- [show-ref](https://github.com/git/git/blob/v2.43.0/Documentation/git-show-ref.txt)
  --verify checks each full name. Separately compare --head with the
  complete graph. [rev-parse](https://github.com/git/git/blob/v2.43.0/Documentation/git-rev-parse.txt)
  --verify checks the resolved ID. Neither ID query reconstructs edges.
- [Repository layout](https://github.com/git/git/blob/v2.43.0/Documentation/gitrepository-layout.txt)
  guides inspection of known loose files. Reject unsafe components,
  symlinks, unexpected file types, multiple hard links and packed-refs.
  Git 2.43.0 lacks a documented backend query. For version 2.50.1 the
  program also selects [--show-ref-format](https://github.com/git/git/blob/v2.50.1/Documentation/git-rev-parse.adoc)
  and [--include-root-refs](https://github.com/git/git/blob/v2.50.1/Documentation/git-for-each-ref.adoc).
  Root-inclusive output is supplemental. No repository-wide discovery
  claim follows from these checks.

The program reuses the [inventory limits](#execution-limits) and isolated
environment with a 300-second command budget for 60 sequential fixtures.
Each fixture has seven objects and at most eleven named refs plus HEAD.
Loose file inspection is capped at 256 bytes plus one detection byte.
Use a trusted executable and temporary filesystem. No inherited Git
configuration, hooks, transports, credentials or source repository are
needed. Filesystem checks are sampled and no OS sandbox is provided.
Packed refs, malformed states, concurrency and other backends remain open.

## HEAD and exact reference representations

From the project root on Linux or macOS, use Python 3.9+ and a trusted
Git 2.43.0 or Apple Git 2.50.1. Choose a fresh output path each time.

```sh
python3 experiments/git-experiments/reference_representation.py --git /usr/bin/git \
  --output /tmp/reference-representation-run01.json
```

The standalone program adapts the RCT-006 runner and catalog. Exit 0
includes successfully observed limitations and refusals. Exit 1 indicates
failed execution or comparison. CLI and output creation errors exit 2.
Compare the program digest before comparing [results](results/#reference-representation).
This explores RC-004–006, RCT-007, OC-015–018 and OCV-011/012.

### Recipe and interpretation

Each format gets 44 fresh bare repositories with empty templates and
initial branch main. Two empty cases use cat-file --batch-all-objects
--batch-check. Elsewhere hash the native type, decimal size, NUL and body
independently, write seven bodies with hash-object -w -t TYPE --stdin
and compare cat-file --batch byte for byte, rehashing each object.
The ordered catalog contains two blobs, their tree, P, C with parent P,
an inner tag to C and an outer tag to inner. It supplies the type and peel
oracle. No tag display field determines a native edge.

* H01–07 compare direct, chained, detached and absent endpoints. H07
  configures an absent future branch after observing absent main.
  update-ref --no-deref writes direct values. symbolic-ref writes names
  and its quiet --no-recurse query observes one edge. Status 1 alone
  cannot distinguish direct from missing. Check show-ref --verify --quiet,
  rev-parse --verify --quiet --end-of-options and cat-file -t separately.
  Compare ordinary for-each-ref records (name, ID and type separated by
  NUL, terminated by LF) and actual HEAD bytes. H and P06 also check
  show-ref --head against the resolved set. The 2.50.1 profile requests
  files explicitly and adds rev-parse --show-ref-format and for-each-ref
  --include-root-refs. The 2.43.0 profile infers files from the layout.
* P01–05 and three P06 cases compare loose files and pack-refs --all,
  with --no-prune for P05. The [2.43 manual](https://git-scm.com/docs/git-pack-refs/2.43.0)
  describes symbolic exclusions, loose precedence and pruning.
  [Repository layout](https://git-scm.com/docs/gitrepository-layout)
  identifies packed-refs. The exact header, spacing, sorted direct
  lines and following caret lines are narrow hypotheses informed by
  the [2.43 files implementation](https://github.com/git/git/blob/v2.43.0/refs/packed-backend.c)
  and [2.50.1 counterpart](https://github.com/git/git/blob/v2.50.1/refs/packed-backend.c).
  Compare against the fixed expected sequence, including final LF.
  Different valid layouts would require separate investigation.
* N01–05 use nested ASCII paths, UTF-8 snow, two spellings of café
  and isolated 80 and ff bytes (hex). N06 and N07 independently repeat
  each exact non-ASCII loose case with an alias, then pack in N07.
  An unavailable loose prerequisite blocks its dependent cases.
* C01–03 and their C04 counterparts use P first and C second in both
  name orders. Query the second spelling even before creating it.
  Compare with the intended pair after the attempt. For a directory/file
  refusal also compare with the unchanged first state. C05 adds symbolic
  probes for resolving names on case or Unicode disagreement. C04 never
  clears a blocked loose sequence.
* E tests OC-017 on bytes, then check-ref-format without options except
  that embedded NUL stays in Python. Namespace and native type checks
  are separate. Only confined single-component suffixes with selected
  bad bytes or the reflog opener reach update-ref. Recheck the baseline
  after each refusal. Synthetic response controls run outside Git.

### Isolation and bounds

Only the explicitly selected Git runs, from disposable directories with
a replacement environment, local bare GIT_DIR, no templates, inherited
configuration, protocol access, credentials, hooks or signing. The JSON
records argv, environment substitutions and both versioned manual sets.
The program checks executable metadata before launches and SHA-512
before and after the run. It assumes trusted local tools and stable
storage. These checks cannot exclude a transient substitution.

Allow 300 seconds for Git work, 10 per call, at most 6,000 serial launches,
512 KiB per stream, 16 MiB accumulated stream input to the evidence table,
2 MiB per child file and 512 MiB address space per process on Linux.
On macOS the fixed workload and data caps bound memory use without an
address-space rlimit. Check 512 entries and 8 MiB apparent temporary
storage after calls. Limit packed and loose fixture reads to 8 KiB each
and HEAD to 512 bytes. Kill timed-out process groups and use temporary
directory cleanup. These are experimental limits without OS containment,
a filesystem quota or guaranteed cleanup under a kernel stall.

Inspect the temp device, statvfs and pathconf values, plus Linux mountinfo
when available. Exclusive byte-path probes compare directory entries and
contents after each attempt in both orders. They cover only these names.
No malformed-state discovery, backend qualification or production
preflight follows. RC-006 and OC-017 still require the complete intended
namespace and HEAD on the intended storage before signing.

## Unicode reference supplement

Transfer both `reference_unicode.py` and `reference_representation.py`
together. The supplement imports the original bounded runner, catalog,
grammar and fixture readers. It records both program digests and uses the
same isolation, Git profiles, limits and exclusive output convention.

```sh
python3 experiments/git-experiments/reference_unicode.py --git /usr/bin/git \
  --output /tmp/reference-unicode-run01.json
```

Each native format gets four new bare repositories per setting. N03
creates only the precomposed name, N04 only the decomposed name and
C02-0/1 create both in opposite orders with distinct commits. Read
`core.precomposeUnicode` and `core.ignoreCase` using
`git config --type=bool --get KEY` immediately after init. Either leave
the configuration untouched or set only the former with
`git config --local core.precomposeUnicode true` or `false`. Read both
again. JSON null means an absent key (status 1 with empty streams).
No assumption about ref handling follows from the filename setting.

Use raw bytes at every boundary. Check both full spellings by rev-parse
and show-ref after the first direct write, after both where applicable,
with ASCII symbolic aliases and after pack-refs --all. Keep the same
intended names throughout. Compare physical alias targets with symbolic-ref
--no-recurse independently of resolution. Validate the packed file against
the commit-only fixture structure before comparing its actual tips with
the intended graph. Record mismatches even if lookup succeeds. Packing
cannot clear a loose discrepancy.

Single-file controls use exclusive creation in separate directories on
the same temporary storage and open both spellings directly. Together
with the two-file probes they allow comparison of directory spelling,
lookup equivalence and Git behavior. They cannot identify an internal
cause shared by multiple layers. See the [VM results](results/#unicode-reference-supplement).

## Unicode symbolic resolution

The RCT-007 follow-up uses both adjacent modules `reference_unicode.py`
and `reference_representation.py`. Transfer all three files unchanged.
The same interpreter, Git profiles, [isolation and bounds](#isolation-and-bounds)
and exclusive JSON output conventions apply. Each module has a recorded
SHA-512 digest.

```sh
python3 experiments/git-experiments/reference_unicode_followup.py --git /usr/bin/git \
  --output /tmp/reference-unicode-followup-v2-run01.json
```

For SHA-1 and SHA-256, cross the initialized settings and local
core.precomposeUnicode true/false with both Unicode creation orders.
Read both configuration keys before and after setup. Independently verify
the seven native bodies and IDs. In C02-0 write the precomposed branch
at P then the decomposed branch at C. C02-1 reverses the spellings.
Request alias0 and alias1 in that same order. Preserve every requested
name and immediate target in the expected graph.

Observe after the first write, after the second, after both aliases,
after `pack-refs --all --no-prune` and after `pack-refs --all`.
Repeat in a fresh repository skipping only the no-prune step to reproduce
the original packing sequence. Compare common stages. The retained step
separates creation of packed records from removal of loose paths.

Read the directory and file bytes separately. Open each Unicode path
and compare device and inode with the independently listed entries.
An alternate path can reach the same loose file without adding a vertex.
Record packed records, full symbolic file bytes and their changes since
alias creation. At every stage query both direct spellings and both
aliases, even before creation. Collect ordinary for-each-ref output,
quiet symbolic-ref with --no-recurse and --recurse, rev-parse --verify
--quiet --end-of-options and show-ref --verify --quiet. Recursive
symbolic output reports a name. Native lookup tests whether it resolves.

Only rev-parse may return the specific dangling warning. Require status 1,
empty stdout and exactly one LF-terminated warning naming alias1. Require
unchanged alias bytes, prior loose lookup through the other directory
entry, a pruned store containing only the first spelling at C and no
loose path for the second target. Unexpected diagnostics, malformed
fields, unexplained reader outcomes, resource failures and incorrect IDs
fail execution. The raw reader calls precede response validation.
Synthetic controls exercise both response parsing and the physical gate.

A recognized collision, target spelling change or loss of resolution
blocks the candidate even if the experiment completes. No alias lookup,
later storage change or successful enumeration repairs a failed exact
namespace check. See the [follow-up results](results/#unicode-symbolic-resolution).

### Independent Unicode readers in v2

Use the command above for the live MacBook run from the project root.
For the Ubuntu publication run, also supply the optional archive argument
shown below. Use a fresh output path. The pinned input is the original
MacBook supplement, including its four failures.

```sh
python3 experiments/git-experiments/reference_unicode_followup.py --git /usr/bin/git \
  --replay-macos experiments/git-experiments/results/macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-unicode.json \
  --output /tmp/reference-unicode-followup-v2-replay-and-live.json
```

Replay checks the archive SHA-512 before parsing, validates stream
digests, decodes exact arguments and responses and reconstructs the
native IDs from the independent catalog. It checks all supplement
snapshots including N03 and N04. The archived single-file controls
supply evidence of possible pathname aliasing. No per-repository inode
observation, recursive query or missing verification is synthesized.
The optional replay runs before the live experiment. Its results appear
only in archive_replay. Both modes run synthetic controls.

The original follow-up incorrectly assigned a packed precomposed ID to
the decomposed spelling. v2 checks the exact physical name and loose path
identity separately. Only a successful, byte-validated rev-parse supplies
a resolved ID. A quiet show-ref success supplies a boolean. Preserve
enumeration, physical alias bytes and both symbolic outputs independently.
For the unresolved alias, a quiet recursive miss or the exact physical
target can be recorded. The original archive lacks this observation.

The observed exception requires Darwin and the archived Apple Git build,
default or true with both configuration booleans true, no loose direct
entry or accessible direct path after pruning, only the precomposed name
packed at C, precomposed alias targets and consistent enumeration. On
the decomposed direct argument alone, accept rev-parse status 1 and
show-ref status 0 with all four streams empty. Keep the missing resolution
and record reader_disagreement. Other unexplained splits fail validation.
The existing dangling warning has a separate gate. A recognized split
blocks the candidate under OC-017 even when execution succeeds.

The terminal and live_summary report matched, differing and incomplete
pruning comparisons separately. A difference between completed tracks
lists the affected shared stages and blocks both candidates. It does
not itself fail execution. An invalid or missing run leaves the comparison
incomplete and fails execution. The summary also lists live reader
disagreements and dangling warnings separately from archived events.

## Complete physical reference discovery

Can documented Git readers discover every physical record without a
list of names? Can independent files-backend inspection account for the
difference? See [Ubuntu evidence and findings](results/#reference-discovery-v2).
This is RCT-009 exploration only. RCT-008 is deferred. Both source-like
reads and isolated construction assume quiescence and exclusive control.
No live migration, worktrees, other backends or production reader.

Apply [DR-001, 005, 006, 019, 026–028](../../docs/design-requirements.md),
the [named graph and snapshot](../../docs/mathematical-model.md),
[OC-015–018](../../docs/git-object-codecs.md),
[RC-003–008 and RCT-009](../../docs/runtime-capability-requirements.md)
and [VR-003, 005, 015, 023 and VT-034](../../docs/verification-requirements.md).
The eligibility calculation assumes selection of all supported ordinary
names, with actual HEAD always checked. It addresses ref conditions only.
Excluded records remain inventoried and require isolation from ingestion,
resolution and verification. No result qualifies an executable, substitutes
for OC-017 preflight or supplies a snapshot commitment.

### Reproduction of reference-discovery-v2

Use Python 3.10+ and transfer both `reference_discovery.py` and
`reference_state.py` unchanged. Run from the project root on the MacBook
with a fresh output filename for repeats. See the [MacBook comparison](results/#macbook-v2-and-comparison-with-ubuntu).

```sh
python3 -B experiments/git-experiments/reference_discovery.py --git /usr/bin/git \
  --output experiments/git-experiments/results/macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-discovery-v2.json
```

The Ubuntu VM command was

```sh
python3 -B experiments/git-experiments/reference_discovery.py --git /usr/bin/git \
  --output experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-discovery-v2.json
```

The fixed profiles are Linux Git 2.43.0 and Darwin Apple Git 2.50.1
(Apple Git-155). See report identity and module hashes. No input
repository argument exists. Exit 0 means experimental PASS, 1 indicates
failure and 2 covers CLI or exclusive output creation errors.

### Documented interfaces and limits of the contract

Use the [2.43.0 manuals](https://github.com/git/git/tree/v2.43.0/Documentation)
and [2.50.1 manuals](https://github.com/git/git/tree/v2.50.1/Documentation)
as upstream references. Apple behavior requires separate measurements.

- [Repository layout](https://git-scm.com/docs/gitrepository-layout/2.43.0)
  identifies HEAD, refs and packed-refs, including detached and unborn
  possibilities. [pack-refs](https://git-scm.com/docs/git-pack-refs)
  describes packed fallback when a loose ref is absent and retention with
  --no-prune. Neither supplies a complete hostile-input grammar, rules for
  corrupt shadowing, duplicate priority, bogus peeled caches or a safe
  filesystem walk. Legacy symlink representations are outside this trial.
- [for-each-ref](https://git-scm.com/docs/git-for-each-ref/2.43.0)
  without patterns emits refname, objectname, objecttype and symref with
  NUL separators and LF records. No star dereference. Compare symref with
  the immediate edge without assuming equality. [show-ref](https://git-scm.com/docs/git-show-ref/2.43.0)
  with and without --head emits native ID and name. Neither promises raw
  records or shadow copies. Also test [root inclusion](https://github.com/git/git/blob/v2.50.1/Documentation/git-for-each-ref.adoc)
  and [refs verify --strict](https://github.com/git/git/blob/v2.50.1/Documentation/git-refs.adoc)
  on the newer profile. [fsck](https://git-scm.com/docs/git-fsck/2.43.0)
  checks objects and connectivity and can expose bad pointers. Treat both
  verifiers as diagnostic. No assumed exhaustive diagnostic vocabulary.
- [rev-parse](https://git-scm.com/docs/git-rev-parse/2.43.0)
  --is-bare-repository tests recognition with GIT_DIR set. Only after
  all blind calls, use --verify -q --end-of-options without peeling,
  show-ref --verify and --exists, [symbolic-ref](https://git-scm.com/docs/git-symbolic-ref/2.43.0)
  with explicit recursion modes and [check-ref-format](https://git-scm.com/docs/git-check-ref-format/2.43.0)
  on refs/ names without normalization. Exact-name verification, existence,
  one-hop or recursive name retrieval, syntax and revision translation
  answer different questions. None discovers its supplied argument.
- Construction uses [init](https://git-scm.com/docs/git-init),
  [hash-object](https://git-scm.com/docs/git-hash-object),
  [cat-file](https://git-scm.com/docs/git-cat-file),
  [update-ref](https://git-scm.com/docs/git-update-ref) --no-deref,
  symbolic-ref and pack-refs. Empty template, bare repository, explicit
  native format and main, files requested and queried on Apple, default
  files layout checked physically on Ubuntu. Independently frame and hash
  seven objects, compare every batch body, type and length, and check
  absence of the all-ones ID. No replacement interpretation, including
  during post-construction batch read-back of C in U.

### Fixture and inspection profile

Build all manifests for a format before creating its repositories. Each
has a fresh temporary directory. P and C are separate commits, C a child
of P. Default HEAD points to main at C. The manifest specifies file bytes,
direct IDs, symbolic names, terminal states and overrides independently
of discovery. Explicit expected cycle and dangling paths avoid relying on
Git recursion. Use Git writers for regular records, pack before adding
overrides, keep identical copies with --no-prune. Create exceptional loose
records exclusively at fixed fixture paths, including cycles, through-HEAD
aliases, invalid endpoints, pseudorefs and malformed data. Remove the
fresh HEAD for missing or injected HEAD cases. Write anomalous packed
files exclusively from predeclared lines. No direct-write migration
profile is implied.

| Family | Cases per format | Contents |
| --- | ---: | --- |
| V | 1 | main, a at P, b to a, z to b, team/東京, shared C, light, inner and outer nested annotated tags, origin/main remote and structural notes |
| B | 2 | Missing all-ones tip, then branch blob, remote tag and notes tree |
| D | 3 | Single absent target, shared absence with two-hop chain, alias through unborn HEAD |
| C | 3 | Self, pair, three-cycle with incoming fourth vertex |
| L | 4 | All intermediate names through 4, 5, 8 and 9 symbolic edges |
| M | 14 | Empty, one digit short, nonhex, other format width, space plus junk, wrong prefix, empty target, double-dot target, CRLF, trailing space/tab, missing LF, dot component, embedded space, .lock |
| P | 10 | Packed branch and nested tag with peeled C, truncated suffix, nonhex, invalid name, identical and conflicting duplicates, orphan peel, wrong peel, false sorted order, extra invalid header |
| O | 5 | Packed P beneath identical P, newer C, symbolic main, malformed data or dangling alias |
| H | 10 | Local, symbolic branch chain, detached commit, unborn without main, absent, malformed, missing object, cycle, tag namespace, detached blob |
| U | 7 | Original replace/C, stash, custom, ORIG_HEAD and MERGE_HEAD exclusions plus six dependency cases below |

Walk refs recursively with byte paths, lstat and no symlink traversal,
plus fixed HEAD, packed-refs, ORIG_HEAD and MERGE_HEAD. Compare the entire
file map to the manifest, then independently open the intended paths
before the first Git reference reader. Compare the walk again after
queries. No Unicode conversion of spelling, case folding or path aliases
are admitted. Only these synthetic roots are covered. Directory entries,
absence, unreadable paths, unsupported types and limit errors remain
distinct. A FIFO control exercises rejection without opening the pipe.
The known-path check is safe only in these exclusively controlled trees.

The candidate requires lowercase native hex or literal `ref: ` and an
exact target, each with one LF. HEAD is allowed as an edge for analysis.
Apply ordinary name grammar separately. Packed input requires the exact
generated sorted, fully peeled header and unique ascending valid names.
Verify peeled IDs from independent tag edges. Reject the entire packed
interpretation on any violation. Retain bytes and any independently
understood loose subgraph. Mask a packed name even on an invalid loose
copy, recording uncertainty. Traverse immediate edges until repetition,
absence or a native endpoint. Depth counts traversed edges, including
the closing edge on repetition. Distinguish incoming chains from cycle
members. Missing HEAD is a known absence that blocks admission.
Noncanonical forms outside this deliberately narrow profile block here
pending qualification. OC-018 does not itself prescribe that grammar.

### V2 corrections and admission checks

The [v1 evidence](results/#physical-reference-discovery) remains historical.
V1 could drop an excluded vertex even when a required symbolic edge
pointed to it. Both the supported name and HEAD could still resolve to a
commit. DR-006 and OC-015 require recursive closure over immediate names.
V2 walks forward separately from each supported name and actual HEAD,
regardless of endpoint ID. It records each visited vertex once per path,
stops at absence, repetition or a direct tip, and records all excluded
vertices encountered. A required path through any such vertex blocks
selection. No name is promoted and no edge is flattened. Independent
exclusions still require isolation. Only OC-016 permits the immediate
unborn local branch absence.

The six additional repositories per format use X for `refs/custom/target`
and a, b and main for local branches. Arrows denote immediate symbolic
edges. The affected starts are declared in the oracle before construction.

| Case | Relationships | Required starts blocked by X |
| --- | --- | --- |
| U-independent | X at P, main at C | None |
| U-direct | a → X at P | a |
| U-return | b → a → X → main at C | a and b |
| U-head | HEAD → main → X at C | HEAD and main |
| U-inbound | X → main at C | None |
| U-shared | a → X at C, b → main at C | a only |

V1 compared decoded packed names as Python strings. The suffix byte
`80` sorts below `c3 a9` in unsigned byte order. UTF-8 with surrogateescape
gives U+DC80 and U+00E9, reversing the comparison. V2 compares packed
name fields directly as bytes. Internal tokens use reversible UTF-8
with surrogateescape for exact equality, ASCII syntax and map keys.
Name ordering, diagnostic substring checks and byte recovery use the
original octets. Git arguments and known fixture paths require exact
filesystem encoding. See [v2 decoding and findings](results/#reference-discovery-v2).

The control suite exercises both native widths entirely in memory for
mixed UTF-8 ordering, reversal, byte-identical duplicates, distinct
precomposed and decomposed names, symbolic targets, reader responses,
diagnostics and JSON round trips. These tests require no filesystem
support for those spellings. They cannot establish that Git or a MacBook
volume will accept them.

V1 compared some missing values as equal regardless of failure status.
V2 checks the exact immediate and recursive answers and revision ID
for every required resolved or unborn vertex. Only a clean status 1
and empty streams count as a quiet negative for the symbolic modes on
a direct record or revision translation of unborn HEAD. Require existence,
ordinary name syntax and verification of resolved tips. Check the three
ordinary listings for supported resolved names, duplicates, unexpected
names, types and tips. Allow the immediate or terminal name in the
symref column, with the immediate edge independently mandatory through
--no-recurse. Empty show-ref results can have status 1. Supplementary
diagnostics and Apple-specific probes remain observations. The complete
walk, known-path checks, oracle agreement and unchanged read-back must
succeed. Failures default to blocked. Experimental execution and the
hypothetical ref policy remain separate.

### Bounds and controls

Reuse the RCT-006 isolated runner and catalog. The environment is rebuilt
from the report template with the temporary parent substituted for
`<root>`. Git has 10 seconds per call within a 300 second invocation
window, 6,000 direct calls, 512 KiB each for input and each output pipe,
16 MiB cumulative stream bytes, 2 MiB per written file and 512 MiB child
address space on Linux only. Check 512 temporary entries and 8 MiB
apparent size after calls. Kill the process group on timeout with a
two-second wait. Inspection caps are 128 entries, 12 slashes and
8,192 bytes per file plus one overflow byte. TemporaryDirectory cleans
each fixture. No hard aggregate memory, descendant, storage or cleanup
deadline, Darwin address cap, executable dependency binding or OS
sandbox. Trusted binaries and finite isolated fixtures are essential.

The controls exercise exact and divergent maps, wrong tips and edges,
cycle and depth errors, shadowing, duplicates, invalid framing, silent
omission of dangling and cyclic names, incomplete failure diagnostics,
unsupported types, overflow and false completeness. Reader response
differences remain observations. Missing capture, fixture or graph
disagreement, unexpected admission, broken positive enumeration,
malformed framed responses and resource failures fail execution.

## Physical object read isolation

RCT-010 asks whether readers can enumerate every local native object,
retrieve its exact body and independently reconstruct ordered relationships
when replacement refs or legacy grafts are present. A second question is
whether the same controls also restore Git's traversal. See
[Ubuntu findings and evidence decoding](results/#object-isolation-v1).

Apply [DR-005, 006, 019 and 027](../../docs/design-requirements.md),
the [native graph](../../docs/mathematical-model.md),
[OC-001–008 and 015–018](../../docs/git-object-codecs.md),
[RC-003–008 and RCT-010](../../docs/runtime-capability-requirements.md)
and [VR-015-03 and VT-017](../../docs/verification-requirements.md).
This exploratory measurement informs implementation qualification,
mandatory local runtime tests, verification of each operation and
independent transformation verification. Each remains a separate
obligation. No migration, signing, active repository access, RCT-008
or preservation of effective histories. Fixtures are quiescent during
observation and constructed under exclusive control.

### Reproducing RCT-010

Use Python 3.10+ and transfer both `object_isolation.py` and
`object_inventory.py` unchanged. The latter is loaded privately. Its
source and the isolation of other programs are unchanged. The executable
version gates are Linux Git 2.43.0 and Darwin Git 2.50.1 (Apple Git-155).
Use the [diagnostic revision](results/#rct-010-macbook-baseline-pilot)
for the full MacBook run. From the project root run

```sh
python3 -B experiments/git-experiments/object_isolation.py --git /usr/bin/git \
  --output experiments/git-experiments/results/macos-27.2.1-macbook-arm64-apple-git-2.50.1-object-isolation-run02.json
```

The Ubuntu publication command was

```sh
python3 -B experiments/git-experiments/object_isolation.py --git /usr/bin/git \
  --output experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-object-isolation.json
```

Use a new output name for repeats. Exit 0 means experimental PASS, 1
indicates failure and 2 covers CLI and output creation errors. A baseline
failure stops dependent cases for that format. Inspect the raw evidence
even on failure.

### Documentation and control boundaries

The references are the upstream
[2.43.0 manuals](https://github.com/git/git/tree/v2.43.0/Documentation)
and [2.50.1 manuals](https://github.com/git/git/tree/v2.50.1/Documentation)
with .txt and .adoc extensions respectively. See the [full Apple and Ubuntu comparison](results/#rct-010-cross-platform-replay).

- [git](https://git-scm.com/docs/git) and
  [git-replace](https://git-scm.com/docs/git-replace) describe global
  --no-replace-objects and the equivalent GIT_NO_REPLACE_OBJECTS setting
  in both profiles. The option goes before the subcommand. Replacement
  is normally same-type, with forced exceptions. Reachability operations
  such as fsck have exceptions to replacement processing. Test the actual
  invocation. [git-config](https://git-scm.com/docs/git-config) also
  documents core.useReplaceRefs. Leave this at the clean default.
- [Repository layout](https://git-scm.com/docs/gitrepository-layout)
  separates refs/replace from deprecated info/grafts. A graft line gives
  a commit followed by its proposed parents. A lone ID removes all parents.
  The replace command's --graft mode would create a new commit and a
  replacement ref. The experiment writes legacy lines directly instead.
- [cat-file](https://git-scm.com/docs/git-cat-file) documents batch
  framing and the as-stored behavior of --batch-all-objects in
  [2.43.0](https://github.com/git/git/blob/v2.43.0/Documentation/git-cat-file.txt)
  and [2.50.1](https://github.com/git/git/blob/v2.50.1/Documentation/git-cat-file.adoc).
  That exception does not extend to arbitrary requested batches.
  Explicit type requests can also dereference objects. Rehash every
  body. No pretty printing, text conversion, filtering or mailmap.
- [rev-parse](https://git-scm.com/docs/git-rev-parse) checks a full
  spelling and recursive peeling. [rev-list](https://git-scm.com/docs/git-rev-list)
  and [log](https://git-scm.com/docs/git-log) describe history walks
  and formatting, including parent rewriting. [for-each-ref](https://git-scm.com/docs/git-for-each-ref)
  observes named tips and types. [fsck](https://git-scm.com/docs/git-fsck)
  supplies supplementary diagnostics only.
- [init](https://git-scm.com/docs/git-init),
  [update-ref](https://git-scm.com/docs/git-update-ref),
  [pack-refs](https://git-scm.com/docs/git-pack-refs),
  [pack-objects](https://git-scm.com/docs/git-pack-objects) and
  [verify-pack](https://git-scm.com/docs/git-verify-pack) supply the
  fixture operations described below. The narrow direct fixture writes
  are experimental construction only.

No portable suppression contract for GIT_GRAFT_FILE or namespace
selection contract for GIT_REPLACE_REF_BASE was found in the reviewed
manuals. Both are implementation probes. Upstream
[2.43 environment setup](https://github.com/git/git/blob/v2.43.0/environment.c)
and [2.50 setup](https://github.com/git/git/blob/v2.50.1/setup.c) read
these variables. See the corresponding names in
[2.43 environment.h](https://github.com/git/git/blob/v2.43.0/environment.h)
and [2.50 environment.h](https://github.com/git/git/blob/v2.50.1/environment.h).
The metadata probe records rev-parse --local-env-vars. Listing a variable
does not specify its semantics. Treat neither probe as production authority.

### Native oracle and 41 fixtures per format

For each case initialize a fresh synthetic bare repository with an empty
template, HEAD at main and explicit native format. Use the files default
on 2.43 with exact paths checked, request and query files on Apple Git.
Build 24 objects without Git. Frame each as ASCII type, space, decimal
length, NUL and exact body, then hash with SHA-1 or SHA-256. An independent
parser checks the declared edges against the raw bodies. Preserve tree
mode, name bytes, position and binary child ID, commit tree and ordered
parents, and immediate tag target and declared type. This parser handles
the narrow generated grammars only.

Four blobs include equal-length binary x and y, a longer value and an
unreachable spare. Four trees vary name, child and mode. A is a root,
L and R descend from A, M merges L then R, and Q is a separate root.
Other commits are replacement candidates. Main and a lightweight tag
name M. A nested tag names outer → inner → M. The baseline physical
closure contains ten objects. R-named adds a branch at the substitute.
The full local inventory always includes all candidate bodies and spare.

Write compressed native frames exclusively under objects in the temporary
fixture. Where required, pack the entire explicit ID list before metadata
installation, with one thread and no delta search. Check pack membership,
index and pack checksums, entries and extents through the inventory helper,
then remove only the generated loose copies. Check the sorted inventory
and read back all bodies through --batch, comparing exact bytes, lengths,
types and native hashes before installation. Record pristine files.
Install literal replacement refs by update-ref --no-deref except for the
missing target, which needs a direct loose write. Use fixed synthetic
paths only. Directly install any graft record. Validate exact loose and
packed bytes, including the nested peel and absence of pruned copies.
Capture every regular repository file before and after each reader group,
including config, refs, grafts and object storage. Require identical maps
throughout the observations.

| Family | Count | Variants |
| --- | ---: | --- |
| B | 1 | Clean positive baseline |
| R | 9 | Message, tree, different parent, root gains parent, commit becomes root, changed merge set, reversed merge order, indirect ancestor A, independently named substitute |
| O | 8 | Equal and different blob lengths, tree name, child and mode, outer and intermediate tag changes, unsupported blob to tree |
| N | 3 | M → msg → reverse, independent M and L replacements, bounded M ↔ msg cycle |
| P | 3 | Repeat R-set with loose refs and packed objects, retained loose plus packed refs and loose objects, pruned packed refs and packed objects |
| G | 7 | Suppress L's parent, add Q to A, change R's parent, add merge parent to L, remove or reverse M's parents, redirect L to R |
| X | 3 | Replace M and graft L, both affect M, replace L beneath grafted M |
| E | 1 | Only refs/experiment/ contains the M replacement |
| M | 6 | Missing substitute, invalid original spelling, absent original, malformed graft, missing parent, truncated graft parent |

R-set with default loose storage is the P control. N-chain tests a
specific two-hop substitution only. Models keep requested vertex IDs
while replacing outgoing relationships. Compute physical, single-step
and, when distinct and finite, recursive hypotheses. Also compute graft
parent overrides alone and combined with replacement. Preserve all
matching models separately for each result, including ties. X-same
does not select a precedence rule in advance. Unmatched results remain
unestablished. The actual native graph is reconstructed only from
identity-checked bodies and compared to the independently declared
closure, regardless of which effective hypothesis matches.

### Reader and environment matrix

Each group runs 14 commands. Use full IDs in sorted catalog order for
both mixed batches, including affected originals, substitutes and
unaffected controls. Compare the following observations separately.

- cat-file --batch-all-objects with --batch-check and with --batch,
  requested --batch and --batch-check, individual -t, -s and explicit
  type body at the focus ID.
- rev-parse --verify at the focus and at the nested tip with ^{}.
  rev-list --parents and log --format=%H:%P use the explicitly named
  commit tips. rev-list --objects --no-object-names and fsck use the
  ordinary root IDs including the nested tag. No --all walk or implicit
  replacement roots. Compare commit parent lists in order and object
  closure as a set. for-each-ref separately observes the whole namespace.
- Logs, walks, peeling, type, size, ref enumeration and fsck never
  establish raw native edges. Even a matching requested batch header
  must be checked against the hash of the returned body.

Profiles start with a rebuilt environment. The private inventory helper
gets the selected mapping only during the call. No parent Git variables
are copied. Keep C locale, private HOME and temporary storage, a discovery
ceiling, system and global configuration and system attribute suppression,
no prompting, empty allowed protocols, optional locks off and lazy fetch
disabled where supported. There are no remotes, alternates, promisor
stores, hooks or configured external filters. No network dependency.

| Profile | Replacement controls | Legacy graft input |
| --- | --- | --- |
| enabled | Environment switch absent, no flag | Default |
| env | GIT_NO_REPLACE_OBJECTS=1 | Default |
| option | --no-replace-objects only | Default |
| both | Both switches | Default |
| empty | Neither | GIT_GRAFT_FILE=info/empty |
| isolated | Both switches | GIT_GRAFT_FILE=info/empty |
| alternate | GIT_REPLACE_REF_BASE=refs/experiment/ only | Default |
| alternate-off | Same base with environment suppression | Default |

Setup uses env. Every case runs enabled, both and isolated. Graft cases
also run env. R-set, O-equal, G-order, X-different and X-same run the
first six profiles. E-alternate adds the last two. The empty file is
created and checked inside each repository.

The diagnostic revision retains object-isolation-v1. It checks the full
C-locale stderr against the byte constant for the gated platform and
exact Git version. Both constants have pinned SHA-512 controls. Only
closure, fsck, log, parents and peeled can report a benign graft notice.
The group must select info/empty (empty or isolated) or have a verified
fixture info/grafts file (enabled, env, option or both). This includes
the isolated baseline without a legacy graft. A plain revision query
does not qualify. Setup still requires empty stderr.

No bytes are trimmed or normalized. Empty stderr leaves the diagnostic
map entry absent. Only an exact notice yields graft-notice. Other
diagnostic categories cannot satisfy the positive evidence gate. A
recognized notice never overrides command failure. The original raw
stderr and status remain in each command record.

A positive control must first
show substituted bodies or grafted ancestry before inferring suppression.
Inherent insensitivity is a separate observation.

### Bounds and rejection controls

The matrix has 150 groups per format, or 4,200 reader calls total.
Allow 7,000 direct calls including setup, 360 seconds for the invocation
window, 10 seconds per call and two seconds for process-group cleanup.
Cap stdin and each output at 512 KiB per call and cumulative command
streams at 32 MiB. Limit individual child file writes and snapshot reads
to 2 MiB, Linux child address space to 512 MiB, and check 512 entries
and 8 MiB apparent temporary size after calls. There is no Darwin address
cap, OS sandbox, global descendant or memory quota or hard filesystem
cleanup deadline. Fixed fixtures and a trusted executable are essential.

The published Ubuntu run used 26 controls per format. The diagnostic
revision adds 42 per format, exercising both exact notices, digests,
reader and graft contexts, absent and unrelated stderr, failed status,
wrong builds, truncation, missing LF, suffixes, repetition and changes
to whitespace and advice. The original controls cover physical identity, both directions
of substitution, equal size, type, size and reported ID faults, parent
order, labeled tree and tag edges, missing and extra inventory, framing,
changed ancestry, incomplete evidence, unknown diagnostics, inactive
positive controls and inherited feature variables. Supported cases require
baseline integrity and adequate isolated evidence. Unsupported negative
cases preserve rejection and observations without inferring general
recursion, metadata or diagnostic semantics.

# Defensive execution isolation

[RCT-011](../../docs/runtime-capability-requirements.md) asks whether a
bounded local Git profile can avoid external effects. This is an
exploration under DR-001, DR-005, DR-019, DR-024–028, RC-001–008,
VR-001, VR-003, VR-014-02, VR-015, VR-017 and VR-023. See the
[Ubuntu measurements and dispositions](results/#execution-isolation-v1).
A successful experiment can still reject every application profile.

## Safety boundary before Git

Use only the single-threaded [experiment](execution_isolation.py) with
the two adjacent object inventory and isolation modules, trusted Python
3.10+, pinned /usr/bin/git and trusted native runtime on the specified
Ubuntu x86-64 VM. No repository argument exists. The trusted supervisor
has ordinary user access, creates all subjects under a private /tmp
directory, and assumes quiescence and exclusive construction. No source
is passed to Git, even for discovery. No migration, cryptography, agent,
credentials, remote endpoint, checkout, LFS program or filter is needed.
An HTTPS string in a pointer is literal blob data.

On this VM no_new_privs and an existing seccomp filter were visible.
A disposable strace of true failed at PTRACE_TRACEME and unshare -Urn
failed with EPERM. Installed tracing and namespace tools therefore do
not establish usable isolation. No privilege changes or installations
are required. The following additional restrictions apply only in children.

* Require x86-64 Linux, [Landlock](https://docs.kernel.org/userspace-api/landlock.html)
  ABI at least 5 and libseccomp.so.2. Set no_new_privs. Handle filesystem
  bits 0–15. Grant read and directory enumeration in the one current
  fixture. For construction also grant regular file and directory creation,
  removal, file writes and truncation. No fixture execute, link creation
  across hierarchies or symlink creation grant. Read Git, loader, libc,
  libz, libpcre2, loader cache and /dev/urandom, allow /dev/null read/write.
  Only Git and its loader have execute grants. Read-only calls cannot
  open the source data outside the capture through these grants.
* The [seccomp](https://docs.kernel.org/userspace-api/seccomp_filter.html)
  filter terminates the process for the recorded syscall list, including
  fork/vfork/clone/clone3, socket creation and connection, execveat and
  io_uring. Git receives fresh stdin, two pipes and no inherited sockets.
  The initial execve remains possible. This is a deny list. No inference
  of complete syscall mediation, loader confinement or tool honesty follows.
* Before Git, six forked children test a known permitted read, denied
  sibling read, denied write, denied execve of an inert mode-0700 file,
  an endpoint-free AF_UNSPEC socket call and fork. Require success,
  three permission errors and two SIGSYS deaths respectively. Abort on
  unavailable mechanisms, mismatched wait statuses or changed probe files.
  These independent kernel outcomes distinguish a prevented action from
  no observed trap. Permission errors alone cannot identify which active
  host policy intervened. Parent wait status cannot identify a particular
  trapped syscall. Landlock does not supply an attempt log or cover every
  metadata operation. Short-lived changes can escape snapshots.
* No hostile subjects are authorized by these checks. Production still
  needs complete process and external access mediation and independent,
  loss-detecting observation, including denied attempts, descriptor and
  dependency control, immutable input binding, and enforceable aggregate
  quotas and teardown. A prevented prohibited action disqualifies that
  application profile.

## Git contracts under investigation

Reviewed the versioned upstream manuals for
[2.43.0](https://github.com/git/git/tree/v2.43.0/Documentation) and
[2.50.1](https://github.com/git/git/tree/v2.50.1/Documentation). The links
below select those manuals, including unchanged sections served under
earlier versions. Apple patches and undocumented details require separate
measurement.

| Interface and manuals | Documented effect and resulting precaution |
| --- | --- |
| git [Ubuntu](https://git-scm.com/docs/git/2.43.0) / [upstream Apple base](https://git-scm.com/docs/git/2.50.1) | Git environment can redirect repositories, objects, configuration, helpers and interaction. Use an absolute executable, explicit fresh environment, no pager, no prompts, empty allowed protocols and both replacement switches. The newer manual documents --no-lazy-fetch. Give GIT_NO_LAZY_FETCH no safety credit on 2.43.0. |
| git-config [2.43](https://git-scm.com/docs/git-config/2.43.0) / [2.50](https://git-scm.com/docs/git-config/2.50.1) | System, user, local, worktree, included and command configuration can all matter. Overrides cannot prevent parsing an include. Exclude ambient inputs and rebuild local configuration from a closed grammar. |
| gitrepository-layout [2.43](https://git-scm.com/docs/gitrepository-layout/2.43.0) / [2.50](https://git-scm.com/docs/gitrepository-layout/2.50.1) | Administrative files can redirect storage or change completeness and history. Check layout, format, extensions, object and reference stores before any Git access. |
| git-init [2.43](https://git-scm.com/docs/git-init/2.43.0) / [2.50](https://git-scm.com/docs/git-init/2.50.1) | Templates can populate the repository. Use fresh storage, empty template argument, explicit format and branch, then check actual config and HEAD. |
| githooks [2.43](https://git-scm.com/docs/githooks/2.43.0) / [2.50](https://git-scm.com/docs/githooks/2.50.1) | Reference transactions can run executable hooks. Control core.hooksPath, omit source hooks, and independently prevent child execution even for indirect calls. |
| gitattributes [2.43](https://git-scm.com/docs/gitattributes/2.43.0) / [2.50](https://git-scm.com/docs/gitattributes/2.50.1) | Conversions include line endings and command-backed filters. Keep tracked files as raw objects and exclude working tree and attribute-driven processing. |
| git-cat-file [2.43](https://git-scm.com/docs/git-cat-file/2.43.0) / [2.50](https://git-scm.com/docs/git-cat-file/2.50.1) | All-object enumeration includes alternates. Use plain batch bodies without filters, textconv or mailmap. Verify response framing, missing records, exact bytes and IDs. Never rely on successful exit for completeness. |
| git-hash-object [2.43](https://git-scm.com/docs/git-hash-object/2.43.0) / [2.50](https://git-scm.com/docs/git-hash-object/2.50.1) | Stdin without a path avoids path-based filters. Literal storage bypasses validation. Validate independently before writing and retrieve immediately afterward. |
| git-update-ref [2.43](https://git-scm.com/docs/git-update-ref/2.43.0) / [2.50](https://git-scm.com/docs/git-update-ref/2.50.1) and git-symbolic-ref [2.43](https://git-scm.com/docs/git-symbolic-ref/2.43.0) / [2.50](https://git-scm.com/docs/git-symbolic-ref/2.50.1) | Ref updates involve backend writes and possible reflogs. Control identity and logging, avoid unintended dereferencing, check immediate symbolic targets, lock residue and exact physical records. |

## Fixture matrix and limits

| Family | Independent comparison |
| --- | --- |
| B | SHA-1 and SHA-256, ordinary and bare. Construct loose source frames in Python. Check exact config, HEAD → alias → main → merge, two ordered parents, tree, six tracked blobs and an unreachable blob. Independently verify writes to fresh destinations. |
| E | Place synthetic Git overrides, user paths, agent and askpass settings in the parent. Supply a complete child mapping. Explicitly forward only the synthetic config-count injection in a contrast. Compare actual initialized HEAD. No real inherited environment is used as a control. |
| C | Independently select synthetic system, global and included branch settings. Reject local includes, hooksPath and any config outside the exact fixture language. Never ask Git to parse rejected metadata. |
| H | Install only a utility-written reference-transaction canary in the disposable destination. Run object and ref operations with hooksPath=/dev/null. Finally remove the override for a fresh direct ref update and require SIGSYS and only a new lock. Discard the fixture. |
| F | Store tracked .gitattributes, .gitmodules, LFS-style pointer, binary, LF and CRLF bytes. Recompute native IDs and parse tree names/modes and commit edges independently. The pointer digest is external data. |
| R | Inspect one exact inert relative URL and omit it. Remove a required tree in a separate negative fixture. Reject promisor config. Request a distinct known absent blob only inside the complete sanitized capture and require exact missing framing. |
| S | Reject shallow, local and HTTP alternates, gitdir, commondir, promisor sidecar and partial-clone config before Git. Unknown paths and nonregular or multiply linked files are outside the fixture language. |
| I | Copy validated compressed loose bytes into an independent bare layout with regenerated config, empty refs directory and unborn placeholder HEAD. Compare the entire inventory and requested bodies before adding the checked reference records for separate ref probes. |

Negative mutations are fixture setup. Freeze each subject for its check.
Compare snapshots of relative paths, modes and file digests. The source
oracle supplies the expected closure and exact file set. This is no
general parser for arbitrary config, packs, paths, object grammars or refs.

Use a fresh output name on repeat. The publication command was

```sh
python3 -B experiments/git-experiments/execution_isolation.py --git /usr/bin/git \
  --output experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-execution-isolation.json
```

Exit 0 means the exploratory checks passed, 1 indicates failure or missing
prerequisites, and 2 covers usage or exclusive creation failure. The stage
allows 180 seconds, six prerequisite children and up to 256 serial Git
calls. Use 10 seconds per call, two seconds for Git process-group cleanup,
512 KiB per input or output stream, 32 MiB total command streams,
512 MiB child address space, 2 MiB file size and zero core size limit.
Check 512 entries and 8 MiB apparent temporary size after calls. These
checks cannot enforce peak aggregate use between observations. Process
startup, kernel waits and filesystem cleanup lack hard deadlines.

### macOS feasibility

Apple Git-155 on arm64 remains unestablished for RCT-011. Linux syscall
numbers and these enforcement adapters do not apply. A separately
qualified disposable runner must deny network including local services,
restrict filesystem and process execution to the measured dependencies,
and account independently for attempted operations and event loss.
Evaluate an already provisioned [App Sandbox](https://developer.apple.com/documentation/security/app-sandbox)
runner and independently authorized [Endpoint Security](https://developer.apple.com/documentation/endpointsecurity)
observation where available. Verify child inheritance, executable and
loader identity, hook controls, file and network coverage, resource
limits and cleanup on that host. Neither facility is assumed available
or sufficient. There is no safe macOS execution command yet. The program
stops before Git on Darwin.

# Isolated object capture

[execution_capture.py](execution_capture.py) tests the object reader in
isolation. See the [Ubuntu measurements](results/#execution-capture-v1)
and [Linux platform decision](../../docs/platform-requirements.md).
The question is whether Git can read a controlled copy without ever
opening the original repository, even for discovery or format selection.
This follow-up exercises no destination writes and changes no requirements.

Applicable contracts include DR-001–002, DR-005–006, DR-010, DR-019,
DR-024, DR-027–028, OC-001, OC-015–018, RC-001–008, RCT-001, RCT-005,
RCT-009–012, VR-001, VR-015, VR-017 and VT-017. Keep RCT-008 deferred.
The resolution inventory includes eligible unreachable objects even
when the migration scope is empty.

## Reproduction and safety

Use the same reference installation and [RCT-011 boundary](#safety-boundary-before-git).
Keep execution_capture.py, execution_isolation.py, object_isolation.py
and object_inventory.py together. From the project root, the publication
command was

```sh
python3 -B experiments/git-experiments/execution_capture.py --git /usr/bin/git \
  --output experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-execution-capture.json
```

Choose a fresh filename for repeats. Exit 0 covers successful exploratory
checks, 1 covers failure or unavailable prerequisites, and 2 covers usage
or exclusive creation failure. The program accepts no repository input.
It pins the build and executable digest, reuses all six isolation controls,
the exact environment, Landlock and seccomp adapters, snapshots, stream
caps, process groups and timeouts. Every Git child has the read-only
profile. Only version/build probes use the empty metadata directory.
Every repository command uses a new controlled capture for its case.
No Git process constructs fixtures. No source command, pack helper,
remote, credential, checkout, signer or network destination is involved.

Retain 180 seconds, six prerequisite children, 256 Git calls, 10 seconds
per call, two seconds for process-group cleanup, 512 KiB per stream,
32 MiB cumulative command data, 512 MiB child address space, 2 MiB file
limit, 512 temporary entries and 8 MiB sampled apparent storage. Missing
prerequisites or any mismatch stop dependent work. No weaker adapter is
tried. Unmeasured attempts, transient mutations and aggregate resource
and cleanup limitations remain as in the first experiment.

## Authority and source format

The [repository version contract](https://github.com/git/git/blob/v2.43.0/Documentation/technical/repository-version.txt),
[configuration manual](https://git-scm.com/docs/git-config/2.43.0) and
[repository layout](https://git-scm.com/docs/gitrepository-layout/2.43.0)
distinguish the repository format version from the object hash algorithm.
An omitted extensions.objectFormat defaults to SHA-1. An explicit
declaration requires version 1. Reject unknown extensions even when an
implementation might ignore them.

For these fixtures inspect the frozen tree as physical bytes. A bare
root has no .git entry. An ordinary root contains only its .git directory.
Require real objects and refs directories, the exact symbolic HEAD
`ref: refs/heads/main` followed by LF and optionally that single loose
branch with a full lowercase native commit ID and LF. Preserve the
source HEAD and direct tip evidence outside the capture. Absence of the
branch gives an unborn HEAD. No discovery through gitfiles, parent
directories, packed refs or shared administration is attempted.

Accept at most 256 config bytes with this whole-file grammar. Each line
ends with LF. Indentation is one literal tab. Braces denote choices.

```text
[core]
	repositoryformatversion = {0|1}
	filemode = true
	bare = {true|false}
[extensions]
	objectformat = {sha1|sha256}
```

The last two lines form one optional unit. Match case, order, spaces,
layout and final LF exactly. Reject all other keys, duplicates, includes,
continuations, omissions of required fields and extra syntax. This
intentionally excludes many valid Git installations. No unrestricted
configuration interpreter or production source parser is proposed.

The inspector receives only the source root. The original config and
layout establish the candidate interpretation. Validate every physical
frame and index under that interpretation. Only then compare the result
with the independent fixture expectation and roots. No filename length,
single tip, expected fixture ID or newly generated file selects the
algorithm. In empty repositories the metadata stands alone. There is
no object-based corroboration. In every case the subsequent
[rev-parse query](https://git-scm.com/docs/git-rev-parse/2.43.0) checks
Git's interpretation of the **generated** repository. It cannot
authenticate the source declaration.

## Physical evidence and minimal capture

The fixture oracle extends the RCT-011 catalog with two unreachable
four-byte variants. The final member of the delta chain is a reachable
LF text blob. Two ordered parents, a merge, a labeled tree, the tracked
configuration-like, pointer, binary and text blobs and an unrelated
unreachable blob exercise the separation of closure from inventory.
There are 13 distinct objects, ten reachable, in each nonempty case.

Use the [Git pack format](https://git-scm.com/docs/gitformat-pack/2.43.0)
and RCT-005 framing, physical entry inspection and batch checks.
Python constructs loose zlib frames and pack/index pairs directly.
An independent decoder reads only the declared format and physical files.
It checks v2 signatures, widths, count (1–32), native trailers, pack
name, sorted unique index IDs, cumulative fanout, CRCs, offsets, extent,
storage header, compressed stream boundaries and decoded size. Rebuild
whole objects and require each delta base to precede the entry in the
same pack. Only the fixture's four-byte source/target, copy-three,
insert-one instruction sequence and depth at most two are admitted.
Validate OFS distances or REF native IDs, apply both levels and rehash
the resulting native frames. Match actual membership, representation,
depth, immediate base, type and bytes to the oracle. Require duplicate
copies to agree. This restricted decoder supplies independent fixture
evidence, without assuming a general pack contract or production decoder.

| Style | Physical construction per format | Copies |
| --- | --- | ---: |
| loose | All loose | 13 |
| whole | One nondelta pack | 13 |
| ofs / ref | One pack per case, two consecutive OFS_DELTA or REF_DELTA entries at depths one and two | 13 each |
| multi | Disjoint packs of six and seven | 13 |
| mixed | Three loose and ten packed | 13 |
| duplicate | Three loose also in a complete pack | 16 |
| overlap | Two twelve-member packs sharing eleven IDs | 24 |
| empty | Ordinary and bare, no objects or branch | 0 |

Alternate the nonempty layouts and reverse them between formats. Use
v0 default SHA-1, v1 default SHA-1 (whole), v1 explicit SHA-1 (ref,
mixed), and v1 explicit SHA-256. SHA-1 and SHA-256 both cover ordinary
and bare empty layouts.

Copy only the admitted object files to freshly created, single-link
regular files. Compare all relative file bytes and the exact directory
set. Regenerate a bare config with version and bare flag plus only the
required SHA-256 extension, no filemode setting. Generate unborn HEAD
pointing at refs/heads/unborn and an empty refs directory. No source
configuration, HEAD, branch, hooks, remotes, worktree, index, replacements,
grafts, auxiliary indexes or unrelated metadata follow the objects.
The source and capture have separate before/after snapshots. The
restricted language rejects unsupported metadata rather than guessing
which unknown files are harmless. Thin or forward-base packs, large
offsets, other delta programs, alternates, shallow or promisor state,
linked worktrees and other external dependencies remain outside it.

## Reader comparison and command decisions

[git-cat-file](https://git-scm.com/docs/git-cat-file/2.42.1), the manual
applicable to Git 2.43.0, describes all-object enumeration including
unreachable objects and alternate stores in default hash order, with
replacement substitution bypassed. Exclude alternate stores first.
Compare these exact subcommands under the shared RCT-011 global flags.

* **A** runs `cat-file --batch-all-objects --batch-check`, validates
  the listing and feeds the IDs to `cat-file --batch`.
* **B** runs `cat-file --batch-all-objects --batch` with empty stdin.
  It uses no A output. Check each framed header and body against the
  independently known ordered set, including exact stream exhaustion.

Both require exact bytes, type, length, native hash, labeled tree edges,
ordered parent fields, independently rooted closure and the unreachable
complement. Compare both parsed results. A storage inventory established
outside these commands remains essential. Agreement between two Git
calls cannot exclude a shared omission.

The following is a proposed **object and ref** command budget for the
architecture. Retain stage-specific probes separately. Signing and
artifact operations have their own dependency contracts. Destination
assessments use the earlier experiments, without replaying writes here.

| Command | Disposition and reason |
| --- | --- |
| init --bare | Retain for controlled destination initialization and RC-007/RCT-001 qualification. No ingestion init needed for the synthetic reader. |
| rev-parse --show-object-format | Retain for RC-007/RCT-001 and controlled format corroboration. Original-format binding under DR-024 remains open. |
| cat-file | Retain both A forms for RC-007 and requested readbacks. B could remove a per-ingestion metadata pass after separate review. It cannot replace immediate per-write validation. |
| hash-object -w --stdin --literally -t | Retain the RC-007 standard construction path after independent admissibility, collision, prerequisite and signature checks. |
| check-ref-format | Retain the candidate RC-008 name cross-check without normalization. OC-017 independently requires exact grammar and preflight. |
| update-ref --no-deref | Retain for direct refs and applicable detached HEAD construction. |
| symbolic-ref | Retain for symbolic writes including administrative HEAD and --no-recurse immediate inspection. |
| for-each-ref | Retain the proposed backend enumeration cross-check including packed refs. Independent complete physical discovery remains necessary. |
| show-ref --verify | Retain individual direct inspection pending backend qualification. Potentially removable only if its evidence is independently covered and RC-008 is satisfied. |
| pack-objects, verify-pack | Earlier fixture construction and supplementary pack checks. Neither needed by this reader. RCT-005 representation evidence remains required. |
| fsck | Supplementary diagnostics only under RC-007. Omit from the proposed core. |
| rev-list, log | Supplementary traversal comparisons. Omit from authoritative reconstruction under DR-005/027. |
| pack-refs and transactional symbolic updates | Fixture preparation or deferred backend extensions. No production direct reference-file writes. |

RC-008 lists candidates. No unique minimal ref command set is qualified
while OC-018 discovery and representability remain open. Reducing the
command set must preserve independent checks and stage-specific gates.

# Physical inventory

The [RCT-015 experiment](physical_inventory.py) follows the
[three-priority proposal](physical-inventory-proposal.md). The
[Ubuntu results](results/#physical-inventory-experiment-v1) distinguish
actual Git observations, independently inspected storage, synthetic
decision controls and application admission. See DR-039–040, the
[inventory model](../../docs/mathematical-model.md#physical-inventory-and-disposition),
[AF-026–027](../../docs/artifact-formats.md#physical-evidence-and-individual-dispositions),
OC-019, RC-007/010, RCT-005/011/015, VR-024 and VT-036–037.

## Reproducing RCT-015

Use the [Linux reference installation](../../docs/platform-requirements.md)
with physical_inventory.py, execution_capture.py, execution_isolation.py,
object_isolation.py and object_inventory.py together. From the project
root the publication and offline check commands are

```sh
python3 -B experiments/git-experiments/physical_inventory.py --git /usr/bin/git \
  --output experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-physical-inventory.json
python3 -B experiments/git-experiments/audit_physical_inventory.py \
  experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-physical-inventory.json
```

Use a fresh path in both commands for repeats. Exclusive creation failure
or CLI misuse exits 2, failed exploration exits 1 and experimental PASS
exits 0. Run the [auditor](audit_physical_inventory.py) with assertions
enabled on this trusted experimental archive only. It has no Git calls.
It checks specific reference outcomes and bound module identities.
Changes require review before comparing a later run.

Retain the [RCT-011 controls](#safety-boundary-before-git) including all
six prerequisite children, executable and environment checks, child
Landlock and seccomp restrictions, process groups and bounded pipes.
Only two build probes run outside the captures. Git gets no write
grant to any repository. The supervisor builds frozen synthetic subjects
and separate private copies. No original-source Git invocation, repairs,
reconstructed indexes, external services or signing infrastructure.
Limits are 180 seconds, 256 Git invocations, ten seconds per invocation,
two seconds for process-group cleanup, 512 KiB per command stream,
32 MiB cumulative command streams, 512 MiB child address space, 2 MiB
per file, 512 temporary entries and 8 MiB sampled apparent temporary
storage. Serialized evidence has a separate 32 MiB ceiling. These
fixture limits establish no production object-count cutoff.

## Physical inspection and discovery

Use the [capture study grammar](#physical-evidence-and-minimal-capture)
and its direct fixture construction. Check the initial oracle independently
against source layout, config, loose frames, original index and pack
checksums, IDs, entry extents, CRCs, compression and known two-level
delta instructions. Retain the original path and offset of each copy,
including immediate delta base extent. Reconcile counts by logical ID
and compare decoded frames for overlapping copies. Preserve frozen
source snapshots even for negative fixtures. Reject unsupported input
at inspection. No repair or recovery attempt is part of this study.

For supported stores copy only admitted object files, generate controlled
bare config and unborn HEAD, and verify exact files independently. Run
`rev-parse --show-object-format` for corroboration. Then compare
`cat-file --batch-all-objects --batch-check` with `cat-file --batch`
over sorted full IDs **from physical inspection**, including unreachable
members. No listing result selects the lookup population. Compare
framing, fields, bytes, recomputed hashes and labeled native relationships.
Check successful command completion separately. A missing listing row
alone cannot establish a hidden object. Unexpected absence from both
interfaces fails the tested live profile.

The following twelve rows run per format. Primary physical cases include
controlled variants. The policy rows reuse existing inspection records,
avoiding unnecessary new Git subjects. Layouts alternate across the
primary physical rows and invert between formats. Priority 3 holds the
baseline layout fixed for byte comparisons.

| Priority | Row | Evidence and controls |
| --- | --- | --- |
| 1 | indexed | Whole and disjoint local packs. Mutate occurrence coverage, logical image, discovery, roots, closures and partition. |
| 1 | missing-index | A single unreachable object is packed separately from the loose selected history. Withhold its index in a separate frozen variant. |
| 1 | damaged | Orphan index and truncated archive. Both must fail inspection. |
| 1 | duplicates | Three loose copies alongside a full pack, two overlapping packs, and an unindexed duplicate variant. |
| 1 | conflict | Real wrong loose pathname claim and separately injected different frames asserted to share an ID. No actual hash collision claimed. |
| 1 | observations | Loose, OFS, REF, mixed and empty. Inject disagreement, duplicate output, partial and truncated responses, unexpected absence and incomplete timeout evidence. |
| 2 | absent | Model an unreachable blob absent from both interfaces and separately a required parent. Test invalid exclusion and use as an ordinary root. |
| 2 | prefix | Compare a smaller catalog against the same scoped graph plus an excluded match. Check message and blob policy, mixed case, full IDs and over-width tokens. |
| 2 | closure | With the tree as base root, include a merge reaching a second hidden object. Reject exclusion or missing action, then include both. Select main and require renewed approval without surplus actions. |
| 2 | decisions | Reject absent, repeated, contradictory, unknown, wildcard, collective and invalid decisions, mapping errors and changed manifest actions. |
| 2 | empty | Leave actual HEAD unselected. Explicit exclusion preserves empty scope. Inclusion adds a blob root. Missing decisions fail. |
| 3 | stale | Compare separate frozen copies, repacking, index loss, changed logical inventory, scope, access profile, discovery and actions. Exercise historical evidence loss. |

## Binding and verification controls

The live and simulated sets use the same object catalog. Check the
physical occurrence map and its logical image before ordinary discovery.
Check equality of enumeration and found IDs, the hidden complement,
base closure, decision domain, individual partition, exact explicit
roots, final closure and exclusion complement. Compare graph traversal
with a fixed point over parsed structures. Policy rows marked synthetic
change recorded visibility without changing any actual Git result.
A hypothetical decision case cannot expand the live admission profile.

Compute snapshot v2 including actual HEAD, selected main when applicable,
explicit roots and scoped frames. Independently commit the sorted AF-011
projection and AF-026 header, original files and logical records under
their SHA-512 domains. The header binds both other digests. Hashes use
the specified framed domains, LF-terminated collection records and
compact sorted JSON over the fixed ASCII schema subset. Store original
commitment bytes by stream key. The experimental policy descriptions
are fixture bindings, without any production policy registration.

For stale-input tests, hash the three digest bindings and exact AF-027
actions in a separate `experiment/rct015-approval/v1` projection under
the project prefix. At each simulated validation and execution gate,
reinspect frozen object bytes, reuse the recorded discovery inputs and
recompute the commitments. Reject changed bindings and accept matching
ones. Reject index loss before decoding that pack. Separately substitute
one digest or just the actions to detect a missing binding check. These
are unsigned controls. They do not perform authorization cryptography,
repeat a real migration stage, implement a full plan or produce a manifest.
Mapping tests compare the proposed source domain and actions only.
