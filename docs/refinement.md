# Schema refinement

`refine(base, narrow)` returns the intersection of two schemas. The result is
an ordinary d42 schema: `validate`, `fake`, `represent`, and substitution work
as usual.

A schema is always complete. `refine` does not inherit omitted properties from
`base`: `narrow` must already be a subset on its own. Use `refine.*` when you
want to change only part of the current schema; see
[Partial patches](patches.md).

```python
from d42 import optional, schema
from d42_refine import RefinementError, refine
```

## Common cases

### Tighten numeric bounds

```python
schema.int.min(1).max(10) % schema.int.min(3).max(8)
# => schema.int.min(3).max(8)

schema.float.min(1.0).max(10.0) % schema.float.min(2.0).max(8.0)
# => schema.float.min(2.0).max(8.0)
```

### Pin a concrete value

```python
schema.int.min(1) % schema.int(3)  # schema.int(3)
schema.str.len(3) % schema.str("abc")  # schema.str("abc")
```

### Reject widening

```python
schema.int.min(1).max(10) % schema.int.min(0)
# raises RefinementError: $: ...
```

### Narrow strings and bytes

```python
schema.str.len(1, 10) % schema.str.len(3, 5)
# => schema.str.len(3, 5)

schema.str.contains("cat") % schema.str.contains("cat and dog")
# => schema.str.contains("cat and dog")

schema.str.alphabet("abcdef") % schema.str.alphabet("abc")
# => schema.str.alphabet("abc")

schema.bytes.len(1, 10) % schema.bytes.len(3, 5)
# => schema.bytes.len(3, 5)
```

### Refine dicts recursively

```python
schema.dict({"id": schema.int, "name": schema.str}) % schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
# => schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
```

### Omitted optional keys become absent

```python
schema.dict({"id": schema.int, optional("deleted_at"): schema.str}) % schema.dict({"id": schema.int.min(1)})
# => schema.dict({"id": schema.int.min(1)})
```

List the key explicitly in `narrow` to keep it:

```python
schema.dict({"id": schema.int, optional("deleted_at"): schema.str}) % schema.dict({
        "id": schema.int.min(1),
        optional("deleted_at"): schema.str,
    })
# => schema.dict({"id": schema.int.min(1), optional("deleted_at"): schema.str})
```

### Refine lists

```python
schema.list([schema.int, schema.str]) % schema.list([schema.int.min(1), schema.str.len(2)])
# => schema.list([schema.int.min(1), schema.str.len(2)])

schema.list.len(1, 5) % schema.list.len(2, 3)
# => schema.list.len(2, 3)
```

An empty list is a valid narrowing of a typed list:

```python
schema.list(schema.int) % schema.list.len(0)  # schema.list.len(0)
```

### Refine `any` branches

```python
schema.any(schema.int, schema.str) % schema.any(schema.int.min(1), schema.str.len(2))
# => schema.any(schema.int.min(1), schema.str.len(2))

schema.str % schema.any(schema.str("3"))
# => schema.str("3") — a single branch is collapsed
```

An incompatible branch raises `RefinementError`.

## Values, aliases, and errors

### Data means substitution

```python
schema.dict({"id": schema.int}) % {"id": 1}
# => schema.dict({"id": schema.int(1)}) — same as d42.substitution.substitute(...)
```

Dispatch happens at every level: schema leaves inside nested data are refined,
not treated as raw data.

```python
schema.dict({"id": schema.int.min(1)}) % {"id": schema.int.min(1).max(10)}
# => schema.dict({"id": schema.int.min(1).max(10)})
```

### Aliases are preserved

```python
base = schema.dict({"id": schema.alias("UserId", schema.int.min(1))})

base % schema.dict({"id": schema.int.min(10)})
# => schema.dict({"id": schema.alias("UserId", schema.int.min(10))})
```

### Types do not coerce

```python
schema.int % schema.bool          # raises RefinementError
schema.int % schema.float         # raises RefinementError
schema.date % schema.datetime     # raises RefinementError
schema.str % schema.bytes         # raises RefinementError
```

### Errors carry the path

```python
schema.dict({"user": schema.dict({"id": schema.int.min(1)})}) % schema.dict({"user": schema.dict({"id": schema.int.min(0)})})
# raises RefinementError: $['user']['id']: ...
```

### `%` operator

Partial schemas from `refine.*` work with `%` without setup; only
`schema % schema` does not work without global schema substitution enabled.
`schema % value` always uses d42 substitution.

```python
from d42 import schema
from d42_refine import refine

schema.dict({"id": schema.int.min(1).max(100)}) % refine.dict({"id": schema.int.min(5).max(10)})
# works without global schema substitution

refine.enable_global_schema_substitution()

schema.int % 42  # schema.int(42) — ordinary d42 substitution

schema.int.min(1) % schema.int.min(10).max(20)  # schema.int.min(10).max(20)
```

## Limitations

Containment of different regexes is undecidable, so `d42-refine` raises
`RefinementError` instead of guessing. Equal patterns and concrete values work:

```python
schema.str.regex(r"^[a-z]+$") % schema.str.regex(r"^[a-z]+$")
# => schema.str.regex(r"^[a-z]+$")

schema.str.regex(r"^[a-z]+$") % schema.str.regex(r"^[0-9]+$")
# raises RefinementError
```

### Custom types

Containment is not provable for a custom schema without hooks. Equal schemas
work; different props need `__d42_refine__`. See
[Using a custom type without support](custom-types.md#using-a-custom-type-without-d42-refine-support).

For independent conditions that do not collapse into one schema, see
[Multiple conditions](multiple-conditions.md). For boolean compatibility checks, see
[Advanced usage](advanced.md).
