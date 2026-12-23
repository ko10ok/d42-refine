from typing import Any

import pytest
from d42 import schema
from d42.declaration.errors import DeclarationError
from pytest import raises

from d42_refine import RefinementError, is_refinement, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.list([schema.int, schema.str]),
        refine.list,
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([schema.int, schema.str]),
        refine.list.len(2),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([schema.int, schema.str]),
        refine.list([refine.as_is, schema.str.len(2)]),
        schema.list([schema.int, schema.str.len(2)]),
    ),
    (
        schema.list([schema.int.min(1), schema.str]),
        refine.list([refine.int.min(2), refine.as_is]),
        schema.list([schema.int.min(2), schema.str]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        refine.list,
        schema.list([schema.int, schema.str, ...]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        refine.list([refine.as_is, refine.as_is, ...]),
        schema.list([schema.int, schema.str, ...]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        refine.list([refine.as_is, refine.as_is]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str]),
        refine.list([..., refine.as_is, refine.as_is]),
        schema.list([..., schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str]),
        refine.list([refine.as_is, refine.as_is]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        refine.list([..., refine.as_is, refine.as_is, ...]),
        schema.list([..., schema.int, schema.str, ...]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        refine.list([refine.as_is, refine.as_is, ...]),
        schema.list([schema.int, schema.str, ...]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        refine.list([refine.as_is, refine.as_is]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        refine.list([..., refine.as_is, refine.as_is]),
        schema.list([..., schema.int, schema.str]),
    ),
    (
        schema.list(schema.int),
        refine.list(refine.int.min(1)),
        schema.list(schema.int.min(1)),
    ),
    (
        schema.list(schema.int),
        refine.list([refine.int.min(1), refine.int.min(2)]),
        schema.list([schema.int.min(1), schema.int.min(2)]),
    ),
    (
        schema.list,
        refine.list(refine.int),
        schema.list(schema.int),
    ),
    (
        schema.list,
        refine.list([schema.int, schema.str]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list,
        refine.list,
        schema.list,
    ),
])
def test_list_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    res = refine(current, patch_schema)

    assert res == expected
    assert is_refinement(current, res)


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.list([schema.int, schema.str]), refine.list([refine.as_is])),
    (schema.list([schema.int, schema.str]), refine.list([
        refine.as_is,
        refine.as_is,
        refine.as_is,
    ])),
    (schema.list([schema.int, schema.str]), refine.list([
        refine.as_is,
        refine.as_is,
        ...,
    ])),
    (schema.list([schema.int, schema.str, ...]), refine.list([
        ...,
        refine.as_is,
        refine.as_is,
    ])),
    (schema.list([..., schema.int, schema.str]), refine.list([
        refine.as_is,
        refine.as_is,
        ...,
    ])),
    (schema.list([..., schema.int, schema.str, ...]), refine.list([
        schema.str,
        ...,
    ])),
    (schema.list([..., schema.int, schema.str, ...]), refine.list([
        refine.as_is,
        refine.as_is,
        refine.as_is,
        ...,
    ])),
    (schema.list(schema.int), refine.list(refine.str)),
]
)
def test_list_patch_shape_or_type_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.list(schema.int).unique(),
        refine.list,
        schema.list(schema.int).unique(),
    ),
    (
        schema.list(schema.int),
        refine.list.unique(),
        schema.list(schema.int).unique(),
    ),
    (
        schema.list(schema.int).len(1, 5),
        refine.list.min_len(2),
        schema.list(schema.int).len(2, 5),
    ),
    (
        schema.list(schema.int).len(1, 5),
        refine.list.max_len(4),
        schema.list(schema.int).len(1, 4),
    ),
    (
        schema.list(schema.int).len(1, 5),
        refine.list.len(2, 4),
        schema.list(schema.int).len(2, 4),
    ),
    (
        schema.list(schema.int).len(3),
        refine.list.len(3),
        schema.list(schema.int).len(3),
    ),
])
def test_list_patch_keeps_or_tightens_properties(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.list(schema.int), refine.list.len(-1)),
    (schema.list(schema.int).len(1, 5), refine.list.min_len(0)),
    (schema.list(schema.int).len(1, 5), refine.list.max_len(6)),
    (schema.list(schema.int).len(1, 5), refine.list.min_len(6).max_len(2)),
    (schema.list(schema.int).len(3), refine.list.len(2)),
    (schema.list(schema.int).len(3), refine.list.len(4)),
    (schema.list([schema.int, schema.str]), refine.list.len(1)),
])
def test_list_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_list_patch_elements_and_length_contradiction_error():
    with raises(DeclarationError):
        refine(schema.list, refine.list([refine.int]).len(2))


