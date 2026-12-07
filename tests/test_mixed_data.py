from typing import Any

from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine


def _base_dict() -> Any:
    return schema.dict({
        "id": schema.int.min(1).max(100),
        "user": schema.dict({
            "name": schema.str.len(1, 20),
        }),
    })


def test_data_can_contain_nested_schema():
    result = refine(_base_dict(), {
        "id": 5,
        "user": schema.dict({
            "name": schema.str.len(1, 5),
        }),
    })

    assert result == schema.dict({
        "id": schema.int(5).min(1).max(100),
        "user": schema.dict({
            "name": schema.str.len(1, 5),
        }),
    })


def test_data_can_contain_nested_schema_deeply():
    result = refine(_base_dict(), {
        "user": {
            "name": schema.str.len(1, 5),
        },
    })

    assert result == schema.dict({
        "id": schema.int.min(1).max(100),
        "user": schema.dict({
            "name": schema.str.len(1, 5),
        }),
    })


def test_patch_can_contain_nested_data():
    result = refine(_base_dict(), patch.dict({
        "id": 5,
        "user": {
            "name": "bob",
        },
    }))

    assert result == schema.dict({
        "id": schema.int(5).min(1).max(100),
        "user": schema.dict({
            "name": schema.str("bob").len(1, 20),
        }),
    })


def test_schema_can_contain_nested_data_schemas():
    result = refine(_base_dict(), schema.dict({
        "id": schema.int(5),
        "user": schema.dict({
            "name": schema.str("bob"),
        }),
    }))

    assert result == schema.dict({
        "id": schema.int(5),
        "user": schema.dict({
            "name": schema.str("bob"),
        }),
    })


def test_list_data_can_contain_nested_schema():
    base = schema.list([
        schema.int.min(1).max(100),
        schema.dict({"name": schema.str.len(1, 20)}),
    ])

    result = refine(base, [
        5,
        schema.dict({"name": schema.str.len(1, 5)}),
    ])

    assert result == schema.list([
        schema.int(5).min(1).max(100),
        schema.dict({"name": schema.str.len(1, 5)}),
    ])


def test_list_patch_can_contain_nested_data():
    base = schema.list([
        schema.int.min(1).max(100),
        schema.dict({"name": schema.str.len(1, 20)}),
    ])

    result = refine(base, patch.list([
        5,
        {"name": "bob"},
    ]))

    assert result == schema.list([
        schema.int(5).min(1).max(100),
        schema.dict({"name": schema.str("bob").len(1, 20)}),
    ])


def test_mixed_data_rejects_widening_nested_schema():
    base = schema.dict({"id": schema.int.min(1)})

    with raises(RefinementError):
        refine(base, {"id": schema.int})


def test_list_ellipsis_data_can_contain_nested_schema_dict():
    base = schema.list([schema.int, ...])

    result = refine(base, [1, {"name": schema.str.len(1, 5)}])

    assert result == schema.list([
        schema.int(1),
        schema.dict({"name": schema.str.len(1, 5)}),
    ])


def test_list_ellipsis_data_can_contain_nested_schema_list():
    base = schema.list([schema.int, ...])

    result = refine(base, [1, [schema.str("x")]])

    assert result == schema.list([
        schema.int(1),
        schema.list([schema.str("x")]),
    ])


def test_list_ellipsis_data_can_contain_nested_patch_dict():
    base = schema.list([schema.int, ...])

    result = refine(base, [1, {"id": patch.int.min(2)}])

    assert result == schema.list([
        schema.int(1),
        schema.dict({"id": schema.int.min(2)}),
    ])


def test_dict_wildcard_data_can_contain_nested_schema():
    base = schema.dict({"id": schema.int, ...: ...})

    result = refine(base, {"id": 1, "payload": {"name": schema.str("bob")}})

    assert result == schema.dict({
        "id": schema.int(1),
        ...: ...,
        "payload": schema.dict({"name": schema.str("bob")}),
    })


def test_dict_any_value_data_can_contain_nested_schema():
    base = schema.dict({"payload": schema.any})

    result = refine(base, {"payload": {"items": [schema.int(2)]}})

    assert result == schema.dict({
        "payload": schema.dict({"items": schema.list([schema.int(2)])}),
    })


def test_any_data_can_contain_nested_schema():
    result = refine(schema.any, {"name": schema.str("bob")})

    assert result == schema.dict({"name": schema.str("bob")})
