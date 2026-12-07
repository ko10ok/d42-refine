from d42_refine import is_refinement

from .test_refine import unknown


def test_is_refinement_valid_refinement():
    assert is_refinement(unknown(1), unknown(1)) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(unknown(1), unknown(2)) is False
