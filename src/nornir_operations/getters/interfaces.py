"""Operation that reads the state of every interface."""

from __future__ import annotations

from nornir.core.operations import Operation
from pydantic import NonNegativeFloat, PositiveInt

from nornir_operations._models import OperationModel
from nornir_operations._types import MacAddress, Text


class Interface(OperationModel):
    """State of one interface. A value that the device does not report is ``None``.

    Arguments:
        is_up: The interface is operationally up
        is_enabled: The interface is administratively enabled, that is, not shut down
        description: The configured description
        speed_mbps: The speed in Mbit/s
        mtu_bytes: The MTU in bytes
        mac_address: The MAC address, such as ``FA:16:3E:57:33:61``
        seconds_since_last_flap: Seconds since the operational state last changed

    """

    is_up: bool
    is_enabled: bool
    description: Text | None = None
    speed_mbps: NonNegativeFloat | None = None
    mtu_bytes: PositiveInt | None = None
    mac_address: MacAddress | None = None
    seconds_since_last_flap: NonNegativeFloat | None = None


class GetInterfacesInput(OperationModel):
    """Input of ``get_interfaces``. It has no field."""


class GetInterfacesOutput(OperationModel):
    """Output of ``get_interfaces``.

    Arguments:
        interfaces: Every interface, keyed by its full name, such as ``GigabitEthernet0/1``

    """

    interfaces: dict[Text, Interface]


class GetInterfaces(Operation[GetInterfacesInput, GetInterfacesOutput]):
    """Read the state, description, speed, MTU and MAC address of every interface.

    See ``docs/operations/getters/get_interfaces.md``.
    """

    name = "get_interfaces"
