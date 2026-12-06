# Schema refinement

`refine(base, narrow)` returns the intersection of two schemas. The result is
an ordinary d42 schema: `validate`, `fake`, `represent`, and substitution work
as usual.

A schema is always complete. `refine` does not inherit omitted properties from
`base`: `narrow` must already be a subset on its own. Use `patch.*` when you
want to change only part of the current schema; see
[Partial patches](patches.md).

```python
from d42 import optional, schema
from d42_refine import RefinementError, refine
```

## Common cases

### Tighten numeric bounds

```python
refine(schema.int.min(1).max(10), schema.int.min(3).max(8))
# schema.int.min(3).max(8)

refine(schema.float.min(1.0).max(10.0), schema.float.min(2.0).max(8.0))
# schema.float.min(2.0).max(8.0)
```

### Pin a concrete value

```python
refine(schema.int.min(1), schema.int(3))  # schema.int(3)
refine(schema.str.len(3), schema.str("abc"))  # schema.str("abc")
```

### Reject widening

```python
refine(schema.int.min(1).max(10), schema.int.min(0))
# RefinementError: $: ...
```

### Narrow strings and bytes

```python
refine(schema.str.len(1, 10), schema.str.len(3, 5))
# schema.str.len(3, 5)

refine(schema.str.contains("cat"), schema.str.contains("cat and dog"))
# schema.str.contains("cat and dog")

refine(schema.str.alphabet("abcdef"), schema.str.alphabet("abc"))
# schema.str.alphabet("abc")

refine(schema.bytes.len(1, 10), schema.bytes.len(3, 5))
# schema.bytes.len(3, 5)
```

### Refine dicts recursively

```python
refine(
    schema.dict({"id": schema.int, "name": schema.str}),
    schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)}),
)
# schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
```

### Omitted optional keys become absent

```python
refine(
    schema.dict({"id": schema.int, optional("deleted_at"): schema.str}),
    schema.dict({"id": schema.int.min(1)}),
)
# schema.dict({"id": schema.int.min(1)})
```

List the key explicitly in `narrow` to keep it:

```python
refine(
    schema.dict({"id": schema.int, optional("deleted_at"): schema.str}),
    schema.dict({
        "id": schema.int.min(1),
        optional("deleted_at"): schema.str,
    }),
)
# schema.dict({"id": schema.int.min(1), optional("deleted_at"): schema.str})
```

### Refine lists

```python
refine(
    schema.list([schema.int, schema.str]),
    schema.list([schema.int.min(1), schema.str.len(2)]),
)
# schema.list([schema.int.min(1), schema.str.len(2)])

refine(schema.list.len(1, 5), schema.list.len(2, 3))
# schema.list.len(2, 3)
```

An empty list is a valid narrowing of a typed list:

```python
refine(schema.list(schema.int), schema.list.len(0))  # schema.list.len(0)
```

### Refine `any` branches

```python
refine(
    schema.any(schema.int, schema.str),
    schema.any(schema.int.min(1), schema.str.len(2)),
)
# schema.any(schema.int.min(1), schema.str.len(2))

refine(schema.str, schema.any(schema.str("3")))
# schema.str("3") — a single branch is collapsed
```

An incompatible branch raises `RefinementError`.

## Values, aliases, and errors

### Data means substitution

```python
refine(schema.dict({"id": schema.int}), {"id": 1})
# schema.dict({"id": schema.int(1)}) — same as d42.substitution.substitute(...)
```

Dispatch happens at every level: schema leaves inside nested data are refined,
not treated as raw data.

```python
refine(schema.dict({"id": schema.int.min(1)}), {"id": schema.int.min(1).max(10)})
# schema.dict({"id": schema.int.min(1).max(10)})
```

### Aliases are preserved

```python
base = schema.dict({"id": schema.alias("UserId", schema.int.min(1))})

refine(base, schema.dict({"id": schema.int.min(10)}))
# schema.dict({"id": schema.alias("UserId", schema.int.min(10))})
```

### Types do not coerce

```python
refine(schema.int, schema.bool)          # RefinementError
refine(schema.int, schema.float)         # RefinementError
refine(schema.date, schema.datetime)     # RefinementError
refine(schema.str, schema.bytes)         # RefinementError
```

### Errors carry the path

```python
refine(
    schema.dict({"user": schema.dict({"id": schema.int.min(1)})}),
    schema.dict({"user": schema.dict({"id": schema.int.min(0)})}),
)
# RefinementError: $['user']['id']: ...
```

### `%` operator (opt-in)

`schema % value` always uses d42 substitution. `schema % schema` refines only
after `enable_schema_substitution()`:

```python
from d42_refine import disable_schema_substitution, enable_schema_substitution

schema.int % 42  # schema.int(42) — ordinary d42 substitution

enable_schema_substitution()

schema.int.min(1) % schema.int.min(10).max(20)  # schema.int.min(10).max(20)

disable_schema_substitution()
```

## Limitations

Containment of different regexes is undecidable, so `d42-refine` raises
`RefinementError` instead of guessing. Equal patterns and concrete values work:

```python
refine(schema.str.regex(r"^[a-z]+$"), schema.str.regex(r"^[a-z]+$"))
# schema.str.regex(r"^[a-z]+$")

refine(schema.str.regex(r"^[a-z]+$"), schema.str.regex(r"^[0-9]+$"))
# RefinementError
```

### Custom types

Containment is not provable for a custom schema without hooks. Equal schemas
work; different props need `__d42_refine__`. See
[Using a custom type without support](custom-types.md#using-a-custom-type-without-d42-refine-support).

To combine independent conditions that do not collapse into one schema, see
[Combining conditions](combine.md). For boolean compatibility checks, see
[Advanced usage](advanced.md).
