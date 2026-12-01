"""Operations that read data from network devices, such as facts, interfaces or the configuration."""

from nornir_operations.getters.config import ConfigSource, GetConfig, GetConfigInput, GetConfigOutput

__all__ = ["ConfigSource", "GetConfig", "GetConfigInput", "GetConfigOutput"]
