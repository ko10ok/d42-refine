from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import optional, schema
from district42_exp_types.sdict import SDictSchema, rollout, schema_sdict  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, refine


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


def test_sdict_refine_does_not_mutate_inputs():
    base = schema.sdict({"id": schema.int, "name": schema.str})
    narrow = schema.sdict({"id": schema.int.min(1), "name": schema.str})

    res = refine(base, narrow)

    assert base == schema.sdict({"id": schema.int, "name": schema.str})
    assert narrow == schema.sdict({"id": schema.int.min(1), "name": schema.str})
    assert res == narrow
