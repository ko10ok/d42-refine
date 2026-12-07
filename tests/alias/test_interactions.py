from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_alias_refine_does_not_mix_with_str():
    with raises(RefinementError):
        refine(schema.alias("UserId", schema.int.min(1)), schema.str)
    with raises(RefinementError):
        refine(schema.str, schema.alias("UserId", schema.int.min(1)))


def test_alias_refines_with_wrapped_type():
    current = schema.alias("UserId", schema.int.min(1))

    assert refine(current, schema.int(10)) == schema.alias("UserId", schema.int(10))


def test_alias_refines_with_any_branches():
    current = schema.alias("UserId", schema.int.min(0))
    narrow = schema.any(schema.int(1), schema.int(2))

    assert refine(current, narrow) == schema.any(
        schema.alias("UserId", schema.int(1)),
        schema.alias("UserId", schema.int(2)),
    )
