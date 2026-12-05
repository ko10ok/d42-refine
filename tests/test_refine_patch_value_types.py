from datetime import date, datetime
from typing import Any
from uuid import UUID

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine

UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")
OTHER_UUID_VALUE = UUID("00000000-0000-4000-8000-000000000002")


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.bool, patch.bool, schema.bool),
    (schema.bool, patch.bool(True), schema.bool(True)),
    (schema.bool, patch.bool(False), schema.bool(False)),
    (schema.bool(True), patch.bool, schema.bool(True)),
    (schema.none, patch.none, schema.none),
    (schema.date, patch.date, schema.date),
    (schema.date(date(2024, 1, 1)), patch.date(date(2024, 1, 1)), schema.date(date(2024, 1, 1))),
    (schema.date(date(2024, 1, 1)), patch.date, schema.date(date(2024, 1, 1))),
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
    (schema.uuid4, patch.uuid4, schema.uuid4),
    (schema.uuid4(UUID_VALUE), patch.uuid4(UUID_VALUE), schema.uuid4(UUID_VALUE)),
    (schema.uuid4(UUID_VALUE), patch.uuid4, schema.uuid4(UUID_VALUE)),
])
def test_value_only_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.bool(True), patch.bool(False)),
    (schema.date(date(2024, 1, 1)), patch.date(date(2024, 1, 2))),
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        patch.datetime(datetime(2024, 1, 2, 12, 0)),
    ),
    (schema.uuid4(UUID_VALUE), patch.uuid4(OTHER_UUID_VALUE)),
])
def test_value_only_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_value_only_patch_does_not_mix_none_and_bool():
    with raises(RefinementError):
        refine(schema.none, patch.bool)
    with raises(RefinementError):
        refine(schema.bool, patch.none)
