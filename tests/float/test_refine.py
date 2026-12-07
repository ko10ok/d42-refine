from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_float_refinement():
    with given:
        base = schema.float.min(1.0).max(10.0)
        narrow = schema.float.min(2.0).max(8.0)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.float.min(2.0).max(8.0)


def test_float_empty_range_error():
    with given:
        base = schema.float.min(1.0).max(10.0)
        narrow = schema.float.min(8.0).max(2.0)

    with when, raises(RefinementError, match="range is empty"):
        refine(base, narrow)


def test_float_refine_does_not_mutate_inputs():
    base = schema.float.min(1.0).max(10.0)
    narrow = schema.float.min(2.0).max(8.0)

    res = refine(base, narrow)

    assert base == schema.float.min(1.0).max(10.0)
    assert narrow == schema.float.min(2.0).max(8.0)

    assert res == schema.float.min(2.0).max(8.0)
