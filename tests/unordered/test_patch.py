
from baby_steps import given, then, when
from d42 import schema
from district42_exp_types.unordered import UnorderedSchema, unordered_schema  # noqa: F401
from pytest import raises

from d42_refine import RefinementError, refine


def test_unordered_patch_narrows_element():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, refine.unordered([refine.int.min(1), refine.as_is]))

    with then:
        assert res == schema.unordered([schema.int.min(1), schema.str])


def test_unordered_patch_swaps_elements():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, refine.unordered([refine.str.len(2), refine.as_is]))

    with then:
        assert res == schema.unordered([schema.int, schema.str.len(2)])


def test_unordered_patch_preserves_unaffected_elements():
    with given:
        base = schema.unordered([schema.int, schema.str])

    with when:
        res = refine(base, refine.unordered([refine.int.min(1)]))

    with then:
        assert res == schema.unordered([schema.int.min(1), schema.str])


def test_unordered_patch_body_keeps_shape():
    with given:
        base = schema.unordered([..., schema.int, ...])

    with when:
        res = refine(base, refine.unordered([..., refine.int.min(1), ...]))

    with then:
        assert res == schema.unordered([..., schema.int.min(1), ...])


def test_unordered_patch_body_allows_extra_element():
    with given:
        base = schema.unordered([..., schema.int, ...])

    with when:
        res = refine(base, refine.unordered([..., refine.int.min(1), schema.str, ...]))

    with then:
        assert res == schema.unordered([..., schema.int.min(1), schema.str, ...])


def test_unordered_patch_fixed_rejects_extra_element():
    with given:
        base = schema.unordered([schema.int])

    with when, raises(RefinementError):
        refine(base, refine.unordered([refine.int.min(1), schema.str]))

    with then:
        pass


def test_unordered_patch_absent_element_error():
    with given:
        base = schema.unordered([schema.int])

    with when, raises(RefinementError):
        refine(base, refine.unordered([refine.absent]))

    with then:
        pass


def test_unordered_patch_length_narrowing():
    with given:
        base = schema.unordered(schema.int).len(2, 4)

    with when:
        res = refine(base, refine.unordered.len(3))

    with then:
        assert res == schema.unordered(schema.int).len(3)


def test_unordered_patch_length_widening_error():
    with given:
        base = schema.unordered(schema.int).len(2, 4)

    with when, raises(RefinementError):
        refine(base, refine.unordered.len(1))

    with then:
        pass


def test_unordered_patch_rejects_non_unordered_patch():
    with raises(RefinementError, match="can not be patched with IntSchema"):
        refine(schema.unordered([schema.int]), refine.int.min(1))


def test_unordered_patch_type_from_type_base():
    base = schema.unordered(schema.int)

    assert refine(base, refine.unordered(schema.int.min(1))) == schema.unordered(
        schema.int.min(1)
    )


def test_unordered_patch_type_from_any_base():
    base = schema.unordered.len(0)

    assert refine(base, refine.unordered(schema.int)) == schema.unordered(
        schema.int
    ).len(0)


def test_unordered_patch_rejects_ellipsis_on_fixed_base():
    with raises(RefinementError, match="can not add"):
        refine(schema.unordered([schema.int]), refine.unordered([..., schema.int]))


def test_unordered_patch_type_base_concrete_elements():
    base = schema.unordered(schema.int)

    assert refine(base, refine.unordered([
        schema.int.min(1),
        schema.int.min(2),
    ])) == schema.unordered([schema.int.min(1), schema.int.min(2)])


def test_unordered_patch_any_base_concrete_elements():
    assert refine(schema.unordered, refine.unordered([
        schema.int,
        schema.str,
    ])) == schema.unordered([schema.int, schema.str])


def test_unordered_patch_any_base_rejects_as_is():
    with raises(RefinementError, match="can not reuse"):
        refine(schema.unordered, refine.unordered([refine.as_is]))


def test_unordered_patch_head_shape():
    base = schema.unordered([..., schema.int])
    narrow = refine.unordered([..., schema.int.min(1)])

    assert refine(base, narrow) == schema.unordered([..., schema.int.min(1)])


def test_unordered_patch_tail_shape():
    base = schema.unordered([schema.int, ...])
    narrow = refine.unordered([schema.int.min(1), ...])

    assert refine(base, narrow) == schema.unordered([schema.int.min(1), ...])


def test_unordered_patch_ellipsis_only_is_noop():
    base = schema.unordered([schema.int, schema.str])

    assert refine(base, refine.unordered([...])) == base


def test_unordered_patch_double_ellipsis_is_noop():
    base = schema.unordered([schema.int, schema.str])

    assert refine(base, refine.unordered([..., ...])) == base


def test_unordered_patch_fixed_base_rejects_extra_as_is():
    with raises(RefinementError, match="can not reuse"):
        refine(schema.unordered([schema.int]), refine.unordered([refine.as_is, schema.int]))
