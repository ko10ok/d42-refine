# d42-refine

`d42-refine` narrows [d42](https://github.com/d42-schemas/d42) schemas.

1. Choose a fully described subschema:

```python
from d42 import schema
from d42_refine import refine

base = schema.int.min(1) | schema.str.len(3)

refine(base, schema.str.len(3))
# schema.str.len(3)
```

`refine(base, narrow_schema)` treats the second argument as a complete schema.

2. Or refine checks in place, including a nested field with several
   `contains`:

```python
from d42 import schema
from d42_refine import patch, refine

base = schema.dict({"user": schema.str})

base % patch.dict({
    "user": patch.str.contains("user") & patch.str.contains("@"),
})
# user must contain both "user" and "@"
```

`refine(base, narrow_patch)` uses `base` as the base and inherits omitted
parts.

The result is a normal d42 schema: `validate`, `fake`, `represent`, and
substitution work as usual.

## Quick start

### Install

```shell
pip install d42-refine
```

### Narrow a schema

```python
from d42 import schema
from d42_refine import refine

base = schema.dict({"id": schema.int, "name": schema.str})

base % schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
# schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
```

### Patch only what changes

```python
from d42_refine import patch, refine

base = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

base % patch.dict({
    "id": patch.int.max(10),
})
# schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

### Combine independent conditions

Narrow by combining independent conditions that cannot be expressed by one d42
schema.

```python
base = schema.str

base % refine.every(
    schema.str.len(10),
    schema.str.contains("a"),
    schema.str.contains("b"),
)
# refine.every(schema.str.len(10), schema.str.contains('a'), schema.str.contains('b'))
```

## The useful bits

```python
from d42 import schema
from d42_refine import patch, refine
```

### A patch inherits what you omit from the base

Omitted scalar, list, and dict properties are taken from the base (the current
schema), then the completed result is checked for widening.

```python
base = schema.int.min(1).max(100)
base % patch.int.max(10)
# schema.int.min(1).max(10)

base = schema.dict({"id": schema.int.min(1), "name": schema.str})
base % patch.dict({"id": patch.int.max(10)})
# schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

Use `patch.absent` to remove an optional key and `patch.required` to require an
existing optional key.

### Schemas are complete, patches are partial

A schema used with `refine` or inside `refine.every` is treated as a full
schema and must be a narrower schema on its own. A patch inherits omitted
properties from the base. The same rule applies recursively: a plain schema
nested inside a patch is complete, while a nested `patch.*` stays partial.

```python
base = schema.str.len(5, 10)
base % patch.str.contains("a")
# schema.str.contains('a').len(5, 10)

base % (schema.str.len(7) & patch.str.contains("a"))
```

### `refine.every` keeps conditions independent

Use it when several narrowing conditions cannot be expressed by one d42 schema.
Every condition is resolved against the same base. The `&` operator is
shorthand for combining schemas or patches and is always enabled when
`d42_refine` is imported; `combine` remains a deprecated alias for `every`.

```python
base = schema.str
base % (schema.str.contains("a") & schema.str.contains("b"))
```

### `patch.as_is` keeps the current piece for a schema

Use it for list positions and length bounds. In `schema.dict`, expand it to
keep every base key while replacing only some of them.

```python
base = schema.str.len(1, 500)
base % patch.str.len(4, patch.as_is)
# schema.str.len(4, 500)

base = schema.dict({"id": schema.int.min(1), "name": schema.str})
base % schema.dict({
    **patch.as_is,
    "id": schema.int.min(1).max(10),
})
# schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

`patch.as_is` is not used inside `patch.dict`: omitted keys are inherited
automatically.

### Only narrower or equal schemas

`refine` returns the intersection of two schemas. If the second schema would
allow values outside the first one, refinement is rejected.

```python
base = schema.int.min(1)
base % schema.int  # RefinementError
```

Datetime bounds are compared as values:

```python
from datetime import datetime

base = schema.datetime.min(datetime(2024, 1, 1))
base % schema.datetime.min(datetime(2024, 2, 1))
# schema.datetime.min(datetime(2024, 2, 1))

base % schema.datetime.min(datetime(2023, 1, 1))
# RefinementError
```

### `%` is enabled globally

The examples assume schema substitution is already enabled globally, for
example in the Vedro config. `schema % value` remains ordinary d42 substitution.

### Data means substitution

Passing data as the second argument substitutes it into the base schema. Schema
leaves inside nested data are still refined rather than converted to data.

```python
base = schema.dict({"id": schema.int.min(1)})
base % {"id": 1}
# schema.dict({"id": schema.int(1).min(1)})

base % {"id": schema.int.min(1).max(10)}
# schema.dict({"id": schema.int.min(1).max(10)})
```

### Errors carry the path

A nested mismatch points at the exact key or index.

```python
base = schema.dict({"user": schema.dict({"id": schema.int.min(1)})})

base % schema.dict({"user": schema.dict({"id": schema.int.min(0)})})
# RefinementError: $['user']['id']: ...
```

`RefinementError` covers narrowing failures. Patch construction failures raise
`PatchConstructionError`, and combinations use `EveryError`,
`EveryConditionError`, and `EveryApplicationError`. Legacy `CombineError`,
`CombineConstructionError`, and `CombineApplicationError` names remain aliases.

## More examples

- [Schema refinement](docs/refinement.md) — primitives, dicts, lists, `any`,
  aliases, errors, data and the `%` operator.
- [Partial patches](docs/patches.md) — inheritance, `patch.as_is`, and nested
  patches.
- [Combining conditions](docs/combine.md) — independent conditions, validation
  output, and patches inside combinations.
- [Custom types](docs/custom-types.md) — hooks, hook precedence, and behavior
  without hooks.
- [Exp types](docs/exp-types.md) — `numeric`, `sdict`, and `unordered`.
- [Advanced usage](docs/advanced.md) — boolean checks with `is_refinement`.
