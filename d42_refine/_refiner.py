from copy import deepcopy
from typing import Any, Dict, List, NamedTuple, Optional, Tuple, cast

from d42.declaration import GenericSchema
from d42.declaration.types import (
    AnySchema,
    BoolSchema,
    BytesSchema,
    DateSchema,
    DateTimeSchema,
    DictSchema,
    FloatSchema,
    GenericTypeAliasSchema,
    IntSchema,
    ListSchema,
    NoneSchema,
    Schema,
    StrSchema,
    TypeAliasPropsType,
    UUID4Schema,
    is_absent,
    is_present,
    optional,
)
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from d42.utils import from_native, is_ellipsis
from d42.validation import Formatter, validate
from niltype import Nil, Nilable
from th import PathHolder

from ._combine import MultipleConditionsSchema, refine_combine_base, resolve_combine
from ._errors import RefinementError, make_refinement_error
from ._exp_types import ensure_for
from ._patch import Patch, is_all_keys, is_as_is

__all__ = ("Refiner", "is_refinement", "refine",)

DATETIME_BOUNDS_ENABLED = False


def _schema_name(schema: GenericSchema) -> str:
    return schema.__class__.__name__


def _child(path: PathHolder, key: Any) -> PathHolder:
    return deepcopy(path)[key]


def _unwrap_alias(schema: GenericSchema) -> GenericSchema:
    while isinstance(schema, GenericTypeAliasSchema):
        schema = schema.props.type
    return schema


def _is_missing_visitor_error(exception: AttributeError, refiner: "Refiner") -> bool:
    """Return True for AttributeError raised by a visitor lookup on ``refiner``."""
    name = getattr(exception, "name", None)
    obj = getattr(exception, "obj", None)
    if isinstance(name, str) and name.startswith("visit_"):
        return obj is None or obj is refiner
    return "object has no attribute 'visit_" in str(exception)


def _is_any_schema(schema: GenericSchema) -> bool:
    return isinstance(schema, AnySchema) and (schema.props.types is Nil)


