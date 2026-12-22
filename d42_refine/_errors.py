from typing import Any

from d42.substitution.errors import SubstitutionError
from th import PathHolder

__all__ = (
    "CombineApplicationError",
    "CombineConstructionError",
    "CombineError",
    "EveryApplicationError",
    "EveryConditionError",
    "EveryError",
    "PatchConstructionError",
    "RefinementError",
    "format_path",
    "make_refinement_error",
)


class RefinementError(SubstitutionError):
    """Raised when one schema can not be refined with another schema.

    It is also a :class:`d42.substitution.errors.SubstitutionError`, so callers
    that already handle failed data substitution catch refinement failures too.
    """


class PatchConstructionError(ValueError):
    """Raised while a patch is being built and can not be represented."""


class EveryError(RefinementError):
    """Raised when an ``every`` combination can not be built or applied."""


class EveryConditionError(EveryError, ValueError, TypeError):
    """Raised when conditions passed to ``every`` or ``&`` are invalid."""


class EveryApplicationError(EveryError, TypeError):
    """Raised when an unresolved ``every`` condition is used outside refine."""


# Backwards-compatible names from when ``every`` was called ``combine``.
CombineError = EveryError
CombineConstructionError = EveryConditionError
CombineApplicationError = EveryApplicationError


def format_path(path: PathHolder) -> str:
    if len(path) == 0:
        return "$"
    return "$" + "".join(str(operator) for operator in path)


def make_refinement_error(path: PathHolder, message: Any) -> RefinementError:
    return RefinementError(f"{format_path(path)}: {message}")
