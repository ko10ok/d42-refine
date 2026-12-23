from baby_steps import given, then, when
from d42 import optional, schema
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import RefinementError, refine


def test_dict_refinement():
    with given:
        base = schema.dict({
            "id": schema.int,
            "name": schema.str,
        })
        narrow = schema.dict({
            "id": schema.int.min(1),
            "name": schema.str.len(1, 10),
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "id": schema.int.min(1),
            "name": schema.str.len(1, 10),
        })


def test_dict_nested_refinement():
    with given:
        base = schema.dict({
            "user": schema.dict({
                "id": schema.int,
                "tags": schema.list(schema.str),
            }),
        })
        narrow = schema.dict({
            "user": schema.dict({
                "id": schema.int.min(1),
                "tags": schema.list(schema.str.len(1)),
            }),
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "user": schema.dict({
                "id": schema.int.min(1),
                "tags": schema.list(schema.str.len(1)),
            }),
        })


def test_dict_optional_key_becomes_required():
    with given:
        base = schema.dict({
            "id": schema.int,
            optional("name"): schema.str,
        })
        narrow = schema.dict({
            "id": schema.int,
            "name": schema.str.len(1),
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "id": schema.int,
            "name": schema.str.len(1),
        })


def test_dict_optional_key_omitted_becomes_absent():
    with given:
        base = schema.dict({
            "id": schema.int,
            optional("name"): schema.str,
        })

    with when:
        res = refine(base, schema.dict({"id": schema.int.min(1)}))

    with then:
        assert res["id"] == schema.int.min(1)
        assert res.props.keys["name"] == (schema.str, optional.absent)


def test_dict_required_key_becomes_optional_error():
    with given:
        base = schema.dict({
            "id": schema.int,
            "name": schema.str,
        })

    with when, raises(RefinementError):
        refine(base, schema.dict({
            "id": schema.int,
            optional("name"): schema.str,
        }))


def test_dict_missing_base_key_error():
    with given:
        base = schema.dict({
            "id": schema.int,
            "name": schema.str,
        })

    with when, raises(RefinementError):
        refine(base, schema.dict({"id": schema.int}))


def test_dict_unknown_key_error():
    with given:
        base = schema.dict({"id": schema.int})

    with when, raises(RefinementError):
        refine(base, schema.dict({
            "id": schema.int,
            "name": schema.str,
        }))


def test_dict_wildcard_refinement():
    with given:
        base = schema.dict({
            "id": schema.int,
            ...: ...,
        })
        narrow = schema.dict({
            "id": schema.int.min(1),
            "name": schema.str,
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "id": schema.int.min(1),
            "name": schema.str,
        })


def test_dict_wildcard_to_wildcard_refinement():
    with given:
        base = schema.dict({
            "id": schema.int,
            ...: ...,
        })
        narrow = schema.dict({
            "id": schema.int.min(1),
            ...: ...,
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "id": schema.int.min(1),
            ...: ...,
        })


def test_dict_no_wildcard_to_wildcard_error():
    with given:
        base = schema.dict({"id": schema.int})

    with when, raises(RefinementError):
        refine(base, schema.dict({...: ...}))


def test_dict_any_refinement():
    with given:
        base = schema.dict
        narrow = schema.dict({
            "id": schema.int.min(1),
            optional("name"): schema.str,
        })

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "id": schema.int.min(1),
            optional("name"): schema.str,
        })


def test_dict_absent_key_refinement():
    with given:
        base = schema.dict({
            "id": schema.int,
            optional("deleted_at"): schema.str,
        })

    with when:
        res = refine(base, {
            "id": 1,
            "deleted_at": optional.absent,
        })

    with then:
        assert res == substitute(base, {
            "id": 1,
            "deleted_at": optional.absent,
        })


def test_dict_absent_key_for_required_key_error():
    with given:
        base = schema.dict({"id": schema.int})

    with when, raises(SubstitutionError):
        refine(base, {
            "id": 1,
            "deleted_at": optional.absent,
        })


def test_dict_absent_key_cannot_become_present():
    with given:
        base = refine(
            schema.dict({optional("a"): schema.int}),
            refine.dict({"a": refine.absent}),
        )

    with when, raises(RefinementError, match="forbidden"):
        refine(base, schema.dict({"a": schema.int}))


def test_dict_required_key_cannot_become_absent():
    with given:
        base = schema.dict({"a": schema.int})
        narrow = refine(
            schema.dict({optional("a"): schema.int}),
            refine.dict({"a": refine.absent}),
        )

    with when, raises(RefinementError, match="required"):
        refine(base, narrow)


def test_dict_wildcard_base_refined_with_empty_dict():
    with given:
        base = schema.dict({...: ...})

    with when:
        res = refine(base, schema.dict)

    with then:
        assert res == schema.dict


def test_dict_any_base_refined_with_any_dict():
    with given:
        base = schema.dict

    with when:
        res = refine(base, schema.dict)

    with then:
        assert res == schema.dict


def test_dict_any_base_keeps_concrete_narrow_keys():
    with given:
        base = schema.dict
        narrow = schema.dict({**refine.as_is, "a": schema.int})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({"a": schema.int})


def test_dict_any_base_with_only_as_is_stays_any():
    with given:
        base = schema.dict
        narrow = schema.dict({**refine.as_is})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict


def test_dict_absent_key_with_wildcard_base_rejects_wildcard_narrow():
    with given:
        base = refine(
            schema.dict({...: ..., optional("a"): schema.int}),
            refine.dict({"a": refine.absent}),
        )

    with when, raises(RefinementError, match="forbidden"):
        refine(base, schema.dict({...: ...}))


def test_dict_absent_key_is_kept_without_wildcard_narrow():
    with given:
        base = refine(
            schema.dict({...: ..., optional("a"): schema.int}),
            refine.dict({"a": refine.absent}),
        )

    with when:
        res = refine(base, schema.dict({}))

    with then:
        assert "optional('a'): optional.absent" in repr(res)


def test_dict_unknown_as_is_key_error():
    with given:
        base = schema.dict({"a": schema.int})
        narrow = schema.dict({"a": schema.int, "b": refine.as_is})

    with when, raises(RefinementError, match="unknown"):
        refine(base, narrow)


def test_dict_absent_key_refined_with_absent_key_stays_absent():
    with given:
        absent = refine(
            schema.dict({optional("a"): schema.int}),
            refine.dict({"a": refine.absent}),
        )

    with when:
        res = refine(absent, absent)

    with then:
        assert res == absent


def test_dict_concrete_keys_cannot_be_refined_with_empty_dict():
    with given:
        base = schema.dict({"a": schema.int})

    with when, raises(RefinementError, match="arbitrary keys"):
        refine(base, schema.dict)


def test_dict_required_flag_from_present_marker_is_kept():
    from d42.declaration.types import DictProps, DictSchema

    with given:
        current = DictSchema(DictProps().update(keys={"a": (schema.int, optional.present)}))

    with when:
        res = refine(current, current)

    with then:
        assert res == schema.dict({"a": schema.int})


def test_dict_refine_does_not_mutate_inputs():
    base = schema.dict
    narrow = schema.dict({"a": schema.int})

    res = refine(base, narrow)

    assert base == schema.dict
    assert narrow == schema.dict({"a": schema.int})

    assert res == schema.dict({"a": schema.int})
