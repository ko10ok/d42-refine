from datetime import datetime
from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.datetime, patch.datetime, schema.datetime),
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        patch.datetime(datetime(2024, 1, 1, 12, 0)),
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
    ),
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        patch.datetime,
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
    ),
])
def test_datetime_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        patch.datetime(datetime(2024, 1, 2, 12, 0)),
    ),
])
def test_datetime_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_patch_keeps_datetime_value_only():
    current = schema.datetime(datetime(2024, 1, 1, 12, 0))

    assert refine(current, patch.datetime(datetime(2024, 1, 1, 12, 0))) == current

    with raises(RefinementError):
        refine(current, patch.datetime(datetime(2024, 1, 2, 12, 0)))
