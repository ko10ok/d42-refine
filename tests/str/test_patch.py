from typing import Any

import pytest
from d42 import schema, validate
from d42.declaration.errors import DeclarationError
from pytest import raises

from d42_refine import RefinementError, complete, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.str.len(1, 500),
        patch.str,
        schema.str.len(1, 500),
    ),
    (
        schema.str.len(1, 500),
        patch.str.len(1, 2),
        schema.str.len(1, 2),
    ),
    (
        schema.str.len(1, 500),
        patch.str.min_len(2).max_len(400),
        schema.str.len(2, 400),
    ),
    (
        schema.str.len(1, 500).alphabet("abc"),
        patch.str.len(1, 2),
        schema.str.len(1, 2).alphabet("abc"),
    ),
    (
        schema.str.len(1, 500).alphabet("abc"),
        patch.str.alphabet("ab"),
        schema.str.len(1, 500).alphabet("ab"),
    ),
    (
        schema.str.len(5),
        patch.str.len(5),
        schema.str.len(5),
    ),
    (
        schema.str.alphabet("abc"),
        patch.str.alphabet("abc"),
        schema.str.alphabet("abc"),
    ),
    (
        schema.str.contains("abc"),
        patch.str.contains("abcd"),
        schema.str.contains("abcd"),
    ),
    (
        schema.str.contains("abc"),
        patch.str.contains("abc"),
        schema.str.contains("abc"),
    ),
    (
        schema.str.regex("^a+$"),
        patch.str.regex("^a+$"),
        schema.str.regex("^a+$"),
    ),
])
def test_str_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.str.len(1, 500), patch.str.len(0, 2)),
    (schema.str.len(1, 500), patch.str.len(1, 501)),
    (schema.str.len(1, 500), patch.str.len(5, 3)),
    (schema.str.len(5), patch.str.len(4, 5)),
    (schema.str.len(5), patch.str.len(5, 6)),
    (schema.str.len(5), patch.str.len(4)),
    (schema.str.len(5), patch.str.len(6)),
    (schema.str.alphabet("abc"), patch.str.alphabet("abcd")),
    (schema.str.alphabet("abc"), patch.str.alphabet("abd")),
    (schema.str.contains("abc"), patch.str.contains("bc")),
    (schema.str.regex("^a+$"), patch.str.regex("^a{1,2}$")),
])
def test_str_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.str.contains("abc"), patch.str.max_len(2)),
    (schema.str.alphabet("ab"), patch.str.contains("abc")),
    (schema.str.alphabet("ab"), patch.str("abc")),
    (schema.str.regex("^a+$"), patch.str("bbb")),
    (schema.str, patch.str.contains("abc").max_len(2)),
    (schema.str, patch.str.alphabet("ab").contains("abc")),
])
def test_str_patch_cross_property_contradiction_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_str_patch_partial_length_inherits_max():
    UserAgentSchema = schema.str.len(1, 500)

    res = refine(UserAgentSchema, patch.str.len(4, patch.as_is))

    assert res == schema.str.len(4, 500)


def test_str_patch_partial_length_inherits_min():
    current = schema.str.len(1, 500)

    res = refine(current, patch.str.len(patch.as_is, 100))

    assert res == schema.str.len(1, 100)


def test_str_patch_partial_length_all_as_is_is_a_noop():
    current = schema.str.len(1, 500)

    res = refine(current, patch.str.len(patch.as_is, patch.as_is))

    assert res == current


def test_str_patch_partial_length_still_rejects_widening():
    current = schema.str.len(4, 500)

    with raises(RefinementError):
        refine(current, patch.str.len(1, patch.as_is))


def test_str_patch_as_is_min_still_rejects_widening_max():
    current = schema.str.len(1, 500)

    with raises(RefinementError):
        refine(current, patch.str.len(patch.as_is, 600))


def test_str_patch_as_is_max_still_rejects_widening_min():
    current = schema.str.len(1, 500)

    with raises(RefinementError):
        refine(current, patch.str.len(0, patch.as_is))


def test_str_patch_value_is_checked_against_inherited_properties():
    current = schema.str.len(1, 5).alphabet("abc")

    res = refine(current, patch.str("abc"))

    assert not validate(res, "abc").has_errors()
    assert validate(res, "abd").has_errors()
    assert validate(res, "abcd").has_errors()

    with raises(RefinementError):
        refine(current, patch.str("abcd"))


def test_str_patch_value_with_contradicting_length_error():
    with raises(RefinementError):
        refine(schema.str, patch.str("abc").max_len(2))


def test_str_patch_value_with_contradicting_alphabet_error():
    with raises(DeclarationError):
        patch.str("abc").alphabet("ab")


def test_str_patch_value_with_contradicting_substr_error():
    with raises(DeclarationError):
        patch.str("abc").contains("d")


def test_str_patch_pattern_with_length_error():
    with raises((DeclarationError, RefinementError)):
        refine(schema.str, patch.str.regex("^a+$").len(1, 2))


def test_str_patch_empty_alphabet_with_nonzero_length_error():
    with raises(RefinementError):
        refine(schema.str.len(1, 5), patch.str.alphabet(""))


def test_str_patch_empty_alphabet_with_zero_length():
    assert refine(
        schema.str.len(0, 5),
        patch.str.alphabet(""),
    ) == schema.str.len(0, 5).alphabet("")


def test_user_agent_length_narrowing():
    user_agent = schema.str.len(1, 500)

    res = refine(user_agent, patch.str.len(1, 2))

    assert res == schema.str.len(1, 2)
    assert validate(res, "x").has_errors() is False
    assert validate(res, "xx").has_errors() is False
    assert validate(res, "xxx").has_errors() is True


def test_user_agent_inherits_alphabet_when_only_length_is_patched():
    user_agent = schema.str.len(1, 500).alphabet("abc")

    res = refine(user_agent, patch.str.len(1, 2))

    assert res == schema.str.len(1, 2).alphabet("abc")
    assert validate(res, "ab").has_errors() is False
    assert validate(res, "abd").has_errors() is True


def test_str_patch_pattern_conflicts_with_length():
    from d42.declaration.types import StrProps, StrSchema

    with raises(RefinementError, match="pattern can not be combined"):
        complete(schema.str, StrSchema(StrProps().update(pattern="a", len=2)))


def test_str_patch_substring_fits_alphabet():
    res = refine(schema.str, patch.str.contains("ab").alphabet("abc"))

    assert res == schema.str.alphabet("abc").contains("ab")


def test_str_patch_substring_outside_alphabet_error():
    with raises(RefinementError, match="outside alphabet"):
        refine(schema.str, patch.str.contains("z").alphabet("ab"))
