from d42 import represent, schema

from d42_refine import refine


def test_combine_representation():
    combination = refine(schema.str, refine.every(
        schema.str.len(10),
        schema.str.contains("a"),
    ))

    assert repr(combination) == (
        "refine.every(schema.str.len(10), schema.str.contains('a'))"
    )
    assert represent(combination) == repr(combination)


def test_standalone_combine_representation():
    combination = refine.every(
        schema.str.len(10),
        schema.str.contains("a"),
    )

    assert repr(combination) == (
        "refine.every(schema.str.len(10), schema.str.contains('a'))"
    )
    assert represent(combination) == repr(combination)


def test_combine_representation_nested_in_dict():
    sch = schema.dict({
        "name": refine.every(
            schema.str.len(10),
            schema.str.contains("a"),
        ),
    })

    text = repr(sch)

    assert "refine.every(" in text
    assert "schema.str.len(10)" in text
    assert "schema.str.contains('a')" in text


def test_combine_representation_with_dict_members():
    base = schema.dict({"name": schema.str})
    combination = refine(base, refine.every(
        schema.dict({"name": schema.str.len(2)}),
        schema.dict({"name": schema.str.contains("a")}),
    ))

    text = repr(combination)

    assert text.startswith("refine.every(")
    assert "schema.dict(" in text
    assert ".len(2)" in text
    assert ".contains('a')" in text


def test_combine_representation_with_list_members():
    base = schema.list(schema.int)
    combination = refine(base, refine.every(
        refine.list.len(2),
        refine.list(refine.int.min(1)),
    ))

    text = repr(combination)

    assert text.startswith("refine.every(")
    assert "schema.list(schema.int).len(2)" in text
    assert "schema.list(schema.int.min(1))" in text


def test_combine_representation_with_unresolved_patches():
    combination = refine.every(
        refine.str.len(3),
        refine.str.contains("a"),
    )

    text = repr(combination)

    assert text.startswith("refine.every(")
    assert "refine.custom(schema.str.len(3))" in text
    assert "refine.custom(schema.str.contains('a'))" in text
