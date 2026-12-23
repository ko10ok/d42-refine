from d42 import schema

from d42_refine import refine


def test_none_patch_narrows():
    assert refine(schema.none, refine.none) == schema.none
