from baby_steps import given, then, when
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_unordered_nested_error_contains_full_path():
    current = schema.dict({"items": schema.unordered([schema.int])})
    narrow = schema.dict({"items": schema.unordered([schema.str])})

    with raises(RefinementError) as exception:
        refine(current, narrow)

    assert "$['items']" in str(exception.value)


def test_unordered_nested_values_refine_inside_dict():
    current = schema.dict({"items": schema.list(schema.unordered([schema.int]))})
    narrow = schema.dict({"items": schema.list(schema.unordered([schema.int.min(1)]))})

    assert refine(current, narrow) == narrow


def test_unordered_nested_values_refine_inside_list():
    current = schema.list([schema.dict({"items": schema.unordered([schema.int])})])
    narrow = schema.list([schema.dict({"items": schema.unordered([schema.int.min(1)])})])

    assert refine(current, narrow) == narrow


def test_unordered_nested_in_dict():
    with given:
        base = schema.dict({"value": schema.unordered([schema.int, schema.str])})
        narrow = schema.dict({"value": schema.unordered([schema.int.min(1), schema.str])})

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.dict({
            "value": schema.unordered([schema.int.min(1), schema.str]),
        })


def test_unordered_nested_in_list():
    with given:
        base = schema.list(schema.unordered([schema.int]))
        narrow = schema.list(schema.unordered([schema.int.min(1)]))

    with when:
        res = refine(base, narrow)

    with then:
        assert res == schema.list(schema.unordered([schema.int.min(1)]))
