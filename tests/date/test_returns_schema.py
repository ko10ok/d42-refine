from datetime import date

from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_date_refine_returns_schema():
    assert isinstance(refine(schema.date, schema.date(date(2024, 1, 1))), Schema)
