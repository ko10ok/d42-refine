from uuid import UUID

from d42 import schema
from d42.declaration import Schema

from d42_refine import refine

UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")


def test_uuid4_refine_returns_schema():
    assert isinstance(refine(schema.uuid4, schema.uuid4(UUID_VALUE)), Schema)
