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
