from d42 import schema

from d42_refine import refine


def test_bytes_any_branch_splitting():
    narrow = schema.any(schema.bytes(b"a"), schema.bytes(b"b"))

    assert refine(schema.bytes.len(1, 2), narrow) == narrow
