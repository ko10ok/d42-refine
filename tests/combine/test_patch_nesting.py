from d42 import schema, validate
from pytest import raises

from d42_refine import MultipleConditionsSchema, RefinementError, refine


def test_refine_plain_base_with_combine():
    result = refine(schema.str, refine.every(
        refine.str.len(3),
        refine.str.contains("a"),
    ))

    assert isinstance(result, MultipleConditionsSchema)
    assert not validate(result, "abc").has_errors()
    assert validate(result, "abcd").has_errors()


def test_refine_combine_with_patch():
    combination = refine(schema.int, refine.every(
        schema.int.min(1),
        schema.int.max(10),
    ))

    result = refine(combination, refine.int(5))

    assert isinstance(result, MultipleConditionsSchema)
    assert not validate(result, 5).has_errors()
    assert validate(result, 6).has_errors()


def test_refine_combine_with_plain_schema():
    combination = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    result = refine(combination, schema.str.len(3))

    assert isinstance(result, MultipleConditionsSchema)
    assert not validate(result, "abc").has_errors()
    assert validate(result, "abcd").has_errors()


def test_patch_on_combine_is_applied_to_each_member():
    combination = refine(schema.str, refine.every(
        schema.str.contains("a"),
        schema.str.contains("b"),
    ))

    result = refine(combination, refine.str.len(2))

    assert isinstance(result, MultipleConditionsSchema)
    assert not validate(result, "ab").has_errors()
    assert validate(result, "abc").has_errors()
    assert validate(result, "a").has_errors()


def test_combine_nested_in_dict_patch():
    base = schema.dict({"name": schema.str})
    partial = refine.dict({
        "name": refine.every(
            schema.str.len(3),
            schema.str.contains("a"),
        ),
    })

    result = refine(base, partial)

    assert not validate(result, {"name": "abc"}).has_errors()
    assert validate(result, {"name": "abcd"}).has_errors()
    assert validate(result, {"name": "bcd"}).has_errors()


def test_combine_nested_in_list_patch():
    base = schema.list([schema.str])
    partial = refine.list([
        refine.every(
            schema.str.len(3),
            schema.str.contains("a"),
        ),
    ])

    result = refine(base, partial)

    assert not validate(result, ["abc"]).has_errors()
    assert validate(result, ["abcd"]).has_errors()
    assert validate(result, ["bcd"]).has_errors()


def test_repeated_combining_does_not_create_nested_combine_schemas():
    first = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    second = refine(first, refine.every(schema.str.contains("b")))

    assert len(second.props.types) == 3
    assert all(not isinstance(item, MultipleConditionsSchema) for item in second.props.types)


def test_combine_as_base_with_plain_schema_adds_condition():
    first = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    second = refine(first, schema.str.contains("b"))

    assert len(second.props.types) == 3
    assert not validate(second, "abc").has_errors()


def test_combine_as_base_with_combine_flattens_conditions():
    first = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    second = refine(first, refine.every(
        schema.str.contains("b"),
        schema.str.contains("c"),
    ))

    assert len(second.props.types) == 4


def test_combine_as_base_with_wider_schema_does_not_expand():
    first = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    second = refine(first, schema.str)

    assert isinstance(second, MultipleConditionsSchema)
    assert len(second.props.types) == 3
    assert not validate(second, "abc").has_errors()
    assert validate(second, "abcd").has_errors()
    assert validate(second, "xyz").has_errors()


def test_patch_value_on_combine_is_applied_to_each_member():
    combination = refine(schema.int, refine.every(
        schema.int.min(1),
        schema.int.max(10),
    ))

    result = refine(combination, refine.int(5))

    assert not validate(result, 5).has_errors()
    assert validate(result, 6).has_errors()
    assert validate(result, 0).has_errors()


def test_patch_on_combine_widening_raises_with_member_index():
    combination = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    with raises(RefinementError) as exception:
        refine(combination, refine.str.len(5))

    assert "$[0]" in str(exception.value)


