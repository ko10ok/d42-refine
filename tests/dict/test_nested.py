from d42 import optional, schema, validate
from pytest import raises

from d42_refine import RefinementError, refine


def test_nested_dict_list_patch():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1).max(100),
            "tags": schema.list([schema.str.len(1, 20)]),
        }),
        "meta": schema.dict({
            "active": schema.bool,
        }),
    })
    patch_schema = refine.dict({
        "user": refine.dict({
            "id": refine.int.max(10),
            "tags": refine.list([refine.str.len(1, 5)]),
        }),
    })

    res = refine(current, patch_schema)

    assert res == schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1).max(10),
            "tags": schema.list([schema.str.len(1, 5)]),
        }),
        "meta": schema.dict({
            "active": schema.bool,
        }),
    })
    assert not validate(res, {
        "user": {"id": 5, "tags": ["abc"]},
        "meta": {"active": True},
    }).has_errors()
    assert validate(res, {
        "user": {"id": 11, "tags": ["abc"]},
        "meta": {"active": True},
    }).has_errors()
    assert validate(res, {
        "user": {"id": 5, "tags": ["abcdef"]},
        "meta": {"active": True},
    }).has_errors()


def test_nested_error_contains_full_path():
    current = schema.dict({
        "users": schema.list([
            schema.dict({
                "id": schema.int.min(1).max(10),
                "name": schema.str.len(1, 20),
            }),
        ]),
    })
    patch_schema = refine.dict({
        "users": refine.list([
            refine.dict({
                "id": refine.int.min(0),
            }),
        ]),
    })

    with raises(RefinementError) as exception:
        refine(current, patch_schema)

    message = str(exception.value)
    assert "users" in message
    assert "0" in message or "[0]" in message
    assert "id" in message


def test_nested_optional_key_is_inherited_by_default():
    current = schema.dict({
        "id": schema.int,
        optional("deleted_at"): schema.str,
    })
    patch_schema = refine.dict({})

    res = refine(current, patch_schema)

    assert not validate(res, {"id": 1}).has_errors()
    assert not validate(res, {"id": 1, "deleted_at": "2024-01-01"}).has_errors()


def test_dict_patch_nested_value_error_has_key_path():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    with raises(RefinementError) as exception:
        refine(current, refine.dict({"id": refine.int.min(0)}))

    assert "id" in str(exception.value)


def test_dict_patch_nested_dict_and_list_error_path():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1),
            "tags": schema.list([schema.str.len(2)]),
        }),
    })
    patch_schema = refine.dict({
        "user": refine.dict({
            "tags": refine.list([refine.str.len(1)]),
        }),
    })

    with raises(RefinementError) as exception:
        refine(current, patch_schema)

    message = str(exception.value)
    assert "user" in message
    assert "tags" in message
    assert "0" in message or "[0]" in message


def test_dict_patch_supports_non_string_keys():
    current = schema.dict({
        1: schema.int.min(1).max(10),
        (1, 2): schema.str,
    })

    assert refine(current, refine.dict({1: refine.int.max(5)})) == schema.dict({
        1: schema.int.min(1).max(5),
        (1, 2): schema.str,
    })


def test_dict_patch_nested_schema_is_complete():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int,
            "name": schema.str,
        }),
    })

    with raises(RefinementError):
        refine(current, refine.dict({
            "user": schema.dict({"id": schema.int.min(1)}),
        }))


def test_dict_patch_nested_schema_can_narrow_when_complete():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int,
            "name": schema.str,
        }),
    })

    result = refine(current, refine.dict({
        "user": schema.dict({
            "id": schema.int.min(1),
            "name": schema.str,
        }),
    }))

    assert result == schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1),
            "name": schema.str,
        }),
    })


def test_dict_patch_nested_patch_is_still_partial():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int,
            "name": schema.str,
        }),
    })

    result = refine(current, refine.dict({
        "user": refine.dict({"id": refine.int.min(1)}),
    }))

    assert result == schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1),
            "name": schema.str,
        }),
    })
