# Synthetic signature and dependency vectors

> **Historical encoding controls.** [Amendment 3](requirements-amendment-3.md#nonempty-graph) supersedes the empty migration and the artifact generations below. Reject the old graph for admission even if its local checksums agree. Use the [Amendment 4 follow-up](requirements-amendment-4-follow-up.md#specification-vectors) for current joins and mandatory attestation and [Amendment 4](requirements-amendment-4.md#reassessment-and-findings) for reassessment bindings. Retain these historical components only where compatible.

These are Amendment 2 AF-024 specification vectors. All cryptographic outcomes, authority, keys, policies and operator actions here are **synthetic test inputs**. None is proof, a usable authorization, an executable plan or a Git interoperability result. No private material is used. An implementation must reject these inputs for real execution.

## Canonical graph

[Expected digests](signature-vectors/digests.json) are keyed by exact filenames. Read the linked files as bytes. JSON is ASCII-subset JCS without final LF. JSONL uses one LF per record, including the last. Empty collections are zero bytes. For artifacts and collections compute SHA-512 over the eight-byte unsigned big-endian length of the expanded ASCII kind, the kind, then all file bytes. For action, reassessment and bytes helper files only, the index gives raw file SHA-512 for convenience. They are component vectors without standalone artifact kinds. The index has no self-entry.

| Node | Independent expected joins |
| --- | --- |
| [Physical collection](signature-vectors/physical-inventory.jsonl) | HEADER then two METADATA files. Use exact ASCII `ref: refs/heads/main\n` for HEAD and `[core]\n\tbare = true\n` for config with escapes decoded. No objects. Match source S2 and empty resolution digest. |
| [Plan](signature-vectors/plan.json) | Empty SHA-1 scope and excluded actual HEAD, S2 at both ends, administrative unborn main. Check AF-029 exact role set, AF-027 array, no observations or acknowledgments and empty collection counts. |
| [Validation](signature-vectors/validation-report.json) | Same plan identity and three commitments. Synthetic validation policy groups all checks under one result. |
| [Approval message](signature-vectors/authorization.json) | Same plan digest, same authorization policy. Use SHA-256 of ASCII `key` solely as the fingerprint test value. |
| [Manifest message](signature-vectors/manifest.json) | Same plan, approval and validation identifiers, inventories, crypto array, empty historical stream, projections and mapped S2. |
| [Verification](signature-vectors/verification-report.json) | Same manifest and plan. Hash ASCII `approval` and `manifest` with raw SHA-512 for the two simulated detached inputs. The interrupted evaluation has no decisions, [one diagnostic](signature-vectors/interruption.jsonl) and OPERATIONAL_ERROR. No attestation. |

For every PolicyRef in this graph and the isolated examples, the exact mock leaf bytes are JCS of `{"dependencies":[],"id":I,"version":"1"}` replacing I with the JSON string of that reference's id. Use raw SHA-512. These stand in for externally resolved policies only for encoding. All mock policy leaves have zero outgoing edges. Every collection locator resolves relative to this directory. Use the kind of its reference, including diagnostic v3 for interruption. Independently expand consumer edges, checking kind, schema_version, count, locator and digest before merging shared dependencies. Expected artifact order is plan, validation and approval in either order, manifest, verification. Collections and external inputs precede their consumers. No earlier node consumes a later one.

## Historical occurrence and action vectors

[Occurrence stream](signature-vectors/occurrences.jsonl) is a separate nonempty historical-signature v2 example with three ordered source IDs. It does not belong to the empty-scope graph. [Exact byte inputs](signature-vectors/bytes.json) give Base64 source payloads, physical spans and signed messages. The first two are commit fragments and the last a tag fragment. For each compute SHA-1 of ASCII type, space, decimal original length, NUL and original bytes. Join by qualified ID. Slice at the recorded range and verify that deleting the slice yields exactly the supplied signed message. Check the leading spaces on both commit continuations. Apply AF-018 to decoded span and message independently. The two commits have the same message commitment and different span commitments. The native objects and armor bodies are deliberately incomplete mock data. Structural and assessment labels are supplied to test the **record encoding**. Feeding the fragments to a production admission check must fail.

Use exact ASCII material id bytes as mock material and ASCII evidence role bytes as mock evidence. The profile tokens refer to the named encodings only in these fixtures. The OpenPGP v4 fingerprint bytes are 00 through 13 hex inclusive. The SSH fingerprint and CMS certificate identifier use SHA-256 of ASCII `ssh` and `cert` respectively. Check separate SPKI and certificate commitments and simultaneous EXPIRED and REVOKED. The historical evidence values do not assert real credential status.

For [the SSH action](signature-vectors/action.json) and [the OpenPGP reassessment](signature-vectors/reassessment.json) recompute the original digest from the joined occurrence, using the original Observation object, excluding the collection LF. Use AF-030 even for the reassessment digest. The SSH action digest must equal `sha512:5af574eb613f61126da28a5039833f951be878299c9f72e3caa1e8781d494715ecfa8c5bccd075d278194f9a3a39ddf37d149c98b40755e1b819c370bc7c6adb`. The action is one plan array element. It provides no detached permission. Reassessment changes policy and input without changing original bytes.

## Mutation oracles

Vary one fact at a time in an otherwise qualified context. Where the mutation concerns semantics recompute enclosing counts, digests and simulated approval bindings to expose checks beyond hash matching. No test here calls a signer.

| Input or change | Required result |
| --- | --- |
| OpenPGP key absent in complete approved set | Permit the historical gate under explicit policy and approval. A short ID alone cannot identify a verification key. Incomplete search blocks. |
| SSH BAD_SIGNATURE with matching action, warning, role and policy | Permit this historical gate. Delete or duplicate the action, change ordinal, disposition, reason, policy or authority, suppress warning or omit signed approval and block. |
| CMS credential expired and revoked | Keep both findings regardless of mathematical validity. Deny either disposition by policy and block. Replace certificate identity with key identity and reject. |
| Replace mechanism with positively identified unsupported historical parameters | Permit only with complete structural proof, approved matrix absence, UNVERIFIABLE/UNSUPPORTED_ALGORITHM and explicit permission. A prohibited operation blocks. |
| Inject unknown namespace or version | Preserve descriptive triple inertly. Reject reliance on it for required interpretation, provider selection, verification or authorization. |
| Applicable provider missing, times out or returns truncated, contradictory or malformed status | Stage failure. Never turn into MISSING_KEY or UNSUPPORTED_ALGORITHM. Absence of an unused provider alone passes. |
| Change a historical result after approval or replace original by reassessment | Block execution until independently validated and reauthorized. Later evidence remains a separate report entry. |
| Replace one profile digest, public key set, anchor or namespace while keeping IDs | Reject mismatch even if reported outcome is unchanged. Reject unbound or duplicated supplemental evidence. |
| Drop continuation spaces before span hashing, add LF to message or exchange domains | Reject on independent recomputation. Missing required source bytes prevent VERIFIED. |
| Repeat an occurrence or source record, drop one, mark a signed object UNSIGNED or skip an ordinal | Reject coverage against independent native extraction even after rehashing. |
| Make a plan prerequisite depend on validation, a policy on its consumer, manifest on verification or a prior hop on a successor | Reject typed edges and cycles before reliance. No digest fixed point is needed to test ancestry. |
| Reuse historical-signature v1, bind plan v4, relabel v5 verification or change only schema_version | Reject incompatible generation, kind, digest domain or schema even on empty streams. |
| Substitute SHA-512 as the P-384 underlying hash, use a historical algorithm for new signing, or present invalid, untrusted or unverifiable mandatory new evidence | Reject. No historical exception applies. |

## Generation roles

For VT-045 use K(t) equal to the approval example's KeyIdentifier with fingerprint set to `sha256:` plus lowercase SHA-256 hex of ASCII t. Use M = K(key), N = K(native), A = K(approval) and V = K(attester). These stand for distinct public blobs. The graph above uses M for both approval and manifest under simulated independent permissions, with no native operation. The following isolated controls use A for approval and V for report attestation unless varied.

For each row below form exactly the two-property JCS object with `manifest_signing` equal to `{"key":M}` and `native_signing` equal to the indicated branch, replacing symbols by full JSON objects. Check raw SHA-512 of those bytes with no LF. These component checksums have no artifact or signing domain. The full graph uses AF-007 manifest v6 and verification-report v7, with transformation-verification v7.

| Native branch | Expected hex |
| --- | --- |
| `{"key":N,"state":"SIGNED"}` | `890000b5d54123fd3654c0c1d2bd527a03f85b08aaa212ab1033600bc687cdc925bf8aae29de9b4fb510fac3e21067f112251b30cfed599839134de64577e26a` |
| `{"key":M,"state":"SIGNED"}` | `1c43d060bd08aa6bebd117400765acc8dd4e40a2a4faf5bea19daaafe9c82dbcf86e3a188d0cea28978eaa28bae8118009090e831c6e25b27694d194f79d227f` |
| `{"state":"NONE"}` | `43f7f66db5ffb229e682c51aa6faffbd77d5f105defe9d163517fe3846c2157d749bb9939697dea12cdce599709886961bf430348b8a0baff18fee52342a854e` |

Assume otherwise correct evidence and simulate successful mathematics except where the test concerns the purpose binding. Default policy selects N for all native signatures and M for the manifest. Recompute affected enclosing bindings for semantic mutations.

| Control | Expected decision |
| --- | --- |
| Two commits and one annotated tag all signed by N, manifest by M, first branch | Pass role checks. A and V remain independent. |
| Change native permission to M and allow reuse, all native signatures by M, second branch | Pass. Remove either permission or require separation and reject. |
| Keep default policy but use M for native signing or N for the manifest, adjusting declarations | Reject cross-role substitution even with mathematically correct signatures. |
| Both keys eligible for native work generally, but the approved repository rule selects N. Use and declare M | Reject a correct signature by the wrong selected key. |
| Permit either native key, declare N and use M for one tag or all objects | Reject mixed keys and declaration mismatch respectively. Reject a detached signer disagreeing with manifest_signing independently. |
| Nonempty blob-only or tree/blob scope with third branch | Pass only with no native operation and required approval and manifest checks. Reject NONE with a key, SIGNED without targets, NONE with a commit, missing fields, nulls and the legacy top-level key. |
| Request OpenPGP or CMS generation, or force an SSH failure followed by a provider, algorithm or key switch | Reject before unsupported invocation. A later successful substitute cannot clear the failure. |
| Reuse a key with all permissions and identical test message bytes. Substitute Git, approval, manifest and report signatures pairwise | Reject every wrong namespace even if the correct key signed the bytes. Under DR-051 failed attestation preserves completed verification and prevents initial migration completion. |
| Present an earlier manifest or report with its original digest, or change only the version | Reject under the current registry. Never infer a native key from a legacy manifest. |
