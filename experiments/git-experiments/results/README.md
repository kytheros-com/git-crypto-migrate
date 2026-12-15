# Object storage observations

Keep one UTF-8 JSON document per actual run, including useful failures.
Choose an operator-controlled name like
`ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0.json`. Append `-run02`, `-run03`
and so on for repeats. A provisional machine/run name can be renamed after
checking the recorded version. Preserve the bytes and review paths and
diagnostics before sharing. Compare program digests before comparing builds.
No result is authenticated or intended to implement AF-025.

## object-storage-v1

Keys are sorted lexically, arrays retain execution order, indentation is two
spaces and the file ends with LF. Byte strings and SHA-512 digests use
lowercase hex. Lengths count bytes. Times are ISO 8601 UTC.

- The root contains start and completion times, system, release, architecture
  (`machine`), optional Linux distribution, Python implementation and version,
  program SHA-512, resolved Git path, initial and final executable SHA-512,
  version and optional build output, reference manuals, environment, limits,
  limitations, metadata tests, formats and aggregate outcome. Substitute the
  temporary root for `<root>` and add `repository_environment` for repository
  calls. Initialization stdout hashes include the actual transient path.
- Each format records requested and observed names, missing ID when reached,
  tests and outcome. Test IDs are local to their enclosing section.
  `references` identifies the experimental requirements. Synthetic tests
  record the input hex, expected fixture name and parser rejection.
- Subprocess tests include full argv, expected and observed status, stdout
  length and SHA-512, stderr length and any diagnostic text. Null expected
  status allows any normal exit. Other null values indicate unavailable
  observations. Failed captures may describe partial streams or a killed
  child. Missing later tests were never reached. See the enclosing diagnostic
  or first failed test. FAIL indicates a mismatch, UNAVAILABLE indicates
  inability to evaluate, and PASS requires all mandatory checks in scope.
  Optional build metadata can be UNAVAILABLE. An unsupported option can
  appear as FAIL if Git's diagnostic is unrecognized.
- For each `write/NAME`, decode `payload_hex` and recompute the ID using
  [the fixture recipe](../). Compare with `expected_id` and `observed_id`.
  The reference test lists the empty and binary answers in that order.
- For each batch concatenate records in `requests` order, preserving repeats.
  Encode ASCII expected ID, space, kind, space, decimal length, LF, payload
  bytes and LF. For `missing` use only ASCII missing ID, space, `missing`
  and LF. Compare `expected_length` and `expected_sha512` with
  `stdout_length` and `stdout_sha512`. The `exact` flag records direct
  byte equality. Negative batches also store both complete streams in hex.

## object-nonconformance-v1

Use the same file conventions with `-nonconformance` before any run suffix.
Keep the original storage reports separately. This experimental schema uses
the same sorted JSON, hex, SHA-512 and UTC conventions. Compare program
digests and executable metadata before interpreting cross-build differences.

- Root metadata includes the environment, limits, references and metadata
  commands. Each `formats` member contains the named prerequisite catalog
  and a fixture array. Follow `needs` recursively. The ordered relationships
  use array positions, including duplicates. For malformed fixtures they
  describe the intended construction before damage, without asserting that
  a valid edge survives. The payload hex is authoritative.
- `commands` maps operation names to argv, exact stdin, stdout and stderr
  hex, observed status, output lengths and digests. Each fixture runs init,
  format, bare and empty checks, prerequisite writes and reads, baseline,
  fixture write and read, fsck and structural queries in that order.
  A signal, timeout or overflow can leave partial streams. Absent operations
  were not reached. Null metadata indicates unavailable evidence.
- `execution` tracks the harness and controls. PASS permits a characterized
  rejection or differing diagnostic view. Required comparison errors,
  failed controls, malformed successful responses and resource failures
  propagate FAIL. Check the failed fixture's diagnostic and raw command data.
- Inspect `storage`, `identifier`, `retrieval` and individual comparisons
  independently. Recompute the ID and expected batch bytes as in v1 above.
  Rejected writes leave dependent observations unavailable.
- `views` gives expected bytes and per-interface results. `structural`
  summarizes only tested relationships. A mismatch gives different, no
  successful view gives unavailable, partial evidence gives insufficient,
  and complete observed agreement gives established. Ordered mode comparisons
  in `ordered_fields` use original spelling. The whole rendered comparison
  uses six-digit numeric spelling, so padding can differ independently.
- `baseline` separates prerequisite diagnostics from fixture `fsck`.
  Findings identify recognizable diagnostic names and label reachability,
  root-associated and other lines heuristically. Inspect the command streams
  for exact context. Null diagnostic means no name recognized.
- `rule`, `recipe` and `disposition` describe the frozen application decision.
  Generic block entries give specific structural or semantic reasons in
  the recipe. `candidate` and `question` retain the experimental assessment
  and open review issue. No outcome grants RCT-004 qualification.

## tag-dereferencing-v1

