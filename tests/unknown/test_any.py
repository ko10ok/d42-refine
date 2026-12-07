from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine

from .test_refine import unknown


def test_unknown_schema_any_branch_splitting():
    base = unknown(1)
    narrow = schema.any(unknown(1), unknown(1))

    assert refine(base, narrow) == narrow


def test_unknown_schema_any_branch_error():
    base = unknown(1)
    narrow = schema.any(unknown(1), unknown(2))

    with raises(RefinementError):
        refine(base, narrow)
