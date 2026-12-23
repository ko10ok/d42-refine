import builtins
from typing import Any, Callable, Dict, Tuple, cast

from d42 import schema
from d42.declaration import GenericSchema, Props, Schema
from d42.declaration.errors import make_invalid_type_error
from d42.declaration.types import DictProps, DictSchema, ListSchema, optional
from d42.utils import is_ellipsis
from niltype import Nil

from ._errors import PatchConstructionError
from ._exp_types import ensure_for

__all__ = (
    "AsIsSchema",
    "Patch",
    "is_absent_marker",
    "is_all_keys",
    "is_as_is",
    "is_required_marker",
)


class AsIsSchema(Schema[Props]):
    """Marker that tells a patch to reuse the current schema unchanged."""

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        return visitor.visit(self, **kwargs)

    def __call__(self, *keys: Any) -> Dict[Any, "AsIsSchema"]:
        if len(set(keys)) != len(keys):
            raise PatchConstructionError("refine.as_is keys must be unique")
        return {key: self for key in keys}

    def keys(self) -> Tuple[Any, ...]:
        return (_ALL_KEYS,)

    def __getitem__(self, key: Any) -> "AsIsSchema":
        if key is _ALL_KEYS:
            return self
        raise KeyError(key)

    def __repr__(self) -> str:
        return "refine.as_is"


class _AllKeys:
    def __repr__(self) -> str:
        return "refine.as_is"


_ALL_KEYS = _AllKeys()
_AS_IS = AsIsSchema()

as_is = _AS_IS


class _AbsentMarker:
    """Marker that removes an optional dict key or the dict wildcard."""

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        visit = getattr(visitor, "visit", None)
        if visit is None:
            raise PatchConstructionError(
                "refine.absent is only valid inside a patch"
            )
        return visit(self, **kwargs)

    def __d42_represent__(self, representor: Any, **kwargs: Any) -> str:
        return "refine.absent"

    def __repr__(self) -> str:
        return "refine.absent"


class _RequiredMarker:
    """Marker that makes an existing optional dict key required."""

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        visit = getattr(visitor, "visit", None)
        if visit is None:
            raise PatchConstructionError(
                "refine.required is only valid inside a patch"
            )
        return visit(self, **kwargs)

    def __d42_represent__(self, representor: Any, **kwargs: Any) -> str:
        return "refine.required"

    def __repr__(self) -> str:
        return "refine.required"


_ABSENT = _AbsentMarker()
_REQUIRED = _RequiredMarker()


def is_as_is(value: Any) -> bool:
    return isinstance(value, AsIsSchema)


def is_all_keys(value: Any) -> bool:
    return value is _ALL_KEYS


def is_absent_marker(value: Any) -> bool:
    return value is _ABSENT


def is_required_marker(value: Any) -> bool:
    return value is _REQUIRED


def _build_dict_patch(keys: Dict[Any, Any],
                      schema_type: Any = DictSchema) -> DictSchema:
    real_keys: Dict[Any, Any] = {}

    for key, value in keys.items():
        if is_all_keys(key):
            raise PatchConstructionError(
                "refine.as_is is not supported inside refine.dict; "
                "omit the key to keep it"
            )

        if is_ellipsis(key):
            if is_ellipsis(value) or is_absent_marker(value):
                real_keys[key] = (value, False)
                continue
            if is_as_is(value):
                raise PatchConstructionError(
                    "refine.as_is does nothing inside refine.dict; "
                    "omit the key to keep it"
                )
            if is_required_marker(value):
                raise PatchConstructionError(
                    "refine.required can not be used for the ... wildcard"
                )
            raise PatchConstructionError(
                f"Unsupported patch value for ...: {value!r}"
            )

        real_key = key.key if isinstance(key, optional) else key
        if real_key in real_keys:
            raise PatchConstructionError(
                f"duplicate key in refine.dict: {real_key!r}"
            )

        if is_as_is(value):
            raise PatchConstructionError(
                "refine.as_is does nothing inside refine.dict; "
                "omit the key to keep it"
            )

        if is_ellipsis(value):
            raise PatchConstructionError(
                "`...` is only supported as a refine.dict key"
            )

        if isinstance(value, dict):
            value = Patch(_build_dict_patch(value, schema_type))

        real_keys[real_key] = (value, isinstance(key, optional))

    return cast(DictSchema, schema_type(DictProps().update(keys=real_keys)))


