from datetime import datetime

import pytest
from d42 import schema, validate

from d42_refine import is_refinement, refine

SKIP_REASON = "datetime min/max support is disabled until d42 supports it"


def test_int_combine():
    result = refine(schema.int, refine.every(
        schema.int.min(1),
        schema.int.max(10),
    ))

    assert not validate(result, 5).has_errors()
    assert validate(result, 0).has_errors()
    assert validate(result, 11).has_errors()


def test_float_combine():
    result = refine(schema.float, refine.every(
        schema.float.min(1.5),
        schema.float.max(2.5),
    ))

    assert not validate(result, 2.0).has_errors()
    assert validate(result, 1.0).has_errors()
    assert validate(result, 3.0).has_errors()


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_combine():
    minimum = datetime(2024, 1, 1, 12, 0)
    maximum = datetime(2024, 12, 31, 12, 0)
    result = refine(schema.datetime, refine.every(
        schema.datetime.min(minimum),
        schema.datetime.max(maximum),
    ))

    assert not validate(result, datetime(2024, 6, 1, 12, 0)).has_errors()
    assert validate(result, datetime(2023, 12, 31, 12, 0)).has_errors()
    assert validate(result, datetime(2025, 1, 1, 12, 0)).has_errors()


def test_str_length_and_contains_combine():
    result = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    assert not validate(result, "abc").has_errors()
    assert validate(result, "abcd").has_errors()
    assert validate(result, "bcd").has_errors()


def test_str_two_contains_combine():
    result = refine(schema.str, refine.every(
        schema.str.contains("a"),
        schema.str.contains("b"),
    ))

    assert not validate(result, "ab").has_errors()
    assert validate(result, "a").has_errors()
    assert validate(result, "b").has_errors()


def test_str_alphabet_and_contains_combine():
    result = refine(schema.str, refine.every(
        schema.str.alphabet("abc"),
        schema.str.contains("ab"),
    ))

    assert not validate(result, "ab").has_errors()
    assert validate(result, "ad").has_errors()
    assert validate(result, "a").has_errors()


def test_bytes_combine():
    result = refine(schema.bytes, refine.every(
        schema.bytes.len(1, ...),
        schema.bytes.len(..., 3),
    ))

    assert not validate(result, b"ab").has_errors()
    assert validate(result, b"").has_errors()
    assert validate(result, b"abcd").has_errors()


def test_list_combine():
    base = schema.list(schema.int)

    result = refine(base, refine.every(
        refine.list.len(2),
        refine.list(refine.int.min(1)),
    ))

    assert not validate(result, [1, 2]).has_errors()
    assert validate(result, [0, 1]).has_errors()
    assert validate(result, [1]).has_errors()


def test_dict_combine_different_keys():
    base = schema.dict({"id": schema.int, "name": schema.str})

    result = refine(base, refine.every(
        schema.dict({"id": schema.int.min(1), "name": schema.str}),
        schema.dict({"id": schema.int, "name": schema.str.len(2)}),
    ))

    assert not validate(result, {"id": 1, "name": "ab"}).has_errors()
    assert validate(result, {"id": 0, "name": "ab"}).has_errors()
    assert validate(result, {"id": 1, "name": "abc"}).has_errors()


def test_dict_combine_same_key():
    base = schema.dict({"x": schema.str})

    result = refine(base, refine.every(
        schema.dict({"x": schema.str.len(3)}),
        schema.dict({"x": schema.str.contains("a")}),
    ))

    assert not validate(result, {"x": "abc"}).has_errors()
    assert validate(result, {"x": "abcd"}).has_errors()
    assert validate(result, {"x": "bcd"}).has_errors()


def test_any_combine():
    base = schema.any(schema.int, schema.str)

    result = refine(base, refine.every(
        schema.any(schema.int.min(1), schema.str),
        schema.any(schema.int, schema.str.len(2)),
    ))

    assert not validate(result, 5).has_errors()
    assert validate(result, 0).has_errors()
    assert not validate(result, "ab").has_errors()
    assert validate(result, "a").has_errors()
    assert validate(result, None).has_errors()


def test_alias_combine():
    base = schema.alias("UserId", schema.int.min(1))

    result = refine(base, refine.every(
        refine.int.min(5),
        refine.int.max(10),
    ))

    assert not validate(result, 7).has_errors()
    assert validate(result, 4).has_errors()
    assert validate(result, 11).has_errors()


def test_any_base_with_patch_conditions_combine():
    base = schema.any(schema.int, schema.str)

    result = refine(base, refine.every(
        refine.int.min(1),
        refine.int.max(10),
    ))

    assert not validate(result, 5).has_errors()
    assert validate(result, 0).has_errors()
    assert validate(result, 11).has_errors()
    assert validate(result, "5").has_errors()


def test_alias_base_with_patch_conditions_combine():
    base = schema.alias("UserId", schema.int.min(1))

    result = refine(base, refine.every(
        refine.int.min(5),
        refine.int.max(10),
    ))

    assert not validate(result, 7).has_errors()
    assert validate(result, 4).has_errors()
    assert validate(result, 11).has_errors()


def test_dict_base_with_patch_conditions_combine():
    base = schema.dict({"x": schema.str})

    result = refine(base, refine.every(
        refine.dict({"x": refine.str.len(3)}),
        refine.dict({"x": refine.str.contains("a")}),
    ))

    assert not validate(result, {"x": "abc"}).has_errors()
    assert validate(result, {"x": "abcd"}).has_errors()
    assert validate(result, {"x": "bcd"}).has_errors()


def test_list_base_with_patch_conditions_combine():
    base = schema.list(schema.int)

    result = refine(base, refine.every(
        refine.list.len(2),
        refine.list(refine.int.min(1)),
    ))

    assert not validate(result, [1, 2]).has_errors()
    assert validate(result, [0, 1]).has_errors()
    assert validate(result, [1]).has_errors()


def test_combine_patch_conditions_support_as_is():
    base = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    result = refine(base, refine.every(
        refine.dict({"id": refine.int.max(5)}),
        refine.dict({"name": refine.str.len(3)}),
    ))

    assert not validate(result, {"id": 5, "name": "abc"}).has_errors()
    assert validate(result, {"id": 6, "name": "abc"}).has_errors()
    assert validate(result, {"id": 5, "name": "abcd"}).has_errors()


def test_is_refinement_with_combine():
    base = schema.str.len(5, 10)
    valid = refine.every(schema.str.len(7), refine.str.contains("a"))
    invalid = refine.every(schema.str.len(7), schema.str.contains("a"))

    assert is_refinement(base, valid)
    assert not is_refinement(base, invalid)
