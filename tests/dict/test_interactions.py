from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_dict_refine_does_not_mix_with_list():
    with raises(RefinementError):
        refine(schema.dict({"id": schema.int}), schema.list(schema.int))


def test_dict_patch_does_not_mix_with_list():
    with raises(RefinementError):
        refine(schema.dict({"id": schema.int}), patch.list([patch.int]))


def test_dict_refines_with_any_branch():
    narrow = schema.any(schema.dict({"id": schema.int(1)}))

    assert refine(schema.dict({"id": schema.int}), narrow) == schema.dict({"id": schema.int(1)})


def test_dict_refines_inside_list():
    current = schema.list([schema.dict({"id": schema.int})])
    narrow = schema.list([schema.dict({"id": schema.int.min(1)})])

    assert refine(current, narrow) == narrow
