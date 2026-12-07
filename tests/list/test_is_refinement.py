from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    current = schema.list([schema.int])
    narrow = schema.list([schema.int.min(1)])

    assert is_refinement(current, narrow) is True


def test_is_refinement_invalid_refinement():
    current = schema.list([schema.int])
    narrow = schema.list([schema.str])

    assert is_refinement(current, narrow) is False
