import pytest
from nornir.core.exceptions import OperationInputError
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.config import (
    DiffConfig,
    DiffConfigOutput,
    DiscardConfig,
    DiscardConfigOutput,
    LoadConfig,
    LoadConfigInput,
    LoadConfigOutput,
)


@pytest.mark.parametrize(
    ("operation", "name"),
    [(LoadConfig, "load_config"), (DiffConfig, "diff_config"), (DiscardConfig, "discard_config")],
)
def test_operation_is_registered_under_its_name(operation, name):
    assert OperationRegistry.contract(name) is operation


def test_load_config_defaults_to_merge():
    assert LoadConfigInput(config="hostname r1").replace is False


@pytest.mark.parametrize("config", ["", "   ", "\n\n"])
def test_load_config_rejects_an_empty_config(config):
    with pytest.raises(ValidationError, match="config is empty"):
        LoadConfigInput(config=config, replace=True)


def test_load_config_rejects_an_empty_config_before_any_host_runs(run_fake):
    calls = []

    def task(task, params):
        calls.append(params)
        return LoadConfigOutput(replace=params.replace)

    with pytest.raises(OperationInputError):
        run_fake(LoadConfig, {"config": "", "replace": True}, task)
    assert calls == []


def test_load_config_rejects_a_misspelled_field(run_fake):
    def task(task, params):
        return LoadConfigOutput(replace=params.replace)

    with pytest.raises(OperationInputError, match="replce"):
        run_fake(LoadConfig, {"config": "hostname r1", "replce": True}, task)


def test_models_are_frozen():
    params = LoadConfigInput(config="hostname r1")
    with pytest.raises(ValidationError):
        params.replace = True  # ty: ignore[invalid-assignment] - the test checks that it is rejected


def test_diff_config_optional_fields_default_to_none():
    out = DiffConfigOutput(device_diff="", changed=False)
    assert out.unified_diff is None
    assert out.additions is None
    assert out.subtractions is None


def test_load_config_runs_through_nornir(run_fake):
    def task(task, params):
        return LoadConfigOutput(replace=params.replace)

    result = run_fake(LoadConfig, LoadConfigInput(config="hostname r1", replace=True), task)
    assert result.failed is False
    assert result.result == LoadConfigOutput(replace=True)


def test_diff_config_runs_through_nornir(run_fake):
    def task(task, params):
        return DiffConfigOutput(device_diff="+hostname r2", additions=["hostname r2"], subtractions=[], changed=True)

    result = run_fake(DiffConfig, None, task)
    assert result.failed is False
    assert result.result.additions == ["hostname r2"]


def test_discard_config_runs_through_nornir(run_fake):
    def task(task, params):
        return DiscardConfigOutput(discarded=False)

    result = run_fake(DiscardConfig, None, task)
    assert result.failed is False
    assert result.result.discarded is False
