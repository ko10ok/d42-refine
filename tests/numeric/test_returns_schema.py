from d42 import schema
from d42.declaration import Schema

from d42_refine import refine


def test_numeric_refine_returns_schema():
    assert isinstance(
        refine(schema.numeric.min(1), schema.numeric.min(3)),
        Schema,
    )


def test_numeric_refine_with_any_returns_schema():
    narrow = schema.any(schema.numeric("1"), schema.numeric("2"))

    assert isinstance(refine(schema.numeric, narrow), Schema)


def test_numeric_refine_data_returns_schema():
    assert isinstance(refine(schema.numeric, "5"), Schema)
