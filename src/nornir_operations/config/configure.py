"""Operation that runs a full change in one call: load, diff, then commit or discard."""

from __future__ import annotations

from nornir.core.operations import Operation

from nornir_operations._models import OperationModel
from nornir_operations.config.candidate import DiffConfigOutput, LoadConfigInput
from nornir_operations.config.commit import CommitConfigInput


class ConfigureInput(LoadConfigInput, CommitConfigInput):
    """Input of ``configure``: the fields of ``LoadConfigInput`` and ``CommitConfigInput``.

    The fields are ``config``, ``replace``, ``message``, ``revert_in`` and ``save``, with the
    same defaults and the same validation.
    """


class ConfigureOutput(OperationModel):
    """Output of ``configure``.

    Arguments:
        diff: The diff of the candidate
        committed: ``True`` when the candidate was committed
        pending_confirmation: ``True`` when the commit waits for confirmation
        saved: ``True`` when the running configuration was copied to startup

    """

    diff: DiffConfigOutput
    committed: bool
    pending_confirmation: bool
    saved: bool


class Configure(Operation[ConfigureInput, ConfigureOutput]):
    """Load a candidate, compare it, then commit it, or discard it on a dry run or without change.

    See ``docs/operations/config/configure.md``.
    """

    name = "configure"
