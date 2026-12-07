from d42_refine._exp_types import _install_numeric, _install_sdict, _install_unordered, ensure_for


def test_exp_type_install_is_idempotent():
    _install_numeric()
    _install_numeric()
    _install_sdict()
    _install_sdict()
    _install_unordered()
    _install_unordered()


def test_ensure_for_unknown_exp_family_is_noop():
    class UnknownSchema:
        pass

    UnknownSchema.__module__ = "district42_exp_types.unknown._schema"

    ensure_for(UnknownSchema())
