from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    with given:
        expected = substitute(schema.str, "abc")

    with when:
        res = refine(schema.str, "abc")

    with then:
        assert res == expected
        assert is_refinement(schema.str, "abc")


def test_refine_data_substitution_is_unchanged():
    assert refine(schema.str, "hello") == "hello"
