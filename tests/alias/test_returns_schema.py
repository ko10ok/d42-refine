from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_alias_refine_returns_schema():
    assert isinstance(
        refine(schema.alias("UserId", schema.int.min(1)), schema.int.min(10)),
        Schema,
    )
