from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.bool, patch.bool, schema.bool),
    (schema.bool, patch.bool(True), schema.bool(True)),
    (schema.bool, patch.bool(False), schema.bool(False)),
    (schema.bool(True), patch.bool, schema.bool(True)),
])
def test_bool_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.bool(True), patch.bool(False)),
])
def test_bool_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)
