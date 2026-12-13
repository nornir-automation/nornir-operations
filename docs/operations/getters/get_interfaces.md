# `get_interfaces`

An engineer runs `get_interfaces` to read the state of every interface of each device: whether it is up, whether it is enabled, its description, speed, MTU, MAC address, and the time since its state last changed. For example, to find the interfaces that are enabled but down, or the interfaces whose MTU differs from the rest of the network.

Python classes: `nornir_operations.getters.GetInterfaces`, `GetInterfacesInput`, `GetInterfacesOutput`, `Interface`.

```python
from nornir_operations.getters import GetInterfaces, GetInterfacesInput

results = nr.run_operation(GetInterfaces, GetInterfacesInput()).result()
for host, result in results.items():
    if result[0].failed:
        print(host, "could not be read:", result[0].exception)
        continue
    for name, interface in result[0].result.interfaces.items():
        if interface.is_enabled and not interface.is_up:
            print(host, name, "is enabled but down")
```

## Input

`GetInterfacesInput` has no field.

## Output

`GetInterfacesOutput`:

| Field | Type | Meaning |
|---|---|---|
| `interfaces` | `dict[str, Interface]` | Every interface, keyed by its full name, such as `GigabitEthernet0/1`, not `Gi0/1`. |

`Interface`:

| Field | Type | Meaning |
|---|---|---|
| `is_up` | `bool` | The interface is operationally up. |
| `is_enabled` | `bool` | The interface is administratively enabled, that is, not shut down. |
| `description` | `str \| None` | The configured description. |
| `speed_mbps` | `float \| None` | The speed in Mbit/s, `>= 0`. |
| `mtu_bytes` | `int \| None` | The MTU in bytes, `> 0`. |
| `mac_address` | `str \| None` | The MAC address, in the format `FA:16:3E:57:33:61` (upper case, colon-separated). |
| `seconds_since_last_flap` | `float \| None` | Seconds since the operational state last changed, `>= 0`. |

A field is `None` when the device does not report it. An interface without a description has `description=None`.

## Errors

`get_interfaces` adds no error. A device or connection failure fails the host with the exception that the connection or the library raises.

## Requirements for an implementation

An implementation must:

- Key `interfaces` by the full interface name.
- Convert a timestamp of the last change into seconds since that change.
- Convert the speed into Mbit/s.

The output model rejects a negative speed or duration, an MTU of `0` or less, an empty description and a MAC address in another format. Building it with an unconverted NAPALM value raises `ValidationError`, and the host fails.

## Equivalent in NAPALM

NAPALM `get_interfaces()`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py):

| NAPALM | `get_interfaces` | Conversion |
|---|---|---|
| key | key | None. |
| `is_up`, `is_enabled` | same names | None. |
| `description` | `description` | `""` becomes `None`. |
| `speed` (float, Mbit/s) | `speed_mbps` | `-1` or `-1.0` becomes `None`. |
| `mtu` | `mtu_bytes` | `-1` or `0` becomes `None`. |
| `mac_address` | `mac_address` | `""` becomes `None`. |
| `last_flapped` | `seconds_since_last_flap` | `-1.0` becomes `None`. Otherwise, depends on the driver; see the table below. |

The meaning of `last_flapped` differs on each NAPALM driver, at commit `691d5a7`:

| EOS | IOS | IOS-XR | IOS-XR NETCONF | Junos | NX-OS | NX-OS SSH |
|---|---|---|---|---|---|---|
| timestamp; subtract from the current time | always `-1.0`; `None` | `LastStateTransitionTime / 1e9`; not verified whether it is a timestamp or a duration | always `-1.0`; `None` | already seconds since the change | timestamp computed by the driver; subtract from the current time | always `-1.0`; `None` |

See the [design document](../../design/getter-operations.md#2-get_interfaces).
