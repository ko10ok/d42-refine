# Advanced usage

Helpers for cases where the usual `refine` call is not enough.

```python
from d42 import schema
from d42_refine import is_refinement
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
