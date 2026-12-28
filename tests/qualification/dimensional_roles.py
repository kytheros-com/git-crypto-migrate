"""Phase 1A §2 dimensional inputs selected for Phase 1C.2, independent of production."""

ROLES = (
    "ByteOffset",
    "ByteLength",
    "ObjectCount",
    "EdgeCount",
    "OccurrenceIndex",
    "RecordOrdinal",
    "BytesPerObject",
)

# Ordered as required role, supplied role. Counts were provisional in Phase 1C.2.
CROSS_ROLE = {(target, source) for target in ROLES for source in ROLES if target != source}

# Phase 1C.14 adds to the historical inventory without changing its consumers.
COUNTS = ("OccurrenceCount", "RecordCount")
CURRENT = (*ROLES, *COUNTS)
CURRENT_PAIRS = {(a, b) for a in CURRENT for b in CURRENT if a != b}
SCALAR_PAIRS = {(a, b) for r in CURRENT for a, b in ((r, "ScalarCount"), ("ScalarCount", r))}
