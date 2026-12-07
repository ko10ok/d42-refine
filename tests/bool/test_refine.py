from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_bool_value_refinement():
    with given:
        base = schema.bool

    with when:
        res = refine(base, schema.bool(True))

    with then:
        assert res == schema.bool(True)
