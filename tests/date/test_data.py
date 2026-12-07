from datetime import date

from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    value = date(2024, 1, 1)

    with given:
        expected = substitute(schema.date, value)

    with when:
        res = refine(schema.date, value)

    with then:
        assert res == expected
        assert is_refinement(schema.date, value)
