from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import RefinementError, is_refinement, patch, refine


def test_data_refinement_is_substitution():
    with given:
        sch = schema.list(schema.int)
        expected = substitute(sch, [1, 2, 3])

    with when:
        res = refine(sch, [1, 2, 3])

    with then:
        assert res == expected
        assert is_refinement(sch, [1, 2, 3])


def test_data_refinement_supports_ellipsis():
    with given:
        sch = schema.list([schema.int, ...])

    with when:
        res = refine(sch, [1, 2, 3])

    with then:
        assert res == substitute(sch, [1, 2, 3])


@pytest.mark.parametrize(("base", "data", "expected"), [
    (
        schema.list([schema.int, schema.str]),
        [1, "x"],
        schema.list([schema.int(1), schema.str("x")]),
    ),
    (
        schema.list(schema.int),
        [1, schema.int(2)],
        schema.list([schema.int(1), schema.int(2)]),
    ),
    (
        schema.list(schema.int),
        [patch.int(2)],
        schema.list([schema.int(2)]),
    ),
    (
        schema.list,
        [patch.int(2), schema.int(3), 4],
        schema.list([schema.int(2), schema.int(3), schema.int(4)]),
    ),
    (
        schema.list([schema.int, ...]),
        [1, schema.int(2)],
        schema.list([schema.int(1), schema.int(2)]),
    ),
    (
        schema.list([..., schema.int]),
        [schema.int(2), 1],
        schema.list([schema.int(2), schema.int(1)]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        [1, "x", schema.bool(True), 4],
        schema.list([
            schema.int(1),
            schema.str("x"),
            schema.bool(True),
            schema.int(4),
        ]),
    ),
    (
        schema.list([..., schema.int, schema.str]),
        [schema.bool(True), 1, "x"],
        schema.list([
            schema.bool(True),
            schema.int(1),
            schema.str("x"),
        ]),
    ),
    (
        schema.list([schema.int, ...]),
        [1, patch.int.min(2)],
        schema.list([schema.int(1), schema.int.min(2)]),
    ),
    (
        schema.list([schema.int, ...]),
        [schema.int(0), [2, 3], {"a": 4}],
        schema.list([
            schema.int(0),
            schema.list([schema.int(2), schema.int(3)]),
            schema.dict({"a": schema.int(4)}),
        ]),
    ),
])
def test_list_data_refinement_with_schema_values(base: Any, data: Any, expected: Any):
    with given:
        pass

    with when:
        res = refine(base, data)

    with then:
        assert res == expected


def test_list_data_is_refinement_with_schema_value_in_ellipsis():
    assert is_refinement(schema.list([schema.int, ...]), [1, schema.int(2)])


def test_list_data_with_schema_and_ellipsis_is_not_substitutable():
    with raises(SubstitutionError):
        refine(schema.list([schema.int, ...]), [1, schema.int(2), ...])


@pytest.mark.parametrize(("base", "data", "error"), [
    (schema.list([schema.int, schema.str]), [1, schema.int(2)], RefinementError),
    (schema.list([schema.int]), [1, schema.int(2)], SubstitutionError),
    (schema.list([]), [schema.int(1)], SubstitutionError),
    (schema.list([schema.int, schema.str, ...]), [schema.int(1)], SubstitutionError),
    (schema.list([..., schema.int, schema.str]), [schema.int(1)], SubstitutionError),
    (schema.list([..., schema.int, ...]), [schema.str("a")], SubstitutionError),
])
def test_list_data_refinement_with_schema_values_error(base: Any, data: Any, error: Any):
    with given:
        pass

    with when, raises(error):
        refine(base, data)


def test_list_data_refinement_body_with_schema_value():
    with given:
        base = schema.list([..., schema.int, ...])

    with when:
        res = refine(base, [schema.int(2), 1])

    with then:
        assert res == schema.list([schema.int(2), schema.int(1)])


def test_list_data_refinement_body_with_schema_outside_element_zone():
    with given:
        base = schema.list([..., schema.int, ...])

    with when:
        res = refine(base, [schema.str("a"), 2])

    with then:
        assert res == schema.list([schema.str("a"), schema.int(2)])


def test_list_data_refinement_body_with_schema_values_around_zone():
    with given:
        base = schema.list([..., schema.int, schema.str, ...])

    with when:
        res = refine(base, ["x", schema.int(1), schema.str("y")])

    with then:
        assert res == schema.list([
            schema.str("x"),
            schema.int(1),
            schema.str("y"),
        ])


def test_list_data_refinement_body_with_patch_inside_zone():
    with given:
        base = schema.list([..., schema.int, ...])

    with when:
        res = refine(base, [patch.int.min(2), "x"])

    with then:
        assert res == schema.list([schema.int.min(2), schema.str("x")])


def test_list_data_can_contain_combine_schema():
    with given:
        base = schema.list(schema.int)
        narrow = [refine.combine(schema.int.min(1), schema.int.max(5))]

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([
            refine.combine(schema.int.min(1), schema.int.max(5)),
        ])
