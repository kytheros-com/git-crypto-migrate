# Corrected acceleration controls and cruft pack study

Experimental follow-up to 10af9e4 on the same Ubuntu 24.04.5 LTS x86-64 reference VM, kernel 7.0.0-1021-gcp, Git 2.43.0. **Experimental PASS. Admission remains rejected and production qualification unestablished.** No change to [Amendment 3](../../docs/requirements-amendment-3.md) or historical evidence.

## Correction and provenance

In the [v1 study](acceleration.md) the layer-truncation control compared a split tree with a monolithic baseline. Those trees already differ. Replacing truncation with an identity operation in memory reproduced the spurious pass across the original 131 streams and 228 commands. Disregard the original negative finding for that control. Neither the live measurements nor the original archive were edited.

[Corrected replay](audit_acceleration.py) verifies unmodified monolithic and split trees through the same inspection and comparison as their respective mutations. The split projection is also compared to its own clean projection. Shortening one layer to four bytes preserves the projected view but fails the frozen byte comparison with `commitment`. This tests change detection, not validation of the graph's internal format. Identity now fails the negative test with `false success layer-truncation`. An unrelated rejection also fails the test. [Regressions](test_acceleration.py) exercise both generations.

The other 33 controls were reviewed. The monolithic mutations compare with the original monolithic files. Missing layers and mixed graphs exercise the chain classifier against the valid split input. Filename and association mutations exercise the path classifier. Unsupported settings exercise the same scanner as the positive settings. Every negative now requires its expected failure reason. In particular a redundant-copy omission must pass reconstruction before failing commitment. No other comparison against a different baseline was found.

Generation v2 binds the revised runner, auditor and [cruft checks](cruft.py) by module digest. Historical v1 replay requires the exact previously published archive SHA-512, including its old module bindings. It applies the corrected checks retrospectively and additionally inspects the old cruft bytes. It does not certify a new producer for v1. Use the original revision to reproduce the old implementation itself.

## Reproduction

