from typing import Any, Callable, Optional

from d42.declaration.types import Schema

from ._patch import Patch
from ._refiner import _contains_schema, refine

__all__ = ("disable_schema_substitution", "enable_schema_substitution", "is_enabled",)

_original_mod: Optional[Callable[..., Any]] = None


def _schema_and(self: Schema[Any], other: Any) -> Any:
    from ._combine import every

    return every(self, other)


def _schema_rand(self: Schema[Any], other: Any) -> Any:
    from ._combine import every

    return every(other, self)


Schema.__override__("__and__", _schema_and)
Schema.__override__("__rand__", _schema_rand)


def is_enabled() -> bool:
    """Return ``True`` when the schema-aware ``%`` operator is enabled."""
    return _original_mod is not None


def enable_schema_substitution() -> None:
    """Enable ``schema % schema`` as schema refinement.

    ``schema % value`` keeps the original d42 data substitution behaviour.
    The function is idempotent.
    """
    global _original_mod
    if _original_mod is not None:
        return

    original_mod = Schema.__mod__

    def __mod__(self: Schema[Any], other: Any) -> Any:
        if isinstance(other, Patch) or _contains_schema(other):
            return refine(self, other)
        return original_mod(self, other)

    Schema.__override__("__mod__", __mod__)
    _original_mod = original_mod


def disable_schema_substitution() -> None:
    """Restore the original d42 ``%`` operator. Idempotent."""
    global _original_mod
    if _original_mod is None:
        return

    Schema.__override__("__mod__", _original_mod)
    _original_mod = None
