# Combining conditions

`refine.combine(...)` applies several narrowing conditions to the same base
without collapsing them into one schema. A value must satisfy every condition.
This is useful when no single d42 schema can express the intersection.

```python
from d42 import schema, validate
from d42_refine import RefinementError, patch, refine
```

## Common cases

### Independent checks on one value

```python
result = refine(schema.str, refine.combine(
    schema.str.len(10),
    schema.str.contains("a"),
    schema.str.contains("b"),
))

assert not validate(result, "abcdefghij").has_errors()
assert validate(result, "abcdefghi").has_errors()   # wrong length
assert validate(result, "bcdefghijk").has_errors()  # no "a"
```

### Patch conditions are resolved against the base, not each other

```python
base = schema.str.len(5, 10)

result = refine(base, refine.combine(
    patch.str.len(7),
    patch.str.contains("a"),
))
# both patches are resolved independently against base

assert not validate(result, "abcdefg").has_errors()
assert validate(result, "abcdefgh").has_errors()  # len is 8
```

### A single condition collapses

```python
condition = schema.str.len(3)

refine.combine(condition) is condition  # True
```

### Nested combinations are flattened

```python
refine.combine(
    schema.str.len(3),
    refine.combine(schema.str.contains("a"), schema.str.contains("b")),
)
# refine.combine(
#     schema.str.len(3),
#     schema.str.contains("a"),
#     schema.str.contains("b"),
# )
```

### Schemas are complete, patches are partial

A schema condition must not widen the base on its own. A patch condition is
completed with the base first, so it inherits omitted properties.

```python
base = schema.str.len(5, 10)

refine(base, refine.combine(
    schema.str.len(7),
    patch.str.contains("a"),
))
# schema.str.len(7) is complete, patch.str.contains("a") inherits len(5, 10)

refine(base, refine.combine(
    schema.str.len(7),
    schema.str.contains("a"),
))
# RefinementError: schema.str.contains("a") also allows shorter strings
```

This is the same rule as `refine(base, condition)`: schemas are complete,
patches are partial.

### Validation reports all failing conditions

```python
result = refine(schema.str, refine.combine(
    schema.str.len(3),
    schema.str.contains("a"),
    schema.str.contains("b"),
))

validate(result, "xy")
# Value at _ does not satisfy all combined schemas:
#   Schema 1: ...
#   Schema 2: ...
#   Schema 3: ...
```

Only failing conditions are printed; numbering follows the original condition
index.

### Resolution errors point at the condition

```python
refine(schema.str("abc"), refine.combine(
    patch.str.len(3),
    patch.str.contains("d"),
))
# RefinementError: $[1]: ...
```

### Patches apply to every member

```python
combination = refine(schema.int, refine.combine(
    schema.int.min(1),
    schema.int.max(10),
))

refine(combination, patch.int(5))
# the pinned value 5 must satisfy both members
```

Substitution works the same way: the value is substituted into every member.

### Refining a combination with another schema

A resolved combination can itself be narrowed. A schema of the same kind adds
a condition; a wider schema of the same kind leaves the combination unchanged;
an incompatible kind raises `CombineError` instead of building an empty
intersection.

```python
combination = refine(schema.int, refine.combine(
    schema.int.min(1),
    schema.int.max(10),
))

refine(combination, schema.int.min(5).max(8))
# the accepted range becomes 5..8

refine(combination, schema.int)
# unchanged: 1..10

refine(combination, schema.str)
# CombineError: incompatible schema kind
```

## Things to know

- Conditions must be applied to a base first. An unresolved combination that
  still contains patches raises `CombineApplicationError` (a `TypeError`) when
  validated, substituted, or faked.
- `refine.combine()` with no conditions or invalid conditions raises
  `CombineConstructionError` (a `ValueError` and `TypeError`).
- A resolved combination that can not be narrowed raises `CombineError` (a
  `RefinementError`).
- `patch.as_is`, `patch.absent`, `patch.required`, and raw data are rejected as
  conditions.
- Empty intersections are allowed at construction time; they are not detected
  eagerly.
- `fake` and `~CombineSchema` are not supported and raise `NotImplementedError`.
- Validation always checks every condition and reports all failures, regardless
  of order. Order is significant only for equality and representation.
