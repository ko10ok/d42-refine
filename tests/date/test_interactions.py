from datetime import date, datetime

from baby_steps import given, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_datetime_is_not_date_refinement_error():
    with given:
        value = datetime(2024, 1, 1, 12, 30)
        base = schema.date

    with when, raises(RefinementError):
        refine(base, schema.datetime(value))


def test_datetime_is_not_a_subtype_of_date():
    with raises(RefinementError):
        refine(schema.date, schema.datetime(datetime(2024, 1, 1)))


def test_date_patch_does_not_mix_with_datetime():
    with raises(RefinementError):
        refine(schema.date, patch.datetime)


def test_date_refines_with_any_branch():
    value = date(2024, 1, 1)
    narrow = schema.any(schema.date(value))

    assert refine(schema.date, narrow) == schema.date(value)


def test_date_refines_with_alias():
    value = date(2024, 1, 1)
    narrow = schema.alias("Day", schema.date(value))

    assert refine(schema.date, narrow) == schema.date(value)
