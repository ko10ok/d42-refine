from d42 import schema
from d42.declaration.types import DictSchema
from district42_exp_types.sdict import SDictSchema
from pytest import raises

from d42_refine import (
    RefinementError,
    disable_schema_substitution,
    enable_schema_substitution,
    is_refinement,
    patch,
    refine,
)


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


def test_dict_refines_with_sdict_schema_keeps_inputs():
    base = schema.dict({"id": schema.int, "name": schema.str})
    narrow = schema.sdict({"id": schema.int.min(1), "name": schema.str})

    res = refine(base, narrow)

    assert base == schema.dict({"id": schema.int, "name": schema.str})
    assert narrow == schema.sdict({"id": schema.int.min(1), "name": schema.str})
    assert res == schema.sdict({"id": schema.int.min(1), "name": schema.str})
    assert type(res) is SDictSchema


def test_dict_refines_with_dotted_sdict_schema():
    base = schema.dict({"a": schema.dict({"b": schema.int})})
    narrow = schema.sdict({"a.b": schema.int.min(1)})

    res = refine(base, narrow)

    assert res == narrow
    assert type(res) is SDictSchema


def test_dict_is_refinement_with_sdict_schema():
    assert is_refinement(
        schema.dict({"id": schema.int}),
        schema.sdict({"id": schema.int.min(1)}),
    ) is True


def test_dict_is_not_refinement_with_wider_sdict_schema():
    assert is_refinement(
        schema.dict({"id": schema.int.min(1)}),
        schema.sdict({"id": schema.int}),
    ) is False


def test_dict_percent_sdict_schema():
    base = schema.dict({"id": schema.int})
    narrow = schema.sdict({"id": schema.int.min(1)})

    enable_schema_substitution()
    try:
        res = base % narrow
    finally:
        disable_schema_substitution()

    assert res == narrow
    assert type(res) is SDictSchema


def test_dict_percent_patch_sdict():
    base = schema.dict({"id": schema.int})

    enable_schema_substitution()
    try:
        res = base % patch.sdict({"id": patch.int.min(1)})
    finally:
        disable_schema_substitution()

    assert res == schema.dict({"id": schema.int.min(1)})
    assert type(res) is DictSchema


def test_dict_with_sdict_value_refines_with_dict_narrow():
    base = schema.dict({"user": schema.sdict({"id": schema.int})})
    narrow = schema.dict({"user": schema.dict({"id": schema.int.min(1)})})

    res = refine(base, narrow)

    assert res == schema.dict({"user": schema.sdict({"id": schema.int.min(1)})})
    assert type(res) is DictSchema
    assert isinstance(res.props.keys["user"][0], SDictSchema)
