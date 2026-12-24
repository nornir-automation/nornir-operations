"""Operation that reads the identity of the device."""

from __future__ import annotations

from nornir.core.operations import Operation
from pydantic import NonNegativeFloat

from nornir_operations._models import OperationModel
from nornir_operations._types import Text


class GetFactsInput(OperationModel):
    """Input of ``get_facts``. It has no field."""


class GetFactsOutput(OperationModel):
    """Output of ``get_facts``. A fact that the device does not report is ``None``.

    Arguments:
        hostname: The hostname configured on the device
        fqdn: The fully qualified domain name of the device
        vendor: The manufacturer, such as ``Arista`` or ``Cisco``
        model: The hardware model, such as ``vEOS`` or ``MX480``
        serial_number: The serial number of the chassis
        os_version: The version of the operating system
        uptime_seconds: Seconds since the device started

    """

    hostname: Text | None = None
    fqdn: Text | None = None
    vendor: Text | None = None
    model: Text | None = None
    serial_number: Text | None = None
    os_version: Text | None = None
    uptime_seconds: NonNegativeFloat | None = None


class GetFacts(Operation[GetFactsInput, GetFactsOutput]):
    """Read the name, vendor, model, serial number, software version and uptime of the device.

    See ``docs/operations/getters/get_facts.md``.
    """

    name = "get_facts"
