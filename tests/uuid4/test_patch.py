from typing import Any
from uuid import UUID

import pytest
from d42 import schema
from pytest import raises

from d42_refine import RefinementError, patch, refine

UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")
OTHER_UUID_VALUE = UUID("00000000-0000-4000-8000-000000000002")


@pytest.mark.parametrize(("current", "patch_schema", "expected"), [
    (schema.uuid4, patch.uuid4, schema.uuid4),
    (schema.uuid4(UUID_VALUE), patch.uuid4(UUID_VALUE), schema.uuid4(UUID_VALUE)),
    (schema.uuid4(UUID_VALUE), patch.uuid4, schema.uuid4(UUID_VALUE)),
])
def test_uuid4_patch_narrows(current: Any, patch_schema: Any, expected: Any):
    assert refine(current, patch_schema) == expected


@pytest.mark.parametrize(("current", "patch_schema"), [
    (schema.uuid4(UUID_VALUE), patch.uuid4(OTHER_UUID_VALUE)),
])
def test_uuid4_patch_widens_error(current: Any, patch_schema: Any):
    with raises(RefinementError):
        refine(current, patch_schema)
