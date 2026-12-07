
from baby_steps import given, then, when
from d42 import schema
from district42_exp_types.sdict import SDictSchema, rollout, schema_sdict  # noqa: F401

from d42_refine import refine


def test_sdict_dotted_data_is_rolled_out():
    with given:
        base = schema.sdict({"result.id": schema.int, "result.name": schema.str})

    with when:
        res = refine(base, {"result.id": 5, "result.name": "x"})

    with then:
        assert res == schema.sdict({
            "result.id": schema.int(5),
            "result.name": schema.str("x"),
        })
        assert isinstance(res, SDictSchema)
        assert isinstance(res.props.keys["result"][0], SDictSchema)


def test_sdict_data_keeps_class():
    with given:
        base = schema.sdict({"id": schema.int})

    with when:
        res = refine(base, {"id": 5})

    with then:
        assert res == schema.sdict({"id": schema.int(5)})
        assert isinstance(res, SDictSchema)


def test_sdict_prepare_data_passthrough_for_non_dict():
    assert SDictSchema.__d42_prepare_data__(schema.sdict({}), "x") == "x"
