from typing import Any

from d42 import schema
from d42.declaration import Props, Schema
from niltype import Nil, Nilable
from pytest import raises

from d42_refine import PatchConstructionError, RefinementError, refine


class BoxProps(Props):
    @property
    def min(self) -> Nilable[int]:
        return self.get("min")

    @property
    def max(self) -> Nilable[int]:
        return self.get("max")

    @property
    def value(self) -> Nilable[int]:
        return self.get("value")


class BoxSchema(Schema[BoxProps]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit(self, **kwargs)

    def __d42_patch_props__(self, patch_props: BoxProps) -> BoxProps:
        base_min = self.props.min
        base_max = self.props.max
        patch_min = patch_props.min
        patch_max = patch_props.max

        if patch_min is not Nil:
            if (base_min is not Nil) and (patch_min < base_min):
                raise RefinementError(f"min {patch_min!r} is lower than base min {base_min!r}")
            merged_min = patch_min
        else:
            merged_min = base_min

        if patch_max is not Nil:
            if (base_max is not Nil) and (patch_max > base_max):
                raise RefinementError(f"max {patch_max!r} is greater than base max {base_max!r}")
            merged_max = patch_max
        else:
            merged_max = base_max

        merged_value = patch_props.value
        if merged_value is Nil:
            merged_value = self.props.value

        return self.props.update(min=merged_min, max=merged_max, value=merged_value)

    def __d42_validate_props__(self, props: BoxProps) -> None:
        if (props.min is not Nil) and (props.max is not Nil) and (props.min > props.max):
            raise RefinementError("box range is empty")

        if props.value is not Nil:
            if (props.min is not Nil) and (props.value < props.min):
                raise RefinementError("box value is lower than min")
            if (props.max is not Nil) and (props.value > props.max):
                raise RefinementError("box value is greater than max")


def box(*, min: Nilable[int] = Nil, max: Nilable[int] = Nil,
        value: Nilable[int] = Nil) -> BoxSchema:
    props = BoxProps().update(min=min, max=max, value=value)
    return BoxSchema(props)


def test_custom_schema_patch_hook_merges_props():
    current = box(min=1, max=10)

    res = refine(current, refine.custom(box(min=5)))

    assert res == box(min=5, max=10)


def test_custom_schema_patch_hook_keeps_unspecified_props():
    current = box(min=1, max=10)

    res = refine(current, refine.custom(box(max=5)))

    assert res == box(min=1, max=5)


def test_custom_schema_patch_hook_rejects_widening():
    current = box(min=1, max=10)

    with raises(RefinementError):
        refine(current, refine.custom(box(min=0)))

    with raises(RefinementError):
        refine(current, refine.custom(box(max=11)))


def test_custom_schema_validate_hook_rejects_empty_range():
    current = box(min=1, max=10)

    with raises(RefinementError):
        refine(current, refine.custom(box(min=6, max=5)))


def test_custom_schema_validate_hook_rejects_value_outside_range():
    current = box(min=1, max=10)

    with raises(RefinementError):
        refine(current, refine.custom(box(value=11)))


def test_custom_schema_patch_keeps_fixed_value():
    current = box(min=1, max=10, value=5)

    res = refine(current, refine.custom(box(min=2, max=8)))

    assert res == box(min=2, max=8, value=5)


def test_custom_schema_refine_protocol_is_still_supported():
    class EvenBoxSchema(BoxSchema):
        def __d42_refine__(self, refiner: Any, *, narrow: Any, path: Any) -> "EvenBoxSchema":
            if not isinstance(narrow, EvenBoxSchema):
                raise RefinementError("EvenBoxSchema can only be refined with EvenBoxSchema")
            return EvenBoxSchema()

    assert refine(EvenBoxSchema(), EvenBoxSchema()) == EvenBoxSchema()


def test_patch_custom_requires_schema_instance():
    with raises(PatchConstructionError):
        refine.custom(object())


def test_patch_custom_supports_nested_custom_patch():
    current = box(min=1, max=10)
    inner_patch = refine.custom(box(min=5))

    assert refine(current, inner_patch) == box(min=5, max=10)


def test_custom_patch_percent_works_without_global_substitution():
    current = box(min=1, max=10)

    assert not refine.is_global_schema_substitution_enabled()
    res = current % refine.custom(box(min=5))
    assert res == box(min=5, max=10)
    assert not refine.is_global_schema_substitution_enabled()


def test_custom_patch_nested_in_raw_data_percent_works_without_global():
    current = schema.dict({"box": box(min=1, max=10)})

    assert not refine.is_global_schema_substitution_enabled()
    res = current % {"box": refine.custom(box(min=5))}
    assert res == schema.dict({"box": box(min=5, max=10)})
    assert not refine.is_global_schema_substitution_enabled()
