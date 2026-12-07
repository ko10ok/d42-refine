from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_none_patch_does_not_mix_with_bool():
    with raises(RefinementError):
        refine(schema.none, patch.bool)


def test_none_refines_with_any_branch():
    narrow = schema.any(schema.none)

    assert refine(schema.none, narrow) == schema.none
