from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_str_length_refine_returns_schema():
    assert isinstance(refine(schema.str.len(1, 10), schema.str.len(3, 5)), Schema)


def test_str_contains_refine_returns_schema():
    assert isinstance(
        refine(schema.str.contains("cat"), schema.str.contains("cat and dog")),
        Schema,
    )


def test_str_value_refine_returns_schema():
    assert isinstance(refine(schema.str, schema.str("abc")), Schema)


def test_str_refine_data_returns_schema():
    assert isinstance(refine(schema.str, "abc"), Schema)
