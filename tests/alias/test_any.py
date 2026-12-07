from baby_steps import given, then, when
from d42 import schema

from d42_refine import refine


def test_any_branch_splitting_with_alias_base():
    with given:
        user_id = schema.alias("UserId", schema.int.min(0))
        narrow = schema.any(schema.int(1), schema.int(2))

    with when:
        res = refine(user_id, narrow)

    with then:
        assert res == schema.any(
            schema.alias("UserId", schema.int(1)),
            schema.alias("UserId", schema.int(2)),
        )


def test_any_branch_splitting_with_alias_branches():
    with given:
        narrow = schema.any(
            schema.alias("First", schema.int(1)),
            schema.alias("Second", schema.int(2)),
        )

    with when:
        res = refine(schema.int.min(0), narrow)

    with then:
        assert res == schema.any(schema.int(1), schema.int(2))
