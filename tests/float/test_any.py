from d42 import schema

from d42_refine import refine


def test_float_any_branch_splitting():
    narrow = schema.any(schema.float(1.0), schema.float(2.0))

    assert refine(schema.float.min(0.0), narrow) == narrow
