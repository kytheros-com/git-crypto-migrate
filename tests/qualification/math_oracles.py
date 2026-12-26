"""Mathematical expectations over fixture data only."""

from .math_vectors import Conversion, M, Operation, Range


def constituent(value: object) -> str | None:
    if type(value) is not int:
        return "type"
    return None if 0 <= value <= M else "domain"


def arithmetic(op: Operation, args: tuple[int, ...], bound: int) -> int | str:
    """Given established roles and U64 inputs, intersect the result with [0,B]."""
    assert len(args) == len(op.inputs)
    assert constituent(bound) is None and all(constituent(x) is None for x in args)
    match op.name:
        case "add" | "advance" | "lengths" | "objects" | "edges":
            result = sum(args)
        case "subtract":
            result = args[0] - args[1]
        case "distance":
            result = args[1] - args[0]
        case "multiply" | "storage":
            result = args[0] * args[1]
        case "next_index" | "next_record":
            result = args[0] + 1
        case _:
            raise ValueError(op)
    if 0 <= result <= bound:
        return result
    return "lower" if result < 0 else "upper"


def range_failures(span: Range) -> set[str]:
    end = span.offset + span.length
    errors = set()
    if end > M:
        errors.add("overflow")
    if span.occurrence and span.length == 0:
        errors.add("empty")
    if span.extent is not None and end > span.extent:
        errors.add("extent")
    return errors


def conversion_failures(case: Conversion) -> set[str]:
    errors = set()
    for name, ceiling in (("representation", M), ("host", case.host), ("limit", case.limit)):
        if case.value > ceiling:
            errors.add(name)
    if case.extent is not None:
        if case.is_index and case.value >= case.extent:
            errors.add("index")
        if not case.is_index and case.value > case.extent:
            errors.add("extent")
    return errors
