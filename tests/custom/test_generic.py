from typing import Any, List

import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.declaration import Props, Schema
from d42.declaration.types import DictSchema, ListProps, ListSchema
from niltype import Nil, Nilable
from pytest import raises
from th import PathHolder

from d42_refine import PatchConstructionError, RefinementError, make_refinement_error, refine


class ValueProps(Props):
    @property
    def value(self) -> Nilable[int]:
        return self.get("value")


def value_props(value: Nilable[int] = Nil) -> ValueProps:
    return ValueProps().update(value=value)


class OpaqueSchema(Schema[ValueProps]):
    """Custom schema with a visitor that Refiner does not know about."""

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit_opaque(self, **kwargs)


class DefaultAcceptSchema(Schema[ValueProps]):
    """Custom schema that uses the default Schema.__accept__ -> Refiner.visit."""


class BrokenAcceptSchema(Schema[ValueProps]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        raise AttributeError("boom")


class RefinableSchema(OpaqueSchema):
    def __d42_refine__(self, refiner: Any, *, narrow: Any, path: PathHolder) -> "RefinableSchema":
        if not isinstance(narrow, RefinableSchema):
            raise make_refinement_error(path, "RefinableSchema expected")
        return RefinableSchema(value_props(99))


class ListLikeSchema(Schema[Props]):
    """Non-ListSchema type that knows how to refine a list base."""

    calls: List[PathHolder] = []

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit_list_like(self, **kwargs)

    def __d42_refine_base__(self, refiner: Any, *, base: Any,
                            path: PathHolder) -> Any:
        ListLikeSchema.calls.append(path)
        if not isinstance(base, ListSchema):
            raise make_refinement_error(path, "ListLikeSchema can not refine a non-list")
        return schema.list([schema.int.min(1)])


class BaseProtocolSchema(Schema[ValueProps]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit_base_protocol(self, **kwargs)

    def __d42_refine__(self, refiner: Any, *, narrow: Any,
                       path: PathHolder) -> "BaseProtocolSchema":
        return BaseProtocolSchema(value_props(100))


class NarrowProtocolSchema(Schema[ValueProps]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit_narrow_protocol(self, **kwargs)

    def __d42_refine_base__(self, refiner: Any, *, base: Any, path: PathHolder) -> Any:
        raise AssertionError("narrow hook must not be called when base has __d42_refine__")


class PatchHookSchema(Schema[ValueProps]):
    def __d42_patch__(self, patcher: Any, patch: Any, path: PathHolder) -> "PatchHookSchema":
        if not isinstance(patch, PatchHookSchema):
            raise make_refinement_error(path, "PatchHookSchema can not be patched")
        return PatchHookSchema(self.props.update(value=patch.props.value + 100))


class PropsHookSchema(Schema[ValueProps]):
    def __d42_patch_props__(self, patch_props: ValueProps) -> ValueProps:
        return self.props.update(value=patch_props.value)


class BothHooksSchema(Schema[ValueProps]):
    def __d42_patch_props__(self, patch_props: ValueProps) -> ValueProps:
        raise AssertionError("__d42_patch_props__ must not be called")

    def __d42_patch__(self, patcher: Any, patch: Any, path: PathHolder) -> "BothHooksSchema":
        return BothHooksSchema(self.props.update(value=7))


class FailingPatchHookSchema(Schema[ValueProps]):
    def __d42_patch__(self, patcher: Any, patch: Any, path: PathHolder) -> Any:
        raise make_refinement_error(path, "patch hook failed")


class CustomListSchema(ListSchema):
    """List-like custom schema that must work through inherited visitors."""


# Universal equality


def test_opaque_equal_schema_is_noop():
    with given:
        base = OpaqueSchema(value_props(1))
        narrow = OpaqueSchema(value_props(1))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == base


def test_opaque_equal_schema_nested_in_dict():
    with given:
        base = schema.dict({"x": OpaqueSchema(value_props(1))})
        narrow = schema.dict({"x": OpaqueSchema(value_props(1))})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == base


def test_opaque_equal_schema_nested_in_list():
    with given:
        base = schema.list([OpaqueSchema(value_props(1))])
        narrow = schema.list([OpaqueSchema(value_props(1))])

    with when:
        res = refine(base, narrow)

    with then:
        assert res == base


def test_default_accept_equal_schema_is_still_noop():
    with given:
        base = DefaultAcceptSchema(value_props(1))

    with when:
        res = refine(base, DefaultAcceptSchema(value_props(1)))

    with then:
        assert res == base


# Unknown visitor


def test_opaque_different_props_raise_refinement_error():
    with given:
        base = OpaqueSchema(value_props(1))
        narrow = OpaqueSchema(value_props(2))

    with when, raises(RefinementError) as exception:
        refine(base, narrow)

    with then:
        assert str(exception.value).startswith("$")


def test_opaque_different_classes_raise_refinement_error():
    with given:
        base = OpaqueSchema(value_props(1))
        narrow = DefaultAcceptSchema(value_props(1))

    with when, raises(RefinementError):
        refine(base, narrow)


def test_opaque_nested_error_has_key_path():
    with given:
        base = schema.dict({"x": OpaqueSchema(value_props(1))})
        narrow = schema.dict({"x": OpaqueSchema(value_props(2))})

    with when, raises(RefinementError) as exception:
        refine(base, narrow)

    with then:
        assert "x" in str(exception.value)


def test_opaque_unrelated_attribute_error_is_not_masked():
    with given:
        base = BrokenAcceptSchema(value_props(1))
        narrow = BrokenAcceptSchema(value_props(2))

    with when, raises(AttributeError) as exception:
        refine(base, narrow)

    with then:
        assert "boom" in str(exception.value)


# Existing refinement hooks


def test_refine_hook_takes_precedence_over_equality():
    with given:
        base = RefinableSchema(value_props(1))

    with when:
        res = refine(base, RefinableSchema(value_props(1)))

    with then:
        assert res == RefinableSchema(value_props(99))


def test_refine_hook_handles_different_props():
    with given:
        base = RefinableSchema(value_props(1))

    with when:
        res = refine(base, RefinableSchema(value_props(2)))

    with then:
        assert res == RefinableSchema(value_props(99))


def test_narrow_refine_base_hook_is_used():
    with given:
        base = schema.list([schema.int])
        narrow = ListLikeSchema()
        ListLikeSchema.calls.clear()

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list([schema.int.min(1)])
        assert len(ListLikeSchema.calls) == 1


def test_narrow_refine_base_hook_error_has_nested_path():
    with given:
        base = schema.dict({"items": schema.int})
        narrow = schema.dict({"items": ListLikeSchema()})

    with when, raises(RefinementError) as exception:
        refine(base, narrow)

    with then:
        assert "$['items']" in str(exception.value)


def test_base_refine_hook_precedes_narrow_hook():
    with given:
        base = BaseProtocolSchema(value_props(1))
        narrow = NarrowProtocolSchema(value_props(1))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == BaseProtocolSchema(value_props(100))


# Custom patches


def test_identical_custom_patch_is_noop():
    with given:
        base = OpaqueSchema(value_props(1))

    with when:
        res = refine(base, refine.custom(OpaqueSchema(value_props(1))))

    with then:
        assert res == base


def test_partial_custom_patch_without_hooks_raises():
    with given:
        base = OpaqueSchema(value_props(1))

    with when, raises(RefinementError):
        refine(base, refine.custom(OpaqueSchema(value_props(2))))


def test_custom_patch_props_hook_works():
    with given:
        base = PropsHookSchema(value_props(1))

    with when:
        res = refine(base, refine.custom(PropsHookSchema(value_props(5))))

    with then:
        assert res == PropsHookSchema(value_props(5))


def test_custom_patch_schema_hook_is_used():
    with given:
        base = PatchHookSchema(value_props(1))

    with when:
        res = refine(base, refine.custom(PatchHookSchema(value_props(2))))

    with then:
        assert res == PatchHookSchema(value_props(102))


def test_custom_patch_schema_hook_precedes_props_hook():
    with given:
        base = BothHooksSchema(value_props(1))

    with when:
        res = refine(base, refine.custom(BothHooksSchema(value_props(2))))

    with then:
        assert res == BothHooksSchema(value_props(7))


def test_custom_patch_schema_hook_error_is_propagated():
    with given:
        base = schema.dict({"x": FailingPatchHookSchema(value_props(1))})
        narrow = refine.dict({"x": refine.custom(FailingPatchHookSchema(value_props(2)))})

    with when, raises(RefinementError) as exception:
        refine(base, narrow)

    with then:
        assert "$['x']: patch hook failed" in str(exception.value)


def test_patch_custom_is_idempotent_for_patch():
    with given:
        base = OpaqueSchema(value_props(1))
        custom_patch = refine.custom(base)

    with when:
        res = refine.custom(custom_patch)

    with then:
        assert res is custom_patch


def test_patch_custom_rejects_non_schema():
    with when, raises(PatchConstructionError):
        refine.custom(object())


# Raw data preparation hook


def test_custom_prepare_data_hook_is_used():
    with given:
        calls: List[Any] = []

        class WrappedDictSchema(DictSchema):
            def __d42_prepare_data__(self, data: Any) -> Any:
                calls.append(data)
                return {"value": data}

        base = WrappedDictSchema(schema.dict({"value": schema.int}).props)

    with when:
        res = refine(base, 5)

    with then:
        assert calls == [5]
        assert res == WrappedDictSchema(schema.dict({"value": schema.int(5)}).props)


def test_custom_prepare_data_hook_is_not_called_for_schema():
    with given:
        calls: List[Any] = []

        class WrappedDictSchema(DictSchema):
            def __d42_prepare_data__(self, data: Any) -> Any:
                calls.append(data)
                return data

        base = WrappedDictSchema(schema.dict({}).props)

    with when:
        refine(base, schema.dict({}))

    with then:
        assert calls == []


def test_custom_prepare_data_hook_nested():
    with given:
        class WrappedDictSchema(DictSchema):
            def __d42_prepare_data__(self, data: Any) -> Any:
                return {"value": data}

        wrapped = WrappedDictSchema(schema.dict({"value": schema.int}).props)
        base = schema.dict({"outer": wrapped})

    with when:
        res = refine(base, {"outer": 5})

    with then:
        assert res == schema.dict({
            "outer": WrappedDictSchema(schema.dict({"value": schema.int(5)}).props),
        })


# any schemas


def test_any_base_accepts_custom_schema():
    with when:
        res = refine(schema.any, OpaqueSchema(value_props(1)))

    with then:
        assert res == OpaqueSchema(value_props(1))


def test_custom_schema_accepts_any_with_same_branch():
    with given:
        narrow = schema.any(OpaqueSchema(value_props(1)))

    with when:
        res = refine(OpaqueSchema(value_props(1)), narrow)

    with then:
        assert res == OpaqueSchema(value_props(1))


def test_any_with_custom_branch_accepts_custom_schema():
    with given:
        base = schema.any(OpaqueSchema(value_props(1)))

    with when:
        res = refine(base, OpaqueSchema(value_props(1)))

    with then:
        assert res == OpaqueSchema(value_props(1))


def test_any_to_any_with_custom_branches():
    with given:
        base = schema.any(OpaqueSchema(value_props(1)))
        narrow = schema.any(OpaqueSchema(value_props(1)))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == OpaqueSchema(value_props(1))


def test_any_branch_mismatch_raises_refinement_error():
    with given:
        base = schema.any(OpaqueSchema(value_props(1)))

    with when, raises(RefinementError):
        refine(base, OpaqueSchema(value_props(2)))


# Lists with custom schemas


def test_list_accepts_custom_element_schema():
    with given:
        narrow = schema.list([OpaqueSchema(value_props(1))])

    with when:
        res = refine(schema.list, narrow)

    with then:
        assert res == narrow


def test_list_equal_custom_elements_is_noop():
    with given:
        base = schema.list([OpaqueSchema(value_props(1))])

    with when:
        res = refine(base, schema.list([OpaqueSchema(value_props(1))]))

    with then:
        assert res == base


def test_list_custom_element_refine_hook_is_used():
    with given:
        base = schema.list([RefinableSchema(value_props(1))])

    with when:
        res = refine(base, schema.list([RefinableSchema(value_props(2))]))

    with then:
        assert res == schema.list([RefinableSchema(value_props(99))])


def test_list_opaque_element_error_has_index():
    with given:
        base = schema.list([OpaqueSchema(value_props(1))])

    with when, raises(RefinementError) as exception:
        refine(base, schema.list([OpaqueSchema(value_props(2))]))

    with then:
        assert "[0]" in str(exception.value)


def test_custom_list_subclass_refines_as_base_and_narrow():
    with given:
        base = CustomListSchema(ListProps().update(elements=[schema.int]))
        narrow = CustomListSchema(ListProps().update(elements=[schema.int.min(1)]))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == narrow


def test_non_list_schema_as_list_narrow_raises():
    with when, raises(RefinementError):
        refine(schema.list([schema.int]), OpaqueSchema(value_props(1)))


def test_list_data_refines_custom_element_schema():
    with given:
        base = schema.list([RefinableSchema(value_props(1))])

    with when:
        res = refine(base, [RefinableSchema(value_props(2))])

    with then:
        assert res == schema.list([RefinableSchema(value_props(99))])


# Builtin regression smoke


@pytest.mark.parametrize(("base", "narrow", "expected"), [
    (schema.int, schema.int.min(1), schema.int.min(1)),
    (schema.int, schema.int(5), schema.int(5)),
    (schema.str, schema.str.len(2), schema.str.len(2)),
    (schema.list([schema.int]), schema.list([schema.int.min(1)]),
     schema.list([schema.int.min(1)])),
    (schema.dict({"x": schema.int}), schema.dict({"x": schema.int.min(1)}),
     schema.dict({"x": schema.int.min(1)})),
    (schema.any, schema.int, schema.int),
])
def test_builtin_refinement_still_works(base: Any, narrow: Any, expected: Any) -> None:
    with when:
        res = refine(base, narrow)

    with then:
        assert res == expected


def test_opaque_refine_does_not_mutate_inputs():
    base = OpaqueSchema(value_props(1))
    narrow = OpaqueSchema(value_props(1))

    res = refine(base, narrow)

    assert base == OpaqueSchema(value_props(1))
    assert narrow == OpaqueSchema(value_props(1))
    assert res == OpaqueSchema(value_props(1))


def test_refine_hook_inside_patch_percent_works_without_global():
    base = schema.dict({"x": RefinableSchema(value_props(1))})
    narrow = refine.dict({"x": RefinableSchema(value_props(2))})

    assert not refine.is_global_schema_substitution_enabled()
    res = base % narrow
    assert res == schema.dict({"x": RefinableSchema(value_props(99))})
    assert not refine.is_global_schema_substitution_enabled()


def test_patch_hook_inside_patch_percent_works_without_global():
    base = schema.dict({"x": PatchHookSchema(value_props(1))})
    narrow = refine.dict({"x": refine.custom(PatchHookSchema(value_props(2)))})

    assert not refine.is_global_schema_substitution_enabled()
    res = base % narrow
    assert res == schema.dict({"x": PatchHookSchema(value_props(102))})
    assert not refine.is_global_schema_substitution_enabled()
