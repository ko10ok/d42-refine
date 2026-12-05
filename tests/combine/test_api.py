from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import CombineSchema, patch, refine


def test_combine_requires_at_least_one_condition():
    with raises(ValueError, match="at least one"):
        refine.combine()


def test_combine_single_condition_returns_it_unchanged():
    condition = schema.str.len(10)

    result = refine.combine(condition)

    assert result is condition


def test_combine_multiple_conditions_returns_combine_schema():
    result = refine.combine(schema.str.len(10), schema.str.contains("a"))

    assert isinstance(result, CombineSchema)


def test_combine_flattens_nested_combine_on_the_right():
    expected = refine.combine(
        schema.str.len(10),
        schema.str.contains("a"),
        schema.str.contains("b"),
    )

    result = refine.combine(
        schema.str.len(10),
        refine.combine(schema.str.contains("a"), schema.str.contains("b")),
    )

    assert result == expected


def test_combine_flattens_nested_combine_on_the_left():
    expected = refine.combine(
        schema.str.len(10),
        schema.str.contains("a"),
        schema.str.contains("b"),
    )

    result = refine.combine(
        refine.combine(schema.str.len(10), schema.str.contains("a")),
        schema.str.contains("b"),
    )

    assert result == expected


def test_combine_rejects_as_is():
    with raises(ValueError, match="as_is"):
        refine.combine(patch.as_is)


@pytest.mark.parametrize("condition", [42, "value", {}, [], None])
def test_combine_rejects_plain_data(condition: Any):
    with raises(TypeError, match="schema or patch"):
        refine.combine(condition)


def test_combine_schema_is_exported():
    from d42_refine import CombineSchema as exported

    assert exported is CombineSchema


def test_combine_single_nested_combine_collapses():
    condition = schema.str.len(3)

    assert refine.combine(refine.combine(condition)) is condition


def test_combine_flattens_single_condition_combine():
    result = refine.combine(
        schema.str.len(3),
        refine.combine(schema.str.contains("a")),
    )

    assert isinstance(result, CombineSchema)
    assert len(result.props.types) == 2
