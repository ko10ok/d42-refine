from datetime import date, datetime
from typing import Any
from uuid import uuid4

import pytest
from baby_steps import given, then, when
from d42 import optional, schema
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import (
    disable_schema_substitution,
    enable_schema_substitution,
    is_enabled,
    is_refinement,
    refine,
)


@pytest.mark.parametrize(("sch", "value"), [
    (schema.none, None),
    (schema.bool, True),
    (schema.int, 1),
    (schema.float, 1.5),
    (schema.str, "abc"),
    (schema.bytes, b"abc"),
    (schema.uuid4, uuid4()),
    (schema.date, date(2024, 1, 1)),
    (schema.datetime, datetime(2024, 1, 1, 12, 30)),
    (schema.list(schema.int), [1, 2, 3]),
    (schema.dict({"id": schema.int}), {"id": 1}),
])
def test_data_refinement_is_substitution(sch: Any, value: Any):
    with given:
        expected = substitute(sch, value)

    with when:
        res = refine(sch, value)

    with then:
        assert res == expected
        assert is_refinement(sch, value)


def test_data_refinement_supports_partial_dict():
    with given:
        sch = schema.dict({
            "id": schema.int,
            "name": schema.str,
        })

    with when:
        res = refine(sch, {"id": 1})

    with then:
        assert res == substitute(sch, {"id": 1})
        assert res["name"] == schema.str


def test_data_refinement_supports_ellipsis():
    with given:
        sch = schema.list([schema.int, ...])

    with when:
        res = refine(sch, [1, 2, 3])

    with then:
        assert res == substitute(sch, [1, 2, 3])


def test_data_refinement_supports_optional_absent():
    with given:
        sch = schema.dict({
            "id": schema.int,
            optional("deleted_at"): schema.str,
        })

    with when:
        res = refine(sch, {
            "id": 1,
            "deleted_at": optional.absent,
        })

    with then:
        assert res == substitute(sch, {
            "id": 1,
            "deleted_at": optional.absent,
        })


def test_is_refinement_invalid_data():
    with given:
        sch = schema.int

    with when:
        res = is_refinement(sch, "abc")

    with then:
        assert res is False


def test_operator_disabled_by_default():
    with given:
        sch = schema.int

    with when, raises(SubstitutionError):
        sch % schema.int.min(1)

    with then:
        assert not is_enabled()


def test_enable_schema_substitution():
    with given:
        sch = schema.int

    with when:
        enable_schema_substitution()
        try:
            res = sch % schema.int.min(1)
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.int.min(1)
        assert not is_enabled()


def test_enable_schema_substitution_keeps_data_substitution():
    with given:
        sch = schema.str.len(1, 5)

    with when:
        enable_schema_substitution()
        try:
            res = sch % "abc"
        finally:
            disable_schema_substitution()

    with then:
        assert res == substitute(sch, "abc")


def test_enable_schema_substitution_idempotent():
    with given:
        sch = schema.int

    with when:
        enable_schema_substitution()
        enable_schema_substitution()
        try:
            res = sch % schema.int.min(1)
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.int.min(1)
