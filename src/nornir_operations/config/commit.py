"""Operations that commit a candidate, confirm or roll back a commit, and report its status."""

from __future__ import annotations

from nornir.core.operations import Operation
from pydantic import Field

from nornir_operations._models import OperationModel


class CommitConfigInput(OperationModel):
    """Input of ``commit_config``.

    Arguments:
        message: A comment stored with the commit on the device
        revert_in: Seconds after which the device reverts the commit unless
            ``confirm_commit`` runs. A whole number greater than 0; strings, booleans and
            floats are rejected.
        save: Copy the running configuration to the startup configuration after the commit

    """

    message: str | None = None
    revert_in: int | None = Field(default=None, gt=0, strict=True)
    save: bool = True


class CommitConfigOutput(OperationModel):
    """Output of ``commit_config``.

    Arguments:
        pending_confirmation: ``True`` when the commit waits for confirmation
        saved: ``True`` when the running configuration was copied to startup

    """

    pending_confirmation: bool
    saved: bool


class CommitConfig(Operation[CommitConfigInput, CommitConfigOutput]):
    """Apply the loaded candidate.

    See ``docs/operations/config/commit_config.md``.
    """

    name = "commit_config"


class ConfirmCommitInput(OperationModel):
    """Input of ``confirm_commit``: no fields."""


class ConfirmCommitOutput(OperationModel):
    """Output of ``confirm_commit``.

    Arguments:
        saved: ``True`` when the running configuration was copied to startup after the
            confirmation

    """

    saved: bool


class ConfirmCommit(Operation[ConfirmCommitInput, ConfirmCommitOutput]):
    """Confirm a commit that waits for confirmation, so the device keeps it.

    See ``docs/operations/config/confirm_commit.md``.
    """

    name = "confirm_commit"


class RollbackConfigInput(OperationModel):
    """Input of ``rollback_config``: no fields."""


class RollbackConfigOutput(OperationModel):
    """Output of ``rollback_config``.

    Arguments:
        cancelled_pending_commit: ``True`` when a commit waited for confirmation and was
            cancelled, instead of a rollback of the last confirmed commit

    """

    cancelled_pending_commit: bool


class RollbackConfig(Operation[RollbackConfigInput, RollbackConfigOutput]):
    """Restore the configuration that was in place before the last commit.

    See ``docs/operations/config/rollback_config.md``.
    """

    name = "rollback_config"


class GetCommitStatusInput(OperationModel):
    """Input of ``get_commit_status``: no fields."""


class GetCommitStatusOutput(OperationModel):
    """Output of ``get_commit_status``.

    Arguments:
        pending_confirmation: ``True`` when a commit waits for confirmation
        revert_in: Seconds left before the device reverts the commit, when the device
            reports it

    """

    pending_confirmation: bool
    revert_in: int | None = Field(default=None, ge=0)


class GetCommitStatus(Operation[GetCommitStatusInput, GetCommitStatusOutput]):
    """Report whether a commit waits for confirmation.

    See ``docs/operations/config/get_commit_status.md``.
    """

    name = "get_commit_status"
