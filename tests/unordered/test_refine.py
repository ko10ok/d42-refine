from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from district42_exp_types.unordered import UnorderedSchema, unordered_schema  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, refine


def test_unordered_equal_schema_is_noop():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, schema.unordered([schema.int, schema.str]))

    with then:
        assert res == base
        assert isinstance(res, UnorderedSchema)


def test_unordered_type_narrowing():
    with given:
        base = schema.unordered(schema.int)
        narrow = schema.unordered(schema.int.min(1))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.unordered(schema.int.min(1))


def test_unordered_wildcard_to_type():
    with given:
        base = schema.unordered
        narrow = schema.unordered(schema.int.min(1))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


def test_unordered_fixed_narrowing_with_permutation():
    with given:
        base = schema.unordered([schema.int, schema.str])
        narrow = schema.unordered([schema.str.len(2), schema.int.min(1)])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


@pytest.mark.parametrize(("base", "narrow"), [
    (
        schema.unordered([schema.int, schema.int]),
        schema.unordered([schema.int]),
    ),
    (
        schema.unordered([schema.int]),
        schema.unordered([schema.int, schema.int]),
    ),
    (
        schema.unordered([schema.int]),
        schema.unordered([schema.str]),
    ),
    (
        schema.unordered(schema.int.min(1)),
        schema.unordered(schema.int),
    ),
    (
        schema.unordered([schema.int, schema.str]),
        schema.unordered(schema.int),
    ),
])
def test_unordered_widens_or_mismatches_error(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_unordered_head_narrowing():
    with given:
        base = schema.unordered([schema.int, ...])
        narrow = schema.unordered([schema.int.min(1), ...])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


def test_unordered_tail_narrowing():
    with given:
        base = schema.unordered([..., schema.int])
        narrow = schema.unordered([..., schema.int.min(1)])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


def test_unordered_body_narrowing():
    with given:
        base = schema.unordered([..., schema.int, ...])
        narrow = schema.unordered([..., schema.int.min(1), ...])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


def test_unordered_body_base_allows_fixed_narrow_extras():
    with given:
        base = schema.unordered([..., schema.int, ...])
        narrow = schema.unordered([schema.int.min(1), schema.str])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


def test_unordered_body_base_requires_its_element():
    with given:
        base = schema.unordered([..., schema.int, ...])
        narrow = schema.unordered([schema.str])

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_unordered_lengths_narrow():
    with given:
        base = schema.unordered(schema.int).len(2, 4)
        narrow = schema.unordered(schema.int).len(3, 4)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


@pytest.mark.parametrize(("base", "narrow"), [
    (
        schema.unordered(schema.int).len(2, 4),
        schema.unordered(schema.int).len(1, 4),
    ),
    (
        schema.unordered(schema.int).len(2, 4),
        schema.unordered(schema.int).len(3, 5),
    ),
    (
        schema.unordered(schema.int).len(2),
        schema.unordered(schema.int).len(3),
    ),
])
def test_unordered_length_widening_error(base: Any, narrow: Any):
    with given:
        pass

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_unordered_match_skips_incompatible_pairs():
    base = schema.unordered([schema.int, schema.str])
    narrow = schema.unordered([schema.str.len(1), schema.int.min(1)])

    assert refine(base, narrow) == narrow


def test_unordered_backtracks_assignment():
    base = schema.unordered([
        schema.int,
        schema.any(schema.int.max(5), schema.str),
        schema.int,
    ])
    narrow = schema.unordered([schema.int.min(5), schema.int.max(1), schema.str])

    assert refine(base, narrow) == narrow


def test_unordered_empty_narrow_interval():
    with raises(RefinementError, match="range is empty"):
        refine(schema.unordered, schema.unordered.len(5, 3))


def test_unordered_zero_length_any_narrow():
    base = schema.unordered(schema.int).len(0)
    narrow = schema.unordered.len(0)

    assert refine(base, narrow) == narrow


def test_unordered_type_base_fixed_narrow():
    base = schema.unordered(schema.int)
    narrow = schema.unordered([schema.int.min(1), schema.int.min(2)])

    assert refine(base, narrow) == narrow


def test_unordered_type_base_rejects_narrow_extras():
    with raises(RefinementError, match="do not satisfy"):
        refine(schema.unordered(schema.int), schema.unordered([..., schema.int]))


def test_unordered_fixed_base_same_length_type_narrow():
    base = schema.unordered([schema.int, schema.int])
    narrow = schema.unordered(schema.int.min(1)).len(2)

    assert refine(base, narrow) == narrow


def test_unordered_head_base_tail_narrow_extras_error():
    with raises(RefinementError, match="extra elements"):
        refine(schema.unordered([..., schema.int]), schema.unordered([schema.int, ...]))


def test_unordered_any_element_type_accepts_fixed_narrow():
    base = schema.unordered(schema.any)
    narrow = schema.unordered([schema.int.min(1), schema.str])

    assert refine(base, narrow) == narrow


def test_unordered_any_element_type_accepts_head_narrow():
    base = schema.unordered(schema.any)
    narrow = schema.unordered([schema.int.min(1), ...])

    assert refine(base, narrow) == narrow


def test_unordered_any_element_type_accepts_any_length_narrow():
    base = schema.unordered(schema.any)
    narrow = schema.unordered.len(1)

    assert refine(base, narrow) == narrow


def test_unordered_any_element_type_keeps_length_limit():
    base = schema.unordered(schema.any).len(2)
    narrow = schema.unordered([schema.int.min(1), schema.str])

    assert refine(base, narrow) == narrow


def test_unordered_any_element_type_rejects_shorter_narrow():
    base = schema.unordered(schema.any).len(2)
    narrow = schema.unordered([schema.int])

    with raises(RefinementError, match="shorter"):
        refine(base, narrow)


def test_unordered_any_narrow_with_elements_error():
    base = schema.unordered([schema.int])

    with raises(RefinementError, match="arbitrary elements"):
        refine(base, schema.unordered.len(1))


def test_unordered_tail_base_allows_longer_fixed_narrow():
    base = schema.unordered([..., schema.int])
    narrow = schema.unordered([schema.int, schema.int])

    assert refine(base, narrow) == narrow


def test_unordered_head_base_allows_longer_head_narrow():
    base = schema.unordered([schema.int, ...])
    narrow = schema.unordered([schema.int, schema.int, ...])

    assert refine(base, narrow) == narrow


def test_unordered_tail_base_allows_longer_tail_narrow():
    base = schema.unordered([..., schema.int])
    narrow = schema.unordered([..., schema.int, schema.int])

    assert refine(base, narrow) == narrow


def test_unordered_head_base_rejects_non_uniform_longer_zone():
    base = schema.unordered([schema.int, ...])
    narrow = schema.unordered([schema.int, schema.str, ...])

    with raises(RefinementError, match="extra elements"):
        refine(base, narrow)


def test_unordered_tail_base_allows_fixed_narrow_with_unconstrained_prefix():
    base = schema.unordered([..., schema.int])
    narrow = schema.unordered([schema.str, schema.int, schema.int])

    assert refine(base, narrow) == narrow


def test_unordered_head_base_allows_fixed_narrow_with_unconstrained_suffix():
    base = schema.unordered([schema.int, ...])
    narrow = schema.unordered([schema.int, schema.int, schema.str])

    assert refine(base, narrow) == narrow


def test_unordered_tail_base_refines_fixed_narrow_zone():
    base = schema.unordered([..., schema.int])
    narrow = schema.unordered([schema.str, schema.int.min(1)])

    assert refine(base, narrow) == narrow


def test_unordered_tail_base_rejects_fixed_narrow_with_invalid_suffix():
    base = schema.unordered([..., schema.int])
    narrow = schema.unordered([schema.int, schema.str])

    with raises(RefinementError, match="does not contain"):
        refine(base, narrow)


def test_unordered_fixed_base_rejects_narrow_with_arbitrary_extras():
    base = schema.unordered([schema.int, schema.int, schema.int])
    narrow = schema.unordered([schema.int, ...]).len(3)

    with raises(RefinementError, match="not allowed"):
        refine(base, narrow)


def test_unordered_head_base_rejects_body_narrow():
    base = schema.unordered([schema.int, ...])
    narrow = schema.unordered([..., schema.int, ...])

    with raises(RefinementError, match="extra elements"):
        refine(base, narrow)


def test_unordered_head_base_rejects_incompatible_fixed_narrow():
    base = schema.unordered([schema.int, ...])

    with raises(RefinementError, match="does not contain"):
        refine(base, schema.unordered([schema.str]))


def test_unordered_tail_base_rejects_incompatible_fixed_narrow():
    base = schema.unordered([..., schema.int])

    with raises(RefinementError, match="does not contain"):
        refine(base, schema.unordered([schema.str]))


def test_unordered_refine_does_not_mutate_inputs():
    base = schema.unordered([schema.int, schema.str])
    narrow = schema.unordered([schema.int.min(1), schema.str.len(2)])

    res = refine(base, narrow)

    assert base == schema.unordered([schema.int, schema.str])
    assert narrow == schema.unordered([schema.int.min(1), schema.str.len(2)])
    assert res == narrow
