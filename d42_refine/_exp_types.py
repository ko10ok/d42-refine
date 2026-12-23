"""Optional support for the ``district42-exp-types`` package.

This module is the only place that knows about ``district42_exp_types``.
Nothing is imported at module import time, so ``import d42_refine`` stays
independent of the optional package. Support is installed lazily when a schema
from one of the supported families is first seen.
"""

from typing import Any, Dict, List, Optional, Set, Tuple, cast

from niltype import Nil

from ._errors import RefinementError, make_refinement_error

__all__ = ("ensure_for",)

_INSTALLED: Set[str] = set()
_ENSURED: Set[type] = set()

_EXP_PREFIX = "district42_exp_types."


def _type_name(value: Any) -> str:
    return cast(str, value.__class__.__name__)


def ensure_for(schema: Any) -> None:
    """Install support for the schema's exp-type family, if any."""
    cls = type(schema)
    if cls in _ENSURED:
        return

    for base in cls.__mro__:
        module = base.__module__
        if not module.startswith(_EXP_PREFIX):
            continue
        if module.startswith(_EXP_PREFIX + "numeric."):
            _install_numeric()
        elif module.startswith(_EXP_PREFIX + "sdict."):
            _install_sdict()
        elif module.startswith(_EXP_PREFIX + "unordered."):
            _install_unordered()
        break

    _ENSURED.add(cls)


def _install_numeric() -> None:
    if "numeric" in _INSTALLED:
        return
    _INSTALLED.add("numeric")

    from district42_exp_types.numeric import NumericSchema

    from ._refiner import Refiner

    def visit_numeric(self: Any, schema: Any, *, narrow: Any, path: Any,
                      **kwargs: Any) -> Any:
        if not isinstance(narrow, NumericSchema):
            raise make_refinement_error(
                path,
                f"NumericSchema can not be refined with {_type_name(narrow)}",
            )
        return self._refine_ordered(schema, narrow, path)

    def patch_props(self: Any, patch_props: Any) -> Any:
        value = patch_props.value if patch_props.value is not Nil else self.props.value
        min_ = patch_props.min if patch_props.min is not Nil else self.props.min
        max_ = patch_props.max if patch_props.max is not Nil else self.props.max
        return self.props.update(value=value, min=min_, max=max_)

    def patch_numeric(self: Any, patcher: Any, patch: Any, path: Any) -> Any:
        if not isinstance(patch, NumericSchema):
            raise make_refinement_error(
                path,
                f"NumericSchema can not be patched with {_type_name(patch)}",
            )
        result = self.__class__(patch_props(self, patch.props))
        setattr(result, "_d42_patch_completed", True)
        return result

    setattr(Refiner, "visit_numeric", visit_numeric)
    setattr(NumericSchema, "__d42_patch__", patch_numeric)


def _install_sdict() -> None:
    if "sdict" in _INSTALLED:
        return
    _INSTALLED.add("sdict")

    from district42_exp_types.sdict import SDictSchema, rollout

    from ._refiner import Refiner

    def visit_sdict(self: Any, schema: Any, *, narrow: Any, path: Any,
                    **kwargs: Any) -> Any:
        return self.visit_dict(schema, narrow=narrow, path=path, **kwargs)

    def prepare_data(self: Any, data: Any) -> Any:
        if isinstance(data, dict):
            return rollout(data)
        return data

    setattr(Refiner, "visit_sdict", visit_sdict)
    setattr(SDictSchema, "__d42_sdict__", True)
    setattr(SDictSchema, "__d42_prepare_data__", prepare_data)
    setattr(SDictSchema, "__d42_prepare_patch_keys__", prepare_data)


def _install_unordered() -> None:
    if "unordered" in _INSTALLED:
        return
    _INSTALLED.add("unordered")

    from district42_exp_types.unordered import UnorderedSchema

    from ._patcher import Patcher
    from ._refiner import Refiner

    setattr(Refiner, "visit_unordered", _visit_unordered)
    setattr(UnorderedSchema, "__d42_refine_base__", _unordered_refine_base)
    setattr(UnorderedSchema, "__d42_patch__", _unordered_patch)
    setattr(Patcher, "_complete_unordered", _complete_unordered)


