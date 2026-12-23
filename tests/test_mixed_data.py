from typing import Any

from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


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
    result = refine(_base_dict(), refine.dict({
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

    result = refine(base, refine.list([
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

    result = refine(base, [1, {"id": refine.int.min(2)}])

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


def _deep_base() -> Any:
    return schema.dict({
        "version": schema.int.min(1).max(10),
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str.len(1, 20),
            }),
        }),
    })


def test_patch_data_patch_deep_keeps_omitted_keys():
    result = refine(_deep_base(), refine.dict({
        "data": {
            "user": {"id": refine.int.max(10)},
        },
    }))

    assert result == schema.dict({
        "version": schema.int.min(1).max(10),
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(10),
                "name": schema.str.len(1, 20),
            }),
        }),
    })


def test_patch_data_schema_deep_is_complete():
    with raises(RefinementError):
        refine(_deep_base(), refine.dict({
            "data": {
                "user": schema.dict({"id": schema.int.min(1)}),
            },
        }))


def test_patch_data_schema_deep_can_narrow():
    result = refine(_deep_base(), refine.dict({
        "data": {
            "user": schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str.len(1, 10),
            }),
        },
    }))

    assert result == schema.dict({
        "version": schema.int.min(1).max(10),
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str.len(1, 10),
            }),
        }),
    })


def test_patch_data_schema_deep_rejects_widening():
    with raises(RefinementError):
        refine(_deep_base(), refine.dict({
            "data": {
                "user": schema.dict({
                    "id": schema.int.min(1),
                    "name": schema.str.len(1, 30),
                }),
            },
        }))


def test_raw_data_data_data_is_partial_at_every_level():
    result = refine(_deep_base(), {
        "data": {
            "user": {
                "id": schema.int.min(2).max(50),
            },
        },
    })

    assert result == schema.dict({
        "version": schema.int.min(1).max(10),
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(2).max(50),
                "name": schema.str.len(1, 20),
            }),
        }),
    })


def test_mixed_patch_and_schema_branches_in_one_patch():
    base = schema.dict({
        "data": schema.dict({
            "draft": schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str,
            }),
            "published": schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str,
            }),
        }),
    })

    result = refine(base, refine.dict({
        "data": {
            "draft": {"id": refine.int.max(10)},
            "published": schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str,
            }),
        },
    }))

    assert result == schema.dict({
        "data": schema.dict({
            "draft": schema.dict({
                "id": schema.int.min(1).max(10),
                "name": schema.str,
            }),
            "published": schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str,
            }),
        }),
    })


def test_patch_data_list_patch_deep():
    base = schema.dict({
        "items": schema.list([
            schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str.len(1, 20),
            }),
        ]),
    })

    result = refine(base, refine.dict({
        "items": [
            {"id": refine.int.max(10)},
        ],
    }))

    assert result == schema.dict({
        "items": schema.list([
            schema.dict({
                "id": schema.int.min(1).max(10),
                "name": schema.str.len(1, 20),
            }),
        ]),
    })


def test_patch_data_list_schema_deep_is_complete():
    base = schema.dict({
        "items": schema.list([
            schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str,
            }),
        ]),
    })

    with raises(RefinementError):
        refine(base, refine.dict({
            "items": [
                schema.dict({"id": schema.int.min(1)}),
            ],
        }))


def test_patch_data_list_schema_deep_can_narrow():
    base = schema.dict({
        "items": schema.list([
            schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str,
            }),
        ]),
    })

    result = refine(base, refine.dict({
        "items": [
            schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str,
            }),
        ],
    }))

    assert result == schema.dict({
        "items": schema.list([
            schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str,
            }),
        ]),
    })
