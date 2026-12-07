from typing import Any

from d42 import optional, schema, validate
from d42.declaration import Props, Schema
from d42.declaration.errors import DeclarationError
from d42.substitution import substitute
from pytest import raises

from d42_refine import (
    Patch,
    PatchConstructionError,
    RefinementError,
    Refiner,
    complete,
    patch,
    refine,
)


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


def test_patch_dict_inherits_omitted_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(5),
    })

    assert refine(current, patch_schema) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_schema_dict_as_is_expansion_for_several_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
        "email": schema.str,
    })
    narrow = schema.dict({
        **patch.as_is("name", "email"),
        "id": schema.int.min(1).max(5),
    })

    assert refine(current, narrow) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
        "email": schema.str,
    })


def test_schema_dict_keep_all_as_is():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    narrow = schema.dict({
        **patch.as_is,
        "id": schema.int.min(1).max(5),
    })

    assert refine(current, narrow) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_patch_dict_rejects_as_is():
    with raises(ValueError, match="does nothing"):
        patch.dict({"id": patch.as_is})


def test_patch_list_supports_positional_as_is():
    current = schema.list([schema.int, schema.str, schema.int])
    patch_schema = patch.list([
        patch.as_is,
        schema.str.len(1, 5),
        patch.as_is,
    ])

    assert refine(current, patch_schema) == schema.list([
        schema.int,
        schema.str.len(1, 5),
        schema.int,
    ])


def test_as_is_duplicate_key_error():
    with raises((RefinementError, ValueError)):
        patch.as_is("id", "id")


def test_as_is_outside_supported_position_error():
    with raises((TypeError, RefinementError)):
        refine(schema.int, patch.as_is)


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


class _Visitor:
    def __init__(self) -> None:
        self.calls = []

    def visit(self, schema: Any, **kwargs: Any) -> str:
        self.calls.append(schema)
        return "visited"


def test_as_is_marker_supports_keys_and_item_access():
    assert patch.as_is.keys() == (patch.as_is.keys()[0],)

    all_keys = patch.as_is.keys()[0]
    assert patch.as_is[all_keys] is patch.as_is
    with raises(KeyError):
        patch.as_is["id"]


def test_as_is_marker_accepts_visitor():
    visitor = _Visitor()

    assert patch.as_is.__accept__(visitor) == "visited"
    assert visitor.calls == [patch.as_is]


def test_absent_marker_requires_visitor():
    with raises(PatchConstructionError):
        patch.absent.__accept__(object())


def test_absent_marker_accepts_visitor_and_is_representable():
    visitor = _Visitor()

    assert patch.absent.__accept__(visitor) == "visited"
    assert visitor.calls == [patch.absent]
    assert patch.absent.__d42_represent__(object()) == "patch.absent"
    assert repr(patch.absent) == "patch.absent"


def test_required_marker_requires_visitor():
    with raises(PatchConstructionError):
        patch.required.__accept__(object())


def test_required_marker_accepts_visitor_and_is_representable():
    visitor = _Visitor()

    assert patch.required.__accept__(visitor) == "visited"
    assert visitor.calls == [patch.required]
    assert patch.required.__d42_represent__(object()) == "patch.required"
    assert repr(patch.required) == "patch.required"


def test_patch_dict_rejects_all_keys_marker():
    with raises(PatchConstructionError):
        patch.dict({**patch.as_is})


def test_patch_dict_rejects_as_is_wildcard():
    with raises(PatchConstructionError):
        patch.dict({...: patch.as_is})


def test_patch_dict_rejects_required_wildcard():
    with raises(PatchConstructionError):
        patch.dict({...: patch.required})


def test_patch_dict_rejects_unsupported_wildcard():
    with raises(PatchConstructionError):
        patch.dict({...: patch.int})


def test_patch_dict_rejects_duplicate_keys():
    with raises(PatchConstructionError):
        patch.dict({"id": patch.int, optional("id"): patch.str})


def test_patch_dict_rejects_ellipsis_value():
    with raises(PatchConstructionError):
        patch.dict({"id": ...})


