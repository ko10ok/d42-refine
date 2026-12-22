from d42 import fake, schema
from pytest import raises

from d42_refine import patch, refine


def test_fake_standalone_combine_with_schema_conditions_raises():
    combination = refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    )

    with raises(NotImplementedError, match="does not support fake"):
        fake(combination)


def test_fake_unresolved_combine_raises_apply_error():
    unresolved = refine.every(
        patch.str.len(3),
        patch.str.contains("a"),
    )

    with raises(TypeError, match="base schema"):
        fake(unresolved)


def test_fake_combine_raises():
    combination = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    with raises(NotImplementedError, match="does not support fake"):
        fake(combination)


def test_invert_combine_raises():
    combination = refine(schema.str, refine.every(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    with raises(NotImplementedError, match="does not support fake or ~"):
        ~combination
