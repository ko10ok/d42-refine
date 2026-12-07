from typing import Any, Callable

import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine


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


def test_list_head_refinement_with_extra_required_elements():
    base = schema.list([schema.int, ...])
    narrow = schema.list([schema.int.min(1), schema.int, ...])

    assert refine(base, narrow) == narrow


def test_list_tail_refinement_with_extra_required_elements():
    base = schema.list([..., schema.int])
    narrow = schema.list([..., schema.int.min(1), schema.int])

    assert refine(base, narrow) == narrow


def test_list_body_refinement_with_extra_required_elements():
    base = schema.list([..., schema.int, ...])
    narrow = schema.list([..., schema.int.min(1), schema.int, ...])

    assert refine(base, narrow) == narrow


def test_list_head_base_allows_longer_fixed_narrow():
    base = schema.list([schema.int, ...])
    narrow = schema.list([schema.int, schema.int])

    assert refine(base, narrow) == narrow


def test_list_head_base_allows_fixed_narrow_with_unconstrained_suffix():
    base = schema.list([schema.int, ...])
    narrow = schema.list([schema.int, schema.str])

    assert refine(base, narrow) == narrow


def test_list_tail_base_allows_longer_fixed_narrow():
    base = schema.list([..., schema.int])
    narrow = schema.list([schema.int, schema.int])

    assert refine(base, narrow) == narrow


def test_list_tail_base_allows_fixed_narrow_with_unconstrained_prefix():
    base = schema.list([..., schema.int])
    narrow = schema.list([schema.str, schema.int, schema.int])

    assert refine(base, narrow) == narrow


def test_list_tail_base_rejects_fixed_narrow_with_invalid_suffix():
    base = schema.list([..., schema.int])
    narrow = schema.list([schema.int, schema.str])

    with raises(RefinementError):
        refine(base, narrow)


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


@pytest.mark.parametrize(("base_name", "base"), [
    ("any", lambda: schema.list),
    ("type", lambda: schema.list(schema.int)),
    ("fixed", lambda: schema.list([schema.int])),
    ("fixed2", lambda: schema.list([schema.int, schema.int])),
    ("head", lambda: schema.list([schema.int, ...])),
    ("tail", lambda: schema.list([..., schema.int])),
    ("body", lambda: schema.list([..., schema.int, ...])),
    ("empty", lambda: schema.list([])),
    ("len0", lambda: schema.list.len(0)),
])
@pytest.mark.parametrize(("narrow_name", "narrow"), [
    ("any", lambda: schema.list),
    ("type", lambda: schema.list(schema.int)),
    ("fixed", lambda: schema.list([schema.int])),
    ("fixed2", lambda: schema.list([schema.int, schema.int])),
    ("head", lambda: schema.list([schema.int, ...])),
    ("tail", lambda: schema.list([..., schema.int])),
    ("body", lambda: schema.list([..., schema.int, ...])),
    ("empty", lambda: schema.list([])),
    ("len0", lambda: schema.list.len(0)),
])
def test_list_shape_refinement_matrix(base_name: str, base: Callable[[], Any],
                                      narrow_name: str, narrow: Callable[[], Any]):
    with given:
        base_schema = base()
        narrow_schema = narrow()

    with when:
        try:
            res = refine(base_schema, narrow_schema)
        except (RefinementError, SubstitutionError):
            assert not is_refinement(base_schema, narrow_schema)
            return

    with then:
        assert is_refinement(base_schema, narrow_schema)
        assert is_refinement(base_schema, res)
        assert is_refinement(res, narrow_schema)


def test_list_any_element_base_accepts_head_narrow():
    with given:
        base = schema.list(schema.any)
        narrow = schema.list([schema.int, ...])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.int, ...])


@pytest.mark.parametrize(("base", "narrow"), [
    (schema.list([schema.int, schema.int, ...]), schema.list([schema.int, ...]).len(2)),
    (schema.list([..., schema.int, schema.int]), schema.list([..., schema.int]).len(2)),
    (schema.list([..., schema.int, schema.int, ...]), schema.list([..., schema.int, ...]).len(2)),
])
def test_list_ellipsis_narrow_requires_enough_elements(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError, match="base requires at least"):
        refine(base, narrow)


@pytest.mark.parametrize(("base", "narrow"), [
    (schema.list([schema.int]), schema.list([schema.int.min(1), ...]).len(1)),
    (schema.list([schema.int]), schema.list([..., schema.int.min(1)]).len(1)),
    (schema.list([schema.int]), schema.list([..., schema.int.min(1), ...]).len(1)),
])
def test_list_ellipsis_narrow_fixed_length_subset(base: Any, narrow: Any):
    with given:
        pass

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.int.min(1)]).len(1)


@pytest.mark.parametrize(("base", "narrow"), [
    (schema.list([schema.int, schema.int]), schema.list([schema.int, ...]).len(2)),
    (schema.list([schema.int, schema.int]), schema.list([..., schema.int]).len(2)),
    (schema.list([schema.int, schema.int]), schema.list([..., schema.int, ...]).len(2)),
])
def test_list_ellipsis_narrow_fixed_base_wrong_length_error(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError, match="unless its length is fixed"):
        refine(base, narrow)


@pytest.mark.parametrize(("base", "narrow"), [
    (schema.list([..., schema.int, ...]), schema.list([schema.str])),
    (schema.list([..., schema.int, ...]), schema.list([schema.str, ...])),
    (schema.list([..., schema.int, ...]), schema.list([..., schema.str])),
    (schema.list([..., schema.int, ...]), schema.list([..., schema.str, ...])),
])
def test_list_body_narrow_without_base_sequence_error(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError, match="does not contain the base element sequence"):
        refine(base, narrow)


def test_list_refine_does_not_mutate_inputs():
    base = schema.list([schema.int, schema.str])
    narrow = schema.list([schema.int.min(1), schema.str.len(2)])

    res = refine(base, narrow)

    assert base == schema.list([schema.int, schema.str])
    assert narrow == schema.list([schema.int.min(1), schema.str.len(2)])

    assert res == schema.list([schema.int.min(1), schema.str.len(2)])
