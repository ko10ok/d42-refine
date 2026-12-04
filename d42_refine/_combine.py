from copy import deepcopy
from typing import Any, Iterable, List, Tuple, cast

from d42.declaration import GenericSchema, Props, Schema
from d42.validation import ValidationResult
from d42.validation.errors import SchemaMismatchValidationError
from niltype import Nil, Nilable
from th import PathHolder

from ._errors import make_refinement_error
from ._patch import Patch, is_as_is

__all__ = (
    "CombineProps",
    "CombineSchema",
    "CombineValidationError",
    "combine",
    "make_combine",
    "refine_combine_base",
    "resolve_combine",
)


class CombineProps(Props):
    """Properties of :class:`CombineSchema`."""

    @property
    def types(self) -> Tuple[Any, ...]:
        return cast(Tuple[Any, ...], self.get("types"))


class CombineValidationError(SchemaMismatchValidationError):
    """Aggregate validation error for a failed combination."""

    def format(self, formatter: Any) -> str:
        text = cast(str, formatter.format_schema_missmatch_error(self))
        return text.replace(
            "does not match any of the allowed schemas",
            "does not satisfy all combined schemas",
            1,
        )


class CombineSchema(Schema[CombineProps]):
    """A schema that requires a value to satisfy every combined condition."""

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
            result.add_error(CombineValidationError(
                path, value, self.props.types, all_errors,
            ))
        return result

    def __d42_substitute__(self, substitutor: Any, *,
                           value: Any = Nil, **kwargs: Any) -> "CombineSchema":
        _ensure_resolved(self)
        substituted = [
            condition.__accept__(substitutor, value=value, **kwargs)
            for condition in self.props.types
        ]
        return cast(CombineSchema, make_combine(substituted))

    def __d42_represent__(self, representor: Any, *,
                          indent: int = 0, **kwargs: Any) -> str:
        members = [
            repr(condition) if isinstance(condition, Patch)
            else condition.__accept__(representor, indent=indent, **kwargs)
            for condition in self.props.types
        ]
        return "refine.combine({})".format(", ".join(members))

    def __d42_generate__(self, generator: Any, **kwargs: Any) -> Any:
        _ensure_resolved(self)
        raise NotImplementedError(
            "CombineSchema supports validation only and can not generate values"
        )


def _path_child(path: PathHolder, index: int) -> PathHolder:
    return deepcopy(path)[index]


def _is_unresolved(types: Iterable[Any]) -> bool:
    return any(isinstance(condition, Patch) for condition in types)


def _ensure_resolved(schema: CombineSchema) -> None:
    if _is_unresolved(schema.props.types):
        raise TypeError(
            "CombineSchema must apply to a base schema first; "
            "resolve its patches with refine/complete before use"
        )


def make_combine(conditions: Iterable[Any]) -> Any:
    """Build a combination, collapsing a single condition to itself."""
    members = list(conditions)
    if len(members) == 0:
        raise ValueError("refine.combine() requires at least one condition")
    if len(members) == 1:
        return members[0]
    return CombineSchema(CombineProps().update(types=tuple(members)))


def combine(*conditions: Any) -> Any:
    """Combine narrowing schemas or patches into a single condition.

    Every condition is applied independently to the base schema, and a value
    must satisfy all resulting schemas.
    """
    if len(conditions) == 0:
        raise ValueError("refine.combine() requires at least one condition")

    flattened: List[Any] = []
    for condition in conditions:
        if is_as_is(condition):
            raise ValueError("refine.as_is can not be used as a combine condition")
        if isinstance(condition, CombineSchema):
            flattened.extend(condition.props.types)
        elif isinstance(condition, (Patch, Schema)):
            flattened.append(condition)
        else:
            raise TypeError(
                f"combine conditions must be a schema or patch, got {condition!r}"
            )

    return make_combine(flattened)


def _resolve_condition(refiner: Any, base: GenericSchema, condition: Any,
                       path: PathHolder) -> GenericSchema:
    if isinstance(condition, CombineSchema):
        return cast(GenericSchema, resolve_combine(refiner, base, condition, path))

    if isinstance(condition, (Patch, Schema)):
        from ._patcher import _patcher

        completed = _patcher._complete(base, condition, path)
        resolved = cast(GenericSchema, refiner._refine(base, completed, path))
        if isinstance(condition, Schema) and (resolved == base):
            raise make_refinement_error(
                path,
                f"{condition.__class__.__name__} does not narrow the base schema",
            )
        return resolved

    raise TypeError(
        f"combine conditions must be a schema or patch, got {condition!r}"
    )


def resolve_combine(refiner: Any, base: GenericSchema,
                    combination: CombineSchema, path: PathHolder) -> GenericSchema:
    """Resolve every condition of ``combination`` independently against ``base``."""
    resolved: List[GenericSchema] = []
    for index, condition in enumerate(combination.props.types):
        condition_path = _path_child(path, index)
        resolved.append(_resolve_condition(refiner, base, condition, condition_path))
    return cast(GenericSchema, make_combine(resolved))


def refine_combine_base(refiner: Any, base: CombineSchema, narrow: Any,
                        path: PathHolder) -> GenericSchema:
    """Refine a resolved :class:`CombineSchema` used as the base schema."""
    _ensure_resolved(base)

    if isinstance(narrow, Patch):
        from ._patcher import _patcher

        members: List[GenericSchema] = []
        for index, member in enumerate(base.props.types):
            member_path = _path_child(path, index)
            completed = _patcher._complete(member, narrow, member_path)
            members.append(cast(
                GenericSchema, refiner._refine(member, completed, member_path),
            ))
        return cast(GenericSchema, make_combine(members))

    if isinstance(narrow, CombineSchema):
        _ensure_resolved(narrow)
        return cast(GenericSchema, make_combine(
            tuple(base.props.types) + tuple(narrow.props.types)
        ))

    if isinstance(narrow, Schema):
        return cast(GenericSchema, make_combine(
            tuple(base.props.types) + (narrow,)
        ))

    from d42.substitution import substitute

    return cast(GenericSchema, substitute(base, narrow))
