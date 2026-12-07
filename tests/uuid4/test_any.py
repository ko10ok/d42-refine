from uuid import UUID

from d42 import schema

from d42_refine import refine

UUID_VALUE_1 = UUID("00000000-0000-4000-8000-000000000001")
UUID_VALUE_2 = UUID("00000000-0000-4000-8000-000000000002")


def test_uuid4_any_branch_splitting():
    narrow = schema.any(
        schema.uuid4(UUID_VALUE_1),
        schema.uuid4(UUID_VALUE_2),
    )

    assert refine(schema.uuid4, narrow) == narrow
