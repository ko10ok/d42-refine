from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import (
    CombineApplicationError,
    CombineConstructionError,
    CombineError,
    CombineSchema,
    patch,
    refine,
)
from d42_refine._combine import CombineProps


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


def test_make_combine_requires_at_least_one_condition():
    from d42_refine._combine import make_combine

    with raises(CombineConstructionError, match="at least one"):
        make_combine([])


def test_resolve_nested_combine_condition():
    nested = refine.combine(schema.int.min(1), schema.int.max(5))

    result = refine(schema.int, CombineSchema(CombineProps().update(types=(nested,))))

    assert result == refine.combine(schema.int.min(1), schema.int.max(5))


def test_resolve_combine_with_plain_data_condition_error():
    combination = CombineSchema(CombineProps().update(types=(5,)))

    with raises(CombineConstructionError, match="schema or patch"):
        refine(schema.int, combination)


def test_resolve_nested_failing_combine_propagates_combine_error():
    nested = CombineSchema(CombineProps().update(types=(schema.int.min(1), schema.str)))
    combination = CombineSchema(CombineProps().update(types=(nested,)))

    with raises(CombineError):
        refine(schema.int, combination)


def test_combine_base_rejects_unsupported_narrow_condition():
    base = refine.combine(schema.int.min(1), schema.int.max(10))
    narrow = CombineSchema(CombineProps().update(types=(5,)))

    with raises(CombineError, match="unsupported combine condition"):
        refine(base, narrow)


def test_combine_base_accepts_any_member_when_adding_condition():
    base = refine.combine(schema.any, schema.any)

    result = refine(base, schema.str)

    assert isinstance(result, CombineSchema)


def test_combine_base_requires_resolution_for_patch_narrow():
    base = refine.combine(schema.int.min(1), schema.int.max(10))
    narrow = refine.combine(patch.int.min(2), schema.int.max(8))

    with raises(CombineApplicationError):
        refine(base, narrow)
