from typing import Any, Dict, Iterable, List, Optional, cast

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
    UUID4Schema,
    optional,
)
from d42.utils import is_ellipsis
from d42.validation import Formatter, validate
from niltype import Nil, Nilable
from th import PathHolder

from ._combine import MultipleConditionsSchema, _ensure_resolved, make_combine, resolve_combine
from ._errors import RefinementError, make_refinement_error
from ._exp_types import ensure_for
from ._patch import Patch, is_absent_marker, is_all_keys, is_as_is, is_required_marker
from ._refiner import (
    DATETIME_BOUNDS_ENABLED,
    _child,
    _key_mode,
    _length_interval,
    _list_interval,
    _list_shape,
    _ListShape,
    _unwrap_alias,
    _value_to_schema,
)

__all__ = ("Patcher", "complete",)


def _schema_name(schema: GenericSchema) -> str:
    return schema.__class__.__name__


def _has_length(props: Any) -> bool:
    return any(props.get(name) is not Nil for name in ("len", "min_len", "max_len"))


def _merge_length_props(base_props: Any, patch_props: Any,
                        path: PathHolder) -> Dict[str, Any]:
    base_low, base_high = _length_interval(base_props)

    if _has_length(patch_props):
        patch_low, patch_high = _length_interval(patch_props)
        low = patch_low if (patch_props.get("len") is not Nil or
                            patch_props.get("min_len") is not Nil) else base_low
        high = patch_high if (patch_props.get("len") is not Nil or
                              patch_props.get("max_len") is not Nil) else base_high
    else:
        low, high = base_low, base_high

    if low < base_low:
        raise make_refinement_error(path, "patched length allows shorter values than the base")
    if (base_high is not None) and ((high is None) or (high > base_high)):
        raise make_refinement_error(path, "patched length allows longer values than the base")
    if (high is not None) and (low > high):
        raise make_refinement_error(path, "patched length range is empty")

    if (high is not None) and (low == high):
        return {"len": low, "min_len": Nil, "max_len": Nil}

    return {
        "len": Nil,
        "min_len": low if (low != 0 or patch_props.get("min_len") is not Nil or
                           base_props.get("min_len") is not Nil) else Nil,
        "max_len": high if high is not None else Nil,
    }


def _validate_value(schema: GenericSchema, path: PathHolder) -> None:
    value = schema.props.get("value")
    if value is Nil:
        return

    result = validate(schema, value)
    if result.has_errors():
        details = "; ".join(error.format(Formatter()) for error in result.get_errors())
        raise make_refinement_error(
            path,
            f"value {value!r} does not satisfy patched {_schema_name(schema)} ({details})",
        )