def test_patch_list_supports_all_as_is_length():
    current = schema.str.len(1, 5)

    assert refine(current, patch.str.len(patch.as_is, patch.as_is)) == current


def test_patch_len_is_not_supported_for_bool():
    with raises(AttributeError):
        patch.bool.len(1)


def test_patch_min_len_is_not_supported_for_int():
    with raises(AttributeError):
        patch.int.min_len(1)


def test_patch_max_len_is_not_supported_for_int():
    with raises(AttributeError):
        patch.int.max_len(1)


def test_patch_min_len_rejects_non_int():
    with raises(DeclarationError):
        patch.str.min_len("1")


def test_patch_attribute_returns_non_schema_value():
    assert patch.int.props == schema.int.props


def test_patch_call_requires_schema_result():
    class NonSchemaSchema(Schema[Props]):
        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            return 1

        def __d42_represent__(self, representor: Any, **kwargs: Any) -> str:
            return "non-schema"

    with raises(TypeError):
        patch.custom(NonSchemaSchema())()


def test_substitute_strips_nested_patches_in_dict_and_list():
    result = substitute(patch.dict({"items": patch.list([patch.int])}), {
        "items": [1],
    })

    assert isinstance(result, Patch)


def test_substitute_strips_patches_when_dict_or_list_has_no_elements():
    assert isinstance(substitute(patch.dict, {"id": 1}), Patch)
    assert isinstance(substitute(patch.list, [1]), Patch)


def test_as_is_and_all_keys_repr():
    assert repr(patch.as_is) == "patch.as_is"
    assert repr(patch.as_is.keys()[0]) == "patch.as_is"


def test_strip_nested_patches_returns_schemas_without_keys_or_elements():
    from d42_refine._patch import _strip_nested_patches

    assert _strip_nested_patches(schema.dict) == schema.dict
    assert _strip_nested_patches(schema.list) == schema.list


def test_patch_list_rejects_ellipsis_in_the_middle():
    with raises(PatchConstructionError, match="first or last"):
        patch.list([schema.int, ..., schema.int])


def test_patch_alias_accepts_patch_type():
    result = patch.alias("X", patch.int.min(1))

    assert isinstance(result, Patch)


def test_complete_requires_a_schema_as_current():
    with raises(TypeError):
        complete(1, patch.int)


def test_complete_with_as_is_returns_current():
    current = schema.int.min(1)

    assert complete(current, patch.as_is) == current


def test_complete_rejects_plain_data_patch():
    with raises(RefinementError):
        complete(schema.int, 5)


def test_complete_alias_patch_over_alias_current():
    current = schema.alias("A", schema.int.min(1))

    assert complete(current, patch.alias("B", schema.int.min(2))) == schema.alias(
        "A", schema.int.min(2),
    )


def test_complete_alias_patch_over_plain_current():
    assert complete(schema.int.min(1), patch.alias("B", schema.int.min(2))) == schema.alias(
        "B", schema.int.min(2),
    )


def test_complete_any_with_any_returns_current():
    assert complete(schema.any, patch.any) == schema.any


def test_complete_int_with_any_value_patch_error():
    with raises(RefinementError):
        complete(schema.int, patch.any)


def test_refiner_applies_patch_directly():
    refiner = Refiner()

    res = refiner.refine(schema.int.min(1).max(10), patch.int.min(2))

    assert res == schema.int.min(2).max(10)


def test_complete_uses_patch_hook_without_validate_hook():
    class PatchOnlySchema(Schema[Props]):
        def __d42_patch_props__(self, patch_props: Props) -> Props:
            return self.props.update(value=patch_props.get("value"))

        def __d42_represent__(self, representor: Any, **kwargs: Any) -> str:
            return "patch-only"

        def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
            return visitor.visit(self, **kwargs)

    current = PatchOnlySchema(Props().update(value=1))

    res = complete(current, PatchOnlySchema(Props().update(value=2)))

    assert res.props.get("value") == 2
