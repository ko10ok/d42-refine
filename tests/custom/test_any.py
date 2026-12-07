from typing import Any

from d42 import schema
from d42.declaration import Props, Schema

from d42_refine import RefinementError, refine


class EvenIntSchema(Schema[Props]):
    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit(self, **kwargs)

    def __d42_refine__(
        self,
        refiner: Any,
        *,
        narrow: Any,
        path: Any,
    ) -> "EvenIntSchema":
        if not isinstance(narrow, EvenIntSchema):
            raise RefinementError(
                "EvenIntSchema can only be refined with EvenIntSchema",
            )
        return EvenIntSchema()


def test_custom_schema_any_branch_splitting():
    base = EvenIntSchema()
    narrow = schema.any(EvenIntSchema(), EvenIntSchema())

    assert refine(base, narrow) == narrow
