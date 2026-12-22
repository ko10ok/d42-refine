from datetime import datetime
from typing import Any, Callable

import pytest
from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine

SKIP_REASON = "datetime min/max support is disabled until d42 supports it"
MIN_DT = datetime(2024, 1, 1, 12, 0)
MID_DT = datetime(2024, 6, 1, 12, 0)
MAX_DT = datetime(2024, 12, 1, 12, 0)
LOW_DT = datetime(2023, 12, 1, 12, 0)
HIGH_DT = datetime(2025, 1, 1, 12, 0)


def test_datetime_refinement():
    with given:
        value = datetime(2024, 1, 1, 12, 30)
        base = schema.datetime
        narrow = schema.datetime(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime(value)


def test_datetime_refine_does_not_mutate_inputs():
    value = datetime(2024, 1, 1, 12, 30)
    base = schema.datetime
    narrow = schema.datetime(value)

    res = refine(base, narrow)

    assert base == schema.datetime
    assert narrow == schema.datetime(value)

    assert res == schema.datetime(value)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_min_refinement():
    with given:
        base = schema.datetime.min(MIN_DT)
        narrow = schema.datetime.min(MID_DT)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime.min(MID_DT)
        assert is_refinement(base, narrow)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_max_refinement():
    with given:
        base = schema.datetime.max(MAX_DT)
        narrow = schema.datetime.max(MID_DT)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime.max(MID_DT)
        assert is_refinement(base, narrow)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_bounds_refinement():
    with given:
        base = schema.datetime.min(MIN_DT).max(MAX_DT)
        narrow = schema.datetime.min(MID_DT).max(MID_DT)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow
        assert is_refinement(base, narrow)


@pytest.mark.skip(reason=SKIP_REASON)
@pytest.mark.parametrize("narrow", [
    lambda: schema.datetime.min(LOW_DT),
    lambda: schema.datetime.max(HIGH_DT),
    lambda: schema.datetime,
])
def test_datetime_wider_refinement_error(narrow: Callable[[], Any]):
    with given:
        base = schema.datetime.min(MIN_DT).max(MAX_DT)
        narrow_schema = narrow()

    with when, raises(RefinementError) as exception:
        refine(base, narrow_schema)

    with then:
        assert not is_refinement(base, narrow_schema)
        assert str(exception.value)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_value_refinement():
    with given:
        base = schema.datetime.min(MIN_DT).max(MAX_DT)
        narrow = schema.datetime(MID_DT)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime(MID_DT)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_value_outside_bounds_error():
    with given:
        base = schema.datetime.min(MIN_DT).max(MAX_DT)

    with when, raises(RefinementError):
        refine(base, schema.datetime(LOW_DT))


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_bounds_refine_does_not_mutate_inputs():
    base = schema.datetime.min(MIN_DT).max(MAX_DT)
    narrow = schema.datetime.min(MID_DT).max(MID_DT)

    res = refine(base, narrow)

    assert base == schema.datetime.min(MIN_DT).max(MAX_DT)
    assert narrow == schema.datetime.min(MID_DT).max(MID_DT)

    assert res == schema.datetime.min(MID_DT).max(MID_DT)