# --------------------------------------------------------------------------
# unordered


def _match_required(refiner: Any, base_elements: List[Any],
                    narrow_elements: List[Any],
                    path: Any) -> Optional[Dict[int, int]]:
    """Return a matching from base element index to narrow element index."""
    adjacency: List[List[int]] = []
    for base_element in base_elements:
        options: List[int] = []
        for index, narrow_element in enumerate(narrow_elements):
            try:
                refiner._refine(base_element, narrow_element, path)
            except RefinementError:
                continue
            options.append(index)
        adjacency.append(options)

    order = sorted(range(len(base_elements)), key=lambda index: len(adjacency[index]))
    assignment: Dict[int, int] = {}
    used: Set[int] = set()

    def search(position: int) -> bool:
        if position == len(order):
            return True
        base_index = order[position]
        for narrow_index in adjacency[base_index]:
            if narrow_index in used:
                continue
            used.add(narrow_index)
            assignment[base_index] = narrow_index
            if search(position + 1):
                return True
            del assignment[base_index]
            used.remove(narrow_index)
        return False

    if not search(0):
        return None
    return assignment


def _match_subset(refiner: Any, base_elements: List[Any],
                  candidates: List[Tuple[int, Any]],
                  path: Any) -> Optional[Dict[int, int]]:
    """Match base elements to an indexed subset of narrow elements."""
    matching = _match_required(
        refiner, base_elements, [element for _, element in candidates], path)
    if matching is None:
        return None
    return {
        base_index: candidates[local_index][0]
        for base_index, local_index in matching.items()
    }


def _require_uniform_zones(refiner: Any, base_elements: List[Any],
                           narrow_elements: List[Any], path: Any) -> None:
    """Require every narrow element to satisfy every base element constraint.

    Head and tail zones are unordered, so any narrow element may move into any
    position that the base constrains. This conservative check keeps the
    refinement sound when the narrow zone has more elements than the base one.
    """
    for base_element in base_elements:
        for narrow_element in narrow_elements:
            try:
                refiner._refine(base_element, narrow_element, path)
            except RefinementError:
                raise make_refinement_error(
                    path,
                    "UnorderedSchema allows extra elements outside "
                    "the base element zone",
                ) from None


def _with_concrete_elements(narrow: Any, concrete: List[Any]) -> Any:
    from d42.utils import is_ellipsis

    raw_elements = cast(List[Any], narrow.props.elements)
    result: List[Any] = []
    index = 0
    for element in raw_elements:
        if is_ellipsis(element):
            result.append(element)
        else:
            result.append(concrete[index])
            index += 1
    return narrow.__class__(narrow.props.update(elements=result, type=Nil))


