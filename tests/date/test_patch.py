from datetime import date
from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.date, patch.date, schema.date),
    (
        schema.date(date(2024, 1, 1)),
        patch.date(date(2024, 1, 1)),
        schema.date(date(2024, 1, 1)),
    ),
    (schema.date(date(2024, 1, 1)), patch.date, schema.date(date(2024, 1, 1))),
])
def test_date_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.date(date(2024, 1, 1)), patch.date(date(2024, 1, 2))),
])
def test_date_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_patch_keeps_date_value_only():
    current = schema.date(date(2024, 1, 1))

    assert refine(current, patch.date(date(2024, 1, 1))) == current

    with raises(RefinementError):
        refine(current, patch.date(date(2024, 1, 2)))
