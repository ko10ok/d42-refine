from typing import Any

from d42.substitution.errors import SubstitutionError
from th import PathHolder

__all__ = (
    "CombineApplicationError",
    "CombineConstructionError",
    "CombineError",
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


class CombineError(RefinementError):
    """Raised when a combination can not be built or applied."""


class CombineConstructionError(CombineError, ValueError, TypeError):
    """Raised when combine conditions are invalid before application."""


class CombineApplicationError(CombineError, TypeError):
    """Raised when an unresolved combination is used outside refine."""


def format_path(path: PathHolder) -> str:
    if len(path) == 0:
        return "$"
    return "$" + "".join(str(operator) for operator in path)


def make_refinement_error(path: PathHolder, message: Any) -> RefinementError:
    return RefinementError(f"{format_path(path)}: {message}")
