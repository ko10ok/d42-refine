from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_any_data_refinement_is_substitution():
    with given:
        any_schema = schema.any(schema.int, schema.str)

    with when:
        res = refine(any_schema, 1)

    with then:
        assert res == substitute(any_schema, 1)
        assert is_refinement(any_schema, 1)
