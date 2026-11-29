"""Operations that load, compare and discard a candidate configuration."""

from __future__ import annotations

from nornir.core.operations import Operation
from pydantic import field_validator

from nornir_operations._models import OperationModel


class LoadConfigInput(OperationModel):
    """Input of ``load_config``.

    Arguments:
        config: The configuration text, already rendered. An empty or blank text is
            rejected, because with ``replace`` it would erase the device configuration.
        replace: ``False`` merges the candidate, ``True`` replaces the whole configuration

    """

    config: str
    replace: bool = False

    @field_validator("config")
    @classmethod
    def _config_is_not_empty(cls, value: str) -> str:
        if not value.strip():
            msg = "config is empty"
            raise ValueError(msg)
        return value


class LoadConfigOutput(OperationModel):
    """Output of ``load_config``.

    Arguments:
        replace: The mode of the loaded candidate

    """

    replace: bool


class LoadConfig(Operation[LoadConfigInput, LoadConfigOutput]):
    """Load a candidate configuration on the device without applying it.

    See ``docs/operations/config/load_config.md``.
    """

    name = "load_config"


class DiffConfigInput(OperationModel):
    """Input of ``diff_config``: no fields."""


class DiffConfigOutput(OperationModel):
    """Output of ``diff_config``.

    Arguments:
        device_diff: The diff as the device or the library reports it; empty without change
        unified_diff: A diff in the format of ``difflib.unified_diff``, when it can be
            computed correctly for the loaded mode
        additions: Lines the change adds, when they can be computed correctly
        subtractions: Lines the change removes, when they can be computed correctly
        changed: ``True`` when the change modifies the running configuration

    """

    device_diff: str
    unified_diff: str | None = None
    additions: list[str] | None = None
    subtractions: list[str] | None = None
    changed: bool


class DiffConfig(Operation[DiffConfigInput, DiffConfigOutput]):
    """Compare the loaded candidate with the running configuration.

    See ``docs/operations/config/diff_config.md``.
    """

    name = "diff_config"


class DiscardConfigInput(OperationModel):
    """Input of ``discard_config``: no fields."""


class DiscardConfigOutput(OperationModel):
    """Output of ``discard_config``.

    Arguments:
        discarded: ``False`` when no candidate was loaded

    """

    discarded: bool


class DiscardConfig(Operation[DiscardConfigInput, DiscardConfigOutput]):
    """Remove the loaded candidate without applying it.

    See ``docs/operations/config/discard_config.md``.
    """

    name = "discard_config"
