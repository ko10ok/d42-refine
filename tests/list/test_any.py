from d42 import schema

from d42_refine import refine


def test_list_any_branch_splitting():
    narrow = schema.any(
        schema.list([schema.int(1)]),
        schema.list([schema.int(2)]),
    )

    assert refine(schema.list(schema.int), narrow) == narrow
