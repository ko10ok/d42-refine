import subprocess
import sys
from typing import Any, Callable

from baby_steps import given, then, when
from d42 import schema, validate
from d42.substitution import substitute
from d42.substitution.errors import SubstitutionError
from pytest import raises

from d42_refine import MultipleConditionsSchema, refine


def _with_global_schema_substitution(operation: Callable[[], Any]) -> Any:
    refine.enable_global_schema_substitution()
    try:
        return operation()
    finally:
        refine.disable_global_schema_substitution()


def _assert_patch_operation_without_and_with_global(operation: Callable[[], Any]) -> Any:
    assert not refine.is_global_schema_substitution_enabled()
    result = operation()
    assert not refine.is_global_schema_substitution_enabled()
    with_global = _with_global_schema_substitution(operation)
    assert with_global == result
    assert not refine.is_global_schema_substitution_enabled()
    return result


def test_operator_disabled_by_default():
    with given:
        sch = schema.int

    with when, raises(SubstitutionError):
        sch % schema.int.min(1)

    with then:
        assert not refine.is_global_schema_substitution_enabled()


def test_enable_schema_substitution():
    with given:
        sch = schema.int

    with when:
        refine.enable_global_schema_substitution()
        try:
            res = sch % schema.int.min(1)
        finally:
            refine.disable_global_schema_substitution()

    with then:
        assert res == schema.int.min(1)
        assert not refine.is_global_schema_substitution_enabled()


def test_enable_schema_substitution_keeps_data_substitution():
    with given:
        sch = schema.str.len(1, 5)

    with when:
        refine.enable_global_schema_substitution()
        try:
            res = sch % "abc"
        finally:
            refine.disable_global_schema_substitution()

    with then:
        assert res == substitute(sch, "abc")


def test_enable_schema_substitution_idempotent():
    with given:
        sch = schema.int

    with when:
        refine.enable_global_schema_substitution()
        refine.enable_global_schema_substitution()
        try:
            res = sch % schema.int.min(1)
        finally:
            refine.disable_global_schema_substitution()

    with then:
        assert res == schema.int.min(1)


def test_percent_operator_still_refines_schemas():
    current = schema.int.min(1).max(10)
    narrow = schema.int.min(2).max(9)

    refine.enable_global_schema_substitution()
    try:
        res = current % narrow
    finally:
        refine.disable_global_schema_substitution()

    assert res == narrow


def test_percent_operator_refines_patches():
    current = schema.int.min(1).max(10)

    refine.enable_global_schema_substitution()
    try:
        res = current % refine.int.max(5)
    finally:
        refine.disable_global_schema_substitution()

    assert res == schema.int.min(1).max(5)


def test_percent_operator_does_not_change_data_substitution():
    current = schema.int.min(1).max(10)

    refine.enable_global_schema_substitution()
    try:
        res = current % 5
    finally:
        refine.disable_global_schema_substitution()

    assert res == 5


def test_percent_operator_refines_data_with_nested_schema():
    base = schema.list([schema.int, ...])

    refine.enable_global_schema_substitution()
    try:
        res = base % [1, {"name": schema.str("bob")}]
    finally:
        refine.disable_global_schema_substitution()

    assert res == schema.list([
        schema.int(1),
        schema.dict({"name": schema.str("bob")}),
    ])


def test_disable_schema_substitution_is_idempotent_when_disabled():
    with given:
        refine.disable_global_schema_substitution()

    with when:
        refine.disable_global_schema_substitution()

    with then:
        assert not refine.is_global_schema_substitution_enabled()


def test_and_operator_is_enabled_without_schema_substitution():
    assert not refine.is_global_schema_substitution_enabled()

    result = schema.int.min(1) & schema.int.max(10)

    assert isinstance(result, MultipleConditionsSchema)
    assert not refine.is_global_schema_substitution_enabled()


