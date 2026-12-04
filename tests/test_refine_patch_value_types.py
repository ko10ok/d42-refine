from datetime import date, datetime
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
def test_value_only_patch_narrows(current, patch_schema, expected):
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
def test_value_only_patch_widens_error(current, patch_schema):
    with raises(RefinementError):
        refine(current, patch_schema)


MIN_DT = datetime(2024, 1, 1, 12, 0)
MID_DT = datetime(2024, 6, 1, 12, 0)
MAX_DT = datetime(2024, 12, 1, 12, 0)
LOW_DT = datetime(2023, 12, 1, 12, 0)
HIGH_DT = datetime(2025, 1, 1, 12, 0)


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.datetime.min(MIN_DT),
        patch.datetime.min(MID_DT),
        schema.datetime.min(MID_DT),
    ),
    (
        schema.datetime.max(MAX_DT),
        patch.datetime.max(MID_DT),
        schema.datetime.max(MID_DT),
    ),
    (
        schema.datetime.min(MIN_DT).max(MAX_DT),
        patch.datetime.min(MID_DT),
        schema.datetime.min(MID_DT).max(MAX_DT),
    ),
    (
        schema.datetime.min(MIN_DT).max(MAX_DT),
        patch.datetime.max(MID_DT),
        schema.datetime.min(MIN_DT).max(MID_DT),
    ),
    (
        schema.datetime.min(MIN_DT).max(MAX_DT),
        patch.datetime.min(MID_DT).max(MID_DT),
        schema.datetime.min(MID_DT).max(MID_DT),
    ),
])
def test_datetime_patch_narrows_bounds(current, patch_schema, expected):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.datetime.min(MID_DT), patch.datetime.min(MIN_DT)),
    (schema.datetime.max(MID_DT), patch.datetime.max(MAX_DT)),
    (schema.datetime.min(MIN_DT).max(MAX_DT), patch.datetime.min(LOW_DT)),
    (schema.datetime.min(MIN_DT).max(MAX_DT), patch.datetime.max(HIGH_DT)),
    (schema.datetime.min(MIN_DT), patch.datetime.max(LOW_DT)),
])
def test_datetime_patch_widens_or_empty_range_error(current, patch_schema):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_datetime_patch_keeps_value_and_narrows_bounds():
    current = schema.datetime(MID_DT)

    res = refine(current, patch.datetime.min(MIN_DT).max(MAX_DT))

    assert res == schema.datetime(MID_DT).min(MIN_DT).max(MAX_DT)


def test_datetime_patch_value_outside_patched_bounds_error():
    current = schema.datetime(MID_DT)

    with raises(RefinementError):
        refine(current, patch.datetime.min(MAX_DT))


def test_datetime_patch_value_outside_current_bounds_error():
    current = schema.datetime.min(MAX_DT)

    with raises(RefinementError):
        refine(current, patch.datetime(MID_DT))


def test_value_only_patch_does_not_mix_none_and_bool():
    with raises(RefinementError):
        refine(schema.none, patch.bool)
    with raises(RefinementError):
        refine(schema.bool, patch.none)
