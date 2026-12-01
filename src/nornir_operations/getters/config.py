"""Operation that reads one configuration from the device."""

from __future__ import annotations

from typing import Literal

from nornir.core.operations import Operation

from nornir_operations._models import OperationModel

ConfigSource = Literal["running", "startup", "candidate"]
"""The configurations ``get_config`` can read."""


class GetConfigInput(OperationModel):
    """Input of ``get_config``.

    Arguments:
        source: The configuration to read
        sanitized: Remove passwords and secrets
        clean: Remove headers and timestamps that change on every read, so that two reads
            can be compared

    """

    source: ConfigSource = "running"
    sanitized: bool = False
    clean: bool = False


class GetConfigOutput(OperationModel):
    """Output of ``get_config``.

    Arguments:
        source: The configuration that was read
        config: The configuration text

    """

    source: ConfigSource
    config: str


class GetConfig(Operation[GetConfigInput, GetConfigOutput]):
    """Read one configuration from the device.

    See ``docs/operations/getters/get_config.md``.
    """

    name = "get_config"