def _visit_unordered(self: Any, schema: Any, *, narrow: Any, path: Any,
                     **kwargs: Any) -> Any:
    from district42_exp_types.unordered import UnorderedSchema

    from ._refiner import _child, _is_any_schema, _list_interval, _list_shape

    if not isinstance(narrow, UnorderedSchema):
        raise make_refinement_error(
            path,
            f"UnorderedSchema can not be refined with {_type_name(narrow)}",
        )

    base_shape = _list_shape(schema)
    narrow_shape = _list_shape(narrow)

    base_low, base_high = _list_interval(schema, base_shape)
    narrow_low, narrow_high = _list_interval(narrow, narrow_shape)
    if narrow_low < base_low:
        raise make_refinement_error(
            path,
            "UnorderedSchema allows shorter lists than the base schema",
        )
    if (base_high is not None) and ((narrow_high is None) or (narrow_high > base_high)):
        raise make_refinement_error(
            path,
            "UnorderedSchema allows longer lists than the base schema",
        )
    if (narrow_high is not None) and (narrow_low > narrow_high):
        raise make_refinement_error(path, "refined list length range is empty")

    if (base_shape.kind == "type"
            and _is_any_schema(cast(Any, base_shape.type_schema))):
        return self._copy(narrow)

    if base_shape.kind == "any":
        return self._copy(narrow)

    if narrow_shape.kind == "any":
        if narrow_high == 0:
            return self._copy(narrow)
        raise make_refinement_error(
            path,
            "UnorderedSchema allows arbitrary elements but the base schema does not",
        )

    if base_shape.kind == "type":
        base_type = base_shape.type_schema
        if narrow_shape.kind == "type":
            refined_type = self._refine(base_type, narrow_shape.type_schema, path)
            return narrow.__class__(narrow.props.update(type=refined_type))

        narrow_required = narrow_shape.elements
        narrow_allows_extras = narrow_high is None or narrow_high > len(narrow_required)
        if narrow_allows_extras and narrow_shape.kind != "fixed":
            raise make_refinement_error(
                path,
                "UnorderedSchema allows elements that do not satisfy "
                "the base element type",
            )
        refined = [
            self._refine(base_type, element, _child(path, index))
            for index, element in enumerate(narrow_required)
        ]
        return _with_concrete_elements(narrow, refined)

    base_required = base_shape.elements

    if narrow_shape.kind == "type":
        for base_element in base_required:
            self._refine(base_element, narrow_shape.type_schema, path)
        return self._copy(narrow)

    narrow_required = list(narrow_shape.elements)
    narrow_count = len(narrow_required)
    base_count = len(base_required)
    narrow_exact = (narrow_high is not None) and (narrow_high == narrow_count)

    matching: Optional[Dict[int, int]] = None
    if base_shape.kind == "fixed":
        narrow_allows_extras = narrow_high is None or narrow_high > narrow_count
        if narrow_allows_extras or (narrow_count != base_count):
            raise make_refinement_error(
                path,
                "UnorderedSchema allows elements that are not allowed by "
                "the fixed base schema",
            )
        matching = _match_required(self, base_required, narrow_required, path)
    elif base_shape.kind == "body":
        matching = _match_required(self, base_required, narrow_required, path)
    elif base_shape.kind == "head":
        if narrow_shape.kind == "fixed":
            if narrow_count < base_count:
                matching = None
            else:
                matching = _match_subset(
                    self, base_required,
                    list(enumerate(narrow_required[:base_count])), path)
        elif (narrow_shape.kind == "head") or narrow_exact:
            if narrow_count == base_count:
                matching = _match_required(
                    self, base_required, narrow_required, path)
            else:
                _require_uniform_zones(self, base_required, narrow_required, path)
                return self._copy(narrow)
        else:
            raise make_refinement_error(
                path,
                "UnorderedSchema allows extra elements outside the base element zone",
            )
    elif base_shape.kind == "tail":
        if narrow_shape.kind == "fixed":
            if narrow_count < base_count:
                matching = None
            else:
                matching = _match_subset(
                    self, base_required,
                    list(enumerate(narrow_required))[narrow_count - base_count:],
                    path)
        elif (narrow_shape.kind == "tail") or narrow_exact:
            if narrow_count == base_count:
                matching = _match_required(
                    self, base_required, narrow_required, path)
            else:
                _require_uniform_zones(self, base_required, narrow_required, path)
                return self._copy(narrow)
        else:
            raise make_refinement_error(
                path,
                "UnorderedSchema allows extra elements outside the base element zone",
            )

    if matching is None:
        raise make_refinement_error(
            path,
            "UnorderedSchema does not contain the base element constraints",
        )

    inverse = {narrow_index: base_index
               for base_index, narrow_index in matching.items()}
    refined_concrete: List[Any] = []
    for index, element in enumerate(narrow_required):
        base_index = inverse.get(index)
        if base_index is None:
            refined_concrete.append(element)
        else:
            refined_concrete.append(
                self._refine(base_required[base_index], element, _child(path, index))
            )
    return _with_concrete_elements(narrow, refined_concrete)


def _unordered_refine_base(self: Any, refiner: Any, *, base: Any, path: Any) -> Any:
    from d42.declaration.types import AnySchema, GenericTypeAliasSchema
    from district42_exp_types.unordered import UnorderedSchema

    if isinstance(base, (UnorderedSchema, AnySchema, GenericTypeAliasSchema)):
        return base.__accept__(refiner, narrow=self, path=path)

    raise make_refinement_error(
        path,
        f"{_type_name(base)} can not be refined with UnorderedSchema",
    )


