from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_bytes_lengths_refinement():
    with given:
        base = schema.bytes.len(1, 10)
        narrow = schema.bytes.len(3, 5)

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.bytes.len(3, 5)


def test_bytes_value_refinement():
    with given:
        base = schema.bytes.len(2)

    with when:
        res = refine(base, schema.bytes(b"ab"))

    with then:
        assert res == schema.bytes(b"ab")


def test_bytes_value_refinement_error():
    with given:
        base = schema.bytes.len(3)

    with when, raises(RefinementError):
        refine(base, schema.bytes(b"ab"))


def test_bytes_fixed_value_requires_narrow_value():
    with given:
        base = schema.bytes(b"x")

    with when, raises(RefinementError):
        refine(base, schema.bytes)


def test_bytes_refine_does_not_mutate_inputs():
    base = schema.bytes.len(1, 10)
    narrow = schema.bytes.len(3, 5)

    res = refine(base, narrow)

    assert base == schema.bytes.len(1, 10)
    assert narrow == schema.bytes.len(3, 5)

    assert res == schema.bytes.len(3, 5)
