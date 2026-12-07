from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_numeric_any_branch_splitting():
    narrow = schema.any(schema.numeric("1"), schema.numeric("2"))

    assert refine(schema.numeric.min(0), narrow) == narrow


def test_numeric_any_branch_out_of_range_error():
    narrow = schema.any(schema.numeric("1"), schema.numeric("3"))

    with raises(RefinementError):
        refine(schema.numeric.min(2), narrow)
