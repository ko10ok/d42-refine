from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import (
    EveryConditionError,
    EveryError,
    MultipleConditionsSchema,
    PatchBaseSchemaRequiredError,
    refine,
)
from d42_refine._combine import MultipleConditionsProps


def test_combine_requires_at_least_one_condition():
    with raises(ValueError, match="at least one"):
        refine.every()


def test_combine_single_condition_returns_it_unchanged():
    condition = schema.str.len(10)

    result = refine.every(condition)

    assert result is condition


def test_combine_multiple_conditions_returns_combine_schema():
    result = refine.every(schema.str.len(10), schema.str.contains("a"))

    assert isinstance(result, MultipleConditionsSchema)


def test_combine_flattens_nested_combine_on_the_right():
    expected = refine.every(
        schema.str.len(10),
        schema.str.contains("a"),
        schema.str.contains("b"),
    )

    result = refine.every(
        schema.str.len(10),
        refine.every(schema.str.contains("a"), schema.str.contains("b")),
    )

    assert result == expected


def test_combine_flattens_nested_combine_on_the_left():
    expected = refine.every(
        schema.str.len(10),
        schema.str.contains("a"),
        schema.str.contains("b"),
    )

    result = refine.every(
        refine.every(schema.str.len(10), schema.str.contains("a")),
        schema.str.contains("b"),
    )

    assert result == expected


def test_combine_rejects_as_is():
    with raises(ValueError, match="as_is"):
        refine.every(refine.as_is)


@pytest.mark.parametrize("condition", [42, "value", {}, [], None])
def test_combine_rejects_plain_data(condition: Any):
    with raises(TypeError, match="schema or patch"):
        refine.every(condition)


def test_combine_schema_is_exported():
    from d42_refine import MultipleConditionsSchema as exported

    assert exported is MultipleConditionsSchema


def test_every_is_exported():
    from d42_refine import every as exported
    from d42_refine import refine
    from d42_refine._combine import every as source

    assert exported is source
    assert refine.every is source


def test_combine_single_nested_combine_collapses():
    condition = schema.str.len(3)

    assert refine.every(refine.every(condition)) is condition


def test_combine_flattens_single_condition_combine():
    result = refine.every(
        schema.str.len(3),
        refine.every(schema.str.contains("a")),
    )

    assert isinstance(result, MultipleConditionsSchema)
    assert len(result.props.types) == 2


def test_make_combine_requires_at_least_one_condition():
    from d42_refine._combine import make_combine

    with raises(EveryConditionError, match="at least one"):
        make_combine([])


def test_resolve_nested_combine_condition():
    nested = refine.every(schema.int.min(1), schema.int.max(5))

    result = refine(
        schema.int,
        MultipleConditionsSchema(MultipleConditionsProps().update(types=(nested,))),
    )

    assert result == refine.every(schema.int.min(1), schema.int.max(5))


def test_resolve_combine_with_plain_data_condition_error():
    combination = MultipleConditionsSchema(MultipleConditionsProps().update(types=(5,)))

    with raises(EveryConditionError, match="schema or patch"):
        refine(schema.int, combination)


def test_resolve_nested_failing_combine_propagates_combine_error():
    nested = MultipleConditionsSchema(
        MultipleConditionsProps().update(types=(schema.int.min(1), schema.str)),
    )
    combination = MultipleConditionsSchema(
        MultipleConditionsProps().update(types=(nested,)),
    )

    with raises(EveryError):
        refine(schema.int, combination)


def test_combine_base_rejects_unsupported_narrow_condition():
    base = refine.every(schema.int.min(1), schema.int.max(10))
    narrow = MultipleConditionsSchema(MultipleConditionsProps().update(types=(5,)))

    with raises(EveryError, match="unsupported combine condition"):
        refine(base, narrow)


def test_combine_base_accepts_any_member_when_adding_condition():
    base = refine.every(schema.any, schema.any)

    result = refine(base, schema.str)

    assert isinstance(result, MultipleConditionsSchema)


def test_combine_base_requires_resolution_for_patch_narrow():
    base = refine.every(schema.int.min(1), schema.int.max(10))
    narrow = refine.every(refine.int.min(2), schema.int.max(8))

    with raises(PatchBaseSchemaRequiredError):
        refine(base, narrow)
