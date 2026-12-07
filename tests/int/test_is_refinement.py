from baby_steps import given, then, when
from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_invalid_data():
    with given:
        sch = schema.int

    with when:
        res = is_refinement(sch, "abc")

    with then:
        assert res is False
