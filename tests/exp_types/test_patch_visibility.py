import inspect
import os
import subprocess
import sys
from typing import Any

import pytest
from d42 import schema

from d42_refine import Patch, refine


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )


def test_import_does_not_load_exp_types():
    _run(
        "import sys\n"
        "import d42_refine\n"
        "loaded = [m for m in sys.modules if m.startswith('district42_exp_types')]\n"
        "assert not loaded, loaded\n"
        "from d42 import schema\n"
        "assert not hasattr(schema, 'numeric')\n"
        "assert not hasattr(schema, 'sdict')\n"
        "assert not hasattr(schema, 'unordered')\n"
    )


@pytest.mark.parametrize("name", ["numeric", "sdict", "unordered"])
def test_patch_ext_attributes_are_statically_visible(name: str):
    assert isinstance(inspect.getattr_static(refine, name), property)
    assert name in dir(refine)


@pytest.mark.parametrize("name", ["numeric", "sdict", "unordered"])
def test_patch_ext_without_registration_raises_explicit_error(name: str):
    _run(
        "from d42_refine import refine, PatchConstructionError\n"
        f"try:\n"
        f"    refine.{name}\n"
        "except PatchConstructionError as exc:\n"
        f"    assert 'district42_exp_types.{name}' in str(exc), exc\n"
        "else:\n"
        "    raise AssertionError('expected PatchConstructionError')\n"
        "from d42 import schema\n"
        f"assert not hasattr(schema, '{name}')\n"
    )


def test_patch_numeric_after_registration_works():
    import district42_exp_types.numeric  # noqa: F401

    assert isinstance(refine.numeric.min(1), Patch)


def test_patch_sdict_after_registration_works():
    import district42_exp_types.sdict  # noqa: F401

    assert isinstance(refine.sdict({}), Patch)


def test_patch_unordered_after_registration_works():
    import district42_exp_types.unordered  # noqa: F401

    assert isinstance(refine.unordered([schema.int]), Patch)


def test_patch_sdict_preserves_sdict_class():
    import district42_exp_types.sdict  # noqa: F401
    from district42_exp_types.sdict import SDictSchema

    result: Any = refine.sdict({"a": refine.int.min(1)})

    assert isinstance(result.schema, SDictSchema)
