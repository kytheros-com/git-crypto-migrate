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

# Ordered as required role, supplied role. Membership counts remain provisional.
CROSS_ROLE = {(target, source) for target in ROLES for source in ROLES if target != source}
