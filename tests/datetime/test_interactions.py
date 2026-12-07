from datetime import datetime

from baby_steps import given, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_date_is_not_datetime_refinement_error():
    with given:
        base = schema.datetime

    with when, raises(RefinementError):
        refine(base, schema.date)


def test_datetime_patch_does_not_mix_with_date():
    with raises(RefinementError):
        refine(schema.datetime, patch.date)


def test_datetime_refines_with_any_branch():
    value = datetime(2024, 1, 1, 12, 0)
    narrow = schema.any(schema.datetime(value))

    assert refine(schema.datetime, narrow) == schema.datetime(value)


def test_datetime_refines_with_alias():
    value = datetime(2024, 1, 1, 12, 0)
    narrow = schema.alias("Moment", schema.datetime(value))

    assert refine(schema.datetime, narrow) == schema.datetime(value)
