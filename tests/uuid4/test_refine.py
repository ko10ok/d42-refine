from uuid import uuid4

from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_uuid4_refinement():
    with given:
        value = uuid4()
        base = schema.uuid4
        narrow = schema.uuid4(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.uuid4(value)


def test_uuid4_refine_does_not_mutate_inputs():
    value = uuid4()
    base = schema.uuid4
    narrow = schema.uuid4(value)

    res = refine(base, narrow)

    assert base == schema.uuid4
    assert narrow == schema.uuid4(value)

    assert res == schema.uuid4(value)
