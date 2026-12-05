# Partial patches

A patch is a partial schema used with an existing schema. Omitted scalar, list,
and dict properties are inherited from the current schema, then the completed
result is checked to ensure it does not widen.

```python
from d42 import optional, schema
from d42_refine import RefinementError, patch, refine
```

A schema, unlike a patch, is always complete. When refining with a schema, the
narrow schema must be a subset on its own. Use `patch.*` when you want to
inherit the rest of the current schema.

## Common cases

### Change one field

```python
current = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

refine(current, patch.dict({
    "id": patch.int.max(10),
}))
# schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

### Inherit omitted properties

```python
refine(schema.int.min(1).max(100), patch.int.max(10))
# schema.int.min(1).max(10)

refine(schema.str.len(1, 500), patch.str.min_len(4))
# schema.str.len(4, 500)

refine(schema.list(schema.int).len(1, 5), patch.list.max_len(3))
# schema.list(schema.int).len(1, 3)
```

### Dict patches merge by default

Keys omitted from `patch.dict` are inherited from the current schema.

```python
refine(
    schema.dict({
        "id": schema.int.min(1).max(100),
        "name": schema.str,
        optional("role"): schema.str,
    }),
    patch.dict({"id": patch.int.max(10)}),
)
# all other keys are inherited unchanged, including optional("role")
```

An empty `patch.dict({})` changes nothing and is allowed.

### Remove an optional key with `patch.absent`

```python
current = schema.dict({
    "id": schema.int,
    optional("deleted_at"): schema.str,
})

refine(current, patch.dict({
    "deleted_at": patch.absent,
}))
# schema.dict({"id": schema.int, optional("deleted_at"): optional.absent})
```

The absent key stays visible in `repr` so the result can not be mistaken for a
dict that never had the key. Removing a required key raises
`RefinementError`.

### Require an optional key with `patch.required`

`patch.required` keeps the key schema and only changes it from optional to
required.

```python
current = schema.dict({
    "id": schema.int,
    optional("name"): schema.str.len(1, 10),
})

refine(current, patch.dict({
    "name": patch.required,
}))
# schema.dict({"id": schema.int, "name": schema.str.len(1, 10)})
```

When the base has the `...` wildcard, `patch.required` on an unknown key gives
it `schema.any`; `patch.absent` on an unknown key forbids that key.

### Work with the dict wildcard

```python
base = schema.dict({"id": schema.int, ...: ...})

# add a key; the wildcard is inherited
refine(base, patch.dict({
    "age": patch.int.min(0),
}))
# schema.dict({"id": schema.int, "age": schema.int.min(0), ...: ...})

# remove the wildcard
refine(base, patch.dict({...: patch.absent}))
# schema.dict({"id": schema.int})
```

A strict base dict without the `...` wildcard rejects new keys.

### Keep list positions

```python
refine(
    schema.list([schema.int, schema.str]),
    patch.list([patch.as_is, patch.str.len(1, 5)]),
)
# schema.list([schema.int, schema.str.len(1, 5)])
```

### Override one length bound

```python
refine(schema.str.len(1, 500), patch.str.len(4, patch.as_is))
# schema.str.len(4, 500)

refine(schema.str.len(1, 500), patch.str.len(patch.as_is, 100))
# schema.str.len(1, 100)
```

### Patch a nested schema

```python
refine(
    schema.dict({"user": schema.dict({"id": schema.int.min(1)})}),
    patch.dict({"user": patch.dict({"id": patch.int.min(5)})}),
)
# schema.dict({"user": schema.dict({"id": schema.int.min(5)})})
```

A nested `patch.*` stays partial and inherits from the current schema. A plain
schema nested inside a patch is still complete, the same as at the top level:

```python
current = schema.dict({
    "user": schema.dict({"id": schema.int, "name": schema.str}),
})

refine(current, patch.dict({
    "user": schema.dict({"id": schema.int.min(1), "name": schema.str}),
}))
# ok: the nested schema lists every user key

refine(current, patch.dict({
    "user": schema.dict({"id": schema.int.min(1)}),
}))
# RefinementError: the nested schema omits "name"
```

### Value and properties together

```python
refine(schema.str, patch.str("abc").len(3).alphabet("abc"))
# value, length, and alphabet are all applied
```

Contradictions and empty ranges are rejected when the patch is applied:

```python
refine(schema.str, patch.str.len(5, 3))  # RefinementError
```

## Keeping keys in a schema

`patch.as_is` is not used inside `patch.dict`: omitted keys are inherited
automatically. It is useful in a complete schema when you want to keep the base
dict keys and replace only some of them.

```python
current = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

refine(current, schema.dict({
    **patch.as_is,
    "id": schema.int.min(1).max(10),
}))
# schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})

refine(current, schema.dict({
    **patch.as_is("name"),
    "id": schema.int.min(1).max(10),
}))
# keep only "name" unchanged, while "id" is replaced explicitly
```

Outside `schema.dict`, use `patch.as_is` for list positions and length bounds.

## Rules

- A patch can not widen the current schema; widening raises
  `RefinementError`. A no-op patch is allowed.
- Scalar, list, and dict properties are inherited when omitted.
- Nested `patch.*` values are partial; nested plain schemas are complete.
- In `patch.dict`, omitted keys are inherited. Use `patch.absent` to remove a
  key and `patch.required` to make it required. An absent key remains visible
  as `optional("<key>"): optional.absent` in `repr`.
- `patch.as_is` inside `patch.dict` raises `PatchConstructionError` because it
  does nothing there.
- List positions are patched positionally. Use `patch.as_is` at a position to
  keep it.
- `...` may appear only where the current list has `...`.
- New dict keys require an unconstrained base dict or the `...` wildcard.
- A required dict key may not be removed or turned optional.
- `value` and properties may coexist; contradictions and empty ranges are
  rejected when the patch is applied.

To get the completed schema without refining it, see [Advanced usage](advanced.md).
