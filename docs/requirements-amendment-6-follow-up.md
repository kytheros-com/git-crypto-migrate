# Amendment 6 follow-up — SHA proximity review

Baseline `56e8bdbe853206ba98de82217ddc81f0771878fa63a00b75f9a4fd726c511380`. Supersede the two-reason proposal default and the corresponding current policy binding and example expectations in [Amendment 6](requirements-amendment-6.md). Keep that evidence intact.

## Decision ledger

| Subject | Current requirement | Verification |
| --- | --- | --- |
| Bare retained commit and annotated-tag message identifiers | [DR-011](design-requirements.md#dr-011), [OC-025](git-object-codecs.md#lexing-and-substitution), [model](mathematical-model.md#semantic-graphs-and-construction-dependencies). Review on repository ambiguity, bare short decimal or SHA proximity, including every combination. | [VR-009-02](verification-requirements.md#vr-009), VT-015, VT-062, VT-066 |
| Warning and presentation | DR-029, DR-050, AF-013, AF-023. Derive reasons and safe context from authenticated originals. Show SHA_PROXIMITY even when another reason already requires review. | [RC-011](runtime-capability-requirements.md), [platform limits](platform-requirements.md), VR-009-02 |
| Final authorization and construction | DR-013, AF-010–017, AF-022. Require explicit resolution before authorization. Preserve existing supports, substitutions and cycle checks. | VR-007–009, VT-056, VT-064–066 |

Search the same original region up to ten bytes in each direction. Three bytes of SHA plus seven arbitrary bytes exactly fill a window. A hit wholly within either window is equivalent to the corresponding gap inequality. A crossing hit would overlap the digits and cannot count. An exact qualifier takes precedence. In ordinary text, `shaa12b34c` and `a12b34csha` admit no zero-gap bare match because the adjacent ASCII word byte blocks recognition. Never manufacture an occurrence to satisfy a distance test.

Example warning for `SHA1: a12b34c` — “Nearby SHA text may be a malformed or noncanonical algorithm qualification. Translating only the identifier can leave the wrong algorithm name in the destination. Review the surrounding text and choose PRESERVE or TRANSLATE.” A translation to SHA-256 keeps the literal `SHA1: ` before the full destination digits. Preservation keeps the whole input. A correct source-qualified expression follows the original qualified substitution rule.

## Current artifact graph

[AF-010](artifact-formats.md) now selects `git-crypto-migrate/semantic-execution` **v2**. Keep semantic-reference and lfs-pointer v1. Eligibility, final action encoding, diagnostic schema, collection semantics, AF-007 registry, AF-032 purposes and transformation-verification v12 T claims are unchanged. The change concerns initial proposals and execution evidence. Apply fresh qualification for affected stage behavior. Do not accept v1 as the current execution policy, even for a blob-only plan. Never reinterpret historical claims. Verify current policy references wherever required by the existing closure, without extending AF-031 source-independent authentication.

The [current index](amendment-6-follow-up-vectors/digests.json) uses the [original graph recipe](requirements-amendment-6.md#current-artifact-graph). In the mock execution policy change version to string 2 and add `"review":"DR-011/SHA_PROXIMITY"`. Keep its recognition dependency unchanged. Replace the plan execution binding with the new version and raw SHA-512 of that canonical policy. Regenerate the validation and authorization references, approval input and mock, manifest, migration input and mock, verification report, attestation input and mock, remediation report and index. Thirteen indexed files change. The fourteen others, including all collection bytes and counts, remain identical. Snapshot and logical-destination commitments stay fixed. Reject a version-only edit with the old policy digest, any stale reference or earlier mock. The policy document is a fixture, with no production authority.

## Specification vectors

Run from the checkout with Python 3.10 or later.

```sh
python3 -B docs/amendment-6-vectors/check.py
python3 -B docs/amendment-6-follow-up-vectors/check.py
```

The first check includes the historical v1 proposal expectations. For current VT-062 use the same [pair inputs](amendment-6-vectors/semantic/pairs.json), final streams and output bytes, replacing only the unresolved list with **[0, 3, 6, 7]**. The next expression's qualifier is three bytes away across ` / ` for 0 and 3. Thus 0 needs proximity review and 3 needs both decimal and proximity review. Both are explicitly translated. Occurrences 6 and 7 require ambiguity review. No other initial proposal changes.

[VT-066 cases](amendment-6-follow-up-vectors/review/cases.tsv) use synthetic original bytes and the same inventory, scope, minimum and mapping for each pair. Apply to both metadata kinds except the blob row. Expand @ to the uppercase source algorithm and ! to the other algorithm. Encode UTF-8, interpreting literal escapes `\r\n` and `\xff` as bytes. A vertical bar or a braced span including braces is an excluded interval, a synthetic cut for testing region isolation. These cuts stand for already established boundaries and do not define any new Git syntax.

| Expected | Interpretation |
| --- | --- |
| NONE | No retained occurrence, review, finding or action |
| BLOB | Diagnostic only, no proximity evaluation |
| AUTO | Default translation to the sole match |
| A, D, P | Ambiguity, short decimal, proximity respectively. Concatenate all true reasons. Start UNRESOLVED and require the explicit final action shown |

TRANSLATE selects the last sorted in-scope candidate. The checker compares a whole-region search with clipped windows across every single read split of each retained bare test region. It also checks current graph bindings with the original offline oracle. These are finite specification checks.

For qualification repeat with actual OC-010 blocks, tag signatures, field edges, arbitrary chunk sequences and resource failures. Require no false warning across exclusions and no successful proposal on incomplete input or omitted mandatory warnings. Reject a default translation at 0, a missing second reason at 3, suppressed warnings during bulk review or unresolved authorization. Test warning presentation and explicit resolution as execution behavior. Independently verify final authorized translations, preservation and dependencies under existing T requirements. Identical final decisions cannot establish human examination. No change to the soundness argument or outstanding production qualification obligations.
