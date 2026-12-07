from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_float_refinement():
    with given:
        base = schema.float.min(1.0).max(10.0)
        narrow = schema.float.min(2.0).max(8.0)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.float.min(2.0).max(8.0)
