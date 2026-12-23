from d42 import schema

from d42_refine import is_refinement, refine


def test_is_refinement_valid_schema():
    current = schema.sdict({"id": schema.int.min(1)})
    narrow = schema.sdict({"id": schema.int.min(2)})

    assert is_refinement(current, narrow) is True


def test_is_refinement_invalid_schema():
    current = schema.sdict({"id": schema.int.min(1)})
    narrow = schema.sdict({"id": schema.int.min(0)})

    assert is_refinement(current, narrow) is False


def test_is_refinement_accepts_valid_patch():
    current = schema.sdict({"id": schema.int.min(1)})
    patch_schema = refine.sdict({"id": refine.int.min(2)})

    assert is_refinement(current, patch_schema) is True


def test_is_refinement_rejects_invalid_patch():
    current = schema.sdict({"id": schema.int.min(1)})
    patch_schema = refine.sdict({"id": refine.int.min(0)})

    assert is_refinement(current, patch_schema) is False
