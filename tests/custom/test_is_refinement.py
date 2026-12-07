from d42 import schema

from d42_refine import is_refinement

from .test_refine import EvenIntSchema


def test_is_refinement_valid_refinement():
    assert is_refinement(EvenIntSchema(), EvenIntSchema()) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(EvenIntSchema(), schema.int) is False