def _complete_unordered(self: Any, current: Any, patch: Any,
                        path: Any) -> Any:
    from district42_exp_types.unordered import UnorderedSchema

    from ._patch import is_absent_marker, is_as_is, is_required_marker
    from ._refiner import _child, _list_shape

    if not isinstance(patch, UnorderedSchema):
        raise make_refinement_error(
            path,
            f"UnorderedSchema can not be patched with {_type_name(patch)}",
        )

    patch_props = patch.props
    base_shape = _list_shape(current)
    patch_shape = _list_shape(patch)

    if (patch_props.elements is Nil) and (patch_props.type is Nil):
        meta = self._merge_list_meta(current.props, patch_props, path)
        result = current.__class__(current.props.update(**meta))
        self._validate_list_props(result, path)
        return result

    if patch_props.type is not Nil:
        if base_shape.kind == "type":
            completed_type = self._complete_nested(
                base_shape.type_schema, patch_props.type, path)
        else:
            completed_type = self._value_schema(patch_props.type)
        meta = self._merge_list_meta(current.props, patch_props, path)
        result = current.__class__(
            current.props.update(**meta, type=completed_type, elements=Nil))
        self._validate_list_props(result, path)
        return result

    patch_elements = cast(List[Any], patch_props.elements)
    if patch_shape.kind == "any":
        return current

    patch_ellipsis = {
        index for index, element in enumerate(patch_elements) if element is ...
    }
    if patch_ellipsis and (base_shape.kind == "fixed"):
        raise make_refinement_error(
            path,
            "unordered elements can not add `...` to a fixed base list",
        )

    concrete: List[Any] = [element for element in patch_elements if element is not ...]
    for element in concrete:
        if is_absent_marker(element) or is_required_marker(element):
            raise make_refinement_error(
                path,
                "refine.absent and refine.required can not be used as unordered elements",
            )

    result_concrete: List[Any] = list(base_shape.elements)

    if base_shape.kind == "type":
        result_concrete = [
            self._complete_nested(base_shape.type_schema, element, _child(path, index))
            for index, element in enumerate(concrete)
        ]
    elif base_shape.kind == "any":
        for index, element in enumerate(concrete):
            if is_as_is(element):
                raise make_refinement_error(
                    _child(path, index),
                    "can not reuse an unordered element outside the base list",
                )
            result_concrete.append(self._value_schema(element))
    else:
        as_is_indices = [
            index for index, element in enumerate(concrete) if is_as_is(element)
        ]
        matchable = [
            (index, element)
            for index, element in enumerate(concrete)
            if not is_as_is(element)
        ]

        completed: Dict[int, Any] = {}
        used_base: Set[int] = set()
        unmatched: List[Tuple[int, Any]] = []

        for patch_index, element in matchable:
            matched = False
            for base_index, base_element in enumerate(base_shape.elements):
                if base_index in used_base:
                    continue
                try:
                    value = self._complete_nested(
                        base_element, element, _child(path, patch_index))
                except (RefinementError, TypeError):
                    continue
                completed[base_index] = value
                used_base.add(base_index)
                matched = True
                break
            if not matched:
                unmatched.append((patch_index, element))

        free_base = [
            index for index in range(len(base_shape.elements))
            if index not in used_base
        ]
        if len(as_is_indices) > len(free_base):
            raise make_refinement_error(
                path,
                "can not reuse an unordered element outside the base list",
            )

        for base_index, value in completed.items():
            result_concrete[base_index] = value

        if unmatched and (base_shape.kind == "fixed"):
            raise make_refinement_error(
                path,
                "UnorderedSchema patch adds elements to a fixed base list",
            )
        for patch_index, element in unmatched:
            result_concrete.append(self._value_schema(element))

    meta = self._merge_list_meta(current.props, patch_props, path)
    if patch_shape.kind == "head":
        elements: List[Any] = [*result_concrete, ...]
    elif patch_shape.kind == "tail":
        elements = [..., *result_concrete]
    elif patch_shape.kind == "body":
        elements = [..., *result_concrete, ...]
    else:
        elements = result_concrete

    result = current.__class__(
        current.props.update(**meta, elements=elements, type=Nil))
    self._validate_list_props(result, path)
    return result


def _unordered_patch(self: Any, patcher: Any, patch: Any, path: Any) -> Any:
    return patcher._complete_unordered(self, patch, path)
