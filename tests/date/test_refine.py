from datetime import date

from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_date_refinement():
    with given:
        value = date(2024, 1, 1)
        base = schema.date
        narrow = schema.date(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.date(value)


def test_date_value_is_still_checked():
    assert refine(
        schema.date(date(2024, 1, 1)),
        schema.date(date(2024, 1, 1)),
    ) == schema.date(date(2024, 1, 1))


def test_date_refine_does_not_mutate_inputs():
    value = date(2024, 1, 1)
    base = schema.date
    narrow = schema.date(value)

    res = refine(base, narrow)

    assert base == schema.date
    assert narrow == schema.date(value)

    assert res == schema.date(value)
