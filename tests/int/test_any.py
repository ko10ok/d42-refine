from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_int_any_branch_splitting():
    narrow = schema.any(schema.int(1), schema.int(2))

    assert refine(schema.int.min(0), narrow) == narrow


def test_int_any_branch_out_of_range_error():
    narrow = schema.any(schema.int(1), schema.int(3))

    with raises(RefinementError):
        refine(schema.int.min(2), narrow)
