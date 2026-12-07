from baby_steps import given, then, when
from d42 import optional, schema
from d42.substitution import substitute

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
