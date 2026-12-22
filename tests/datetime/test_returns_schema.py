from datetime import datetime

import pytest
from d42 import schema
from d42.declaration import Schema

from d42_refine import refine

SKIP_REASON = "datetime min/max support is disabled until d42 supports it"


def test_datetime_refine_returns_schema():
    assert isinstance(refine(schema.datetime, schema.datetime), Schema)


def test_datetime_refine_data_returns_schema():
    value = datetime(2024, 1, 1, 12, 0)

    assert isinstance(refine(schema.datetime, value), Schema)


@pytest.mark.skip(reason=SKIP_REASON)
def test_datetime_bounds_refine_returns_schema():
    current = schema.datetime.min(datetime(2024, 1, 1, 12, 0))
    narrow = schema.datetime.min(datetime(2024, 2, 1, 12, 0))

    assert isinstance(refine(current, narrow), Schema)
