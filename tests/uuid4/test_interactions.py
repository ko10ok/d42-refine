from uuid import UUID

from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine

UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")


def test_uuid4_refine_does_not_mix_with_str():
    with raises(RefinementError):
        refine(schema.uuid4, schema.str)
    with raises(RefinementError):
        refine(schema.str, schema.uuid4(UUID_VALUE))


def test_uuid4_patch_does_not_mix_with_str():
    with raises(RefinementError):
        refine(schema.uuid4, patch.str)
    with raises(RefinementError):
        refine(schema.str, patch.uuid4)


def test_uuid4_refines_with_any_branch():
    narrow = schema.any(schema.uuid4(UUID_VALUE))

    assert refine(schema.uuid4, narrow) == schema.uuid4(UUID_VALUE)


def test_uuid4_refines_with_alias():
    narrow = schema.alias("Id", schema.uuid4(UUID_VALUE))

    assert refine(schema.uuid4, narrow) == schema.uuid4(UUID_VALUE)
