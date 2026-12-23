from d42 import optional, schema, validate
from pytest import raises

from d42_refine import PatchConstructionError, RefinementError, refine


def test_dict_patch_inherits_omitted_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })

    assert refine(current, refine.dict({"id": refine.int.max(5)})) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_dict_patch_empty_is_a_noop():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    assert refine(current, refine.dict({})) == current


def test_dict_patch_rejects_as_is_for_old_keys():
    with raises(ValueError, match="does nothing"):
        refine.dict({"id": refine.as_is})


def test_dict_patch_allows_new_key_only_with_base_wildcard():
    with_wildcard = schema.dict({
        "id": schema.int,
        ...: ...,
    })
    without_wildcard = schema.dict({"id": schema.int})

    result = refine(with_wildcard, refine.dict({"age": refine.int.min(0)}))
    assert result == schema.dict({
        "id": schema.int,
        "age": schema.int.min(0),
        ...: ...,
    })

    with raises(RefinementError):
        refine(without_wildcard, refine.dict({"age": refine.int.min(0)}))


def test_dict_patch_can_remove_wildcard():
    current = schema.dict({
        "id": schema.int,
        ...: ...,
    })

    assert refine(current, refine.dict({...: refine.absent})) == schema.dict({
        "id": schema.int,
    })


def test_dict_patch_keeps_wildcard_by_default():
    current = schema.dict({
        "id": schema.int,
        ...: ...,
    })

    assert refine(current, refine.dict({"id": refine.int.min(1)})) == schema.dict({
        "id": schema.int.min(1),
        ...: ...,
    })


def test_dict_patch_cannot_add_wildcard_to_strict_base():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError):
        refine(current, refine.dict({...: ...}))


def test_dict_patch_optional_key_is_inherited_by_default():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    result = refine(current, refine.dict({"id": refine.int.min(1)}))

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

    result = refine(current, refine.dict({"name": refine.absent}))

    assert not validate(result, {"id": 1}).has_errors()
    assert validate(result, {"id": 1, "name": "x"}).has_errors()


def test_dict_patch_optional_key_can_become_required():
    current = schema.dict({
        "id": schema.int,
        optional("name"): schema.str,
    })

    result = refine(current, refine.dict({"name": refine.required}))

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
        refine(current, refine.dict({"name": refine.absent}))


def test_dict_patch_required_key_cannot_become_optional():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    with raises(RefinementError):
        refine(current, refine.dict({optional("name"): refine.str}))


def test_dict_patch_required_key_can_stay_required():
    current = schema.dict({
        "id": schema.int,
        "name": schema.str,
    })

    assert refine(current, refine.dict({"name": refine.required})) == current


def test_dict_patch_absent_key_cannot_become_required():
    current = refine(
        schema.dict({
            "id": schema.int,
            optional("name"): schema.str,
        }),
        refine.dict({"name": refine.absent}),
    )

    with raises(RefinementError):
        refine(current, refine.dict({"name": refine.required}))


def test_dict_patch_absent_unknown_key_with_wildcard_is_forbidden():
    current = schema.dict({...: ...})

    result = refine(current, refine.dict({"id": refine.absent}))

    assert validate(result, {"id": 1}).has_errors()
    assert not validate(result, {"other": 1}).has_errors()


def test_dict_patch_required_unknown_key_with_wildcard_uses_any():
    current = schema.dict({...: ...})

    result = refine(current, refine.dict({"age": refine.required}))

    assert result == schema.dict({
        ...: ...,
        "age": schema.any,
    })
    assert validate(result, {}).has_errors()
    assert not validate(result, {"age": object()}).has_errors()


def test_dict_patch_can_add_key_and_remove_wildcard_together():
    current = schema.dict({...: ...})

    assert refine(current, refine.dict({
        "age": refine.required,
        ...: refine.absent,
    })) == schema.dict({"age": schema.any})


def test_dict_patch_optional_key_removal_is_visible_in_repr():
    current = schema.dict({
        "id": schema.int,
        optional("deleted_at"): schema.str,
    })

    result = refine(current, refine.dict({"deleted_at": refine.absent}))

    assert "deleted_at" in repr(result)
    assert "optional.absent" in repr(result)
    assert not validate(result, {"id": 1}).has_errors()
    assert validate(result, {"id": 1, "deleted_at": "x"}).has_errors()


def test_dict_patch_error_path_is_not_duplicated():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError) as exception:
        refine(current, refine.dict({optional("id"): refine.int}))

    message = str(exception.value)
    assert message.count("$['id']") == 1, message


def test_patch_dict_on_any_base_adds_required_key():
    assert refine(schema.dict, refine.dict({"a": schema.int})) == schema.dict({
        "a": schema.int,
    })


