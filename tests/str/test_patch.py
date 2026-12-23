from typing import Any

import pytest
from d42 import schema, validate
from d42.declaration.errors import DeclarationError
from pytest import raises

from d42_refine import RefinementError, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.str.len(1, 500),
        refine.str,
        schema.str.len(1, 500),
    ),
    (
        schema.str.len(1, 500),
        refine.str.len(1, 2),
        schema.str.len(1, 2),
    ),
    (
        schema.str.len(1, 500),
        refine.str.min_len(2).max_len(400),
        schema.str.len(2, 400),
    ),
    (
        schema.str.len(1, 500).alphabet("abc"),
        refine.str.len(1, 2),
        schema.str.len(1, 2).alphabet("abc"),
    ),
    (
        schema.str.len(1, 500).alphabet("abc"),
        refine.str.alphabet("ab"),
        schema.str.len(1, 500).alphabet("ab"),
    ),
    (
        schema.str.len(5),
        refine.str.len(5),
        schema.str.len(5),
    ),
    (
        schema.str.alphabet("abc"),
        refine.str.alphabet("abc"),
        schema.str.alphabet("abc"),
    ),
    (
        schema.str.contains("abc"),
        refine.str.contains("abcd"),
        schema.str.contains("abcd"),
    ),
    (
        schema.str.contains("abc"),
        refine.str.contains("abc"),
        schema.str.contains("abc"),
    ),
    (
        schema.str.regex("^a+$"),
        refine.str.regex("^a+$"),
        schema.str.regex("^a+$"),
    ),
])
def test_str_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.str.len(1, 500), refine.str.len(0, 2)),
    (schema.str.len(1, 500), refine.str.len(1, 501)),
    (schema.str.len(1, 500), refine.str.len(5, 3)),
    (schema.str.len(5), refine.str.len(4, 5)),
    (schema.str.len(5), refine.str.len(5, 6)),
    (schema.str.len(5), refine.str.len(4)),
    (schema.str.len(5), refine.str.len(6)),
    (schema.str.alphabet("abc"), refine.str.alphabet("abcd")),
    (schema.str.alphabet("abc"), refine.str.alphabet("abd")),
    (schema.str.contains("abc"), refine.str.contains("bc")),
    (schema.str.regex("^a+$"), refine.str.regex("^a{1,2}$")),
])
def test_str_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.str.contains("abc"), refine.str.max_len(2)),
    (schema.str.alphabet("ab"), refine.str.contains("abc")),
    (schema.str.alphabet("ab"), refine.str("abc")),
    (schema.str.regex("^a+$"), refine.str("bbb")),
    (schema.str, refine.str.contains("abc").max_len(2)),
    (schema.str, refine.str.alphabet("ab").contains("abc")),
])
def test_str_patch_cross_property_contradiction_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_str_patch_partial_length_inherits_max():
    UserAgentSchema = schema.str.len(1, 500)

    res = refine(UserAgentSchema, refine.str.len(4, refine.as_is))

    assert res == schema.str.len(4, 500)


def test_str_patch_partial_length_inherits_min():
    current = schema.str.len(1, 500)

    res = refine(current, refine.str.len(refine.as_is, 100))

    assert res == schema.str.len(1, 100)


def test_str_patch_partial_length_all_as_is_is_a_noop():
    current = schema.str.len(1, 500)

    res = refine(current, refine.str.len(refine.as_is, refine.as_is))

    assert res == current


def test_str_patch_partial_length_still_rejects_widening():
    current = schema.str.len(4, 500)

    with raises(RefinementError):
        refine(current, refine.str.len(1, refine.as_is))


def test_str_patch_as_is_min_still_rejects_widening_max():
    current = schema.str.len(1, 500)

    with raises(RefinementError):
        refine(current, refine.str.len(refine.as_is, 600))


def test_str_patch_as_is_max_still_rejects_widening_min():
    current = schema.str.len(1, 500)

    with raises(RefinementError):
        refine(current, refine.str.len(0, refine.as_is))


def test_str_patch_value_is_checked_against_inherited_properties():
    current = schema.str.len(1, 5).alphabet("abc")

    res = refine(current, refine.str("abc"))

    assert not validate(res, "abc").has_errors()
    assert validate(res, "abd").has_errors()
    assert validate(res, "abcd").has_errors()

    with raises(RefinementError):
        refine(current, refine.str("abcd"))


def test_str_patch_value_with_contradicting_length_error():
    with raises(RefinementError):
        refine(schema.str, refine.str("abc").max_len(2))


def test_str_patch_value_with_contradicting_alphabet_error():
    with raises(DeclarationError):
        refine.str("abc").alphabet("ab")


def test_str_patch_value_with_contradicting_substr_error():
    with raises(DeclarationError):
        refine.str("abc").contains("d")


def test_str_patch_pattern_with_length_error():
    with raises(DeclarationError):
        refine(schema.str, refine.str.regex("^a+$").len(1, 2))


def test_str_patch_empty_alphabet_with_nonzero_length_error():
    with raises(RefinementError):
        refine(schema.str.len(1, 5), refine.str.alphabet(""))


def test_str_patch_empty_alphabet_with_zero_length():
    assert refine(
        schema.str.len(0, 5),
        refine.str.alphabet(""),
    ) == schema.str.len(0, 5).alphabet("")


def test_user_agent_length_narrowing():
    user_agent = schema.str.len(1, 500)

    res = refine(user_agent, refine.str.len(1, 2))

    assert res == schema.str.len(1, 2)
    assert validate(res, "x").has_errors() is False
    assert validate(res, "xx").has_errors() is False
    assert validate(res, "xxx").has_errors() is True


def test_user_agent_inherits_alphabet_when_only_length_is_patched():
    user_agent = schema.str.len(1, 500).alphabet("abc")

    res = refine(user_agent, refine.str.len(1, 2))

    assert res == schema.str.len(1, 2).alphabet("abc")
    assert validate(res, "ab").has_errors() is False
    assert validate(res, "abd").has_errors() is True


def test_str_patch_substring_fits_alphabet():
    res = refine(schema.str, refine.str.contains("ab").alphabet("abc"))

    assert res == schema.str.alphabet("abc").contains("ab")


def test_str_patch_substring_outside_alphabet_error():
    with raises(RefinementError, match="outside alphabet"):
        refine(schema.str, refine.str.contains("z").alphabet("ab"))
