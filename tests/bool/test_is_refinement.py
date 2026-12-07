from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    assert is_refinement(schema.bool, schema.bool(True)) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(schema.bool(True), schema.bool(False)) is False
