from d42 import represent, schema

from d42_refine import patch, refine


def test_combine_representation():
    combination = refine(schema.str, refine.combine(
        schema.str.len(10),
        schema.str.contains("a"),
    ))

    assert repr(combination) == (
        "refine.combine(schema.str.len(10), schema.str.contains('a'))"
    )
    assert represent(combination) == repr(combination)


def test_standalone_combine_representation():
    combination = refine.combine(
        schema.str.len(10),
        schema.str.contains("a"),
    )

    assert repr(combination) == (
        "refine.combine(schema.str.len(10), schema.str.contains('a'))"
    )
    assert represent(combination) == repr(combination)


def test_combine_representation_nested_in_dict():
    sch = schema.dict({
        "name": refine.combine(
            schema.str.len(10),
            schema.str.contains("a"),
        ),
    })

    text = repr(sch)

    assert "refine.combine(" in text
    assert "schema.str.len(10)" in text
    assert "schema.str.contains('a')" in text


def test_combine_representation_with_dict_members():
    base = schema.dict({"name": schema.str})
    combination = refine(base, refine.combine(
        schema.dict({"name": schema.str.len(2)}),
        schema.dict({"name": schema.str.contains("a")}),
    ))

    text = repr(combination)

    assert text.startswith("refine.combine(")
    assert "schema.dict(" in text
    assert ".len(2)" in text
    assert ".contains('a')" in text


def test_combine_representation_with_list_members():
    base = schema.list(schema.int)
    combination = refine(base, refine.combine(
        schema.list.len(2),
        schema.list(schema.int.min(1)),
    ))

    text = repr(combination)

    assert text.startswith("refine.combine(")
    assert "schema.list(schema.int).len(2)" in text
    assert "schema.list(schema.int.min(1))" in text


def test_combine_representation_with_unresolved_patches():
    combination = refine.combine(
        patch.str.len(3),
        patch.str.contains("a"),
    )

    text = repr(combination)

    assert text.startswith("refine.combine(")
    assert "patch(schema.str.len(3))" in text
    assert "patch(schema.str.contains('a'))" in text
