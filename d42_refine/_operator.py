from typing import Any, Callable

from d42.declaration.types import Schema

from ._combine import MultipleConditionsSchema
from ._patch import Patch
from ._refiner import _contains_schema, refine

__all__ = (
    "disable_global_schema_substitution",
    "enable_global_schema_substitution",
    "is_global_schema_substitution_enabled",
)

_original_mod: Callable[..., Any] = Schema.__mod__
_global_enabled = False


def _schema_and(self: Schema[Any], other: Any) -> Any:
    from ._combine import every

    return every(self, other)


def _schema_rand(self: Schema[Any], other: Any) -> Any:
    from ._combine import every

    return every(other, self)


def _contains_patch(value: Any) -> bool:
    if isinstance(value, Patch):
        return True
    if isinstance(value, MultipleConditionsSchema):
        return any(_contains_patch(condition) for condition in value.props.types)
    if isinstance(value, list):
        return any(_contains_patch(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_patch(item) for item in value.values())
    return False


def _schema_mod(self: Schema[Any], other: Any) -> Any:
    if _contains_patch(other):
        return refine(self, other)
    if _global_enabled and _contains_schema(other):
        return refine(self, other)
    return _original_mod(self, other)


Schema.__override__("__and__", _schema_and)
Schema.__override__("__rand__", _schema_rand)
Schema.__override__("__mod__", _schema_mod)


def is_global_schema_substitution_enabled() -> bool:
    """Return ``True`` when the schema-aware ``%`` operator is enabled."""
    return _global_enabled


def enable_global_schema_substitution() -> None:
    """Enable ``schema % schema`` as schema refinement.

    ``schema % value`` keeps the original d42 data substitution behaviour.
    The function is idempotent.
    """
    global _global_enabled
    _global_enabled = True


def disable_global_schema_substitution() -> None:
    """Restore the original d42 ``%`` operator. Idempotent."""
    global _global_enabled
    _global_enabled = False
