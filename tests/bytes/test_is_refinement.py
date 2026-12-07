from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    assert is_refinement(schema.bytes.len(1, 10), schema.bytes.len(2, 5)) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(schema.bytes.len(2, 5), schema.bytes.len(1, 10)) is False
