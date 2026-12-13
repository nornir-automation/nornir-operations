"""Operation that reads the health of the hardware."""

from __future__ import annotations

from nornir.core.operations import Operation
from pydantic import NonNegativeFloat, NonNegativeInt

from nornir_operations._models import OperationModel
from nornir_operations._types import Percent, Text


class Fan(OperationModel):
    """One fan.

    Arguments:
        is_ok: The fan works

    """

    is_ok: bool


class TemperatureSensor(OperationModel):
    """One temperature sensor. A value that the device does not report is ``None``.

    Arguments:
        temperature_celsius: The temperature the sensor reports, which can be negative
        is_alert: The temperature is above the alert threshold
        is_critical: The temperature is above the critical threshold

    """

    temperature_celsius: float | None = None
    is_alert: bool | None = None
    is_critical: bool | None = None


class PowerSupply(OperationModel):
    """One power supply. A value that the device does not report is ``None``.

    Arguments:
        is_ok: The power supply works
        output_watts: The power the system draws from it, in watts
        capacity_watts: The power it can supply, in watts

    """

    is_ok: bool
    output_watts: NonNegativeFloat | None = None
    capacity_watts: NonNegativeFloat | None = None


class Cpu(OperationModel):
    """One CPU.

    Arguments:
        usage_percent: The CPU usage, from 0 to 100

    """

    usage_percent: Percent | None = None


class Memory(OperationModel):
    """The memory of the device, in bytes.

    Arguments:
        total_ram_bytes: The RAM installed
        used_ram_bytes: The RAM in use

    """

    total_ram_bytes: NonNegativeInt | None = None
    used_ram_bytes: NonNegativeInt | None = None


class GetEnvironmentInput(OperationModel):
    """Input of ``get_environment``. It has no field."""


class GetEnvironmentOutput(OperationModel):
    """Output of ``get_environment``.

    Each section is ``None`` when it was not read, and ``{}`` when it was read and the device has none.

    Arguments:
        fans: The fans, keyed by location
        temperature_sensors: The temperature sensors, keyed by location
        power_supplies: The power supplies, keyed by name
        cpus: The CPUs, keyed by ID or name, as text
        memory: The memory of the device

    """

    fans: dict[Text, Fan] | None = None
    temperature_sensors: dict[Text, TemperatureSensor] | None = None
    power_supplies: dict[Text, PowerSupply] | None = None
    cpus: dict[Text, Cpu] | None = None
    memory: Memory | None = None


class GetEnvironment(Operation[GetEnvironmentInput, GetEnvironmentOutput]):
    """Read the fans, temperature sensors, power supplies, CPU usage and memory usage of the device.

    See ``docs/operations/getters/get_environment.md``.
    """

    name = "get_environment"
