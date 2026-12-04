import builtins
from typing import Any, Dict, cast

from d42 import schema
from d42.declaration import GenericSchema, Props, Schema
from d42.declaration.errors import make_invalid_type_error
from d42.declaration.types import DictSchema, ListSchema

__all__ = ("AsIsSchema", "Patch", "as_is", "is_all_keys", "is_as_is", "patch",)


class AsIsSchema(Schema[Props]):
    """Marker that tells a patch to reuse the current schema unchanged."""

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit(self, **kwargs)

    def __call__(self, *keys: Any) -> Dict[Any, "AsIsSchema"]:
        if len(set(keys)) != len(keys):
            raise ValueError("refine.as_is keys must be unique")
        return {key: self for key in keys}

    def all(self) -> Dict[Any, "AsIsSchema"]:
        return {_ALL_KEYS: self}

    def __repr__(self) -> str:
        return "refine.as_is"


class _AllKeys:
    def __repr__(self) -> str:
        return "refine.as_is.all()"


_ALL_KEYS = _AllKeys()
_AS_IS = AsIsSchema()

as_is = _AS_IS


def is_as_is(value: Any) -> bool:
    return isinstance(value, AsIsSchema)


def is_all_keys(value: Any) -> bool:
    return value is _ALL_KEYS


class Patch:
    """A partial schema used by ``refine`` to narrow the current schema."""

    __slots__ = ("schema",)

    def __init__(self, schema_: GenericSchema) -> None:
        self.schema = schema_

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self.schema, name)
        if callable(attr):
            def method(*args: Any, **kwargs: Any) -> Any:
                result = attr(*args, **kwargs)
                return Patch(result) if isinstance(result, Schema) else result
            return method
        if isinstance(attr, Schema):
            return Patch(attr)
        return attr

    def __call__(self, *args: Any, **kwargs: Any) -> "Patch":
        target = self.schema
        result: Any

        if isinstance(target, DictSchema) and len(args) == 1 and isinstance(args[0], dict):
            keys = {
                key: (value.schema if isinstance(value, Patch) else value)
                for key, value in args[0].items()
            }
            result = target(keys)
        elif isinstance(target, ListSchema) and len(args) == 1:
            value = args[0]
            if isinstance(value, list):
                value = [
                    item.schema if isinstance(item, Patch) else item
                    for item in value
                ]
            elif isinstance(value, Patch):
                value = value.schema
            result = target(value)
        else:
            args = tuple(
                value.schema if isinstance(value, Patch) else value
                for value in args
            )
            result = cast(Any, target)(*args, **kwargs)

        if not isinstance(result, Schema):
            raise TypeError(f"{target!r} did not return a schema")
        return Patch(result)

    def len(self, *args: Any, **kwargs: Any) -> "Patch":
        method = getattr(self.schema, "len", None)
        if method is None:
            raise AttributeError(f"{self.schema!r} has no len")
        if args and all(is_as_is(arg) for arg in args):
            return Patch(self.schema.__class__(self.schema.props))
        translated = tuple(... if is_as_is(arg) else arg for arg in args)
        return Patch(method(*translated, **kwargs))

    def min_len(self, value: int) -> "Patch":
        if not hasattr(self.schema.props, "min_len"):
            raise AttributeError(f"{self.schema!r} has no min_len")
        self._check_length(value)
        return Patch(self.schema.__class__(self.schema.props.update(min_len=value)))

    def max_len(self, value: int) -> "Patch":
        if not hasattr(self.schema.props, "max_len"):
            raise AttributeError(f"{self.schema!r} has no max_len")
        self._check_length(value)
        return Patch(self.schema.__class__(self.schema.props.update(max_len=value)))

    def _check_length(self, value: Any) -> None:
        if not isinstance(value, int):
            raise make_invalid_type_error(self.schema, value, (int,))

    def __repr__(self) -> str:
        return f"patch({self.schema!r})"


class _PatchNamespace:
    int = Patch(schema.int)
    float = Patch(schema.float)
    str = Patch(schema.str)
    bytes = Patch(schema.bytes)
    bool = Patch(schema.bool)
    none = Patch(schema.none)
    date = Patch(schema.date)
    datetime = Patch(schema.datetime)
    uuid4 = Patch(schema.uuid4)
    list = Patch(schema.list)
    dict = Patch(schema.dict)
    any = Patch(schema.any)

    @staticmethod
    def custom(schema_: GenericSchema) -> Patch:
        if not isinstance(schema_, Schema):
            raise TypeError(f"{schema_!r} is not a schema")
        return Patch(schema_)

    @staticmethod
    def alias(name: builtins.str, type_: Any) -> Patch:
        if isinstance(type_, Patch):
            type_ = type_.schema
        return Patch(schema.alias(name, type_))


patch = _PatchNamespace()
