from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import optional, schema
from d42.declaration.types import DictSchema
from district42_exp_types.sdict import SDictSchema, rollout, schema_sdict  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_sdict_equal_schema_is_noop():
    with given:
        base = schema.sdict({"id": schema.int, "name": schema.str})

    with when:
        res = refine(base, schema.sdict({"id": schema.int, "name": schema.str}))

    with then:
        assert res == base
        assert isinstance(res, SDictSchema)


def test_sdict_recursive_refinement():
    with given:
        base = schema.sdict({
            "id": schema.int,
            "user": {"age": schema.int},
        })
        narrow = schema.sdict({
            "id": schema.int.min(1),
            "user": {"age": schema.int.min(18)},
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({
            "id": schema.int.min(1),
            "user": {"age": schema.int.min(18)},
        })
        assert isinstance(res, SDictSchema)
        assert isinstance(res.props.keys["user"][0], SDictSchema)


def test_sdict_dotted_key_refinement():
    with given:
        base = schema.sdict({"user.name": schema.str})
        narrow = schema.sdict({"user.name": schema.str.len(2)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"user.name": schema.str.len(2)})
        assert isinstance(res.props.keys["user"][0], SDictSchema)


@pytest.mark.parametrize(("base", "narrow"), [
    (
        schema.sdict({"id": schema.int.min(1)}),
        schema.sdict({"id": schema.int}),
    ),
    (
        schema.sdict({"id": schema.int}),
        schema.sdict({"id": schema.int, "name": schema.str}),
    ),
    (
        schema.sdict({"id": schema.int, "name": schema.str}),
        schema.sdict({"id": schema.int}),
    ),
    (
        schema.sdict({"id": schema.int}),
        schema.sdict({"id": schema.int, ...: ...}),
    ),
])
def test_sdict_widens_or_changes_keys_error(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_sdict_optional_key_becomes_required():
    with given:
        base = schema.sdict({
            "id": schema.int,
            optional("name"): schema.str,
        })
        narrow = schema.sdict({"id": schema.int, "name": schema.str.len(1)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"id": schema.int, "name": schema.str.len(1)})


def test_sdict_required_key_becomes_optional_error():
    with given:
        base = schema.sdict({"id": schema.int, "name": schema.str})
        narrow = schema.sdict({
            "id": schema.int,
            optional("name"): schema.str,
        })

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_sdict_wildcard_refinement():
    with given:
        base = schema.sdict({"id": schema.int, ...: ...})
        narrow = schema.sdict({"id": schema.int.min(1), "name": schema.str})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"id": schema.int.min(1), "name": schema.str})


def test_sdict_wildcard_to_wildcard_refinement():
    with given:
        base = schema.sdict({"id": schema.int, ...: ...})
        narrow = schema.sdict({"id": schema.int.min(1), ...: ...})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.sdict({"id": schema.int.min(1), ...: ...})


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


def test_sdict_prepare_data_passthrough_for_non_dict():
    assert SDictSchema.__d42_prepare_data__(schema.sdict({}), "x") == "x"


def test_sdict_refine_does_not_mutate_inputs():
    base = schema.sdict({"id": schema.int, "name": schema.str})
    narrow = schema.sdict({"id": schema.int.min(1), "name": schema.str})

    res = refine(base, narrow)

    assert base == schema.sdict({"id": schema.int, "name": schema.str})
    assert narrow == schema.sdict({"id": schema.int.min(1), "name": schema.str})
    assert res == narrow
