from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine

from .test_refine import unknown


def test_unknown_schema_nested_in_dict():
    current = schema.dict({"item": unknown(1)})
    narrow = schema.dict({"item": unknown(1)})

    assert refine(current, narrow) == narrow


def test_unknown_schema_nested_in_dict_error_has_key_path():
    current = schema.dict({"item": unknown(1)})
    narrow = schema.dict({"item": unknown(2)})

    with raises(RefinementError) as exception:
        refine(current, narrow)

    assert "item" in str(exception.value)


def test_unknown_schema_nested_in_list():
    current = schema.list([unknown(1)])
    narrow = schema.list([unknown(1)])

    assert refine(current, narrow) == narrow


def test_unknown_schema_nested_in_list_error_has_index_path():
    current = schema.list([unknown(1)])
    narrow = schema.list([unknown(2)])

    with raises(RefinementError) as exception:
        refine(current, narrow)

    assert "[0]" in str(exception.value)
