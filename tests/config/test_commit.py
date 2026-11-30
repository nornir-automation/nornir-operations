import pytest
from nornir.core.exceptions import OperationInputError
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.config import (
    CommitConfig,
    CommitConfigInput,
    CommitConfigOutput,
    ConfirmCommit,
    ConfirmCommitOutput,
    GetCommitStatus,
    GetCommitStatusOutput,
    RollbackConfig,
    RollbackConfigOutput,
)


@pytest.mark.parametrize(
    ("operation", "name"),
    [
        (CommitConfig, "commit_config"),
        (ConfirmCommit, "confirm_commit"),
        (RollbackConfig, "rollback_config"),
        (GetCommitStatus, "get_commit_status"),
    ],
)
def test_operation_is_registered_under_its_name(operation, name):
    assert OperationRegistry.contract(name) is operation


def test_commit_config_defaults():
    assert CommitConfigInput() == CommitConfigInput(message=None, revert_in=None, save=True)


def test_commit_config_accepts_revert_in_in_seconds():
    assert CommitConfigInput(revert_in=90).revert_in == 90


@pytest.mark.parametrize("revert_in", [0, -60, True, "60", 60.0])
def test_commit_config_rejects_an_invalid_revert_in(revert_in):
    with pytest.raises(ValidationError):
        CommitConfigInput(revert_in=revert_in)


def test_commit_config_rejects_a_misspelled_field(run_fake):
    def task(task, params):
        return CommitConfigOutput(pending_confirmation=False, saved=True)

    with pytest.raises(OperationInputError, match="revert_after"):
        run_fake(CommitConfig, {"revert_after": 60}, task)


def test_get_commit_status_rejects_a_negative_time_left():
    with pytest.raises(ValidationError):
        GetCommitStatusOutput(pending_confirmation=True, revert_in=-1)


def test_commit_config_runs_through_nornir(run_fake):
    def task(task, params):
        return CommitConfigOutput(pending_confirmation=params.revert_in is not None, saved=False)

    result = run_fake(CommitConfig, CommitConfigInput(revert_in=300), task)
    assert result.failed is False
    assert result.result.pending_confirmation is True


@pytest.mark.parametrize(
    ("operation", "output"),
    [
        (ConfirmCommit, ConfirmCommitOutput(saved=True)),
        (RollbackConfig, RollbackConfigOutput(cancelled_pending_commit=True)),
        (GetCommitStatus, GetCommitStatusOutput(pending_confirmation=False)),
    ],
)
def test_confirm_rollback_and_status_run_through_nornir(run_fake, operation, output):
    def task(task, params):
        return output

    result = run_fake(operation, None, task)
    assert result.failed is False
    assert result.result == output
