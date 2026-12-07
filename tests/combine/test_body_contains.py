from d42 import schema, validate
from district42_exp_types.unordered import unordered_schema  # noqa: F401
from pytest import raises

from d42_refine import CombineError, CombineSchema, refine


def test_list_body_contains_combine_requires_both_elements():
    result = refine(schema.list, refine.combine(
        schema.list([..., schema.int, ...]),
        schema.list([..., schema.str, ...]),
    ))

    assert isinstance(result, CombineSchema)
    assert not validate(result, [1, "a"]).has_errors()
    assert not validate(result, ["a", 1]).has_errors()
    assert not validate(result, [1, "a", "b"]).has_errors()
    assert not validate(result, ["a", "b", 1]).has_errors()
    assert validate(result, [1, 2]).has_errors()
    assert validate(result, ["a", "b"]).has_errors()
    assert validate(result, [1]).has_errors()
    assert validate(result, []).has_errors()


def test_list_body_contains_combine_with_len():
    result = refine(schema.list, refine.combine(
        schema.list([..., schema.int, ...]),
        schema.list([..., schema.str, ...]),
        schema.list.len(2),
    ))

    assert not validate(result, [1, "a"]).has_errors()
    assert not validate(result, ["a", 1]).has_errors()
    assert validate(result, [1, "a", "b"]).has_errors()
    assert validate(result, [1, 2]).has_errors()


def test_list_body_contains_combine_does_not_count_multiplicity():
    result = refine(schema.list, refine.combine(
        schema.list([..., schema.int, ...]),
        schema.list([..., schema.int, ...]),
        schema.list.len(2),
    ))

    assert not validate(result, [1, 2]).has_errors()
    assert not validate(result, [1, "a"]).has_errors()


def test_list_body_contains_combine_ignores_order_between_conditions():
    sequential = schema.list([..., schema.int, schema.str, ...])
    combined = refine(schema.list, refine.combine(
        schema.list([..., schema.int, ...]),
        schema.list([..., schema.str, ...]),
    ))

    assert not validate(sequential, [1, "a"]).has_errors()
    assert validate(sequential, ["a", 1]).has_errors()

    assert not validate(combined, [1, "a"]).has_errors()
    assert not validate(combined, ["a", 1]).has_errors()


def test_list_body_contains_combine_with_three_conditions():
    result = refine(schema.list, refine.combine(
        schema.list([..., schema.int, ...]),
        schema.list([..., schema.str, ...]),
        schema.list([..., schema.bool, ...]),
    ))

    assert not validate(result, [1, "a", True]).has_errors()
    assert not validate(result, [True, "a", 1]).has_errors()
    assert validate(result, [1, "a"]).has_errors()
    assert validate(result, [1, "a", 2]).has_errors()


def test_list_body_contains_combine_inside_dict():
    result = refine(schema.dict, refine.combine(
        schema.dict({"items": schema.list([..., schema.int, ...])}),
        schema.dict({"items": schema.list([..., schema.str, ...])}),
    ))

    assert not validate(result, {"items": [1, "a"]}).has_errors()
    assert not validate(result, {"items": ["a", 1]}).has_errors()
    assert validate(result, {"items": [1, 2]}).has_errors()
    assert validate(result, {"items": ["a"]}).has_errors()


def test_list_body_contains_combine_requires_permissive_base():
    conditions = refine.combine(
        schema.list([..., schema.int, ...]),
        schema.list([..., schema.str, ...]),
    )

    with raises(CombineError):
        refine(schema.list(schema.int), conditions)

    with raises(CombineError):
        refine(schema.list([schema.int, schema.str]), conditions)


def test_unordered_body_contains_combine_requires_both_elements():
    result = refine(schema.unordered, refine.combine(
        schema.unordered([..., schema.int, ...]),
        schema.unordered([..., schema.str, ...]),
    ))

    assert not validate(result, [1, "a"]).has_errors()
    assert not validate(result, ["a", 1]).has_errors()
    assert validate(result, [1, 2]).has_errors()
    assert validate(result, ["a"]).has_errors()
    assert validate(result, []).has_errors()
