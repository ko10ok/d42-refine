from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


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
