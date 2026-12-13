import importlib

import pytest

import nornir_operations


def test_version_is_set():
    assert isinstance(nornir_operations.__version__, str)
    assert nornir_operations.__version__ != ""


@pytest.mark.parametrize(
    "module", ["nornir_operations.getters", "nornir_operations.config", "nornir_operations.diagnostics"]
)
def test_subpackages_import(module: str):
    importlib.import_module(module)


def test_nornir_provides_operations():
    from nornir.core.operations import Operation, OperationRegistry  # noqa: PLC0415

    assert Operation is not None
    assert OperationRegistry is not None
