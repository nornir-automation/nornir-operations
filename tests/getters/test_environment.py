import pytest
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.getters import (
    Cpu,
    Fan,
    GetEnvironment,
    GetEnvironmentInput,
    GetEnvironmentOutput,
    Memory,
    PowerSupply,
    TemperatureSensor,
)


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("get_environment") is GetEnvironment


def test_every_section_defaults_to_not_read():
    assert all(value is None for value in GetEnvironmentOutput().model_dump().values())


def test_empty_section_is_kept_apart_from_not_read():
    output = GetEnvironmentOutput(fans={}, power_supplies=None)
    assert output.fans == {}
    assert output.power_supplies is None


def test_cpu_keys_are_text():
    output = GetEnvironmentOutput(cpus={"0": Cpu(usage_percent=4.0), "re0": Cpu(usage_percent=7.5)})
    assert output.cpus is not None
    assert output.cpus["re0"].usage_percent == 7.5


@pytest.mark.parametrize(
    ("model", "kwargs"),
    [
        (PowerSupply, {"is_ok": True, "output_watts": -1.0}),
        (PowerSupply, {"is_ok": True, "capacity_watts": -1.0}),
        (Cpu, {"usage_percent": 101.0}),
        (Memory, {"total_ram_bytes": -1}),
        (Memory, {"used_ram_bytes": -1}),
    ],
)
def test_napalm_placeholders_are_rejected(model, kwargs):
    with pytest.raises(ValidationError):
        model(**kwargs)


def test_negative_temperature_is_accepted():
    assert TemperatureSensor(temperature_celsius=-5.0).temperature_celsius == -5.0


def test_blank_sensor_name_is_rejected():
    with pytest.raises(ValidationError):
        GetEnvironmentOutput(temperature_sensors={"": TemperatureSensor()})


def test_get_environment_runs_through_nornir(run_fake):
    def task(task, params):
        return GetEnvironmentOutput(
            fans={"Fan1": Fan(is_ok=True)},
            memory=Memory(total_ram_bytes=8_000_000_000, used_ram_bytes=2_000_000_000),
        )

    result = run_fake(GetEnvironment, GetEnvironmentInput(), task)
    assert result.failed is False
    assert result.result.memory.used_ram_bytes == 2_000_000_000