def test_and_operator_does_not_change_percent_operator():
    refine.enable_global_schema_substitution()
    try:
        combined = schema.int.min(1) & schema.int.max(10)
        refined = schema.int.min(1).max(10) % schema.int.min(2).max(9)
    finally:
        refine.disable_global_schema_substitution()

    assert isinstance(combined, MultipleConditionsSchema)
    assert refined == schema.int.min(2).max(9)


def test_percent_operator_patch_data_patch_deep():
    current = schema.dict({
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str.len(1, 20),
            }),
        }),
    })

    res = _assert_patch_operation_without_and_with_global(
        lambda: current % refine.dict({
            "data": {
                "user": {"id": refine.int.max(10)},
            },
        })
    )

    assert res == schema.dict({
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(10),
                "name": schema.str.len(1, 20),
            }),
        }),
    })


def test_percent_operator_patch_data_schema_deep():
    current = schema.dict({
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str.len(1, 20),
            }),
        }),
    })

    res = _assert_patch_operation_without_and_with_global(
        lambda: current % refine.dict({
            "data": {
                "user": schema.dict({
                    "id": schema.int.min(1).max(50),
                    "name": schema.str.len(1, 10),
                }),
            },
        })
    )

    assert res == schema.dict({
        "data": schema.dict({
            "meta": schema.dict({"source": schema.str}),
            "user": schema.dict({
                "id": schema.int.min(1).max(50),
                "name": schema.str.len(1, 10),
            }),
        }),
    })


def test_percent_operator_patch_works_without_global():
    def operation():
        return schema.int.min(1).max(10) % refine.int.max(5)

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.int.min(1).max(5)


def test_percent_operator_patch_keeps_data_substitution_without_global():
    def operation():
        return schema.int.min(1).max(10) % 5

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == 5


def test_percent_operator_raw_data_with_patch_and_schema_without_global():
    def operation():
        base = schema.dict({
            "user": schema.dict({
                "id": schema.int.min(1).max(100),
                "name": schema.str.len(1, 20),
            }),
        })
        return base % {
            "user": {
                "id": refine.int.max(10),
                "name": schema.str.len(1, 10),
            },
        }

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.dict({
        "user": schema.dict({
            "id": schema.int.min(1).max(10),
            "name": schema.str.len(1, 10),
        }),
    })


def test_percent_operator_patch_with_nested_schema_in_raw_data_without_global():
    def operation():
        base = schema.dict({
            "data": schema.dict({
                "user": schema.dict({
                    "id": schema.int.min(1).max(100),
                    "name": schema.str.len(1, 20),
                }),
            }),
        })
        return base % refine.dict({
            "data": {
                "user": {
                    "id": refine.int.max(10),
                    "name": schema.str.len(1, 10),
                },
            },
        })

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.dict({
        "data": schema.dict({
            "user": schema.dict({
                "id": schema.int.min(1).max(10),
                "name": schema.str.len(1, 10),
            }),
        }),
    })


def test_percent_operator_patch_every_without_global():
    def operation():
        return schema.str.len(5, 10) % refine.every(
            refine.str.len(7),
            refine.str.contains("a"),
        )

    res = _assert_patch_operation_without_and_with_global(operation)

    assert isinstance(res, MultipleConditionsSchema)
    assert not validate(res, "abcdefg").has_errors()
    assert validate(res, "abcdefgh").has_errors()
    assert validate(res, "bcdefgh").has_errors()


def test_percent_operator_mixed_every_without_global():
    def operation():
        return schema.str.len(5, 10) % refine.every(
            schema.str.len(7),
            refine.str.contains("a"),
        )

    res = _assert_patch_operation_without_and_with_global(operation)

    assert isinstance(res, MultipleConditionsSchema)
    assert not validate(res, "abcdefg").has_errors()
    assert validate(res, "abcdefgh").has_errors()
    assert validate(res, "bcdefgh").has_errors()


def test_percent_operator_mixed_and_without_global():
    def operation():
        return schema.str.len(5, 10) % (schema.str.len(7) & refine.str.contains("a"))

    res = _assert_patch_operation_without_and_with_global(operation)

    assert isinstance(res, MultipleConditionsSchema)
    assert not validate(res, "abcdefg").has_errors()
    assert validate(res, "abcdefgh").has_errors()
    assert validate(res, "bcdefgh").has_errors()


