# Phase 1A · Mathematical values and shared primitives

Design based on [git-crypto-migrate at e329617c](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/software-architecture-part-4.md#implementation-roadmap) · 25 December 2026

The owner approved the implementation design at commit `e527a3aef4ee88917ae16abe7610cb3e212b391d56b32625ff0fa25119b9fa6a`, including the operation inventory. The cited project requirements govern. Examples illustrate the decisions. Approval supplies no implementation or qualification evidence.

## 1. What a value proves

A constructor establishes every invariant decidable from its explicit constituents. A parser additionally establishes the specified representation of the input it consumed. Neither establishes a relationship to a repository, another artifact, an authority, or a previous invocation without the corresponding evidence.

Consider the wire string formed by concatenating `sha256:` with 64 zero digits. AF-003 admits that spelling as an OID and, where SHA-256 is specified, a digest. A source and a destination can both use SHA-256. All three projections therefore coincide. No function of that string alone can recover its role.

Give each field a role-specific parser or pass the required role explicitly. Validate the algorithm independently. Reject an already typed value of the wrong role at a consuming boundary. A wire-level exchange of identical strings is unobservable. Test a detectable wire substitution with different, individually valid bytes and an independent expected binding. Zero bytes here illustrate syntax only.

The same distinction applies to two SHA-512 commitments. Even a separate wrapper for every purpose cannot prove the domain or the bytes that were hashed. Each family must derive the preimage and check the binding.

## 2. Representation decisions

Follow [Part II](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/software-architecture-part-2.md#mathematical-values-and-interfaces). Keep fundamental values in `types`, with no project imports outside that package. Put operations on supplied values in `primitives`, which may import `types`. Keep intrinsic checks needed by constructors below that dependency boundary. Do not create a reverse import for convenience.

| Representation | Invariant on successful construction | Further duty of the consumer |
| --- | --- | --- |
| Separate closed enums ObjectFormat and DigestAlgorithm | Git formats sha1 and sha256. AF digests sha256 and sha512. Reject cross-enum substitution even for sha256. | Require the format or algorithm specified for this exact field. Keep historical algorithm identifiers separate. |
| SourceObjectId and DestinationObjectId | Exact format member and immutable bytes of width 20 or 32 respectively for SHA-1 or SHA-256. Class determines role. | Establish actual format, object identity, membership, and correspondence as applicable. |
| Digest | Exact digest algorithm and immutable bytes of width 32 or 64 as appropriate. | Check required algorithm, purpose, preimage, and independent expected value. No conversion from OID by reinterpretation. |
| ObjectType and FieldSelector | Closed tokens blob, tree, commit, tag and content, message in separate enums. | Check the combination against the actual object and the eligible region under AF-012. |
| U64 | Exact built-in integer in [0, 2^64 − 1]. Reject Boolean, subclasses, floats, and coercion. | Establish units, narrower widths, operational bounds, and host representability before use. |
| ByteRange | Keyword-only ByteOffset and ByteLength, with representable exclusive end. Permit empty spans in the general abstraction. | Establish origin, extent, positivity where required, and relation to other spans. |
| Timestamp | Checked canonical AF-003 UTC spelling and real Gregorian date. | Establish the source of the assertion and any applicable time policy. |
| Raw bytes, scalar text, Boolean | Exact immutable bytes, scalar-only strings, and exact Boolean respectively. Validate text emptiness per field. | Check field grammar and limits. Keep display text separate from Git bytes. |

Use frozen, slotted, keyword-only, final value classes with exact constituent checks. Static finality alone does not prevent runtime subclassing. Use exact type checks at boundaries where substitution matters. Equality includes nominal role, algorithm, and bytes where applicable. Distinct values may have equal Python hashes. Test dictionary coexistence, never hash inequality. Disable implicit ordering. Use explicit AF-002 keys where specified. Do not normalize text. Keep transient Python hashes out of all persistent data.

### Dimensional types throughout the mathematical core

**Decision, 25 December 2026.** Preserve each quantity’s mathematical role throughout internal computations, including intermediate results. Enforce distinctions statically and at runtime. Accept the potential runtime and memory cost. Its magnitude remains unmeasured.

**Implementation design.** Use independent immutable nominal classes backed by checked U64 magnitudes. Keep U64 for unsigned representation and genuinely dimensionless scalars. A role-specific decoder checks the encoding and constructs the role selected by the containing field. Only the implementation of a checked primitive may temporarily extract magnitudes for arithmetic. Validate operand roles before extraction and return the correct checked type before handing the result to the caller. No implicit integer conversions, mixed-role ordering, or general casts between roles. Prefer named, partial operations with explicit failure cases.

| Operation | Result | Required conditions |
| --- | --- | --- |
| Advance a ByteOffset by a ByteLength | ByteOffset | Representable sum and any applicable extent check |
| Distance from start to end, both ByteOffset | ByteLength | Same coordinate system and start ≤ end |
| Add two ByteLength values | ByteLength | Representable sum |
| Add two ObjectCount values or two EdgeCount values | Corresponding count type | Representable sum. Establish disjointness separately if counting a union of sets. |
| Advance an OccurrenceIndex or RecordOrdinal by one | Same nominal type | Representable successor. Check membership before using it to select an element. |
| Test an OccurrenceIndex against an OccurrenceCount or a RecordOrdinal against a RecordCount | Boolean | Numerical membership in a population of the supplied size |
| Compute storage for ObjectCount at a fixed BytesPerObject | ByteLength | Explicit rate and checked product. Check host limits before allocation. |

Omit operations without a defined meaning, including offset plus offset, object count plus edge count, and direct comparison of an index with a byte length. Use a dedicated containment predicate for an index and its matching count. A count of N permits zero-based indices strictly below N. A byte span may end exactly at its enclosing extent.

**Coordinate systems.** An offset into an original message and an offset into the containing object can both have magnitude 7. Arithmetic across those origins requires explicit translation using the established field location. Use distinct nominal coordinate types where the distinction is fixed by the algorithm. For dynamically selected objects or fields, establish a common origin from the enclosing evidence. Matching classes alone cannot establish it.

**Qualification.** Pair each permitted operation with a passing typing fixture and an independently checked runtime result. For prohibited substitutions, use equal magnitudes, including zero, so a numeric range check cannot explain rejection. Exercise wrong-role calls through both static checks and runtime tests, verify the exact result class, and include wrong-origin cases in contextual tests. Measure CPU time and peak memory on representative workloads before optimizing.

**Deferred AF-003 vocabulary.** RepositoryIdentifier and AuthorityIdentifier need distinct nominal roles even though both carry scheme and value. ArtifactIdentifier, KeyIdentifier, PolicyRef, ProfileRef, and CollectionReference require checked field combinations. NativeSigning and ManifestSigning have different permitted alternatives. OccurrenceIdentifier needs a source ID, selector, and positive span. Tool carries two text fields. Define these composites with their first consumers. Keep profile selection, key decoding and authorization, registry interpretation, occurrence recognition, collection completeness, and policy resolution with the responsible families. No shared generic record confers these facts.

## 3. Primitive contracts

Let M = 18446744073709551615. The formulas below describe magnitudes after the operation has established operand roles. They do not grant generic arithmetic on dimensional values. Check the applicable bound B explicitly. Where a result is U64, B cannot exceed M.

| Operation | Acceptance rule and result |
| --- | --- |
| Add or accumulate | Require a ≤ B and b ≤ B − a before adding. A failed update cannot publish a new total. |
| Subtract | Require b ≤ a and check the result against its target bound. |
| Multiply | For a positive a require b ≤ floor(B/a). If a is zero the product is zero. Validate both operands independently even in the zero case. |
| Range | Require length ≤ M − offset. For region length N require offset ≤ N, then length ≤ N − offset. Require positive length for occurrences. Never rely on slice clipping. |
| Consume a size or index at a host boundary | Establish the actual target domain and available extent separately at use. An exclusive endpoint can equal the extent. An element index cannot. |
| Decimal U64 | Accept exactly ASCII 0 or a nonzero ASCII digit followed by ASCII digits, with at most 20 digits and value ≤ M. Check length before conversion. Consume the entire string. |
| Binary U64 | Exactly eight unsigned big-endian bytes. Distinguish decoding an exact value from consuming eight bytes at a checked cursor. |
| Frame | Emit eight-byte U64 byte length followed by the exact bytes. For a cursor reader prove the header exists, then compare the declared length with the remainder before slicing. Return the next cursor on success. Require exhaustion for an exact-frame API. |
| Hex | AF-003 requires exact lowercase width and explicit algorithm prefix. Separate other grammars, including case-preserving occurrence tokens. Never silently strip whitespace. |
| Base64 | Standard alphabet, required padding, strict decoding, and equality with padded re-encoding. Check expansion before materializing. Empty bytes encode as empty text. |
| UTF-8 and time | Decode strictly. Reject surrogates and preserve scalar sequences. Apply BOM restrictions at the relevant artifact boundary. Validate the exact ASCII timestamp form, calendar, and time ranges without consulting a clock. |
| Elementary hashing | Select an explicit permitted algorithm. Process exactly the supplied bytes in order. Return a checked result only on successful completion. A SHA-1 Git hash is not an AF Digest. Callers establish stream completeness, preimages, roles, and bindings. |

### Checked arithmetic decisions for Phase 1C.3

The owner approved the following implementation choices under the governing requirements. In `primitives.arithmetic` each argument is keyword-only. Each operation takes a required `limit` of exactly the successful result type T and returns `T | ArithmeticFailure`. The closed enum lives in `types.arithmetic`. Raise `TypeError` for an incorrect operand or limit class, including a subclass. Validate every role before extracting magnitudes, even for zero products. Rely on established constituent integrity as for U64.

Let r be the mathematical integer result and B the inclusive limit magnitude with 0 ≤ B ≤ M. These cases define the outcome independently of the computational method.

| Condition | Outcome |
| --- | --- |
| r < 0 | `UNDERFLOW` |
| r > M | `OVERFLOW`, even when the operational bound is smaller |
| B < r ≤ M | `LIMIT_EXCEEDED` |
| 0 ≤ r ≤ B | Checked T of magnitude r |

Apply the addition and multiplication preconditions above against M first and then B before computing a sum or product. Successors add one. Distance subtracts start from end. For subtraction only the difference must fit B. A zero product fits even when the other operand exceeds B.

| Phase 1B.1 fixture | Function | Ordered operand names and roles | T for limit and success |
| --- | --- | --- | --- |
| add | `add_u64` | left U64, right U64 | U64 |
| subtract | `subtract_u64` | left U64, right U64 | U64 |
| multiply | `multiply_u64` | left U64, right U64 | U64 |
| advance | `advance_offset` | offset ByteOffset, length ByteLength | ByteOffset |
| distance | `distance` | start ByteOffset, end ByteOffset | ByteLength |
| lengths | `add_lengths` | left ByteLength, right ByteLength | ByteLength |
| objects | `add_objects` | left ObjectCount, right ObjectCount | ObjectCount |
| edges | `add_edges` | left EdgeCount, right EdgeCount | EdgeCount |
| next_index | `next_index` | index OccurrenceIndex | OccurrenceIndex |
| next_record | `next_record` | ordinal RecordOrdinal | RecordOrdinal |
| storage | `storage_size` | count ObjectCount, rate BytesPerObject | ByteLength |

For accumulation, retain the immutable total until a checked addition succeeds. On failure stop with the prior total intact and propagate the failure. A valid prefix cannot establish a completed computation. Consumers establish coordinate identity, population membership, disjointness, available extents and host constraints separately.

### Immutable bounded byte cursors for Phase 1C.5

**Approved mathematical contract.** A cursor C = (B, l, p, u) binds one immutable byte sequence B to an inclusive lower bound l, current position p and exclusive upper bound u. Require 0 ≤ l ≤ p ≤ u ≤ len(B) ≤ M. All three positions are absolute ByteOffsets from the start of B, even in nested cursors. A complete cursor starts at (B, 0, 0, len(B)). An explicitly bounded cursor must establish the full invariant. This local context establishes no external provenance, artifact identity or authorization.

Remaining length is the ByteLength u − p. The cursor is at end exactly when p = u. For a ByteLength n require n ≤ u − p before computing q = p + n, slicing or materializing bytes. Otherwise report insufficient input. The following operations leave C unchanged on every outcome.

| Operation | Successful result |
| --- | --- |
| Advance | A = (B, l, q, u) |
| Take | The exact bytes at absolute positions p through q exclusive and advanced cursor A |
| Subcursor | Child (B, p, p, q) and advanced parent A |

Empty sequences and intervals are valid. All three operations succeed for zero length, including at end. An enclosing parser requiring forward progress must establish it separately.

**Python representation decisions.** Use exact built-in bytes and exact nominal arguments. Use frozen, slotted, keyword-only Cursor, Taken and Split values with identity equality and hashing and no generated field display. Taken names its payload and advanced cursor. Split names its child and advanced parent. Only the operations establish correspondence to a particular input. Python encapsulation provides no security boundary against arbitrary in-process execution.

Wrong argument types raise TypeError. Invalid internal Cursor bounds raise ValueError. A valid request exceeding the remaining length returns CursorFailure.INSUFFICIENT_INPUT. Propagate environmental exceptions separately under [DR-038](design-requirements.md#dr-038). Construction, advancement and restriction retain B by identity and use constant additional storage. Even a tiny child keeps the entire backing sequence alive. Only take may materialize the checked payload. Callers remain responsible for applicable materialization limits, lifetime and resource controls under [Part III](software-architecture-part-3.md#materialization-and-streaming).

### Checked binary U64 reading for Phase 1C.6

**Approved mathematical contract.** Given an established cursor C = (B, l, p, u), require 8 ≤ u − p. Otherwise return insufficient input without a partial value or advancement, even when B extends beyond u. On success return the unsigned magnitude

`sum(B[p+i] * 2**(8*(7-i)) for i in range(8))`

and the cursor (B, l, p+8, u). Preserve the original cursor on every outcome. Every complete word is valid. Only the enclosing consumer can assign a dimension or field meaning and decide whether trailing bytes are permitted.

**Python representation decisions.** The keyword-only `read_u64(cursor=...)` operation uses checked take with ByteLength eight and passes the exact payload to the exact binary decoder. Return the existing `CursorFailure.INSUFFICIENT_INPUT` alternative or a frozen, slotted, keyword-only `ReadU64` containing `value: U64` and `advanced: Cursor`. Use the cursor's identity comparison, hashing and display conventions. The advanced cursor from take retains the entire original backing. Temporary payload storage is bounded by eight bytes.

Wrong argument types raise TypeError. A decoder WIDTH result after successful consumption violates the internal composition invariant and raises RuntimeError. Propagate operational exceptions separately under [DR-038](design-requirements.md#dr-038).

### Canonical frames for Phase 1C.7

**Approved mathematical contract.** Under [AF-007](artifact-formats.md#commitments-and-signatures), frame(b) = u64be(len(b)) || b. The unsigned eight-byte header counts only payload bytes. The wire field admits every magnitude through M. For a cursor (B, l, p, u) let n be the declared payload length, q = p + 8 and e = q + n in mathematical integers. Apply the following failures in order, without performing unchecked bounded additions.

| Condition | Outcome |
| --- | --- |
| u − p < 8 | TRUNCATED_HEADER |
| n > M − 8 | FRAME_LENGTH_OVERFLOW |
| n > M − q | FRAME_ENDPOINT_OVERFLOW |
| n > u − q | TRUNCATED_PAYLOAD |

On success return payload (B, q, q, e) and advanced parent (B, l, e, u). Leave the input unchanged on every outcome. Even an empty frame consumes eight bytes. Exact decoding starts at zero over the complete sequence and returns only the payload cursor. Here e equals the complete frame length, so endpoint overflow cannot follow a successful length check. Report TRAILING_DATA only after a successful read with unconsumed bytes.

**Python representation decisions.** Use keyword-only operations, exact types, a frozen slotted ReadFrame with named payload and advanced cursors and the cursor's identity and display conventions. Reading retains the backing and materializes only the header. Interpret the checked U64 as a ByteLength here. Checked addition establishes the complete length. Checked offset advancement against u distinguishes overflow from insufficient extent. A subsequent subcursor rejection or an impossible arithmetic or exact-decoding outcome is an internal defect (RuntimeError).

For materialized encoding require exact bytes and an explicit inclusive ByteLength limit for this call's complete output, including the header. Before creating output check complete length against M, then the host sequence length domain (sys.maxsize), then the caller's remaining output allowance, with zero overshoot. Return FRAME_LENGTH_OVERFLOW, HOST_SIZE_EXCEEDED or LIMIT_EXCEEDED respectively. No universal payload cutoff follows. Environmental allocation failures propagate separately. The caller accounts for overlapping input and output lifetimes and selects applicable allowances under [Part III](software-architecture-part-3.md#prospective-and-deferred-checks). Wrong argument types raise TypeError.

**Evidence refinement.** Phase 1B.2's endpoint oracle labels any complete header extending beyond the supplied extent as a payload failure. For bounded inputs this includes both overflow cases and ordinary payload truncation. Preserve that evidence and reconcile the finer outcomes back to the coarse label.

### Framing and stream context

A frame length counts payload bytes. Its header adds eight bytes. Representability of the length does not imply representability of a materialized frame, a cumulative stream count, or a host buffer. Check each required target separately. Do not impose a new universal payload cutoff merely to simplify one allocation strategy.

For AF-007 the domain is framed. The following canonical artifact or collection bytes are fed directly. A collection has LF-terminated records and no binary count prefix. The [snapshot model](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/mathematical-model.md#source-snapshot-commitment) uses counted sequences. Sharing the frame operation does not justify sharing the decision about which stream to build. Keep JSON and JCS integration in Phase 5 and live file handling in Phase 7.

### Canonical Base64 for Phase 1C.8

**Mathematical contract.** For AF-003 ByteString use the standard RFC 4648 alphabet `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/` with required terminal `=` padding and zero unused bits. Empty bytes correspond to empty text. Require D(E(b)) = b for every admitted payload and E(D(s)) = s for every accepted text. Consume the whole supplied value without normalization, ignored characters or alternate alphabets.

For n bytes, divide by three and round the group count up only for a remainder. Multiply the count by four with checked arithmetic. Equivalently, capacity c admits n ≤ 3 floor(c/4). For m encoded characters in complete quartets and p terminal padding characters (zero, one or two), the decoded length is 3(m/4) − p. Each canonical character represents exactly one ASCII octet, so ByteLength measures both the encoded wire length and the raw payload length in their respective contexts. This equivalence does not extend to arbitrary Unicode.

**Python representation and precedence.** Use keyword-only `encode_base64(data=..., limit=...)` and `decode_base64(text=..., limit=...)`. Require exact bytes or str respectively and an exact ByteLength. Raise TypeError on API violations. Encoding checks LENGTH_OVERFLOW, HOST_SIZE_EXCEEDED and LIMIT_EXCEEDED in that order. Decoding checks INVALID_ALPHABET (anything outside the alphabet and padding marker), INVALID_LENGTH (incomplete quartets), INVALID_PADDING (markers outside a final suffix of one or two), then NONZERO_PAD_BITS (low four bits with two markers, low two with one). Apply host checks and then the inclusive output allowance. No U64 expansion overflow is possible when contracting complete quartets. These outcomes describe observable conditions without inferring the intended spelling.

Strictly decode structurally canonical input and require byte-for-byte equality between its ASCII representation and standard padded re-encoding. A codec rejection after validation, unexpected output length or re-encoding disagreement is an internal inconsistency (RuntimeError). Operational exceptions including MemoryError propagate separately. The limit applies only to the complete successful output, with no overshoot. Establish bounds before ASCII conversion or codec calls.

**Accepted host observations.** On the reviewed CPython 3.15.3 GIL build, `Modules/binascii.c` requests m writer bytes for unwrapped padded encoding and 3(m/4) for decoding whole quartets before removing padding. The latter may exceed successful output by two bytes. Quartet alignment keeps the codec's m + 3 rounding intermediate within sys.maxsize. Check each required bytes or compact ASCII str representation against the signed host size less its fixed object and terminator cost, measured by the corresponding empty object's size on this build (see `Objects/bytesobject.c` and `Objects/unicodeobject.c`). Requalify these assumptions on host changes. They impose no new wire rule.

The encoder can retain input, m encoded bytes and m ASCII characters simultaneously. The decoder can retain input text, its m-byte ASCII copy, the decoded result and m re-encoded bytes during comparison. Comparison itself needs no additional full copy. Writer buffers, resizing, allocator overhead and other live values affect actual peak occupancy. No independent workspace budget is prescribed here. Callers must account for overlap and any applicable working-storage controls under [Part III](software-architecture-part-3.md#resource-accounting). Representability and the output allowance do not guarantee environmental availability.

### Strict UTF-8 for Phase 1C.9

**Mathematical contract.** Encode and decode complete sequences of Unicode scalar values (U+0000–U+D7FF and U+E000–U+10FFFF) with the unique shortest UTF-8 spelling. Preserve order and every scalar, including NUL, noncharacters, unassigned values, combining marks and U+FEFF anywhere. Empty sequences correspond. Never fold, normalize, repair or combine surrogates. JSON escape interpretation, field emptiness and the AF-004–006 artifact BOM restriction belong to the enclosing grammar.

**Python representation decisions.** Use keyword-only `encode_utf8(text=..., limit=...)` and `decode_utf8(data=..., limit=...)` with exact built-in str and bytes respectively. The encoder's inclusive ByteLength allowance counts output octets. The decoder's inclusive ScalarCount counts output Unicode scalars, independently of wire length and Python storage. This new nominal role wraps an exact U64 because no existing count describes scalar sequences. It counts neither grapheme clusters nor UTF-16 code units.

Reject API substitutions with TypeError. Encoding rejects any surrogate code point as NON_SCALAR_TEXT, including either half of a supplied pair. Sum widths of one through four bytes with checked length addition. Report LENGTH_OVERFLOW for an unrepresentable sum. For decoding, scan in wire order before allocating output. At a sequence start reject 80–C1 and F5–FF as INVALID_LEAD. At each required continuation, report TRUNCATED_SEQUENCE if absent and INVALID_CONTINUATION for a byte outside 80–BF. A continuation in a forbidden second-byte range establishes OVERLONG (E0 or F0), ENCODED_SURROGATE (ED) or OUT_OF_RANGE (F4) immediately. All byte ranges here are hexadecimal. Count one scalar per complete sequence. This count cannot exceed the supplied byte length.

After validation and mathematical sizing, check host representability, then the output allowance (HOST_SIZE_EXCEEDED and LIMIT_EXCEEDED respectively). Use the strict Python UTF-8 codecs for conversion. Unexpected rejection after validation, inconsistent consumption, type or length is a defect (RuntimeError). Propagate operational exceptions including MemoryError. No partial result is returned.

**Storage.** On the reviewed CPython 3.15.3 GIL build, `Objects/stringlib/codecs.h` can request an encoder writer of two, three or four bytes per input character depending on string kind, even for a shorter logical output. Allow one for compact ASCII. Check the uncached writer bound even if cached bytes could suffice. In `Objects/unicodeobject.c` strict whole-input decoding checks the input size against the signed host maximum less the compact Unicode header, then sizes by code point count and can widen storage. Check the widest required one-, two- or four-byte units, the appropriate object header and one terminator unit before conversion. Requalify these host assumptions on interpreter changes. They are materialization constraints, not UTF-8 validity rules.

Preflight retains constant additional state. Input can overlap output, cached representations, writer buffers and copies during resizing or widening. The logical output limit does not bound aggregate working memory. Callers remain responsible for applicable overlapping lifetime and resource controls under [Part III](software-architecture-part-3.md#resource-accounting) and [DR-038](design-requirements.md#dr-038).

### Canonical UTC timestamps for Phase 1C.10

Under AF-003, a Timestamp preserves exactly the 20 ASCII characters
`YYYY-MM-DDTHH:MM:SSZ`. Use the proleptic Gregorian calendar for years
0001–9999. February has 29 days in years divisible by four except centuries
indivisible by 400. Hours range from 00 to 23 and minutes and seconds from
00 to 59. No offset, fractional part, leap second, whitespace or alternate
spelling is admissible. This value proves no historical time, freshness,
trust or authorization.

Use `validate_timestamp(text=...)` on external text. Success returns a frozen,
slotted `Timestamp` retaining the original string in `.text`. Failure returns
the first applicable `TimestampFailure` in order of SYNTAX, YEAR, MONTH, DAY,
HOUR, MINUTE and SECOND. Direct construction with `Timestamp(text=...)`
enforces the same invariant and raises a dedicated ValueError subclass
carrying the reason. The validator catches only this exception. Both calls
require an exact built-in str by keyword and raise TypeError for misuse.
Environmental failures and unexpected defects propagate.

Check length before inspecting contents. A fixed-width full match limits
conversion to six fields of at most four ASCII digits each. Direct Gregorian
arithmetic avoids clock, locale, timezone and platform time conversions.
Work and extra storage are bounded independently of supplied length.
The caller owns input allocation and any enclosing artifact limits.

The grammar fixes field boundaries and the calendar and time predicates use
disjoint fields. Exercise all dates at 12:34:56 and all seconds of the day
on 2000-02-29. Reconcile consecutive civil ordinals and seconds independently
and exercise leap boundaries at multiple times. This decomposition depends
on the absence of date-dependent time rules. Revisit it if that changes.

### Elementary hashing for Phase 1C.11

Hash exactly the supplied octets in order. Empty input is a message.
Chunk boundaries add no bytes. Select the algorithm explicitly even when
two choices have identical SHA-256 output. All arguments are keyword-only.

| Whole value | Incremental | Selection | Successful result |
| --- | --- | --- | --- |
| `hash_git(format, data, limit)` | `hash_git_chunks(format, chunks, expected, limit)` | ObjectFormat.SHA1 or SHA256 | GitHash(format, raw) with 20 or 32 bytes |
| `hash_digest(algorithm, data, limit)` | `hash_digest_chunks(algorithm, chunks, expected, limit)` | DigestAlgorithm.SHA256 or SHA512 | Digest(algorithm, raw) with 32 or 64 bytes |

These operations live in `primitives.hashing`. The closed enums, frozen
slotted results and HashFailure live in `types.hashing`. Require exact
enum classes and exact built-in bytes for data, each chunk and raw results.
Wrong argument types raise TypeError. An inconsistent raw width at direct
construction raises ValueError. Constructors establish representation only.

GitHash records the selected object format without asserting object identity.
Each family constructs the Git preimage (type, space, decimal payload length,
NUL, payload) and checks framing, actual format, object validity, membership
and correspondence before relying on a source or destination identifier.
No OID conversion is supplied. Likewise each family selects artifact domains,
versions, fields, ordering, framing and bindings independently. The primitive
performs no repository acquisition, signature processing, cryptographic
policy selection or verification of migration semantics. See the
[mathematical model](mathematical-model.md) and [Part I](software-architecture.md#shared-primitives-and-independent-interpretation).

**Bounds and lifecycle.** Supply inclusive ByteLength `limit` and, for a
finite Iterator[bytes], exact ByteLength `expected`. Whole input supplies
its own length. Both dimensions use U64. Before opening the provider,
reject a declared byte count above 2⁶¹−1 for SHA-1 or SHA-256
(ALGORITHM_LIMIT), then above the caller's allowance (LIMIT_EXCEEDED).
The SHA-512 ceiling of 2¹²⁵−1 bytes exceeds U64. Each existing bytes object
fits host indexing. Streaming totals need no host-sized allocation.
Compare each chunk length with the remaining count before updating and
subtract only after success. Excess input or a nonzero remainder at end
returns LENGTH_MISMATCH. This accounts for every preimage byte, headers
included, without adding potentially overflowing counts.

Each call opens fresh state, consumes one pass, drops its local chunk reference before
requesting the next, and finalizes once after normal exhaustion and length
agreement. Continue reading even at zero remaining bytes. Empty chunks are
valid. The public API supplies no incremental state, copy operation,
resumption mechanism or partial digest result. Propagated exceptions may
retain implementation state through Python traceback frames. See
[Part III on public results and runtime confidentiality](software-architecture-part-3.md#public-results-and-runtime-confidentiality).
The caller owns the iterator, cleanup, expected length evidence,
read errors, end-of-source checks and any further time, memory or work limits.
Byte limits cannot bound empty updates or acquisition cost. Normal iterator
end alone cannot establish completeness. The consumer retains constant
additional state plus the current supplied chunk and fixed-size output.
Account for provider buffers, input owners and overlapping lifetimes under
[Part III](software-architecture-part-3.md#resource-accounting).

**Provider.** On the accepted CPython build use only the named hashlib
constructors backed by OpenSSL through `_hashlib`, with `usedforsecurity=True`.
The generic name dispatcher can retry another backend on ValueError.
Missing constructors, a different backend or a constructor ValueError
return UNAVAILABLE. Never retry under a relaxed policy. Inconsistent
provider name, width, update return or final output raises RuntimeError.
Other exceptions, including acquisition, update, finalization, construction
and memory failures, propagate. Requalify provider assumptions on build
or policy changes. Availability confers no permission for a particular use.

**Evidence.** Reuse [Phase 1B.3](../tests/qualification/README.md#phase-1b3-elementary-sha-evidence)
and its external answers. For [supplemental records](../tests/qualification/sha_supplement.csv)
use the same GnuPG 2.4.4 and Libgcrypt 1.10.3 procedure with an empty private
home. In order, supply each single byte 00 through ff, then octet i modulo
256 for zero-based i below each length 55, 56, 63, 64, 65, 111, 112, 127,
128, 129, 183, 184, 191, 192, 193, 239, 240, 255, 256 and 257. Record
lowercase hex message, SHA-1, SHA-256 and SHA-512 as comma-separated
fields with LF. Compare both paths to these answers. Check all two-part
cuts of bounded records and reconcile nonempty partitions of ShortMsg
lengths 1–8 by independent gap masks, including one empty insertion at
every possible position. Million-byte records use bounded stride schedules.

### Object identifiers and AF-003 hexadecimal values for Phase 1C.12

Construct `SourceObjectId(format=..., raw=...)` or
`DestinationObjectId(format=..., raw=...)` from `types.object_id`.
Both require the existing exact ObjectFormat and exact built-in bytes.
SHA-1 requires 20 bytes and SHA-256 requires 32. Wrong types raise
TypeError and an inconsistent width raises ValueError. The frozen,
slotted, final values compare by concrete class, format and bytes.
They have no implicit order. Equal values have equal Python hashes.
Different roles can coexist as keys even when their Python hashes coincide.

Construction declares a role and establishes representation only. The
consumer must establish the actual repository format, object existence,
preimage, membership, migration scope, authorization and correspondence
where applicable. GitHash has no repository role. No operation here converts
between it, either identifier class and the existing Digest.

Use these keyword-only operations in `primitives.hexadecimal` for
[AF-003](artifact-formats.md#common-types-and-canonical-primitives).
Encoders return exact str. Each decoder requires the expected selection
from its caller and returns the indicated type or `HexFailure`.

| Value | Encode | Decode |
| --- | --- | --- |
| SourceObjectId | `encode_source_id(value=...)` | `decode_source_id(text=..., format=...)` |
| DestinationObjectId | `encode_destination_id(value=...)` | `decode_destination_id(text=..., format=...)` |
| Digest | `encode_digest(value=...)` | `decode_digest(text=..., algorithm=...)` |

ObjectFormat selects `sha1:` with 40 digits or `sha256:` with 64.
DigestAlgorithm selects `sha256:` with 64 digits or `sha512:` with 128.
Preserve both nibbles of every octet, high first, including leading zeros.
Identical SHA-256 text cannot determine a nominal role. These rules cover
only full artifact spellings. Native Git fields, abbreviated references,
case-preserving occurrence tokens, signature and provenance grammars
require their own interpretations.

Reject argument substitutions and subclasses with TypeError. Check the
selection before the text type. For exact str, report the first applicable
failure in this order.

1. WIDTH applies when the complete length differs from the selected total
   of 45, 71 or 135 characters, even if the prefix is also wrong.
2. PREFIX applies when the complete expected ASCII tag is absent at the start.
3. DIGIT applies when any remaining character lies outside ASCII `0–9` and `a–f`.

Check length before scanning or slicing. Validate the complete body before
using the host decoder, which otherwise accepts whitespace and uppercase.
Check conversion results for exact type, size and correspondence. Inconsistent
output or decoder rejection after lexical validation is a RuntimeError.
Environmental exceptions propagate. Input ownership remains with the caller.
Conversion, comparison and temporary storage are bounded by the largest
representation above and at most 64 decoded bytes per value.

**Qualification.** Reuse the [Phase 1B text evidence](../tests/qualification/README.md#text-values).
Generate independent answers with division and remainder by 16 and the
literal alphabet `0123456789abcdef`. Reconcile single-position changes
against big-endian place values, retaining repeated zero controls. Across
all six role and algorithm combinations, classify every ASCII substitution
by position and digit membership. These checks sample full values and
exhaust the selected position populations.

Earlier substitution inventories specify their own operation and operand
sets. These identifiers add no dimension or earlier operation. Preserve
those populations and exercise the existing GitHash and Digest constructors
alongside both identifier constructors and all six codecs in the new
inventory, using identical SHA-256 bytes for every role.

### Byte ranges and checked extents for Phase 1C.13

The [AF-003](artifact-formats.md#common-types-and-canonical-primitives) byte
coordinates carry separate roles in memory. The keyword-only, frozen, slotted,
final [ByteRange](../src/git_crypto_migrate/types/byte_range.py) has exactly
two fields, `offset: ByteOffset` and `length: ByteLength`. Both participate in
equality and hashing. There is no implicit order. A half-open empty span still
identifies a position. For example, an extent of seven contains the empty span
at seven and excludes the empty span at eight. Collapsing them would lose the
information needed to answer that question.

For magnitudes o and l, construction requires l ≤ M − o. Direct construction
and dataclass replacement raise `EndpointOverflow` (a `ValueError`) on violation.
This check belongs to the type so every constructor path enforces it without
a dependency from types to primitives. All operands require exact nominal
types. Misuse raises `TypeError`, including when the magnitudes are zero.

The [range operations](../src/git_crypto_migrate/primitives/ranges.py) use
keyword-only arguments.

| Operation | Established result |
| --- | --- |
| `checked_range(offset=…, length=…)` | Invoke the constructor and translate only endpoint overflow to `ArithmeticFailure.OVERFLOW`. |
| `endpoint(span=…)` | Use `advance_offset` with the maximum byte offset to derive the exclusive `ByteOffset` o + l. An impossible failure, wrong role or inconsistent displacement raises `RuntimeError`. |
| `contained(span=…, extent=…)` | For a zero-origin `ByteLength` of magnitude N, check o ≤ N before l ≤ N − o. Return a Boolean. False is a successful evaluation. |

These operations use constant space and bounded arithmetic. They neither
allocate the indicated bytes nor convert coordinates to host indices.
Operational exceptions propagate. The [bounded cursor](#immutable-bounded-byte-cursors-for-phase-1c5)
retains backing bytes and enforces its own lower, position and upper bounds.
A numerical extent alone cannot establish those bounds or a common origin.
Callers must establish coordinate identity, backing and byte availability,
repository or object membership, host feasibility, non-overlap and access
authority as applicable. Occurrence consumers must additionally establish
positive length and eligibility.

[Independent checks](../tests/implementation/test_byte_range.py) reconcile
the Phase 1B.1 RANGES pairs with unbounded integer sums. The two occurrence-only
empty failures remain valid general spans. Enumerating each triple in 0–15
checks multiplicity and equality boundaries against the subtraction form.
Symbolic U64 cases and full-width properties cover larger endpoints, including
the signed host boundary, and monotonicity in extent and length. The
[substitution inventory](../tests/qualification/range_signatures.py) includes
reverse substitutions at existing cursor positions without changing earlier
qualification populations.

### Population dimensions and membership for Phase 1C.14

**Owner decision.** Promote the Phase 1B.1 labels `OccurrenceCount` and
`RecordCount` to distinct [nominal dimensions](../src/git_crypto_migrate/types/dimensions.py).
Each is frozen, slotted, keyword-only and final, with one exact `magnitude: U64`.
Cardinalities are integers from zero through M inclusive. U64 rejects 2^64.
Equality includes the role. No implicit ordering or integer conversion applies.

The [membership operations](../src/git_crypto_migrate/primitives/membership.py)
require exact roles and keyword arguments.

| Predicate | Successful result |
| --- | --- |
| `contains_occurrence(*, count: OccurrenceCount, index: OccurrenceIndex)` | Built-in Boolean, true exactly when index magnitude < count magnitude |
| `contains_record(*, count: RecordCount, ordinal: RecordOrdinal)` | Built-in Boolean, true exactly when ordinal magnitude < count magnitude |

Either truth value is a successful evaluation. Incorrect roles and subclasses
raise `TypeError` even at equal magnitudes. These constant-space comparisons
require no population storage or host indexing. Both position types retain
their full U64 domain. Position M is representable and belongs to **no**
permitted population. Even the largest population ends at position M − 1.

For a member i of a population of size N, i + 1 ≤ N ≤ M. The existing
[checked successors](#checked-arithmetic-decisions-for-phase-1c3) therefore
cannot overflow for members. A limit below i + 1 still yields
`ArithmeticFailure.LIMIT_EXCEEDED`. At the final member the successor equals
N and is excluded. Advancing position M still overflows.

The caller establishes population identity, provenance, repository membership,
object existence, sequence completeness, authorization and contextual
eligibility separately. Equal counts can describe unrelated populations.
The [qualification inventory](../tests/qualification/README.md#phase-1c14-population-dimensions)
checks numerical answers independently of role enforcement, including
exhaustive small populations and full-width successor boundaries.

### Object types and field selectors for Phase 1C.15

The [AF-003 vocabulary](artifact-formats.md#common-types-and-canonical-primitives)
uses two [closed enums](../src/git_crypto_migrate/types/vocabulary.py).
Like ObjectFormat and DigestAlgorithm, these are ordinary Enum classes with
exact string values. Each member has one spelling, with no aliases, implicit
ordering or equality with raw strings.

| Role | Members and canonical artifact text |
| --- | --- |
| ObjectType | BLOB → `blob`, TREE → `tree`, COMMIT → `commit`, TAG → `tag` |
| FieldSelector | CONTENT → `content`, MESSAGE → `message` |

Use the [keyword-only conversions](../src/git_crypto_migrate/primitives/vocabulary.py)
at the artifact text boundary. The caller selects the expected role.

| Operation | Result |
| --- | --- |
| `encode_object_type(*, value: ObjectType)` | Exact built-in str |
| `decode_object_type(*, text: str)` | ObjectType or TokenFailure.INVALID_TOKEN |
| `encode_field_selector(*, value: FieldSelector)` | Exact built-in str |
| `decode_field_selector(*, text: str)` | FieldSelector or TokenFailure.INVALID_TOKEN |

An incorrect argument type, including a str subclass, raises TypeError.
An unknown or malformed spelling in an exact str yields the same anticipated
failure, including a token from the other role. No rejected input is echoed.
Operational exceptions and internal defects propagate.

Check the supplied string length before comparing text. Object types permit
lengths 3, 4 and 6, and selectors require 7. Compare the complete text with
at most four fixed spellings. There is no hashing of supplied text, copying,
trimming, normalization or case folding. Work and auxiliary storage are
bounded independently of input length for an already supplied Python str.
Acquisition and JSON decoding have separate bounds.

Under AF-012, a blob admits only `content` for diagnostics. A commit or
annotated tag admits only `message` for potential substitution. The tag's
appended signature is excluded. A tree admits neither selector. Thus a
successful decode of `message` alone establishes no eligible field. Construction
and assurance independently establish the actual object type, field extraction,
provenance exclusions, original bytes and positive occurrence range. Vocabulary
membership establishes no repository membership or authorization. Native Git
byte tokens and JSON serialization remain separate contracts.

The [independent fixtures](../tests/qualification/vocabulary_cases.py) transcribe
AF-003 directly. Check both conversions against these literal answers and
reconcile edits by source token, position and character so repeated spellings
retain their multiplicity.

### Host boundaries for Phase 1C.16

**Owner decision.** Initially support Linux x86-64 with native unsigned
64-bit integers and the accepted CPython build. Python integer intermediates
may be wider. Mathematical domains, serialized widths and dimensional roles
remain unchanged. Establish host bounds at the consuming operation, explicitly
or by implication from established invariants. There is no configurable
general host ceiling, universal conversion API or additional host dimension.
Consider sharing a check only when concrete consumers require the same contract.

Under [DR-038](design-requirements.md#dr-038) and [Part III](software-architecture-part-3.md#kinds-of-limit),
distinguish (A) mathematical representation, (B) target API domain including
intermediates, (C) available extent, (D) applicable operational allowance,
(E) materialized layout and temporary storage, and (F) environmental
availability. Check applicable allowances prospectively in the consumer's
units. A representable request may still exceed an allowance or fail during
allocation. Callers account for overlapping lifetimes under applicable limits.
Propagate exhaustion and preserve provider failures under their own contracts.

| Consumer | What establishes the bound |
| --- | --- |
| [U64 and arithmetic](#checked-arithmetic-decisions-for-phase-1c3) | Exact U64 constituents preserve 0 through M. Subtraction and division checks precede sums and products. Check underflow, overflow and supplied result limits separately. A storage product is a byte count, without allocation authority. |
| [Ranges](#byte-ranges-and-checked-extents-for-phase-1c13) and [populations](#population-dimensions-and-membership-for-phase-1c14) | Representable exclusive ends and supplied numerical extents permit an empty range at the end. Zero-based membership uses strict inequality. Successor limits remain independent. No sequence is required, even above the signed maximum. |
| [Cursor](#immutable-bounded-byte-cursors-for-phase-1c5) and [reader](#checked-binary-u64-reading-for-phase-1c6) | Exact bytes establish a host-sized backing. For position p, upper bound u and request n, n ≤ u − p implies p + n ≤ u ≤ len(backing). This proves slice endpoints and bounds any bytes copy by the existing object's size. The `take` operation slices only after successful advancement. Subcursors retain the backing. A word read requires eight available bytes. |
| [Decimal and binary](../src/git_crypto_migrate/primitives/encoding.py) | At most 20 ASCII digits, with a lexical ceiling before integer conversion. Nonempty grammar precedes digit access. Unsigned binary input and output are exactly eight bytes. |
| [Frames](#canonical-frames-for-phase-1c7) | Check header plus payload in U64. Reading also checks the absolute endpoint and cursor extent, without copying the payload. Encoding checks the complete sequence length and inclusive output allowance before producing the header. See the layout proof below. |
| [Base64](#canonical-base64-for-phase-1c8) | Check padded expansion and both host layouts. Validated quartet structure bounds pad-bit indexing. Decoding reserves three bytes per quartet before removing padding and checks the ASCII copy and re-encoding. Limits count padded ASCII octets or actual decoded bytes per call. |
| [UTF-8](#strict-utf-8-for-phase-1c9) | Check actual bytes and uncached writer capacity on encode. On decode validate before conversion, count at most one scalar per byte and check input and widest output layout. Limits count output bytes or scalars respectively. Neither codec's logical limit covers peak live storage. |
| [Hashing](#elementary-hashing-for-phase-1c11) | Exact bytes bound each buffer. CPython 3.15.3 `Modules/_hashopenssl.c` splits each update into pieces at most INT_MAX for EVP. The algorithm ceiling, expected total and caller allowance apply across chunks. The remaining U64 count can exceed a single sequence length. |
| [Timestamps](#canonical-utc-timestamps-for-phase-1c10), [hexadecimal](#object-identifiers-and-af-003-hexadecimal-values-for-phase-1c12) and [tokens](#object-types-and-field-selectors-for-phase-1c15) | Check widths before conversion or lookup. The 20-character timestamp bounds numeric fields and validates the month before table access. Exact hash widths bound hex work to 135 characters and 64 raw bytes. Tokens use at most seven characters. |

**Frame layout proof.** Let H = 2^63 − 1 and p be the length of an existing
exact bytes payload. The logical frame has p + 8 bytes. On CPython 3.15.3
GIL, `Objects/bytesobject.c` checks the concatenation sum in `_PyBytes_Concat`.
For a fresh result, `_PyBytes_FromSize` also requires p + 8 + 33 ≤ H.
The 33 bytes include the terminator (`_PyBytesObject_SIZE` in
`Include/internal/pycore_bytesobject.h`). The input, eight-byte header and
result may overlap in lifetime.

The sequence check alone would miss the eight hypothetical payload lengths
H − 40 through H − 33 that fit the input layout but exceed the output layout.
On the reviewed Linux x86-64 kernel, `task_size_max()` in
`arch/x86/include/asm/page_64.h` bounds user address space below 2^56 bytes
even with five-level paging. The existing contiguous payload therefore implies
p + 41 ≤ H. This proof concerns representability, never free memory.
CPython rejects an oversized layout before allocation with OverflowError.
A representable allocation can still raise MemoryError. Recheck this implication
on a target or input representation change. If it ceases to hold, preflight
the complete bytes layout locally before encoding. Stream totals do not
acquire this single-object bound.

See the [Phase 1B.1 conversion reconciliation](../tests/qualification/README.md#phase-1c16-conversion-evidence)
for the individual controls and limits of the synthetic evidence.

## 4. Failure and independent evidence

Use explicit alternatives for anticipated invalid or unsupported input. Invalid internal constructor arguments can raise exceptions. Classify them at the boundary that knows whether the input was external or supposedly established. Preserve operational exhaustion, unavailable evidence, and defects separately. Never turn a failed read into end-of-input, a failed hash into a digest, or incomplete work into success. Do not use removable assertions for production checks.

[DR-038](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/design-requirements.md) separates representation bounds, chosen operational limits, and environmental availability. [VR-022](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/verification-requirements.md#vr-022-resource-exhaustion) separates checking the reported coverage of required work, enforcing limits during execution, and qualifying failure paths. Passing unit tests addresses only part of the third obligation. No independent object-count ceiling follows from this design.

## 5. Handoff to Phase 1B

These examples illustrate paired controls. Derive independent fixtures from the specifications before implementation. For each negative case establish the passing counterpart first and isolate one changed condition.

| Passing control | Perturbation or companion check | Expected observation |
| --- | --- | --- |
| Same SHA-256 bytes in three correctly typed fields | Exchange typed arguments and separately compare projected text | Static and runtime rejection at role-specific inputs. Equal text is expected. |
| SHA-256 OID with 32 bytes | Change only format to SHA-1 | Width failure even with an otherwise valid enum member |
| Decimal M and eight ff bytes | M + 1, trailing LF, leading zero, Boolean | Reject each in the corresponding input domain |
| General range (M, 0) in extent M | (M, 1), then use (M, 0) as an occurrence | Endpoint overflow and forbidden empty occurrence are different failures |
| (1, 6) in extent 7 | (1, 7) | Reject before a host slice can silently shorten the result |
| Empty frame of eight zero bytes | Append one byte | Exact decoder rejects. Cursor decoder consumes eight and leaves one. |
| Base64 /w== for byte ff | /x== | Reject nonzero pad bits even if a decoder returns ff |
| 2000-02-29T00:00:00Z | Change year to 1900 | Reject the invalid Gregorian date |
| Known-answer hash, one chunk and split chunks | Inject failure after a valid prefix | No completed digest for the requested stream |

Add independent known answers for each supported hash and encoding, arithmetic boundary products, conversion limits, truncated frames, invalid UTF-8, zero-length data, and failure before allocation. Exercise extreme lengths symbolically or with bounded test doubles. A round trip alone can preserve the same error in both directions.

**Approved decisions.** Adopt distinct source and destination classes and one algorithm-tagged AF Digest. Defer purpose-specific commitment wrappers to the first consuming interfaces. Keep general ranges empty-capable and occurrence ranges positive.

**Exit evidence.** Record reviewed contracts, independent fixture provenance, positive and negative typing controls, fault results, and full core coverage under the [Level 2 procedure](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/development.md#developer-quick-start). Apply the [assurance-first cycle](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/software-architecture-part-4.md#assurance-first-development) to independent interpretations. Qualify narrowly shared operations once against independent expectations. Implementation qualification remains outstanding.

Primary references include [AF-002 through AF-007 and AF-012](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/artifact-formats.md), [Part I on sharing](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/software-architecture.md#shared-primitives-and-independent-interpretation), and [Part III on resources](https://github.com/kytheros-com/git-crypto-migrate/blob/e329617ccc57851321ea686ac75226a04648f49e48fdd54c476bc0a97e1559d5/docs/software-architecture-part-3.md).

