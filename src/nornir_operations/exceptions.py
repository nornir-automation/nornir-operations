"""Errors raised by the implementations of the Operations of the catalog.

Every error is a subclass of :class:`nornir.core.exceptions.OperationError`, through
:class:`NornirOperationsError`. Each one takes the name of the Operation and its attributes
as keyword arguments, and builds its message from them.
"""

from __future__ import annotations

import functools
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

    def _remember(self, **kwargs: str | None) -> None:
        """Store the arguments of the constructor, so that a copy can be built again."""
        self._kwargs = kwargs

    def __reduce__(self) -> tuple[Any, tuple[()], dict[str, Any]]:
        # The constructors take keyword arguments only, which the default reduction of an
        # exception cannot pass: rebuild from the stored arguments, then restore the state.
        return functools.partial(type(self), **self._kwargs), (), self.__dict__


class UnsupportedInput(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """The implementation cannot do what an input field asks.

    Arguments:
        operation: Name of the Operation
        field: Name of the input field
        reason: Why the implementation cannot honor it

    """

    def __init__(self, *, operation: str, field: str, reason: str) -> None:
        self._remember(operation=operation, field=field, reason=reason)
        self.field = field
        self.reason = reason
        super().__init__(operation=operation, message=f"cannot honor input {field!r}: {reason}")


class NoCandidateLoaded(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """No candidate configuration is loaded on the connection."""

    def __init__(self, *, operation: str) -> None:
        self._remember(operation=operation)
        super().__init__(operation=operation, message="no candidate configuration is loaded")


class CandidateAlreadyLoaded(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """A candidate configuration is already loaded on the connection."""

    def __init__(self, *, operation: str) -> None:
        self._remember(operation=operation)
        super().__init__(
            operation=operation, message="a candidate configuration is already loaded; run discard_config first"
        )


class NoPendingCommit(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """No commit waits for confirmation."""

    def __init__(self, *, operation: str) -> None:
        self._remember(operation=operation)
        super().__init__(operation=operation, message="no commit waits for confirmation")


class PendingCommitExists(NornirOperationsError):  # noqa: N818 - the name is part of the contract
    """A commit already waits for confirmation."""

    def __init__(self, *, operation: str) -> None:
        self._remember(operation=operation)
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
        self._remember(operation=operation, device_output=device_output)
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
