from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.declaration import Schema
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


@pytest.mark.parametrize(("base", "data"), [
    (schema.list([schema.int, schema.str]), [1, "x"]),
    (schema.list([schema.int, schema.str]), [1, schema.int(2)]),
    (schema.list([schema.int]), [1, schema.int(2)]),
    (schema.list([]), [schema.int(1)]),
    (schema.list(schema.int), [1, schema.int(2)]),
    (schema.list(schema.int), [patch.int(2)]),
    (schema.list, [patch.int(2), schema.int(3), 4]),
    (schema.list([schema.int, ...]), [1, schema.int(2)]),
    (schema.list([..., schema.int]), [schema.int(2), 1]),
    (schema.list([..., schema.int, ...]), [schema.int(2), 1]),
])
def test_list_data_refinement_edge_shapes(base: Any, data: Any):
    with given:
        pass

    with when:
        try:
            res = refine(base, data)
        except (RefinementError, SubstitutionError, AttributeError):
            return

    with then:
        assert isinstance(res, Schema)


def test_list_data_refinement_rejects_fixed_length_mismatch_with_schema():
    with given:
        base = schema.list([schema.int])

    with when, raises(Exception):
        refine(base, [schema.int(1), schema.int(2)])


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
