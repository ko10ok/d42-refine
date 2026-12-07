from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    current = schema.unordered([schema.int])
    narrow = schema.unordered([schema.int.min(1)])

    assert is_refinement(current, narrow) is True


def test_is_refinement_invalid_refinement():
    current = schema.unordered([schema.int])
    narrow = schema.unordered([schema.str])

    assert is_refinement(current, narrow) is False


def test_is_refinement_invalid_data():
    assert is_refinement(schema.unordered([schema.int]), ["x"]) is False
