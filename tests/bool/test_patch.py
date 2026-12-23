from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.bool, refine.bool, schema.bool),
    (schema.bool, refine.bool(True), schema.bool(True)),
    (schema.bool, refine.bool(False), schema.bool(False)),
    (schema.bool(True), refine.bool, schema.bool(True)),
])
def test_bool_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.bool(True), refine.bool(False)),
])
def test_bool_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)
