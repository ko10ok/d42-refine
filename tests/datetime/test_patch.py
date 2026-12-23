from datetime import datetime
from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine

SKIP_REASON = "datetime min/max support is disabled until d42 supports it"
MIN_DT = datetime(2024, 1, 1, 12, 0)
MID_DT = datetime(2024, 6, 1, 12, 0)
MAX_DT = datetime(2024, 12, 1, 12, 0)
LOW_DT = datetime(2023, 12, 1, 12, 0)
HIGH_DT = datetime(2025, 1, 1, 12, 0)


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.datetime, refine.datetime, schema.datetime),
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        refine.datetime(datetime(2024, 1, 1, 12, 0)),
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
    ),
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        refine.datetime,
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
    ),
])
def test_datetime_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (
        schema.datetime(datetime(2024, 1, 1, 12, 0)),
        refine.datetime(datetime(2024, 1, 2, 12, 0)),
    ),
])
def test_datetime_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_patch_keeps_datetime_value_only():
    current = schema.datetime(datetime(2024, 1, 1, 12, 0))

    assert refine(current, refine.datetime(datetime(2024, 1, 1, 12, 0))) == current

    with raises(RefinementError):
        refine(current, refine.datetime(datetime(2024, 1, 2, 12, 0)))


@pytest.mark.skip(reason=SKIP_REASON)
@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        lambda: schema.datetime.min(MIN_DT),
        lambda: refine.datetime.min(MID_DT),
        lambda: schema.datetime.min(MID_DT),
    ),
    (
        lambda: schema.datetime.max(MAX_DT),
        lambda: refine.datetime.max(MID_DT),
        lambda: schema.datetime.max(MID_DT),
    ),
    (
        lambda: schema.datetime.min(MIN_DT).max(MAX_DT),
        lambda: refine.datetime.min(MID_DT),
        lambda: schema.datetime.min(MID_DT).max(MAX_DT),
    ),
    (
        lambda: schema.datetime.min(MIN_DT).max(MAX_DT),
        lambda: refine.datetime.max(MID_DT),
        lambda: schema.datetime.min(MIN_DT).max(MID_DT),
    ),
    (
        lambda: schema.datetime.min(MIN_DT).max(MAX_DT),
        lambda: refine.datetime.min(MID_DT).max(MID_DT),
        lambda: schema.datetime.min(MID_DT).max(MID_DT),
    ),
])
def test_datetime_patch_narrows_bounds(current: Any, patch_schema: Any,
                                       expected: Any) -> None:
    current_schema = current()
    patch_schema = patch_schema()
    res = refine(current_schema, patch_schema)

    assert res == expected()
    assert is_refinement(current_schema, patch_schema)


@pytest.mark.skip(reason=SKIP_REASON)
@pytest.mark.parametrize(("current", "patch_schema"), [
    (lambda: schema.datetime.min(MID_DT), lambda: refine.datetime.min(MIN_DT)),
    (lambda: schema.datetime.max(MID_DT), lambda: refine.datetime.max(MAX_DT)),
    (
        lambda: schema.datetime.min(MIN_DT).max(MAX_DT),
        lambda: refine.datetime.min(LOW_DT),
    ),
    (
        lambda: schema.datetime.min(MIN_DT).max(MAX_DT),
        lambda: refine.datetime.max(HIGH_DT),
    ),
    (lambda: schema.datetime.min(MIN_DT), lambda: refine.datetime.max(LOW_DT)),
])
def test_datetime_patch_widens_or_empty_range_error(
        current: Any, patch_schema: Any) -> None:
    current_schema = current()
    patch_schema = patch_schema()
    with raises(RefinementError):
        refine(current_schema, patch_schema)

    assert not is_refinement(current_schema, patch_schema)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_patch_keeps_value_and_narrows_bounds():
    current = schema.datetime(MID_DT)

    res = refine(current, refine.datetime.min(MIN_DT).max(MAX_DT))

    assert res == schema.datetime(MID_DT).min(MIN_DT).max(MAX_DT)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_patch_value_outside_patched_bounds_error():
    current = schema.datetime(MID_DT)

    with raises(RefinementError):
        refine(current, refine.datetime.min(MAX_DT))


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_patch_value_outside_current_bounds_error():
    current = schema.datetime.min(MAX_DT)

    with raises(RefinementError):
        refine(current, refine.datetime(MID_DT))
