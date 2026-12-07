from d42 import optional, schema
from d42.declaration import Schema

from d42_refine import refine


def test_dict_refine_returns_schema():
    narrow = schema.dict({"id": schema.int.min(1), "name": schema.str.len(2)})

    assert isinstance(
        refine(schema.dict({"id": schema.int, optional("name"): schema.str}), narrow),
        Schema,
    )


def test_dict_refine_data_returns_schema():
    assert isinstance(refine(schema.dict({"id": schema.int}), {"id": 1}), Schema)
