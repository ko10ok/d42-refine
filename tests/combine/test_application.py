from typing import Any, Iterator

import pytest
from d42 import schema, substitute, validate
from pytest import raises

from d42_refine import (
    MultipleConditionsSchema,
    RefinementError,
    disable_schema_substitution,
    enable_schema_substitution,
    is_refinement,
    patch,
    refine,
)


@pytest.fixture()
def schema_operator() -> Iterator[None]:
    enable_schema_substitution()
    try:
        yield
    finally:
        disable_schema_substitution()


def test_operator_combine(schema_operator: Any):
    result = schema.str % refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    )

    assert isinstance(result, MultipleConditionsSchema)


def test_operator_and_refine_combine_are_equivalent(schema_operator: Any):
    conditions = (schema.str.len(3), schema.str.contains("a"))

    via_operator = schema.str % refine.every(*conditions)
    via_refine = refine(schema.str, refine.every(*conditions))

    assert via_operator == via_refine


def test_operator_combine_with_combine_multiplies_conditions(schema_operator: Any):
    base = refine.every(
        schema.str.contains("a"),
        schema.str.contains("b"),
        schema.str.contains("c"),
    )
    narrow = refine.every(
        schema.str.contains("d"),
        schema.str.contains("e"),
        schema.str.contains("f"),
    )

    result = base % narrow

    assert isinstance(result, MultipleConditionsSchema)
    assert len(result.props.types) == 6
    assert not validate(result, "abcdef").has_errors()
    for letter in "abcdef":
        assert validate(result, "abcdef".replace(letter, "", 1)).has_errors()

    nested = schema.dict({"key": base}) % schema.dict({"key": narrow})
    nested_combine = nested.props.keys["key"][0]

    assert isinstance(nested_combine, MultipleConditionsSchema)
    assert len(nested_combine.props.types) == 6
    assert not validate(nested, {"key": "abcdef"}).has_errors()
    for letter in "abcdef":
        value = {"key": "abcdef".replace(letter, "", 1)}
        assert validate(nested, value).has_errors()


def test_single_condition_collapses_on_application():
    result = refine(schema.str, refine.every(schema.str.len(3)))

    assert result == schema.str.len(3)
    assert not isinstance(result, MultipleConditionsSchema)


def test_combine_with_duplicate_conditions():
    result = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.len(3),
    ))

    assert isinstance(result, MultipleConditionsSchema)
    assert not validate(result, "abc").has_errors()


def test_conditions_are_resolved_independently_from_base():
    base = schema.str.len(5, 10)

    result = refine(base, refine.every(
        patch.str.len(7),
        patch.str.contains("a"),
    ))

    assert not validate(result, "abcdefg").has_errors()
    assert validate(result, "abcdefgh").has_errors()
    assert validate(result, "bcdefgh").has_errors()


def test_combine_accepts_mixed_schema_and_patch_conditions():
    result = refine(schema.str, refine.every(
        schema.str.len(3),
        patch.str.contains("a"),
    ))

    assert isinstance(result, MultipleConditionsSchema)
    assert not validate(result, "abc").has_errors()
    assert validate(result, "abcd").has_errors()
    assert validate(result, "bcd").has_errors()


def test_patch_conditions_do_not_cascade():
    base = schema.str.len(5, 10)
    combination = refine.every(
        patch.str.len(7),
        patch.str.len(8),
    )

    result = refine(base, combination)

    assert isinstance(result, MultipleConditionsSchema)
    assert validate(result, "abcdefg").has_errors()
    assert validate(result, "abcdefgh").has_errors()


def test_patch_conditions_resolve_against_fixed_value_base():
    base = schema.int(5)

    result = refine(base, refine.every(
        patch.int.min(1),
        patch.int.max(10),
    ))

    assert not validate(result, 5).has_errors()
    assert validate(result, 4).has_errors()
    assert validate(result, 6).has_errors()


def test_fixed_value_base_rejects_incompatible_patch_condition_with_index():
    base = schema.str("abc")
    combination = refine.every(
        patch.str.len(3),
        patch.str.contains("d"),
    )

    with raises(RefinementError) as exception:
        refine(base, combination)

    assert "$[1]" in str(exception.value)


def test_patch_value_condition_outside_base_raises_with_condition_index():
    base = schema.int.min(5)
    combination = refine.every(
        patch.int.min(5),
        patch.int(4),
    )

    with raises(RefinementError) as exception:
        refine(base, combination)

    assert "$[1]" in str(exception.value)


def test_widening_condition_raises_with_condition_index():
    base = schema.str.len(5, 10)
    combination = refine.every(
        schema.str.len(7),
        schema.str,
    )

    with raises(RefinementError) as exception:
        refine(base, combination)

    assert "$[1]" in str(exception.value)
    assert not is_refinement(base, combination)


def test_is_refinement_with_combine_as_base():
    base = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    assert is_refinement(base, schema.str)
    assert is_refinement(base, schema.str.contains("b"))
    assert is_refinement(base, "abc")
    assert not is_refinement(base, "xyz")
    assert not is_refinement(base, 123)


def test_is_refinement_with_combine_as_base_and_patch():
    base = refine(schema.int, refine.every(
        schema.int.min(1),
        schema.int.max(10),
    ))

    assert is_refinement(base, patch.int(5))
    assert not is_refinement(base, patch.int(11))


def test_is_refinement_with_unresolved_combine_as_base_is_false():
    unresolved = refine.every(
        patch.str.len(3),
        patch.str.contains("a"),
    )

    assert not is_refinement(unresolved, "abc")


def test_refine_data_still_substitutes():
    result = refine(schema.str, "abc")

    assert result == substitute(schema.str, "abc")


def test_refine_schema_still_works():
    result = refine(schema.int, schema.int.min(1))

    assert result == schema.int.min(1)


def test_refine_patch_still_works():
    result = refine(schema.int, patch.int.min(1))

    assert result == schema.int.min(1)


def test_refine_requires_narrow_argument():
    with raises(TypeError):
        refine(schema.int)


def test_operator_patch_on_combine(schema_operator: Any):
    combination = refine(schema.int, refine.every(
        schema.int.min(1),
        schema.int.max(10),
    ))

    result = combination % patch.int(5)

    assert not validate(result, 5).has_errors()
    assert validate(result, 6).has_errors()


def test_combine_refine_does_not_mutate_inputs():
    base = schema.int
    narrow = refine.every(schema.int.min(1), schema.int.max(10))

    res = refine(base, narrow)

    assert base == schema.int
    assert narrow == refine.every(schema.int.min(1), schema.int.max(10))

    assert isinstance(res, MultipleConditionsSchema)


def test_combine_patch_list_ellipsis_on_unconstrained_base():
    result = refine(schema.list, refine.every(
        patch.list([...]),
        schema.list.len(2),
    ))

    assert not validate(result, [1, 2]).has_errors()
    assert validate(result, [1]).has_errors()
    assert validate(result, [1, 2, 3]).has_errors()


def test_combine_patch_list_as_is_on_wildcard_base():
    result = refine(schema.list([...]), refine.every(
        patch.list([patch.as_is]),
        schema.list.len(2),
    ))

    assert not validate(result, ["a", 2]).has_errors()
    assert validate(result, []).has_errors()
