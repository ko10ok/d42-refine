from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_list_refine_returns_schema():
    assert isinstance(
        refine(schema.list(schema.int), schema.list(schema.int.min(1))),
        Schema,
    )


def test_list_with_ellipsis_refine_returns_schema():
    narrow = schema.list([schema.int.min(1), schema.str.len(2), schema.bool, ...])

    assert isinstance(refine(schema.list([schema.int, schema.str, ...]), narrow), Schema)


def test_list_refine_data_returns_schema():
    assert isinstance(refine(schema.list(schema.int), [1, 2, 3]), Schema)
