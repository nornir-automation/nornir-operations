# `get_facts`

An engineer runs `get_facts` to read the identity of each device: its hostname, vendor, model, serial number, software version and uptime. For example, to build an inventory report, or to find the devices that run an old software version before an upgrade.

Python classes: `nornir_operations.getters.GetFacts`, `GetFactsInput`, `GetFactsOutput`.

```python
from nornir_operations.getters import GetFacts, GetFactsInput

results = nr.run_operation(GetFacts, GetFactsInput()).result()
for host, result in results.items():
    if result[0].failed:
        print(host, "could not be read:", result[0].exception)
        continue
    print(host, result[0].result.os_version)
```

## Input

`GetFactsInput` has no field.

## Output

| Field | Type | Meaning |
|---|---|---|
| `hostname` | `str \| None` | The hostname configured on the device. |
| `fqdn` | `str \| None` | The fully qualified domain name of the device. |
| `vendor` | `str \| None` | The manufacturer, such as `Arista` or `Cisco`. |
| `model` | `str \| None` | The hardware model, such as `vEOS` or `MX480`. |
| `serial_number` | `str \| None` | The serial number of the chassis. |
| `os_version` | `str \| None` | The version of the operating system. |
| `uptime_seconds` | `float \| None` | Seconds since the device started, `>= 0`. |

A field is `None` when the device does not report it. The output never contains an empty or blank string, or a negative uptime.

## Errors

`get_facts` adds no error. A device or connection failure fails the host with the exception that the connection or the library raises.

## Requirements for an implementation

An implementation must:

- Return `None` for each field the device does not report.


See the [design document](../../design/getter-operations.md#1-get_facts).
