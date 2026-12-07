from datetime import datetime

from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_datetime_refine_returns_schema():
    assert isinstance(refine(schema.datetime, schema.datetime), Schema)


def test_datetime_refine_data_returns_schema():
    value = datetime(2024, 1, 1, 12, 0)

    assert isinstance(refine(schema.datetime, value), Schema)
