from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_bytes_patch_does_not_mix_with_str():
    with raises(RefinementError):
        refine(schema.bytes, patch.str)
