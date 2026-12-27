"""Phase 1C.5 test call inventory and independent position-based requirements."""

from collections import Counter

from .dimensional_roles import ROLES

CALLS = {
    "Cursor": (
        {
            "backing": "bytes",
            "lower": "ByteOffset",
            "position": "ByteOffset",
            "upper": "ByteOffset",
        },
        "Cursor",
    ),
    "Taken": ({"payload": "bytes", "advanced": "Cursor"}, "Taken"),
    "Split": ({"child": "Cursor", "parent": "Cursor"}, "Split"),
    "complete": ({"backing": "bytes"}, "Cursor"),
    "remaining": ({"cursor": "Cursor"}, "ByteLength"),
    "at_end": ({"cursor": "Cursor"}, "bool"),
    "advance": ({"cursor": "Cursor", "length": "ByteLength"}, "Cursor | CursorFailure"),
    "take": ({"cursor": "Cursor", "length": "ByteLength"}, "Taken | CursorFailure"),
    "subcursor": ({"cursor": "Cursor", "length": "ByteLength"}, "Split | CursorFailure"),
}
TYPES = (
    *ROLES,
    "U64",
    "int",
    "bool",
    "bytes",
    "bytearray",
    "memoryview",
    "str",
    "Cursor",
    "Taken",
    "Split",
    "CursorFailure",
)
type Case = tuple[str, str, str, str]


def required_cases() -> Counter[Case]:
    # Group by domain independently of the generated signatures and role list.
    positions = {
        "bytes": "Cursor.backing complete.backing Taken.payload",
        "ByteOffset": "Cursor.lower Cursor.position Cursor.upper",
        "ByteLength": "advance.length take.length subcursor.length",
        "Cursor": "remaining.cursor at_end.cursor advance.cursor take.cursor subcursor.cursor Taken.advanced Split.child Split.parent",
    }
    supply = set(
        (
            "ByteOffset ByteLength ObjectCount EdgeCount OccurrenceIndex RecordOrdinal "
            "BytesPerObject U64 int bool bytes bytearray memoryview str Cursor Taken Split CursorFailure"
        ).split()
    )
    cases: Counter[Case] = Counter()
    for role, names in positions.items():
        for name in names.split():
            fn, key = name.split(".")
            for other in supply - {role}:
                cases[fn, key, role, other] += 1
    assert len(cases) == 17 * 17 and cases.total() == len(cases)
    return cases
