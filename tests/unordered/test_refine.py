from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.substitution.errors import SubstitutionError
from district42_exp_types.unordered import UnorderedSchema, unordered_schema  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, patch, refine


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


def test_unordered_nested_in_dict():
    with given:
        base = schema.dict({"value": schema.unordered([schema.int, schema.str])})
        narrow = schema.dict({"value": schema.unordered([schema.int.min(1), schema.str])})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "value": schema.unordered([schema.int.min(1), schema.str]),
        })


def test_unordered_nested_in_list():
    with given:
        base = schema.list(schema.unordered([schema.int]))
        narrow = schema.list(schema.unordered([schema.int.min(1)]))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list(schema.unordered([schema.int.min(1)]))


def test_unordered_as_narrow_for_plain_list_error():
    with given:
        base = schema.list([schema.int])
        narrow = schema.unordered([schema.int])

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_plain_list_as_narrow_for_unordered_error():
    with given:
        base = schema.unordered([schema.int])
        narrow = schema.list([schema.int])

    with when, raises(RefinementError):
        refine(base, narrow)

    with then:
        pass


def test_unordered_patch_narrows_element():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, patch.unordered([patch.int.min(1), patch.as_is]))

    with then:
        assert res == schema.unordered([schema.int.min(1), schema.str])


def test_unordered_patch_swaps_elements():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, patch.unordered([patch.str.len(2), patch.as_is]))

    with then:
        assert res == schema.unordered([schema.int, schema.str.len(2)])


def test_unordered_patch_preserves_unaffected_elements():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, patch.unordered([patch.int.min(1)]))

    with then:
        assert res == schema.unordered([schema.int.min(1), schema.str])


def test_unordered_patch_body_keeps_shape():
    with given:
        base = schema.unordered([..., schema.int, ...])

    with when:
        res = refine(base, patch.unordered([..., patch.int.min(1), ...]))

    with then:
        assert res == schema.unordered([..., schema.int.min(1), ...])


def test_unordered_patch_body_allows_extra_element():
    with given:
        base = schema.unordered([..., schema.int, ...])

    with when:
        res = refine(base, patch.unordered([..., patch.int.min(1), schema.str, ...]))

    with then:
        assert res == schema.unordered([..., schema.int.min(1), schema.str, ...])


def test_unordered_patch_fixed_rejects_extra_element():
    with given:
        base = schema.unordered([schema.int])

    with when, raises(RefinementError):
        refine(base, patch.unordered([patch.int.min(1), schema.str]))

    with then:
        pass


def test_unordered_patch_absent_element_error():
    with given:
        base = schema.unordered([schema.int])

    with when, raises(RefinementError):
        refine(base, patch.unordered([patch.absent]))

    with then:
        pass


def test_unordered_patch_length_narrowing():
    with given:
        base = schema.unordered(schema.int).len(2, 4)

    with when:
        res = refine(base, patch.unordered.len(3))

    with then:
        assert res == schema.unordered(schema.int).len(3)


def test_unordered_patch_length_widening_error():
    with given:
        base = schema.unordered(schema.int).len(2, 4)

    with when, raises(RefinementError):
        refine(base, patch.unordered.len(1))

    with then:
        pass


def test_unordered_typed_data_substitution():
    with given:
        base = schema.unordered(schema.int)

    with when:
        res = refine(base, [1, 2])

    with then:
        assert res == schema.unordered([schema.int(1), schema.int(2)])


def test_unordered_data_substitution_error():
    with given:
        base = schema.unordered(schema.int)

    with when, raises(SubstitutionError):
        refine(base, ["not-an-int"])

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


def test_unordered_patch_rejects_non_unordered_patch():
    with raises(RefinementError, match="can not be patched with IntSchema"):
        refine(schema.unordered([schema.int]), patch.int.min(1))


def test_unordered_patch_type_from_type_base():
    base = schema.unordered(schema.int)

    assert refine(base, patch.unordered(schema.int.min(1))) == schema.unordered(
        schema.int.min(1)
    )


def test_unordered_patch_type_from_any_base():
    base = schema.unordered.len(0)

    assert refine(base, patch.unordered(schema.int)) == schema.unordered(
        schema.int
    ).len(0)


def test_unordered_patch_rejects_ellipsis_on_fixed_base():
    with raises(RefinementError, match="can not add"):
        refine(schema.unordered([schema.int]), patch.unordered([..., schema.int]))


def test_unordered_patch_type_base_concrete_elements():
    base = schema.unordered(schema.int)

    assert refine(base, patch.unordered([
        schema.int.min(1),
        schema.int.min(2),
    ])) == schema.unordered([schema.int.min(1), schema.int.min(2)])


def test_unordered_patch_any_base_concrete_elements():
    assert refine(schema.unordered, patch.unordered([
        schema.int,
        schema.str,
    ])) == schema.unordered([schema.int, schema.str])


def test_unordered_patch_any_base_rejects_as_is():
    with raises(RefinementError, match="can not reuse"):
        refine(schema.unordered, patch.unordered([patch.as_is]))


def test_unordered_patch_head_shape():
    base = schema.unordered([..., schema.int])
    narrow = patch.unordered([..., schema.int.min(1)])

    assert refine(base, narrow) == schema.unordered([..., schema.int.min(1)])


def test_unordered_patch_tail_shape():
    base = schema.unordered([schema.int, ...])
    narrow = patch.unordered([schema.int.min(1), ...])

    assert refine(base, narrow) == schema.unordered([schema.int.min(1), ...])


def test_unordered_patch_fixed_base_rejects_extra_as_is():
    with raises(RefinementError, match="can not reuse"):
        refine(schema.unordered([schema.int]), patch.unordered([patch.as_is, schema.int]))


def test_unordered_refine_does_not_mutate_inputs():
    base = schema.unordered([schema.int, schema.str])
    narrow = schema.unordered([schema.int.min(1), schema.str.len(2)])

    res = refine(base, narrow)

    assert base == schema.unordered([schema.int, schema.str])
    assert narrow == schema.unordered([schema.int.min(1), schema.str.len(2)])
    assert res == narrow
