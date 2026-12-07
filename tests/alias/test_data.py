from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_alias_data_refinement_is_substitution():
    with given:
        alias = schema.alias("UserId", schema.int.min(1))

    with when:
        res = refine(alias, 1)

    with then:
        assert res == substitute(alias, 1)
        assert is_refinement(alias, 1)
