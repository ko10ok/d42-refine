from d42 import schema, validate
from pytest import raises

from d42_refine import RefinementError, complete, patch, refine


def test_patch_namespace_has_all_schema_types():
    assert patch.int is not None
    assert patch.float is not None
    assert patch.str is not None
    assert patch.bytes is not None
    assert patch.bool is not None
    assert patch.none is not None
    assert patch.date is not None
    assert patch.datetime is not None
    assert patch.uuid4 is not None
    assert patch.list is not None
    assert patch.dict is not None
    assert patch.any is not None


def test_patch_is_fluent_and_does_not_mutate_source():
    source = patch.str
    narrowed = source.len(1, 5).alphabet("abc")

    assert narrowed is not source
    assert refine(schema.str, source) == schema.str
    assert refine(schema.str, narrowed) == schema.str.len(1, 5).alphabet("abc")


def test_patch_supports_value_and_properties():
    value_patch = patch.str("abc").len(3).alphabet("abc")

    res = refine(schema.str, value_patch)

    assert not validate(res, "abc").has_errors()
    assert validate(res, "abd").has_errors()
    assert validate(res, "ab").has_errors()


def test_patch_list_supports_length_without_elements():
    assert refine(
        schema.list([schema.int, schema.str]),
        patch.list.len(2),
    ) == schema.list([schema.int, schema.str])


def test_patch_dict_supports_explicit_key_reuse():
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


def test_patch_dict_supports_as_is_expansion_for_several_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
        "email": schema.str,
    })
    patch_schema = patch.dict({
        **refine.as_is("name", "email"),
        "id": patch.int.max(5),
    })

    assert refine(current, patch_schema) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
        "email": schema.str,
    })


def test_patch_dict_supports_as_is_all():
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


def test_patch_list_supports_positional_as_is():
    current = schema.list([schema.int, schema.str, schema.int])
    patch_schema = patch.list([
        refine.as_is,
        schema.str.len(1, 5),
        refine.as_is,
    ])

    assert refine(current, patch_schema) == schema.list([
        schema.int,
        schema.str.len(1, 5),
        schema.int,
    ])


def test_as_is_unknown_dict_key_error():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError):
        refine(current, patch.dict({**refine.as_is("missing")}))


def test_as_is_duplicate_key_error():
    with raises((RefinementError, ValueError)):
        refine.as_is("id", "id")


def test_as_is_all_with_explicit_as_is_key_is_allowed():
    current = schema.dict({"id": schema.int})

    assert refine(current, patch.dict({
        **refine.as_is.all(),
        "id": refine.as_is,
    })) == current


def test_as_is_outside_supported_position_error():
    with raises((TypeError, RefinementError)):
        refine(schema.int, refine.as_is)


def test_patch_value_and_bounds_contradiction_is_declaration_error():
    with raises(Exception):
        patch.int(1).min(2)


def test_patch_empty_interval_is_checked_on_refine():
    with raises(RefinementError):
        refine(schema.str, patch.str.len(5, 3))


def test_complete_returns_an_ordinary_schema():
    current = schema.int.min(1).max(10)

    assert complete(current, patch.int.max(5)) == schema.int.min(1).max(5)
    assert refine(current, patch.int.max(5)) == complete(current, patch.int.max(5))
