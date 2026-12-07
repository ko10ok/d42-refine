from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_float_patch_does_not_mix_with_int():
    with raises(RefinementError):
        refine(schema.float, patch.int)


def test_float_refines_with_any_branches():
    narrow = schema.any(schema.float(1.0), schema.float(2.0))

    assert refine(schema.float.min(0.0), narrow) == narrow
