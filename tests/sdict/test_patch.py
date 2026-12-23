
from baby_steps import given, then, when
from d42 import optional, schema
from district42_exp_types.sdict import SDictSchema, rollout, schema_sdict  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, refine


def test_sdict_patch_narrows_and_preserves_class():
    with given:
        base = schema.sdict({"id": schema.int, "name": schema.str})

    with when:
        res = refine(base, refine.sdict({"id": refine.int.min(1)}))

    with then:
        assert res == schema.sdict({"id": schema.int.min(1), "name": schema.str})
        assert isinstance(res, SDictSchema)


def test_sdict_patch_nested_sdict():
    with given:
        base = schema.sdict({"user": {"name": schema.str}})

    with when:
        res = refine(base, refine.sdict({
            "user": refine.sdict({"name": refine.str.len(2)}),
        }))

    with then:
        assert res == schema.sdict({"user": {"name": schema.str.len(2)}})
        assert isinstance(res.props.keys["user"][0], SDictSchema)


def test_sdict_patch_dotted_key():
    with given:
        base = schema.sdict({"a.b": schema.int})

    with when:
        res = refine(base, refine.sdict({"a.b": refine.int.min(1)}))

    with then:
        assert res == schema.sdict({"a.b": schema.int.min(1)})


def test_sdict_patch_dotted_key_nested_levels():
    with given:
        base = schema.sdict({"a.b.c": schema.int})

    with when:
        res = refine(base, refine.sdict({"a.b.c": refine.int.min(1)}))

    with then:
        assert res == schema.sdict({"a.b.c": schema.int.min(1)})


def test_sdict_patch_dotted_key_unknown_error():
    with given:
        base = schema.sdict({"a.b": schema.int})

    with when, raises(RefinementError, match="unknown"):
        refine(base, refine.sdict({"x.y": refine.int.min(1)}))

    with then:
        pass


def test_sdict_patch_dotted_key_absent():
    with given:
        base = schema.sdict({optional("a.b"): schema.int})

    with when:
        res = refine(base, refine.sdict({"a.b": refine.absent}))

    with then:
        nested = res.props.keys["a"][0]
        assert nested.props.keys["b"] == (schema.int, optional.absent)


def test_sdict_patch_dotted_key_required():
    with given:
        base = schema.sdict({optional("a.b"): schema.int})

    with when:
        res = refine(base, refine.sdict({"a.b": refine.required}))

    with then:
        assert res == schema.sdict({"a.b": schema.int})


def test_sdict_patch_nested_plain_dict_supports_absent():
    with given:
        base = schema.sdict({optional("a.b"): schema.int})

    with when:
        res = refine(base, refine.sdict({"a": {"b": refine.absent}}))

    with then:
        nested = res.props.keys["a"][0]
        assert nested.props.keys["b"] == (schema.int, optional.absent)


def test_sdict_patch_optional_to_required():
    with given:
        base = schema.sdict({optional("name"): schema.str})

    with when:
        res = refine(base, refine.sdict({"name": refine.required}))

    with then:
        assert res == schema.sdict({"name": schema.str})


def test_sdict_patch_optional_to_absent():
    with given:
        base = schema.sdict({optional("name"): schema.str})

    with when:
        res = refine(base, refine.sdict({"name": refine.absent}))

    with then:
        assert res.props.keys["name"] == (schema.str, optional.absent)


def test_sdict_patch_required_to_absent_error():
    with given:
        base = schema.sdict({"name": schema.str})

    with when, raises(RefinementError):
        refine(base, refine.sdict({"name": refine.absent}))

    with then:
        pass
