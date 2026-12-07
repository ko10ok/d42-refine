from typing import Any

import pytest
from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_str_lengths_refinement():
    with given:
        base = schema.str.len(1, 10)
        narrow = schema.str.len(3, 5)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.str.len(3, 5)


@pytest.mark.parametrize("narrow", [
    schema.str,
    schema.str.len(0, 20),
    schema.str.len(3, ...),
])
def test_str_wider_lengths_error(narrow: Any):
    with given:
        base = schema.str.len(1, 10)

    with when, raises(RefinementError):
        refine(base, narrow)


def test_str_contains_refinement():
    with given:
        base = schema.str.contains("cat")
        narrow = schema.str.contains("cat and dog")

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.str.contains("cat and dog")


def test_str_contains_wider_error():
    with given:
        base = schema.str.contains("cat and dog")

    with when, raises(RefinementError):
        refine(base, schema.str.contains("cat"))


def test_str_alphabet_refinement():
    with given:
        base = schema.str.alphabet("abcdef")
        narrow = schema.str.alphabet("abc")

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.str.alphabet("abc")


def test_str_alphabet_wider_error():
    with given:
        base = schema.str.alphabet("abc")

    with when, raises(RefinementError):
        refine(base, schema.str.alphabet("abcdef"))


def test_str_regex_equal_refinement():
    with given:
        base = schema.str.regex(r"^[a-z]+$")
        narrow = schema.str.regex(r"^[a-z]+$")

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.str.regex(r"^[a-z]+$")


def test_str_regex_different_error():
    with given:
        base = schema.str.regex(r"^[a-z]+$")

    with when, raises(RefinementError):
        refine(base, schema.str.regex(r"^[0-9]+$"))


def test_str_value_refinement():
    with given:
        base = schema.str.len(3)
        narrow = schema.str("abc")

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.str("abc")


def test_str_value_refinement_error():
    with given:
        base = schema.str.contains("cat")

    with when, raises(RefinementError):
        refine(base, schema.str("dog"))


def test_str_fixed_value_requires_narrow_value():
    with given:
        base = schema.str("x")

    with when, raises(RefinementError):
        refine(base, schema.str)


def test_str_alphabet_must_be_preserved():
    with given:
        base = schema.str.alphabet("ab")

    with when, raises(RefinementError):
        refine(base, schema.str)


def test_str_empty_length_range_error():
    with given:
        base = schema.str
        narrow = schema.str.len(5, 3)

    with when, raises(RefinementError, match="range is empty"):
        refine(base, narrow)


def test_str_refine_does_not_mutate_inputs():
    base = schema.str.len(1, 10)
    narrow = schema.str.len(3, 5)

    res = refine(base, narrow)

    assert base == schema.str.len(1, 10)
    assert narrow == schema.str.len(3, 5)

    assert res == schema.str.len(3, 5)
