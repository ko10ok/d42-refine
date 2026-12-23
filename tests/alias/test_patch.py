from d42 import schema

from d42_refine import refine


def test_alias_patch_preserves_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert refine(current, refine.int.max(5)) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_alias_patch_argument_preserves_current_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert refine(current, refine.alias("PatchAlias", refine.int.max(5))) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_alias_patch_inside_dict_preserves_alias_name():
    current = schema.dict({
        "id": schema.alias("UserId", schema.int.min(1).max(10)),
        "name": schema.str,
    })
    patch_schema = refine.dict({
        "id": refine.int.max(5),
    })

    assert refine(current, patch_schema) == schema.dict({
        "id": schema.alias("UserId", schema.int.min(1).max(5)),
        "name": schema.str,
    })


def test_alias_patch_inside_any_preserves_alias_name():
    current = schema.any(
        schema.alias("UserId", schema.int.min(1).max(10)),
        schema.str,
    )

    res = refine(current, refine.any(refine.int.max(5)))

    assert res == schema.alias("UserId", schema.int.min(1).max(5))
