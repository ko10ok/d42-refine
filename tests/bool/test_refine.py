from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_bool_value_refinement():
    with given:
        base = schema.bool

    with when:
        res = refine(base, schema.bool(True))

    with then:
        assert res == schema.bool(True)


def test_bool_fixed_value_requires_narrow_value():
    with given:
        base = schema.bool(True)

    with when, raises(RefinementError):
        refine(base, schema.bool)


def test_bool_refine_does_not_mutate_inputs():
    base = schema.bool
    narrow = schema.bool(True)

    res = refine(base, narrow)

    assert base == schema.bool
    assert narrow == schema.bool(True)

    assert res == schema.bool(True)
