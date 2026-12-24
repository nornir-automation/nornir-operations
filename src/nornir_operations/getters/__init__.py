"""Operations that read data from network devices, such as facts, interfaces or the configuration."""

from nornir_operations.getters.bgp import (
    AddressFamily,
    BgpAddressFamily,
    BgpPeer,
    BgpVrf,
    GetBgpNeighbors,
    GetBgpNeighborsInput,
    GetBgpNeighborsOutput,
)
from nornir_operations.getters.config import ConfigSource, GetConfig, GetConfigInput, GetConfigOutput
from nornir_operations.getters.environment import (
    Cpu,
    Fan,
    GetEnvironment,
    GetEnvironmentInput,
    GetEnvironmentOutput,
    Memory,
    PowerSupply,
    TemperatureSensor,
)
from nornir_operations.getters.facts import GetFacts, GetFactsInput, GetFactsOutput
from nornir_operations.getters.interfaces import GetInterfaces, GetInterfacesInput, GetInterfacesOutput, Interface
from nornir_operations.getters.lldp import (
    GetLldpNeighbors,
    GetLldpNeighborsInput,
    GetLldpNeighborsOutput,
    LldpCapability,
    LldpNeighbor,
)

__all__ = [
    "AddressFamily",
    "BgpAddressFamily",
    "BgpPeer",
    "BgpVrf",
    "ConfigSource",
    "Cpu",
    "Fan",
    "GetBgpNeighbors",
    "GetBgpNeighborsInput",
    "GetBgpNeighborsOutput",
    "GetConfig",
    "GetConfigInput",
    "GetConfigOutput",
    "GetEnvironment",
    "GetEnvironmentInput",
    "GetEnvironmentOutput",
    "GetFacts",
    "GetFactsInput",
    "GetFactsOutput",
    "GetInterfaces",
    "GetInterfacesInput",
    "GetInterfacesOutput",
    "GetLldpNeighbors",
    "GetLldpNeighborsInput",
    "GetLldpNeighborsOutput",
    "Interface",
    "LldpCapability",
    "LldpNeighbor",
    "Memory",
    "PowerSupply",
    "TemperatureSensor",
]
