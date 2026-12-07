from uuid import uuid4

from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    value = uuid4()

    with given:
        expected = substitute(schema.uuid4, value)

    with when:
        res = refine(schema.uuid4, value)

    with then:
        assert res == expected
        assert is_refinement(schema.uuid4, value)
