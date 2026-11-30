from datetime import date, datetime
from typing import Any
from uuid import UUID

import pytest
from baby_steps import given, then, when
from d42 import schema, validate
from d42.declaration import Props, Schema
from pytest import raises

from d42_refine import (
    RefinementError,
    disable_schema_substitution,
    enable_schema_substitution,
    refine,
)

UUID_VALUE_1 = UUID("00000000-0000-4000-8000-000000000001")
UUID_VALUE_2 = UUID("00000000-0000-4000-8000-000000000002")


@pytest.mark.parametrize(("base", "narrow", "expected"), [
    (
        schema.none,
        schema.any(schema.none, schema.none),
        schema.any(schema.none, schema.none),
    ),
    (
        schema.bool,
        schema.any(schema.bool(True), schema.bool(False)),
        schema.any(schema.bool(True), schema.bool(False)),
    ),
    (
        schema.int.min(0),
        schema.any(schema.int(1), schema.int(2)),
        schema.any(schema.int(1), schema.int(2)),
    ),
    (
        schema.float.min(0.0),
        schema.any(schema.float(1.0), schema.float(2.0)),
        schema.any(schema.float(1.0), schema.float(2.0)),
    ),
    (
        schema.str.len(1, 5),
        schema.any(schema.str("3"), schema.str("4")),
        schema.any(schema.str("3"), schema.str("4")),
    ),
    (
        schema.bytes.len(1, 2),
        schema.any(schema.bytes(b"a"), schema.bytes(b"b")),
        schema.any(schema.bytes(b"a"), schema.bytes(b"b")),
    ),
    (
        schema.date,
        schema.any(schema.date(date(2024, 1, 1)), schema.date(date(2024, 1, 2))),
        schema.any(schema.date(date(2024, 1, 1)), schema.date(date(2024, 1, 2))),
    ),
    (
        schema.datetime,
        schema.any(
            schema.datetime(datetime(2024, 1, 1, 12, 0)),
            schema.datetime(datetime(2024, 1, 2, 12, 0)),
        ),
        schema.any(
            schema.datetime(datetime(2024, 1, 1, 12, 0)),
            schema.datetime(datetime(2024, 1, 2, 12, 0)),
        ),
    ),
    (
        schema.uuid4,
        schema.any(schema.uuid4(UUID_VALUE_1), schema.uuid4(UUID_VALUE_2)),
        schema.any(schema.uuid4(UUID_VALUE_1), schema.uuid4(UUID_VALUE_2)),
    ),
    (
        schema.list(schema.int),
        schema.any(
            schema.list([schema.int(1)]),
            schema.list([schema.int(2)]),
        ),
        schema.any(
            schema.list([schema.int(1)]),
            schema.list([schema.int(2)]),
        ),
    ),
    (
        schema.dict({"id": schema.int}),
        schema.any(
            schema.dict({"id": schema.int(1)}),
            schema.dict({"id": schema.int(2)}),
        ),
        schema.any(
            schema.dict({"id": schema.int(1)}),
            schema.dict({"id": schema.int(2)}),
        ),
    ),
    (
        schema.any(schema.int, schema.str),
        schema.any(schema.int(1), schema.str("x")),
        schema.any(schema.int(1), schema.str("x")),
    ),
])
def test_any_branch_splitting_for_all_types(base: Any, narrow: Any, expected: Any):
    with given:
        pass

    with when:
        res = refine(base, narrow)

    with then:
        assert res == expected


def test_any_branch_splitting_with_alias_base():
    with given:
        user_id = schema.alias("UserId", schema.int.min(0))
        narrow = schema.any(schema.int(1), schema.int(2))

    with when:
        res = refine(user_id, narrow)

    with then:
        assert res == schema.any(
            schema.alias("UserId", schema.int(1)),
            schema.alias("UserId", schema.int(2)),
        )


def test_any_branch_splitting_with_alias_branches():
    with given:
        narrow = schema.any(
            schema.alias("First", schema.int(1)),
            schema.alias("Second", schema.int(2)),
        )

    with when:
        res = refine(schema.int.min(0), narrow)

    with then:
        assert res == schema.any(schema.int(1), schema.int(2))


def test_any_single_branch_is_collapsed():
    with given:
        narrow = schema.any(schema.str("3"))

    with when:
        res = refine(schema.str, narrow)

    with then:
        assert res == schema.str("3")


def test_any_branches_are_split_and_validated():
    with given:
        res = refine(
            schema.str.len(1, 5),
            schema.any(schema.str("3"), schema.str("4")),
        )

    with when:
        valid_3 = validate(res, "3")
        valid_4 = validate(res, "4")
        invalid_5 = validate(res, "5")

    with then:
        assert not valid_3.has_errors()
        assert not valid_4.has_errors()
        assert invalid_5.has_errors()


def test_any_branch_incompatible_with_base_error():
    with given:
        narrow = schema.any(schema.int(1), schema.str("x"))

    with when, raises(RefinementError):
        refine(schema.int.min(0), narrow)


def test_any_branch_out_of_range_error():
    with given:
        narrow = schema.any(schema.int(1), schema.int(3))

    with when, raises(RefinementError):
        refine(schema.int.min(2), narrow)


def test_any_branch_splitting_with_operator():
    with given:
        base = schema.str
        narrow = schema.any(schema.str("3"), schema.str("4"))

    with when:
        enable_schema_substitution()
        try:
            res = base % narrow
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.any(schema.str("3"), schema.str("4"))


class EvenIntSchema(Schema[Props]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit(self, **kwargs)

    def __d42_refine__(self, refiner: Any, *, narrow: Any, path: Any) -> "EvenIntSchema":
        if not isinstance(narrow, EvenIntSchema):
            raise RefinementError("EvenIntSchema can only be refined with EvenIntSchema")
        return EvenIntSchema()


def test_any_branch_splitting_with_custom_schema():
    with given:
        base = EvenIntSchema()
        narrow = schema.any(EvenIntSchema(), EvenIntSchema())

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.any(EvenIntSchema(), EvenIntSchema())
