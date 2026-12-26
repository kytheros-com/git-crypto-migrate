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
  RecordCount are local labels for matching populations pending API design.
  POSITIONS records true and false predicate answers. A mismatched role
  instead requires rejection.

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

## Controls when interfaces exist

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
Check actual host targets before allocation. The scaffold supplies no such
interfaces yet.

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
