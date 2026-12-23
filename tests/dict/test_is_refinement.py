from d42 import schema

from d42_refine import is_refinement, refine


def test_is_refinement_accepts_valid_patch():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = refine.dict({
        "id": refine.int.max(5),
    })

    assert is_refinement(current, patch_schema)


def test_is_refinement_rejects_invalid_patch():
    current = schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str,
    })
    patch_schema = refine.dict({
        "id": refine.int.max(20),
    })

    assert not is_refinement(current, patch_schema)
