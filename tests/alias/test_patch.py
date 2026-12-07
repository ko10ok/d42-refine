from d42 import schema

from d42_refine import complete, patch, refine


def test_alias_patch_preserves_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert refine(current, patch.int.max(5)) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_alias_patch_argument_preserves_current_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert refine(current, patch.alias("PatchAlias", patch.int.max(5))) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_complete_preserves_alias_name():
    current = schema.alias("UserId", schema.int.min(1).max(10))

    assert complete(current, patch.int.max(5)) == schema.alias(
        "UserId",
        schema.int.min(1).max(5),
    )


def test_alias_patch_inside_dict_preserves_alias_name():
    current = schema.dict({
        "id": schema.alias("UserId", schema.int.min(1).max(10)),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(5),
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

    res = refine(current, patch.any(patch.int.max(5)))

    assert res == schema.alias("UserId", schema.int.min(1).max(5))
