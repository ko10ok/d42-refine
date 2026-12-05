from datetime import date, datetime
from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, complete, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.any(schema.int, schema.str),
        patch.any,
        schema.any(schema.int, schema.str),
    ),
    (
        schema.any(schema.int, schema.str),
        patch.any(patch.int.min(1)),
        schema.int.min(1),
    ),
    (
        schema.any(schema.int, schema.str),
        patch.any(patch.int.min(1), patch.str.len(2)),
        schema.any(schema.int.min(1), schema.str.len(2)),
    ),
    (
        schema.any,
        patch.any(patch.int, patch.str),
        schema.any(schema.int, schema.str),
    ),
    (
        schema.int,
        patch.any(patch.int.min(1), patch.int.max(5)),
        schema.any(schema.int.min(1), schema.int.max(5)),
    ),
])
def test_any_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.any(schema.int, schema.str), patch.any(patch.int.min(1), patch.float)),
    (schema.any(schema.int, schema.str), patch.any(patch.float)),
    (schema.any(schema.int, schema.str), patch.any(patch.none)),
])
def test_any_patch_no_matching_branch_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_any_patch_branch_error_has_index_path():
    current = schema.any(schema.int.min(1), schema.str)

    with raises(RefinementError) as exception:
        refine(current, patch.any(patch.int.min(0), patch.float))

    assert "0" in str(exception.value) or "1" in str(exception.value)


def test_alias_patch_preserves_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert refine(current, patch.int.max(5)) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_alias_patch_argument_preserves_current_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert refine(current, patch.alias("PatchAlias", patch.int.max(5))) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_complete_preserves_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert complete(current, patch.int.max(5)) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_alias_patch_inside_dict_preserves_alias_name():
    current = schema.dict({
        "id": schema.alias("UserId", schema.int.min(1).max(10)),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(5),
    })

    assert refine(current, patch_schema) == schema.dict({
        "id": schema.alias("UserId", schema.int.min(1).max(5)),
        "name": schema.str,
    })


def test_alias_patch_inside_any_preserves_alias_name():
    current = schema.any(
        schema.alias("UserId", schema.int.min(1).max(10)),
        schema.str,
    )

    res = refine(current, patch.any(patch.int.max(5)))

    assert res == schema.alias("UserId", schema.int.min(1).max(5))


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.date, patch.datetime),
    (schema.datetime, patch.date),
    (schema.bool, patch.int),
    (schema.int, patch.bool),
])
def test_patch_does_not_mix_special_types(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_patch_keeps_date_value_only():
    current = schema.date(date(2024, 1, 1))

    assert refine(current, patch.date(date(2024, 1, 1))) == current

    with raises(RefinementError):
        refine(current, patch.date(date(2024, 1, 2)))


def test_patch_keeps_datetime_value_only():
    current = schema.datetime(datetime(2024, 1, 1, 12, 0))

    assert refine(current, patch.datetime(datetime(2024, 1, 1, 12, 0))) == current

    with raises(RefinementError):
        refine(current, patch.datetime(datetime(2024, 1, 2, 12, 0)))
