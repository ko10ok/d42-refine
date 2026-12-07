
from baby_steps import given, then, when
from d42 import optional, schema
from district42_exp_types.sdict import SDictSchema, rollout, schema_sdict  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_sdict_patch_narrows_and_preserves_class():
    with given:
        base = schema.sdict({"id": schema.int, "name": schema.str})

    with when:
        res = refine(base, patch.sdict({"id": patch.int.min(1)}))

    with then:
        assert res == schema.sdict({"id": schema.int.min(1), "name": schema.str})
        assert isinstance(res, SDictSchema)


def test_sdict_patch_nested_sdict():
    with given:
        base = schema.sdict({"user": {"name": schema.str}})

    with when:
        res = refine(base, patch.sdict({
            "user": patch.sdict({"name": patch.str.len(2)}),
        }))

    with then:
        assert res == schema.sdict({"user": {"name": schema.str.len(2)}})
        assert isinstance(res.props.keys["user"][0], SDictSchema)


def test_sdict_patch_optional_to_required():
    with given:
        base = schema.sdict({optional("name"): schema.str})

    with when:
        res = refine(base, patch.sdict({"name": patch.required}))

    with then:
        assert res == schema.sdict({"name": schema.str})


def test_sdict_patch_optional_to_absent():
    with given:
        base = schema.sdict({optional("name"): schema.str})

    with when:
        res = refine(base, patch.sdict({"name": patch.absent}))

    with then:
        assert res.props.keys["name"] == (schema.str, optional.absent)


def test_sdict_patch_required_to_absent_error():
    with given:
        base = schema.sdict({"name": schema.str})

    with when, raises(RefinementError):
        refine(base, patch.sdict({"name": patch.absent}))

    with then:
        pass
