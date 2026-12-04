from d42 import optional, schema, validate
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_dict_patch_inherits_omitted_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    assert refine(current, patch.dict({"id": patch.int.max(5)})) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_dict_patch_empty_is_a_noop():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    assert refine(current, patch.dict({})) == current


def test_dict_patch_rejects_as_is_for_old_keys():
    with raises(ValueError, match="does nothing"):
        patch.dict({"id": patch.as_is})


def test_dict_patch_allows_new_key_only_with_base_wildcard():
    with_wildcard = schema.dict({
        "id": schema.int,
        ...: ...,
    })
    without_wildcard = schema.dict({"id": schema.int})

    result = refine(with_wildcard, patch.dict({"age": patch.int.min(0)}))
    assert result == schema.dict({
        "id": schema.int,
        "age": schema.int.min(0),
        ...: ...,
    })

    with raises(RefinementError):
        refine(without_wildcard, patch.dict({"age": patch.int.min(0)}))


def test_dict_patch_can_remove_wildcard():
    current = schema.dict({
        "id": schema.int,
        ...: ...,
    })

    assert refine(current, patch.dict({...: patch.absent})) == schema.dict({
        "id": schema.int,
    })


def test_dict_patch_keeps_wildcard_by_default():
    current = schema.dict({
        "id": schema.int,
        ...: ...,
    })

    assert refine(current, patch.dict({"id": patch.int.min(1)})) == schema.dict({
        "id": schema.int.min(1),
        ...: ...,
    })


def test_dict_patch_cannot_add_wildcard_to_strict_base():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError):
        refine(current, patch.dict({...: ...}))


def test_dict_patch_optional_key_is_inherited_by_default():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    result = refine(current, patch.dict({"id": patch.int.min(1)}))

    assert result == schema.dict({
        "id": schema.int.min(1),
        optional("name"): schema.str,
    })
    assert not validate(result, {"id": 1}).has_errors()
    assert not validate(result, {"id": 1, "name": "x"}).has_errors()


def test_dict_patch_optional_key_can_be_removed():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    result = refine(current, patch.dict({"name": patch.absent}))

    assert not validate(result, {"id": 1}).has_errors()
    assert validate(result, {"id": 1, "name": "x"}).has_errors()


def test_dict_patch_optional_key_can_become_required():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    result = refine(current, patch.dict({"name": patch.required}))

    assert result == schema.dict({
        "id": schema.int,
        "name": schema.str,
    })
    assert validate(result, {"id": 1}).has_errors()


def test_dict_patch_required_key_cannot_be_absent():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    with raises(RefinementError):
        refine(current, patch.dict({"name": patch.absent}))


def test_dict_patch_required_key_cannot_become_optional():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    with raises(RefinementError):
        refine(current, patch.dict({optional("name"): patch.str}))


def test_dict_patch_required_key_can_stay_required():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    assert refine(current, patch.dict({"name": patch.required})) == current


def test_dict_patch_absent_key_cannot_become_required():
    current = refine(
        schema.dict({
            "id": schema.int,
            optional("name"): schema.str,
        }),
        patch.dict({"name": patch.absent}),
    )

    with raises(RefinementError):
        refine(current, patch.dict({"name": patch.required}))


def test_dict_patch_absent_unknown_key_with_wildcard_is_forbidden():
    current = schema.dict({...: ...})

    result = refine(current, patch.dict({"id": patch.absent}))

    assert validate(result, {"id": 1}).has_errors()
    assert not validate(result, {"other": 1}).has_errors()


def test_dict_patch_required_unknown_key_with_wildcard_uses_any():
    current = schema.dict({...: ...})

    result = refine(current, patch.dict({"age": patch.required}))

    assert result == schema.dict({
        ...: ...,
        "age": schema.any,
    })
    assert validate(result, {}).has_errors()
    assert not validate(result, {"age": object()}).has_errors()


def test_dict_patch_can_add_key_and_remove_wildcard_together():
    current = schema.dict({...: ...})

    assert refine(current, patch.dict({
        "age": patch.required,
        ...: patch.absent,
    })) == schema.dict({"age": schema.any})


def test_dict_patch_nested_value_error_has_key_path():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    with raises(RefinementError) as exception:
        refine(current, patch.dict({"id": patch.int.min(0)}))

    assert "id" in str(exception.value)


def test_dict_patch_nested_dict_and_list_error_path():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1),
            "tags": schema.list([schema.str.len(2)]),
        }),
    })
    patch_schema = patch.dict({
        "user": patch.dict({
            "tags": patch.list([patch.str.len(1)]),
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

    assert refine(current, patch.dict({1: patch.int.max(5)})) == schema.dict({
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
        refine(current, patch.dict({
            "user": schema.dict({"id": schema.int.min(1)}),
        }))


def test_dict_patch_nested_schema_can_narrow_when_complete():
    current = schema.dict({
        "user": schema.dict({
            "id": schema.int,
            "name": schema.str,
        }),
    })

    result = refine(current, patch.dict({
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

    result = refine(current, patch.dict({
        "user": patch.dict({"id": patch.int.min(1)}),
    }))

    assert result == schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1),
            "name": schema.str,
        }),
    })


def test_dict_patch_optional_key_removal_is_visible_in_repr():
    current = schema.dict({
        "id": schema.int,
        optional("deleted_at"): schema.str,
    })

    result = refine(current, patch.dict({"deleted_at": patch.absent}))

    assert "deleted_at" in repr(result)
    assert "optional.absent" in repr(result)
    assert not validate(result, {"id": 1}).has_errors()
    assert validate(result, {"id": 1, "deleted_at": "x"}).has_errors()


def test_dict_patch_error_path_is_not_duplicated():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError) as exception:
        refine(current, patch.dict({optional("id"): patch.int}))

    message = str(exception.value)
    assert message.count("$['id']") == 1, message
