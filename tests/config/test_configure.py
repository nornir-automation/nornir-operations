import pytest
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.config import Configure, ConfigureInput, ConfigureOutput, DiffConfigOutput


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("configure") is Configure


def test_configure_input_has_the_fields_of_load_and_commit():
    assert set(ConfigureInput.model_fields) == {"config", "replace", "message", "revert_in", "save"}


def test_configure_input_keeps_the_validation_of_load_and_commit():
    with pytest.raises(ValidationError):
        ConfigureInput(config="")
    with pytest.raises(ValidationError):
        ConfigureInput(config="hostname r1", revert_in=0)


def test_configure_runs_through_nornir(run_fake):
    def task(task, params):
        return ConfigureOutput(
            diff=DiffConfigOutput(device_diff="", changed=False),
            committed=False,
            pending_confirmation=False,
            saved=False,
        )

    result = run_fake(Configure, ConfigureInput(config="hostname r1"), task)
    assert result.failed is False
    assert result.result.diff.changed is False
