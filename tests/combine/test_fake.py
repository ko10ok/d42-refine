from d42 import fake, schema
from pytest import raises

from d42_refine import patch, refine


def test_fake_standalone_combine_with_schema_conditions_raises():
    combination = refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    )

    with raises(NotImplementedError, match="validation"):
        fake(combination)


def test_fake_unresolved_combine_raises_apply_error():
    unresolved = refine.combine(
        patch.str.len(3),
        patch.str.contains("a"),
    )

    with raises(TypeError, match="apply"):
        fake(unresolved)


def test_fake_combine_raises():
    combination = refine(schema.str, refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    with raises(NotImplementedError, match="validation"):
        fake(combination)


def test_invert_combine_raises():
    combination = refine(schema.str, refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    with raises(NotImplementedError, match="validation"):
        ~combination
