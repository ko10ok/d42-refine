from datetime import datetime

from d42 import schema

from d42_refine import refine


def test_datetime_any_branch_splitting():
    narrow = schema.any(
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        schema.datetime(datetime(2024, 1, 2, 12, 0)),
    )

    assert refine(schema.datetime, narrow) == narrow
