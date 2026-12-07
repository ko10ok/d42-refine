from d42.declaration import Schema

from d42_refine import patch, refine

from .test_refine import unknown


def test_unknown_schema_refine_returns_schema():
    assert isinstance(refine(unknown(1), unknown(1)), Schema)


def test_unknown_schema_patch_refine_returns_schema():
    assert isinstance(refine(unknown(1), patch.custom(unknown(1))), Schema)
