from baby_steps import given, then, when
from d42 import schema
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


def test_sdict_base_with_dict_narrow_returns_sdict_class():
    with given:
        base = schema.sdict({"id": schema.int})
        narrow = schema.dict({"id": schema.int.min(1)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"id": schema.int.min(1)})
        assert isinstance(res, SDictSchema)


def test_sdict_refines_with_dict_schema_keeps_inputs():
    with given:
        base = schema.sdict({"id": schema.int, "name": schema.str})
        narrow = schema.dict({"id": schema.int.min(1), "name": schema.str})

    with when:
        res = refine(base, narrow)

    with then:
        assert base == schema.sdict({"id": schema.int, "name": schema.str})
        assert narrow == schema.dict({"id": schema.int.min(1), "name": schema.str})
        assert res == schema.sdict({"id": schema.int.min(1), "name": schema.str})
        assert isinstance(res, SDictSchema)


def test_sdict_dotted_refines_with_nested_dict_schema():
    with given:
        base = schema.sdict({"a.b": schema.int})
        narrow = schema.dict({"a": schema.dict({"b": schema.int.min(1)})})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"a": schema.sdict({"b": schema.int.min(1)})})
        assert isinstance(res, SDictSchema)


def test_sdict_is_refinement_with_dict_schema():
    assert is_refinement(
        schema.sdict({"id": schema.int}),
        schema.dict({"id": schema.int.min(1)}),
    ) is True


def test_sdict_is_not_refinement_with_wider_dict_schema():
    assert is_refinement(
        schema.sdict({"id": schema.int.min(1)}),
        schema.dict({"id": schema.int}),
    ) is False


def test_sdict_percent_dict_schema():
    with given:
        base = schema.sdict({"id": schema.int})
        narrow = schema.dict({"id": schema.int.min(1)})

    with when:
        enable_schema_substitution()
        try:
            res = base % narrow
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.sdict({"id": schema.int.min(1)})
        assert isinstance(res, SDictSchema)


def test_sdict_percent_patch_dict():
    with given:
        base = schema.sdict({"id": schema.int})

    with when:
        enable_schema_substitution()
        try:
            res = base % patch.dict({"id": patch.int.min(1)})
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.sdict({"id": schema.int.min(1)})
        assert isinstance(res, SDictSchema)


def test_sdict_with_dict_value_refines_with_sdict_narrow():
    with given:
        base = schema.sdict({"user": schema.dict({"id": schema.int})})
        narrow = schema.sdict({"user": schema.sdict({"id": schema.int.min(1)})})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow
        assert type(res) is SDictSchema
