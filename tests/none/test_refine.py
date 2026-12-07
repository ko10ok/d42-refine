from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_none_refinement():
    with given:
        base = schema.none

    with when:
        res = refine(base, schema.none)

    with then:
        assert res == schema.none


def test_none_refine_does_not_mutate_inputs():
    base = schema.none
    narrow = schema.none

    res = refine(base, narrow)

    assert base == schema.none
    assert narrow == schema.none

    assert res == schema.none