def _strip_nested_patches(schema: GenericSchema) -> GenericSchema:
    """Remove partial-patch wrappers left after substituting a patch."""
    if isinstance(schema, DictSchema):
        keys = schema.props.keys
        if keys is not Nil:
            cleaned_keys = {}
            for key, (value, flag) in keys.items():
                if isinstance(value, Patch):
                    value = _strip_nested_patches(value.schema)
                cleaned_keys[key] = (value, flag)
            return schema.__class__(schema.props.update(keys=cleaned_keys))
        return schema

    if isinstance(schema, ListSchema):
        elements = schema.props.elements
        if elements is not Nil:
            cleaned_elements = []
            for element in elements:
                if isinstance(element, Patch):
                    cleaned_elements.append(
                        _strip_nested_patches(element.schema)
                    )
                else:
                    cleaned_elements.append(element)
            return schema.__class__(schema.props.update(elements=cleaned_elements))
        return schema

    return schema


class Patch:
    """A partial schema used by ``refine`` to narrow the current schema."""

    __slots__ = ("schema",)

    def __init__(self, schema_: GenericSchema) -> None:
        ensure_for(schema_)
        self.schema = schema_

    def __accept__(self, visitor: Any, **kwargs: Any) -> Any:
        result = self.schema.__accept__(visitor, **kwargs)
        if not isinstance(result, Schema):
            return result

        from d42.substitution import Substitutor

        if isinstance(visitor, Substitutor):
            result = _strip_nested_patches(result)
        return Patch(result)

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
            keys = args[0]
            prepare = getattr(target, "__d42_prepare_patch_keys__", None)
            if prepare is not None:
                keys = prepare(keys)
            result = _build_dict_patch(keys, target.__class__)
        elif isinstance(target, ListSchema) and len(args) == 1:
            value = args[0]
            if isinstance(value, list):
                for index, element in enumerate(value):
                    if is_ellipsis(element) and index not in (0, len(value) - 1):
                        raise PatchConstructionError(
                            "`...` must be first or last element"
                        )
                result = target.__class__(target.props.update(elements=value))
            elif isinstance(value, Patch):
                result = target.__class__(target.props.update(type=value))
            else:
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

    def __and__(self, other: Any) -> Any:
        from ._combine import every

        return every(self, other)

    def __rand__(self, other: Any) -> Any:
        from ._combine import every

        return every(other, self)

    def __repr__(self) -> str:
        return f"refine.custom({self.schema!r})"


_EXP_PATCH_MODULES = {
    "numeric": "district42_exp_types.numeric",
    "sdict": "district42_exp_types.sdict",
    "unordered": "district42_exp_types.unordered",
}


def _registered_patch(name: str) -> Patch:
    try:
        ext_schema = getattr(schema, name)
    except AttributeError:
        module = _EXP_PATCH_MODULES[name]
        raise PatchConstructionError(
            f"refine.{name} is unavailable: {module} is not imported/registered. "
            f"Import {module} first, or use refine.custom(schema.{name})."
        ) from None
    return Patch(ext_schema)


class _RefineNamespace:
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

    @property
    def numeric(self) -> Patch:
        return _registered_patch("numeric")

    @property
    def sdict(self) -> Patch:
        return _registered_patch("sdict")

    @property
    def unordered(self) -> Patch:
        return _registered_patch("unordered")

    as_is = _AS_IS
    absent = _ABSENT
    required = _REQUIRED

    @staticmethod
    def custom(schema_: GenericSchema) -> Patch:
        if isinstance(schema_, Patch):
            return schema_
        if not isinstance(schema_, Schema):
            raise PatchConstructionError(f"{schema_!r} is not a schema")
        return Patch(schema_)

    @staticmethod
    def alias(name: builtins.str, type_: Any) -> Patch:
        if isinstance(type_, Patch):
            type_ = type_.schema
        return Patch(schema.alias(name, type_))

    @property
    def every(self) -> Callable[..., Any]:
        from ._combine import every as _every

        return _every

    @staticmethod
    def enable_global_schema_substitution() -> None:
        from ._operator import enable_global_schema_substitution as _enable

        _enable()

    @staticmethod
    def disable_global_schema_substitution() -> None:
        from ._operator import disable_global_schema_substitution as _disable

        _disable()

    @staticmethod
    def is_global_schema_substitution_enabled() -> builtins.bool:
        from ._operator import is_global_schema_substitution_enabled as _is_enabled

        return _is_enabled()

    def __call__(self, schema_: GenericSchema, narrow: Any) -> GenericSchema:
        from ._refiner import refine as _refine

        return _refine(schema_, narrow)
