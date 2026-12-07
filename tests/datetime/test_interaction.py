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
