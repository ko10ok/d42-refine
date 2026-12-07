from d42 import schema

from d42_refine import patch, refine


def test_none_patch_narrows():
    assert refine(schema.none, patch.none) == schema.none
