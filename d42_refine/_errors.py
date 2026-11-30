from typing import Any

from th import PathHolder

__all__ = ("RefinementError", "format_path", "make_refinement_error",)


class RefinementError(Exception):
    """Raised when one schema can not be refined with another schema."""


def format_path(path: PathHolder) -> str:
    if len(path) == 0:
        return "$"
    return "$" + "".join(str(operator) for operator in path)


def make_refinement_error(path: PathHolder, message: Any) -> RefinementError:
    return RefinementError(f"{format_path(path)}: {message}")
