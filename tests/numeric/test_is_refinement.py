from baby_steps import given, then, when
from d42 import schema

from d42_refine import is_refinement


def test_is_refinement_valid_refinement():
    assert is_refinement(schema.numeric.min(1), schema.numeric.min(2)) is True


def test_is_refinement_invalid_refinement():
    assert is_refinement(schema.numeric.min(1), schema.numeric.min(0)) is False


def test_is_refinement_invalid_data():
    assert is_refinement(schema.numeric, "abc") is False


def test_numeric_is_refinement_false_for_wider_schema():
    with given:
        base = schema.numeric.min(1)
        narrow = schema.numeric.min(0)

    with when:
        res = is_refinement(base, narrow)

    with then:
        assert res is False
