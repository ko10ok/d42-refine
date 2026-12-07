from baby_steps import given, then, when
from d42 import schema
from d42.declaration.types import DictSchema
from district42_exp_types.sdict import SDictSchema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_sdict_refine_does_not_mix_with_list():
    with raises(RefinementError):
        refine(schema.sdict({"id": schema.int}), schema.list(schema.int))


def test_sdict_patch_does_not_mix_with_list():
    with raises(RefinementError):
        refine(schema.sdict({"id": schema.int}), patch.list([patch.int]))


def test_sdict_refines_with_any_branch():
    narrow = schema.any(schema.sdict({"id": schema.int(1)}))

    assert refine(schema.sdict({"id": schema.int}), narrow) == schema.sdict({
        "id": schema.int(1),
    })


def test_sdict_refines_inside_list():
    current = schema.list([schema.sdict({"id": schema.int})])
    narrow = schema.list([schema.sdict({"id": schema.int.min(1)})])

    assert refine(current, narrow) == narrow


def test_sdict_refines_inside_dict():
    current = schema.dict({"user": schema.sdict({"id": schema.int})})
    narrow = schema.dict({"user": schema.sdict({"id": schema.int.min(1)})})

    assert refine(current, narrow) == narrow


def test_sdict_accepts_dict_patch_and_preserves_class():
    current = schema.sdict({"id": schema.int})

    assert refine(current, patch.dict({"id": patch.int.min(1)})) == schema.sdict({
        "id": schema.int.min(1),
    })


def test_sdict_narrow_from_dict_preserves_sdict_class():
    with given:
        base = schema.dict({"id": schema.int})
        narrow = schema.sdict({"id": schema.int.min(1)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"id": schema.int.min(1)})
        assert isinstance(res, SDictSchema)


def test_sdict_base_with_dict_narrow_returns_dict_class():
    with given:
        base = schema.sdict({"id": schema.int})
        narrow = schema.dict({"id": schema.int.min(1)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({"id": schema.int.min(1)})
        assert type(res) is DictSchema
