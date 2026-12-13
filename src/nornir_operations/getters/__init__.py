"""Operations that read data from network devices, such as facts, interfaces or the configuration."""

from nornir_operations.getters.config import ConfigSource, GetConfig, GetConfigInput, GetConfigOutput
from nornir_operations.getters.facts import GetFacts, GetFactsInput, GetFactsOutput
from nornir_operations.getters.interfaces import GetInterfaces, GetInterfacesInput, GetInterfacesOutput, Interface

__all__ = [
    "ConfigSource",
    "GetConfig",
    "GetConfigInput",
    "GetConfigOutput",
    "GetFacts",
    "GetFactsInput",
    "GetFactsOutput",
    "GetInterfaces",
    "GetInterfacesInput",
    "GetInterfacesOutput",
    "Interface",
]
