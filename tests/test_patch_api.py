from typing import Any

from d42 import optional, schema, validate
from d42.declaration import Props, Schema
from d42.declaration.errors import DeclarationError
from d42.substitution import substitute
from pytest import raises

from d42_refine import Patch, PatchConstructionError, RefinementError, Refiner, refine


def test_patch_namespace_is_removed():
    import d42_refine

    assert "patch" not in d42_refine.__all__
    assert not hasattr(d42_refine, "patch")


def test_operator_helpers_are_only_on_refine_namespace():
    import d42_refine

    for name in (
        "enable_global_schema_substitution",
        "disable_global_schema_substitution",
        "is_global_schema_substitution_enabled",
    ):
        assert name not in d42_refine.__all__
        assert not hasattr(d42_refine, name)


def test_refine_namespace_attributes_are_statically_visible():
    import inspect

    assert isinstance(inspect.getattr_static(refine, "every"), property)
    for name in (
        "enable_global_schema_substitution",
        "disable_global_schema_substitution",
        "is_global_schema_substitution_enabled",
    ):
        assert isinstance(inspect.getattr_static(refine, name), staticmethod)


def test_refine_namespace_has_all_schema_types():
    assert refine.int is not None
    assert refine.float is not None
    assert refine.str is not None
    assert refine.bytes is not None
    assert refine.bool is not None
    assert refine.none is not None
    assert refine.date is not None
    assert refine.datetime is not None
    assert refine.uuid4 is not None
    assert refine.list is not None
    assert refine.dict is not None
    assert refine.any is not None


def test_patch_is_fluent_and_does_not_mutate_source():
    source = refine.str
    narrowed = source.len(1, 5).alphabet("abc")

    assert narrowed is not source
    assert refine(schema.str, source) == schema.str
    assert refine(schema.str, narrowed) == schema.str.len(1, 5).alphabet("abc")


def test_patch_supports_value_and_properties():
    value_patch = refine.str("abc").len(3).alphabet("abc")

    res = refine(schema.str, value_patch)

    assert not validate(res, "abc").has_errors()
    assert validate(res, "abd").has_errors()
    assert validate(res, "ab").has_errors()


def test_patch_list_supports_length_without_elements():
    assert refine(
        schema.list([schema.int, schema.str]),
        refine.list.len(2),
    ) == schema.list([schema.int, schema.str])


def test_patch_dict_inherits_omitted_keys():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = refine.dict({
        "id": refine.int.max(5),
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
        **refine.as_is("name", "email"),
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
        **refine.as_is,
        "id": schema.int.min(1).max(5),
    })

    assert refine(current, narrow) == schema.dict({
        "id": schema.int.min(1).max(5),
        "name": schema.str,
    })


def test_patch_dict_rejects_as_is():
    with raises(ValueError, match="does nothing"):
        refine.dict({"id": refine.as_is})


def test_patch_list_supports_positional_as_is():
    current = schema.list([schema.int, schema.str, schema.int])
    patch_schema = refine.list([
        refine.as_is,
        schema.str.len(1, 5),
        refine.as_is,
    ])

    assert refine(current, patch_schema) == schema.list([
        schema.int,
        schema.str.len(1, 5),
        schema.int,
    ])


def test_as_is_duplicate_key_error():
    with raises(PatchConstructionError):
        refine.as_is("id", "id")


def test_as_is_outside_supported_position_error():
    with raises(RefinementError):
        refine(schema.int, refine.as_is)


def test_patch_value_and_bounds_contradiction_is_declaration_error():
    with raises(DeclarationError):
        refine.int(1).min(2)


def test_patch_empty_interval_is_checked_on_refine():
    with raises(RefinementError):
        refine(schema.str, refine.str.len(5, 3))


def test_refine_returns_an_ordinary_schema():
    current = schema.int.min(1).max(10)

    res = refine(current, refine.int.max(5))

    assert res == schema.int.min(1).max(5)
    assert isinstance(res, Schema)


class _Visitor:
    def __init__(self) -> None:
        self.calls = []

    def visit(self, schema: Any, **kwargs: Any) -> str:
        self.calls.append(schema)
        return "visited"


def test_as_is_marker_supports_keys_and_item_access():
    assert refine.as_is.keys() == (refine.as_is.keys()[0],)

    all_keys = refine.as_is.keys()[0]
    assert refine.as_is[all_keys] is refine.as_is
    with raises(KeyError):
        refine.as_is["id"]


def test_as_is_marker_accepts_visitor():
    visitor = _Visitor()

    assert refine.as_is.__accept__(visitor) == "visited"
    assert visitor.calls == [refine.as_is]


