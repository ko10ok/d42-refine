# d42-refine

Schema refinement and partial patching for
[d42](https://github.com/d42-schemas/d42).
`refine(base, narrow)` accepts only values accepted by both schemas, and
`refine(current, patch)` applies a partial patch without allowing the schema to
widen. Data is delegated to `d42.substitution.substitute`.

## Install

```shell
pip install d42-refine
```

## Usage

```python
from d42 import optional, schema
from d42_refine import refine

base = schema.dict({
    "id": schema.int,
    "name": schema.str,
    optional("deleted_at"): schema.str,
})
narrow = schema.dict({
    "id": schema.int.min(1),
    "name": schema.str.len(1, 10),
})

refined = refine(base, narrow)
# schema.dict({
#     "id": schema.int.min(1),
#     "name": schema.str.len(1, 10),
#     optional("deleted_at"): schema.str,
# })
```

The result is a normal d42 schema: `validate`, `fake`, `represent`, etc. work.

## Partial patches

Use `patch.*` when only a part of an existing schema changes. A patch is a
partial schema: omitted scalar and list properties are inherited from the
current schema, and `refine` completes the patch before checking that the result
is still narrower.

```python
from d42_refine import patch, refine

current = schema.dict({
    "id": schema.int.min(1).max(100),
    "name": schema.str,
})
partial = patch.dict({
    "id": patch.int.max(10),
    "name": refine.as_is,
})

refine(current, partial)
# schema.dict({
#     "id": schema.int.min(1).max(10),
#     "name": schema.str,
# })
```

### `refine.as_is`

`refine.as_is` says "reuse the current schema unchanged".

```python
# keep one dict key
patch.dict({"id": patch.int.max(10), "name": refine.as_is})

# keep several keys
patch.dict({**refine.as_is("name", "email"), "id": patch.int.max(10)})

# keep every key not mentioned explicitly
patch.dict({**refine.as_is.all(), "id": patch.int.max(10)})

# keep list positions
refine(schema.list([schema.int, schema.str]), patch.list([
    refine.as_is,
    patch.str.len(1, 5),
]))

# override only one length bound
refine(schema.str.len(1, 500), patch.str.len(4, refine.as_is))
# schema.str.len(4, 500)

refine(schema.str.len(1, 500), patch.str.len(refine.as_is, 100))
# schema.str.len(1, 100)
```

### Patch rules

- A patch can only narrow the current schema; widening raises
  `RefinementError`.
- Scalar and list properties are inherited when omitted.
- Dict keys are not inherited implicitly. Keys that should stay must be listed
  explicitly with `refine.as_is` (or keep everything with
  `refine.as_is.all()`).
- List positions are patched positionally. Use `refine.as_is` at a position to
  keep it.
- `...` may appear only in the same position where the current list has `...`.
- New dict keys are allowed only when the current dict has the `...` wildcard.
- A required key may not be omitted or turned optional.
- `value` and properties may coexist; contradictions and empty ranges are
  rejected when the patch is applied.

The completion step is also available directly:

```python
from d42_refine import complete

completed = complete(current, partial)  # a normal schema, not a patch
```

## Data substitution

```python
refine(schema.dict({"id": schema.int}), {"id": 1})
# same as d42.substitution.substitute(...)
```

## `%` operator (opt-in)

`schema % value` always uses d42 substitution and never changes.

`schema % schema` refines only after `enable_schema_substitution()`, which enables it
globally for all schemas until `disable_schema_substitution()`:

```python
schema.int % 42                                 # schema.int(42) — d42 substitution
schema.int.min(1) % schema.int.min(10).max(20)
# SubstitutionError: IntSchema given where int is expected

from d42_refine import (
    disable_schema_substitution,
    enable_schema_substitution,
    patch,
)

enable_schema_substitution()

schema.int.min(1) % schema.int.min(10).max(20)  # schema.int.min(10).max(20)
schema.int % patch.int.min(1)                   # same as refine(schema.int, patch.int.min(1))
schema.int % 42                                 # schema.int(42) — unchanged

disable_schema_substitution()
```

## `any` branches

```python
refine(schema.str, schema.any(schema.str("3"), schema.str("4")))
# schema.any(schema.str("3"), schema.str("4"))

refine(schema.str, schema.any(schema.str("3")))
# schema.str("3")  # single branch is collapsed
```

An incompatible branch raises `RefinementError`.

## Combining conditions

`refine.combine(...)` applies several narrowing conditions to the same base
without collapsing them into a single schema. A value must satisfy every
condition.

```python
from d42_refine import patch, refine

base = refine(schema.str, refine.combine(
    schema.str.len(10),
    schema.str.contains("a"),
    schema.str.contains("b"),
))
# refine.combine(schema.str.len(10), schema.str.contains('a'), schema.str.contains('b'))

refine(schema.int, refine.combine(
    patch.int.min(1),
    patch.int.max(10),
))
```

- Conditions may be schemas or patches; `refine.as_is` and raw data are rejected.
- A single condition collapses to itself; nested combinations are flattened.
- Conditions are resolved independently against the base (patches go through
  `complete` and then a strict refine). A failure points at the condition index,
  for example `$[1]`.
- Validation checks all conditions and aggregates the failures in an
  `any`-style error tree.
- Substitution and patches are applied to every condition. `fake` is not
  supported and raises `NotImplementedError`.

## Check without an exception

```python
from d42_refine import is_refinement

is_refinement(schema.int.min(1), schema.int.min(10))  # True
is_refinement(schema.int.min(1), schema.int)         # False
```

## Rules

- `int` / `float`: stricter `min` / `max`.
- `datetime`: stricter `min` / `max`; values are checked against the bounds.
- `str` / `bytes`: stricter lengths; `contains` only narrower; `alphabet`
  only a subset; `regex` only equal.
- `list`: elements, `type`, `...`, lengths, and `unique` are merged.
- `dict`: keys are refined recursively; required / optional / absent and
  `...` are preserved only if allowed by the base.
- `any`: every branch is refined; incompatible branch = error.
- Aliases are preserved.
- No implicit cross-type coercion: `bool` is not `int`, `int` is not `float`,
  `date` is not `datetime`, and `str` is not `bytes`.
- Equality is allowed. Otherwise `RefinementError` contains the path:
  ```python
  refine(schema.str.regex(r"^[a-z]+$"), schema.str.regex(r"^[0-9]+$"))
  # RefinementError: $: ...
  ```

## Custom type

1. Add the hook to the schema class:
   ```python
   def __d42_refine__(self, refiner, *, narrow, path):
       ...
   ```
2. Refine nested schemas through `refiner`:
   ```python
   from d42.declaration import Props, Schema
   from d42_refine import make_refinement_error

   class BoxSchema(Schema[Props]):
       def __init__(self, item):
           super().__init__(Props({"item": item}))

       @property
       def item(self):
           return self.props.get("item")

       def __d42_refine__(self, refiner, *, narrow, path):
           if not isinstance(narrow, BoxSchema):
               raise make_refinement_error(
                   path, f"BoxSchema can not be refined with {narrow.__class__.__name__}")

           item = refiner.refine(  # recurse into the nested schema
               self.item, narrow.item, refiner.child_path(path, "item"))
           return BoxSchema(item)  # new schema, do not mutate self
   ```
3. Works inside `dict`, `list`, and `any`. Without the hook, equal schemas are
   a no-op and different classes raise `RefinementError`.

### Custom patches

Custom schemas can support `patch.custom(patch_schema)` with two optional hooks:

```python
class BoxSchema(Schema[BoxProps]):
    def __d42_patch_props__(self, patch_props):
        # Merge patch props with the current props. Raise RefinementError
        # when the patch would widen the schema.
        return self.props.update(...)

    def __d42_validate_props__(self, props):
        # Check the merged props for contradictions such as empty ranges.
        if ...:
            raise RefinementError("...")
```

`__d42_patch_props__` returns the merged props. `__d42_validate_props__` runs
after merging and must reject internally inconsistent props. Both hooks may
raise `RefinementError`; its message is annotated with the schema path. Without
`__d42_patch_props__`, a custom schema accepts only an identical patch.

```python
refine(current_box, patch.custom(BoxSchema(BoxProps({"min": 5}))))
```

## Limitations

Containment of different regexes is undecidable, so `d42-refine` raises
`RefinementError` instead of guessing. Equal patterns and concrete values work.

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
