# d42-refine

Schema refinement and partial patching for
[d42](https://github.com/d42-schemas/d42).

`refine(base, narrow)` returns a schema that accepts only values accepted by
both. `refine(current, patch)` changes part of a schema without allowing it to
widen. The result is a normal d42 schema: `validate`, `fake`, `represent`, and
substitution work as usual.

## Install

```shell
pip install d42-refine
```

## Quick start

### Narrow a schema

```python
from d42 import schema
from d42_refine import refine

refine(
    schema.dict({"id": schema.int, "name": schema.str}),
    schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)}),
)
# schema.dict({"id": schema.int.min(1), "name": schema.str.len(1, 10)})
```

### Patch only what changes

```python
from d42_refine import patch, refine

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

### Combine independent conditions

```python
refine(schema.str, refine.combine(
    schema.str.len(10),
    schema.str.contains("a"),
    schema.str.contains("b"),
))
# refine.combine(schema.str.len(10), schema.str.contains('a'), schema.str.contains('b'))
```

## The useful bits

```python
from d42 import schema
from d42_refine import patch, refine
```

### Only narrower schemas

`refine` returns the intersection of two schemas. If the second schema would
allow values outside the first one, refinement is rejected.

```python
refine(schema.int.min(1), schema.int)  # RefinementError
```

### A patch inherits what you omit from the base

Omitted scalar and list properties are taken from the base (the current
schema), then the completed result is checked for widening.

```python
refine(schema.int.min(1).max(100), patch.int.max(10))
# schema.int.min(1).max(10)
```

### Dict keys are explicit

Dict keys are not inherited by a patch. List every key that should stay, or use
`refine.as_is.all()` to keep all the others.

```python
patch.dict({"id": patch.int.max(10), "name": refine.as_is})
patch.dict({**refine.as_is.all(), "id": patch.int.max(10)})
```

### `refine.as_is` keeps the current piece

Use it to reuse a schema, a dict key, a list position, or one length bound.

```python
refine(schema.str.len(1, 500), patch.str.len(4, refine.as_is))
# schema.str.len(4, 500)
```

### `refine.combine` keeps conditions independent

Use it when several narrowing conditions cannot be expressed by one d42 schema.
Every condition is resolved against the same base.

```python
refine.combine(schema.str.contains("a"), schema.str.contains("b"))
```

### Data means substitution

Passing data as the second argument delegates to d42 substitution instead of
creating a narrower schema.

```python
refine(schema.dict({"id": schema.int}), {"id": 1})
# schema.dict({"id": schema.int(1)})
```

### Errors carry the path

A nested mismatch points at the exact key or index.

```python
refine(
    schema.dict({"user": schema.dict({"id": schema.int.min(1)})}),
    schema.dict({"user": schema.dict({"id": schema.int.min(0)})}),
)
# RefinementError: $['user']['id']: ...
```

## More examples

- [Schema refinement](docs/refinement.md) — primitives, dicts, lists, `any`,
  aliases, errors, data and the `%` operator.
- [Partial patches](docs/patches.md) — inheritance, `refine.as_is`, and nested
  patches.
- [Combining conditions](docs/combine.md) — independent conditions, validation
  output, and patches inside combinations.
- [Custom types](docs/custom-types.md) — `__d42_refine__` and custom patches.
- [Advanced usage](docs/advanced.md) — boolean checks with `is_refinement` and
  direct patch completion with `complete`.

## Development

```shell
make install
make test
make lint
make coverage
```

An LLM-oriented API summary is packaged as `d42_refine/llms.txt`.

## Release

Base version lives in `d42_refine/version`. CI appends `EXT_VERSION` (`a1`,
`b1`, `rc1`) to it.

```shell
make tag          # v0.1.0
make tag-alpha    # v0.1.0a1
make tag-beta
make tag-rc
make push-tags
```

Publishing uses GitHub OIDC trusted publishing, no PyPI token. Alpha can be
published manually: Actions → Check and publish → Run workflow → Publish alpha.
Configure the PyPI trusted publisher environment as `manual-gate` for it.

## License

Apache-2.0
