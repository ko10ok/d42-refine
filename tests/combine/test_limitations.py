from d42 import schema, validate

from d42_refine import CombineSchema, patch, refine


def test_empty_intersection_is_not_detected_at_construction():
    result = refine(schema.str, refine.combine(
        schema.str.len(5),
        schema.str.len(7),
    ))

    assert isinstance(result, CombineSchema)
    assert validate(result, "abcde").has_errors()
    assert validate(result, "abcdefg").has_errors()


def test_empty_intersection_with_patch_conditions_is_not_detected():
    result = refine(schema.str, refine.combine(
        patch.str.len(5),
        patch.str.len(7),
    ))

    assert isinstance(result, CombineSchema)
    assert validate(result, "abcde").has_errors()
    assert validate(result, "abcdefg").has_errors()


def test_condition_order_is_significant():
    left = refine.combine(schema.str.len(3), schema.str.contains("a"))
    right = refine.combine(schema.str.contains("a"), schema.str.len(3))

    assert left != right
