from typing import Any

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.int, patch.bool),
    (schema.int, patch.float),
    (schema.int.min(0).max(1), patch.bool),
])
def test_int_patch_does_not_mix_types(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_bool_inside_int_range_is_not_refinement_error():
    with raises(RefinementError):
        refine(schema.int.min(0).max(1), schema.bool(True))


def test_bool_is_not_int_refinement_error():
    with raises(RefinementError):
        refine(schema.int.min(2), schema.bool)


def test_bool_is_not_a_subtype_of_int():
    with raises(RefinementError):
        refine(schema.int.min(0).max(1), schema.bool)


def test_int_refines_with_any_branches():
    narrow = schema.any(schema.int(1), schema.int(2))

    assert refine(schema.int.min(0), narrow) == narrow


def test_int_refines_with_alias():
    narrow = schema.alias("UserId", schema.int(1))

    assert refine(schema.int.min(0), narrow) == schema.int(1)
