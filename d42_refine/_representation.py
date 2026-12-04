from typing import Any

from d42.declaration.types import is_absent  # type: ignore[attr-defined]
from d42.representation import Representor
from d42.utils import is_ellipsis
from niltype import Nil

_original_visit_dict = Representor.visit_dict


def _visit_dict(self: Representor, schema: Any, *, indent: int = 0,
                **kwargs: Any) -> str:
    keys = schema.props.keys
    if (keys is Nil) or not any(
        is_absent(is_optional) for _, (_, is_optional) in keys.items()
    ):
        return _original_visit_dict(self, schema, indent=indent, **kwargs)

    result = f"{self._name}.dict"

    if len(keys) == 0:
        return result + "({})"
    if (len(keys) == 1) and (... in keys):
        return result + "({...: ...})"

    pairs = []
    for key, (value, is_optional) in keys.items():
        if is_ellipsis(key):
            key_repr = value_repr = "..."
        elif is_absent(is_optional):
            key_repr = f"optional({key!r})"
            value_repr = "optional.absent"
        else:
            key_repr = f"optional({key!r})" if is_optional else repr(key)
            value_repr = value.__accept__(
                self, indent=indent + self._indent, **kwargs
            )
        pairs.append(
            "{indent}{key}: {value}".format(
                indent=" " * (indent + self._indent),
                key=key_repr,
                value=value_repr,
            )
        )

    result += "({\n"
    result += ",\n".join(pairs) + "\n"
    result += " " * indent + "})"
    return result


Representor.visit_dict = _visit_dict  # type: ignore[assignment]
