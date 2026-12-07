from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_any_refine_returns_schema():
    narrow = schema.any(schema.int.min(1), schema.str.len(2))

    assert isinstance(refine(schema.any(schema.int, schema.str), narrow), Schema)
