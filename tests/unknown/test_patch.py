from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine

from .test_refine import other_unknown, unknown


def test_unknown_schema_identical_patch_is_accepted():
    current = unknown(1)

    assert refine(current, refine.custom(unknown(1))) == current


def test_unknown_schema_partial_patch_is_rejected():
    current = unknown(1)

    with raises(RefinementError):
        refine(current, refine.custom(unknown(2)))


def test_unknown_schema_patch_with_different_type_is_rejected():
    current = unknown(1)

    with raises(RefinementError):
        refine(current, refine.custom(other_unknown(1)))


def test_unknown_schema_patch_with_known_schema_is_rejected():
    current = unknown(1)

    with raises(RefinementError):
        refine(current, refine.int)
    with raises(RefinementError):
        refine(schema.int, refine.custom(unknown(1)))