def _contains_schema(value: Any) -> bool:
    """Return ``True`` if ``value`` or one of its nested items is a schema."""
    if isinstance(value, (Schema, Patch)):
        return True
    if isinstance(value, list):
        return any(_contains_schema(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_schema(item) for item in value.values())
    return False


def _contains_ellipsis(value: Any) -> bool:
    """Return ``True`` if ``value`` or one of its nested items is an ellipsis."""
    if is_ellipsis(value):
        return True
    if isinstance(value, list):
        return any(_contains_ellipsis(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_ellipsis(item) for item in value.values())
    return False


def _value_to_schema(value: Any) -> GenericSchema:
    """Return the schema for a data value.

    Native values are delegated to :func:`d42.utils.from_native` so that the
    result follows the same conversion rules as d42 substitution. Containers
    that contain nested schemas are converted recursively, so schema values
    work at any nesting level.
    """
    if isinstance(value, Patch):
        return value.schema
    if isinstance(value, Schema):
        return value
    if isinstance(value, list) and _contains_schema(value):
        return ListSchema()([_value_to_schema(item) for item in value])
    if isinstance(value, dict) and _contains_schema(value):
        return DictSchema()({
            key: _value_to_schema(item) for key, item in value.items()
        })
    return from_native(value)


def _reduce_any(schema: GenericSchema) -> GenericSchema:
    """Collapse ``any`` with a single branch to that branch, recursively."""
    while isinstance(schema, AnySchema) and (schema.props.types is not Nil):
        types = schema.props.types
        if len(types) != 1:
            break
        schema = types[0]
    return schema


def _key_mode(flag: Any) -> str:
    if is_absent(flag):
        return "absent"
    if is_present(flag):
        return "required"
    return "optional" if bool(flag) else "required"


def _flag_from_mode(mode: str) -> Any:
    if mode == "absent":
        return optional.absent
    return mode == "optional"


def _length_interval(props: Any) -> Tuple[int, Optional[int]]:
    if props.len is not Nil:
        return props.len, props.len
    low = props.min_len if props.min_len is not Nil else 0
    high = props.max_len if props.max_len is not Nil else None
    return low, high


class _ListShape(NamedTuple):
    kind: str
    elements: List[GenericSchema]
    type_schema: Nilable[GenericSchema]


def _list_shape(schema: ListSchema) -> _ListShape:
    props = schema.props
    if props.type is not Nil:
        return _ListShape("type", [], props.type)

    elements = props.elements
    if elements is Nil:
        return _ListShape("any", [], Nil)
    if len(elements) == 0:
        return _ListShape("fixed", [], Nil)

    if is_ellipsis(elements[0]) and is_ellipsis(elements[-1]):
        if len(elements) <= 2:
            return _ListShape("any", [], Nil)
        return _ListShape("body", list(elements[1:-1]), Nil)
    if is_ellipsis(elements[0]):
        return _ListShape("tail", list(elements[1:]), Nil)
    if is_ellipsis(elements[-1]):
        return _ListShape("head", list(elements[:-1]), Nil)
    return _ListShape("fixed", list(elements), Nil)


def _list_interval(schema: ListSchema, shape: _ListShape) -> Tuple[int, Optional[int]]:
    if shape.kind == "fixed":
        low: int = len(shape.elements)
        high: Optional[int] = low
    elif shape.kind in ("head", "tail", "body"):
        low = len(shape.elements)
        high = None
    else:
        low = 0
        high = None

    props = schema.props
    if props.len is not Nil:
        low = max(low, props.len)
        high = props.len if high is None else min(high, props.len)
    else:
        if props.min_len is not Nil:
            low = max(low, props.min_len)
        if props.max_len is not Nil:
            high = props.max_len if high is None else min(high, props.max_len)
    return low, high


class Refiner:
    """Refines a schema with a narrower schema.

    The result is the intersection of both schemas. If the second schema can not
    be proven to be a subset of the first one, ``RefinementError`` is raised.
    """

    def _refine(self, base: GenericSchema, narrow: Any, path: PathHolder) -> GenericSchema:
        if not isinstance(base, Schema):
            raise TypeError(f"{base!r} is not a schema")

        ensure_for(base)
        if isinstance(narrow, Schema):
            ensure_for(narrow)

        if isinstance(base, MultipleConditionsSchema):
            return refine_combine_base(self, base, narrow, path)

        if isinstance(narrow, MultipleConditionsSchema):
            return resolve_combine(self, base, narrow, path)

        if isinstance(narrow, Patch):
            from ._patcher import _patcher

            completed = _patcher._complete(base, narrow, path)
            return self._refine(base, completed, path)

        if not isinstance(narrow, Schema):
            return self._apply_data(base, narrow, path)

        narrow = _unwrap_alias(narrow)

        if not isinstance(base, AnySchema) and isinstance(narrow, AnySchema):
            return self._refine_any_narrow(base, narrow, path)

        refine_method = getattr(base, "__d42_refine__", None)
        if refine_method is not None:
            return cast(GenericSchema, refine_method(self, narrow=narrow, path=path))

        refine_base = getattr(narrow, "__d42_refine_base__", None)
        if refine_base is not None:
            return cast(GenericSchema, refine_base(self, base=base, path=path))

        try:
            return cast(
                GenericSchema,
                base.__accept__(cast(Any, self), narrow=narrow, path=path),
            )
        except AttributeError as exception:
            if not _is_missing_visitor_error(exception, self):
                raise
            return self.visit(base, narrow=narrow, path=path)

    def _apply_value(self, base: GenericSchema, narrow: Any,
                     path: PathHolder) -> GenericSchema:
        """Apply a nested value, choosing refinement or substitution by type."""
        if isinstance(narrow, Patch):
            from ._patcher import _patcher

            completed = _patcher._complete(base, narrow, path)
            return self._refine(base, completed, path)

        if isinstance(narrow, MultipleConditionsSchema):
            return resolve_combine(self, base, narrow, path)

        if isinstance(narrow, Schema):
            return self._refine(base, narrow, path)

        return self._apply_data(base, narrow, path)

    def _apply_data(self, base: GenericSchema, narrow: Any,
                    path: PathHolder) -> GenericSchema:
        """Apply raw data, refining schema leaves at every nesting level."""
        ensure_for(base)
        if not isinstance(narrow, (Schema, Patch, MultipleConditionsSchema)):
            prepare_data = getattr(base, "__d42_prepare_data__", None)
            if prepare_data is not None:
                narrow = prepare_data(narrow)

        if isinstance(base, GenericTypeAliasSchema):
            return cast(GenericSchema, substitute(base, narrow))

        if isinstance(narrow, dict) and isinstance(base, DictSchema):
            return self._apply_dict_data(base, narrow, path)

        if isinstance(narrow, list) and isinstance(base, ListSchema):
            return self._apply_list_data(base, narrow, path)

        if _contains_schema(narrow) and not _contains_ellipsis(narrow):
            return self._refine(base, _value_to_schema(narrow), path)

        return cast(GenericSchema, substitute(base, narrow))

    def _apply_dict_data(self, base: DictSchema, data: Dict[Any, Any],
                         path: PathHolder) -> DictSchema:
        source_keys = base.props.keys
        if source_keys is Nil:
            result: Dict[Any, Any] = {...: (..., False)}
        else:
            result = dict(source_keys)

        has_wildcard = ... in result

        for key, value in data.items():
            if is_ellipsis(key):
                return cast(DictSchema, substitute(base, data))

            if key not in result:
                if not has_wildcard:
                    raise SubstitutionError(f"Unknown key {key!r}")
                result[key] = (_value_to_schema(value), False)
                continue

            base_value, base_flag = result[key]

            if is_absent(value):
                if not (is_absent(base_flag) or bool(base_flag)):
                    raise SubstitutionError(
                        f"Cannot use optional.absent for non-optional key {key!r}"
                    )
                result[key] = (base_value, optional.absent)
                continue

            if is_present(value):
                result[key] = (base_value, False)
                continue

            if is_ellipsis(value):
                result[key] = (base_value, False)
                continue

            result[key] = (
                self._apply_value(base_value, value, _child(path, key)),
                False,
            )

        return base.__class__(base.props.update(keys=result))

    def _apply_list_data(self, base: ListSchema, data: List[Any],
                         path: PathHolder) -> ListSchema:
        if _contains_ellipsis(data) or not _contains_schema(data):
            return cast(ListSchema, substitute(base, data))

        shape = _list_shape(base)

        if shape.kind == "fixed":
            if len(data) != len(shape.elements):
                return cast(ListSchema, substitute(base, data))
            elements = [
                self._apply_value(base_element, value, _child(path, index))
                for index, (base_element, value) in enumerate(
                    zip(shape.elements, data)
                )
            ]
            return base.__class__(base.props.update(elements=elements, type=Nil))

        if shape.kind == "type":
            base_type = cast(GenericSchema, shape.type_schema)
            elements = [
                self._apply_value(base_type, value, _child(path, index))
                for index, value in enumerate(data)
            ]
            return base.__class__(base.props.update(elements=elements, type=Nil))

        if shape.kind == "any":
            elements = [_value_to_schema(value) for value in data]
            return base.__class__(base.props.update(elements=elements, type=Nil))

        return self._apply_ellipsis_list_data(base, shape, data, path)

    def _apply_ellipsis_list_data(self, base: ListSchema, shape: _ListShape,
                                  data: List[Any], path: PathHolder) -> ListSchema:
        base_elements = shape.elements
        base_count = len(base_elements)

        if shape.kind == "head":
            if len(data) < base_count:
                return cast(ListSchema, substitute(base, data))
            elements = [
                self._apply_value(base_elements[index], data[index], _child(path, index))
                for index in range(base_count)
            ]
            elements.extend(_value_to_schema(value) for value in data[base_count:])
            return base.__class__(base.props.update(elements=elements, type=Nil))

        if shape.kind == "tail":
            if len(data) < base_count:
                return cast(ListSchema, substitute(base, data))
            offset = len(data) - base_count
            elements = [_value_to_schema(value) for value in data[:offset]]
            elements.extend(
                self._apply_value(base_elements[index], data[offset + index],
                                  _child(path, offset + index))
                for index in range(base_count)
            )
            return base.__class__(base.props.update(elements=elements, type=Nil))

        return self._apply_body_list_data(base, base_elements, data, path)

    def _apply_body_list_data(self, base: ListSchema, base_elements: List[GenericSchema],
                              data: List[Any], path: PathHolder) -> ListSchema:
        base_count = len(base_elements)
        for offset in range(len(data) - base_count + 1):
            try:
                refined = [
                    self._apply_value(base_elements[index], data[offset + index],
                                      _child(path, offset + index))
                    for index in range(base_count)
                ]
            except (RefinementError, SubstitutionError):
                continue
            elements = [_value_to_schema(value) for value in data[:offset]]
            elements.extend(refined)
            elements.extend(
                _value_to_schema(value)
                for value in data[offset + base_count:]
            )
            return base.__class__(base.props.update(elements=elements, type=Nil))

        try:
            return cast(ListSchema, substitute(base, data))
        except AttributeError:
            raise SubstitutionError(
                "List data does not satisfy the base schema"
            ) from None

    def visit(self, schema: GenericSchema, *,
              narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> GenericSchema:
        refine_method = getattr(schema, "__d42_refine__", None)
        if refine_method is not None:
            return cast(GenericSchema, refine_method(self, narrow=narrow, path=path))

        if type(schema) is type(narrow) and schema.props == narrow.props:
            return schema.__class__(narrow.props)

        if type(schema) is type(narrow) and getattr(narrow, "_d42_patch_completed", False):
            validate_hook = getattr(narrow, "__d42_validate_props__", None)
            if validate_hook is not None:
                validate_hook(narrow.props)
            return schema.__class__(narrow.props)

        raise make_refinement_error(
            path,
            f"{_schema_name(schema)} can not be refined with {_schema_name(narrow)}",
        )

    def _expect(self, base: GenericSchema, narrow: GenericSchema,
                expected: Any, path: PathHolder) -> None:
        if not isinstance(narrow, expected):
            raise make_refinement_error(
                path,
                f"{_schema_name(base)} can not be refined with {_schema_name(narrow)}",
            )

    def refine(self, base: GenericSchema, narrow: Any,
               path: Nilable[PathHolder] = Nil) -> GenericSchema:
        """Refine ``base`` with ``narrow``.

        This is the method to call from a custom ``__d42_refine__``
        implementation when a schema contains nested schemas. Pass ``path`` to
        keep error locations accurate.
        """
        return self._refine(base, narrow, PathHolder() if path is Nil else path)

    def child_path(self, path: PathHolder, key: Any) -> PathHolder:
        """Return a copy of ``path`` extended with ``key``."""
        return _child(path, key)

    def _copy(self, schema: GenericSchema) -> GenericSchema:
        return schema.__class__(schema.props)

    def _assert_accepts(self, schema: GenericSchema, value: Any, path: PathHolder) -> None:
        result = validate(schema, value)
        if result.has_errors():
            details = "; ".join(error.format(Formatter()) for error in result.get_errors())
            raise make_refinement_error(
                path,
                f"value {value!r} does not satisfy {schema!r} ({details})",
            )

    def _make_any(self, schemas: List[GenericSchema]) -> GenericSchema:
        if len(schemas) == 1:
            return schemas[0]
        return AnySchema()(*schemas)

    def _refine_any_narrow(self, base: GenericSchema, narrow: AnySchema,
                           path: PathHolder) -> GenericSchema:
        if narrow.props.types is Nil:
            raise make_refinement_error(
                path,
                f"{_schema_name(base)} can not be refined with any value schema",
            )

        refined = [
            self._refine(base, narrow_type, _child(path, index))
            for index, narrow_type in enumerate(narrow.props.types)
        ]
        return self._make_any(refined)

    def _refine_value(self, base: GenericSchema, narrow: GenericSchema,
                      path: PathHolder) -> GenericSchema:
        base_value = base.props.value
        narrow_value = narrow.props.value

        if narrow_value is not Nil:
            self._assert_accepts(base, narrow_value, path)
            return narrow.__class__(narrow.props)

        if base_value is not Nil:
            raise make_refinement_error(
                path,
                f"{_schema_name(narrow)} must fix value {base_value!r} "
                f"to be a subset of {_schema_name(base)}",
            )

        return narrow.__class__(narrow.props)

    def _refine_ordered(self, base: GenericSchema, narrow: GenericSchema,
                        path: PathHolder) -> GenericSchema:
        base_value = base.props.get("value")
        narrow_value = narrow.props.get("value")

        if narrow_value is not Nil:
            self._assert_accepts(base, narrow_value, path)
            return narrow.__class__(narrow.props)

        if base_value is not Nil:
            raise make_refinement_error(
                path,
                f"{_schema_name(narrow)} must fix value {base_value!r} "
                f"to be a subset of {_schema_name(base)}",
            )

        base_min = base.props.get("min")
        base_max = base.props.get("max")
        narrow_min = narrow.props.get("min")
        narrow_max = narrow.props.get("max")

        if base_min is not Nil:
            if (narrow_min is Nil) or (narrow_min < base_min):
                raise make_refinement_error(
                    path,
                    f"{_schema_name(narrow)} allows values less than {base_min!r}",
                )
        if base_max is not Nil:
            if (narrow_max is Nil) or (narrow_max > base_max):
                raise make_refinement_error(
                    path,
                    f"{_schema_name(narrow)} allows values greater than {base_max!r}",
                )

        merged_min = narrow_min if narrow_min is not Nil else base_min
        merged_max = narrow_max if narrow_max is not Nil else base_max
        if (merged_min is not Nil) and (merged_max is not Nil) and (merged_min > merged_max):
            raise make_refinement_error(path, "refined value range is empty")

        props = narrow.props.update(min=merged_min, max=merged_max)
        return narrow.__class__(props)

    def _check_lengths(self, base: GenericSchema, narrow: GenericSchema,
                       path: PathHolder) -> None:
        base_low, base_high = _length_interval(base.props)
        narrow_low, narrow_high = _length_interval(narrow.props)

        if narrow_low < base_low:
            raise make_refinement_error(
                path,
                f"{_schema_name(narrow)} allows shorter values than {_schema_name(base)}",
            )
        if (base_high is not None) and ((narrow_high is None) or (narrow_high > base_high)):
            raise make_refinement_error(
                path,
                f"{_schema_name(narrow)} allows longer values than {_schema_name(base)}",
            )
        if (narrow_high is not None) and (narrow_low > narrow_high):
            raise make_refinement_error(path, "refined value range is empty")

    def visit_none(self, schema: NoneSchema, *,
                   narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> NoneSchema:
        self._expect(schema, narrow, NoneSchema, path)
        return cast(NoneSchema, self._copy(narrow))

    def visit_bool(self, schema: BoolSchema, *,
                   narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> BoolSchema:
        self._expect(schema, narrow, BoolSchema, path)
        return cast(BoolSchema, self._refine_value(schema, narrow, path))

    def visit_int(self, schema: IntSchema, *,
                  narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> IntSchema:
        self._expect(schema, narrow, IntSchema, path)
        return cast(IntSchema, self._refine_ordered(schema, narrow, path))

    def visit_float(self, schema: FloatSchema, *,
                    narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> FloatSchema:
        self._expect(schema, narrow, FloatSchema, path)
        return cast(FloatSchema, self._refine_ordered(schema, narrow, path))

    def visit_str(self, schema: StrSchema, *,
                  narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> StrSchema:
        self._expect(schema, narrow, StrSchema, path)
        narrow = cast(StrSchema, narrow)

        base_value = schema.props.value
        narrow_value = narrow.props.value
        if narrow_value is not Nil:
            self._assert_accepts(schema, narrow_value, path)
            return narrow.__class__(narrow.props)
        if base_value is not Nil:
            raise make_refinement_error(
                path,
                f"StrSchema must fix value {base_value!r} to be a subset of StrSchema",
            )

        self._check_lengths(schema, narrow, path)

        base_substr = schema.props.substr
        narrow_substr = narrow.props.substr
        if base_substr is not Nil:
            if (narrow_substr is Nil) or (base_substr not in narrow_substr):
                raise make_refinement_error(
                    path,
                    f"StrSchema allows values without substring {base_substr!r}",
                )

        base_alphabet = schema.props.alphabet
        narrow_alphabet = narrow.props.alphabet
        if base_alphabet is not Nil:
            if narrow_alphabet is Nil:
                raise make_refinement_error(
                    path,
                    "StrSchema allows characters outside the base alphabet",
                )
            if not set(narrow_alphabet).issubset(set(base_alphabet)):
                raise make_refinement_error(
                    path,
                    "StrSchema allows characters outside the base alphabet",
                )

        base_pattern = schema.props.pattern
        narrow_pattern = narrow.props.pattern
        if base_pattern is not Nil:
            if narrow_pattern != base_pattern:
                raise make_refinement_error(
                    path,
                    f"StrSchema can not prove that pattern {narrow_pattern!r} "
                    f"is a subset of pattern {base_pattern!r}",
                )

        return narrow.__class__(narrow.props)

    def visit_bytes(self, schema: BytesSchema, *,
                    narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> BytesSchema:
        self._expect(schema, narrow, BytesSchema, path)
        narrow = cast(BytesSchema, narrow)

        base_value = schema.props.value
        narrow_value = narrow.props.value
        if narrow_value is not Nil:
            self._assert_accepts(schema, narrow_value, path)
            return narrow.__class__(narrow.props)
        if base_value is not Nil:
            raise make_refinement_error(
                path,
                f"BytesSchema must fix value {base_value!r} to be a subset of BytesSchema",
            )

        self._check_lengths(schema, narrow, path)
        return narrow.__class__(narrow.props)

    def _refine_list_type_base(self, base: ListSchema, base_shape: _ListShape,
                               narrow: ListSchema, narrow_shape: _ListShape,
                               path: PathHolder) -> ListSchema:
        base_type = cast(GenericSchema, base_shape.type_schema)

        if narrow_shape.kind == "type":
            narrow_type = cast(GenericSchema, narrow_shape.type_schema)
            refined_type = self._refine(base_type, narrow_type, path)
            return narrow.__class__(
                narrow.props.update(type=refined_type, elements=Nil))

        if _is_any_schema(base_type):
            return cast(ListSchema, self._copy(narrow))

        if narrow_shape.kind == "fixed":
            refined_elements = [
                self._refine(base_type, element, _child(path, index))
                for index, element in enumerate(narrow_shape.elements)
            ]
            return narrow.__class__(
                narrow.props.update(elements=refined_elements, type=Nil))

        raise make_refinement_error(
            path,
            "ListSchema allows elements that do not satisfy the base element type",
        )

    def _refine_list_concrete_base_type_narrow(self, base_shape: _ListShape,
                                               narrow: ListSchema,
                                               path: PathHolder) -> ListSchema:
        narrow_type = cast(GenericSchema, narrow.props.type)
        for index, base_element in enumerate(base_shape.elements):
            self._refine(base_element, narrow_type, _child(path, index))
        return cast(ListSchema, self._copy(narrow))

    def _refine_pairwise(self, base_elements: List[GenericSchema],
                         narrow_elements: List[GenericSchema],
                         path: PathHolder) -> List[GenericSchema]:
        return [
            self._refine(base_element, narrow_element, _child(path, index))
            for index, (base_element, narrow_element) in
            enumerate(zip(base_elements, narrow_elements))
        ]

    def _find_alignment(self, base_elements: List[GenericSchema],
                        narrow_elements: List[GenericSchema],
                        path: PathHolder) -> Optional[Tuple[int, List[GenericSchema]]]:
        if len(base_elements) == 0:
            return 0, list(narrow_elements)

        limit = len(narrow_elements) - len(base_elements)
        for offset in range(limit + 1):
            try:
                refined = [
                    self._refine(base_element, narrow_elements[offset + index],
                                 _child(path, offset + index))
                    for index, base_element in enumerate(base_elements)
                ]
            except RefinementError:
                continue
            result = list(narrow_elements)
            result[offset:offset + len(base_elements)] = refined
            return offset, result
        return None

    def _refine_list_fixed_narrow(self, base_shape: _ListShape,
                                  narrow: ListSchema, narrow_shape: _ListShape,
                                  path: PathHolder) -> ListSchema:
        base_elements = base_shape.elements
        narrow_elements = narrow_shape.elements
        base_count = len(base_elements)
        narrow_count = len(narrow_elements)

        if base_shape.kind == "fixed":
            if base_count != narrow_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base has {base_count}",
                )
            refined = self._refine_pairwise(base_elements, narrow_elements, path)
        elif base_shape.kind == "head":
            if narrow_count < base_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base requires at least {base_count}",
                )
            refined = list(narrow_elements)
            refined[:base_count] = self._refine_pairwise(
                base_elements, narrow_elements[:base_count], path)
        elif base_shape.kind == "tail":
            if narrow_count < base_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base requires at least {base_count}",
                )
            refined = list(narrow_elements)
            offset = narrow_count - base_count
            refined[offset:] = self._refine_pairwise(
                base_elements, narrow_elements[offset:], path)
        else:
            if narrow_count < base_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base requires at least {base_count}",
                )
            alignment = self._find_alignment(base_elements, narrow_elements, path)
            if alignment is None:
                raise make_refinement_error(
                    path,
                    "ListSchema does not contain the base element sequence",
                )
            _, refined = alignment

        return narrow.__class__(
            narrow.props.update(elements=refined, type=Nil))

    def _refine_list_head_narrow(self, base_shape: _ListShape,
                                 narrow: ListSchema, narrow_shape: _ListShape,
                                 path: PathHolder) -> ListSchema:
        base_elements = base_shape.elements
        narrow_elements = narrow_shape.elements
        base_count = len(base_elements)
        narrow_count = len(narrow_elements)

        if base_shape.kind == "head":
            if narrow_count < base_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base requires at least {base_count}",
                )
            refined = list(narrow_elements)
            refined[:base_count] = self._refine_pairwise(
                base_elements, narrow_elements[:base_count], path)
            return narrow.__class__(
                narrow.props.update(elements=cast(Any, refined) + cast(Any, [...]), type=Nil))

        if base_shape.kind == "body":
            alignment = self._find_alignment(base_elements, narrow_elements, path)
            if alignment is None:
                raise make_refinement_error(
                    path,
                    "ListSchema does not contain the base element sequence",
                )
            _, refined = alignment
            return narrow.__class__(
                narrow.props.update(elements=cast(Any, refined) + cast(Any, [...]), type=Nil))

        if base_shape.kind == "fixed":
            if narrow_count != len(base_elements):
                raise make_refinement_error(
                    path,
                    "ListSchema with ellipsis can not be a subset of a fixed base list "
                    "unless its length is fixed",
                )
            refined = self._refine_pairwise(base_elements, narrow_elements, path)
            return narrow.__class__(
                narrow.props.update(elements=refined, type=Nil))

        raise make_refinement_error(
            path,
            "ListSchema with a head ellipsis can not be refined with a tail ellipsis",
        )

    def _refine_list_tail_narrow(self, base_shape: _ListShape,
                                 narrow: ListSchema, narrow_shape: _ListShape,
                                 path: PathHolder) -> ListSchema:
        base_elements = base_shape.elements
        narrow_elements = narrow_shape.elements
        base_count = len(base_elements)
        narrow_count = len(narrow_elements)

        if base_shape.kind == "tail":
            if narrow_count < base_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base requires at least {base_count}",
                )
            refined = list(narrow_elements)
            offset = narrow_count - base_count
            refined[offset:] = self._refine_pairwise(
                base_elements, narrow_elements[offset:], path)
            return narrow.__class__(
                narrow.props.update(elements=cast(Any, [...]) + cast(Any, refined), type=Nil))

        if base_shape.kind == "body":
            alignment = self._find_alignment(base_elements, narrow_elements, path)
            if alignment is None:
                raise make_refinement_error(
                    path,
                    "ListSchema does not contain the base element sequence",
                )
            _, refined = alignment
            return narrow.__class__(
                narrow.props.update(elements=cast(Any, [...]) + cast(Any, refined), type=Nil))

        if base_shape.kind == "fixed":
            if narrow_count != len(base_elements):
                raise make_refinement_error(
                    path,
                    "ListSchema with ellipsis can not be a subset of a fixed base list "
                    "unless its length is fixed",
                )
            refined = self._refine_pairwise(base_elements, narrow_elements, path)
            return narrow.__class__(
                narrow.props.update(elements=refined, type=Nil))

        raise make_refinement_error(
            path,
            "ListSchema with a tail ellipsis can not be refined with a head ellipsis",
        )

    def _refine_list_body_narrow(self, base_shape: _ListShape,
                                 narrow: ListSchema, narrow_shape: _ListShape,
                                 path: PathHolder) -> ListSchema:
        base_elements = base_shape.elements
        narrow_elements = narrow_shape.elements
        base_count = len(base_elements)
        narrow_count = len(narrow_elements)

        if base_shape.kind == "body":
            if narrow_count < base_count:
                raise make_refinement_error(
                    path,
                    f"ListSchema has {narrow_count} elements, base requires at least {base_count}",
                )
            alignment = self._find_alignment(base_elements, narrow_elements, path)
            if alignment is None:
                raise make_refinement_error(
                    path,
                    "ListSchema does not contain the base element sequence",
                )
            _, refined = alignment
            elements = cast(Any, [...]) + cast(Any, refined) + cast(Any, [...])
            return narrow.__class__(
                narrow.props.update(elements=elements, type=Nil))

        if base_shape.kind == "fixed":
            if narrow_count != len(base_elements):
                raise make_refinement_error(
                    path,
                    "ListSchema with ellipsis can not be a subset of a fixed base list "
                    "unless its length is fixed",
                )
            refined = self._refine_pairwise(base_elements, narrow_elements, path)
            return narrow.__class__(
                narrow.props.update(elements=refined, type=Nil))

        raise make_refinement_error(
            path,
            "ListSchema with a body ellipsis can not be refined with a head or tail ellipsis",
        )

    def visit_list(self, schema: ListSchema, *,
                   narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> ListSchema:
        if not isinstance(narrow, ListSchema):
            raise make_refinement_error(
                path,
                f"ListSchema can not be refined with {_schema_name(narrow)}",
            )

        if schema.props.unique and not narrow.props.unique:
            raise make_refinement_error(
                path,
                "ListSchema allows non-unique elements but the base schema requires unique ones",
            )

        base_shape = _list_shape(schema)
        narrow_shape = _list_shape(narrow)

        base_low, base_high = _list_interval(schema, base_shape)
        narrow_low, narrow_high = _list_interval(narrow, narrow_shape)
        if narrow_low < base_low:
            raise make_refinement_error(
                path,
                "ListSchema allows shorter lists than the base schema",
            )
        if (base_high is not None) and ((narrow_high is None) or (narrow_high > base_high)):
            raise make_refinement_error(
                path,
                "ListSchema allows longer lists than the base schema",
            )
        if (narrow_high is not None) and (narrow_low > narrow_high):
            raise make_refinement_error(path, "refined list length range is empty")

        base_kind = base_shape.kind
        narrow_kind = narrow_shape.kind

        if (narrow_kind == "any") and (narrow_low == 0) and (narrow_high == 0):
            return cast(ListSchema, self._copy(narrow))

        if base_kind == "any":
            return cast(ListSchema, self._copy(narrow))
        if base_kind == "type":
            return self._refine_list_type_base(schema, base_shape, narrow, narrow_shape, path)
        if narrow_kind == "type":
            return self._refine_list_concrete_base_type_narrow(base_shape, narrow, path)
        if narrow_kind == "fixed":
            return self._refine_list_fixed_narrow(
                base_shape, narrow, narrow_shape, path)
        if narrow_kind == "head":
            return self._refine_list_head_narrow(
                base_shape, narrow, narrow_shape, path)
        if narrow_kind == "tail":
            return self._refine_list_tail_narrow(
                base_shape, narrow, narrow_shape, path)
        if narrow_kind == "body":
            return self._refine_list_body_narrow(
                base_shape, narrow, narrow_shape, path)

        raise make_refinement_error(
            path,
            "ListSchema with an unbounded ellipsis can not be refined with a constrained base",
        )

    def _combine_key_modes(self, base_mode: str, narrow_mode: str,
                           path: PathHolder, key: Any) -> str:
        if base_mode == "absent":
            if narrow_mode == "absent":
                return "absent"
            raise make_refinement_error(
                path,
                f"key {key!r} is forbidden by the base schema",
            )

        if narrow_mode == "absent":
            if base_mode == "optional":
                return "absent"
            raise make_refinement_error(
                path,
                f"key {key!r} is required by the base schema",
            )

        if base_mode == "required":
            if narrow_mode == "optional":
                raise make_refinement_error(
                    path,
                    f"key {key!r} is required by the base schema but optional in the narrow one",
                )
            return "required"

        return "optional" if narrow_mode == "optional" else "required"

    def _dict_is_any(self, keys: Any) -> bool:
        if keys is Nil:
            return True
        return len(keys) == 1 and ... in keys

    def _dict_result(self, base: DictSchema, narrow: DictSchema,
                     props: Any) -> DictSchema:
        if getattr(type(base), "__d42_sdict__", False):
            return base.__class__(props)
        return narrow.__class__(props)

    def visit_dict(self, schema: DictSchema, *,
                   narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> DictSchema:
        if not isinstance(narrow, DictSchema):
            raise make_refinement_error(
                path,
                f"DictSchema can not be refined with {_schema_name(narrow)}",
            )

        if schema.props.keys is Nil:
            if narrow.props.keys is Nil:
                return self._dict_result(schema, narrow, narrow.props)

            narrow_keys = cast(Dict[Any, Any], narrow.props.keys)
            if any(is_all_keys(key) for key in narrow_keys):
                filtered = {
                    key: value
                    for key, value in narrow_keys.items()
                    if not is_all_keys(key)
                }
                if len(filtered) == 0:
                    return cast(DictSchema, self._copy(schema))
                narrow = narrow.__class__(narrow.props.update(keys=filtered))

            return self._dict_result(schema, narrow, narrow.props)

        if narrow.props.keys is Nil:
            if self._dict_is_any(schema.props.keys):
                return self._dict_result(schema, narrow, narrow.props)
            raise make_refinement_error(
                path,
                "DictSchema allows arbitrary keys but the base schema does not",
            )

        base_keys = cast(Dict[Any, Any], schema.props.keys)
        narrow_keys = cast(Dict[Any, Any], narrow.props.keys)
        keep_all = any(is_all_keys(key) for key in narrow_keys)

        base_has_wildcard = ... in base_keys
        narrow_has_wildcard = ... in narrow_keys
        if narrow_has_wildcard and not base_has_wildcard:
            raise make_refinement_error(
                path,
                "DictSchema allows arbitrary keys but the base schema does not",
            )

        result: Dict[Any, Any] = {}

        for key, (base_value, base_flag) in base_keys.items():
            if is_ellipsis(key):
                if keep_all or narrow_has_wildcard:
                    result[key] = (base_value, base_flag)
                continue
            base_mode = _key_mode(base_flag)
            if key in narrow_keys:
                narrow_value, narrow_flag = narrow_keys[key]
                if is_as_is(narrow_value):
                    result[key] = (base_value, base_flag)
                    continue
                narrow_mode = _key_mode(narrow_flag)
                mode = self._combine_key_modes(base_mode, narrow_mode, _child(path, key), key)
                if mode == "absent":
                    result[key] = (narrow_value, optional.absent)
                else:
                    refined = self._refine(base_value, narrow_value, _child(path, key))
                    result[key] = (refined, _flag_from_mode(mode))
            elif keep_all:
                result[key] = (base_value, base_flag)
            elif base_mode == "absent":
                if narrow_has_wildcard:
                    raise make_refinement_error(
                        _child(path, key),
                        f"key {key!r} is forbidden by the base schema",
                    )
                result[key] = (base_value, base_flag)
            elif (base_mode == "optional") and not narrow_has_wildcard:
                result[key] = (base_value, optional.absent)
            else:
                raise make_refinement_error(
                    _child(path, key),
                    f"key {key!r} is constrained by the base schema "
                    "but is missing in the narrow one",
                )

        for key, (narrow_value, narrow_flag) in narrow_keys.items():
            if is_ellipsis(key) or is_all_keys(key):
                continue
            if key in base_keys:
                continue
            if is_as_is(narrow_value):
                raise make_refinement_error(
                    _child(path, key),
                    f"key {key!r} is unknown for the base schema",
                )
            if not base_has_wildcard:
                raise make_refinement_error(
                    _child(path, key),
                    f"key {key!r} is unknown for the base schema",
                )
            mode = _key_mode(narrow_flag)
            if mode == "absent":
                result[key] = (narrow_value, optional.absent)
            else:
                result[key] = (narrow_value, _flag_from_mode(mode))

        if base_has_wildcard and (keep_all or narrow_has_wildcard):
            result[...] = (..., False)

        return self._dict_result(schema, narrow, narrow.props.update(keys=result))

    def visit_any(self, schema: AnySchema, *,
                  narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> AnySchema:
        base_types = schema.props.types
        if base_types is Nil:
            return cast(AnySchema, self._copy(narrow))

        if isinstance(narrow, AnySchema):
            narrow_types = narrow.props.types
            if narrow_types is Nil:
                raise make_refinement_error(
                    path,
                    "any schema can not be refined with the any value schema",
                )
            refined = [
                self._refine(schema, narrow_type, _child(path, index))
                for index, narrow_type in enumerate(narrow_types)
            ]
            return cast(AnySchema, self._make_any(refined))

        matches = []
        for base_type in base_types:
            try:
                matches.append(self._refine(base_type, narrow, path))
            except RefinementError:
                continue

        if len(matches) == 0:
            raise make_refinement_error(
                path,
                f"{_schema_name(narrow)} does not refine any base any schema branch",
            )

        return cast(AnySchema, self._make_any(matches))

    def visit_type_alias(self, schema: GenericTypeAliasSchema[TypeAliasPropsType], *,
                         narrow: GenericSchema, path: PathHolder,
                         **kwargs: Any) -> GenericTypeAliasSchema[TypeAliasPropsType]:
        refined = self._refine(schema.props.type, narrow, path)
        return schema.__class__(schema.props.update(type=refined))

    def visit_uuid4(self, schema: UUID4Schema, *,
                    narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> UUID4Schema:
        self._expect(schema, narrow, UUID4Schema, path)
        return cast(UUID4Schema, self._refine_value(schema, narrow, path))

    def visit_datetime(self, schema: DateTimeSchema, *,
                       narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> DateTimeSchema:
        self._expect(schema, narrow, DateTimeSchema, path)
        if DATETIME_BOUNDS_ENABLED:
            return cast(DateTimeSchema, self._refine_ordered(schema, narrow, path))
        return cast(DateTimeSchema, self._refine_value(schema, narrow, path))

    def visit_date(self, schema: DateSchema, *,
                   narrow: GenericSchema, path: PathHolder, **kwargs: Any) -> DateSchema:
        self._expect(schema, narrow, DateSchema, path)
        return cast(DateSchema, self._refine_value(schema, narrow, path))


_refiner = Refiner()


def refine(schema: GenericSchema, narrow: Any) -> GenericSchema:
    """Refine ``schema`` with a narrower schema or with data.

    When ``narrow`` is a schema, the result is the intersection of both schemas.
    When ``narrow`` is a :class:`Patch`, the patch is first completed with the
    relevant parts of ``schema`` and then refined strictly.
    When ``narrow`` is data, it is equivalent to ``d42.substitution.substitute``.
    """
    if not isinstance(schema, Schema):
        raise TypeError(f"{schema!r} is not a schema")

    if isinstance(narrow, Patch) and not isinstance(schema, MultipleConditionsSchema):
        from ._patcher import complete

        narrow = complete(schema, narrow)

    return _reduce_any(_refiner.refine(schema, narrow))


def is_refinement(schema: GenericSchema, narrow: Any) -> bool:
    """Return ``True`` if ``narrow`` is a valid refinement of ``schema``."""
    try:
        refine(schema, narrow)
    except (RefinementError, SubstitutionError, TypeError, ValueError):
        return False
    return True
