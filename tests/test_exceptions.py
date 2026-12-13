import copy
import pickle

import pytest
from nornir.core.exceptions import OperationError
from nornir.core.operations import Operation

from nornir_operations._models import OperationModel
from nornir_operations.exceptions import (
    CandidateAlreadyLoaded,
    CommitConfigError,
    DeviceRejectedError,
    DiagnosticCommandError,
    LoadConfigError,
    NoCandidateLoaded,
    NoPendingCommit,
    NornirOperationsError,
    PendingCommitExists,
    RollbackConfigError,
    UnsupportedInput,
)


def _errors() -> list[NornirOperationsError]:
    return [
        UnsupportedInput(operation="commit_config", field="revert_in", reason="multiples of 60 only"),
        NoCandidateLoaded(operation="diff_config"),
        CandidateAlreadyLoaded(operation="load_config"),
        NoPendingCommit(operation="confirm_commit"),
        PendingCommitExists(operation="commit_config"),
        LoadConfigError(operation="load_config", device_output="% Invalid input"),
        CommitConfigError(operation="commit_config"),
        RollbackConfigError(operation="rollback_config", device_output="no rollback file"),
        DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist"),
    ]


@pytest.mark.parametrize("error", _errors(), ids=lambda e: type(e).__name__)
def test_error_is_an_operation_error(error):
    assert isinstance(error, NornirOperationsError)
    assert isinstance(error, OperationError)
    assert error.operation in {
        "commit_config",
        "diff_config",
        "load_config",
        "confirm_commit",
        "rollback_config",
        "ping",
    }


def test_error_keeps_the_operation_name():
    assert NoCandidateLoaded(operation="diff_config").operation == "diff_config"


def test_unsupported_input_attributes_and_message():
    error = UnsupportedInput(operation="commit_config", field="revert_in", reason="multiples of 60 only")
    assert error.field == "revert_in"
    assert error.reason == "multiples of 60 only"
    assert str(error) == "commit_config: cannot honor input 'revert_in': multiples of 60 only"


def test_state_error_messages():
    assert str(NoCandidateLoaded(operation="diff_config")) == "diff_config: no candidate configuration is loaded"
    assert str(CandidateAlreadyLoaded(operation="load_config")) == (
        "load_config: a candidate configuration is already loaded; run discard_config first"
    )
    assert str(NoPendingCommit(operation="confirm_commit")) == "confirm_commit: no commit waits for confirmation"
    assert str(PendingCommitExists(operation="commit_config")) == (
        "commit_config: a commit already waits for confirmation; run confirm_commit or rollback_config first"
    )


def test_device_rejected_message_includes_output():
    error = LoadConfigError(operation="load_config", device_output="% Invalid input")
    assert error.device_output == "% Invalid input"
    assert str(error) == "load_config: the device rejected the configuration\n% Invalid input"
    assert str(CommitConfigError(operation="commit_config")) == "commit_config: the device rejected the commit"
    assert CommitConfigError(operation="commit_config").device_output is None
    assert str(RollbackConfigError(operation="rollback_config")) == "rollback_config: the device rejected the rollback"


@pytest.mark.parametrize("cls", [LoadConfigError, CommitConfigError, RollbackConfigError, DiagnosticCommandError])
def test_device_errors_share_a_base(cls):
    assert issubclass(cls, DeviceRejectedError)


def test_diagnostic_command_error_message():
    error = DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist")
    assert str(error) == "ping: the device rejected the command\n% VRF RED does not exist"
    assert error.device_output == "% VRF RED does not exist"


@pytest.mark.parametrize("error", _errors(), ids=lambda e: type(e).__name__)
def test_error_survives_copy_and_pickle(error):
    for clone in (copy.copy(error), copy.deepcopy(error), pickle.loads(pickle.dumps(error))):
        assert type(clone) is type(error)
        assert str(clone) == str(error)
        assert clone.__dict__ == error.__dict__


class _PackageCommitError(CommitConfigError):
    """A subclass with its own argument, as an implementation package could define."""

    def __init__(self, *, operation: str, code: int) -> None:
        self.code = code
        super().__init__(operation=operation, device_output=f"error {code}")


@pytest.mark.parametrize(
    "error",
    [
        NornirOperationsError(operation="commit_config", message="free text"),
        _PackageCommitError(operation="commit_config", code=42),
    ],
    ids=["base", "package-subclass"],
)
def test_base_class_and_package_subclass_survive_copy_and_pickle(error):
    for clone in (copy.copy(error), copy.deepcopy(error), pickle.loads(pickle.dumps(error))):
        assert type(clone) is type(error)
        assert str(clone) == str(error)
        assert clone.__dict__ == error.__dict__


class _ProbeInput(OperationModel):
    pass


class _ProbeOutput(OperationModel):
    ok: bool


class _Probe(Operation[_ProbeInput, _ProbeOutput]):
    name = "test_probe"


def test_unsupported_input_fails_only_the_host(run_fake):
    def task(task, params):
        raise UnsupportedInput(operation="test_probe", field="revert_in", reason="x")

    result = run_fake(_Probe, None, task)
    assert result.failed is True
    assert isinstance(result.exception, UnsupportedInput)
    assert result.exception.field == "revert_in"
