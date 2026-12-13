"""Operation that reads the LLDP neighbors of each local interface."""

from __future__ import annotations

from typing import Annotated, Literal

from nornir.core.operations import Operation
from pydantic import Field

from nornir_operations._models import OperationModel
from nornir_operations._types import Text

LldpCapability = Literal[
    "other", "repeater", "bridge", "wlan-access-point", "router", "telephone", "docsis-cable-device", "station"
]
"""The capabilities an LLDP neighbor can advertise, as listed by NAPALM ``get_lldp_neighbors_detail``."""


class LldpNeighbor(OperationModel):
    """One LLDP neighbor of a local interface. A value that is not read is ``None``.

    Arguments:
        parent_interface: The aggregate interface the local interface belongs to, such as ``Port-Channel1``
        remote_system_name: The system name the neighbor advertises
        remote_system_description: The system description the neighbor advertises
        remote_chassis_id: The chassis ID the neighbor advertises
        remote_port: The port ID the neighbor advertises
        remote_port_description: The port description the neighbor advertises
        remote_system_capabilities: The capabilities the neighbor supports; ``[]`` when it advertises none
        remote_system_enabled_capabilities: The capabilities the neighbor has enabled; ``[]`` when none

    """

    parent_interface: Text | None = None
    remote_system_name: Text | None = None
    remote_system_description: Text | None = None
    remote_chassis_id: Text | None = None
    remote_port: Text | None = None
    remote_port_description: Text | None = None
    remote_system_capabilities: list[LldpCapability] | None = None
    remote_system_enabled_capabilities: list[LldpCapability] | None = None


class GetLldpNeighborsInput(OperationModel):
    """Input of ``get_lldp_neighbors``.

    Arguments:
        interface: Read only the neighbors of this local interface; ``None`` reads every interface

    """

    interface: Text | None = None


class GetLldpNeighborsOutput(OperationModel):
    """Output of ``get_lldp_neighbors``.

    Arguments:
        neighbors: The neighbors, keyed by local interface. An interface without a neighbor is not a key

    """

    neighbors: dict[Text, Annotated[list[LldpNeighbor], Field(min_length=1)]]


class GetLldpNeighbors(Operation[GetLldpNeighborsInput, GetLldpNeighborsOutput]):
    """Read the LLDP neighbors of each local interface, with their name, port, chassis ID and capabilities.

    See ``docs/operations/getters/get_lldp_neighbors.md``.
    """

    name = "get_lldp_neighbors"
