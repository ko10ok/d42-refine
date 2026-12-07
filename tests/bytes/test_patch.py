from typing import Any

import pytest
from d42 import schema, validate
from pytest import raises

from d42_refine import RefinementError, patch, refine


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (
        schema.bytes.len(1, 5),
        patch.bytes,
        schema.bytes.len(1, 5),
    ),
    (
        schema.bytes.len(1, 5),
        patch.bytes.len(1, 2),
        schema.bytes.len(1, 2),
    ),
    (
        schema.bytes.len(1, 5),
        patch.bytes.min_len(2).max_len(4),
        schema.bytes.len(2, 4),
    ),
])
def test_bytes_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.bytes.len(1, 5), patch.bytes.len(0, 2)),
    (schema.bytes.len(1, 5), patch.bytes.len(1, 6)),
    (schema.bytes.len(1, 5), patch.bytes.len(4, 2)),
    (schema.bytes(b"abc"), patch.bytes(b"abcd")),
])
def test_bytes_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)


def test_bytes_patch_partial_length_inherits_max():
    current = schema.bytes.len(1, 5)

    res = refine(current, patch.bytes.len(2, patch.as_is))

    assert res == schema.bytes.len(2, 5)


def test_bytes_patch_partial_length_inherits_min():
    current = schema.bytes.len(1, 5)

    res = refine(current, patch.bytes.len(patch.as_is, 4))

    assert res == schema.bytes.len(1, 4)


def test_bytes_patch_partial_length_all_as_is_is_a_noop():
    current = schema.bytes.len(1, 5)

    res = refine(current, patch.bytes.len(patch.as_is, patch.as_is))

    assert res == current


def test_bytes_patch_value_checked_against_length():
    current = schema.bytes.len(1, 5)

    res = refine(current, patch.bytes(b"abc"))
    assert not validate(res, b"abc").has_errors()
    assert validate(res, b"abcdef").has_errors()

    with raises(RefinementError):
        refine(current, patch.bytes(b"abcdef"))
