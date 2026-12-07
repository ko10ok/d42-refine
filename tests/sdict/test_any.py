from d42 import schema

from d42_refine import refine


def test_sdict_any_branch_splitting():
    narrow = schema.any(
        schema.sdict({"id": schema.int(1)}),
        schema.sdict({"id": schema.int(2)}),
    )

    assert refine(schema.sdict({"id": schema.int}), narrow) == narrow
