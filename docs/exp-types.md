# Exp types

`d42-refine` supports the `numeric`, `sdict`, and `unordered` types from
[`district42-exp-types`](https://pypi.org/project/district42-exp-types/).

Import the type module to register it with d42:

```python
import district42_exp_types.numeric  # registers schema.numeric
from d42 import schema

from d42_refine import refine

schema.numeric.min(1).max(10) % schema.numeric.min(5).max(10)
# => schema.numeric.min(5).max(10)
```

## numeric

`numeric` refines like ordered numbers: `min` and `max` are tightened, a fixed
`value` must satisfy the base bounds, and widening raises `RefinementError`.

```python
schema.numeric.min(1) % schema.numeric("5")
# => schema.numeric("5")

schema.numeric.min(1) % schema.numeric.min(0)
# raises RefinementError: $: ...
```

Raw data is ordinary d42 substitution:

```python
schema.numeric.min(1) % "5"  # schema.numeric("5").min(1)
```

## sdict

`sdict` refines like `dict`, including nested keys, optional keys, wildcards,
and dotted keys in raw data. Results keep the `SDictSchema` class.

```python
schema.sdict({"user.name": schema.str}) % schema.sdict({"user.name": schema.str.len(2)})
# => schema.sdict({"user.name": schema.str.len(2)})

schema.sdict({"user.id": schema.int}) % {"user.id": 5}
# => schema.sdict({"user.id": schema.int(5)})
```

## unordered

`unordered` compares required elements without regard to order. Fixed, typed,
head, tail, and body (`...`) forms are supported; an unprovable subset is
rejected rather than guessed.

```python
schema.unordered([schema.int, schema.str]) % schema.unordered([schema.str.len(2), schema.int.min(1)])
# => schema.unordered([schema.str.len(2), schema.int.min(1)])

schema.unordered([..., schema.int, ...]) % schema.unordered([schema.int.min(1), schema.str])
# => schema.unordered([schema.int.min(1), schema.str])
```

## Patches

`refine.numeric`, `refine.sdict`, and `refine.unordered` are always visible, but
they raise `PatchConstructionError` until the matching type module is imported.

```python
import district42_exp_types.sdict  # noqa: F401
from d42_refine import refine

schema.sdict({"id": schema.int}) % refine.sdict({"id": refine.int.min(1)})
# => schema.sdict({"id": schema.int.min(1)})
```

Without registration:

```python
refine.numeric
# raises PatchConstructionError: refine.numeric is unavailable:
#      district42_exp_types.numeric is not imported/registered. ...
```
