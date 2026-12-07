from typing import Any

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
def test_int_wider_refinement_error(narrow: Any):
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


def test_int_empty_range_error():
    with given:
        base = schema.int.min(1).max(10)
        narrow = schema.int.min(8).max(2)

    with when, raises(RefinementError, match="range is empty"):
        refine(base, narrow)


def test_int_refine_does_not_mutate_inputs():
    base = schema.int.min(1).max(10)
    narrow = schema.int.min(3).max(8)

    res = refine(base, narrow)

    assert base == schema.int.min(1).max(10)
    assert narrow == schema.int.min(3).max(8)

    assert res == schema.int.min(3).max(8)
