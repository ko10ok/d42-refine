from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_list_refine_does_not_mix_with_dict():
    with raises(RefinementError):
        refine(schema.list(schema.int), schema.dict({"id": schema.int}))


def test_list_patch_does_not_mix_with_dict():
    with raises(RefinementError):
        refine(schema.list(schema.int), patch.dict({"id": patch.int}))


def test_list_refines_with_any_branch():
    narrow = schema.any(schema.list([schema.int(1)]))

    assert refine(schema.list(schema.int), narrow) == schema.list([schema.int(1)])


def test_list_refines_inside_dict():
    current = schema.dict({"items": schema.list(schema.int)})
    narrow = schema.dict({"items": schema.list(schema.int.min(1))})

    assert refine(current, narrow) == narrow
