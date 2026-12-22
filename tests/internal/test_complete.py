from typing import Any

import pytest
from d42 import schema
from d42.declaration import Props, Schema
from d42.declaration.types import StrProps, StrSchema
from pytest import raises

from d42_refine import MultipleConditionsSchema, RefinementError, patch, refine
from d42_refine._patcher import complete


def test_complete_requires_a_schema_as_current():
    with raises(TypeError):
        complete(1, schema.int)


def test_complete_identity_patch_returns_current():
    current = schema.int.min(1)

    assert complete(current, patch.as_is) == current


def test_complete_rejects_plain_data_patch():
    with raises(RefinementError):
        complete(schema.int, 5)


def test_complete_alias_patch_over_plain_current():
    assert complete(schema.int.min(1), patch.alias("B", schema.int.min(2))) == schema.alias(
        "B", schema.int.min(2),
    )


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


def test_complete_type_over_empty_fixed_list():
    assert complete(schema.list([]), patch.list(schema.int)) == schema.list(schema.int)


@pytest.mark.parametrize("base", [
    schema.list([..., schema.int]),
    schema.list([..., schema.int, ...]),
])
def test_complete_replaces_unmatched_tail_or_body_element(base: Any):
    res = complete(base, patch.list([schema.str]))

    assert res == schema.list([schema.str])


def test_complete_pattern_conflicts_with_length():
    with raises(RefinementError, match="pattern can not be combined"):
        complete(schema.str, StrSchema(StrProps().update(pattern="a", len=2)))


def test_complete_combine_with_patch():
    current = refine.every(schema.int.min(1), schema.int.max(10))

    res = complete(current, patch.int(5))

    assert isinstance(res, MultipleConditionsSchema)
    assert res == refine.every(schema.int(5).min(1), schema.int(5).max(10))


def test_complete_plain_base_with_combine_of_patches():
    res = complete(schema.int, refine.every(patch.int.min(1), patch.int.max(10)))

    assert isinstance(res, MultipleConditionsSchema)
    assert res == refine.every(schema.int.min(1), schema.int.max(10))


def test_complete_combine_with_combine_flattens():
    current = refine.every(schema.str.len(3), schema.str.contains("a"))
    patch_combine = refine.every(schema.str.contains("b"), schema.str.contains("c"))

    res = complete(current, patch_combine)

    assert len(res.props.types) == 4
