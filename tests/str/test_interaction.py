from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_str_patch_does_not_mix_with_bytes():
    with raises(RefinementError):
        refine(schema.str, patch.bytes)
