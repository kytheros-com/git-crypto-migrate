# Phase 1B fixture evidence

The subjects here are the fixtures and mathematical expectations themselves.
Keep imports independent of project code. Future implementation tests can
consume these records and compare observations against them. Production
coverage excludes this directory.

## Reproducing expectations

* The hand answers in `math_vectors.py` come from the approved
  [Phase 1A design](../../docs/Phase-1A-Mathematical-Values.md) §§2–5,
  AF-003 and AF-012. M is the decimal U64 ceiling. H simulates a signed
  64-bit host ceiling. Other ceilings are synthetic, including an intentionally
  wider host and policy to expose the representation check alone. No buffer
  or repository population is needed.
* Each arithmetic row carries the ordered signature, magnitudes, inclusive
  target ceiling and answer. Lower and upper describe the mathematical result
  outside the target interval. These labels make no diagnostic API decision.
  B models the result domain, including any applicable consumer limit.
  The scalar rows grant no operations on arbitrary dimensions.
* `math_oracles.py` evaluates unbounded integers after constituent validation.
  Distance reverses subtraction. Prefix answers come from sums in input order.
  A failed update leaves only the preceding totals available for inspection.
  For established nonnegative inputs the range oracle tests the exclusive
  end against M and the supplied extent separately. Conversion inputs without
  an extent model sizes, others model endpoints or element indices. Failure
  sets expose accidental multiple violations without assuming precedence.
* `test_math_evidence.py` checks literal pairs, all operand tuples from 0
  through 8 against ceilings 0 through 7, and symbolic extremes. Hypothesis
  draws full-width operands and bounds under the repository profiles.
  Use the seed or minimized example from a failure with the
  [development procedure](../../docs/development.md). Review discrepancies
  against the original contracts before preserving a regression.
* `substitutions()` pairs a valid signature with each one-slot role error.
  The same argument tuple applies to both calls. Membership controls include
  (0, 1) and (1, 2) returning true and (0, 0) returning false. OccurrenceCount and
  RecordCount were local labels until their promotion in Phase 1C.14.
  POSITIONS records true and false predicate answers. A mismatched role
  instead requires rejection.

### Phase 1C.16 conversion evidence

