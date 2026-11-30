import pytest
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.exceptions import UnsupportedInput
from nornir_operations.getters import GetConfig, GetConfigInput, GetConfigOutput


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("get_config") is GetConfig


def test_get_config_defaults():
    assert GetConfigInput() == GetConfigInput(source="running", sanitized=False, clean=False)


def test_get_config_rejects_an_unknown_source():
    with pytest.raises(ValidationError):
        GetConfigInput(source="all")  # ty: ignore[invalid-argument-type] - the test checks that it is rejected


def test_get_config_runs_through_nornir(run_fake):
    def task(task, params):
        return GetConfigOutput(source=params.source, config="hostname r1")

    result = run_fake(GetConfig, GetConfigInput(source="startup"), task)
    assert result.failed is False
    assert result.result.source == "startup"


def test_get_config_unsupported_source_fails_the_host(run_fake):
    def task(task, params):
        raise UnsupportedInput(operation="get_config", field="source", reason="no startup configuration")

    result = run_fake(GetConfig, GetConfigInput(source="startup"), task)
    assert result.failed is True
    assert result.exception.field == "source"
