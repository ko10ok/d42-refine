from typing import Any

import pytest
from d42 import schema
from d42.declaration import Props, Schema
from niltype import Nil, Nilable
from pytest import raises

from d42_refine import RefinementError, refine


class UnknownProps(Props):
    @property
    def value(self) -> Nilable[int]:
        return self.get("value")


class UnknownSchema(Schema[UnknownProps]):
    pass


class OtherUnknownSchema(Schema[UnknownProps]):
    pass


def unknown(value: Nilable[int] = Nil) -> UnknownSchema:
    props = UnknownProps().update(value=value)
    return UnknownSchema(props)


def other_unknown(value: Nilable[int] = Nil) -> OtherUnknownSchema:
    props = UnknownProps().update(value=value)
    return OtherUnknownSchema(props)


def test_unknown_schema_identical_is_refinement():
    base = unknown(1)
    narrow = unknown(1)

    assert refine(base, narrow) == narrow


def test_unknown_schema_different_props_error():
    with raises(RefinementError):
        refine(unknown(1), unknown(2))


def test_unknown_schema_different_types_error():
    with raises(RefinementError):
        refine(unknown(1), other_unknown(1))


@pytest.mark.parametrize(("base", "narrow"), [
    (unknown(1), schema.int),
    (schema.int, unknown(1)),
])
def test_unknown_schema_and_known_schema_do_not_mix(base: Any, narrow: Any):
    with raises(RefinementError):
        refine(base, narrow)


def test_unknown_refine_does_not_mutate_inputs():
    base = unknown(1)
    narrow = unknown(1)

    res = refine(base, narrow)

    assert base == unknown(1)
    assert narrow == unknown(1)

    assert res == narrow
