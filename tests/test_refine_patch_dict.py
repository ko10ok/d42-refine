from d42 import optional, schema, validate
from pytest import raises

from d42_refine import RefinementError, patch, refine


def test_dict_patch_reuses_keys_via_as_is():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(5),
        "name": refine.as_is,
    })

    assert refine(current, patch_schema) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_dict_patch_reuses_all_keys_via_as_is_all():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        **refine.as_is.all(),
        "id": patch.int.max(5),
    })

    assert refine(current, patch_schema) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_dict_patch_requires_explicit_all_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    with raises(RefinementError):
        refine(current, patch.dict({"id": patch.int.max(5)}))


def test_dict_patch_allows_new_key_only_with_base_wildcard():
    with_wildcard = schema.dict({
        "id": schema.int,
        ...: ...,
    })
    without_wildcard = schema.dict({"id": schema.int})

    res = refine(with_wildcard, patch.dict({
        **refine.as_is.all(),
        "age": patch.int.min(0),
    }))
    assert res == schema.dict({
        "id": schema.int,
        "age": schema.int.min(0),
        ...: ...,
    })

    with raises(RefinementError):
        refine(without_wildcard, patch.dict({
            **refine.as_is.all(),
            "age": patch.int.min(0),
        }))


def test_dict_patch_can_narrow_wildcard_to_fixed_keys():
    current = schema.dict({
        "id": schema.int,
        ...: ...,
    })

    assert refine(current, patch.dict({
        "id": refine.as_is,
    })) == schema.dict({"id": schema.int})


def test_dict_patch_can_keep_wildcard():
    current = schema.dict({
        "id": schema.int,
        ...: ...,
    })

    assert refine(current, patch.dict({
        **refine.as_is.all(),
    })) == current


def test_dict_patch_cannot_add_wildcard_to_strict_base():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError):
        refine(current, patch.dict({
            **refine.as_is.all(),
            ...: ...,
        }))


def test_dict_patch_optional_key_is_absent_when_omitted():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    res = refine(current, patch.dict({"id": refine.as_is}))

    assert not validate(res, {"id": 1}).has_errors()
    assert validate(res, {"id": 1, "name": "x"}).has_errors()


def test_dict_patch_optional_key_is_kept_by_as_is():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    res = refine(current, patch.dict({
        "id": refine.as_is,
        "name": refine.as_is,
    }))

    assert res == schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })


def test_dict_patch_optional_key_can_become_required():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    res = refine(current, patch.dict({
        "id": refine.as_is,
        "name": patch.str.len(1, 10),
    }))

    assert res == schema.dict({
        "id": schema.int,
        "name": schema.str.len(1, 10),
    })


def test_dict_patch_required_key_cannot_become_optional():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    with raises(RefinementError):
        refine(current, patch.dict({
            "id": refine.as_is,
            optional("name"): patch.str,
        }))


def test_dict_patch_required_key_cannot_be_omitted():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    with raises(RefinementError):
        refine(current, patch.dict({"id": refine.as_is}))


def test_dict_patch_as_is_preserves_optional_mode():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    res = refine(current, patch.dict({
        **refine.as_is("name"),
        "id": patch.int.min(1),
    }))

    assert res == schema.dict({
        "id": schema.int.min(1),
        optional("name"): schema.str,
    })


def test_dict_patch_nested_value_error_has_key_path():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    with raises(RefinementError) as exception:
        refine(current, patch.dict({
            "id": patch.int.min(0),
            "name": refine.as_is,
        }))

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
            "id": refine.as_is,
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
    patch_schema = patch.dict({
        1: patch.int.max(5),
        (1, 2): refine.as_is,
    })

    assert refine(current, patch_schema) == schema.dict({
        1: schema.int.min(1).max(5),
        (1, 2): schema.str,
    })
