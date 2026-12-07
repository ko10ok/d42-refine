from baby_steps import given, then, when
from d42 import schema

from d42_refine import is_refinement, refine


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
