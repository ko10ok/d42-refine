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
])
def test_list_data_refinement_with_schema_values(base: Any, data: Any, expected: Any):
    with given:
        pass

    with when:
        res = refine(base, data)

    with then:
        assert res == expected


@pytest.mark.parametrize(("base", "data", "error"), [
    (schema.list([schema.int, schema.str]), [1, schema.int(2)], RefinementError),
    (schema.list([schema.int]), [1, schema.int(2)], SubstitutionError),
    (schema.list([]), [schema.int(1)], SubstitutionError),
    (schema.list([schema.int, ...]), [1, schema.int(2)], SubstitutionError),
    (schema.list([..., schema.int]), [schema.int(2), 1], SubstitutionError),
])
def test_list_data_refinement_with_schema_values_error(base: Any, data: Any, error: Any):
    with given:
        pass

    with when, raises(error):
        refine(base, data)


@pytest.mark.xfail(
    strict=True,
    raises=AttributeError,
    reason="d42 substitution does not support schemas inside a body-shaped list",
)
def test_list_data_refinement_body_with_schema_value():
    with given:
        base = schema.list([..., schema.int, ...])

    with when:
        res = refine(base, [schema.int(2), 1])

    with then:
        assert res == schema.list([schema.int(2), schema.int(1)])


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
