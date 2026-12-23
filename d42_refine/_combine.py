from copy import deepcopy
from typing import Any, Iterable, List, Tuple, cast

from d42.declaration import GenericSchema, Props, Schema
from d42.declaration.types import AnySchema
from d42.validation import ValidationResult
from d42.validation.errors import SchemaMismatchValidationError
from niltype import Nil, Nilable
from th import PathHolder

from ._errors import (
    EveryConditionError,
    EveryError,
    PatchBaseSchemaRequiredError,
    RefinementError,
    format_path,
)
from ._patch import Patch, is_as_is

__all__ = (
    "MultipleConditionsProps",
    "MultipleConditionsSchema",
    "EveryValidationError",
    "every",
    "make_combine",
    "refine_combine_base",
    "resolve_combine",
)


class MultipleConditionsProps(Props):
    """Properties of :class:`MultipleConditionsSchema`."""

    @property
    def types(self) -> Tuple[Any, ...]:
        return cast(Tuple[Any, ...], self.get("types"))


class EveryValidationError(SchemaMismatchValidationError):
    """Aggregate validation error for a failed condition set."""

    def format(self, formatter: Any) -> str:
        text = cast(str, formatter.format_schema_missmatch_error(self))
        return text.replace(
            "does not match any of the allowed schemas",
            "does not satisfy all conditions",
            1,
        )


class MultipleConditionsSchema(Schema[MultipleConditionsProps]):
    """A schema that requires a value to satisfy every condition."""

    def __d42_validate__(self, validator: Any, *,
                         value: Any = Nil, path: Nilable[PathHolder] = Nil,
                         **kwargs: Any) -> ValidationResult:
        result = cast(ValidationResult, validator.make_validation_result())
        if path is Nil:
            path = cast(PathHolder, validator.make_path())

        _ensure_resolved(self)

        all_errors = []
        for condition in self.props.types:
            condition_result = cast(
                ValidationResult,
                condition.__accept__(validator, value=value, path=path, **kwargs),
            )
            all_errors.append(list(condition_result.get_errors()))

        if any(all_errors):
            result.add_error(EveryValidationError(
                path, value, self.props.types, all_errors,
            ))
        return result

    def __d42_substitute__(self, substitutor: Any, *,
                           value: Any = Nil, **kwargs: Any) -> "MultipleConditionsSchema":
        _ensure_resolved(self)
        substituted = [
            condition.__accept__(substitutor, value=value, **kwargs)
            for condition in self.props.types
        ]
        return cast(MultipleConditionsSchema, make_combine(substituted))

    def __d42_represent__(self, representor: Any, *,
                          indent: int = 0, **kwargs: Any) -> str:
        members = [
            repr(condition) if isinstance(condition, Patch)
            else condition.__accept__(representor, indent=indent, **kwargs)
            for condition in self.props.types
        ]
        return "refine.every({})".format(", ".join(members))

    def __d42_generate__(self, generator: Any, **kwargs: Any) -> Any:
        _ensure_resolved(self)
        raise NotImplementedError(
            "MultipleConditionsSchema does not support fake or ~: "
            "it supports validation and substitution only, and multiple "
            "conditions may have no common value to generate"
        )


def _path_child(path: PathHolder, index: int) -> PathHolder:
    return deepcopy(path)[index]


def _is_unresolved(types: Iterable[Any]) -> bool:
    return any(isinstance(condition, Patch) for condition in types)


def _ensure_resolved(schema: MultipleConditionsSchema) -> None:
    if _is_unresolved(schema.props.types):
        raise PatchBaseSchemaRequiredError(
            "patch conditions require a base schema for refinement; "
            "use refine(base, combination) or base % combination"
        )


def make_combine(conditions: Iterable[Any]) -> Any:
    """Build a combination, collapsing a single condition to itself."""
    members = list(conditions)
    if len(members) == 0:
        raise EveryConditionError(
            "refine.every() requires at least one condition"
        )
    if len(members) == 1:
        return members[0]
    return MultipleConditionsSchema(MultipleConditionsProps().update(types=tuple(members)))


