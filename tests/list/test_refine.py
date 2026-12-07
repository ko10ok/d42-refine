from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_list_exact_elements_refinement():
    with given:
        base = schema.list([schema.int, schema.str])
        narrow = schema.list([schema.int.min(1), schema.str.len(2)])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.int.min(1), schema.str.len(2)])


def test_list_different_length_error():
    with given:
        base = schema.list([schema.int, schema.str])

    with when, raises(RefinementError):
        refine(base, schema.list([schema.int]))


def test_list_type_refinement():
    with given:
        base = schema.list(schema.int)
        narrow = schema.list(schema.int.min(1))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list(schema.int.min(1))


def test_list_type_with_elements_refinement():
    with given:
        base = schema.list(schema.int)
        narrow = schema.list([schema.int.min(1), schema.int.min(2)])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.int.min(1), schema.int.min(2)])


def test_list_concrete_with_type_refinement():
    with given:
        base = schema.list([schema.int, schema.int])
        narrow = schema.list(schema.int.min(1)).len(2)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list(schema.int.min(1)).len(2)


def test_list_head_refinement():
    with given:
        base = schema.list([schema.int, schema.str, ...])
        narrow = schema.list([schema.int.min(1), schema.str.len(2), schema.bool, ...])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([
            schema.int.min(1),
            schema.str.len(2),
            schema.bool,
            ...,
        ])


def test_list_head_to_fixed_refinement():
    with given:
        base = schema.list([schema.int, schema.str, ...])

    with when:
        res = refine(base, schema.list([schema.int.min(1), schema.str.len(2)]))

    with then:
        assert res == schema.list([schema.int.min(1), schema.str.len(2)])


def test_list_tail_refinement():
    with given:
        base = schema.list([..., schema.int, schema.str])
        narrow = schema.list([..., schema.int.min(1), schema.str.len(2)])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([..., schema.int.min(1), schema.str.len(2)])


def test_list_body_refinement():
    with given:
        base = schema.list([..., schema.int, schema.str, ...])
        narrow = schema.list([..., schema.int.min(1), schema.str.len(2), ...])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([..., schema.int.min(1), schema.str.len(2), ...])


def test_list_body_to_fixed_refinement():
    with given:
        base = schema.list([..., schema.int, schema.str, ...])

    with when:
        res = refine(base, schema.list([schema.bool, schema.int.min(1), schema.str.len(2)]))

    with then:
        assert res == schema.list([schema.bool, schema.int.min(1), schema.str.len(2)])


def test_list_length_refinement():
    with given:
        base = schema.list.len(1, 5)
        narrow = schema.list.len(2, 3)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list.len(2, 3)


@pytest.mark.parametrize("narrow", [
    schema.list,
    schema.list.len(0, 10),
    schema.list.len(2, ...),
])
def test_list_wider_lengths_error(narrow: Any):
    with given:
        base = schema.list.len(1, 5)

    with when, raises(RefinementError):
        refine(base, narrow)


def test_list_unique_refinement():
    with given:
        base = schema.list(schema.int)
        narrow = schema.list(schema.int).unique()

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list(schema.int).unique()


def test_list_unique_wider_error():
    with given:
        base = schema.list(schema.int).unique()

    with when, raises(RefinementError):
        refine(base, schema.list(schema.int))


def test_list_any_refinement():
    with given:
        base = schema.list
        narrow = schema.list([schema.int.min(1), ...])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.int.min(1), ...])


def test_empty_list_is_subset_of_typed_list():
    with given:
        base = schema.list(schema.int)

    with when:
        res = refine(base, schema.list.len(0))

    with then:
        assert res == schema.list.len(0)


def test_list_uniform_ellipsis_not_subset_error():
    with given:
        base = schema.list([schema.int, ...])

    with when, raises(RefinementError):
        refine(base, schema.list([...]))


def test_list_fixed_type_not_enough_length_error():
    with given:
        base = schema.list([schema.int, schema.int])

    with when, raises(RefinementError):
        refine(base, schema.list(schema.int))
