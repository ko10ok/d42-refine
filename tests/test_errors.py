from d42 import schema, validate
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import (
    EveryApplicationError,
    EveryConditionError,
    EveryError,
    PatchConstructionError,
    RefinementError,
    every,
    patch,
    refine,
)


def test_refinement_error_is_substitution_error():
    assert issubclass(RefinementError, SubstitutionError)

    with raises(SubstitutionError) as exception:
        refine(schema.int.min(1), schema.int)

    assert isinstance(exception.value, RefinementError)


def test_patch_construction_error_is_separate_from_refinement_error():
    with raises(PatchConstructionError) as exception:
        patch.dict({"id": patch.as_is})

    assert not isinstance(exception.value, RefinementError)


def test_patch_construction_error_for_wildcard_required():
    with raises(PatchConstructionError):
        patch.dict({...: patch.required})


def test_patch_application_error_is_refinement_error():
    current = schema.dict({"id": schema.int})

    with raises(RefinementError) as exception:
        refine(current, patch.dict({"unknown": patch.str}))

    assert not isinstance(exception.value, PatchConstructionError)


def test_legacy_combine_error_names_are_aliases():
    from d42_refine import CombineApplicationError, CombineConstructionError, CombineError

    assert CombineError is EveryError
    assert CombineConstructionError is EveryConditionError
    assert CombineApplicationError is EveryApplicationError


def test_combine_construction_errors_are_separate():
    with raises(EveryConditionError):
        every()

    with raises(EveryConditionError):
        every(42)


def test_combine_application_error_for_unresolved_combination():
    unresolved = every(patch.str.len(3), patch.str.contains("a"))

    with raises(EveryApplicationError):
        validate(unresolved, "abc")


def test_combine_resolution_error_is_combine_error():
    base = schema.str.len(5, 10)

    with raises(EveryError) as exception:
        refine(base, every(
            schema.str.len(7),
            schema.str,
        ))

    assert "$[1]" in str(exception.value)


def test_combine_base_patch_error_is_combine_error():
    base = refine.every(
        schema.int.min(1),
        schema.int.max(10),
    )

    with raises(EveryError) as exception:
        refine(base, patch.int(11))

    assert "$[1]" in str(exception.value)


def test_refine_requires_a_schema_as_base():
    with raises(TypeError, match="is not a schema"):
        refine(1, schema.int)


def test_refiner_requires_a_schema_as_base():
    from th import PathHolder

    from d42_refine import Refiner

    with raises(TypeError, match="is not a schema"):
        Refiner()._refine(1, schema.int, PathHolder())
