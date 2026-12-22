from datetime import datetime

import pytest
from d42 import schema

from d42_refine import is_refinement

SKIP_REASON = "datetime min/max support is disabled until d42 supports it"


def test_is_refinement_valid_refinement():
    value = datetime(2024, 1, 1, 12, 0)

    assert is_refinement(schema.datetime, schema.datetime(value)) is True


def test_is_refinement_invalid_refinement():
    current = schema.datetime(datetime(2024, 1, 1, 12, 0))
    narrow = schema.datetime(datetime(2024, 1, 2, 12, 0))

    assert is_refinement(current, narrow) is False


@pytest.mark.skip(reason=SKIP_REASON)
def test_is_refinement_datetime_bounds():
    current = schema.datetime.min(datetime(2024, 1, 1, 12, 0))
    narrow = schema.datetime.min(datetime(2024, 2, 1, 12, 0))

    assert is_refinement(current, narrow) is True


@pytest.mark.skip(reason=SKIP_REASON)
def test_is_refinement_datetime_wider_bounds():
    current = schema.datetime.min(datetime(2024, 2, 1, 12, 0))
    narrow = schema.datetime.min(datetime(2024, 1, 1, 12, 0))

    assert is_refinement(current, narrow) is False
