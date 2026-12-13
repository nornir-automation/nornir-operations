"""Errors raised by the implementations of the Operations of the catalog.

Every error is a subclass of :class:`nornir.core.exceptions.OperationError`, through
:class:`NornirOperationsError`. Each one takes the name of the Operation and its attributes
as keyword arguments, and builds its message from them.
"""

from __future__ import annotations

from typing import Any

from nornir.core.exceptions import OperationError


class NornirOperationsError(OperationError):
    """Base class of the errors of the catalog.

    Arguments:
        operation: Name of the Operation that raises the error
        message: Text of the error, without the name of the Operation

    """

    def __init__(self, *, operation: str, message: str) -> None:
        super().__init__(operation, f"{operation}: {message}")

    def __reduce__(self) -> tuple[Any, tuple[Any, ...]]:
        # The constructors take keyword arguments only, which the default reduction of an
        # exception cannot pass. Rebuild without calling the constructor, so that a subclass
        # with its own arguments can also be copied and pickled.
        return _rebuild, (type(self), self.args, self.__dict__)


def _rebuild(cls: type[NornirOperationsError], args: tuple[Any, ...], state: dict[str, Any]) -> NornirOperationsError:
    """Build an error of class ``cls`` with ``args`` and ``state``, without its constructor.

    Returns:
        The rebuilt error.

    """
    error = cls.__new__(cls)
    error.args = args
    error.__dict__.update(state)
    return error


class UnsupportedInput(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """The implementation cannot do what an input field asks.

    Arguments:
        operation: Name of the Operation
        field: Name of the input field
        reason: Why the implementation cannot honor it

    """

    def __init__(self, *, operation: str, field: str, reason: str) -> None:
        self.field = field
        self.reason = reason
        super().__init__(operation=operation, message=f"cannot honor input {field!r}: {reason}")


class NoCandidateLoaded(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """No candidate configuration is loaded on the connection."""

    def __init__(self, *, operation: str) -> None:
        super().__init__(operation=operation, message="no candidate configuration is loaded")


class CandidateAlreadyLoaded(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """A candidate configuration is already loaded on the connection."""

    def __init__(self, *, operation: str) -> None:
        super().__init__(
            operation=operation, message="a candidate configuration is already loaded; run discard_config first"
        )


class NoPendingCommit(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """No commit waits for confirmation."""

    def __init__(self, *, operation: str) -> None:
        super().__init__(operation=operation, message="no commit waits for confirmation")


class PendingCommitExists(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """A commit already waits for confirmation."""

    def __init__(self, *, operation: str) -> None:
        super().__init__(
            operation=operation,
            message="a commit already waits for confirmation; run confirm_commit or rollback_config first",
        )


class DeviceRejectedError(NornirOperationsError):
    """The device rejected the action.

    Arguments:
        operation: Name of the Operation
        device_output: What the device returned, when it is known

    """

    action: str = "the action"

    def __init__(self, *, operation: str, device_output: str | None = None) -> None:
        self.device_output = device_output
        message = f"the device rejected {self.action}"
        if device_output is not None:
            message += f"\n{device_output}"
        super().__init__(operation=operation, message=message)


class LoadConfigError(DeviceRejectedError):
    """The device rejected the configuration while it was loaded."""

    action = "the configuration"


class CommitConfigError(DeviceRejectedError):
    """The device rejected the commit."""

    action = "the commit"


class RollbackConfigError(DeviceRejectedError):
    """The device rejected the rollback, or there is nothing to restore."""

    action = "the rollback"


class DiagnosticCommandError(DeviceRejectedError):
    """The device cannot run the ``ping`` or ``traceroute`` command.

    For example, the VRF does not exist, or the source address is not on the device. A command
    that runs and gets no reply is not an error.
    """

    action = "the command"
