from baby_steps import given, then, when
from d42 import schema, validate
from pytest import raises

from d42_refine import (
    RefinementError,
    disable_schema_substitution,
    enable_schema_substitution,
    refine,
)


def test_any_single_branch_is_collapsed():
    with given:
        narrow = schema.any(schema.str("3"))

    with when:
        res = refine(schema.str, narrow)

    with then:
        assert res == schema.str("3")


def test_any_branches_are_split_and_validated():
    with given:
        res = refine(
            schema.str.len(1, 5),
            schema.any(schema.str("3"), schema.str("4")),
        )

    with when:
        valid_3 = validate(res, "3")
        valid_4 = validate(res, "4")
        invalid_5 = validate(res, "5")

    with then:
        assert not valid_3.has_errors()
        assert not valid_4.has_errors()
        assert invalid_5.has_errors()


def test_any_branch_incompatible_with_base_error():
    with given:
        narrow = schema.any(schema.int(1), schema.str("x"))

    with when, raises(RefinementError):
        refine(schema.int.min(0), narrow)


def test_any_branch_splitting_with_operator():
    with given:
        base = schema.str
        narrow = schema.any(schema.str("3"), schema.str("4"))

    with when:
        enable_schema_substitution()
        try:
            res = base % narrow
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.any(schema.str("3"), schema.str("4"))


def test_any_union_branches_are_split():
    base = schema.any(schema.int, schema.str)
    narrow = schema.any(schema.int(1), schema.str("x"))

    assert refine(base, narrow) == narrow
