from pathlib import Path

from ._errors import RefinementError, make_refinement_error
from ._operator import disable_schema_substitution, enable_schema_substitution, is_enabled
from ._refiner import Refiner, is_refinement, refine

__all__ = (
    "Refiner",
    "RefinementError",
    "disable_schema_substitution",
    "enable_schema_substitution",
    "is_enabled",
    "is_refinement",
    "make_refinement_error",
    "refine",
)
__version__ = Path(__file__).with_name("version").read_text(encoding="utf-8").strip()
