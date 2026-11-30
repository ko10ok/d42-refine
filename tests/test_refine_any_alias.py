from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine


def test_any_refinement():
    with given:
        base = schema.any
        narrow = schema.int.min(1)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.int.min(1)


def test_any_union_refinement():
    with given:
        base = schema.any(schema.int, schema.str)
        narrow = schema.int.min(1)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.int.min(1)


def test_any_union_no_match_error():
    with given:
        base = schema.any(schema.int, schema.str)

    with when, raises(RefinementError):
        refine(base, schema.none)


def test_any_narrow_union_refinement():
    with given:
        base = schema.any(schema.int, schema.str, schema.list)
        narrow = schema.any(schema.int.min(1), schema.str.len(1))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.any(schema.int.min(1), schema.str.len(1))


def test_any_narrow_union_wider_error():
    with given:
        base = schema.int

    with when, raises(RefinementError):
        refine(base, schema.any(schema.int, schema.str))


def test_any_value_schema_narrow_error():
    with given:
        base = schema.int

    with when, raises(RefinementError):
        refine(base, schema.any)


def test_type_alias_refinement():
    with given:
        user_id = schema.alias("UserId", schema.int.min(1))
        base = schema.dict({"id": user_id})
        narrow = schema.dict({"id": schema.int.min(10)})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "id": schema.alias("UserId", schema.int.min(10)),
        })
        assert is_refinement(base, narrow)
