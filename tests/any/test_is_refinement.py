from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    current = schema.any(schema.int, schema.str)
    narrow = schema.any(schema.int.min(1), schema.str.len(2))

    assert is_refinement(current, narrow) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(schema.any(schema.int, schema.str), schema.none) is False
