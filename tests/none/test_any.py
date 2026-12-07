from d42 import schema

from d42_refine import refine


def test_none_any_branch_splitting():
    narrow = schema.any(schema.none, schema.none)

    assert refine(schema.none, narrow) == narrow