The eight [CONVERSIONS pairs](math_vectors.py) retain their original
[conversion_failures oracle](math_oracles.py). Each control has no failure
and each one-field change adds exactly the listed failure. H = 2^63 − 1,
M = 2^64 − 1. The oracle tests independent inequalities. Its synthetic
ceilings are fixtures, never production settings. See the
[consumer inventory](../../docs/Phase-1A-Mathematical-Values.md#host-boundaries-for-phase-1c16).

| Pair | Control and change | Disposition |
| --- | --- | --- |
| 1 · representation | M passes, M + 1 fails with both ceilings M + 1 | [U64](../../src/git_crypto_migrate/types/u64.py) enforces the mathematical domain. Both wider ceilings are synthetic. |
| 2 · host | H passes, H + 1 fails for host H | Signed sequence length domain. [Frame encoding](../../src/git_crypto_migrate/primitives/framing.py) checks it explicitly. H is a numerical boundary only. Headers and address space independently constrain materialization. |
| 3 · host | M passes at host M, fails at host H | The changed target is synthetic. M fits [unsigned binary](../../src/git_crypto_migrate/primitives/encoding.py) and a SHA-512 stream count. A future signed-size consumer must prove fit before use. |
| 4 · limit | 7 passes, 8 fails at allowance 7 | Independent inclusive operational allowance. For example, [hashing](../../src/git_crypto_migrate/primitives/hashing.py) checks expected bytes against the call limit before provider creation. |
| 5 · extent | Endpoint 7 passes, 8 fails in extent 7 | [Range containment](../../src/git_crypto_migrate/primitives/ranges.py) checks numerical extent. [Cursor advancement](../../src/git_crypto_migrate/primitives/cursor.py) additionally implies host fit from its backing. |
| 6 · index | 7 is an endpoint but no element of 7 | An empty range at 7 fits. [Membership](../../src/git_crypto_migrate/primitives/membership.py) excludes position 7. |
| 7 · index | 0 is an endpoint but no element of 0 | Empty backing permits zero-length consumption. Neither population has a member at count zero. |
| 8 · index | 6 passes, 7 fails as an index of 7 | Both numerical predicates admit the final member and exclude its successor. Actual sequence consumers must also establish identity and backing. |

The last three rows compare endpoint and element rules without casting
between dimensions. No fixture requires materializing an extreme value.
The [frame tests](../implementation/test_framing.py) substitute measured
lengths to isolate sequence checks and inject failure at final concatenation.
The [hash tests](../implementation/test_hashing.py) use a fake provider and
two symbolic lengths summing to H + 1 to exercise cumulative accounting.
These tests establish neither allocation capacity nor provider throughput.

## Independent dimensional inventory

The literal tuples in `test_math_evidence.py` repeat the signatures from
Phase 1A §§2–3 intentionally. Reading expected roles from the same declarations
would let a consistent error such as an EdgeCount sum returning ObjectCount
pass. The inventory includes the three scalar operations alongside the eight
dimensional arithmetic signatures, range construction and two membership
predicates. Accumulation uses successive additions.

The independent check enumerates ordered tuples over the ten input roles
and keeps those differing in exactly one slot. Comparing multiplicities
preserves duplicates as evidence. The original 26 slots at two controls
each gave 468 substitutions with nine alternatives per slot. The empty
population adds four slots at nine alternatives each, giving 504.
A well-typed false answer remains a successful predicate evaluation.

### Phase 1C.2 nominal values

`dimensional_roles.py` transcribes the seven approved roles from the
Phase 1A operation table. Reconcile them with Phase 1B.1 input roles
after setting aside U64 and the then-provisional OccurrenceCount and
RecordCount. The expected cross-role population is the Cartesian product
of the seven names without its diagonal. It is independent of production
declarations and the operation-specific substitutions above.

The implementation tests check each ordered pair at zero, one and M for
inequality and rejection as a constituent. Each constructor accepts only
a trusted U64, so wrapping a value of its own role also fails. Strict mypy
checks all 42 assignment directions with zero magnitudes. The
[dimensional templates](../fixtures/dimensions.toml) supply paired lines
for one passing and one failing file. Compare the full multiset of expected
diagnostics, including paths, line numbers, types and codes. These checks
establish nominal separation independently of operation calls.

### Phase 1C.14 population dimensions

The [owner decision](../../docs/Phase-1A-Mathematical-Values.md#population-dimensions-and-membership-for-phase-1c14)
promotes both counts. Retain the original seven-role inventory and 42 ordered
exchanges for historical consumers. The current nine core roles give 72
directions. ScalarCount contributes another 18 separately. The expanded
typing batch has 40 constructor and interface checks, 90 dimensional
assignments and 40 directions involving U64 or int. The Phase 1C.2 batch
originally had 98 lines of negative cases.

Preserve the position-first order in MEMBERSHIP and POSITIONS. Bind the
production keywords by role. Replay all 108 membership substitutions from
the original 504, including false controls. Separately, the
[call inventory](population_signatures.py) checks six new operand positions
against 16 alternatives each and both counts at 59 existing positions.
Reconcile the actual generated syntax and observed runtime roles against
the independent grouping by expected operand. Use equal magnitudes zero
and one in the runtime matrix.

For each family, use membership in the integer range starting at zero as
the individual oracle. Recover the full 256 by 256 square independently
by quotient and remainder. Each unordered unequal pair contributes one
member and one nonmember, and all 256 diagonal pairs are nonmembers.
For every member check the independent arithmetic oracle, the successor
role, membership of the successor and the separate operational limit.
Symbolic neighbors and full-width generated cases exercise the U64 ceiling.

### Phase 1C.3 checked arithmetic

`arithmetic.py` transcribes the [approved interfaces](../../docs/Phase-1A-Mathematical-Values.md#checked-arithmetic-decisions-for-phase-1c3)
and reconciles them with Phase 1B.1. The unchanged mathematical oracle
evaluates full integer results. A lower failure is underflow. For an
upper failure repeat the membership test at M. Failure there means
overflow, otherwise only the supplied limit was exceeded. No production
preconditions, enum values or declarations enter this derivation.

The implementation tests compare all 31 operand and limit slots with seven
alternative real roles at zero and one. Phase 1B.1 supplies operand swaps.
The separate bound controls use zero operands. A correctly typed successor
at limit zero returns LIMIT_EXCEEDED. A wrong bound still raises TypeError.
Static controls pair a valid batch with one isolated error per case, using
[expected diagnostics](../fixtures/arithmetic.toml) and matching notes too.
Prefix controls apply the same input sequences to the scalar, length and
two count additions. The caller retains the last successful total.

## Controls for future operations

For each signature, including range construction and containment, prepare
a well-typed call and assert its precise return type with typing.assert_type.
Preserve intermediate types through storage and advance. Pair with one
wrong-role argument at the same magnitude, including the intermediate
ObjectCount substitution. Keep deliberately defective source as inert
text under tests/fixtures/, excluded from ordinary recursive checks.
Materialize separate temporary .py files from the paired texts. Never
execute those files. From the checkout root use a separate invocation per file

```sh
.venv/bin/python -IB -m mypy --no-incremental src/git_crypto_migrate "$control"
```

Explicit paths replace configured roots. Retain the normal production gate
and include its root here for import resolution. Require clean success first,
then exit 1 with only the expected error on the changed line, checking the
argument, actual and required roles and diagnostic code such as arg-type.
Missing imports, unrelated errors and unexpected passes invalidate the control.

Independently construct genuine operands in runtime tests. Check exact result
classes and magnitudes, rejection reason, and no published failed update.
Exercise INVALID on construction and before zero products in both orders.
Boolean and int subclasses can satisfy static int annotations. Exercise
runtime subclass substitution and coercion traps even where typing passes.
At each consumer establish the actual host bounds before use or allocation,
including bounds implied by an existing backing.

Consumers must establish common origins or translate explicitly. For example,
pair two message offsets with a case changing only one origin to the object
at the same numeric offset. Where fixed coordinate types exist add static
swaps too. Defer actual field locations, membership, disjointness, occurrence
recognition and resource failure injection to consumers with evidence.
Under DR-038 and VR-022 these synthetic checks establish neither enforcement
during execution nor verification of reported work.

## Phase 1B.2 encoding evidence

[AF-003 and its examples](../../docs/artifact-formats.md), AF-007,
the [snapshot model](../../docs/mathematical-model.md#source-snapshot-commitment)
and Phase 1A §3 supply the contracts. `encoding_vectors.py` combines hand
answers from those examples with synthetic one-condition changes.
`encoding_oracles.py` contains arithmetic and grammar checks over supplied
values. The two evidence modules independently list required categories,
check multiplicities and compare literal and generated answers. Use the
existing Level 1 and Level 2 commands from the repository root.

### Wire values

* Decimal weights are powers of ten. Check width before arithmetic.
  A 21-digit positive decimal necessarily also exceeds U64. The width
  label identifies the early check, while M + 1 isolates overflow at
  20 digits. Consumer limits are separate synthetic constraints.
* Base-256 weights run from 256⁷ to 1. Single-bit controls assign a byte
  position and a bit independently. Frame literals include the consumed
  length and next position from origin three. For a supplied interval the
  endpoint relation checks header availability, then adds the declared
  payload length mathematically. Exact consumption requires equality
  with the extent. A stream can have valid initial endpoints and a
  malformed suffix. No general stream grammar is implied for AF-007.
* Size tests use symbolic payload lengths and zero or eight preceding
  bytes. M, H and small ceilings model separate targets. Base64 expansion
  uses four bytes per started triple and is checked against the inverse
  capacity of complete quartets. No universal materialization limit follows.

### Text values

* The six AF-003 role, prefix and width combinations are transcribed
  separately from the test grammar. Repeated literal octets and mixed
  nibble pairs check order. A different complete tag can be well formed
  yet incompatible with a specified field. Identical SHA-256 spelling
  cannot prove source, destination or digest role. Git occurrence tokens
  have their own case and width rules outside this grammar.
* The Base64 hand answers include AF-003 examples and the RFC 4648
  section 10 f through foobar sequence. Split octet bits into sextets
  and zero-fill the final group. Separately check alphabet, placement
  and unused low bits. Enumerate every nonzero unused suffix per short
  input. Python's decoder witnesses the same decoded bytes despite those
  bits, so successful decoding alone supplies insufficient evidence.
* UTF-8 expectations lay scalar bits into prefix and continuation fields.
  Inspect malformed patterns separately and cross-check strict Python
  decoding. Preserve NUL, noncharacters, U+FEFF and distinct composed
  and decomposed sequences. AF-004 through AF-006 BOM restrictions apply
  at artifact or collection boundaries. No JSON parsing is exercised.
* Timestamp spelling uses a whole ASCII match followed by range checks
  and Gregorian divisibility rules. Compare all month ends across
  1601–2000 with the next calendar ordinal. Python calendar operations
  cross-check selected dates without defining the admitted syntax.

The checks exercise fixture consistency only. Production consumers still
need exact input and result types, rejection and cursor behavior, bounded
work before allocation, failure injection, field bindings and coverage.
No hashing, stream commitment or artifact interpretation is qualified.

## Phase 1B.3 elementary SHA evidence

Only finite sequences of whole bytes are inputs. All update sizes, cuts,
cursors and cumulative lengths use bytes. The CSV bits column preserves
NIST source metadata solely to check the conversion. No partial inputs
or bit-based interfaces are modeled.

### External answers and reproduction

The offline table [sha.csv](sha.csv) contains one answer per record.
Read the ASCII CSV in order, with LF endings. Decode message and md as
hex octets except for the explicit repetition below. The inventory key
is (algorithm, source, bytes). Archive and table checksums identify the
reviewed inputs and extraction. They do not authenticate the publisher.

* On 2026-12-26 the development VM retrieved the
  [NIST CAVP byte archive](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Algorithm-Validation-Program/documents/shs/shabytetestvectors.zip)
  by HTTPS with curl following redirects from the
  [secure hashing program](https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/secure-hashing).
  The SHA-256 of shabytetestvectors.zip measured with GNU sha256sum 9.4 was
  `929ef80b7b3418aca026643f6f248815913b60e01741a44bba9e118067f4c9b8`.
  Within shabytetestvectors/ use CAVS 11.0 members named by the uppercase
  algorithm followed by ShortMsg.rsp or LongMsg.rsp.
* For each of sha1, sha256 and sha512 in order, take every ShortMsg
  record, then the first two LongMsg records in file order. Identify
  each by member and Len. The first two algorithms cover 0 through 64
  bytes plus 163 and 262. SHA-512 covers 0 through 128 plus 227 and 326.
  Copy Len to bits, require remainder zero on division by eight and
  store the quotient in bytes. Copy Msg and MD hex without line endings.
  Only for Len = 0 replace the source placeholder 00 with an empty field.
  These 265 records are the NIST answers.
* Next append eight pattern records per algorithm for lengths absent
  from those files. For SHA-1 and SHA-256 use 65, 118–121 and 127–129.
  For SHA-512 use 129, 238–241 and 255–257. Octet i starting at zero is
  (131 × i) modulo 256. On the same date supply the raw bytes without
  terminator to `gpg --homedir "$scratch" --no-options --batch --print-md "$algorithm"`
  using a disposable private directory, uppercase SHA1, SHA256 or SHA512,
  GnuPG 2.4.4 and Libgcrypt 1.10.3. Remove output whitespace and lowercase
  the hex. These are independent supplemental answers with no CAVP status.
* Finally append [RFC 6234](https://www.rfc-editor.org/rfc/rfc6234.html)
  SHA test driver examples TEST1 (ASCII abc) and TEST3 (one million ASCII
  a octets represented by repeat-61). Concatenate the published digest
  fragments and lowercase the hex. Leave bits empty for all non-CAVP rows.
  The resulting CSV SHA-256 is
  `d153bbd7960a13c46830c0bf08f5640fde66beb0113315d57994f6efb54f00cd`.

Normal checks require only the committed fixture inputs and the existing
development environment. Run `sh scripts/test.sh tests/qualification/test_hash_evidence.py`
for focused checks. No extraction tools, network, keys or archive required.
The table identity check detects drift. Separate tests check the population,
source lengths, widths and digest comparisons without relying on that check.

### Scope of the checks

* `hash_vectors.py` records AF-003 roles and [Phase 1A](../../docs/Phase-1A-Mathematical-Values.md)
  §§2–4 scenarios. The six admitted bindings represent independent field
  roles. DR-002 migration pairs are a separate constraint. All six ordered
  substitutions among the three SHA-256 roles retain identical TEST1 bytes.
  Require role rejection in future consuming interfaces even when the
  algorithm and bytes coincide. No example establishes a Git preimage,
  domain, artifact binding, stream provenance or authorization.
* Compare hashlib observations to the external answers for every schedule.
  Count schedules by construction even when small inputs give identical
  chunks. Through 326 bytes, exercise every two-part cut, single octets
  (zero updates on empty input), one update, consecutive empty updates
  and two deterministic strides. Thus all available neighboring block and
  padding cuts occur. TEST3 uses four linear schedules with no exhaustive
  splits. Reconstruction and digest checks have separate assertions.
* [FIPS 180-4](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf)
  §§5.1 and 6 bound the message strictly below 2⁶⁴ or 2¹²⁸ bits.
  Divide the largest permitted bit count by eight with floor division.
  The limits apply before internal padding. Eight caller-supplied header
  bytes count in full. Each symbolic target is isolated. Apply the minimum
  of all applicable bounds in context, including U64 where required.
  Host limits constrain materialization and need not cap streaming totals.
  H and 17 simulate host and operational ceilings. No provider enforcement
  or allocation is inferred from arithmetic checks.
* Scenario rows describe requested chunks, successfully consumed byte count,
  fault stage, outcome and publication permission. A read interrupted before
  any data denies completion even when the control is empty. An early end
  after a leaves a valid supplied prefix and an incomplete request for abc.
  Failure labels describe evidence obligations without selecting a public
  exception API. Inject these faults when interfaces exist, including
  unavailable algorithms, provider errors and invalid returned objects.
  The checks here validate records and library observations only.
