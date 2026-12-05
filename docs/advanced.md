# Advanced usage

Helpers for cases where the usual `refine` call is not enough.

```python
from d42 import schema
from d42_refine import complete, is_refinement, patch, refine
```

## Check without an exception

`is_refinement` answers the same question as `refine` but returns a boolean
instead of raising `RefinementError`.

```python
is_refinement(schema.int.min(1), schema.int.min(10))  # True
is_refinement(schema.int.min(1), schema.int)          # False
```

Use it when you want to test compatibility without handling exceptions, for
example when choosing between several candidate schemas.

## Complete a patch without refining

`complete` applies a patch to the current schema and returns the completed
schema without the final refinement check.

```python
complete(schema.int.min(1).max(10), patch.int.max(5))
# schema.int.min(1).max(5)
```

This is useful when you need to inspect or reuse the completed schema, or when
you want to run the refinement step separately.

```python
completed = complete(schema.int.min(1).max(10), patch.int.max(5))
refine(completed, patch.int.min(3))
# schema.int.min(3).max(5)
```
