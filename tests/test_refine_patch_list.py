from typing import Any

import pytest
from d42 import schema
from d42.declaration.errors import DeclarationError
from pytest import raises

from d42_refine import RefinementError, patch, refine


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
        patch.list([patch.as_is, patch.as_is]),
        schema.list([schema.int, schema.str]),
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
    assert refine(current, patch_schema) == expected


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
    with raises((DeclarationError, RefinementError)):
        refine(current, patch_schema)


def test_list_patch_elements_and_length_contradiction_error():
    with raises((DeclarationError, RefinementError)):
        refine(schema.list, patch.list([patch.int]).len(2))


def test_list_patch_nested_error_has_index_path():
    current = schema.list([schema.int, schema.str.len(2)])

    with raises(RefinementError) as exception:
        refine(current, patch.list([patch.as_is, patch.str.len(1)]))

    assert "[1]" in str(exception.value) or "1" in str(exception.value)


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


def test_list_patch_nested_schema_is_complete():
    current = schema.list([
        schema.dict({"id": schema.int, "name": schema.str}),
    ])

    with raises(RefinementError):
        refine(current, patch.list([
            schema.dict({"id": schema.int.min(1)}),
        ]))


def test_list_patch_nested_schema_can_narrow_when_complete():
    current = schema.list([
        schema.dict({"id": schema.int, "name": schema.str}),
    ])

    result = refine(current, patch.list([
        schema.dict({"id": schema.int.min(1), "name": schema.str}),
    ]))

    assert result == schema.list([
        schema.dict({"id": schema.int.min(1), "name": schema.str}),
    ])