def every(*conditions: Any) -> Any:
    """Combine narrowing schemas or patches into a single condition.

    Every condition is applied independently to the base schema, and a value
    must satisfy all resulting schemas.
    """
    if len(conditions) == 0:
        raise EveryConditionError(
            "refine.every() requires at least one condition"
        )

    flattened: List[Any] = []
    for condition in conditions:
        if is_as_is(condition):
            raise EveryConditionError(
                "refine.as_is can not be used as an every condition"
            )
        if isinstance(condition, MultipleConditionsSchema):
            flattened.extend(condition.props.types)
        elif isinstance(condition, (Patch, Schema)):
            flattened.append(condition)
        else:
            raise EveryConditionError(
                f"every conditions must be a schema or patch, got {condition!r}"
            )

    return make_combine(flattened)


def _resolve_condition(refiner: Any, base: GenericSchema, condition: Any,
                       path: PathHolder) -> GenericSchema:
    if isinstance(condition, MultipleConditionsSchema):
        return resolve_combine(refiner, base, condition, path)

    if isinstance(condition, Patch):
        from ._patcher import _patcher

        completed = _patcher._complete(base, condition, path)
        return cast(GenericSchema, refiner._refine(base, completed, path))

    if isinstance(condition, Schema):
        return cast(GenericSchema, refiner._refine(base, condition, path))

    raise EveryConditionError(
        f"every conditions must be a schema or patch, got {condition!r}"
    )


def resolve_combine(refiner: Any, base: GenericSchema,
                    combination: MultipleConditionsSchema, path: PathHolder) -> GenericSchema:
    """Resolve every condition of ``combination`` independently against ``base``."""
    resolved: List[GenericSchema] = []
    for index, condition in enumerate(combination.props.types):
        condition_path = _path_child(path, index)
        try:
            resolved.append(
                _resolve_condition(refiner, base, condition, condition_path)
            )
        except EveryError:
            raise
        except RefinementError as exception:
            raise EveryError(str(exception))
    return cast(GenericSchema, make_combine(resolved))


def refine_combine_base(refiner: Any, base: MultipleConditionsSchema, narrow: Any,
                        path: PathHolder) -> GenericSchema:
    """Refine a resolved :class:`MultipleConditionsSchema` used as the base schema."""
    _ensure_resolved(base)

    if isinstance(narrow, Patch):
        from ._patcher import _patcher

        members: List[GenericSchema] = []
        for index, member in enumerate(base.props.types):
            member_path = _path_child(path, index)
            try:
                completed = _patcher._complete(member, narrow, member_path)
                members.append(cast(
                    GenericSchema,
                    refiner._refine(member, completed, member_path),
                ))
            except EveryError:
                raise
            except RefinementError as exception:
                raise EveryError(str(exception))
        return cast(GenericSchema, make_combine(members))

    if isinstance(narrow, MultipleConditionsSchema):
        _ensure_resolved(narrow)
        extra: List[GenericSchema] = []
        for index, condition in enumerate(narrow.props.types):
            condition_path = _path_child(path, index)
            if isinstance(condition, Patch):
                from ._patcher import _patcher

                completed = _patcher._complete(base, condition, condition_path)
                if isinstance(completed, MultipleConditionsSchema):
                    extra.extend(completed.props.types)
                else:
                    extra.append(completed)
                continue

            if isinstance(condition, Schema):
                _validate_combine_narrow(refiner, base, condition, condition_path)
                extra.append(condition)
                continue

            raise EveryError(
                f"{condition_path}: unsupported combine condition {condition!r}"
            )
        combined = list(base.props.types)
        for condition in extra:
            if condition not in combined:
                combined.append(condition)
        return cast(GenericSchema, make_combine(combined))

    if isinstance(narrow, Schema):
        _validate_combine_narrow(refiner, base, narrow, path)
        return cast(GenericSchema, make_combine(
            tuple(base.props.types) + (narrow,)
        ))

    from d42.substitution import substitute

    return cast(GenericSchema, substitute(base, narrow))


def _validate_combine_narrow(refiner: Any, base: MultipleConditionsSchema,
                             narrow: GenericSchema,
                             path: PathHolder) -> None:
    """Ensure a new condition can intersect the existing combined conditions.

    Adding a condition always narrows or keeps the intersection unchanged, so
    the only invalid input is a condition of an incompatible kind. A wider
    same-kind schema is accepted and has no effect on the result.
    """
    for index, member in enumerate(base.props.types):
        if isinstance(member, AnySchema) or isinstance(narrow, AnySchema):
            continue
        if not isinstance(narrow, member.__class__):
            member_path = _path_child(path, index)
            raise EveryError(
                f"{format_path(member_path)}: "
                f"{narrow.__class__.__name__} is incompatible with combined "
                f"{member.__class__.__name__}"
            )