def test_patch_on_combine_nested_error_has_index_and_path():
    combination = refine(schema.dict({"x": schema.str.len(3)}), refine.every(
        refine.dict({"x": refine.str.len(3)}),
        refine.dict({"x": refine.str.contains("a")}),
    ))

    with raises(RefinementError) as exception:
        refine(combination, refine.dict({"x": refine.str.len(5)}))

    text = str(exception.value)

    assert "$[0]" in text
    assert "['x']" in text


def test_patch_unresolved_combine_raises():
    unresolved = refine.every(
        refine.str.len(3),
        refine.str.contains("a"),
    )

    with raises(TypeError, match="base schema"):
        refine(unresolved, refine.str.len(2))


def test_refine_unresolved_combine_raises():
    unresolved = refine.every(
        refine.str.len(3),
        refine.str.contains("a"),
    )

    with raises(TypeError, match="base schema"):
        refine(unresolved, refine.str.len(2))


def test_refine_combine_with_unresolved_patch_combine_raises():
    current = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))
    patch_combine = refine.every(
        refine.str.contains("b"),
        refine.str.contains("c"),
    )

    with raises(TypeError, match="base schema"):
        refine(current, patch_combine)


def test_refine_combine_with_combine_of_schemas_flattens():
    current = refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    )
    patch_combine = refine.every(
        schema.str.contains("b"),
        schema.str.contains("c"),
    )

    result = refine(current, patch_combine)

    assert isinstance(result, MultipleConditionsSchema)
    assert len(result.props.types) == 4
    assert not validate(result, "abc").has_errors()
    assert validate(result, "ab").has_errors()


def test_combine_refined_by_combine_multiplies_all_conditions():
    base = refine.every(
        schema.str.contains("a"),
        schema.str.contains("b"),
        schema.str.contains("c"),
    )
    narrow = refine.every(
        schema.str.contains("d"),
        schema.str.contains("e"),
        schema.str.contains("f"),
    )

    result = refine(base, narrow)

    assert isinstance(result, MultipleConditionsSchema)
    assert len(result.props.types) == 6
    assert not validate(result, "abcdef").has_errors()
    for letter in "abcdef":
        assert validate(result, "abcdef".replace(letter, "", 1)).has_errors()


def test_combine_refined_by_combine_through_dict_multiplies_conditions():
    base = schema.dict({
        "key": refine.every(
            schema.str.contains("a"),
            schema.str.contains("b"),
            schema.str.contains("c"),
        ),
    })
    narrow = schema.dict({
        "key": refine.every(
            schema.str.contains("d"),
            schema.str.contains("e"),
            schema.str.contains("f"),
        ),
    })

    result = refine(base, narrow)
    nested = result.props.keys["key"][0]

    assert isinstance(nested, MultipleConditionsSchema)
    assert len(nested.props.types) == 6
    assert not validate(result, {"key": "abcdef"}).has_errors()
    for letter in "abcdef":
        value = {"key": "abcdef".replace(letter, "", 1)}
        assert validate(result, value).has_errors()


def test_combine_refined_by_combine_through_patch_dict_multiplies_conditions():
    base = schema.dict({
        "key": refine.every(
            schema.str.contains("a"),
            schema.str.contains("b"),
            schema.str.contains("c"),
        ),
    })
    narrow = refine.dict({
        "key": refine.every(
            schema.str.contains("d"),
            schema.str.contains("e"),
            schema.str.contains("f"),
        ),
    })

    result = refine(base, narrow)
    nested = result.props.keys["key"][0]

    assert isinstance(nested, MultipleConditionsSchema)
    assert len(nested.props.types) == 6
    assert not validate(result, {"key": "abcdef"}).has_errors()
    for letter in "abcdef":
        value = {"key": "abcdef".replace(letter, "", 1)}
        assert validate(result, value).has_errors()


def test_nested_combine_as_base_patched_inside_dict():
    base = schema.dict({
        "x": refine.every(
            schema.str.len(3),
            schema.str.contains("a"),
        ),
    })

    result = refine(base, refine.dict({"x": refine.str.len(3)}))

    assert not validate(result, {"x": "abc"}).has_errors()
    assert validate(result, {"x": "abcd"}).has_errors()
    assert validate(result, {"x": "bcd"}).has_errors()
