from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from district42_exp_types.numeric import NumericSchema, schema_numeric  # noqa: F401
from pytest import raises

from d42_refine import Patch, RefinementError, refine


def test_numeric_patch_min_and_max():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, refine.numeric.min(5))

    with then:
        assert res == schema.numeric.min(5).max(10)


def test_numeric_patch_max():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, refine.numeric.max(5))

    with then:
        assert res == schema.numeric.min(1).max(5)


def test_numeric_patch_value():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, refine.numeric("5"))

    with then:
        assert res == schema.numeric("5").min(1).max(10)


def test_numeric_patch_identity():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, refine.numeric)

    with then:
        assert res == base


def test_numeric_patch_is_patch():
    with given:
        pass

    with when:
        res = refine.numeric.min(1)

    with then:
        assert isinstance(res, Patch)


@pytest.mark.parametrize(("base", "patch_schema"), [
    (schema.numeric.min(1), refine.numeric.min(0)),
    (schema.numeric.max(10), refine.numeric.max(11)),
    (schema.numeric.min(1).max(10), refine.numeric.min(11)),
    (schema.numeric.min(1).max(10), refine.numeric("11")),
])
def test_numeric_patch_widens_error(base: Any, patch_schema: Any):
    with given:
        pass

    with when, raises(RefinementError):
        refine(base, patch_schema)

    with then:
        pass
