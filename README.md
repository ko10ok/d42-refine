# d42-refine

`d42-refine` narrows [d42](https://github.com/d42-schemas/d42) schemas.

1. Choose a fully described subschema:

```python
from d42 import schema
from d42_refine import refine

named_user = schema.dict({"name": schema.str})
anonymous_user = schema.dict({"id": schema.int.min(1)})

base = schema.any(named_user, anonymous_user)

refine(base, named_user)
# => schema.dict({"name": schema.str})
```

`refine(base, narrow_schema)` treats the second argument as a complete schema.

2. Or refine checks in place, including a nested field:

```python
from d42 import schema
from d42_refine import refine

base = schema.dict({"user": schema.str})

base % refine.dict({
    "user": refine.str.contains("@"),
})
# => user must contain "@"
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

### `%` is enabled globally

- Partial schemas from `refine.*` work with `%` out of the box:
  `schema % refine.dict({...})`, `schema % refine.int.max(10)`, `every`, `&`
  and nested schemas/hooks are handled as refinement.
- Call `refine.enable_global_schema_substitution()` once in your test setup to
  make `schema % schema` refine too; `refine.disable_global_schema_substitution()`
  restores the default.
- `schema % value` always remains ordinary d42 substitution.

```python
# vedro.config.py
from d42_refine import refine

refine.enable_global_schema_substitution()
```

### Narrow a schema

```python
from d42 import schema
from d42_refine import refine

base = schema.dict({"id": schema.int, "name": schema.str})

base % schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
# => schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
```

### Patch only what changes

```python
from d42_refine import refine

base = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

base % refine.dict({
    "id": refine.int.max(10),
})
# => schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

## Core usage

```python
from d42 import schema
from d42_refine import refine
```

### Only narrower or equal schemas

`refine` returns the intersection of two schemas. If the second schema would
allow values outside the first one, refinement is rejected.

```python
base = schema.int.min(1)
base % schema.int  # raises RefinementError
```

Datetime bounds are compared as values. A later bound narrows the schema:

```python
from datetime import datetime

base = schema.datetime.min(datetime(2024, 1, 1))
base % schema.datetime.min(datetime(2024, 2, 1))
# => schema.datetime.min(datetime(2024, 2, 1))
```

An earlier bound is rejected:

```python
base % schema.datetime.min(datetime(2023, 1, 1))
# raises RefinementError
```

`RefinementError` covers narrowing failures and points at the failing path, for
example `$['user']['id']`. Patch construction failures raise
`PatchConstructionError`.

### Data means substitution

Passing data as the second argument substitutes it into the base schema:

```python
base = schema.dict({"id": schema.int.min(1)})
base % {"id": 1}
# => schema.dict({"id": schema.int(1).min(1)})
```

Schema leaves inside nested data are still refined rather than converted to
data:

```python
base % {"id": schema.int.min(1).max(10)}
# => schema.dict({"id": schema.int.min(1).max(10)})
```

### A patch inherits what you omit from the base

Schemas are complete, patches are partial. A schema used with `refine` or
inside `refine.every` must be a narrower schema on its own. A patch inherits
omitted scalar, list, and dict properties from the base (the current schema),
then the completed result is checked for widening. The same rule applies
recursively: a plain schema nested inside a patch is complete, while a nested
`refine.*` stays partial.

Scalar patches inherit omitted bounds:

```python
base = schema.int.min(1).max(100)
base % refine.int.max(10)
# => schema.int.min(1).max(10)
```

Dict patches inherit omitted keys:

```python
base = schema.dict({"id": schema.int.min(1), "name": schema.str})
base % refine.dict({"id": refine.int.max(10)})
# => schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

Inside `refine.dict`, plain `dict` and `list` literals are partial recursively,
so intermediate levels need no `refine.dict` when nothing they change is
omitted:

```python
base = schema.dict({
    "data": schema.dict({
        "user": schema.dict({"id": schema.int.min(1), "name": schema.str}),
    }),
})
base % refine.dict({
    "data": {
        "user": {"id": refine.int.max(10)},
    },
})
# => schema.dict({"data": schema.dict({
#     "user": schema.dict({"id": schema.int.min(1).max(10), "name": schema.str}),
# })})
```

An explicit `schema.dict` / `schema.list` inside a patch stays complete. See
[nested patches](docs/patches.md#do-not-repeat-patch-at-every-nesting-level).

The patch is completed with the base before narrowing:

```python
base = schema.str.len(5, 10)
base % refine.str.contains("a")
# => schema.str.contains('a').len(5, 10)
```

Use `refine.absent` to remove an optional key and `refine.required` to require an
existing optional key.

#### `refine.as_is` keeps the current piece

Use it when you want to keep the current base piece instead of narrowing it,
for list positions and length bounds. In `schema.dict`, expand it to keep every
base key while replacing only some of them.

Keep one length bound:

```python
base = schema.str.len(1, 500)
base % refine.str.len(4, refine.as_is)
# => schema.str.len(4, 500)
```

Keep all base dict keys while replacing only one:

```python
base = schema.dict({"id": schema.int.min(1), "name": schema.str})
base % schema.dict({
    **refine.as_is,
    "id": schema.int.min(1).max(10),
})
# => schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

`refine.as_is` is not used inside `refine.dict`: omitted keys are inherited
automatically.

### Multiple independent conditions

Use `refine.every` or `&` when several narrowing conditions cannot be expressed
by one d42 schema. Every condition is resolved against the same base. The `&`
operator works for schemas, patches, and mixed operands and is always enabled
when `d42_refine` is imported.

```python
base = schema.str

base % refine.every(
    schema.str.len(10),
    schema.str.contains("a"),
    schema.str.contains("b"),
)
# => refine.every(schema.str.len(10), schema.str.contains('a'), schema.str.contains('b'))
```

The same with `&`:

```python
base = schema.str
base % (schema.str.contains("a") & schema.str.contains("b"))
```

In a condition set, schemas are complete and patches remain partial:

```python
base = schema.str.len(5, 10)
base % (schema.str.len(7) & refine.str.contains("a"))
```

Compatibility and overlap of conditions are your responsibility: `every` and
`&` do not check whether the conditions can be satisfied together.

No overlap is allowed at construction time:

```python
schema.int.min(10) & schema.int.max(5)
# => built successfully, but no value satisfies both conditions
```

Incompatible kinds are also allowed at construction time:

```python
schema.int & schema.str
# => built successfully, but no value can be both an int and a str
```

## More examples

- [Schema refinement](docs/refinement.md) — primitives, dicts, lists, `any`,
  aliases, errors, data and the `%` operator.
- [Partial patches](docs/patches.md) — inheritance, `refine.as_is`, and nested
  patches.
- [Multiple conditions](docs/multiple-conditions.md) — independent conditions,
  validation output, and patches inside condition sets.
- [Custom types](docs/custom-types.md) — hooks, hook precedence, and behavior
  without hooks.
- [Exp types](docs/exp-types.md) — `numeric`, `sdict`, and `unordered`.
- [Advanced usage](docs/advanced.md) — boolean checks with `is_refinement`.

## FAQ

### Why does `base % schema` not refine?

Partial schemas from `refine.*` work with `%` without additional setup.
To make `schema % schema` refine as well, call
`refine.enable_global_schema_substitution()` once in your Vedro config or
another file loaded before tests use `%` (see Quick start):

```python
# vedro.config.py
from d42_refine import refine

refine.enable_global_schema_substitution()
```

After that, `schema % schema` refines too, while `schema % value` still
performs ordinary d42 substitution. Call
`refine.disable_global_schema_substitution()` to restore the default.

### In what order do `%` and `&` apply?

`%` binds tighter than `&`, so parenthesize the condition set:

```python
base % a & b    # parsed as (base % a) & b
base % (a & b)  # correct: apply `&` first, then refine base
```

Chained `&` needs no parentheses: `a & b & c`.

### Can I use `fake` with `every` and `patch`?

- `every` returns a `MultipleConditionsSchema` that supports validation, not value
  generation. `fake(...)` raises `NotImplementedError`, even after applying the
  condition set to a base and even when it is nested inside another schema
  (for example in a dict or list). Use `validate` or substitution instead. A
  single condition collapses to itself and keeps its normal behavior.

  ```python
  conditions = refine.every(schema.str.len(3), schema.str.contains("a"))
  fake(schema.dict({"name": conditions}))  # raises NotImplementedError
  ```
- A standalone `Patch` is not a schema, so `fake(refine.int.min(1))` raises
  `TypeError`. Apply it with `refine` first:

  ```python
  base = schema.int.min(1)
  fake(refine(base, refine.int.max(10)))  # works
  ```

- Patch conditions require a base schema for refinement: apply them first with
  `refine(base, conditions)` or `base % conditions`. Using them before that
  raises `PatchBaseSchemaRequiredError`.

### Why are regex and custom schemas not refined by default?

Regex containment is undecidable, and custom types have no refinement rules
without hooks. By default only an identical schema is accepted as-is; otherwise
refinement raises `RefinementError`.

```python
schema.str.regex(r"^[a-z]+$") % schema.str.regex(r"^[a-z]+$")
# => schema.str.regex(r"^[a-z]+$")

schema.str.regex(r"^[a-z]+$") % schema.str.regex(r"^[0-9]+$")
# raises RefinementError

custom(1) % custom(1)
# => custom(1)

custom(1) % custom(2)
# raises RefinementError
```

See [Limitations](docs/refinement.md#limitations) and
[Custom types](docs/custom-types.md).
