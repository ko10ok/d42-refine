from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_bool_refine_returns_schema():
    assert isinstance(refine(schema.bool, schema.bool(True)), Schema)
