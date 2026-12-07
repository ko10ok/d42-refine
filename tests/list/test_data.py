from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    with given:
        sch = schema.list(schema.int)
        expected = substitute(sch, [1, 2, 3])

    with when:
        res = refine(sch, [1, 2, 3])

    with then:
        assert res == expected
        assert is_refinement(sch, [1, 2, 3])


def test_data_refinement_supports_ellipsis():
    with given:
        sch = schema.list([schema.int, ...])

    with when:
        res = refine(sch, [1, 2, 3])

    with then:
        assert res == substitute(sch, [1, 2, 3])
