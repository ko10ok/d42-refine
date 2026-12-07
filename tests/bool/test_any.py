from d42 import schema

from d42_refine import refine


def test_bool_any_branch_splitting():
    narrow = schema.any(schema.bool(True), schema.bool(False))

    assert refine(schema.bool, narrow) == narrow
