# Partial patches

A patch is a partial schema used with an existing schema. Omitted scalar and
list properties are inherited from the current schema, then the completed
result is checked to ensure it only narrows.

```python
from d42 import optional, schema
from d42_refine import RefinementError, patch, refine
```

## Common cases

### Change one field

```python
current = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})

refine(current, patch.dict({
    "id": patch.int.max(10),
    "name": refine.as_is,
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

### Keep a dict key with `refine.as_is`

```python
patch.dict({"id": patch.int.max(10), "name": refine.as_is})
```

### Keep several keys

```python
patch.dict({**refine.as_is("name", "email"), "id": patch.int.max(10)})
```

### Keep every other key

```python
patch.dict({**refine.as_is.all(), "id": patch.int.max(10)})
```

Dict keys are not inherited implicitly. A required key omitted from the patch
is an error; a key that should stay must be listed with `refine.as_is`.

### Keep list positions

```python
refine(
    schema.list([schema.int, schema.str]),
    patch.list([refine.as_is, patch.str.len(1, 5)]),
)
# schema.list([schema.int, schema.str.len(1, 5)])
```

### Override one length bound

```python
refine(schema.str.len(1, 500), patch.str.len(4, refine.as_is))
# schema.str.len(4, 500)

refine(schema.str.len(1, 500), patch.str.len(refine.as_is, 100))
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

### Optional keys

```python
current = schema.dict({
    "id": schema.int,
    optional("name"): schema.str,
})

# omit the optional key: it becomes absent
refine(current, patch.dict({"id": refine.as_is}))

# keep it optional
refine(current, patch.dict({
    "id": refine.as_is,
    "name": refine.as_is,
}))

# make it required
refine(current, patch.dict({
    "id": refine.as_is,
    "name": patch.str.len(1, 10),
}))
```

### Add a key only when the base allows it

```python
base = schema.dict({"id": schema.int, ...: ...})

refine(base, patch.dict({
    **refine.as_is.all(),
    "age": patch.int.min(0),
}))
# schema.dict({"id": schema.int, "age": schema.int.min(0), ...: ...})
```

Without the `...` wildcard in the base, adding a new key raises
`RefinementError`.

### Value and properties together

```python
refine(schema.str, patch.str("abc").len(3).alphabet("abc"))
# value, length, and alphabet are all applied
```

Contradictions and empty ranges are rejected when the patch is applied:

```python
refine(schema.str, patch.str.len(5, 3))  # RefinementError
```

## Rules

- A patch can only narrow the current schema; widening raises
  `RefinementError`.
- Scalar and list properties are inherited when omitted.
- Dict keys are not inherited implicitly. Use `refine.as_is` or
  `refine.as_is.all()`.
- List positions are patched positionally. Use `refine.as_is` at a position to
  keep it.
- `...` may appear only where the current list has `...`.
- New dict keys are allowed only when the current dict has the `...` wildcard.
- A required key may not be omitted or turned optional.
- `value` and properties may coexist; contradictions and empty ranges are
  rejected when the patch is applied.

To get the completed schema without refining it, see [Advanced usage](advanced.md).
