from typing import Any

from baby_steps import given, then, when
from d42 import schema
from d42.declaration import Props, Schema
from pytest import raises
from th import PathHolder

from d42_refine import Refiner, RefinementError, refine


class EvenIntSchema(Schema[Props]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit(self, **kwargs)

    def __d42_refine__(self, refiner: Any, *, narrow: Any, path: Any) -> "EvenIntSchema":
        if not isinstance(narrow, EvenIntSchema):
            raise RefinementError("EvenIntSchema can only be refined with EvenIntSchema")
        return EvenIntSchema()


def test_custom_schema_refinement_protocol():
    with given:
        base = EvenIntSchema()
        narrow = EvenIntSchema()

    with when:
        res = refine(base, narrow)

    with then:
        assert res == EvenIntSchema()


def test_custom_schema_refinement_protocol_error():
    with given:
        base = EvenIntSchema()

    with when, raises(RefinementError):
        refine(base, schema.int)


def test_custom_schema_without_protocol_equality():
    with given:
        class CustomSchema(Schema[Props]):
            pass

        base = CustomSchema()
        narrow = CustomSchema()

    with when:
        res = refine(base, narrow)

    with then:
        assert res == base


def test_custom_schema_without_protocol_error():
    with given:
        class BaseSchema(Schema[Props]):
            pass

        class NarrowSchema(Schema[Props]):
            pass

    with when, raises(RefinementError):
        refine(BaseSchema(), NarrowSchema())


def test_refinement_path_can_start_from_nested_field():
    refiner = Refiner()
    path = refiner.child_path(PathHolder(), "user")
    base = schema.dict({"id": schema.int.min(1)})
    narrow = schema.dict({"id": schema.int.min(0)})

    with raises(RefinementError) as exception:
        refiner.refine(base, narrow, path)

    assert str(exception.value).startswith("$['user']['id']")
