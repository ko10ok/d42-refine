from datetime import datetime

from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_datetime_refinement():
    with given:
        value = datetime(2024, 1, 1, 12, 30)
        base = schema.datetime
        narrow = schema.datetime(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime(value)


def test_datetime_refine_does_not_mutate_inputs():
    value = datetime(2024, 1, 1, 12, 30)
    base = schema.datetime
    narrow = schema.datetime(value)

    res = refine(base, narrow)

    assert base == schema.datetime
    assert narrow == schema.datetime(value)

    assert res == schema.datetime(value)
