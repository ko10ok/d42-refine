from datetime import date

from d42 import schema

from d42_refine import refine


def test_date_any_branch_splitting():
    narrow = schema.any(
        schema.date(date(2024, 1, 1)),
        schema.date(date(2024, 1, 2)),
    )

    assert refine(schema.date, narrow) == narrow
