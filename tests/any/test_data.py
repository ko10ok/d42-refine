from baby_steps import given, then, when
from d42 import schema, validate

from d42_refine import is_refinement, refine


def test_any_data_refinement_collapses_single_branch():
    with given:
        any_schema = schema.any(schema.int, schema.str)

    with when:
        res = refine(any_schema, 1)

    with then:
        assert res == schema.int(1)
        assert is_refinement(any_schema, 1)
        assert not validate(res, 1).has_errors()
        assert validate(res, "x").has_errors()


def test_any_value_schema_data_is_reduced():
    res = refine(schema.any, 5)

    assert res == schema.int(5)


def test_any_value_schema_data_dict_is_reduced():
    res = refine(schema.any, {"a": 1})

    assert res == schema.dict({"a": schema.int(1)})
