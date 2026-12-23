from typing import Any

import pytest
from d42 import schema, validate
from pytest import raises

from d42_refine import EveryConditionError, MultipleConditionsSchema, every, refine


def test_and_operator_combines_schemas():
    left = schema.int.min(1)
    right = schema.int.max(10)

    result = left & right

    assert isinstance(result, MultipleConditionsSchema)
    assert result == every(left, right)
    assert result.props.types == (left, right)


def test_and_operator_combine_applies_to_base():
    result = refine(schema.str, schema.str.len(2) & schema.str.contains("a"))

    assert not validate(result, "ab").has_errors()
    assert validate(result, "a").has_errors()
    assert validate(result, "b").has_errors()
    assert validate(result, "abc").has_errors()


def test_and_operator_combines_patches():
    left = refine.int.min(1)
    right = refine.int.max(10)

    result = left & right

    assert isinstance(result, MultipleConditionsSchema)
    assert result == every(left, right)


def test_and_operator_patch_combine_applies_to_base():
    narrow = refine.int.min(1) & refine.int.max(10)

    result = refine(schema.int, narrow)

    assert not validate(result, 5).has_errors()
    assert validate(result, 0).has_errors()
    assert validate(result, 11).has_errors()


def test_and_operator_combines_schema_and_patch():
    left = schema.str.len(2)
    right = refine.str.contains("a")

    result = left & right

    assert isinstance(result, MultipleConditionsSchema)
    assert result == every(left, right)


def test_and_operator_combines_patch_and_schema():
    left = refine.str.contains("a")
    right = schema.str.len(2)

    result = left & right

    assert isinstance(result, MultipleConditionsSchema)
    assert result == every(left, right)


def test_and_operator_schema_patch_combine_applies_to_base():
    narrow = schema.str.len(2) & refine.str.contains("a")

    result = refine(schema.str, narrow)

    assert not validate(result, "ab").has_errors()
    assert validate(result, "a").has_errors()
    assert validate(result, "b").has_errors()
    assert validate(result, "abc").has_errors()


def test_and_operator_flattens_chained_conditions():
    first = schema.str.len(3)
    second = schema.str.contains("a")
    third = schema.str.contains("b")

    result = first & second & third

    assert result == every(first, second, third)
    assert result.props.types == (first, second, third)


@pytest.mark.parametrize(("first", "second", "third"), [
    (schema.str.len(3), schema.str.contains("a"), schema.str.contains("b")),
    (refine.str.len(3), refine.str.contains("a"), refine.str.contains("b")),
    (schema.str.len(3), schema.str.contains("a"), refine.str.contains("b")),
    (refine.str.len(3), refine.str.contains("a"), schema.str.contains("b")),
    (schema.str.len(3), refine.str.contains("a"), schema.str.contains("b")),
    (refine.str.len(3), schema.str.contains("a"), refine.str.contains("b")),
    (schema.str.len(3), refine.str.contains("a"), refine.str.contains("b")),
    (refine.str.len(3), schema.str.contains("a"), schema.str.contains("b")),
])
def test_and_operator_chains_three_conditions_without_parens(
        first: Any, second: Any, third: Any):
    result = first & second & third

    assert isinstance(result, MultipleConditionsSchema)
    assert result == every(first, second, third)
    assert result.props.types == (first, second, third)


def test_and_operator_flattens_nested_combine_on_the_left():
    first = schema.str.len(3)
    second = schema.str.contains("a")
    third = schema.str.contains("b")

    result = every(first, second) & third

    assert result == every(first, second, third)


def test_and_operator_flattens_nested_combine_on_the_right():
    first = schema.str.len(3)
    second = schema.str.contains("a")
    third = schema.str.contains("b")

    result = first & every(second, third)

    assert result == every(first, second, third)


def test_and_operator_does_not_mutate_inputs():
    left = schema.int.min(1)
    right = schema.int.max(10)

    result = left & right

    assert left == schema.int.min(1)
    assert right == schema.int.max(10)
    assert result == every(schema.int.min(1), schema.int.max(10))


def test_and_operator_rejects_as_is():
    with raises(EveryConditionError, match="as_is"):
        schema.int & refine.as_is

    with raises(EveryConditionError, match="as_is"):
        refine.as_is & schema.int


@pytest.mark.parametrize(("left", "right"), [
    (schema.int, 5),
    (5, schema.int),
    (refine.int, 5),
    (5, refine.int),
    (schema.int, refine.absent),
    (refine.absent, schema.int),
])
def test_and_operator_rejects_unsupported_operands(left: Any, right: Any):
    with raises(EveryConditionError, match="schema or patch"):
        left & right
