from pathlib import Path

from . import _representation  # noqa: F401
from ._combine import CombineSchema, combine
from ._errors import (
    CombineApplicationError,
    CombineConstructionError,
    CombineError,
    PatchConstructionError,
    RefinementError,
    make_refinement_error,
)
from ._operator import disable_schema_substitution, enable_schema_substitution, is_enabled
from ._patch import Patch, patch
from ._patcher import complete
from ._refiner import Refiner, is_refinement, refine

setattr(refine, "combine", combine)

__all__ = (
    "CombineApplicationError",
    "CombineConstructionError",
    "CombineError",
    "CombineSchema",
    "Patch",
    "PatchConstructionError",
    "Refiner",
    "RefinementError",
    "combine",
    "complete",
    "disable_schema_substitution",
    "enable_schema_substitution",
    "is_enabled",
    "is_refinement",
    "make_refinement_error",
    "patch",
    "refine",
)
__version__ = Path(__file__).with_name("version").read_text(encoding="utf-8").strip()
