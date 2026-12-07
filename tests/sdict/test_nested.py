from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_sdict_nested_error_contains_full_path():
    current = schema.dict({"user": schema.sdict({"id": schema.int})})
    narrow = schema.dict({"user": schema.sdict({"id": schema.str})})

    with raises(RefinementError) as exception:
        refine(current, narrow)

    assert "$['user']['id']" in str(exception.value)


def test_sdict_nested_values_refine_inside_dict():
    current = schema.sdict({"user": schema.dict({"age": schema.int})})
    narrow = schema.sdict({"user": schema.dict({"age": schema.int.min(18)})})

    assert refine(current, narrow) == narrow


def test_sdict_nested_values_refine_inside_list():
    current = schema.sdict({"items": schema.list(schema.int)})
    narrow = schema.sdict({"items": schema.list(schema.int.min(1))})

    assert refine(current, narrow) == narrow
