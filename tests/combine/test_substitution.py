from d42 import schema, substitute, validate
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import patch, refine


def test_combine_substitutes_value_into_each_member():
    combination = refine(schema.str, refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    result = substitute(combination, "abc")
    expected = refine.combine(
        substitute(schema.str.len(3), "abc"),
        substitute(schema.str.contains("a"), "abc"),
    )

    assert result == expected
    assert not validate(result, "abc").has_errors()


def test_refine_combine_with_data_uses_substitution():
    combination = refine(schema.str, refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    assert refine(combination, "abc") == substitute(combination, "abc")

    with raises(SubstitutionError):
        refine(combination, 123)


def test_standalone_combine_substitution_with_schema_conditions():
    combination = refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    )

    result = substitute(combination, "abc")
    expected = refine.combine(
        substitute(schema.str.len(3), "abc"),
        substitute(schema.str.contains("a"), "abc"),
    )

    assert result == expected


def test_substitution_after_patch_on_combine():
    combination = refine(schema.int, refine.combine(
        schema.int.min(1),
        schema.int.max(10),
    ))
    patched = refine(combination, patch.int(5))

    result = substitute(patched, 5)

    assert not validate(result, 5).has_errors()
    with raises(SubstitutionError):
        substitute(patched, 6)


def test_substitute_unresolved_combine_raises():
    unresolved = refine.combine(
        patch.str.len(3),
        patch.str.contains("a"),
    )

    with raises(TypeError, match="apply"):
        substitute(unresolved, "abc")


def test_combine_substitution_rejects_value_failing_a_member():
    combination = refine(schema.str, refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    with raises(SubstitutionError):
        substitute(combination, "bcd")


def test_combine_substitution_after_patches():
    combination = refine(schema.str, refine.combine(
        patch.str.len(3),
        patch.str.contains("a"),
    ))

    result = substitute(combination, "abc")
    expected = refine.combine(
        substitute(schema.str.len(3), "abc"),
        substitute(schema.str.contains("a"), "abc"),
    )

    assert result == expected


def test_substitution_after_patch():
    patched = refine(schema.str.len(1, 5), patch.str.len(3))

    result = substitute(patched, "abc")

    assert result == substitute(schema.str.len(3), "abc")


def test_combine_substitution_with_patch_value_members():
    combination = refine(schema.int, refine.combine(
        patch.int(5),
        patch.int.min(1),
    ))

    result = substitute(combination, 5)
    expected = refine.combine(
        substitute(schema.int(5), 5),
        substitute(schema.int.min(1), 5),
    )

    assert result == expected
    assert not validate(result, 5).has_errors()


def test_combine_substitution_rejects_wrong_type_for_patch_members():
    combination = refine(schema.str, refine.combine(
        patch.str.len(3),
        patch.str.contains("a"),
    ))

    with raises(SubstitutionError):
        substitute(combination, 123)


def test_nested_combine_substitution():
    base = schema.dict({"name": schema.str})
    combination = refine(base, refine.combine(
        schema.dict({"name": schema.str.len(3)}),
        schema.dict({"name": schema.str.contains("a")}),
    ))

    result = substitute(combination, {"name": "abc"})
    expected = refine.combine(
        substitute(schema.dict({"name": schema.str.len(3)}), {"name": "abc"}),
        substitute(schema.dict({"name": schema.str.contains("a")}), {"name": "abc"}),
    )

    assert result == expected
