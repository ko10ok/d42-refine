from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize("patch_schema", [
    patch.int,
    patch.float,
    patch.bool,
    patch.str,
])
def test_numeric_patch_does_not_mix_types(patch_schema: Any):
    with raises(RefinementError):
        refine(schema.numeric, patch_schema)


def test_numeric_does_not_refine_known_schema():
    with raises(RefinementError):
        refine(schema.numeric, schema.int)


def test_numeric_refines_with_alias():
    narrow = schema.alias("Amount", schema.numeric("5"))

    assert refine(schema.numeric.min(0), narrow) == schema.numeric("5")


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
