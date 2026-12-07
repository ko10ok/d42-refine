from d42.declaration import Schema

from d42_refine import refine

from .test_refine import EvenIntSchema


def test_custom_schema_refine_returns_schema():
    assert isinstance(refine(EvenIntSchema(), EvenIntSchema()), Schema)
