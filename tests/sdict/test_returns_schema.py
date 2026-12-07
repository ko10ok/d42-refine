from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_sdict_refine_returns_schema():
    assert isinstance(
        refine(schema.sdict({"id": schema.int}), schema.sdict({"id": schema.int.min(1)})),
        Schema,
    )


def test_sdict_refine_data_returns_schema():
    assert isinstance(refine(schema.sdict({"id": schema.int}), {"id": 1}), Schema)
