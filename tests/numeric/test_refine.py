from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from district42_exp_types.numeric import NumericSchema, schema_numeric  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine


def test_numeric_equal_schema_is_noop():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, schema.numeric.min(1).max(10))

    with then:
        assert res == base
        assert isinstance(res, NumericSchema)


def test_numeric_type_to_min():
    with given:
        base = schema.numeric
        narrow = schema.numeric.min(1)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.numeric.min(1)


def test_numeric_narrows_min():
    with given:
        base = schema.numeric.min(1).max(10)
        narrow = schema.numeric.min(5).max(10)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.numeric.min(5).max(10)
        assert is_refinement(base, narrow)


def test_numeric_narrows_max():
    with given:
        base = schema.numeric.min(1).max(10)
        narrow = schema.numeric.min(1).max(5)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.numeric.min(1).max(5)


def test_numeric_fixes_value():
    with given:
        base = schema.numeric.min(1).max(10)
        narrow = schema.numeric("5")

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.numeric("5")


@pytest.mark.parametrize(("base", "narrow"), [
    (schema.numeric.min(1), schema.numeric.min(0)),
    (schema.numeric.max(10), schema.numeric.max(11)),
    (schema.numeric.min(1).max(10), schema.numeric.min(11)),
    (schema.numeric.min(1).max(10), schema.numeric.max(0)),
    (schema.numeric.max(5), schema.numeric.min(6)),
    (schema.numeric("5"), schema.numeric.min(1)),
    (schema.numeric("5"), schema.numeric("6")),
])
def test_numeric_widens_error(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_numeric_rejects_non_numeric():
    with raises(RefinementError, match="can not be refined with IntSchema"):
        refine(schema.numeric, schema.int)


def test_numeric_refine_does_not_mutate_inputs():
    base = schema.numeric.min(1).max(10)
    narrow = schema.numeric.min(3).max(8)

    res = refine(base, narrow)

    assert base == schema.numeric.min(1).max(10)
    assert narrow == schema.numeric.min(3).max(8)
    assert res == schema.numeric.min(3).max(8)
