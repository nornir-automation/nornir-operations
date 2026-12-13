# `get_environment`

An engineer runs `get_environment` to read the health of the hardware of each device: its fans, temperature sensors, power supplies, CPU usage and memory usage. For example, to find the devices with a failed fan or power supply, or the devices whose memory usage is above a threshold.

Python classes: `nornir_operations.getters.GetEnvironment`, `GetEnvironmentInput`, `GetEnvironmentOutput`, `Fan`, `TemperatureSensor`, `PowerSupply`, `Cpu`, `Memory`.

```python
from nornir_operations.getters import GetEnvironment, GetEnvironmentInput

results = nr.run_operation(GetEnvironment, GetEnvironmentInput()).result()
for host, result in results.items():
    if result[0].failed:
        print(host, "could not be read:", result[0].exception)
        continue
    power_supplies = result[0].result.power_supplies
    if power_supplies is None:
        print(host, "power supplies were not read")
        continue
    for name, power_supply in power_supplies.items():
        if not power_supply.is_ok:
            print(host, name, "has failed")
```

## Input

`GetEnvironmentInput` has no field.

## Output

`GetEnvironmentOutput`:

| Field | Type | Meaning |
|---|---|---|
| `fans` | `dict[str, Fan] \| None` | The fans, keyed by location. |
| `temperature_sensors` | `dict[str, TemperatureSensor] \| None` | The temperature sensors, keyed by location. |
| `power_supplies` | `dict[str, PowerSupply] \| None` | The power supplies, keyed by their name. |
| `cpus` | `dict[str, Cpu] \| None` | The CPUs, keyed by their ID or name, as text. |
| `memory` | `Memory \| None` | The memory of the device. |

Each section is `None` when it was not read, because the platform or the library cannot report it, and `{}` when it was read and the device has none, such as a virtual device without fans. A section that is `None` does not fail the host.

| Model | Field | Type | Meaning |
|---|---|---|---|
| `Fan` | `is_ok` | `bool` | The fan works. |
| `TemperatureSensor` | `temperature_celsius` | `float \| None` | The temperature the sensor reports. It can be negative. |
| `TemperatureSensor` | `is_alert` | `bool \| None` | The temperature is above the alert threshold. |
| `TemperatureSensor` | `is_critical` | `bool \| None` | The temperature is above the critical threshold. |
| `PowerSupply` | `is_ok` | `bool` | The power supply works. |
| `PowerSupply` | `output_watts` | `float \| None` | The power the system draws from it, in watts, `>= 0`. |
| `PowerSupply` | `capacity_watts` | `float \| None` | The power it can supply, in watts, `>= 0`. |
| `Cpu` | `usage_percent` | `float \| None` | The CPU usage, from `0` to `100`. |
| `Memory` | `total_ram_bytes` | `int \| None` | The RAM installed, in bytes, `>= 0`. |
| `Memory` | `used_ram_bytes` | `int \| None` | The RAM in use, in bytes, `>= 0`. |

## Errors

`get_environment` adds no error. A section that cannot be read is `None`, not an error. A device or connection failure fails the host with the exception that the connection or the library raises.

## Requirements for an implementation

An implementation must:

- Convert memory values into bytes. NAPALM drivers use different units; see the table below.
- Return `None` for a section the platform or the library cannot read, and `{}` only when it read the section and found nothing, or when it cannot tell the two cases apart.

## Equivalent in NAPALM

NAPALM `get_environment()`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py):

| NAPALM | `get_environment` | Conversion |
|---|---|---|
| `fans[*].status` | `fans[*].is_ok` | None. |
| `temperature[*]` | `temperature_sensors[*]` | `temperature` becomes `temperature_celsius`; `-1.0` becomes `None`. |
| `power[*].status`, `output`, `capacity` | `power_supplies[*].is_ok`, `output_watts`, `capacity_watts` | `-1.0` becomes `None`. |
| `cpu[<int>]["%usage"]` | `cpus["<int>"].usage_percent` | The key becomes text. |
| `memory.available_ram` | `memory.total_ram_bytes` | Converted into bytes. NAPALM describes `available_ram` as the "Total amount of RAM installed in the device", not the free RAM. |
| `memory.used_ram` | `memory.used_ram_bytes` | Converted into bytes. |

NAPALM returns `{}` both for a section that is empty and for a section that the driver did not read, so a NAPALM-based implementation returns `{}`.

The unit of the NAPALM memory values differs on each driver, at commit `691d5a7`:

| EOS | IOS | IOS-XR | IOS-XR NETCONF | Junos | NX-OS | NX-OS SSH |
|---|---|---|---|---|---|---|
| KiB; multiply by 1024 | bytes, from `show memory statistics` | not verified | not verified | MB from `memory-dram-size`; the used value is computed by the driver from a percentage | the driver multiplies by 1000; not verified | KiB; multiply by 1024 |

See the [design document](../../design/getter-operations.md#4-get_environment).
