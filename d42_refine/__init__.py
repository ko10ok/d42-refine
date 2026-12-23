from pathlib import Path

from . import _operator, _representation  # noqa: F401
from ._combine import MultipleConditionsSchema, every
from ._errors import (
    EveryConditionError,
    EveryError,
    PatchBaseSchemaRequiredError,
    PatchConstructionError,
    RefinementError,
    make_refinement_error,
)
from ._patch import Patch, _RefineNamespace
from ._refiner import Refiner, is_refinement

refine = _RefineNamespace()

__all__ = (
    "MultipleConditionsSchema",
    "PatchBaseSchemaRequiredError",
    "EveryConditionError",
    "EveryError",
    "Patch",
    "PatchConstructionError",
    "Refiner",
    "RefinementError",
    "every",
    "is_refinement",
    "make_refinement_error",
    "refine",
)
__version__ = Path(__file__).with_name("version").read_text(encoding="utf-8").strip()
