"""Closed AF-003 token domains. Callers establish object and field context."""

from enum import Enum, auto, unique


@unique
class ObjectType(Enum):
    BLOB = "blob"
    TREE = "tree"
    COMMIT = "commit"
    TAG = "tag"


@unique
class FieldSelector(Enum):
    CONTENT = "content"
    MESSAGE = "message"


class TokenFailure(Enum):
    INVALID_TOKEN = auto()
