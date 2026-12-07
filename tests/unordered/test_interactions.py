from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_unordered_refine_does_not_mix_with_dict():
    with raises(RefinementError):
        refine(schema.unordered([schema.int]), schema.dict({"id": schema.int}))


def test_unordered_patch_does_not_mix_with_dict():
    with raises(RefinementError):
        refine(schema.unordered([schema.int]), patch.dict({"id": patch.int}))


def test_unordered_refines_with_any_branch():
    narrow = schema.any(schema.unordered([schema.int(1)]))

    assert refine(schema.unordered(schema.int), narrow) == schema.unordered([
        schema.int(1),
    ])


def test_unordered_refines_inside_dict():
    current = schema.dict({"items": schema.unordered([schema.int])})
    narrow = schema.dict({"items": schema.unordered([schema.int.min(1)])})

    assert refine(current, narrow) == narrow


def test_unordered_refines_inside_list():
    current = schema.list([schema.unordered([schema.int])])
    narrow = schema.list([schema.unordered([schema.int.min(1)])])

    assert refine(current, narrow) == narrow


def test_unordered_as_narrow_for_plain_list_error():
    with given:
        base = schema.list([schema.int])
        narrow = schema.unordered([schema.int])

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_plain_list_as_narrow_for_unordered_error():
    with given:
        base = schema.unordered([schema.int])
        narrow = schema.list([schema.int])

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass
