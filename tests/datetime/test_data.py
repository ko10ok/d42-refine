from datetime import datetime

from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    value = datetime(2024, 1, 1, 12, 30)

    with given:
        expected = substitute(schema.datetime, value)

    with when:
        res = refine(schema.datetime, value)

    with then:
        assert res == expected
        assert is_refinement(schema.datetime, value)
