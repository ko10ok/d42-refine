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
