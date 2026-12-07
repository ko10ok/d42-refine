from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_int_refine_returns_schema():
    assert isinstance(refine(schema.int.min(1), schema.int.min(3)), Schema)


def test_int_refine_with_any_returns_schema():
    narrow = schema.any(schema.int(1), schema.int(2))

    assert isinstance(refine(schema.int, narrow), Schema)


def test_int_refine_data_returns_schema():
    assert isinstance(refine(schema.int, 1), Schema)
