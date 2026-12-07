from d42_refine._exp_types import _install_numeric, _install_sdict, _install_unordered


def test_exp_type_install_is_idempotent():
    _install_numeric()
    _install_numeric()
    _install_sdict()
    _install_sdict()
    _install_unordered()
    _install_unordered()
