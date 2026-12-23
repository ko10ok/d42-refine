from datetime import date, datetime
from typing import Any, Callable
from uuid import UUID

import pytest
from d42 import schema, substitute, validate
from d42.declaration.errors import DeclarationError
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import Patch, refine

DT_VALUE = datetime(2024, 6, 1, 12, 0)
MIN_DT = datetime(2024, 1, 1, 12, 0)
MAX_DT = datetime(2024, 6, 1, 12, 0)
UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")
SKIP_REASON = "datetime min/max support is disabled until d42 supports it"


@pytest.mark.parametrize(("patch_schema", "value", "expected"), [
    (refine.int, 5, schema.int(5)),
    (refine.int.min(1), 5, schema.int(5).min(1)),
    (refine.int(5), 5, schema.int(5)),
    (refine.float.min(1.0), 1.5, schema.float(1.5).min(1.0)),
    (refine.str.len(3), "abc", schema.str("abc").len(3)),
    (refine.str("abc"), "abc", schema.str("abc")),
    (refine.bytes.len(2), b"ab", schema.bytes(b"ab").len(2)),
    (refine.bool, True, schema.bool(True)),
    (refine.date, date(2024, 1, 1), schema.date(date(2024, 1, 1))),
    (refine.datetime, DT_VALUE, schema.datetime(DT_VALUE)),
    (refine.uuid4, UUID_VALUE, schema.uuid4(UUID_VALUE)),
    (
        refine.dict({"x": refine.int}),
        {"x": 5},
        schema.dict({"x": schema.int(5)}),
    ),
    (refine.list([refine.int]), [1], schema.list([schema.int(1)])),
    (refine.any, 5, schema.any(schema.int(5))),
])
def test_substitute_valid_value_into_patch(patch_schema: Patch, value: Any,
                                           expected: Any) -> None:
    result = substitute(patch_schema, value)

    assert isinstance(result, Patch)
    assert result.schema == expected


@pytest.mark.parametrize(("patch_schema", "value"), [
    (refine.int, "5"),
    (refine.int, 5.0),
    (refine.int.min(1), 0),
    (refine.float, 1),
    (refine.str.len(3), 123),
    (refine.str("abc"), "abd"),
    (refine.bytes, "abc"),
    (refine.bool, 1),
    (refine.date, "2024-01-01"),
    (refine.datetime, "2024-01-01"),
    (refine.uuid4, "00000000-0000-4000-8000-000000000001"),
    (refine.dict({"x": refine.int}), {"x": "5"}),
    (refine.dict({"x": refine.int}), []),
    (refine.list([refine.int]), ["x"]),
    (refine.list([refine.int]), [1, 2]),
])
def test_substitute_invalid_value_into_patch(patch_schema: Patch, value: Any) -> None:
    with raises(SubstitutionError):
        substitute(patch_schema, value)


def test_substitution_after_value_patch_accepts_valid_value() -> None:
    patched = refine(schema.int.min(1), refine.int(5))

    result = substitute(patched, 5)

    assert result == substitute(schema.int(5).min(1), 5)


def test_substitution_after_value_patch_rejects_wrong_type() -> None:
    patched = refine(schema.int.min(1), refine.int(5))

    with raises(SubstitutionError):
        substitute(patched, "5")


def test_substitution_after_bounds_patch_rejects_out_of_range_value() -> None:
    patched = refine(schema.int, refine.int.min(1).max(10))

    assert not validate(substitute(patched, 5), 5).has_errors()
    with raises(SubstitutionError):
        substitute(patched, 0)
    with raises(SubstitutionError):
        substitute(patched, 11)


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitute_datetime_bounds_into_patch() -> None:
    min_result = substitute(refine.datetime.min(MIN_DT), MAX_DT)
    max_result = substitute(refine.datetime.max(MAX_DT), MIN_DT)

    assert isinstance(min_result, Patch)
    assert min_result.schema == schema.datetime(MAX_DT).min(MIN_DT)
    assert isinstance(max_result, Patch)
    assert max_result.schema == schema.datetime(MIN_DT).max(MAX_DT)


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitution_after_datetime_min_patch_rejects_earlier_value() -> None:
    patched = refine(schema.datetime, refine.datetime.min(MIN_DT))

    assert not validate(substitute(patched, MAX_DT), MAX_DT).has_errors()
    with raises(SubstitutionError):
        substitute(patched, datetime(2023, 12, 1, 12, 0))


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitution_after_datetime_max_patch_rejects_later_value() -> None:
    patched = refine(schema.datetime, refine.datetime.max(MAX_DT))

    assert not validate(substitute(patched, MIN_DT), MIN_DT).has_errors()
    with raises(SubstitutionError):
        substitute(patched, datetime(2024, 12, 1, 12, 0))


@pytest.mark.skip(reason=SKIP_REASON)
def test_substitution_after_datetime_bounds_patch_rejects_out_of_range_value() -> None:
    patched = refine(
        schema.datetime,
        refine.datetime.min(MIN_DT).max(MAX_DT),
    )

    assert not validate(substitute(patched, MAX_DT), MAX_DT).has_errors()
    with raises(SubstitutionError):
        substitute(patched, datetime(2023, 12, 1, 12, 0))


def test_substitution_after_patch_rejects_wrong_type_for_nested_value() -> None:
    patched = refine(
        schema.dict({"id": schema.int}),
        refine.dict({"id": refine.int.min(1)}),
    )

    with raises(SubstitutionError):
        substitute(patched, {"id": "1"})


@pytest.mark.parametrize("factory", [
    lambda: refine.int("5"),
    lambda: refine.int.min("1"),
    lambda: refine.int.min(1.0),
    lambda: refine.int.max("1"),
    lambda: refine.float.min("1.0"),
    lambda: refine.float.max("1.0"),
    lambda: refine.str(1),
    lambda: refine.str.len("3"),
    lambda: refine.bytes("abc"),
    lambda: refine.bytes.len("3"),
    lambda: refine.bool(1),
    lambda: refine.date("2024-01-01"),
    lambda: refine.datetime("2024-01-01"),
    pytest.param(
        lambda: refine.datetime.min("2024-01-01"),
        marks=pytest.mark.skip(reason=SKIP_REASON),
    ),
    pytest.param(
        lambda: refine.datetime.max("2024-01-01"),
        marks=pytest.mark.skip(reason=SKIP_REASON),
    ),
    lambda: refine.uuid4("00000000-0000-4000-8000-000000000001"),
    lambda: refine.dict([]),
    lambda: refine.list(1),
])
def test_patch_value_and_min_max_arguments_are_validated_by_d42(
    factory: Callable[[], Patch],
) -> None:
    with raises(DeclarationError):
        factory()


@pytest.mark.parametrize("factory", [
    lambda: refine.str.min_len("3"),
    lambda: refine.str.max_len("3"),
    lambda: refine.bytes.min_len("3"),
    lambda: refine.bytes.max_len("3"),
    lambda: refine.list.min_len("3"),
    lambda: refine.list.max_len("3"),
])
def test_patch_min_len_and_max_len_arguments_are_validated_by_d42(
    factory: Callable[[], Patch],
) -> None:
    with raises(DeclarationError):
        factory()
