from datetime import date, datetime
from uuid import uuid4

import pytest
from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine


def test_int_refinement():
    with given:
        base = schema.int.min(1).max(10)
        narrow = schema.int.min(3).max(8)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.int.min(3).max(8)
        assert is_refinement(base, narrow)


@pytest.mark.parametrize("narrow", [
    schema.int.min(0),
    schema.int.max(11),
    schema.int,
])
def test_int_wider_refinement_error(narrow):
    with given:
        base = schema.int.min(1).max(10)

    with when, raises(RefinementError) as exception:
        refine(base, narrow)

    with then:
        assert not is_refinement(base, narrow)
        assert str(exception.value)


def test_int_value_refinement():
    with given:
        base = schema.int.min(1)
        narrow = schema.int(3)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.int(3)


def test_int_value_refinement_error():
    with given:
        base = schema.int.min(5)

    with when, raises(RefinementError):
        refine(base, schema.int(3))


def test_int_fixed_value_requires_narrow_value():
    with given:
        base = schema.int(3)

    with when, raises(RefinementError):
        refine(base, schema.int.min(3))


def test_bool_is_int_refinement():
    with given:
        base = schema.int.min(0).max(1)
        narrow = schema.bool(True)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.bool(True)


def test_bool_is_not_int_refinement_error():
    with given:
        base = schema.int.min(2)

    with when, raises(RefinementError):
        refine(base, schema.bool)


def test_float_refinement():
    with given:
        base = schema.float.min(1.0).max(10.0)
        narrow = schema.float.min(2.0).max(8.0)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.float.min(2.0).max(8.0)


def test_none_refinement():
    with given:
        base = schema.none

    with when:
        res = refine(base, schema.none)

    with then:
        assert res == schema.none


def test_bool_value_refinement():
    with given:
        base = schema.bool

    with when:
        res = refine(base, schema.bool(True))

    with then:
        assert res == schema.bool(True)


def test_uuid4_refinement():
    with given:
        value = uuid4()
        base = schema.uuid4
        narrow = schema.uuid4(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.uuid4(value)


def test_date_refinement():
    with given:
        value = date(2024, 1, 1)
        base = schema.date
        narrow = schema.date(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.date(value)


def test_datetime_refinement():
    with given:
        value = datetime(2024, 1, 1, 12, 30)
        base = schema.datetime
        narrow = schema.datetime(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime(value)


def test_datetime_is_date_refinement():
    with given:
        value = datetime(2024, 1, 1, 12, 30)
        base = schema.date
        narrow = schema.datetime(value)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.datetime(value)


def test_date_is_not_datetime_refinement_error():
    with given:
        base = schema.datetime

    with when, raises(RefinementError):
        refine(base, schema.date)
