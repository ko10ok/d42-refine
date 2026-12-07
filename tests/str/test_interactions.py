from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_str_patch_does_not_mix_with_bytes():
    with raises(RefinementError):
        refine(schema.str, patch.bytes)


def test_str_refines_with_any_branch():
    narrow = schema.any(schema.str("x"))

    assert refine(schema.str, narrow) == schema.str("x")


def test_str_refines_with_alias():
    narrow = schema.alias("Name", schema.str("x"))

    assert refine(schema.str, narrow) == schema.str("x")
