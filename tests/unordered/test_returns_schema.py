from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_unordered_refine_returns_schema():
    assert isinstance(
        refine(schema.unordered([schema.int]), schema.unordered([schema.int.min(1)])),
        Schema,
    )


def test_unordered_with_ellipsis_refine_returns_schema():
    current = schema.unordered([schema.int, schema.str, ...])
    narrow = schema.unordered([schema.int.min(1), schema.str.len(2), ...])

    assert isinstance(refine(current, narrow), Schema)


def test_unordered_refine_data_returns_schema():
    assert isinstance(refine(schema.unordered(schema.int), [1, 2]), Schema)
