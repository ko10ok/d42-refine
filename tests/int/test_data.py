from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    with given:
        expected = substitute(schema.int, 1)

    with when:
        res = refine(schema.int, 1)

    with then:
        assert res == expected
        assert is_refinement(schema.int, 1)


def test_refine_data_substitution_is_unchanged():
    assert refine(schema.int, 42) == 42
