from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    assert is_refinement(schema.float.min(1.0), schema.float.min(2.0)) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(schema.float.min(2.0), schema.float.min(1.0)) is False
