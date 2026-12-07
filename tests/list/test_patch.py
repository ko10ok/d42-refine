from typing import Any

import pytest
from d42 import schema
from d42.declaration.errors import DeclarationError
from pytest import raises

from d42_refine import RefinementError, is_refinement, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.list([schema.int, schema.str]),
        patch.list,
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([schema.int, schema.str]),
        patch.list.len(2),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([schema.int, schema.str]),
        patch.list([patch.as_is, schema.str.len(2)]),
        schema.list([schema.int, schema.str.len(2)]),
    ),
    (
        schema.list([schema.int.min(1), schema.str]),
        patch.list([patch.int.min(2), patch.as_is]),
        schema.list([schema.int.min(2), schema.str]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        patch.list,
        schema.list([schema.int, schema.str, ...]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        patch.list([patch.as_is, patch.as_is, ...]),
        schema.list([schema.int, schema.str, ...]),
    ),
    (
        schema.list([schema.int, schema.str, ...]),
        patch.list([patch.as_is, patch.as_is]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str]),
        patch.list([..., patch.as_is, patch.as_is]),
        schema.list([..., schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str]),
        patch.list([patch.as_is, patch.as_is]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        patch.list([..., patch.as_is, patch.as_is, ...]),
        schema.list([..., schema.int, schema.str, ...]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        patch.list([patch.as_is, patch.as_is, ...]),
        schema.list([schema.int, schema.str, ...]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        patch.list([patch.as_is, patch.as_is]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list([..., schema.int, schema.str, ...]),
        patch.list([..., patch.as_is, patch.as_is]),
        schema.list([..., schema.int, schema.str]),
    ),
    (
        schema.list(schema.int),
        patch.list(patch.int.min(1)),
        schema.list(schema.int.min(1)),
    ),
    (
        schema.list(schema.int),
        patch.list([patch.int.min(1), patch.int.min(2)]),
        schema.list([schema.int.min(1), schema.int.min(2)]),
    ),
    (
        schema.list,
        patch.list(patch.int),
        schema.list(schema.int),
    ),
    (
        schema.list,
        patch.list([schema.int, schema.str]),
        schema.list([schema.int, schema.str]),
    ),
    (
        schema.list,
        patch.list,
        schema.list,
    ),
])
def test_list_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    res = refine(current, patch_schema)

    assert res == expected
    assert is_refinement(current, res)


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.list([schema.int, schema.str]), patch.list([patch.as_is])),
    (schema.list([schema.int, schema.str]), patch.list([
        patch.as_is,
        patch.as_is,
        patch.as_is,
    ])),
    (schema.list([schema.int, schema.str]), patch.list([
        patch.as_is,
        patch.as_is,
        ...,
    ])),
    (schema.list([schema.int, schema.str, ...]), patch.list([
        ...,
        patch.as_is,
        patch.as_is,
    ])),
    (schema.list([..., schema.int, schema.str]), patch.list([
        patch.as_is,
        patch.as_is,
        ...,
    ])),
    (schema.list([..., schema.int, schema.str, ...]), patch.list([
        schema.str,
        ...,
    ])),
    (schema.list([..., schema.int, schema.str, ...]), patch.list([
        patch.as_is,
        patch.as_is,
        patch.as_is,
        ...,
    ])),
    (schema.list(schema.int), patch.list(patch.str)),
]
)
def test_list_patch_shape_or_type_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.list(schema.int).unique(),
        patch.list,
        schema.list(schema.int).unique(),
    ),
    (
        schema.list(schema.int),
        patch.list.unique(),
        schema.list(schema.int).unique(),
    ),
    (
        schema.list(schema.int).len(1, 5),
        patch.list.min_len(2),
        schema.list(schema.int).len(2, 5),
    ),
    (
        schema.list(schema.int).len(1, 5),
        patch.list.max_len(4),
        schema.list(schema.int).len(1, 4),
    ),
    (
        schema.list(schema.int).len(1, 5),
        patch.list.len(2, 4),
        schema.list(schema.int).len(2, 4),
    ),
    (
        schema.list(schema.int).len(3),
        patch.list.len(3),
        schema.list(schema.int).len(3),
    ),
])
def test_list_patch_keeps_or_tightens_properties(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.list(schema.int), patch.list.len(-1)),
    (schema.list(schema.int).len(1, 5), patch.list.min_len(0)),
    (schema.list(schema.int).len(1, 5), patch.list.max_len(6)),
    (schema.list(schema.int).len(1, 5), patch.list.min_len(6).max_len(2)),
    (schema.list(schema.int).len(3), patch.list.len(2)),
    (schema.list(schema.int).len(3), patch.list.len(4)),
    (schema.list([schema.int, schema.str]), patch.list.len(1)),
])
def test_list_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_list_patch_elements_and_length_contradiction_error():
    with raises(DeclarationError):
        refine(schema.list, patch.list([patch.int]).len(2))


