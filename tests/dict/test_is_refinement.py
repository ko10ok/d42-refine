from d42 import schema

from d42_refine import is_refinement, patch


def test_is_refinement_accepts_valid_patch():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(5),
    })

    assert is_refinement(current, patch_schema)


def test_is_refinement_rejects_invalid_patch():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = patch.dict({
        "id": patch.int.max(20),
    })

    assert not is_refinement(current, patch_schema)
