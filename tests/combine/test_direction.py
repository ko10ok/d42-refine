from typing import Any

import pytest
from d42 import schema, validate
from pytest import raises

from d42_refine import CombineError, combine, patch, refine


def _base() -> Any:
    return refine.combine(
        schema.int.min(1),
        schema.int.max(10),
    )


def test_combine_base_accepts_a_narrowing_schema():
    result = refine(_base(), schema.int.min(5).max(8))

    assert not validate(result, 5).has_errors()
    assert validate(result, 0).has_errors()
    assert validate(result, 11).has_errors()


def test_combine_base_accepts_a_wider_same_kind_schema_without_expanding():
    result = refine(_base(), schema.int)

    assert not validate(result, 1).has_errors()
    assert not validate(result, 10).has_errors()
    assert validate(result, 0).has_errors()
    assert validate(result, 11).has_errors()


@pytest.mark.parametrize(("narrow", "inside", "outside"), [
    (schema.int.min(5), 5, 4),
    (schema.int.max(8), 8, 9),
])
def test_combine_base_accepts_a_narrowing_facet_schema(
    narrow: Any, inside: int, outside: int,
) -> None:
    result = refine(_base(), narrow)

    assert not validate(result, inside).has_errors()
    assert validate(result, outside).has_errors()


@pytest.mark.parametrize("narrow", [
    schema.str,
    schema.float,
    schema.dict({}),
])
def test_combine_base_rejects_an_incompatible_schema(narrow: Any) -> None:
    with raises(CombineError):
        refine(_base(), narrow)


def test_combine_base_accepts_a_narrowing_combination():
    result = refine(_base(), combine(
        schema.int.min(5).max(8),
        schema.int.min(6).max(9),
    ))

    assert not validate(result, 7).has_errors()
    assert validate(result, 4).has_errors()
    assert validate(result, 10).has_errors()


def test_combine_base_accepts_a_wider_combination_without_expanding():
    result = refine(_base(), combine(
        schema.int.min(0).max(20),
        schema.int,
    ))

    assert not validate(result, 1).has_errors()
    assert not validate(result, 10).has_errors()
    assert validate(result, 0).has_errors()
    assert validate(result, 11).has_errors()


def test_combine_base_rejects_an_incompatible_combination():
    with raises(CombineError):
        refine(_base(), combine(
            schema.int.min(5),
            schema.str,
        ))


def test_combine_base_accepts_a_patch():
    result = refine(_base(), patch.int.min(5))

    assert not validate(result, 5).has_errors()
    assert validate(result, 4).has_errors()


def test_combine_base_accepts_data():
    assert refine(_base(), 5) == 5  # noqa: CS004
