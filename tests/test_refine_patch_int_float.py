from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema, validate
from d42.declaration.errors import DeclarationError
from pytest import raises

from d42_refine import RefinementError, is_refinement, patch, refine


def test_int_identity_patch():
    current = schema.int.min(1).max(10)
    assert refine(current, patch.int) == current


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.int.min(1).max(10),
        patch.int.min(5),
        schema.int.min(5).max(10),
    ),
    (
        schema.int.min(1).max(10),
        patch.int.max(5),
        schema.int.min(1).max(5),
    ),
    (
        schema.int.min(1).max(10),
        patch.int.min(1),
        schema.int.min(1).max(10),
    ),
    (
        schema.int.min(1).max(10),
        patch.int.max(10),
        schema.int.min(1).max(10),
    ),
    (
        schema.int.min(1).max(10),
        patch.int.min(10).max(10),
        schema.int.min(10).max(10),
    ),
    (
        schema.int.min(1),
        patch.int.max(10),
        schema.int.min(1).max(10),
    ),
    (
        schema.int.max(10),
        patch.int.min(1),
        schema.int.min(1).max(10),
    ),
])
def test_int_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    with given:
        pass

    with when:
        res = refine(current, patch_schema)

    with then:
        assert res == expected
        assert is_refinement(current, patch_schema)


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.int.min(1).max(10), patch.int.min(0)),
    (schema.int.min(1).max(10), patch.int.max(11)),
    (schema.int.min(1).max(10), patch.int.min(11)),
    (schema.int.min(1).max(10), patch.int.max(0)),
    (schema.int.min(1).max(10), patch.int.min(10).max(1)),
    (schema.int.min(1), patch.int.max(0)),
    (schema.int.max(10), patch.int.min(11)),
])
def test_int_patch_widens_error(current: Any, patch_schema: Any):
    with given:
        pass

    with when, raises(RefinementError) as exception:
        refine(current, patch_schema)

    with then:
        assert str(exception.value)
        assert not is_refinement(current, patch_schema)


def test_int_patch_fixed_value_stays_fixed():
    current = schema.int(5)

    res = refine(current, patch.int)

    assert validate(res, 5).has_errors() is False
    assert validate(res, 4).has_errors() is True
    assert validate(res, 6).has_errors() is True


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.int(5), patch.int(5)),
    (schema.int(5), patch.int.min(5).max(5)),
    (schema.int(5), patch.int.min(1).max(10)),
])
def test_int_patch_keeps_fixed_value_inside_range(current: Any, patch_schema: Any):
    res = refine(current, patch_schema)

    assert validate(res, 5).has_errors() is False
    assert validate(res, 4).has_errors() is True
    assert validate(res, 6).has_errors() is True


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.int(5), patch.int(6)),
    (schema.int(5), patch.int.min(6)),
    (schema.int(5), patch.int.max(4)),
])
def test_int_patch_fixed_value_outside_patch_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_int_patch_value_and_bound_contradiction_is_declaration_error():
    with raises(DeclarationError):
        patch.int(5).min(6)

    with raises(DeclarationError):
        patch.int(5).max(4)


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.int, patch.bool),
    (schema.bool, patch.int),
    (schema.int, patch.float),
    (schema.float, patch.int),
    (schema.int.min(0).max(1), patch.bool),
])
def test_int_patch_does_not_mix_types(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.float.min(0.5).max(2.5),
        patch.float.min(1.0),
        schema.float.min(1.0).max(2.5),
    ),
    (
        schema.float.min(0.5).max(2.5),
        patch.float.max(2.0),
        schema.float.min(0.5).max(2.0),
    ),
    (
        schema.float.min(0.5).max(2.5),
        patch.float.min(0.5).max(2.5),
        schema.float.min(0.5).max(2.5),
    ),
])
def test_float_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.float.min(0.5).max(2.5), patch.float.min(0.4)),
    (schema.float.min(0.5).max(2.5), patch.float.max(2.6)),
    (schema.float.min(0.5).max(2.5), patch.float.min(2.5).max(0.5)),
])
def test_float_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_float_patch_value_and_bounds():
    current = schema.float.min(0.5).max(2.5)

    res = refine(current, patch.float(1.5))

    assert validate(res, 1.5).has_errors() is False
    assert validate(res, 1.4).has_errors() is True
    assert validate(res, 1.6).has_errors() is True
