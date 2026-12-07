from uuid import UUID

from d42 import schema

from d42_refine import is_refinement

UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")
OTHER_UUID_VALUE = UUID("00000000-0000-4000-8000-000000000002")


def test_is_refinement_valid_refinement():
    assert is_refinement(schema.uuid4, schema.uuid4(UUID_VALUE)) is True


def test_is_refinement_invalid_refinement():
    current = schema.uuid4(UUID_VALUE)
    narrow = schema.uuid4(OTHER_UUID_VALUE)

    assert is_refinement(current, narrow) is False