def test_percent_operator_patch_with_nested_every_without_global():
    def operation():
        base = schema.dict({"name": schema.str.len(5, 10)})
        return base % refine.dict({
            "name": refine.every(
                refine.str.len(7),
                refine.str.contains("a"),
            ),
        })

    res = _assert_patch_operation_without_and_with_global(operation)

    assert not validate(res, {"name": "abcdefg"}).has_errors()
    assert validate(res, {"name": "abcdefgh"}).has_errors()
    assert validate(res, {"name": "bcdefgh"}).has_errors()


def test_percent_operator_patch_chain_without_global():
    def operation():
        base = schema.dict({
            "id": schema.int.min(1).max(100),
            "name": schema.str,
        })
        narrowed = base % refine.dict({"id": refine.int.max(10)})
        return narrowed % refine.dict({"id": refine.int.min(5)})

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.dict({
        "id": schema.int.min(5).max(10),
        "name": schema.str,
    })


def test_percent_operator_explicit_schema_inside_patch_without_global():
    def operation():
        base = schema.dict({
            "id": schema.int.min(1).max(100),
            "name": schema.str.len(1, 20),
            "tags": schema.list([schema.str.len(1, 10), ...]),
            "meta": schema.dict({
                "source": schema.str,
                "version": schema.int.min(1),
            }),
        })
        return base % refine.dict({
            "id": refine.int.max(10),
            "name": schema.str.len(1, 5),
            "tags": schema.list([schema.str.len(3), ...]),
            "meta": schema.dict({
                "source": schema.str("api"),
                "version": schema.int.min(2),
            }),
        })

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str.len(1, 5),
        "tags": schema.list([schema.str.len(3), ...]),
        "meta": schema.dict({
            "source": schema.str("api"),
            "version": schema.int.min(2),
        }),
    })


def test_percent_operator_schema_in_list_patch_without_global():
    def operation():
        base = schema.list([schema.dict({
            "id": schema.int.min(1).max(100),
            "name": schema.str.len(1, 20),
        }), ...])
        return base % refine.list([{
            "id": refine.int.max(10),
            "name": schema.str.len(1, 5),
        }, ...])

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.list([schema.dict({
        "id": schema.int.min(1).max(10),
        "name": schema.str.len(1, 5),
    }), ...])


def test_percent_operator_every_without_patch_without_global():
    def operation():
        return schema.int % refine.every(
            schema.int.min(2),
            schema.int.max(5),
        )

    res = _assert_patch_operation_without_and_with_global(operation)

    assert isinstance(res, MultipleConditionsSchema)
    assert not validate(res, 3).has_errors()
    assert validate(res, 1).has_errors()
    assert validate(res, 6).has_errors()


def test_percent_operator_is_available_right_after_import():
    code = (
        "from d42 import schema\n"
        "from d42_refine import refine\n"
        "assert schema.int.min(1).max(10) % refine.int.max(5) == schema.int.min(1).max(5)\n"
    )

    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr


def test_percent_operator_schema_data_patch_sequence_without_global():
    def operation():
        base = schema.dict({
            "id": schema.int.min(1).max(100),
            "name": schema.str.len(1, 20),
        })
        return base % {"id": 5, "name": "bob"} % refine.dict({
            "id": refine.int.max(10),
        })

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.dict({
        "id": schema.int(5).min(1).max(10),
        "name": schema.str("bob").len(1, 20),
    })


def test_percent_operator_schema_patch_data_sequence_without_global():
    def operation():
        base = schema.dict({
            "id": schema.int.min(1).max(100),
            "name": schema.str.len(1, 20),
        })
        return base % refine.dict({
            "id": refine.int.max(10),
        }) % {"id": 5, "name": "bob"}

    res = _assert_patch_operation_without_and_with_global(operation)

    assert res == schema.dict({
        "id": schema.int(5).min(1).max(10),
        "name": schema.str("bob").len(1, 20),
    })
