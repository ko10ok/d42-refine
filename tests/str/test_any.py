from d42 import schema

from d42_refine import refine


def test_str_any_branch_splitting():
    narrow = schema.any(schema.str("3"), schema.str("4"))

    assert refine(schema.str.len(1, 5), narrow) == narrow
