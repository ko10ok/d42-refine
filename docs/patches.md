# Partial patches

A patch is a partial schema used with an existing schema. Omitted scalar, list,
and dict properties are inherited from the current schema, then the completed
result is checked to ensure it does not widen.

```python
from d42 import optional, schema
from d42_refine import RefinementError, refine
```

A schema, unlike a patch, is always complete. When refining with a schema, the
narrow schema must be a subset on its own. Use `refine.*` when you want to
inherit the rest of the current schema.

## Common cases

### Change one field

```python
current = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

current % refine.dict({
    "id": refine.int.max(10),
})
# => schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})
```

### Inherit omitted properties

```python
schema.int.min(1).max(100) % refine.int.max(10)
# => schema.int.min(1).max(10)

schema.str.len(1, 500) % refine.str.min_len(4)
# => schema.str.len(4, 500)

schema.list(schema.int).len(1, 5) % refine.list.max_len(3)
# => schema.list(schema.int).len(1, 3)
```

### Dict patches merge by default

Keys omitted from `refine.dict` are inherited from the current schema.

```python
schema.dict({
        "id": schema.int.min(1).max(100),
        "name": schema.str,
        optional("role"): schema.str,
    }) % refine.dict({"id": refine.int.max(10)})
# all other keys are inherited unchanged, including optional("role")
```

An empty `refine.dict({})` changes nothing and is allowed.

### Remove an optional key with `refine.absent`

```python
current = schema.dict({
    "id": schema.int,
    optional("deleted_at"): schema.str,
})

current % refine.dict({
    "deleted_at": refine.absent,
})
# => schema.dict({"id": schema.int, optional("deleted_at"): optional.absent})
```

The absent key stays visible in `repr` so the result can not be mistaken for a
dict that never had the key. Removing a required key raises
`RefinementError`.

### Require an optional key with `refine.required`

`refine.required` keeps the key schema and only changes it from optional to
required.

```python
current = schema.dict({
    "id": schema.int,
    optional("name"): schema.str.len(1, 10),
})

current % refine.dict({
    "name": refine.required,
})
# => schema.dict({"id": schema.int, "name": schema.str.len(1, 10)})
```

When the base has the `...` wildcard, `refine.required` on an unknown key gives
it `schema.any`; `refine.absent` on an unknown key forbids that key.

### Work with the dict wildcard

```python
base = schema.dict({"id": schema.int, ...: ...})

# add a key; the wildcard is inherited
base % refine.dict({
    "age": refine.int.min(0),
})
# => schema.dict({"id": schema.int, "age": schema.int.min(0), ...: ...})

# remove the wildcard
base % refine.dict({...: refine.absent})
# => schema.dict({"id": schema.int})
```

A strict base dict without the `...` wildcard rejects new keys.

### Keep list positions

```python
schema.list([schema.int, schema.str]) % refine.list([refine.as_is, refine.str.len(1, 5)])
# => schema.list([schema.int, schema.str.len(1, 5)])
```

### Override one length bound

```python
schema.str.len(1, 500) % refine.str.len(4, refine.as_is)
# => schema.str.len(4, 500)

schema.str.len(1, 500) % refine.str.len(refine.as_is, 100)
# => schema.str.len(1, 100)
```

### Patch a nested schema

```python
schema.dict({"user": schema.dict({"id": schema.int.min(1)})}) % refine.dict({"user": refine.dict({"id": refine.int.min(5)})})
# => schema.dict({"user": schema.dict({"id": schema.int.min(5)})})
```

A nested `refine.*` stays partial and inherits from the current schema. A plain
schema nested inside a patch is still complete, the same as at the top level:

```python
current = schema.dict({
    "user": schema.dict({"id": schema.int, "name": schema.str}),
})

current % refine.dict({
    "user": schema.dict({"id": schema.int.min(1), "name": schema.str}),
})
# ok: the nested schema lists every user key

current % refine.dict({
    "user": schema.dict({"id": schema.int.min(1)}),
})
# raises RefinementError: the nested schema omits "name"
```

### Do not repeat `patch` at every nesting level

Inside `refine.dict`, plain `dict` and `list` literals are partial recursively:
omitted keys and positions are inherited without wrapping every intermediate
level in `refine.dict` / `refine.list`. Use `refine.*` only where you actually
change something, such as a scalar leaf:

```python
base = schema.dict({
    "data": schema.dict({
        "meta": schema.dict({"source": schema.str}),
        "user": schema.dict({
            "id": schema.int.min(1).max(100),
            "name": schema.str.len(1, 20),
        }),
    }),
})

base % refine.dict({
    "data": {
        "user": {"id": refine.int.max(10)},
    },
})
# => schema.dict({
#     "data": schema.dict({
#         "meta": schema.dict({"source": schema.str}),
#         "user": schema.dict({
#             "id": schema.int.min(1).max(10),
#             "name": schema.str.len(1, 20),
#         }),
#     }),
# })
```

`version`, `data.meta`, and `data.user.name` are inherited because they were
omitted. An explicit `schema.dict` / `schema.list` inside the same patch turns
that branch back into a complete schema:

```python
base % refine.dict({
    "data": {
        "user": schema.dict({
            "id": schema.int.min(1).max(50),
            "name": schema.str.len(1, 10),
        }),
    },
})
# ok: the nested schema is complete and narrows both fields
```

### Value and properties together

```python
schema.str % refine.str("abc").len(3).alphabet("abc")
# value, length, and alphabet are all applied
```

Contradictions and empty ranges are rejected when the patch is applied:

```python
schema.str % refine.str.len(5, 3)  # raises RefinementError
```

## Keeping keys in a schema

`refine.as_is` is not used inside `refine.dict`: omitted keys are inherited
automatically. It is useful in a complete schema when you want to keep the base
dict keys and replace only some of them.

```python
current = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

current % schema.dict({
    **refine.as_is,
    "id": schema.int.min(1).max(10),
})
# => schema.dict({"id": schema.int.min(1).max(10), "name": schema.str})

current % schema.dict({
    **refine.as_is("name"),
    "id": schema.int.min(1).max(10),
})
# keep only "name" unchanged, while "id" is replaced explicitly
```

Outside `schema.dict`, use `refine.as_is` for list positions and length bounds.

## Rules

- A patch can not widen the current schema; widening raises
  `RefinementError`. A no-op patch is allowed.
- Scalar, list, and dict properties are inherited when omitted.
- Nested `refine.*` values are partial; nested plain schemas are complete.
- In `refine.dict`, omitted keys are inherited. Use `refine.absent` to remove a
  key and `refine.required` to make it required. An absent key remains visible
  as `optional("<key>"): optional.absent` in `repr`.
- `refine.as_is` inside `refine.dict` raises `PatchConstructionError` because it
  does nothing there.
- List positions are patched positionally. Use `refine.as_is` at a position to
  keep it.
- `...` may appear only where the current list has `...`.
- New dict keys require an unconstrained base dict or the `...` wildcard.
- A required dict key may not be removed or turned optional.
- `value` and properties may coexist; contradictions and empty ranges are
  rejected when the patch is applied.
