from datetime import date, datetime
from uuid import UUID

import pytest
from d42 import optional, schema
from d42.declaration import Schema

from d42_refine import refine

UUID_VALUE = UUID("00000000-0000-4000-8000-000000000001")


@pytest.mark.parametrize(("base", "narrow"), [
    (schema.none, schema.none),
    (schema.bool, schema.bool(True)),
    (schema.int.min(1), schema.int.min(3)),
    (schema.int.min(0).max(1), schema.bool),
    (schema.float.min(1.0), schema.float.min(2.0)),
    (schema.str.len(1, 10), schema.str.len(3, 5)),
    (schema.str.contains("cat"), schema.str.contains("cat and dog")),
    (schema.bytes.len(1, 10), schema.bytes.len(3, 5)),
    (schema.str, schema.str("abc")),
    (schema.date, schema.date(date(2024, 1, 1))),
    (schema.date, schema.datetime(datetime(2024, 1, 1))),
    (schema.uuid4, schema.uuid4(UUID_VALUE)),
    (schema.list(schema.int), schema.list(schema.int.min(1))),
    (
        schema.list([schema.int, schema.str, ...]),
        schema.list([schema.int.min(1), schema.str.len(2), schema.bool, ...]),
    ),
    (
        schema.dict({"id": schema.int, optional("name"): schema.str}),
        schema.dict({"id": schema.int.min(1), "name": schema.str.len(2)}),
    ),
    (
        schema.any(schema.int, schema.str),
        schema.any(schema.int.min(1), schema.str.len(2)),
    ),
    (schema.int, schema.any(schema.int(1), schema.int(2))),
    (schema.alias("UserId", schema.int.min(1)), schema.int.min(10)),
])
def test_refine_returns_schema(base, narrow):
    assert isinstance(refine(base, narrow), Schema)


@pytest.mark.parametrize(("base", "value"), [
    (schema.int, 1),
    (schema.str, "abc"),
    (schema.list(schema.int), [1, 2, 3]),
    (schema.dict({"id": schema.int}), {"id": 1}),
])
def test_refine_data_returns_schema(base, value):
    assert isinstance(refine(base, value), Schema)
