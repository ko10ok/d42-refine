from datetime import date

from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    assert is_refinement(schema.date, schema.date(date(2024, 1, 1))) is True


def test_is_refinement_invalid_refinement():
    current = schema.date(date(2024, 1, 1))
    narrow = schema.date(date(2024, 1, 2))

    assert is_refinement(current, narrow) is False
