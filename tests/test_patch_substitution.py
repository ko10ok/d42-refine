from datetime import date, datetime
from typing import Any, Callable
from uuid import UUID

import pytest
from d42 import schema, substitute, validate
from d42.declaration.errors import DeclarationError
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import Patch, patch, refine

DT_VALUE = datetime(2024, 6, 1, 12, 0)
MIN_DT = datetime(2024, 1, 1, 12, 0)
MAX_DT = datetime(2024, 6, 1, 12, 0)
UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")
SKIP_REASON = "datetime min/max support is disabled until d42 supports it"


@pytest.mark.parametrize(("patch_schema", "value", "expected"), [
    (patch.int, 5, schema.int(5)),
    (patch.int.min(1), 5, schema.int(5).min(1)),
    (patch.int(5), 5, schema.int(5)),
    (patch.float.min(1.0), 1.5, schema.float(1.5).min(1.0)),
    (patch.str.len(3), "abc", schema.str("abc").len(3)),
    (patch.str("abc"), "abc", schema.str("abc")),
    (patch.bytes.len(2), b"ab", schema.bytes(b"ab").len(2)),
    (patch.bool, True, schema.bool(True)),
    (patch.date, date(2024, 1, 1), schema.date(date(2024, 1, 1))),
    (patch.datetime, DT_VALUE, schema.datetime(DT_VALUE)),
    (patch.uuid4, UUID_VALUE, schema.uuid4(UUID_VALUE)),
    (
        patch.dict({"x": patch.int}),
        {"x": 5},
        schema.dict({"x": schema.int(5)}),
    ),
    (patch.list([patch.int]), [1], schema.list([schema.int(1)])),
    (patch.any, 5, schema.any(schema.int(5))),
])
def test_substitute_valid_value_into_patch(patch_schema: Patch, value: Any,
                                           expected: Any) -> None:
    result = substitute(patch_schema, value)

    assert isinstance(result, Patch)
    assert result.schema == expected


@pytest.mark.parametrize(("patch_schema", "value"), [
    (patch.int, "5"),
    (patch.int, 5.0),
    (patch.int.min(1), 0),
    (patch.float, 1),
    (patch.str.len(3), 123),
    (patch.str("abc"), "abd"),
    (patch.bytes, "abc"),
    (patch.bool, 1),
    (patch.date, "2024-01-01"),
    (patch.datetime, "2024-01-01"),
    (patch.uuid4, "00000000-0000-4000-8000-000000000001"),
    (patch.dict({"x": patch.int}), {"x": "5"}),
    (patch.dict({"x": patch.int}), []),
    (patch.list([patch.int]), ["x"]),
    (patch.list([patch.int]), [1, 2]),
])
def test_substitute_invalid_value_into_patch(patch_schema: Patch, value: Any) -> None:
    with raises(SubstitutionError):
        substitute(patch_schema, value)


def test_substitution_after_value_patch_accepts_valid_value() -> None:
    patched = refine(schema.int.min(1), patch.int(5))

    result = substitute(patched, 5)

    assert result == substitute(schema.int(5).min(1), 5)


def test_substitution_after_value_patch_rejects_wrong_type() -> None:
    patched = refine(schema.int.min(1), patch.int(5))

    with raises(SubstitutionError):
        substitute(patched, "5")


def test_substitution_after_bounds_patch_rejects_out_of_range_value() -> None:
    patched = refine(schema.int, patch.int.min(1).max(10))

    assert not validate(substitute(patched, 5), 5).has_errors()
    with raises(SubstitutionError):
        substitute(patched, 0)
    with raises(SubstitutionError):
        substitute(patched, 11)


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitute_datetime_bounds_into_patch() -> None:
    min_result = substitute(patch.datetime.min(MIN_DT), MAX_DT)
    max_result = substitute(patch.datetime.max(MAX_DT), MIN_DT)

    assert isinstance(min_result, Patch)
    assert min_result.schema == schema.datetime(MAX_DT).min(MIN_DT)
    assert isinstance(max_result, Patch)
    assert max_result.schema == schema.datetime(MIN_DT).max(MAX_DT)


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitution_after_datetime_min_patch_rejects_earlier_value() -> None:
    patched = refine(schema.datetime, patch.datetime.min(MIN_DT))

    assert not validate(substitute(patched, MAX_DT), MAX_DT).has_errors()
    with raises(SubstitutionError):
        substitute(patched, datetime(2023, 12, 1, 12, 0))


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitution_after_datetime_max_patch_rejects_later_value() -> None:
    patched = refine(schema.datetime, patch.datetime.max(MAX_DT))

    assert not validate(substitute(patched, MIN_DT), MIN_DT).has_errors()
    with raises(SubstitutionError):
        substitute(patched, datetime(2024, 12, 1, 12, 0))


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitution_after_datetime_bounds_patch_rejects_out_of_range_value() -> None:
    patched = refine(
        schema.datetime,
        patch.datetime.min(MIN_DT).max(MAX_DT),
    )

    assert not validate(substitute(patched, MAX_DT), MAX_DT).has_errors()
    with raises(SubstitutionError):
        substitute(patched, datetime(2023, 12, 1, 12, 0))


def test_substitution_after_patch_rejects_wrong_type_for_nested_value() -> None:
    patched = refine(
        schema.dict({"id": schema.int}),
        patch.dict({"id": patch.int.min(1)}),
    )

    with raises(SubstitutionError):
        substitute(patched, {"id": "1"})


@pytest.mark.parametrize("factory", [
    lambda: patch.int("5"),
    lambda: patch.int.min("1"),
    lambda: patch.int.min(1.0),
    lambda: patch.int.max("1"),
    lambda: patch.float.min("1.0"),
    lambda: patch.float.max("1.0"),
    lambda: patch.str(1),
    lambda: patch.str.len("3"),
    lambda: patch.bytes("abc"),
    lambda: patch.bytes.len("3"),
    lambda: patch.bool(1),
    lambda: patch.date("2024-01-01"),
    lambda: patch.datetime("2024-01-01"),
    pytest.param(
        lambda: patch.datetime.min("2024-01-01"),
        marks=pytest.mark.skip(reason=SKIP_REASON),
    ),
    pytest.param(
        lambda: patch.datetime.max("2024-01-01"),
        marks=pytest.mark.skip(reason=SKIP_REASON),
    ),
    lambda: patch.uuid4("00000000-0000-4000-8000-000000000001"),
    lambda: patch.dict([]),
    lambda: patch.list(1),
])
def test_patch_value_and_min_max_arguments_are_validated_by_d42(
    factory: Callable[[], Patch],
) -> None:
    with raises(DeclarationError):
        factory()


@pytest.mark.parametrize("factory", [
    lambda: patch.str.min_len("3"),
    lambda: patch.str.max_len("3"),
    lambda: patch.bytes.min_len("3"),
    lambda: patch.bytes.max_len("3"),
    lambda: patch.list.min_len("3"),
    lambda: patch.list.max_len("3"),
])
def test_patch_min_len_and_max_len_arguments_are_validated_by_d42(
    factory: Callable[[], Patch],
) -> None:
    with raises(DeclarationError):
        factory()
