from d42 import schema
from pytest import raises

from d42_refine import RefinementError, refine


def test_list_patch_nested_error_has_index_path():
    current = schema.list([schema.int, schema.str.len(2)])

    with raises(RefinementError) as exception:
        refine(current, refine.list([refine.as_is, refine.str.len(1)]))

    assert "[1]" in str(exception.value) or "1" in str(exception.value)


def test_list_patch_nested_schema_is_complete():
    current = schema.list([
        schema.dict({"id": schema.int, "name": schema.str}),
    ])

    with raises(RefinementError):
        refine(current, refine.list([
            schema.dict({"id": schema.int.min(1)}),
        ]))


def test_list_patch_nested_schema_can_narrow_when_complete():
    current = schema.list([
        schema.dict({"id": schema.int, "name": schema.str}),
    ])

    result = refine(current, refine.list([
        schema.dict({"id": schema.int.min(1), "name": schema.str}),
    ]))

    assert result == schema.list([
        schema.dict({"id": schema.int.min(1), "name": schema.str}),
    ])


def test_list_data_can_contain_nested_schema():
    base = schema.list([
        schema.int.min(1).max(100),
        schema.dict({"name": schema.str.len(1, 20)}),
    ])

    result = refine(base, [
        5,
        schema.dict({"name": schema.str.len(1, 5)}),
    ])

    assert result == schema.list([
        schema.int(5).min(1).max(100),
        schema.dict({"name": schema.str.len(1, 5)}),
    ])


def test_list_patch_can_contain_nested_data():
    base = schema.list([
        schema.int.min(1).max(100),
        schema.dict({"name": schema.str.len(1, 20)}),
    ])

    result = refine(base, refine.list([
        5,
        {"name": "bob"},
    ]))

    assert result == schema.list([
        schema.int(5).min(1).max(100),
        schema.dict({"name": schema.str("bob").len(1, 20)}),
    ])
