from baby_steps import given, then, when
from d42 import optional, schema
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import is_refinement, refine


def test_data_refinement_is_substitution():
    with given:
        sch = schema.dict({"id": schema.int})
        expected = substitute(sch, {"id": 1})

    with when:
        res = refine(sch, {"id": 1})

    with then:
        assert res == expected
        assert is_refinement(sch, {"id": 1})


def test_data_refinement_supports_partial_dict():
    with given:
        sch = schema.dict({
            "id": schema.int,
            "name": schema.str,
        })

    with when:
        res = refine(sch, {"id": 1})

    with then:
        assert res == substitute(sch, {"id": 1})
        assert res["name"] == schema.str


def test_data_refinement_supports_optional_absent():
    with given:
        sch = schema.dict({
            "id": schema.int,
            optional("deleted_at"): schema.str,
        })

    with when:
        res = refine(sch, {
            "id": 1,
            "deleted_at": optional.absent,
        })

    with then:
        assert res == substitute(sch, {
            "id": 1,
            "deleted_at": optional.absent,
        })


def test_data_refinement_on_any_dict_creates_wildcard():
    with given:
        base = schema.dict

    with when:
        res = refine(base, {"a": 1})

    with then:
        assert res == schema.dict({...: ..., "a": schema.int(1)})


def test_data_refinement_unknown_key_with_wildcard_keeps_schema_value():
    with given:
        base = schema.dict({...: ...})

    with when:
        res = refine(base, {"a": schema.int.min(1)})

    with then:
        assert res == schema.dict({...: ..., "a": schema.int.min(1)})


def test_data_refinement_unknown_key_without_wildcard_error():
    with given:
        base = schema.dict({"a": schema.int})

    with when, raises(SubstitutionError):
        refine(base, {"b": 1})


def test_data_refinement_ellipsis_key_falls_back_to_substitution():
    with given:
        base = schema.dict({"a": schema.int})

    with when, raises(SubstitutionError):
        refine(base, {...: 1})


def test_data_refinement_absent_value_for_required_key_error():
    with given:
        base = schema.dict({"a": schema.int})

    with when, raises(SubstitutionError):
        refine(base, {"a": optional.absent})


def test_data_refinement_present_marker_keeps_key():
    with given:
        base = schema.dict({"a": schema.int})

    with when:
        res = refine(base, {"a": optional.present})

    with then:
        assert res == schema.dict({"a": schema.int})


def test_data_refinement_ellipsis_value_keeps_key():
    with given:
        base = schema.dict({"a": schema.int})

    with when:
        res = refine(base, {"a": ...})

    with then:
        assert res == schema.dict({"a": schema.int})
