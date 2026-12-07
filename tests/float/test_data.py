from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    with given:
        expected = substitute(schema.float, 1.5)

    with when:
        res = refine(schema.float, 1.5)

    with then:
        assert res == expected
        assert is_refinement(schema.float, 1.5)
