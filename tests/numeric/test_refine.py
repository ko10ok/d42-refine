from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.substitution.errors import SubstitutionError
from district42_exp_types.numeric import NumericSchema, schema_numeric  # noqa: F401
from pytest import raises

from d42_refine import Patch, RefinementError, is_refinement, patch, refine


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


def test_numeric_is_refinement_false_for_wider_schema():
    with given:
        base = schema.numeric.min(1)
        narrow = schema.numeric.min(0)

    with when:
        res = is_refinement(base, narrow)

    with then:
        assert res is False


def test_numeric_nested_in_dict():
    with given:
        base = schema.dict({"value": schema.numeric.min(1)})
        narrow = schema.dict({"value": schema.numeric.min(5)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({"value": schema.numeric.min(5)})


def test_numeric_nested_in_list():
    with given:
        base = schema.list([schema.numeric.min(1)])
        narrow = schema.list([schema.numeric.min(5)])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.numeric.min(5)])


def test_numeric_patch_min_and_max():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, patch.numeric.min(5))

    with then:
        assert res == schema.numeric.min(5).max(10)


def test_numeric_patch_max():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, patch.numeric.max(5))

    with then:
        assert res == schema.numeric.min(1).max(5)


def test_numeric_patch_value():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, patch.numeric("5"))

    with then:
        assert res == schema.numeric("5").min(1).max(10)


def test_numeric_patch_identity():
    with given:
        base = schema.numeric.min(1).max(10)

    with when:
        res = refine(base, patch.numeric)

    with then:
        assert res == base


def test_numeric_patch_is_patch():
    with given:
        pass

    with when:
        res = patch.numeric.min(1)

    with then:
        assert isinstance(res, Patch)


@pytest.mark.parametrize(("base", "patch_schema"), [
    (schema.numeric.min(1), patch.numeric.min(0)),
    (schema.numeric.max(10), patch.numeric.max(11)),
    (schema.numeric.min(1).max(10), patch.numeric.min(11)),
    (schema.numeric.min(1).max(10), patch.numeric("11")),
])
def test_numeric_patch_widens_error(base: Any, patch_schema: Any):
    with given:
        pass

    with when, raises(RefinementError):
        refine(base, patch_schema)

    with then:
        pass


def test_numeric_data_substitution():
    with given:
        base = schema.numeric.min(1)

    with when:
        res = refine(base, "5")

    with then:
        assert res == schema.numeric("5").min(1)


@pytest.mark.parametrize("value", ["0", "not-a-number"])
def test_numeric_data_substitution_error(value: str):
    with given:
        base = schema.numeric.min(1)

    with when, raises(SubstitutionError):
        refine(base, value)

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
