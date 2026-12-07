from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_bytes_refine_returns_schema():
    assert isinstance(refine(schema.bytes.len(1, 10), schema.bytes.len(3, 5)), Schema)