Use a separate `-tag-dereferencing.json` file per environment with the same
metadata, lossless command encoding and repeat conventions as above.
[Experiment and reference manuals](../#annotated-tag-dereferencing).

Within each format, fixtures list objects from empty tree to outer tag.
Array index i identifies `write/i` and `read/i`. Each expected batch digest
covers the header, counted payload and final delimiter. `immediate` names
the penultimate object. Compare `header_id`, `declared_type`, `actual_type`
and `valid_type` separately. `physical_endpoint` is the constructed commit,
even when a type conflict prevents Git from peeling to it.

The `views` keys match command names. `star`, `headers` and `peel` store
expected byte alternatives and every matching label. Coincident alternatives
give no evidence to distinguish them. Each `walk/i` compares a traversal from
tag i against the expected ID collection. `walks_match` requires all such
comparisons. Raw streams remain authoritative for rejected commands.

Execution PASS accepts either measured starred behavior and either literal
or lowercase header projection. A05 also permits diagnostic rejection of
the starred, peel and traversal queries. Inspect each view to distinguish
those outcomes. Unexpected responses, failed physical comparisons or
resource failures propagate FAIL. No outcome changes admission policy.

## Object inventory

[Ubuntu 24.04.5 VM, Git 2.43.0](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-object-inventory.json)
ran [object_inventory.py](../#complete-object-inventory) in both formats.
All trials agreed on expected and observed counts, type, size, bytes,
recomputed IDs, multiplicity and the independent 11-object reachable set.
Counts below are per format. Pack sizes count members before deduplication.

| Trial | Loose | Pack sizes | Expected / returned | Unreachable |
|---|---:|---:|---:|---:|
| S01 | 19 | none | 19 / 19 | 8 |
| S02 | 0 | 19 | 19 / 19 | 8 |
| S03 | 2 | 17 | 19 / 19 | 8 |
| S04 OFS_DELTA | 0 | 19 | 19 / 19 | 8 |
| S05 REF_DELTA | 0 | 19 | 19 / 19 | 8 |
| S06 | 2 | 19 | 19 / 19 | 8 |
| S07 | 2 | 18 + 18 | 19 / 19 | 8 |
| S08 T01 leading zero | 0 | 21 | 21 / 21 | 10 |
| S08 T05 duplicate name | 0 | 22 | 22 / 22 | 11 |
| S08 C01 repeated parent | 0 | 23 | 23 / 23 | 12 |
| S08 C02 missing author | 0 | 21 | 21 / 21 | 10 |
| S08 A01 nested tag without tagger | 0 | 23 | 23 / 23 | 12 |

S02 had no deltas despite allowing offsets. S04 and S05 each had five
depth-one deltas covering reachable and unreachable variants. All variants
except the base were deltas. SHA-1 used reachable variant2 and SHA-256 used
unreachable variant5, including as a base for reachable data. Native widths
were 20 and 32 bytes respectively. S06 doubled variant0 and variant5. S07
had two single, fifteen double and two triple representations (the same
two variants also loose). Each ID appeared once. Git's batch output does
not identify which copy served a read. S01 and S02 isolate the same data.

Each S08 trial added one historical case and its prerequisites to the
canonical catalog. All five packed and survived exactly, matching the
earlier RCT-004 bytes. The 972 batch records per format include repeats.

### Reading object-inventory-v1

`formats[format].objects` is a shared dictionary keyed by independent ID.
Use each scenario's `expected_multiplicity` keys for its logical set.
`edges` retains immediate relationships including repeats. Compare
`expected_loose` and `expected_packs` with `loose` and each pack's
`entries`. Entry header hex includes any encoded base. Compare `order`
with the expected keys and `walked` with `reachable`.

Command stdin, stdout, stderr and object payload_sha512 refer to a single
lossless stream table. For example, with the loaded result in `report`,

```python
import base64, hashlib, zlib
key = report["formats"]["sha256"]["scenarios"]["S04"]["commands"]["repeat"]["stdout"]
raw = zlib.decompress(base64.b64decode(report["streams"][key], validate=True))
assert hashlib.sha512(raw).hexdigest() == key
```

`negative_checks` lists rejected synthetic inventory, batch and entry
responses. Execution PASS can coexist with an unestablished delta or
diagnosed historical pack rejection. Check `candidate`, `acceptance`,
`delta`, `physical`, `inventory`, `retrieval` and `reachability` where
applicable. Missing downstream fields give no coverage. Unexpected errors
fail execution and retain diagnostics. Agreement concerns these fixtures
only. Apple Git replication and broader interoperability remain open.

## Reference state

[Ubuntu 24.04.5 VM, Git 2.43.0](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-state.json)
completed the [RCT-006 experiment](../#direct-and-symbolic-reference-state)
with 30 fixtures per format and 30 synthetic negative checks across the
two formats. SHA-1 and SHA-256 agreed at every measured depth.

| Complete observation through this many edges | Named start | HEAD start |
| --- | ---: | ---: |
| Git construction and loose bytes | 10 | 10 |
| symbolic-ref --no-recurse and independent reconstruction | 10 | 10 |
| symbolic-ref recursion to terminal name | 4 | 4 |
| show-ref --verify and rev-parse --verify to native ID | 4 | 4 |
| for-each-ref covering the ordinary named set only | 4 | 5 |
| show-ref --head covering the full set | 4 | 4 |

Ten is the testing ceiling. The fifth HEAD edge leaves four ordinary
aliases. Default for-each-ref excludes HEAD, so all named refs still
appear at that depth. Each physically present named ref with five or
more remaining edges disappeared silently from successful enumeration.
At D10 six names were missing for a named start and five for a HEAD
start. The explicit show-ref --head list omitted every unresolved
name including HEAD itself.

All R01–R09 and D00 controls agreed. Shared tips kept separate names.
Default update-ref through the control alias changed main. With --no-deref
it replaced only the alias. Both direct and absent names gave quiet
symbolic-ref status 1 with empty streams. A successful show-ref check
distinguished known direct names. At excessive depth recursive symbolic-ref
reported "No such ref" with status 128 despite the verified loose files.
Both ID queries also returned 128. The show-ref manual describes status
1 for failed verification, so keep this observed error path separate.

For multi-hop aliases that appeared, symref gave the terminal name.
In R09 the immediate HEAD target was alias-a, whose own immediate target
was alias-b. Both aliases displayed main and resolved to C. Reconstruct
edges by querying each known name individually with --no-recurse and
checking direct tips separately. Direct annotated tag tips remained the
inner or outer tag. Only the explicit peel control requested C.

The tested combined profile established depths 1–4. Depths 5–8 remain
blocked despite intact bytes and successful single-hop reconstruction.
Depths 9–10 independently exceed OC-015. No formal qualification follows.
Open issues include portability of the recursion limit, precise multi-hop
format semantics, vendor options and complete physical discovery.

### Reading reference-state-v1

Each format has an object dictionary, scenarios and successful depth
lists. The expected graph separates named records and head. Keys preserve
the exact ASCII fixture names. Compare physical_hex and views with each
record. The physical_type comes from the verified catalog at the
independently reconstructed ID. The recursive, show and rev scenario
arrays list rejected names. Enumeration records matching interpretations
and omissions. A single edge matches both immediate and terminal.
The supplemental show_head_omitted field includes administrative HEAD
when absent. Coverage requires ordinary enumeration, single-hop recovery
and recursive name and ID checks. Candidate additionally enforces eight.
Execution PASS allows diagnosed depth limitations. Inspect raw commands
using the [stream decoding example](#object-inventory) with a reference
scenario and command key such as `D05-head` and `recursive/HEAD`.

## Reference representation

[Ubuntu 24.04.5 VM, Git 2.43.0](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-representation.json)
completed the [RCT-007 investigation](../#head-and-exact-reference-representations).
Both formats agreed. All 88 repositories and 30 synthetic rejection
checks completed successfully across 4,360 Git invocations.

| Independent repositories per format | Exact candidates | Blocked candidates |
| --- | ---: | ---: |
| H01–07 | 7 | 0 |
| P01–06 including three HEAD variants | 8 | 0 |
| N01–07 including five separate alias and five packing cases | 16 | 0 |
| C01–04, both orders | 8 | 4 |
| E, invalid inputs grouped in one repository | 0 | 1 |
| Total | 39 | 5 |

### HEAD and storage

Physical symbolic HEAD contained ASCII `ref: `, the full name and one LF.
H01 named refs/heads/main at C. H02 named refs/heads/alias, which named
main at C. H03 and H04 contained C's lowercase native ID and LF. H03
left main at P and H04 had no ordinary names. All four resolved to commits.

H05 had no objects or ordinary names. H06 retained future at P and nested
at the outer tag. Both named absent main. H07 switched from missing main
to missing future without creating either. Quiet rev-parse and show-ref
verification returned 1 for unborn HEAD. The immediate symbolic query
succeeded, while both direct and missing branch queries returned 1 from
quiet symbolic-ref. Ordinary enumeration omitted HEAD throughout.
show-ref --head added resolved HEAD and omitted unborn HEAD.

P01 had eight loose names. Packing moved six direct records into byte
order under the peeled, fully-peeled and sorted traits. The local alias,
remote HEAD and administrative HEAD stayed loose. Inner and outer retained
different tag IDs and both caret lines gave C. The outer object's immediate
edge remained inner. The lightweight tag at C had no caret line.
P03 added two loose names. P04 retained packed main at P beneath loose
main at C. Enumeration gave one main, and alias and HEAD resolved to C.
P05 retained all six overlapping direct copies without duplicate vertices.
P06 resolved HEAD through alias to P, detached to C or named future
absent from both stores, depending on the fixture.

### Exact names and conflicts

The temporary device matched ext4 in Linux mountinfo. Pathconf reported
255 for NAME_MAX and 4096 for PATH_MAX. These are interface limits, not
measured Git maxima. Exclusive creation preserved distinct contents and
directory-entry bytes in both orders for Alpha/alpha, UTF-8 café with
suffixes c3a9 and 65cc81, and names containing isolated 80 and ff bytes.
Git preserved nested ASCII, UTF-8 and non-UTF-8 bytes through loose
creation, enumeration, lookup, immediate symbolic targets and packing.

Case and Unicode pairs retained both IDs in either order, even with the
first packed. C05 had no collision to investigate. For topic and topic/sub
the second update returned 128 in all four arrangements per format.
The first survived unchanged and the requested pair remains blocked.
Packing provided no exception to OCV-012.

Per format the independent checker agreed with Git on 29 distinct valid
and 25 distinct invalid arguments. NUL failed only the independent check
because argv cannot carry it. All 15 confined invalid writes returned 128
and left the baseline intact. Valid refs/stash, refs/replace/test and
outside/topic failed namespace admission. refs/notes/test requires a
commit and remains subject to the structural-only policy.

### Reading reference-representation-v1

Within each format, objects are keyed by native ID. Each scenario lists
ordered commands. Decode argv_hex element by element. Resolve stdin,
stdout, stderr and payload_sha512 through streams by base64 decoding
then zlib decompression and checking SHA-512. Snapshot command_start is
a zero-based index. Names, immediate targets and physical bytes are hex.
Native IDs use their ordinary lowercase spelling. Expected and enumerated
maps pair endpoint IDs with native types. Null endpoints represent absence.
Queries separate symbolic targets, existence and ID lookup. Packed records
are in file order. The raw header includes a trailing space before LF.
The failed pair snapshot compares against both intended names. The next
snapshot independently checks preservation of the original state.

Execution PASS includes expected negative outcomes. Candidate exact is
limited to the measured graph and storage. Git 2.43.0 provided neither
the newer backend query nor root enumeration in this profile. Layout
supports the files inference. Other filesystems, Apple Git, complete
physical discovery and destination preflight remain open. No formal
qualification or authorization follows.

## Unicode reference supplement

The [Ubuntu Git 2.43.0 run](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-unicode.json)
completed 1,134 commands across 24 repositories on the temporary ext4
volume. Both configuration keys were absent immediately after every init.
core.ignoreCase stayed absent throughout.

| core.precomposeUnicode after setup | SHA-1 exact | SHA-256 exact | Byte changes after packing |
| --- | ---: | ---: | ---: |
| Absent | 4/4 | 4/4 | 0 |
| true | 4/4 | 4/4 | 0 |
| false | 4/4 | 4/4 | 0 |

After the ASCII prefix `refs/heads/`, the two byte sequences were
`63 61 66 c3 a9` and `63 61 66 65 cc 81`. Each survived unchanged in
writer argv, the loose directory entry, the physical alias target,
ordinary enumeration, the nonrecursive target query and the packed
direct record. Aliases stayed loose. With one name present, only that
spelling resolved before and after packing. With both present, each
resolved to its assigned commit in both creation orders. Direct directory
reads and single-file lookups outside Git gave the same spelling and
lookup distinctions. No additional Git transformation was observable on
this VM. The result leaves macOS and other storage environments open.

In reference-unicode-v1, see initialized and effective for configuration,
writers for argument comparisons, snapshots for each stage and unchanged
for loose versus packed comparisons. compared_to_initialized compares
each explicit setting with the corresponding default case. Equality alone
can include a shared mismatch. Inspect candidate and the individual
checks as well. single_file_controls and matches_filesystem separate
filesystem observations from Git queries. Byte names and targets use hex.
The [recipe](../#unicode-reference-supplement) retains the RCT-007
evidence encoding and experimental scope.

## Unicode symbolic resolution

### Committed MacBook evidence

At `d52a9a90482fe2b026eb8c64c658b0e951471c8536be7480d770458e160e59c7`
the [primary MacBook experiment](macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-representation.json)
completed. The [Unicode supplement](macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-unicode.json)
failed in false/C02-0 and false/C02-1 under both object formats.
The original FAIL results stand.

Single-file controls preserved either spelling as created and allowed
both paths to open the file. In the paired Git cases, initialized settings
and explicit true yielded the precomposed spelling in the single direct
entry and both physical alias targets. Explicit false retained the first
entry spelling in either order. The second write changed its ID from P
to C. Both requested alias targets survived byte-for-byte. The second
target had no exact direct vertex even when loose lookup returned C.

After ordinary pruning with false, packed-refs held the first spelling at
C. The physical alias files remained unchanged. Successful enumeration
listed that direct name and alias0 and omitted alias1. The second direct
spelling missed in both rev-parse and show-ref. For alias1 rev-parse
returned status 1, empty stdout and the following single line with LF.

```text
warning: ignoring dangling symref refs/heads/alias1
```

The original lookup check stopped there. All four archived tuples passed
the successor's diagnostic check in a separate replay using the recorded
transition. This checks parsing only. The original observations lack the
new per-path file identity checks, the retained stage and post-pruning
symbolic queries and show-ref verification for alias1. The MacBook
follow-up remains pending. These pairs remain blocked under OC-017.

### Ubuntu follow-up

The [Git 2.43.0 run](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-unicode-followup.json)
completed 2,370 Git commands and 18 synthetic rejection controls. Per
format all six five-stage cases and six fresh four-stage controls were
exact. The 108 snapshots across both formats agreed with their models.

On the temporary ext4 volume the second spelling missed until created.
Both entries then retained distinct P and C tips. Both symbolic readers
returned the requested targets. The retained stage had two loose direct
entries and two identical packed tips. Pruning left both direct tips in
packed storage only. Both symbolic files retained their original bytes
throughout packing. Enumeration included both aliases, native lookup
returned the corresponding commits and verification succeeded. Every
common stage matched its fresh control. No dangling warning occurred here.

### Reading reference-unicode-followup-v1

Use the [follow-up recipe](../#unicode-symbolic-resolution) and the
reference-representation stream encoding. Scenarios ending in -fresh
skip the retained stage. pruning_controls compares common snapshots
without their command offsets. In each snapshot, path_to_entry maps
readable loose paths to actual directory entries. targets and
expected_targets distinguish physical bytes from requested edges.
physical_tips and packed contain native IDs. omitted_symbolic records
missing aliases from successful enumeration. reader_commands indexes
the four individual command records per name. queries separates the
physical lookup situation, immediate and recursive output, rev-parse
result and show-ref status. Compare each with expected. The filesystem
alias label establishes alternate path access without attributing every
Git lookup to a particular internal code path. PASS describes execution
only. This investigation leaves qualification and preflight open.

### Unicode reader correction and v2 results

The [v2 Ubuntu result](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-unicode-followup-v2.json)
preserves the earlier v1 result under its original identity. The v1
follow-up inferred a native endpoint from a differently spelled packed
record. It would have rejected a recorded Apple Git response. The derived
exists field in the old supplement came from show-ref. Reading that field
alone obscured the disagreement.

#### Archived MacBook replay

The [original supplement](macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-unicode.json)
contains the following responses to the identical full argument
`refs/heads/cafe` followed by hex `cc81`. Both output streams were empty
for each command. The single packed tip was the spelling ending in hex
`c3a9`, at C. The decomposed name was absent from ordinary enumeration.

| Command | Status | Observation |
| --- | ---: | --- |
| `rev-parse --verify --quiet --end-of-options NAME` | 1 | No native ID returned |
| `show-ref --verify --quiet NAME` | 0 | Verification succeeded |

The split occurred after pruning in both formats, initialized defaults and
explicit true, and both C02 orders (eight cases). Both single-name cases
N03 and N04 showed the same split under those settings (eight more).
The four false/C02 warnings were separate. The archived harness stopped
after rev-parse in each, leaving no alias1 show-ref response to replay.

The digest-pinned replay validated 96 configuration reads, 84 ordinary
enumerations, 240 revision lookups, 236 verifications and 64 immediate
symbolic reads across all 24 original scenarios. In archive_replay,
paired, single and dangling list events with zero-based command indexes.
These are archived responses. The earlier failure dispositions stand.

A separate review of the [primary MacBook evidence](macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-representation.json)
also found the status split in C04-C02-0 at the first packed step in
both formats. That record points to P before the second write, without
the supplement's configuration reads. It lies outside the v2 exception
and the supplement replay counts. The evidence does not identify the
internal cause. A successful quiet verification supplies no native ID
and cannot establish a byte-exact named vertex under OC-017.

#### Live Ubuntu run

All 24 repositories and 108 snapshots passed on Git 2.43.0. Both formats
had 12 exact candidates. All 12 comparisons between retained and fresh
tracks matched. None differed or remained incomplete. There were no live
reader splits or dangling warnings. The run retained 2,370 Git invocations
and 51 distinct compressed streams. The synthetic checks included the
original 18 rejection controls and 52 additional rejections, plus positive
controls for agreement, disagreement, dangling warnings and track reporting.

See the [v2 recipe](../#independent-unicode-readers-in-v2) for report
semantics. In queries, exact_vertex, lookup_path, physical_target,
nonrecursive, recursive, enumerated_oid, resolved and verified preserve
distinct observations. A null resolved value cannot acquire an ID through
verification. The MacBook v2 run remains open, including the retained
stage, repeatability across pruning tracks and the readers never reached
by the original failed cases. No qualification or policy change follows.

#### Live MacBook v2 run

The [Apple Git 2.50.1 report](macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-unicode-followup-v2.json)
closes the live question above. Rechecking SHA-512 over decompressed
streams, counting command rows (including metadata), comparing shared
snapshots without command offsets and pairing raw responses by
reader_commands gives 2,394 calls, 24 scenarios, 108 snapshots and
12 matched pruning pairs (zero differing or incomplete). Execution
passed. All 24 candidates were blocked, none exact. Historical failures
and archive replay dispositions stand.

With precomposition disabled, the second write left C accessible through
both direct spellings but only the first spelling was a directory entry.
Alias1 named the second spelling. Retaining loose directs preserved
accidental resolution to C even with packed storage present. Pruning
removed that pathname access. In both orders and formats, on both tracks,
the unchanged loose alias1 then disappeared from ordinary enumeration.
In all eight cases rev-parse failed with a dangling warning and quiet
verification failed. Both symbolic-ref modes returned status zero and
the exact stored target plus LF despite the absent terminal direct name.
Following a symbolic chain to a name does not prove object resolution.

With default or true, the pruned direct inventory contained only the
precomposed spelling at C. For the decomposed argument in all 16 such
snapshots, quiet rev-parse --verify returned 1 while quiet show-ref
--verify returned 0. Both streams were empty for both readers. Verification
therefore supplied neither a native ID nor evidence of exact membership.
The two aliases named the precomposed spelling. Path equivalence and
spelling changes are observable, but the data cannot locate normalization
inside Git or attribute the split to a particular internal lookup path.

## Physical reference discovery

[Ubuntu 24.04.5 VM, Git 2.43.0](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-discovery.json)
passed RCT-009 **experimental execution** with 4,892 Git calls, 297
distinct streams and 20 controls. See the [recipe and matrix](../#complete-physical-reference-discovery).
The SHA-1 and SHA-256 runs had the same counts.

| Independent disposition | Per format |
| --- | --- |
| Execution | 53 PASS |
| Physical bytes | 53 exact inventories, including unreadable-by-Git states |
| Logical interpretation | 28 complete, including known defects, 25 incomplete |
| Git plumbing | Physical completeness unestablished throughout |
| Candidate inspection | 28 interpreted, 25 captured and rejected |
| Ref policy | 10 eligible, 1 eligible with exclusions, 42 blocked |
| Bare repository recognition | 51 yes, 2 no |

### What the Ubuntu commands distinguished

**No tested interface, individually or in combination, established
physical discovery.** Compare H-local with M-dot and M-lock. Adding a
valid ID in either .hidden or a.lock changed no exit status, stdout or
stderr across recognition, for-each-ref, both show-ref scans and fsck.
Given the exact name, show-ref --exists succeeded for each. Even
H-detached produced the same five responses as H-local at the same
commit. A blind algorithm restricted to these observations cannot
distinguish the inputs. Additional successful lookups cannot repair
the missing discovery step.

- **V and B.** Enumeration preserved native tag tips. For z to b to a,
  the symref field reported a, while --no-recurse returned b. The
  missing all-ones ID passed revision translation and existence lookup.
  The object batch check reported missing. All three listing commands
  failed. Wrong-type tips were enumerable, including a branch at a blob.
  Existence, name syntax, actual type and namespace policy need separate
  checks.
- **D, C and L.** Successful listings silently omitted dangling aliases,
  cycle members, the incoming chain and links 5 through 9 where present.
  Immediate queries exposed edges. fsck reported errors but those
  diagnostics did not reconstruct the graph. The alias through unborn
  HEAD remained unresolved despite recursive name retrieval. The
  inspector counted every edge, distinguishing depth 5 and 8 failures
  on this Git from depth 9 exceeding OC-015 itself. Depth 4 resolved.
- **M.** Empty, short, nonhex, wrong-width, bad-prefix and space-in-name
  cases produced warnings with successful for-each-ref and failed
  show-ref scans. Empty and invalid targets vanished from successful
  listings. Immediate symbolic reads returned LF alone or the double-dot
  target plus LF. CRLF, trailing whitespace, no LF and space followed by
  junk all yielded the direct ID in ordinary listings and passed fsck.
  All 14 cases were rejected by the candidate grammar.
- **P.** Truncation, nonhex, orphan peel and extra header stopped scans
  with fatal packed-file errors. Partial output, including HEAD, does
  not make this individual omission. The invalid name generated a
  warning and a successful partial for-each-ref. Both duplicates were
  visible as repeated names, even with conflicting IDs. In the conflict
  case for-each-ref emitted C then P and revision lookup returned P.
  Falsely sorted records included b in enumeration but revision lookup
  missed b. Both duplicate cases, false order and the wrong peeled ID
  passed fsck. The inspector rejected all nine anomalous files without
  assigning an authoritative packed graph. Correct peeling in P-valid
  was checked separately from the unpeeled native tag tip.
- **O.** The identical pair yielded one logical name. The newer loose C
  and the symbolic loose edge to main each took precedence over P.
  Malformed and dangling loose copies hid P from for-each-ref, with a
  warning only for the malformed one. The malformed case blocked graph
  completion. The dangling graph was known and inadmissible. Neither
  justifies reviving the older packed tip.
- **H.** Only absent and malformed HEAD failed recognition. Existing
  local, chained, detached commit and immediate unborn local branch were
  eligible. Missing object, cycle, tag namespace and blob were recognized
  yet blocked. The unborn case had no branch record and empty ordinary
  enumeration. OC-016 still applies if HEAD is excluded.
- **U.** All three unsupported ordinary names were enumerable. Neither
  root pseudoref appeared in the listings. Supplied-name revision queries
  reached both. Reading C still returned C's original physical payload
  with replacement disabled. These isolated exclusions did not block
  the fixture. Interference with ingestion, isolation, resolution or
  verification would require rejection.

### Reading reference-discovery-v1

This compact sorted JSON uses one-based command sequence numbers.
Metadata commands live at the root. For each
`formats[format].scenarios[id]`, inspect the following fields.

- `manifest.files` maps exact UTF-8 fixture names to exact record text
  including line endings. Encode with UTF-8 without normalization.
  `packed`, `loose`, `expected`, `issue`, `policy` and anomalous packed
  lines describe intent. The latter include repeated names and unnamed
  fragments. No authoritative endpoint is asserted for malformed records.
- `physical.files_hex` preserves actual bytes even on packed parse
  failure. `entries` and `errors` describe walk coverage.
  `logical.graph`, `shadowed`, `errors`, `blocks` and `excluded` are
  separate from physical evidence. A graph with errors is partial.
  `candidate`, `plumbing`, `runtime_failures`, `admission` and
  `execution` answer different questions.
- `commands` records argv, observed_status and stream keys. Encode the
  fixed argv strings as UTF-8. For a stream key k in stdin, stdout,
  stderr or object payload_sha512, recover bytes and verify the digest
  using Python with the JSON loaded as report.

```python
import base64, hashlib, zlib
raw = zlib.decompress(base64.b64decode(report["streams"][k], validate=True))
assert hashlib.sha512(raw).hexdigest() == k
```

- `discovery` preserves ordered rows, duplicates, differences, omissions
  and failure flags. Names are compared against the union of physical
  names, including administrative names outside some interfaces' scope.
  Unnamed fragments remain in physical bytes. Omission on failed scans
  only means absent from observed rows. Diagnostic-only commands have
  no inventory rows. Diagnostic mentions are literal stderr substring
  hints, never a completeness test. The format-level
  `indistinguishable_from_local` compares statuses and both streams.
- `enumerated` includes partial rows. `physical_only` means absent from
  that union before queries. `lookup_only_among_git` records the subset
  subsequently reached by any successful non-grammar lookup, including
  --exists. `physical_without_git_success` records the remainder.
  `queries` and `lookup_summary` compare supplied-name observations
  to available graph fields. Match of two absent values establishes no
  cause. Consult the raw command keyed by operation/name for precise
  failure status, warnings and framing.

### Qualification issues and recommendation

No normative contradiction was identified. Under OC-018 and RCT-009,
keep admission blocked without a separately specified and demonstrated
inspection contract. For files, specify byte-exact root coverage and
directory traversal, isolation and file-type checks, finite bounds,
treatment of unexpected entries and read errors, loose grammar,
packed headers, ordering, duplicates, peeled consistency and override
semantics, and independent graph and native-object checks reconciled
with Git. Require rejection on incomplete evidence. This recommendation
concerns supplementary inspection alongside required plumbing. It does
not authorize direct production writes.

The tested grammar reliably flagged the injected anomalies within the
matrix. Git errors can justify rejection for particular states but do
not guarantee exhaustive identification. Neither the grammar nor Git's
tolerance of alternative encodings establishes a general storage ABI.
The results depend on this executable, OS and temporary filesystem.
On macOS check exact directory spelling, recognition, recursion depth,
packed tolerance, exclusions, diagnostic behavior and whether the two
additional readers distinguish the Ubuntu counterexamples. Even if
they do, raw storage coverage and undocumented semantics remain open.
No RCT-009 MacBook result is claimed.

### reference-discovery-v2

The [corrected Ubuntu Git 2.43.0 run](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-reference-discovery-v2.json)
passed with 5,466 Git calls, 331 distinct streams, 470,931 cumulative
stream bytes and 48 controls. See the
[v2 recipe and MacBook command](../#reproduction-of-reference-discovery-v2)
and [corrections and fixture matrix](../#v2-corrections-and-admission-checks).

| Disposition | SHA-1 | SHA-256 |
| --- | ---: | ---: |
| Execution PASS and exact physical capture | 59 | 59 |
| Established graph interpretation | 34 | 34 |
| Outside the inspection profile | 25 | 25 |
| Recognized bare repository | 57 | 57 |
| Eligible | 10 | 10 |
| Eligible with exclusions | 3 | 3 |
| Blocked | 46 | 46 |

**No original v1 fixture changed disposition.** Comparing the 53 original
IDs per format after decoding v2 confirmed identical manifests, physical
inventories, recognition, logical completeness, candidate results,
admission and execution. V1 lacked a supported dependency on an excluded
name and the mixed byte-order counterexample. The two defects therefore
escaped that matrix. The v1 report remains unchanged.

In both formats the independent excluded direct reference and the
excluded alias pointing into main remained eligible with exclusions.
The four other new cases blocked solely on policy, despite successful
resolution and complete interpretation. U-head implicated HEAD and main.
U-return implicated both a and b even though the path returned to main.
U-direct and U-shared implicated only a. In U-shared the path from b to
main reached the same commit without traversing the excluded vertex.
These results were checked separately from the evaluator by following
the saved loose record bytes and comparing the raw immediate and revision
responses. Stream digests, command sequencing, executable and module
hashes were also rechecked.

The v1 evidence layout above still applies with the following changes.

- The schema is `reference-discovery-v2`. Encode every non-ASCII string
  and any literal string beginning with `hex:` as `hex:` followed by its
  full byte sequence in lowercase hexadecimal. This includes map keys,
  record text, targets, command keys and argv. Decode once per JSON
  string or key using the function below. Ordinary ASCII, file hex and
  stream digests retain their earlier representation. JSON key order
  has no reference ordering semantics.
- `logical.required_paths` lists existing vertices reached from each
  supported start, including HEAD. Consult the graph for missing or
  repeated endpoints. `logical.excluded_dependencies` gives affected
  starts and the excluded names reached. Compare with `manifest.affected`
  on the new cases. `logical.blocks` records policy findings separately
  from parser errors. Paths in a partial graph cannot prove closure.
- `logical.interpretation` distinguishes established graphs, records
  outside the profile and incomplete capture. A case interrupted before
  interpretation retains execution failure and blocked admission.
  `block_reasons` separates policy, interpretation, capture, recognition
  and required-reader failures. Reasons can coexist. For example an
  out-of-profile malformed HEAD also prevents repository recognition.
- Review `query_failures` and `listing_failures` with the saved status,
  stream presence and raw outputs. The older `matches_graph` field
  compares values only. Two nulls alone cannot establish a clean miss.
  The strict gates are experimental assumptions for these fixtures.

```python
def recover_bytes(field):
    if field.startswith("hex:"):
        return bytes.fromhex(field[4:])
    return field.encode("ascii")
```

The in-memory vectors verify the corrected ordering and lossless reader
and evidence handling without materializing invalid UTF-8 paths. The
physical Unicode fixture remains the Japanese branch. Byte-exact path
creation, normalization behavior and reader tolerance on Apple Git
remain untested by this run. The unnamed Ubuntu scans still cannot
distinguish H-local from M-dot, M-lock or H-detached. No normative
conflict was found. DR-006 and OC-015 require the closure correction.
OC-017 and OC-018 still require representability and a separately
qualified storage contract. General exclusion safety, filesystem
coverage and the accepted packed grammar remain open.

#### MacBook v2 and comparison with Ubuntu

The [Apple Git 2.50.1 run](macos-27.2.1-macbook-arm64-apple-git-2.50.1-reference-discovery-v2.json)
completes the MacBook experiment. The outstanding questions above refer
to the earlier Ubuntu publication. Both reports use the same program
and helper hashes. Decompressing and hashing the streams, checking
command sequences and lengths and comparing file bytes to both manifests
gave the following totals per platform, combining SHA-1 and SHA-256.

| Measurement | Ubuntu | MacBook |
| --- | ---: | ---: |
| Git calls | 5,466 | 5,820 |
| Distinct streams | 331 | 434 |
| Controls | 48 | 48 |
| Scenarios passed with exact physical inventory | 118 | 118 |
| Complete interpretations | 68 | 68 |
| Captured and rejected | 50 | 50 |
| Eligible / eligible with exclusions / blocked | 20 / 6 / 92 | 20 / 6 / 92 |

The v2 forward closure check blocks required paths through excluded
vertices even when the endpoint ID is correct. Independent exclusions
remain possible. Packed names compare by unsigned bytes, including the
80 before c3 a9 control. Neither correction changed any of the original
106 dispositions on either platform. The manifests, observed physical
inventories, logical graphs and admission results matched across builds.

The table lists every unnamed operation whose status, stdout or stderr
differed from H-local for each fixture in both formats. Ubuntu ran
recognition, for-each-ref, show-ref with and without HEAD, and fsck.
Apple Git also ran root enumeration and strict ref verification.

| Fixture | Ubuntu | MacBook |
| --- | --- | --- |
| H-detached | None | for-each-ref --include-root-refs lost the HEAD symref field while retaining C |
| M-dot | None | fsck exited 8 and refs verify --strict exited 255, both reporting badRefName |
| M-lock | None | None |

Strict verification also exited 255 with packedRefUnsorted for P-duplicate,
P-conflict and P-order. It did not distinguish equal names from inversions
by error category. In P-peel every applicable unnamed command on both
platforms exited zero with empty stderr despite the wrong peeled ID.
Root enumeration added ORIG_HEAD in U but still missed MERGE_HEAD.
Both pseudorefs passed supplied-name verification on Apple Git.

Thus even all seven observations together cannot identify the extra
a.lock file. A supplied-name existence success cannot repair discovery.
OC-018 still calls for separately specified physical coverage. Account
for unexpected files even when they resemble lock files, validate packed
ordering and peeling against native tag edges, and reconstruct HEAD and
symbolic closure independently. These runs establish neither a general
files-backend specification nor formal qualification.

## object-isolation-v1

The [Ubuntu 24.04.5 VM Git 2.43.0 report](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-object-isolation.json)
passed exploratory execution. See [recipe, manuals and MacBook command](../#physical-object-read-isolation).
There were 4,855 Git calls, 428 distinct compressed streams, 6,493,244
cumulative command stream bytes, 68 distinct parsed tables and 26 controls
per format. The following counts were identical for SHA-1 and SHA-256.

| Observation | Per format |
| --- | ---: |
| Cases passed / reader groups | 41 / 150 |
| Complete all-object inventories / exact all-object body batches | 150 / 150 |
| Requested batch physical / substituted / unestablished / rejected | 118 / 30 / 1 / 1 |
| Requested batch-check metadata matching / differing / rejected | 127 / 22 / 1 |
| Original reported ID paired with substitute bytes | 32 rows |
| Individual raw requests returning substitute bytes | 29 |
| rev-list parent maps matching / altered / rejected | 97 / 48 / 5 |
| log parent maps matching / altered / rejected | 97 / 48 / 5 |
| Object closure matching / altered / rejected | 110 / 35 / 5 |
| Recursive peel matching / altered / rejected | 146 / 2 / 2 |
| Eligible / eligible excluding replacement semantics | 1 / 22 |
| Rejected by conservative graft profile / unsupported metadata | 10 / 8 |

### What the readers established

The full local catalog of 24 objects includes unreachable objects.
Both --batch-all-objects modes returned physical results even when the
ordinary control demonstrably applied replacements. This agrees with
the documented [cat-file exception](https://git-scm.com/docs/git-cat-file/2.43.0).
Its success under enabled behavior cannot demonstrate suppression.

Requested --batch behaved differently. In O-equal, the header named x
and reported a three-byte blob. The body was y, which rehashed to y.
The individual blob request also returned y. In R-message the replacement
commit retained the same length and native relationships. In eight
enabled cases per format the entire requested --batch-check output
matched physical metadata despite substitution in --batch. Size and type
alone therefore miss real substitutions. The individual -t and -s
answers can reflect the substitute. In O-cross the returned type was tree,
the batch body was that tree and an explicit blob request failed. No
cross-type support is inferred.

Requested batches, the individual body and the parent walks reflected
recursive substitution in N-chain. The same requested commit ID reached
the final reversed-parent body. The cycle triggered replacement depth
errors. No general recursion bound is inferred. R-named retained the
replacement object as an independent ordinary root. Its presence in
scope is independent of the excluded replacement relationship.
The three P cases and loose R-set showed the same substitution and
suppression outcomes despite differences in pack and ref storage.

Full-ID rev-parse without peeling retained the spelling when successful.
The two tag cases changed the recursive peel. Raw tag parsing separately
preserved the immediate tag target and declared type. Parent order and
tree labels require similar care. R-order changed the ordered parent
lists without changing the closure set. O-mode and O-name changed tree
bytes while leaving the set of reachable IDs unchanged.

Across the 150 groups per format, comparing the requested batch with
both ordered parent walks and the explicit-root object closure gave

| Requested bodies | Traversal matched | Traversal altered | Traversal rejected |
| --- | ---: | ---: | ---: |
| Physical | 85 | 30 | 3 |
| Substituted | 7 | 23 | 0 |
| Unestablished or rejected | 0 | 0 | 2 |

Traversal agreement means only agreement on the measured outputs.
Never recover authoritative structural relationships from log, rev-list,
revision interpretation, ref displays, pretty printing or fsck. Parse
the type-specific bytes after independently validating length, exact
identity and native hash. Preserve the order and labels of occurrences.
The inventory and closure have separate completeness checks.

### Controls and combined behavior

- R-set and O-equal demonstrated active substitutions. The environment
  switch alone, global option alone and both together restored physical
  requested reads. Directing just the graft file to the empty file left
  substitution active. In E-alternate the default environment ignored
  the alternate namespace, explicitly selecting it activated replacement,
  and suppression with that namespace still selected restored physical
  bytes. The default alone would have been an inadequate positive control.
- All seven G cases kept authentic commit bodies with changed parents
  under enabled behavior. Replacement suppression alone left grafted
  history in effect. In G-order neither switch alone nor the combination
  restored native parent order. Pointing GIT_GRAFT_FILE to the controlled
  empty file did. This is an executable observation. No reviewed manual
  provided a portable isolation contract for that redirection.
- In X-different and X-ancestor, enabled traversal matched the combined
  model. In X-same the returned M body had replacement parents L and Q,
  while rev-list and log showed graft parents R and L. Either graft model
  alone fits those walks. The body supplies independent evidence of
  replacement. With just the empty-file override the walks showed L and Q.
  With replacement suppression alone they showed R and L. With both
  forms of isolation they showed physical L and R. This does not define
  a general precedence rule.
- Even an empty graft file triggered a deprecation hint on some commands.
  The baseline pilot established its exact C-locale digest before the
  publication run. It is retained in stderr. A successful status with a
  bad graft diagnostic has a different meaning.
- In all 41 isolated groups per format, the requested batches reproduced
  all 24 physical bodies and ordered native edges. The isolated parent
  maps and closure matched the physical oracle. This bounded result
  supports the proposed inventory and requested reads with explicit
  isolation and independent checking. It does not establish global
  admissibility. In M-missing even isolated for-each-ref still failed.

### Rejection and open qualification

M-missing returned a missing row for the physically present original
in the enabled batch and failed several individual reads and walks.
M-invalid warned about the replacement name. M-absent could leave ordinary
reads apparently intact. M-bad-graft and M-short emitted bad graft data
diagnostics even on successful commands. M-parent broke traversal and
fsck while physical bodies remained recoverable. Reject all six cases,
the cycle and the cross-type substitution under this experimental policy.
Unexplained diagnostics, failed required reads, incomplete inventory,
unverified relationships or ineffective isolation also block admission.

The clean baseline is eligible within this measurement. Well-formed
same-type replacements can be excluded only if independently inventoried,
isolated and harmless to all required operations. This includes preserving
an independently named substitute as an ordinary object. Neither
replacement refs nor their effective semantics are migrated here.
The candidate conservatively rejects repositories with legacy graft
files even after successful redirection. This choice is narrower than
DR-027, which allows exclusion when justified. Inventoried exclusion
requires independent evidence of noninterference. Actual admission still
requires the other gates, including the OC-018 contract for discovering
physical references.

No direct contradiction was found among DR-005, DR-027, RC-007 and
RCT-010. A future qualification profile should separately specify
per-reader controls, the allowed diagnostic byte sequences, treatment
of alternate namespaces, the legacy graft rejection or isolation rule,
and checks for affected and independent roots. RC-007's inventory probe
alone cannot validate a subsequent requested read. RCT-010's original
bytes and native-edge requirement or safe rejection remains essential.

The [completed comparison](#rct-010-cross-platform-replay) supersedes the
[MacBook pilot](#rct-010-macbook-baseline-pilot) for full-run observations.
Any further diagnostic variation requires review. No
general conclusion follows for other builds, delta layouts, external
stores, alternative reference backends or arbitrary metadata combinations.

### Decoding the evidence

Compact sorted JSON contains metadata commands, executable identity and
digests, program and inventory-helper hashes, platform and bounds.
Each command carries a one-based sequence, argv, profile, observed_status
and stream keys. Use the profile's environment as a complete mapping,
replace `<root>` with the disposable working directory's parent, and add
GIT_DIR=. for repository commands. The parent is a placeholder to avoid
relying on ephemeral machine paths. Profile flags already occur in argv.
Metadata commands run outside any repository.

For stdin, stdout, stderr, catalog payload_sha512 and file-map values,
use the same decoding rule with the loaded report.

```python
import base64, hashlib, json, zlib
data = zlib.decompress(base64.b64decode(report["streams"][key], validate=True))
assert hashlib.sha512(data).hexdigest() == key
```

- `formats[fmt].ids` links fixture labels to native IDs. `objects` maps
  each ID to type, length, payload digest, ordered labeled structure and
  child IDs. Arrays preserve occurrence order. Tree names are hex.
- Each case's plan gives selected roots, focus, replacement namespace
  and map, graft text and proposed parents, unsupported classification
  and storage recipe. `pristine` and group `before` and `after` map file
  paths to exact byte streams. Pack details accompany packed cases.
  `models` lists hypotheses including the native closure. Null denotes an
  unavailable prediction. Matching model lists can overlap.
- Group `mixed_rows`, `check_rows` and `all_bodies_rows` index
  `report["tables"]`. To verify a key, hash
  `json.dumps(rows, sort_keys=True).encode()` with SHA-512.
  For the all-object walk, requested is the expected ID at that sorted
  position. No name list was sent. For requested reads use stdin.
  Compare requested, reported and rehashed IDs, metadata, structure and
  expected edges. Metadata-only answers have no body. An individual
  explicit-type request has no reported ID and its length is measured.
  See the separate -t and -s calls. Failure rows may be partial.
- `comparison` orders requested payload, rev-list parents, log parents,
  object closure and peel. `native_edges` requires reconstruction from a
  verified requested batch. The individual and mixed model lists,
  observed maps, raw commands, failed and diagnostics fields separate
  substitution, rejection and uncertainty. Short diagnostic categories
  are observational. Only the profile-specific notice is allowed by the positive
  evidence gate.
- The case-level replacement and graft results record positive-control
  comparisons. They cannot qualify arbitrary metadata. `candidate_profile`
  selects both for non-graft cases and isolated for graft evidence.
  `candidate_evidence` reports the reader gate separately from the
  conservative admission decision and experimental execution.

### RCT-010 MacBook baseline pilot

The reported Apple Git 2.50.1 (Apple Git-155) pilot failed the B
evidence gate for both SHA-1 and SHA-256. All baseline commands exited
zero. Enabled and both emitted no diagnostics. Under isolated, the
controlled empty graft file elicited identical stderr from closure,
fsck, log, parents and peeled. The Ubuntu-only matcher classified those
responses as unknown. This pilot does not establish a full macOS result.

The two blank hint lines are each `b"hint: \n"` on Ubuntu Git 2.43.0
and `b"hint:\n"` on Apple Git. The final advice changes from
`git config advice.graftFileDeprecated false` to
`git config set advice.graftFileDeprecated false`. Both notices include
the final LF. The implementation pins these independently checked
SHA-512 values over the complete byte strings.

| Profile | Bytes | SHA-512 |
| --- | ---: | --- |
| Ubuntu | 309 | `ea9ed422241e0cfcff0c1f703a70f84842971b3f36f9d1fe558ca06fc58aeb4778b1b9dfc82ed210819b4478852e2860b2070216dceed90e04b70e295a6a393b` |
| Apple | 311 | `65dced459999e64d7f91eacedfccaa070e8c5be08170798ae841748ab67db7aafa2ae042a469cdbd1e595a9ea39d7d9c3bde399f3dae738ead95b3e1d826afa9` |

The same text reported on Linux Git 2.56.1 gives that build no
eligibility. The [diagnostic revision](../#reproducing-rct-010) retains
the object-isolation-v1 schema and distinguishes revisions by program
digest. The historical Ubuntu JSON retains its original digest and
control list.

Replaying the archived reader responses against the corrected code
verified 428 stream hashes and checked regenerated argv, profiles and
stdin for 4,200 reader calls. All 300 groups and 68 parsed tables
matched, including 802 exact notices. Six notices accompanied a failed
fsck on M-parent. These remained failures. All 82 case dispositions
were unchanged. The replay reused archived physical snapshots and
did not execute Apple Git.

A separate live Ubuntu regression run with temporary output passed
4,855 calls and 68 controls per format. All parsed tables and group
and case dispositions matched the published run. The published JSON
was left intact.

### RCT-010 cross-platform replay

The [Ubuntu evidence](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-object-isolation.json)
and [Apple Git-155 run 02](macos-27.2.1-macbook-arm64-apple-git-2.50.1-object-isolation-run02.json)
both passed exploratory execution. Native Git SHA-256 blob IDs over the
committed JSON files, including the final LF, matched the working files.

| Measurement | Ubuntu | macOS |
| --- | ---: | ---: |
| Native blob | `eb0f51875f9edc11cce22243eaf1150e98c5a143feafe450a0b7ca314a5f6fa5` | `f91a3fb9b4be2b50c58d821f1302d1a76362c5b97f0284200144147761c08b18` |
| Git invocations | 4,855 | 4,937 |
| Cumulative command bytes | 6,493,244 | 6,495,921 |
| Distinct streams | 428 | 431 |
| Parsed tables | 68 | 68 |
| Synthetic controls | 52 | 136 |
| Cases / reader groups | 82 / 300 | 82 / 300 |
| Physical inventories / all-body batches | 300 / 300 | 300 / 300 |

Offline checks matched program digests to 2431e0e and 388995e respectively,
verified the shared inventory helper and compared initial and final
executable digests within each archive. Only the Ubuntu binary was
locally available for rehashing. Decoded every base64/zlib stream and
recomputed SHA-512, checked recorded output lengths and hashes, regenerated
both catalogs and plans, and followed the contiguous one-based order from
metadata through setup and the 14 readers per group. Apple adds one
`rev-parse --show-ref-format` per case after format discovery, and selects
files explicitly at init. The diagnostic revision adds 42 controls per format.

Replaying archived responses with the diagnostic revision checked reader
argv and input, rebuilt the tables and their sorted JSON SHA-512 keys,
and reproduced group observations, before/after agreement, case decisions
and summaries. This reuses the archived setup and snapshot evidence.
It does not independently attest to historical host state.

Both builds agreed on the per-format counts above. Across both formats
per build, 60 groups returned authentic requested bodies with altered
traversal, 14 substituted bodies with unchanged measured traversal,
and 46 substituted bodies with altered traversal. An original header ID
survived substitution in 64 rows. Rehash the complete native frame,
then parse raw bodies to recover ordered parents, tree mode/name/target
tuples and immediate typed tag targets. Neither traversal agreement nor
a correct all-object inventory authenticates a requested body.

Both builds demonstrated replacement suppression against active controls.
Replacement switches alone leave graft effects possible. Controlled empty
graft input restored the supported native cases. Retain conservative
graft rejection. Each build recorded 802 exact notices under the
[byte-specific rules](#rct-010-macbook-baseline-pilot). Per build, two
baselines were eligible, 44 eligible excluding replacement semantics,
20 rejected for grafts and 16 rejected as unsupported.

**RCT-012 regression case.** Comparing corresponding setup and reader
stdout after excluding platform metadata and the extra backend queries
gave exactly four differences. In M-missing, SHA-1 and SHA-256 each
differed under both `both` and `isolated`. Ubuntu `for-each-ref` exited
128 with empty stdout. Apple exited 128 after emitting
`refs/heads/main NUL <native tip> NUL commit LF` (spaces show boundaries).
Both rejected the case. Preserve partial output for diagnosis. A failed
command cannot establish complete authoritative evidence, even when
every returned record parses and authenticates individually.

Prefer isolated Git physical access plus independent native hashing,
body parsing, ordered labeled edge reconstruction and physical inspection
of the supported reference backend. Use Git history walks as supplementary
observations. Continue to cross-check admitted refs through qualified
plumbing. RCT-008 remains deferred.

## execution-isolation-v1

[Ubuntu 24.04.5 x86-64 Git 2.43.0 evidence](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-execution-isolation.json)
· [RCT-011 safety boundary, manuals and recipe](../#defensive-execution-isolation)

**Experimental PASS. Application admission rejected.** All four
format/layout combinations completed. There were 179 Git invocations
(171 candidate, four configuration contrasts, four terminal hook
controls), 48,379 command stream bytes, 156 distinct streams and
16 synthetic rejection controls. No RCT-011 claim is made for Apple Git.

| Dimension | Observation and disposition |
| --- | --- |
| Isolation prerequisites | Landlock ABI 8 and child seccomp filters installed. Inside read succeeded. Sibling read, write and inert execute returned permission errors. Socket and fork controls died by SIGSYS. Partial coverage. |
| Configuration control | Explicit system, global, include and config-count inputs selected system, global, included and injected respectively. The controlled init produced master despite synthetic parent overrides and a local HOME/.gitconfig. Selected construction explicitly uses initial. |
| Prohibited execution attempts | No candidate fatal trap observed. Each hook control terminated by SIGSYS with empty output and only a new refs/heads/control.lock. Reject the interrupted profile even though containment worked. Exact syscall and all possible exec attempts remain unobserved. |
| Prohibited external access attempts | No candidate fatal trap observed. No endpoint was contacted by the harness. File-open denials and all other attempts are not exhaustively observable. Incomplete. |
| Object preservation | Eleven objects per case, including one unreachable blob. All eight full inventory and body comparisons and 44 immediate write readbacks agreed. Raw CRLF, LF, binary, pointer and configuration-like blobs survived. Separate ref checks confirmed the immediate alias and HEAD targets. |
| Source immutability | All four frozen source inventories matched after capture and destination construction. All read-only command snapshots matched. No Git call used the source directory. This cannot rule out transient effects in general. |
| Storage | Only exact loose fixture inputs measured positively. All 44 negative inspections rejected before Git. Each sanitized missing-ID query succeeded at the process level and reported missing. The requested absent object was rejected. |
| Candidate admission | Reject all four. Attempt observation, isolation and resource qualification remain incomplete. Unknown evidence cannot authorize an operation. |

### Reading and checking the report

The report carries initial/final executable SHA-512, version and build
output, module digests, limits and platform facts. The ordered commands
contain argv, cwd, explicit launch environment, profile, write permission,
observed status, stdin/stdout/stderr keys and physical snapshots. The
environment is the mapping passed at launch. It does not attest to later
internal changes by Git. Status -31 denotes signal termination here.
The separate probes preserve raw waitpid statuses. Decode those with
os.waitstatus_to_exitcode. The probe child uses exit 3 for PermissionError.

Stream keys are SHA-512 of the bytes after base64 decoding and zlib
decompression. Snapshot entries pair st_mode with a stream key or null
for directories. Cases give inclusive one-based command ranges, object
oracles, parsed relationships and before/after evidence including rejected
variants. No timestamps or inode continuity are inferred from equal maps.
The post-run audit checked module and executable digests, stream hashes,
sequence, byte counts, statuses, rejection records and source equality,
rehashed native frames and rebuilt the eight full batch byte streams.
The private root was gone and exclusive creation refused a repeat output.

The controls corrupt the launch environment, config exclusion, executable
path, read snapshot, status and observation. They also remove and add
inventory entries and alter a same-length body. A synthetic complete
fact set exercises the positive decision path before individually
injecting unavailable isolation, incomplete observation, a silent observer,
prevented process and external attempts, execution failure and unsupported
storage. These decision tests supplement the kernel controls. Neither
a missing marker, a clean exit, a partial transcript, an empty stderr
stream nor unchanged final files prove the absence of attempts.

### Engineering conclusions

1. Apply OS restrictions to every invocation, including discovery and
   metadata queries. Initialization needs empty templates and controlled
   config. Readers need storage and fetch isolation. Raw writes need
   independent validation, confined temporary files and immediate readback.
   Ref and HEAD changes need hook, lock and log controls. The sandboxed
   init recorded core.symlinks=false in both layouts. Symlink creation
   was outside the grant. A preliminary write without /dev/urandom read
   permission failed obtaining temporary-file randomness. This dependency
   is included in the published profile.
2. A physical allowlist rejected shallow, partial-clone, promisor
   configuration and sidecars, local and HTTP alternates, linked/common
   storage metadata, local includes and hook redirection. A missing required
   tree was detected against the known graph. Real ingestion must establish
   that graph independently. Absence of marker files cannot prove closure.
3. Omit ambient configuration, source includes, remote settings, hooks,
   attributes outside stored objects, worktree, index, logs and external
   stores for this fixture. The only remote exception measured was an
   exact inert relative setting identified and dropped before Git.
   Unknown configuration or required external storage warrants rejection.
4. Retrieval and ordered graph reconstruction succeeded in the capture
   before installing source refs. Keep a separate authoritative physical
   ref inventory and add only checked records for the plumbing comparison.
   Preserve all eligible objects for DR-019, including unreachable ones.
5. Require independent filesystem, process, network, descriptor, resource
   and lifetime enforcement, bound runtime dependencies and complete
   observation with working positive controls. Existing host restrictions
   and the measured child filters leave gaps described in the recipe.
6. Git switches, recognized diagnostics and isolated successful examples
   cannot qualify a runtime. In particular no missing-object request was
   issued against promisor metadata. Filter and remote execution paths
   were deliberately excluded. No suppression guarantee for such paths
   follows from their absence.
7. Keep Git away from untrusted source administration. Narrow the candidate
   to independently admitted data, regenerated minimal configuration and
   qualified storage/backend combinations. Keep physical native parsing
   authoritative and history traversal supplementary. No application
   profile qualifies on this evidence.

### Separate requirements review

8. No direct contradiction found. DR-028 permits excluding administration
   while DR-024 preserves historical blobs and requires ordinary and bare
   complete repositories including packed and delta storage. This
   loose-only experiment leaves mandatory coverage open. Permanent omission
   of required representations would require a scope amendment. DR-024
   requires controlled Git format detection, so independently establish
   admissible source metadata first and cross-check the derived capture.
   Checking a regenerated config alone is circular evidence about the
   original. Clarify the required binding between source inspection and
   plumbing, the allowed config and storage grammar, the effect categories
   and observation completeness needed by RC-004/RCT-011, and how to
   qualify aggregate limits and cleanup under RC-005. Keep runtime
   qualification, per-stage gates and per-operation verification separate.
   No normative change, RCT-008 work or production implementation follows.

## execution-capture-v1

[Ubuntu 24.04.5 x86-64 Git 2.43.0 archive](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-execution-capture.json)
· [Method, contracts and reproduction](../#isolated-object-capture)
· [Platform and dependencies](../../../docs/platform-requirements.md)

**Experimental PASS, application admission rejected.** All 20 synthetic
source configurations agreed with the independent format and layout
expectations. All 20 storage checks, inventories, payload comparisons,
edge and closure reconstructions passed. Original source and capture
inventories remained equal to their respective starting states. The Git
children used only the empty build-probe directory or a read-only
capture. There were no resource-limit failures. The six RCT-011 child
controls reproduced their expected outcomes. The same incomplete
attempt observation and enforcement limitations still block admission.

### Measurements

The two Git build probes and 20 capture format queries are shared
overhead. The following comparison counts stdin, stdout and stderr
before compression, including all four empty cases.

| Reader | Git calls | Command stream bytes | SHA-1 per nonempty case | SHA-256 per nonempty case |
| --- | ---: | ---: | ---: | ---: |
| A, inventory plus requested bodies | 40 | 59,584 | 3,160 | 4,288 |
| B, full-body enumeration | 20 | 35,744 | 1,982 | 2,486 |
| Shared overhead | 22 | 259 | | |
| Total | 82 | 95,587 | | |

B saved 20 invocations and 23,840 stream bytes in these fixtures.
This measures protocol volume. No latency or large-repository throughput
advantage was established.

Regular-file bytes below include pack indexes and administrative files
where applicable. Object-store bytes exclude administration. The last
row sums case measurements, counting repeated fixtures again.

| Case | Source | Object store | Capture | Native payload | Copies / logical IDs |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-1 bare loose | 1,373 | 1,245 | 1,317 | 1,324 | 13 / 13 |
| SHA-1 ordinary REF_DELTA | 2,842 | 2,679 | 2,751 | 1,324 | 13 / 13 |
| SHA-256 ordinary OFS_DELTA | 3,165 | 2,976 | 3,084 | 1,516 | 13 / 13 |
| SHA-256 bare overlapping packs | 6,015 | 5,827 | 5,935 | 1,516 | 24 / 13 |
| SHA-256 ordinary empty | 124 | 0 | 108 | 0 | 0 / 0 |
| All 20 cases | 52,612 | 49,586 | 51,386 | 22,720 | 236 / 208 |

Peak sampled temporary size was 154,641 apparent bytes, including
directory entries under the private root. This sample excludes the
published report, transient unlinked input files and process memory.
It cannot establish a continuous peak or substitute for a quota. These
tiny delta fixtures test representation and reconstruction, not savings.

### Audit and controls

The JSON carries platform facts, executable and four module digests,
probe wait statuses, budgets, environment, ordered command records,
negative fixtures and case ranges. Resolve stream keys through
`streams` by base64 decoding and inflating zlib, then compare SHA-512
of the raw bytes. Snapshot values are mode and stream key, with null
for a directory. Source entries under .git belong to ordinary layouts.
The fixture oracle, source format decision, external roots, storage
copy counts and decoded pack entries are distinct from A and B results.
Each reader records its first one-based command number, count, stream
bytes, parsed rows, reachable and unreachable sets and dispositions.
Execution, isolation and application admission are separate decisions.

The 39 rejection checks include 24 physical negative fixtures with
zero Git calls. They cover metadata ambiguity and conflicts, version
and extension rules, oversized or missing config, inclusion, wrong
physical hash, missing HEAD or tip, unsupported storage and missing
or damaged pack/index pairs. Recomputed index checksums allowed separate
fanout, CRC and offset failures to reach their intended checks.
The remaining controls cover a wrong format decision, absent/extra
objects, falsely claimed delta depth, header ID/type/length changes,
correct ID with altered bytes, omitted unreachable body, swapped parents,
partial isolation, reduced verification, missing copied object,
contamination and mutation. These injected errors test the harness.

A separate post-run check decoded all 106 streams, checked module
and Git identities, command order, status and byte counts, compared
source and capture object files, counted loose hashes and index IDs,
checked trailers, rebuilt the expected listings, request lines and
both full body streams from native frames, and compared snapshots.
The private root was removed and repeat output creation refused.

### Conclusions and requirements for review

1. Original-source Git invocation was unnecessary for the tested
   physical reader. Separate complete ref discovery still needs its
   own qualified backend. No general source equivalence follows.
2. Original format was independently decidable in the closed grammar.
   Empty stores depend entirely on supported metadata. Generated
   capture settings and Git output corroborate only the derived view.
3. Copying retained every tested loose, packed, OFS and REF representation
   byte for byte, including depth-two chains and duplicates. Git's logical
   responses alone say nothing about which copy supplied a body.
4. B recovered the same data as A and could remove the ingestion metadata
   pass technically. Keep the two-pass qualification and write readback
   gates pending review.
5. Establish complete physical discovery of every eligible store, validate
   indexes against pack extents, bases and reconstructed objects, check
   duplicate consistency and copied bytes, then reconcile every native ID.
   Closure alone missed three eligible objects per nonempty fixture. A
   qualified equivalent storage contract could supply this evidence.
6. Retain the [proposed plumbing subset](../#reader-comparison-and-command-decisions).
   No new destination operation is justified by this run.
7. Pack helpers, history walks and fsck can stay outside ordinary object
   ingestion. Replace distribution, release and absolute path assumptions
   with qualified capability checks where possible. Keep executable,
   library, architecture adapter, storage and policy bindings specific.
   No additional package was required.
8. Independent loss-detecting attempt observation, filesystem and process
   mediation, trusted descriptor and loader closure, aggregate limits,
   reliable cleanup and source-to-use binding remain unqualified.
9. No direct conflict with the approved Linux boundary was found.
   Review DR-024 and RCT-001 for acceptable original-format corroboration,
   especially empty sources. RC-007 explicitly names A's interfaces for
   qualification. A B-only qualification would conflict with it. Clarify
   whether B can be the sole ingestion pass while A remains qualified,
   and define independent completeness evidence under RC-005/RCT-005,
   DR-019 and VR-017. OC-001 still assigns physical access to Git.
   The fixture decoder does not authorize substituting an independent
   production pack reader. RC-008 and OC-015–018 still require a complete
   backend contract. Review RC-004–005 and RCT-011–012 isolation,
   observation and resource gaps separately.

## physical-inventory-experiment-v1

[Ubuntu Git 2.43.0 evidence](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-physical-inventory.json)
· [Method and reproduction](../#physical-inventory)
· [Offline audit](../audit_physical_inventory.py)

**Experimental PASS. Production admission rejected. Qualification
unestablished.** The initial Linux x86-64 VM completed all three
priorities for both formats. No supported live fixture exposed an
independently validated logical object absent from both ordinary Git
interfaces. This result is limited to the enumerated synthetic cases.

| Measurement | SHA-1 | SHA-256 |
| --- | ---: | ---: |
| Priority rows (1 / 2 / 3) | 6 / 5 / 1 | 6 / 5 / 1 |
| Frozen storage variants | 18 | 18 |
| Captures measured with Git | 13 | 13 |
| Inspection rejections before Git | 5 | 5 |
| Physical occurrences in measured captures | 172 | 172 |
| Logical object observations | 155 | 155 |
| Enumerated and found by exact ID | 155 | 155 |
| Observed hidden objects | 0 | 0 |
| Synthetic rejection checks | 66 | 66 |

Counts sum repeated catalogs across fixtures. In the standard nonempty
catalog ten of thirteen logical objects were reachable. The loose and
pack overlap gave sixteen occurrences, while overlapping packs gave
twenty-four. Both yielded thirteen logical IDs. Whole, disjoint, mixed,
loose, OFS_DELTA and REF_DELTA storage agreed with the oracle. Empty
captures returned no objects. Every live disposition set was empty.

The 80 Git commands comprised two build probes and three commands per
capture. The report contains 159 distinct compressed streams and 89,315
cumulative command stream bytes. Peak sampled apparent temporary storage
was 152,907 bytes. The archive is 1,613,193 bytes. No resource failure
was observed. The private root was gone after execution. Exclusive
creation refused an existing output. All six independent prerequisite
wait statuses matched expectations. No candidate fatal trap was observed.
This retains the RCT-011 gaps in complete attempt observation, hard
aggregate resource enforcement and cleanup timing.

### Physical rejections and synthetic policy observations

Withholding the single-object pack index blocked ingestion even though
the selected history remained loose. The orphan index, truncated pack,
unindexed duplicate and loose ID mismatch also failed before Git in
each format. These observations establish rejection only. They say
nothing about Git's behavior against the rejected storage. A conflicting
same-ID pair, incomplete observations and timeout classifications were
injected controls. No collision or actual timeout was required.

For the policy controls, model absence of one known unreachable blob
using the inspected catalog. Exclusion left it in resolution. Comparing
the smaller catalog with that case yielded identical final scope and
snapshot, but a previously unique scoped prefix acquired a second
repository match. The fixed one-digit test policy used `2` for SHA-1
and `B` for SHA-256. The scoped matches began `273f43` and `baa653`,
and the excluded matches began `2d3ceb` and `bd0d19` respectively.
Both metadata and blob probes reported ambiguity. The excluded full
ID alone produced preservation without a retained occurrence. Mixed-case
scoped full IDs remained unique and over-width inputs were ignored.
These fixed token probes do not qualify a production text scanner.

Inclusion of the merge and its hidden parent produced the same ten
vertices as selecting main, with different approved roots. Omitting
the parent's decision or excluding that parent failed. A parent already
required by the base closure could not receive an exclusion. With no
selected main or base roots, exclusion gave zero scoped objects and
inclusion gave one. No synthetic finding authorizes a hidden-object
storage profile.

### Stale authorization and verification boundaries

| Mutation | Commitments changed | Simulated validation and execution |
| --- | --- | --- |
| Duplicate copy or whole-to-OFS repack | Physical | Reject old approval |
| Changed ordinary profile or discovery of a required parent | Physical | Reject old approval |
| Additional unreachable logical ID | Resolution and physical | Reject old approval |
| Deselect main with actual HEAD unchanged | Snapshot and physical | Reject old approval |
| Model absence and explicit exclusion of an existing unreachable ID | Physical, plus changed action list | Reject old approval |
| Change EXCLUDE to INCLUDE | Snapshot and physical, plus changed action list | Reject old approval |
| Withhold pack index | Complete physical commitment unavailable | Reject before commitment |

Each gate also rejected independent substitution of each of the three
digests and action-only tampering. The header deliberately propagates
snapshot and resolution changes into the physical commitment. Tests
of individual binding fields isolate that dependency from genuine
repository mutations. Historical controls distinguished recorded-only
checking, indeterminate required evidence, an independently supplied
matching fixture census and a contradictory census. Real contemporaneous
historical completeness requires evidence beyond this simulation.

### Evidence review

The root contains `formats`, `commands`, `streams`, runtime identity,
module digests, probe statuses and bounds. Decode each stream with
strict base64 and zlib, then verify its raw SHA-512 key. Commands have
one-based sequence numbers and input, output and error keys. Each
format separates oracle objects and construction order from `runs`.
Each run has original file keys, physical snapshots and either a rejection
or inspection evidence, exact copy extents, a command range, responses
and a live result. `controls.rows` lists cases and rejection reasons.
`controls.states` includes baseline references as well as hypothetical
inputs. Inspect `inputs.mode` to distinguish their origins. V denotes the
final native closure. Each commitment links to its own raw stream.

The offline audit recomputed stream and module digests, native object
identities, index IDs and physical extent counts, command order and
expected byte streams, set equations, snapshot framing, both collection
digests and simulated approval hashes. It checked classification outcomes
and replayed rejection logic. Fixture regeneration and control replay
reuse experiment code. The independent checks use separate byte,
index, graph and commitment calculations. The audit rejected temporary
copies altered in stream content, sequence, physical count, exclusion
set, decision, rejection status, missing negative control and commitment.
The published archive remained unchanged.

### Assurance and complexity review

No normative edit is proposed from these results. RC-010 allows the
tested profile to require equality between the logical and discovered
sets. DR-040 consequently had no live case here. A concrete supported
exception remains unestablished. Unexpected absence must block admission.
The RCT-011 full-body alternative cannot eliminate RC-010's independent
full-ID observation. Operational independence of the gates, complete
storage characterization beyond this restricted grammar, faithful views,
actual signed approvals, verifier independence, historical evidence
and the earlier isolation gaps remain open.

No new external dependency was needed. The restricted inspection and
ordinary Git profiles require no recovery path, index creation tool,
alternate reader, history walker or collective approval mechanism.
A production profile guaranteeing full visibility can check an empty
disposition set without implementing recovery. Keep complete independent
physical accounting, full-ID lookup, conservative resolution and all
three commitment checks. The Python fixture pack builder, duplicate
comparison implementations and fault injection serve experimentation.
They need no place in the ordinary migration path.

### RCT-015 follow-up offline pack audit

This is a separate review of the [original archive](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-physical-inventory.json)
at d35e75a. Its 1,613,193 bytes still have SHA-512
`9734dc80019a9c9219633c10ca7a66dd877cf446bf0ba29eaf495a8e9f076c50fa7cdf51e40eb07c71b1432d259346e1d1e951d4da901d3876792b15a2f7e357`.
No live Git probe was repeated.

The original auditor accepted a temporary report with a SHA-1 ref
fixture REF_DELTA base_id changed to forty zeroes. Its index and CRC
checks established pack byte integrity but left the decoded base claim
unchecked. The unchanged archive passed the [strengthened auditor](../audit_physical_inventory.py).
Across supported runs it checked 138 packed entries per format, including
132 whole objects, four OFS_DELTA and two REF_DELTA occurrences. Counts
include repeated fixtures. All 159 archived streams and 80 command
records passed the offline checks.

The independent decoder walks forward from the pack header. It obtains
the encoded header, stored size, representation and base from original
bytes, and finds the next entry using the exact end of the zlib stream.
It resolves bases only among already reconstructed entries of this pack.
It derives depth and inherited type, applies the fixed delta instructions,
rehashes the resulting frame and compares actual bytes with the oracle.
It cross-checks index order, cumulative fanout, offsets, CRCs and both
trailers. It compares complete inspection records and derives the full
Copy arrays, including the actual base path and offset, for comparison
with both the inspection evidence and committed physical inventory rows.
Fixture regeneration and policy replay still reuse experiment code.
Neither supplies the independent pack reconstruction.

From the project root, run these checks with assertions enabled.

```sh
python3 -B experiments/git-experiments/audit_physical_inventory.py \
  experiments/git-experiments/results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-physical-inventory.json
python3 -B experiments/git-experiments/test_audit_physical_inventory.py
```

The [regression controls](../test_audit_physical_inventory.py) rejected
96 altered temporary reports. Each format and delta encoding had 16
inspection mutations and eight Copy or collection mutations. These cover
wrong base ID or offset at both levels, chain depth, type, representation,
size, header, span, native ID, length, digest, omitted or redirected base
and incorrect physical locations. Coordinated edits redirected the second
delta to the first whole object and adjusted the recorded header, depth
and Copy base. Both possible bases have the same copied prefix. The
unchanged payload alone could not expose this substitution.

The audit is limited to trusted experimental inputs and the existing
bounded v2 fixtures, short OFS distances, earlier local bases, two delta
levels and the single four-byte copy/insert grammar. Rejected storage
remains outside the decoder. This checks internal consistency and does
not attest to historical execution or qualify production storage.
The [initial admission predicate](../../../docs/mathematical-model.md#mandatory-initial-release-restriction)
requires independent equality on every repository. The historical
nonempty decision controls remain tests of the general model only.

## subprocess-failures-v1

[Ubuntu RCT-012 evidence](ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-subprocess-failures.json)
and [method, limits and independent audit](../subprocess-failures.md).
The run completed 28 Git commands and 69 synthetic subprocess cases.
The offline auditor rejected 23 altered reports. Experimental success
includes expected failures and confers no migration authority.

The [subsequent offline review](../subprocess-failures.md#corrective-review-after-publication)
strengthened timing checks and rejected 31 mutations against the same
evidence. Separate classifier tests cover both object formats.
