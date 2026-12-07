
from baby_steps import given, then, when
from d42 import schema
from d42.substitution.errors import SubstitutionError
from district42_exp_types.unordered import UnorderedSchema, unordered_schema  # noqa: F401
from pytest import raises

from d42_refine import refine


def test_unordered_typed_data_substitution():
    with given:
        base = schema.unordered(schema.int)

    with when:
        res = refine(base, [1, 2])

    with then:
        assert res == schema.unordered([schema.int(1), schema.int(2)])


def test_unordered_data_substitution_error():
    with given:
        base = schema.unordered(schema.int)

    with when, raises(SubstitutionError):
        refine(base, ["not-an-int"])

    with then:
        pass
