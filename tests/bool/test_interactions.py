from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_bool_patch_does_not_mix_with_int():
    with raises(RefinementError):
        refine(schema.bool, patch.int)


def test_bool_patch_does_not_mix_with_none():
    with raises(RefinementError):
        refine(schema.bool, patch.none)


def test_bool_refines_with_any_branch():
    narrow = schema.any(schema.bool(True))

    assert refine(schema.bool, narrow) == schema.bool(True)
