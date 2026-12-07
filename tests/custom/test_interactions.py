from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine

from .test_refine import EvenIntSchema


def test_custom_schema_does_not_mix_with_known_schema():
    with raises(RefinementError):
        refine(EvenIntSchema(), schema.int)
    with raises(RefinementError):
        refine(schema.int, EvenIntSchema())
