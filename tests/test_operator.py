from baby_steps import given, then, when
from d42 import schema
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import (
    MultipleConditionsSchema,
    disable_schema_substitution,
    enable_schema_substitution,
    is_enabled,
    patch,
)


def test_operator_disabled_by_default():
    with given:
        sch = schema.int

    with when, raises(SubstitutionError):
        sch % schema.int.min(1)

    with then:
        assert not is_enabled()


def test_enable_schema_substitution():
    with given:
        sch = schema.int

    with when:
        enable_schema_substitution()
        try:
            res = sch % schema.int.min(1)
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.int.min(1)
        assert not is_enabled()


def test_enable_schema_substitution_keeps_data_substitution():
    with given:
        sch = schema.str.len(1, 5)

    with when:
        enable_schema_substitution()
        try:
            res = sch % "abc"
        finally:
            disable_schema_substitution()

    with then:
        assert res == substitute(sch, "abc")


def test_enable_schema_substitution_idempotent():
    with given:
        sch = schema.int

    with when:
        enable_schema_substitution()
        enable_schema_substitution()
        try:
            res = sch % schema.int.min(1)
        finally:
            disable_schema_substitution()

    with then:
        assert res == schema.int.min(1)


def test_percent_operator_still_refines_schemas():
    current = schema.int.min(1).max(10)
    narrow = schema.int.min(2).max(9)

    enable_schema_substitution()
    try:
        res = current % narrow
    finally:
        disable_schema_substitution()

    assert res == narrow


def test_percent_operator_refines_patches():
    current = schema.int.min(1).max(10)

    enable_schema_substitution()
    try:
        res = current % patch.int.max(5)
    finally:
        disable_schema_substitution()

    assert res == schema.int.min(1).max(5)


def test_percent_operator_does_not_change_data_substitution():
    current = schema.int.min(1).max(10)

    enable_schema_substitution()
    try:
        res = current % 5
    finally:
        disable_schema_substitution()

    assert res == 5


def test_percent_operator_refines_data_with_nested_schema():
    base = schema.list([schema.int, ...])

    enable_schema_substitution()
    try:
        res = base % [1, {"name": schema.str("bob")}]
    finally:
        disable_schema_substitution()

    assert res == schema.list([
        schema.int(1),
        schema.dict({"name": schema.str("bob")}),
    ])


def test_disable_schema_substitution_is_idempotent_when_disabled():
    with given:
        disable_schema_substitution()

    with when:
        disable_schema_substitution()

    with then:
        assert not is_enabled()


def test_and_operator_is_enabled_without_schema_substitution():
    assert not is_enabled()

    result = schema.int.min(1) & schema.int.max(10)

    assert isinstance(result, MultipleConditionsSchema)
    assert not is_enabled()


def test_and_operator_does_not_change_percent_operator():
    enable_schema_substitution()
    try:
        combined = schema.int.min(1) & schema.int.max(10)
        refined = schema.int.min(1).max(10) % schema.int.min(2).max(9)
    finally:
        disable_schema_substitution()

    assert isinstance(combined, MultipleConditionsSchema)
    assert refined == schema.int.min(2).max(9)
