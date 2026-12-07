from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    current = schema.alias("UserId", schema.int.min(1))
    narrow = schema.int.min(10)

    assert is_refinement(current, narrow) is True


def test_is_refinement_invalid_refinement():
    current = schema.alias("UserId", schema.int.min(1))

    assert is_refinement(current, schema.int.min(0)) is False
