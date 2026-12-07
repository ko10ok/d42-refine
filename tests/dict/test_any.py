from d42 import schema

from d42_refine import refine


def test_dict_any_branch_splitting():
    narrow = schema.any(
        schema.dict({"id": schema.int(1)}),
        schema.dict({"id": schema.int(2)}),
    )

    assert refine(schema.dict({"id": schema.int}), narrow) == narrow
