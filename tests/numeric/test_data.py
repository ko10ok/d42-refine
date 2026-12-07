
import pytest
from baby_steps import given, then, when
from d42 import schema
from d42.substitution.errors import SubstitutionError
from district42_exp_types.numeric import NumericSchema, schema_numeric  # noqa: F401
from pytest import raises

from d42_refine import refine


def test_numeric_data_substitution():
    with given:
        base = schema.numeric.min(1)

    with when:
        res = refine(base, "5")

    with then:
        assert res == schema.numeric("5").min(1)


@pytest.mark.parametrize("value", ["0", "not-a-number"])
def test_numeric_data_substitution_error(value: str):
    with given:
        base = schema.numeric.min(1)

    with when, raises(SubstitutionError):
        refine(base, value)

    with then:
        pass