Use the [trusted synthetic Linux boundary and limits](acceleration.md#isolation-and-limits). From the project root on the reference VM run

```sh
cd experiments/git-experiments
umask 077
out=$(mktemp -d) || exit 1
python3 -B acceleration.py --git /usr/bin/git --output "$out/run.json" &&
python3 -B audit_acceleration.py "$out/run.json"
```

For replay of the two saved generations and offline tests, from that experiments directory run

```sh
base=results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-acceleration
sha512sum "$base.json" "$base-v2.json"
python3 -B audit_acceleration.py "$base.json"
python3 -B audit_acceleration.py "$base-v2.json"
python3 -B -m unittest discover
```

The [old digest](acceleration.md#reproduce) is unchanged. SHA-512 of the [new archive](results/ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0-acceleration-v2.json) including its final LF

```text
e325121ada7711b5e583e46319531d4715b0be30909e6e36fe371b7639a97464635a39bc72ee33a53963c62fab43d6267a36a3fffa34e77821a690387173abad
```

The saved v2 run contains 252 top-level invocations within the 256-call budget, 139 distinct streams, 159485 aggregate command bytes and 36 views, including four new cruft views. It took about 15 seconds. Fresh archives vary with paths and time. Replay compares the actual recorded bytes and regenerates the expectations. This is unsigned synthetic evidence. The common capture, limits, fail-closed behavior, construction-only subprocess permissions and cleanup conventions are unchanged.

## Construction and results

The four v1 extra gc snapshots are at zero-based `commands[cases[name].first + 2].after`. All four contained one 11-object ordinary pack and one three-object cruft pack. The validator checked the files and matched the latter's IDs to the complement of the native closure. Each original table contained equal times within that run, insufficient to discriminate positions.

In v2 the same trusted setup assigns the three unreachable loose blobs distinct synthetic modification seconds in increasing OID order, 2000000101, 2000000000 and 2000000057. These are test values chosen above the fixture expiry cutoff. Only builders run repack and gc. The surviving three-object pack matches those exact ID-to-time assignments. For a stronger independent order test, before freezing add a second whole-object cruft pack with two duplicates in **reverse** ID order and an index-ordered table of 0 and 4294967295. Add a second ordinary pack with three reachable duplicates and one redundant loose occurrence. These additions are synthetic, not additional default gc output. No original pair is rewritten.

| Layout | Native width | Git MTME bytes | Reverse-order fixture MTME bytes | Occurrences | E, F, D, L |
| --- | ---: | ---: | ---: | ---: | --- |
| Ordinary and bare SHA-1 | 20 | 64 | 60 | 20 each | same 14 IDs |
| Ordinary and bare SHA-256 | 32 | 88 | 84 | 20 each | same 14 IDs |

Each frozen inventory has two ordinary and two cruft packs, four indexes and one loose copy. Inspect every occurrence, including all duplicates. Construct a separate read-only view with controlled config, the exact refs and server files, and byte-identical authoritative files. Omit the two identified .mtimes files and the previously studied rev, bitmap where present and graph classes. No frozen source or reader receives a maintenance command. Compare the complete projected files with each actual view and check unchanged source and reader snapshots. Reconstruct both sides independently of Git enumeration and compare all physical extents, selectors, identities, native edges and closure.

The first six commands following each extra gc are the [same read probes](acceleration.md#method-and-audit-trail) as v1. Complete enumeration and full-ID batch output equal the independently predicted headers and payloads over all 14 IDs in each case. All three unreachable IDs occur in both channels. Independently compute candidates by matching each full ID and its four-hex prefix against all reconstructed IDs. All twelve prefix queries were unique in these fixtures. This is resolution analysis over L, not a Git abbreviation test. Closure still has 11 objects. Timestamps do not affect any set. The case's `cruft` record contains both frozen inventories and `findings` with tables keyed by raw fixture path, lengths, SHA-512, ID-to-time maps, copies, edges, resolution candidates and expected control results.

## Independent MTME checks and falsification

Follow the [Git pack format](https://git-scm.com/docs/gitformat-pack) for the measured v1 layout. Require the exact lowercase native-width stem and both matching files. Compare PACK count with the index fanout total. Independently reconstruct through zlib ends, resolve same-pack dependencies, recompute native identities, CRCs, pack and index checksums and the complete expected small v2 index. Require agreement with the number of decoded entries and no trailing storage. Neither filename nor index count alone suffices.

For native width w and count n, require exactly 12 + 4n + 2w bytes. Decode big-endian MTME, version 1, algorithm 1 for SHA-1 or 2 for SHA-256. Check the last w bytes against the native hash of all preceding bytes, including the preceding w-byte pack checksum. Match that embedded checksum to the independently verified pack trailer. Read unsigned seconds at byte 12 + 4i for the ith lexicographic index ID, checking the actual index slot against sorted decoded IDs. There is no independent count word in MTME. Use SHA-512 separately for physical evidence.

Each case records 21 reason-checked controls. Before each negative, check the unchanged augmented store through the same path. Reject a no-op, unexpected success or wrong reason. No malformed bytes reach Git.

- Missing pack or index, malformed name and an intact table moved to a different **same-count** pack distinguish presence, spelling and association. The moved table retains a valid self-checksum.
- Magic, version, algorithm, deleted timestamp and wrong embedded checksum mutations recompute the native trailer. Altered index count also has a recomputed index checksum. Truncation, surplus, damaged pack trailer and damaged MTME trailer check separate boundaries.
- Zero, 2147483648 and 4294967295 and a permutation of the observed times pass the structural check after checksum recomputation. The old physical commitment rejects each change. This separates valid encoding from historical truth. Removing the sidecar also invalidates the frozen comparison.
- Removing the main ordinary or cruft family with companions leaves other valid pairs but loses required IDs. Failure occurs at L. Removing the redundant ordinary pair or loose copy leaves L intact but fails the physical comparison. Frozen equality here uses exact bytes, not a simulated signed approval.

## Recommendation for the Amendment 3 follow-up

**Independently validate then authenticate and isolate MTME v1.** A small validator can reuse OC-022's already required pack identity, index order, count and hash implementation. Additional work is one bounded linear sidecar scan, fixed header and trailer checks, checked length arithmetic and per-pack association. Production need not retain a decoded timestamp map or repeat pack decoding as this small test harness does. No new runtime provider, maintenance invocation or expiry engine is needed. Opaque path-only exclusion saves this scan but cannot distinguish a well-formed sidecar from an unrelated file in the slot or detect a same-count misassociation. The incremental assurance favors structural validation.

Treat every timestamp as nonauthoritative for selection, age, reachability, resolution, verification and historical authenticity. Even a structurally valid reassignment with recomputed checksums cannot prove actual history. No cutoff authorizes deletion or omission. A fresh pack without a sidecar still requires full ordinary validation. An unexplained, orphaned or malformed sidecar should block under the proposed closed policy. A missing or changed committed sidecar invalidates the baseline, regardless of logical equality.

Subject to owner approval, OC-021–022 and RC-007/010 could admit this narrow path class under fresh immutable inspection and access policies. Keep AF-026 v2 METADATA for the exact original path, length and SHA-512, directory inventory and all existing PACK, INDEX and OBJECT records. Preserve all three source commitments. Association follows from the closed stem and original bytes. No new encoding appears necessary if timestamps remain outside migration semantics and no decoded facts become mandatory interchange fields. Adding such fields or changing existing digest semantics would require version review. A metadata digest alone cannot establish structural validity without the bytes. Independently repeat the checks when original proof is required under VR-024, disclose unavailable originals and never infer enforcement from the record alone. Preserve construction cleanliness under VR-004-02.

Qualify larger packs and offsets, resource failures, arbitrary mixed storage, multiple Git-generated cruft packs, aliases, changed snapshots and all approved readers before admission. The second cruft pack here was constructed directly. The existing RCT-011 observation and RCT-012 failure coverage gaps remain. No expiration behavior, source maintenance, historical timestamp truth or population frequency is established. Keep split graphs pending separate qualification and multi-pack indexes deferred.
