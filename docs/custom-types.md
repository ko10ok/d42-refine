# Custom types

Custom d42 schemas can take part in refinement through optional hooks.

## Refinement hook

Implement `__d42_refine__` to teach a schema how to narrow another schema:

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
                path,
                f"BoxSchema can not be refined with {narrow.__class__.__name__}",
            )

        item = refiner.refine(
            self.item,
            narrow.item,
            refiner.child_path(path, "item"),
        )
        return BoxSchema(item)
```

Rules:

- Return a new schema; do not mutate the current one.
- Recurse through `refiner` so nested paths and errors stay consistent.
- The hook works inside `dict`, `list`, and `any`.
- Without the hook, equal schemas are a no-op and different classes raise
  `RefinementError`.

## Custom patches

Custom schemas can support `patch.custom(...)` with two optional hooks:

```python
class BoxSchema(Schema[BoxProps]):
    def __d42_patch_props__(self, patch_props):
        # Merge patch props with the current props.
        # Raise RefinementError if the patch would widen the schema.
        return self.props.update(...)

    def __d42_validate_props__(self, props):
        # Reject internally inconsistent props, such as empty ranges.
        if ...:
            raise RefinementError("...")
```

- `__d42_patch_props__` returns the merged props.
- `__d42_validate_props__` runs after merging.
- Both hooks may raise `RefinementError`; its message is annotated with the
  schema path.
- Without `__d42_patch_props__`, a custom schema accepts only an identical
  patch.

```python
refine(current_box, patch.custom(BoxSchema(BoxProps({"min": 5}))))
```

## Using a custom type without d42-refine support

Suppose `custom(1)` comes from a library and implements no d42-refine hooks.
This is what callers can rely on.

### Equal schemas

Same class and props — no-op:

```python
refine(custom(1), custom(1))  # custom(1)
```

### Nested schemas

Equal nested leaves work; narrowing them does not:

```python
refine(schema.dict({"x": custom(1)}), schema.dict({"x": custom(1)}))
# schema.dict({"x": custom(1)})

refine(schema.dict({"x": custom(1)}), schema.dict({"x": custom(2)}))
# RefinementError: $['x']: ...
```

### `any`

`schema.any` on either side accepts the custom schema:

```python
refine(schema.any, custom(1))             # custom(1)
refine(custom(1), schema.any(custom(1)))  # custom(1)
```

### Different props

`RefinementError`, even if the type overrides `__accept__`:

```python
refine(custom(1), custom(2))  # RefinementError: $: ...
```

### Raw data

Data is applied through d42 substitution. Without substitution visitors for the
custom type it raises `SubstitutionError`:

```python
refine(custom(1), 5)  # SubstitutionError
```

If you need narrowing, the type has to implement `__d42_refine__`.

## Which hook wins

When both schemas provide hooks, the base wins:

1. `any` narrow dispatch
2. `base.__d42_refine__`
3. equal schema short-circuit
4. `narrow.__d42_refine_base__`
5. default visitor

So an existing custom type keeps its behavior even if the narrow schema also
defines a hook.

```python
refine(BaseSchema(), NarrowSchema())
# BaseSchema.__d42_refine__ runs
# NarrowSchema.__d42_refine_base__ is skipped
```
