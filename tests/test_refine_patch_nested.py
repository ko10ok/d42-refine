from d42 import optional, schema, validate
from pytest import raises

from d42_refine import RefinementError, is_refinement, patch, refine


def test_user_agent_length_narrowing():
    user_agent = schema.str.len(1, 500)

    res = refine(user_agent, patch.str.len(1, 2))

    assert res == schema.str.len(1, 2)
    assert validate(res, "x").has_errors() is False
    assert validate(res, "xx").has_errors() is False
    assert validate(res, "xxx").has_errors() is True


def test_user_agent_inherits_alphabet_when_only_length_is_patched():
    user_agent = schema.str.len(1, 500).alphabet("abc")

    res = refine(user_agent, patch.str.len(1, 2))

    assert res == schema.str.len(1, 2).alphabet("abc")
    assert validate(res, "ab").has_errors() is False
    assert validate(res, "abd").has_errors() is True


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
    patch_schema = patch.dict({
        "user": patch.dict({
            "id": patch.int.max(10),
            "tags": patch.list([patch.str.len(1, 5)]),
        }),
        "meta": refine.as_is,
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
    patch_schema = patch.dict({
        "users": patch.list([
            patch.dict({
                "id": patch.int.min(0),
                "name": refine.as_is,
            }),
        ]),
    })

    with raises(RefinementError) as exception:
        refine(current, patch_schema)

    message = str(exception.value)
    assert "users" in message
    assert "0" in message or "[0]" in message
    assert "id" in message


def test_nested_optional_key_narrowing():
    current = schema.dict({
        "id": schema.int,
        optional("deleted_at"): schema.str,
    })
    patch_schema = patch.dict({
        "id": refine.as_is,
    })

    res = refine(current, patch_schema)

    assert not validate(res, {"id": 1}).has_errors()
    assert validate(res, {"id": 1, "deleted_at": "2024-01-01"}).has_errors()


def test_is_refinement_accepts_valid_patch():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(5),
        "name": refine.as_is,
    })

    assert is_refinement(current, patch_schema)


def test_is_refinement_rejects_invalid_patch():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(20),
        "name": refine.as_is,
    })

    assert not is_refinement(current, patch_schema)
