from d42 import schema, validate
from d42.validation import Formatter, ValidationResult
from pytest import raises

from d42_refine import CombineSchema, RefinementError, patch, refine


def _error_text(result: ValidationResult) -> str:
    return "\n".join(error.format(Formatter()) for error in result.get_errors())


def _str_combination() -> CombineSchema:
    return refine(schema.str, refine.combine(
        schema.str.len(10),
        schema.str.contains("a"),
        schema.str.contains("b"),
    ))


def test_standalone_combine_with_schema_conditions_validates():
    combination = refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    )

    assert not validate(combination, "abc").has_errors()

    text = _error_text(validate(combination, "xyz"))

    assert "does not satisfy all combined schemas" in text


def test_validation_passes_when_all_conditions_hold():
    result = validate(_str_combination(), "abcdefghij")

    assert not result.has_errors()


def test_validation_reports_single_failing_condition():
    combination = refine(schema.str, refine.combine(
        schema.str.len(3),
        schema.str.contains("a"),
    ))

    text = _error_text(validate(combination, "xyz"))

    assert "Schema 1:" not in text
    assert "Schema 2:" in text


def test_validation_aggregates_all_failing_conditions():
    text = _error_text(validate(_str_combination(), "xyz"))

    assert "does not satisfy all combined schemas" in text
    assert "Schema 1:" in text
    assert "Schema 2:" in text
    assert "Schema 3:" in text


def test_validation_formats_nested_any_errors():
    base = schema.any(schema.int, schema.str)
    combination = refine(base, refine.combine(
        schema.any(schema.int.min(1), schema.str),
        schema.any(schema.int, schema.str.len(2)),
    ))

    text = _error_text(validate(combination, 1.5))

    assert "does not satisfy all combined schemas" in text
    assert "does not match any of the allowed schemas" in text


def test_combine_flattens_nested_and_reports_each_condition():
    combination = refine(schema.str, refine.combine(
        refine.combine(schema.str.len(3), schema.str.contains("a")),
        schema.str.contains("b"),
    ))

    text = _error_text(validate(combination, "x"))

    assert len(combination.props.types) == 3
    assert "Schema 1:" in text
    assert "Schema 2:" in text
    assert "Schema 3:" in text


def test_schema_condition_must_narrow_on_its_own():
    base = schema.str.len(5, 10)

    with raises(RefinementError):
        refine(base, refine.combine(
            schema.str.len(6),
            schema.str.contains("a"),
        ))


def test_patch_condition_inherits_the_base():
    base = schema.str.len(5, 10)

    result = refine(base, refine.combine(
        schema.str.len(6),
        patch.str.contains("a"),
    ))

    assert not validate(result, "abcdef").has_errors()
    assert validate(result, "abcde").has_errors()


def test_condition_error_has_index_and_nested_path():
    base = schema.dict({"x": schema.int.min(1).max(10)})
    combination = refine.combine(
        patch.dict({"x": patch.int.min(0)}),
        patch.dict({"x": patch.int.max(10)}),
    )

    with raises(RefinementError) as exception:
        refine(base, combination)

    text = str(exception.value)

    assert "$[0]" in text
    assert "['x']" in text


def test_unresolved_patch_validation_raises():
    combination = refine.combine(
        patch.str.len(3),
        patch.str.contains("a"),
    )

    with raises(TypeError, match="apply"):
        validate(combination, "abc")
