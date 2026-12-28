"""Exact AF-003 artifact text conversions without contextual interpretation."""

from ..types.vocabulary import FieldSelector, ObjectType, TokenFailure


def encode_object_type(*, value: ObjectType) -> str:
    if type(value) is not ObjectType:
        raise TypeError("expected exact ObjectType")
    return value.value


def decode_object_type(*, text: str) -> ObjectType | TokenFailure:
    if type(text) is not str:
        raise TypeError("expected exact str")
    if len(text) not in (3, 4, 6):
        return TokenFailure.INVALID_TOKEN
    for member in ObjectType:
        if text == member.value:
            return member
    return TokenFailure.INVALID_TOKEN


def encode_field_selector(*, value: FieldSelector) -> str:
    if type(value) is not FieldSelector:
        raise TypeError("expected exact FieldSelector")
    return value.value


def decode_field_selector(*, text: str) -> FieldSelector | TokenFailure:
    if type(text) is not str:
        raise TypeError("expected exact str")
    if len(text) != 7:
        return TokenFailure.INVALID_TOKEN
    for member in FieldSelector:
        if text == member.value:
            return member
    return TokenFailure.INVALID_TOKEN
