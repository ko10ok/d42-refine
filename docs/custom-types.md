# Custom types

Custom d42 schemas can take part in refinement and partial patching through
optional hooks.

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
