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
