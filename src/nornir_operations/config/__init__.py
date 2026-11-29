"""Operations that change the configuration of network devices, such as load, diff, commit or rollback."""

from nornir_operations.config.candidate import (
    DiffConfig,
    DiffConfigInput,
    DiffConfigOutput,
    DiscardConfig,
    DiscardConfigInput,
    DiscardConfigOutput,
    LoadConfig,
    LoadConfigInput,
    LoadConfigOutput,
)

__all__ = [
    "DiffConfig",
    "DiffConfigInput",
    "DiffConfigOutput",
    "DiscardConfig",
    "DiscardConfigInput",
    "DiscardConfigOutput",
    "LoadConfig",
    "LoadConfigInput",
    "LoadConfigOutput",
]