def test_absent_marker_requires_visitor():
    with raises(PatchConstructionError):
        refine.absent.__accept__(object())


def test_absent_marker_accepts_visitor_and_is_representable():
    visitor = _Visitor()

    assert refine.absent.__accept__(visitor) == "visited"
    assert visitor.calls == [refine.absent]
    assert refine.absent.__d42_represent__(object()) == "refine.absent"
    assert repr(refine.absent) == "refine.absent"


def test_required_marker_requires_visitor():
    with raises(PatchConstructionError):
        refine.required.__accept__(object())


def test_required_marker_accepts_visitor_and_is_representable():
    visitor = _Visitor()

    assert refine.required.__accept__(visitor) == "visited"
    assert visitor.calls == [refine.required]
    assert refine.required.__d42_represent__(object()) == "refine.required"
    assert repr(refine.required) == "refine.required"


def test_patch_dict_rejects_all_keys_marker():
    with raises(PatchConstructionError):
        refine.dict({**refine.as_is})


def test_patch_dict_rejects_as_is_wildcard():
    with raises(PatchConstructionError):
        refine.dict({...: refine.as_is})


def test_patch_dict_rejects_required_wildcard():
    with raises(PatchConstructionError):
        refine.dict({...: refine.required})


def test_patch_dict_rejects_unsupported_wildcard():
    with raises(PatchConstructionError):
        refine.dict({...: refine.int})


def test_patch_dict_rejects_duplicate_keys():
    with raises(PatchConstructionError):
        refine.dict({"id": refine.int, optional("id"): refine.str})


def test_patch_dict_rejects_ellipsis_value():
    with raises(PatchConstructionError):
        refine.dict({"id": ...})


def test_patch_str_supports_all_as_is_length():
    current = schema.str.len(1, 5)

    assert refine(current, refine.str.len(refine.as_is, refine.as_is)) == current


def test_patch_len_is_not_supported_for_bool():
    with raises(AttributeError):
        refine.bool.len(1)


def test_patch_min_len_is_not_supported_for_int():
    with raises(AttributeError):
        refine.int.min_len(1)


def test_patch_max_len_is_not_supported_for_int():
    with raises(AttributeError):
        refine.int.max_len(1)


def test_patch_min_len_rejects_non_int():
    with raises(DeclarationError):
        refine.str.min_len("1")


def test_patch_attribute_returns_non_schema_value():
    assert refine.int.props == schema.int.props


def test_patch_call_requires_schema_result():
    class NonSchemaSchema(Schema[Props]):
        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            return 1

        def __d42_represent__(self, representor: Any, **kwargs: Any) -> str:
            return "non-schema"

    with raises(TypeError):
        refine.custom(NonSchemaSchema())()


def test_substitute_strips_nested_patches_in_dict_and_list():
    result = substitute(refine.dict({"items": refine.list([refine.int])}), {
        "items": [1],
    })

    assert isinstance(result, Patch)


def test_substitute_strips_patches_when_dict_or_list_has_no_elements():
    assert isinstance(substitute(refine.dict, {"id": 1}), Patch)
    assert isinstance(substitute(refine.list, [1]), Patch)


def test_as_is_and_all_keys_repr():
    assert repr(refine.as_is) == "refine.as_is"
    assert repr(refine.as_is.keys()[0]) == "refine.as_is"


def test_strip_nested_patches_returns_schemas_without_keys_or_elements():
    from d42_refine._patch import _strip_nested_patches

    assert _strip_nested_patches(schema.dict) == schema.dict
    assert _strip_nested_patches(schema.list) == schema.list


def test_patch_list_rejects_ellipsis_in_the_middle():
    with raises(PatchConstructionError, match="first or last"):
        refine.list([schema.int, ..., schema.int])


def test_patch_alias_accepts_patch_type():
    result = refine.alias("X", refine.int.min(1))

    assert isinstance(result, Patch)


def test_refine_alias_patch_over_alias_current():
    current = schema.alias("A", schema.int.min(1))

    assert refine(current, refine.alias("B", schema.int.min(2))) == schema.alias(
        "A", schema.int.min(2),
    )


def test_refine_any_with_any_returns_current():
    assert refine(schema.any, refine.any) == schema.any


def test_refine_int_with_any_value_patch_error():
    with raises(RefinementError):
        refine(schema.int, refine.any)


def test_refiner_applies_patch_directly():
    refiner = Refiner()

    res = refiner.refine(schema.int.min(1).max(10), refine.int.min(2))

    assert res == schema.int.min(2).max(10)