def test_patch_dict_on_any_base_adds_absent_key():
    res = refine(schema.dict, refine.dict({"a": refine.absent}))

    assert "optional('a'): optional.absent" in repr(res)


def test_patch_dict_on_any_base_adds_required_marker_key():
    assert refine(schema.dict, refine.dict({"a": refine.required})) == schema.dict({
        "a": schema.any,
    })


def test_patch_dict_on_any_base_keeps_wildcard():
    assert refine(schema.dict, refine.dict({...: ...})) == schema.dict({...: ...})


def test_patch_dict_on_any_base_removes_wildcard():
    assert refine(schema.dict, refine.dict({...: refine.absent})) == schema.dict({})


def test_patch_dict_on_any_base_rejects_as_is_key():
    with raises(PatchConstructionError):
        refine.dict({**refine.as_is})


def test_patch_dict_wildcard_rejects_as_is_value():
    with raises(PatchConstructionError):
        refine.dict({...: refine.as_is})


def test_patch_dict_wildcard_rejects_required_value():
    with raises(PatchConstructionError):
        refine.dict({...: refine.required})


def test_patch_dict_wildcard_rejects_unsupported_value():
    with raises(PatchConstructionError):
        refine.dict({...: refine.int})


def test_patch_dict_unknown_absent_key_error():
    with raises(RefinementError, match="unknown"):
        refine(schema.dict({"a": schema.int}), refine.dict({"b": refine.absent}))


def test_patch_dict_unknown_required_key_error():
    with raises(RefinementError, match="unknown"):
        refine(schema.dict({"a": schema.int}), refine.dict({"b": refine.required}))


def test_patch_dict_unknown_value_key_error():
    with raises(RefinementError, match="unknown"):
        refine(schema.dict({"a": schema.int}), refine.dict({"b": schema.int}))


def test_patch_dict_required_key_cannot_be_removed():
    with raises(RefinementError, match="required by the base schema"):
        refine(schema.dict({"a": schema.int}), refine.dict({"a": refine.absent}))


def test_patch_dict_absent_key_cannot_become_required():
    current = refine(
        schema.dict({optional("a"): schema.int}),
        refine.dict({"a": refine.absent}),
    )

    with raises(RefinementError, match="forbidden by the base schema"):
        refine(current, refine.dict({"a": refine.required}))


def test_dict_repr_with_wildcard_and_absent_key():
    current = refine(
        schema.dict({...: ..., optional("a"): schema.int}),
        refine.dict({"a": refine.absent}),
    )

    assert "optional('a'): optional.absent" in repr(current)


def test_dict_repr_with_only_wildcard_and_absent_flag():
    from d42.declaration.types import DictProps, DictSchema

    current = DictSchema(DictProps().update(keys={...: (..., optional.absent)}))

    assert repr(current) == "schema.dict({...: ...})"


def test_patch_dict_without_keys_is_a_noop():
    current = schema.dict({"a": schema.int})

    assert refine(current, refine.dict) == current


def test_patch_dict_empty_on_any_base_returns_any():
    assert refine(schema.dict, refine.dict({})) == schema.dict


def test_patch_dict_value_not_convertible_to_schema_error():
    with raises(RefinementError, match="can not be converted"):
        refine(schema.dict({...: ...}), refine.dict({"a": object()}))


def test_patch_dict_absent_key_cannot_receive_value():
    current = refine(
        schema.dict({optional("a"): schema.int}),
        refine.dict({"a": refine.absent}),
    )

    with raises(RefinementError, match="forbidden by the base schema"):
        refine(current, refine.dict({"a": schema.int}))


def test_patch_dict_nested_plain_dict_supports_absent():
    current = schema.dict({
        "a": schema.dict({optional("b"): schema.int}),
    })

    res = refine(current, refine.dict({"a": {"b": refine.absent}}))

    nested = res.props.keys["a"][0]
    assert nested.props.keys["b"] == (schema.int, optional.absent)


def test_patch_dict_nested_plain_dict_supports_required():
    current = schema.dict({
        "a": schema.dict({optional("b"): schema.int}),
    })

    assert refine(current, refine.dict({"a": {"b": refine.required}})) == schema.dict({
        "a": schema.dict({"b": schema.int}),
    })


def test_patch_dict_wildcard_can_be_kept_on_wildcard_base():
    current = schema.dict({...: ...})

    assert refine(current, refine.dict({...: ...})) == current


def test_patch_dict_wildcard_can_be_removed_on_wildcard_base():
    current = schema.dict({...: ...})

    assert refine(current, refine.dict({...: refine.absent})) == schema.dict({})