def test_list_patch_unique_is_inherited():
    current = schema.list(schema.int).unique()
    res = refine(current, patch.list([patch.int.min(1)]))

    assert res == schema.list([schema.int.min(1)]).unique()


def test_list_patch_partial_length_inherits_max():
    current = schema.list(schema.int).len(1, 5)

    res = refine(current, patch.list.len(2, patch.as_is))

    assert res == schema.list(schema.int).len(2, 5)


def test_list_patch_partial_length_inherits_min():
    current = schema.list(schema.int).len(1, 5)

    res = refine(current, patch.list.len(patch.as_is, 4))

    assert res == schema.list(schema.int).len(1, 4)


def test_list_patch_partial_length_all_as_is_is_a_noop():
    current = schema.list(schema.int).len(1, 5)

    res = refine(current, patch.list.len(patch.as_is, patch.as_is))

    assert res == current


def test_list_patch_elements_inherit_length():
    current = schema.list([..., schema.int, ...]).len(1, 5)

    res = refine(current, patch.list([..., patch.int.min(1), ...]))

    assert res == schema.list([..., schema.int.min(1), ...]).len(1, 5)


def test_list_patch_type_over_fixed_base_refines_first_element():
    res = refine(
        schema.list([schema.int.min(1)]),
        patch.list([schema.int.min(2)]),
    )

    assert res == schema.list([schema.int.min(2)])


@pytest.mark.parametrize("base", [
    schema.list([schema.int, ...]),
    schema.list([..., schema.int]),
    schema.list([..., schema.int, ...]),
])
def test_list_patch_may_append_elements_beyond_base_tail(base: Any):
    res = refine(base, patch.list([schema.int, schema.int, schema.int]))

    assert res == schema.list([schema.int, schema.int, schema.int])


def test_list_patch_head_can_append_elements_after_base():
    res = refine(
        schema.list([schema.int, ...]),
        patch.list([patch.as_is, patch.int.min(2)]),
    )

    assert res == schema.list([schema.int, schema.int.min(2)])


def test_list_patch_tail_can_prepend_elements_before_base():
    res = refine(
        schema.list([..., schema.int]),
        patch.list([patch.int.min(2), patch.as_is]),
    )

    assert res == schema.list([schema.int.min(2), schema.int])


def test_list_patch_tail_requires_suffix_alignment():
    with raises(RefinementError):
        refine(
            schema.list([..., schema.int]),
            patch.list([patch.int.min(2), patch.str]),
        )


def test_list_patch_body_can_add_elements_around_base_zone():
    res = refine(
        schema.list([..., schema.int, ...]),
        patch.list([patch.str, patch.as_is, patch.int.min(2)]),
    )

    assert res == schema.list([
        schema.str,
        schema.int,
        schema.int.min(2),
    ])


def test_list_patch_ellipsis_on_unconstrained_base():
    res = refine(schema.list, patch.list([...]))

    assert res == schema.list([...])


def test_list_patch_as_is_on_wildcard_base():
    res = refine(schema.list([...]), patch.list([patch.as_is]))

    assert res == schema.list([...])


def test_list_patch_as_is_on_unconstrained_base():
    res = refine(schema.list, patch.list([patch.as_is]))

    assert res == schema.list([...])


def test_list_patch_as_is_and_ellipsis_collapse_to_wildcard():
    res = refine(schema.list, patch.list([patch.as_is, ...]))

    assert res == schema.list([...])


def test_list_patch_as_is_keeps_length_constraint():
    res = refine(schema.list.len(2), patch.list([patch.as_is]))

    assert res == schema.list([...]).len(2)
