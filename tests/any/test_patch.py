from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.any(schema.int, schema.str),
        refine.any,
        schema.any(schema.int, schema.str),
    ),
    (
        schema.any(schema.int, schema.str),
        refine.any(refine.int.min(1)),
        schema.int.min(1),
    ),
    (
        schema.any(schema.int, schema.str),
        refine.any(refine.int.min(1), refine.str.len(2)),
        schema.any(schema.int.min(1), schema.str.len(2)),
    ),
    (
        schema.any,
        refine.any(refine.int, refine.str),
        schema.any(schema.int, schema.str),
    ),
    (
        schema.int,
        refine.any(refine.int.min(1), refine.int.max(5)),
        schema.any(schema.int.min(1), schema.int.max(5)),
    ),
])
def test_any_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.any(schema.int, schema.str), refine.any(refine.int.min(1), refine.float)),
    (schema.any(schema.int, schema.str), refine.any(refine.float)),
    (schema.any(schema.int, schema.str), refine.any(refine.none)),
])
def test_any_patch_no_matching_branch_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_any_patch_branch_error_has_index_path():
    current = schema.any(schema.int.min(1), schema.str)

    with raises(RefinementError) as exception:
        refine(current, refine.any(refine.int.min(0), refine.float))

    assert "0" in str(exception.value) or "1" in str(exception.value)
