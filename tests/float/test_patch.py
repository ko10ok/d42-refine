from typing import Any

import pytest
from d42 import schema, validate
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.float.min(0.5).max(2.5),
        patch.float.min(1.0),
        schema.float.min(1.0).max(2.5),
    ),
    (
        schema.float.min(0.5).max(2.5),
        patch.float.max(2.0),
        schema.float.min(0.5).max(2.0),
    ),
    (
        schema.float.min(0.5).max(2.5),
        patch.float.min(0.5).max(2.5),
        schema.float.min(0.5).max(2.5),
    ),
])
def test_float_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.float.min(0.5).max(2.5), patch.float.min(0.4)),
    (schema.float.min(0.5).max(2.5), patch.float.max(2.6)),
    (schema.float.min(0.5).max(2.5), patch.float.min(2.5).max(0.5)),
])
def test_float_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_float_patch_value_and_bounds():
    current = schema.float.min(0.5).max(2.5)

    res = refine(current, patch.float(1.5))

    assert validate(res, 1.5).has_errors() is False
    assert validate(res, 1.4).has_errors() is True
    assert validate(res, 1.6).has_errors() is True
