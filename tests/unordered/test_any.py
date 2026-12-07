from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_unordered_any_branch_splitting():
    narrow = schema.any(
        schema.unordered([schema.int(1)]),
        schema.unordered([schema.int(2)]),
    )

    assert refine(schema.unordered(schema.int), narrow) == narrow


def test_unordered_any_branch_mismatch_error():
    narrow = schema.any(schema.unordered([schema.str]))

    with raises(RefinementError):
        refine(schema.unordered(schema.int), narrow)
