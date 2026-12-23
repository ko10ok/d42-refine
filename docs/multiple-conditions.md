# Multiple conditions

`refine.every(...)` applies several narrowing conditions to the same base
without collapsing them into one schema. A value must satisfy every condition.
This is useful when no single d42 schema can express the intersection.

The `&` operator is shorthand for `refine.every(left, right)` and works with
schemas, patches, and mixed operands. It is always enabled when `d42_refine`
is imported.

```python
from d42 import schema, validate
from d42_refine import RefinementError, refine
```

## Common cases

### Independent checks on one value

```python
result = schema.str % refine.every(
    schema.str.len(10),
    schema.str.contains("a"),
    schema.str.contains("b"),
)

assert not validate(result, "abcdefghij").has_errors()
assert validate(result, "abcdefghi").has_errors()   # wrong length
assert validate(result, "bcdefghijk").has_errors()  # no "a"
```

### Patch conditions are resolved against the base, not each other

```python
base = schema.str.len(5, 10)

result = base % (refine.str.len(7) & refine.str.contains("a"))
# both patches are resolved independently against base

assert not validate(result, "abcdefg").has_errors()
assert validate(result, "abcdefgh").has_errors()  # len is 8
```

### A single condition collapses

Passing one condition to `every(...)` returns it unchanged:
`refine.every(condition) is condition`.

### Chained conditions are flattened

```python
schema.str.len(3) & schema.str.contains("a") & schema.str.contains("b")
# one schema with three conditions
```

### Schemas are complete, patches are partial

A schema condition must not widen the base on its own. A patch condition is
completed with the base first, so it inherits omitted properties.

```python
base = schema.str.len(5, 10)

base % (schema.str.len(7) & refine.str.contains("a"))
# => schema.str.len(7) is complete, refine.str.contains("a") inherits len(5, 10)

base % (schema.str.len(7) & schema.str.contains("a"))
# raises RefinementError: schema.str.contains("a") also allows shorter strings
```

This is the same rule as `refine(base, condition)`: schemas are complete,
patches are partial.

### Validation reports all failing conditions

```python
result = schema.str % (
    schema.str.len(3) & schema.str.contains("a") & schema.str.contains("b")
)

validate(result, "xy")
# => Value at _ does not satisfy all conditions:
#      Schema 1: ...
#      Schema 2: ...
#      Schema 3: ...
```

Only failing conditions are printed; numbering follows the original condition
index.

### Resolution errors point at the condition

```python
schema.str("abc") % (refine.str.len(3) & refine.str.contains("d"))
# raises RefinementError: $[1]: ...
```

### Patches apply to every member

```python
conditions = schema.int % (schema.int.min(1) & schema.int.max(10))

conditions % refine.int(5)
# => the pinned value 5 must satisfy both members
```

Substitution works the same way: the value is substituted into every member.

### Refining a condition set with another schema

A resolved condition set can itself be narrowed. A schema of the same kind
adds a condition; a wider schema of the same kind leaves the condition set
unchanged; an incompatible kind raises `EveryError` instead of building an empty
intersection.

```python
conditions = schema.int % (schema.int.min(1) & schema.int.max(10))

conditions % schema.int.min(5).max(8)
# => accepted range 5..8

conditions % schema.int
# => unchanged: 1..10

conditions % schema.str
# raises EveryError: incompatible schema kind
```

## Things to know

- Patch conditions require a base schema for refinement: apply them first with
  `refine(base, conditions)` or `base % conditions`. Using a condition set that
  still contains patches for validation, substitution, or `fake` before that
  raises `PatchBaseSchemaRequiredError` (a `TypeError`).
- `refine.every()` with no conditions or invalid conditions raises
  `EveryConditionError` (a `ValueError` and `TypeError`).
- A resolved condition set that can not be narrowed raises `EveryError` (a
  `RefinementError`).
- `refine.as_is`, `refine.absent`, `refine.required`, and raw data are rejected as
  conditions.
- Compatibility and overlap of conditions are the user's responsibility. Empty
  intersections and incompatible kinds are allowed at construction time and are
  not detected eagerly:

  ```python
  schema.int.min(10) & schema.int.max(5)
  # => built successfully, but no value satisfies both conditions

  schema.int & schema.str
  # => built successfully, but no value can be both an int and a str
  ```
- `fake` and `~MultipleConditionsSchema` are not supported and raise
  `NotImplementedError`, including when a condition set is nested inside another
  schema (for example in a dict or list).
- Validation always checks every condition and reports all failures, regardless
  of order. Order is significant only for equality and representation.