class Patcher:
    """Completes a partial schema patch against the current schema."""

    def complete(self, current: GenericSchema, patch: Any,
                 path: Nilable[PathHolder] = Nil) -> GenericSchema:
        return self._complete(current, patch, PathHolder() if path is Nil else path)

    def _complete(self, current: GenericSchema, patch: Any,
                  path: PathHolder) -> GenericSchema:
        if not isinstance(current, Schema):
            raise TypeError(f"{current!r} is not a schema")

        if isinstance(patch, Patch):
            patch = patch.schema

        ensure_for(current)
        if isinstance(patch, Schema):
            ensure_for(patch)

        if is_as_is(patch):
            return current

        if not isinstance(patch, Schema):
            raise make_refinement_error(
                path,
                f"{_schema_name(current)} can not be patched with {patch!r}",
            )

        if isinstance(patch, GenericTypeAliasSchema):
            return self._complete_alias_patch(current, patch, path)

        if isinstance(current, GenericTypeAliasSchema):
            completed = self._complete(current.props.type, patch, path)
            return current.__class__(current.props.update(type=completed))

        current = _unwrap_alias(current)

        if isinstance(current, MultipleConditionsSchema):
            return self._complete_combine(current, patch, path)

        if isinstance(patch, MultipleConditionsSchema):
            from ._refiner import _refiner

            return resolve_combine(_refiner, current, patch, path)

        schema_patch_hook = getattr(current, "__d42_patch__", None)
        if schema_patch_hook is not None:
            completed = schema_patch_hook(self, patch, path)
            if not isinstance(completed, Schema):
                raise TypeError(f"{completed!r} did not return a schema")
            setattr(completed, "_d42_patch_completed", True)
            return completed

        patch_hook = getattr(current, "__d42_patch_props__", None)
        if patch_hook is not None:
            try:
                props = patch_hook(patch.props)
            except RefinementError as exception:
                raise make_refinement_error(path, str(exception))
            validate_hook = getattr(current, "__d42_validate_props__", None)
            if validate_hook is not None:
                try:
                    validate_hook(props)
                except RefinementError as exception:
                    raise make_refinement_error(path, str(exception))
            result = current.__class__(props)
            setattr(result, "_d42_patch_completed", True)
            return result

        if isinstance(patch, AnySchema) and not isinstance(current, AnySchema):
            return self._complete_any_narrow(current, patch, path)
        if isinstance(current, AnySchema):
            return self._complete_any(current, patch, path)

        if isinstance(current, IntSchema):
            return self._complete_ordered(current, patch, path, IntSchema)
        if isinstance(current, FloatSchema):
            return self._complete_ordered(current, patch, path, FloatSchema)
        if isinstance(current, StrSchema):
            return self._complete_str(current, patch, path)
        if isinstance(current, BytesSchema):
            return self._complete_bytes(current, patch, path)
        if isinstance(current, BoolSchema):
            return self._complete_value_only(current, patch, path, BoolSchema)
        if isinstance(current, NoneSchema):
            self._expect(patch, NoneSchema, path)
            return current.__class__(current.props)
        if isinstance(current, DateSchema):
            return self._complete_value_only(current, patch, path, DateSchema)
        if isinstance(current, DateTimeSchema):
            if DATETIME_BOUNDS_ENABLED:
                return self._complete_ordered(current, patch, path, DateTimeSchema)
            return self._complete_value_only(current, patch, path, DateTimeSchema)
        if isinstance(current, UUID4Schema):
            return self._complete_value_only(current, patch, path, UUID4Schema)
        if isinstance(current, ListSchema):
            return self._complete_list(current, patch, path)
        if isinstance(current, DictSchema):
            return self._complete_dict(current, patch, path)

        if type(current) is type(patch) and current.props == patch.props:
            return current.__class__(patch.props)

        raise make_refinement_error(
            path,
            f"{_schema_name(current)} can not be patched with {_schema_name(patch)}",
        )

    def _complete_nested(self, current: GenericSchema, value: Any,
                         path: PathHolder) -> GenericSchema:
        """Complete a value nested inside a patch.

        A nested ``patch.*`` is partial and inherits from ``current``. A nested
        plain schema is complete and must narrow ``current`` on its own. Raw
        data is applied by substitution, recursively so that schema leaves
        inside the data are still refined.
        """
        if is_as_is(value):
            return current

        if isinstance(value, Patch):
            return self._complete(current, value, path)

        if isinstance(value, Schema):
            from ._refiner import _refiner

            return _refiner._refine(current, value, path)

        from ._refiner import _refiner

        return _refiner._apply_data(current, value, path)

    def _value_schema(self, value: Any) -> GenericSchema:
        try:
            return _value_to_schema(value)
        except ValueError:
            raise make_refinement_error(
                PathHolder(),
                f"value {value!r} can not be converted to a schema",
            )

    def _complete_combine(self, current: MultipleConditionsSchema, patch: Any,
                          path: PathHolder) -> GenericSchema:
        from ._refiner import _refiner

        _ensure_resolved(current)

        if isinstance(patch, MultipleConditionsSchema):
            _ensure_resolved(patch)
            return cast(GenericSchema, make_combine(
                tuple(current.props.types) + tuple(patch.props.types)
            ))

        members = []
        for index, member in enumerate(current.props.types):
            member_path = _child(path, index)
            completed = self._complete(member, patch, member_path)
            members.append(_refiner._refine(member, completed, member_path))
        return cast(GenericSchema, make_combine(members))

    def _complete_alias_patch(self, current: GenericSchema,
                              patch: GenericTypeAliasSchema[Any],
                              path: PathHolder) -> GenericSchema:
        completed = self._complete(current, patch.props.type, path)
        if isinstance(current, GenericTypeAliasSchema):
            return completed
        return patch.__class__(patch.props.update(type=completed))

    def _expect(self, patch: GenericSchema, expected: Any,
                path: PathHolder) -> None:
        if not isinstance(patch, expected):
            raise make_refinement_error(
                path,
                f"schema can not be patched with {_schema_name(patch)}",
            )

    def _complete_ordered(self, current: GenericSchema, patch: GenericSchema,
                          path: PathHolder, expected: Any) -> GenericSchema:
        self._expect(patch, expected, path)
        base_props = current.props
        patch_props = patch.props

        patch_value = patch_props.get("value")
        patch_min = patch_props.get("min")
        patch_max = patch_props.get("max")
        value = patch_value if patch_value is not Nil else base_props.get("value")
        min_ = patch_min if patch_min is not Nil else base_props.get("min")
        max_ = patch_max if patch_max is not Nil else base_props.get("max")

        if (min_ is not Nil) and (max_ is not Nil) and (min_ > max_):
            raise make_refinement_error(path, "patched value range is empty")

        props = base_props.update(min=min_, max=max_, value=value)
        result = current.__class__(props)
        _validate_value(result, path)
        return result

    def _complete_value_only(self, current: GenericSchema, patch: GenericSchema,
                             path: PathHolder, expected: Any) -> GenericSchema:
        self._expect(patch, expected, path)
        value = patch.props.value if patch.props.value is not Nil else current.props.value
        result = current.__class__(current.props.update(value=value))
        _validate_value(result, path)
        return result

    def _complete_str(self, current: StrSchema, patch: GenericSchema,
                      path: PathHolder) -> StrSchema:
        self._expect(patch, StrSchema, path)
        base_props = current.props
        patch_props = cast(StrSchema, patch).props

        value = patch_props.value if patch_props.value is not Nil else base_props.value
        alphabet = patch_props.alphabet if patch_props.alphabet is not Nil else base_props.alphabet
        substr = patch_props.substr if patch_props.substr is not Nil else base_props.substr
        pattern = patch_props.pattern if patch_props.pattern is not Nil else base_props.pattern

        lengths = _merge_length_props(base_props, patch_props, path)

        min_length = lengths["len"]
        if min_length is Nil:
            min_length = lengths["min_len"]
        if (min_length is Nil):
            min_length = 0
        if (alphabet == "") and (min_length > 0):
            raise make_refinement_error(
                path,
                "empty alphabet can not produce a non-empty value",
            )

        if pattern is not Nil:
            if ((lengths["len"] is not Nil) or (lengths["min_len"] is not Nil) or
                    (lengths["max_len"] is not Nil) or (alphabet is not Nil) or
                    (substr is not Nil)):
                raise make_refinement_error(
                    path,
                    "pattern can not be combined with length, alphabet or substr",
                )

        if (substr is not Nil) and (lengths["max_len"] is not Nil):
            if len(substr) > lengths["max_len"]:
                raise make_refinement_error(
                    path,
                    f"substring {substr!r} does not fit into max length",
                )

        if (substr is not Nil) and (alphabet is not Nil):
            if any(char not in alphabet for char in substr):
                raise make_refinement_error(
                    path,
                    f"substring {substr!r} contains characters outside alphabet",
                )

        props = base_props.update(
            value=value,
            alphabet=alphabet,
            substr=substr,
            pattern=pattern,
            **lengths,
        )
        result = current.__class__(props)
        _validate_value(result, path)
        return result

    def _complete_bytes(self, current: BytesSchema, patch: GenericSchema,
                        path: PathHolder) -> BytesSchema:
        self._expect(patch, BytesSchema, path)
        base_props = current.props
        patch_props = cast(BytesSchema, patch).props

        value = patch_props.value if patch_props.value is not Nil else base_props.value
        lengths = _merge_length_props(base_props, patch_props, path)

        props = base_props.update(value=value, **lengths)
        result = current.__class__(props)
        _validate_value(result, path)
        return result

    def _complete_list(self, current: ListSchema, patch: GenericSchema,
                       path: PathHolder) -> ListSchema:
        if not isinstance(patch, ListSchema):
            raise make_refinement_error(
                path,
                f"ListSchema can not be patched with {_schema_name(patch)}",
            )

        base_shape = _list_shape(current)
        patch_props = patch.props

        if (patch_props.elements is Nil) and (patch_props.type is Nil):
            meta = self._merge_list_meta(current.props, patch_props, path)
            props = current.props.update(**meta)

            if base_shape.kind == "fixed":
                candidate = current.__class__(props)
                low, high = _list_interval(candidate, base_shape)
                count = len(base_shape.elements)
                if (low == count) and (high == count):
                    props = current.props.update(unique=meta["unique"])

            self._validate_list_props(current.__class__(props), path)
            return current.__class__(props)

        if patch_props.type is not Nil:
            completed_type = self._complete_list_type(current, base_shape,
                                                      patch_props.type, path)
            meta = self._merge_list_meta(current.props, patch_props, path)
            props = current.props.update(**meta, type=completed_type, elements=Nil)
            self._validate_list_props(current.__class__(props), path)
            return current.__class__(props)

        patch_elements = list(cast(List[Any], patch_props.elements))
        completed = self._complete_list_elements(current, base_shape,
                                                 patch_elements, path)
        meta = self._merge_list_meta(current.props, patch_props, path)
        props = current.props.update(**meta, elements=completed, type=Nil)
        self._validate_list_props(current.__class__(props), path)
        return current.__class__(props)

    def _merge_list_meta(self, base_props: Any, patch_props: Any,
                         path: PathHolder) -> Dict[str, Any]:
        if _has_length(patch_props):
            lengths = _merge_length_props(base_props, patch_props, path)
        else:
            lengths = {
                "len": base_props.len,
                "min_len": base_props.min_len,
                "max_len": base_props.max_len,
            }
        unique = True if (base_props.unique or patch_props.unique) else \
            patch_props.get("unique", base_props.get("unique"))
        return {**lengths, "unique": unique}

    def _complete_list_type(self, current: ListSchema, base_shape: _ListShape,
                            patch_type: Any, path: PathHolder) -> GenericSchema:
        if base_shape.kind == "type":
            return self._complete_nested(
                cast(GenericSchema, base_shape.type_schema), patch_type, path
            )
        if base_shape.kind == "any":
            return self._value_schema(patch_type)
        if base_shape.elements:
            return self._complete_nested(base_shape.elements[0], patch_type, path)
        return self._value_schema(patch_type)

    def _complete_list_elements(self, current: ListSchema, base_shape: _ListShape,
                                patch_elements: List[Any],
                                path: PathHolder) -> List[Any]:
        if (base_shape.kind == "any") and patch_elements and all(
            is_ellipsis(element) or is_as_is(element)
            for element in patch_elements
        ):
            return [...]

        base_raw = current.props.elements if current.props.elements is not Nil else []
        base_ellipsis = {
            index for index, element in enumerate(base_raw) if is_ellipsis(element)
        }
        patch_ellipsis = {
            index for index, element in enumerate(patch_elements) if is_ellipsis(element)
        }
        body_head_patch = (
            (base_shape.kind == "body")
            and bool(patch_ellipsis)
            and (patch_ellipsis == {len(patch_elements) - 1})
        )
        if not patch_ellipsis.issubset(base_ellipsis) and not body_head_patch:
            raise make_refinement_error(
                path,
                "`...` is only allowed at the same position as in the base list",
            )

        patch_concrete = [
            element for element in patch_elements if not is_ellipsis(element)
        ]
        base_elems = [element for element in base_shape.elements if not is_ellipsis(element)]
        offset = self._find_list_offset(base_elems, patch_concrete, path,
                                        base_shape.kind)
        if body_head_patch and (offset is None):
            raise make_refinement_error(
                path,
                "ListSchema does not contain the base element sequence",
            )

        completed: List[Any] = []
        concrete_index = 0
        for index, element in enumerate(patch_elements):
            if is_ellipsis(element):
                completed.append(...)
                continue

            base_element = self._base_list_element(
                base_shape, base_elems, offset, concrete_index, path)
            concrete_index += 1

            if base_element is Nil:
                if is_as_is(element):
                    raise make_refinement_error(
                        _child(path, index),
                        "can not reuse a list element outside the base list",
                    )
                completed.append(self._value_schema(element))
            else:
                completed.append(self._complete_nested(
                    base_element, element, _child(path, index)
                ))
        return completed

    def _find_list_offset(self, base_elems: List[Any], patch_concrete: List[Any],
                          path: PathHolder, kind: str) -> Optional[int]:
        if not base_elems:
            return 0
        limit = len(patch_concrete) - len(base_elems)
        if limit < 0:
            return None

        if kind == "tail":
            offsets: Iterable[int] = (limit,)
        elif kind in ("head", "fixed"):
            offsets = (0,)
        else:
            offsets = range(limit + 1)

        for offset in offsets:
            try:
                for index, base_element in enumerate(base_elems):
                    self._complete_nested(
                        base_element, patch_concrete[offset + index], path
                    )
            except (RefinementError, TypeError):
                continue
            return offset
        return None

    def _base_list_element(self, base_shape: _ListShape, base_elems: List[Any],
                           offset: Optional[int], concrete_index: int,
                           path: PathHolder) -> Any:
        if base_shape.kind == "type":
            return base_shape.type_schema
        if base_shape.kind == "any":
            return Nil
        if base_shape.kind == "fixed":
            if concrete_index >= len(base_elems):
                return Nil
            return base_elems[concrete_index]
        if base_shape.kind == "head":
            if concrete_index >= len(base_elems):
                return Nil
            return base_elems[concrete_index]
        if base_shape.kind == "tail":
            if offset is None:
                return Nil
            index = concrete_index - offset
            if (index < 0) or (index >= len(base_elems)):
                return Nil
            return base_elems[index]
        if base_shape.kind == "body":
            if offset is None:
                return Nil
            index = concrete_index - offset
            if (index < 0) or (index >= len(base_elems)):
                return Nil
            return base_elems[index]
        return Nil

    def _validate_list_props(self, schema: ListSchema, path: PathHolder) -> None:
        shape = _list_shape(schema)
        low, high = _list_interval(schema, shape)
        if (high is not None) and (low > high):
            raise make_refinement_error(path, "patched list length range is empty")

        if shape.kind == "fixed":
            count = len(shape.elements)
            if (schema.props.len is not Nil) and (schema.props.len != count):
                raise make_refinement_error(path, "list length contradicts its elements")
            if (schema.props.min_len is not Nil) and (schema.props.min_len > count):
                raise make_refinement_error(path, "list min length contradicts its elements")
            if (schema.props.max_len is not Nil) and (schema.props.max_len < count):
                raise make_refinement_error(path, "list max length contradicts its elements")

    def _complete_dict(self, current: DictSchema, patch: GenericSchema,
                       path: PathHolder) -> DictSchema:
        if not isinstance(patch, DictSchema):
            raise make_refinement_error(
                path,
                f"DictSchema can not be patched with {_schema_name(patch)}",
            )

        if patch.props.keys is Nil:
            return current

        patch_keys = cast(Dict[Any, Any], patch.props.keys)

        if current.props.keys is Nil:
            if not patch_keys:
                return current

            result: Dict[Any, Any] = {}
            keep_wildcard = False

            for key, (patch_value, patch_flag) in patch_keys.items():
                if is_all_keys(key):
                    raise make_refinement_error(
                        path,
                        "refine.as_is is not supported inside refine.dict",
                    )

                if is_ellipsis(key):
                    if is_absent_marker(patch_value):
                        continue
                    if is_ellipsis(patch_value):
                        keep_wildcard = True
                        continue
                    if is_as_is(patch_value):
                        raise make_refinement_error(
                            path,
                            "refine.as_is is not supported inside refine.dict",
                        )
                    if is_required_marker(patch_value):
                        raise make_refinement_error(
                            path,
                            "refine.required can not be used for the ... wildcard",
                        )
                    raise make_refinement_error(
                        path,
                        f"unsupported wildcard patch {patch_value!r}",
                    )

                if is_absent_marker(patch_value):
                    result[key] = (AnySchema(), optional.absent)
                elif is_required_marker(patch_value):
                    result[key] = (AnySchema(), False)
                else:
                    result[key] = (self._value_schema(patch_value), patch_flag)

            if keep_wildcard:
                result[...] = (..., False)

            return current.__class__(current.props.update(keys=result))

        base_keys = cast(Dict[Any, Any], current.props.keys)
        base_has_wildcard = ... in base_keys
        result = dict(base_keys)

        for key, (patch_value, patch_flag) in patch_keys.items():
            if is_all_keys(key):
                raise make_refinement_error(
                    path,
                    "refine.as_is is not supported inside refine.dict",
                )

            if is_ellipsis(key):
                if is_absent_marker(patch_value):
                    result.pop(..., None)
                    continue
                if is_ellipsis(patch_value):
                    result[...] = (patch_value, False)
                    continue
                if is_as_is(patch_value):
                    raise make_refinement_error(
                        path,
                        "refine.as_is is not supported inside refine.dict",
                    )
                if is_required_marker(patch_value):
                    raise make_refinement_error(
                        path,
                        "refine.required can not be used for the ... wildcard",
                    )
                raise make_refinement_error(
                    path,
                    f"unsupported wildcard patch {patch_value!r}",
                )

            if key in base_keys:
                base_value, base_flag = base_keys[key]
                base_mode = _key_mode(base_flag)

                if is_absent_marker(patch_value):
                    if base_mode == "required":
                        raise make_refinement_error(
                            _child(path, key),
                            f"key {key!r} is required by the base schema",
                        )
                    result[key] = (base_value, optional.absent)
                    continue

                if is_required_marker(patch_value):
                    if base_mode == "absent":
                        raise make_refinement_error(
                            _child(path, key),
                            f"key {key!r} is forbidden by the base schema",
                        )
                    result[key] = (base_value, False)
                    continue

                if is_as_is(patch_value):
                    raise make_refinement_error(
                        _child(path, key),
                        "refine.as_is is not supported inside refine.dict",
                    )

                if base_mode == "absent":
                    raise make_refinement_error(
                        _child(path, key),
                        f"key {key!r} is forbidden by the base schema",
                    )

                completed = self._complete_nested(
                    base_value, patch_value, _child(path, key)
                )
                result[key] = (completed, patch_flag)
                continue

            if is_absent_marker(patch_value):
                if not base_has_wildcard:
                    raise make_refinement_error(
                        _child(path, key),
                        f"key {key!r} is unknown for the base schema",
                    )
                result[key] = (AnySchema(), optional.absent)
                continue

            if is_required_marker(patch_value):
                if not base_has_wildcard:
                    raise make_refinement_error(
                        _child(path, key),
                        f"key {key!r} is unknown for the base schema",
                    )
                result[key] = (AnySchema(), False)
                continue

            if is_as_is(patch_value):
                raise make_refinement_error(
                    _child(path, key),
                    f"key {key!r} is unknown for the base schema",
                )

            if not base_has_wildcard:
                raise make_refinement_error(
                    _child(path, key),
                    f"key {key!r} is unknown for the base schema",
                )

            result[key] = (self._value_schema(patch_value), patch_flag)

        return current.__class__(current.props.update(keys=result))

    def _complete_any(self, current: AnySchema, patch: GenericSchema,
                      path: PathHolder) -> GenericSchema:
        current_types = current.props.types
        if current_types is Nil:
            if isinstance(patch, AnySchema) and patch.props.types is Nil:
                return current
            return patch

        if not isinstance(patch, AnySchema):
            return self._complete_any_branch(current, patch, path)

        if patch.props.types is Nil:
            return current

        completed = [
            self._complete_any_branch(current, patch_type, _child(path, index))
            for index, patch_type in enumerate(patch.props.types)
        ]
        return self._make_any(completed)

    def _complete_any_branch(self, current: AnySchema, patch: GenericSchema,
                             path: PathHolder) -> GenericSchema:
        current_types = cast(List[GenericSchema], current.props.types)
        matches = []
        for index, base_type in enumerate(current_types):
            try:
                matches.append(self._complete(base_type, patch, _child(path, index)))
            except (RefinementError, TypeError):
                continue

        if not matches:
            raise make_refinement_error(
                path,
                f"{_schema_name(patch)} does not match any base any branch",
            )
        return self._make_any(matches)

    def _complete_any_narrow(self, current: GenericSchema, patch: AnySchema,
                             path: PathHolder) -> GenericSchema:
        if patch.props.types is Nil:
            raise make_refinement_error(
                path,
                f"{_schema_name(current)} can not be patched with any value schema",
            )

        completed = [
            self._complete(current, patch_type, _child(path, index))
            for index, patch_type in enumerate(patch.props.types)
        ]
        return self._make_any(completed)

    def _make_any(self, schemas: List[GenericSchema]) -> GenericSchema:
        if len(schemas) == 1:
            return schemas[0]
        return AnySchema()(*schemas)


_patcher = Patcher()


def complete(current: GenericSchema, patch_schema: Any) -> GenericSchema:
    """Complete a partial patch with the relevant parts of the current schema."""
    if not isinstance(current, Schema):
        raise TypeError(f"{current!r} is not a schema")
    return _patcher.complete(current, patch_schema)
