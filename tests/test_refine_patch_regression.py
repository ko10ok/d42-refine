from datetime import date, datetime

from d42 import schema
from pytest import raises

from d42_refine import (
    RefinementError,
    disable_schema_substitution,
    enable_schema_substitution,
    patch,
    refine,
)


def test_bool_is_not_a_subtype_of_int():
    with raises(RefinementError):
        refine(schema.int.min(0).max(1), schema.bool)


def test_datetime_is_not_a_subtype_of_date():
    with raises(RefinementError):
        refine(schema.date, schema.datetime(datetime(2024, 1, 1)))


def test_date_value_is_still_checked():
    assert refine(
        schema.date(date(2024, 1, 1)),
        schema.date(date(2024, 1, 1)),
    ) == schema.date(date(2024, 1, 1))


def test_percent_operator_still_refines_schemas():
    current = schema.int.min(1).max(10)
    narrow = schema.int.min(2).max(9)

    enable_schema_substitution()
    try:
        res = current % narrow
    finally:
        disable_schema_substitution()

    assert res == narrow


def test_percent_operator_refines_patches():
    current = schema.int.min(1).max(10)

    enable_schema_substitution()
    try:
        res = current % patch.int.max(5)
    finally:
        disable_schema_substitution()

    assert res == schema.int.min(1).max(5)


def test_percent_operator_does_not_change_data_substitution():
    current = schema.int.min(1).max(10)

    enable_schema_substitution()
    try:
        res = current % 5
    finally:
        disable_schema_substitution()

    assert res == 5


def test_refine_data_substitution_is_unchanged():
    assert refine(schema.str, "hello") == "hello"
    assert refine(schema.int, 42) == 42