def test_list_patch_unique_is_inherited():
    current = schema.list(schema.int).unique()
    res = refine(current, refine.list([refine.int.min(1)]))

    assert res == schema.list([schema.int.min(1)]).unique()


def test_list_patch_partial_length_inherits_max():
    current = schema.list(schema.int).len(1, 5)

    res = refine(current, refine.list.len(2, refine.as_is))

    assert res == schema.list(schema.int).len(2, 5)


def test_list_patch_partial_length_inherits_min():
    current = schema.list(schema.int).len(1, 5)

    res = refine(current, refine.list.len(refine.as_is, 4))

    assert res == schema.list(schema.int).len(1, 4)


def test_list_patch_partial_length_all_as_is_is_a_noop():
    current = schema.list(schema.int).len(1, 5)

    res = refine(current, refine.list.len(refine.as_is, refine.as_is))

    assert res == current


def test_list_patch_elements_inherit_length():
    current = schema.list([..., schema.int, ...]).len(1, 5)

    res = refine(current, refine.list([..., refine.int.min(1), ...]))

    assert res == schema.list([..., schema.int.min(1), ...]).len(1, 5)


def test_list_patch_type_over_fixed_base_refines_first_element():
    res = refine(
        schema.list([schema.int.min(1)]),
        refine.list([schema.int.min(2)]),
    )

    assert res == schema.list([schema.int.min(2)])


@pytest.mark.parametrize("base", [
    schema.list([schema.int, ...]),
    schema.list([..., schema.int]),
    schema.list([..., schema.int, ...]),
])
def test_list_patch_may_append_elements_beyond_base_tail(base: Any):
    res = refine(base, refine.list([schema.int, schema.int, schema.int]))

    assert res == schema.list([schema.int, schema.int, schema.int])


def test_list_patch_head_can_append_elements_after_base():
    res = refine(
        schema.list([schema.int, ...]),
        refine.list([refine.as_is, refine.int.min(2)]),
    )

    assert res == schema.list([schema.int, schema.int.min(2)])


def test_list_patch_tail_can_prepend_elements_before_base():
    res = refine(
        schema.list([..., schema.int]),
        refine.list([refine.int.min(2), refine.as_is]),
    )

    assert res == schema.list([schema.int.min(2), schema.int])


def test_list_patch_tail_requires_suffix_alignment():
    with raises(RefinementError):
        refine(
            schema.list([..., schema.int]),
            refine.list([refine.int.min(2), refine.str]),
        )


def test_list_patch_body_can_add_elements_around_base_zone():
    res = refine(
        schema.list([..., schema.int, ...]),
        refine.list([refine.str, refine.as_is, refine.int.min(2)]),
    )

    assert res == schema.list([
        schema.str,
        schema.int,
        schema.int.min(2),
    ])


def test_list_patch_ellipsis_on_unconstrained_base():
    res = refine(schema.list, refine.list([...]))

    assert res == schema.list([...])


def test_list_patch_as_is_on_wildcard_base():
    res = refine(schema.list([...]), refine.list([refine.as_is]))

    assert res == schema.list([...])


def test_list_patch_as_is_on_unconstrained_base():
    res = refine(schema.list, refine.list([refine.as_is]))

    assert res == schema.list([...])


def test_list_patch_as_is_and_ellipsis_collapse_to_wildcard():
    res = refine(schema.list, refine.list([refine.as_is, ...]))

    assert res == schema.list([...])


def test_list_patch_as_is_keeps_length_constraint():
    res = refine(schema.list.len(2), refine.list([refine.as_is]))

    assert res == schema.list([...]).len(2)
