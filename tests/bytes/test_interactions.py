from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_bytes_patch_does_not_mix_with_str():
    with raises(RefinementError):
        refine(schema.bytes, patch.str)


def test_bytes_refines_with_any_branch():
    narrow = schema.any(schema.bytes(b"a"))

    assert refine(schema.bytes, narrow) == schema.bytes(b"a")
