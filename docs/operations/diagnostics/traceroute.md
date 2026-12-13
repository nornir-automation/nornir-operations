# `traceroute`

An engineer runs `traceroute` to trace the path from each device to a destination: each router on the path, and the round-trip time of each probe sent to it. For example, to check which path the traffic from a site takes after a link fails.

Python classes: `nornir_operations.diagnostics.Traceroute`, `TracerouteInput`, `TracerouteOutput`, `TracerouteHop`, `TracerouteProbe`.

```python
from nornir_operations.diagnostics import Traceroute, TracerouteInput

results = nr.run_operation(Traceroute, TracerouteInput(destination="8.8.8.8")).result()
for host, result in results.items():
    for number, hop in sorted(result[0].result.hops.items()):
        addresses = {probe.ip_address for probe in hop.probes.values() if probe.ip_address}
        print(host, number, ", ".join(sorted(addresses)) or "no reply")
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `destination` | `str` | required | The address or hostname to trace the path to. It cannot be empty. |
| `source` | `str \| None` | `None` | The source address of the probes. `None` lets the device choose. |
| `vrf` | `str \| None` | `None` | Send the probes in this VRF. `None` and `"global"` both use the global VRF. |
| `ttl` | `int` | `255` | The maximum number of hops, from `1` to `255`. |
| `timeout` | `int` | `2` | Seconds to wait for each reply, `> 0`. |

The defaults of `ttl` and `timeout` are the NAPALM defaults. The numbers must be whole numbers: `True` and `"2"` are rejected. An empty or blank `destination`, `source` or `vrf` is rejected before any host runs.

## Output

`TracerouteOutput`:

| Field | Type | Meaning |
|---|---|---|
| `destination` | `str` | The destination, as given in the input. |
| `hops` | `dict[int, TracerouteHop]` | The hops, keyed by hop number, from `1`. |

`TracerouteHop`:

| Field | Type | Meaning |
|---|---|---|
| `probes` | `dict[int, TracerouteProbe]` | The probes sent to this hop, keyed by probe number, from `1`. |

`TracerouteProbe`:

| Field | Type | Meaning |
|---|---|---|
| `ip_address` | `str \| None` | The address that replied. `None` when the probe was lost. |
| `host_name` | `str \| None` | The name of the address that replied, when the device resolves it. |
| `rtt_ms` | `float \| None` | The round-trip time of the probe, in milliseconds. `None` when the probe was lost. |

The output does not say whether the destination was reached. NAPALM does not report it, and the destination can be a hostname, so comparing it with the last hop is not reliable.

## Errors

- `DiagnosticCommandError`: the device cannot run the command, for example because the VRF does not exist or the source address is not on the device. `device_output` holds the text of the device. It is a subclass of `DeviceRejectedError`.
- `UnsupportedInput`: the platform cannot honor an input value, such as a `vrf` or a `ttl`, including a default value.

A traceroute where probes are lost is not an error. Each lost probe has `None` values.

## Requirements for an implementation

An implementation must:

- Raise `DiagnosticCommandError` when the device cannot run the command, with the text of the device in `device_output`.
- Return a normal output when probes are lost, with `None` in `ip_address`, `host_name` and `rtt_ms` of each lost probe.
- Raise `UnsupportedInput` for an input value that the platform cannot honor, including a default value.
- Treat `vrf="global"` as `vrf=None`.

The output model rejects a hop or probe number lower than `1`, an empty or blank address or name, and a negative round-trip time. It accepts the text `"*"`, so an implementation must convert the NAPALM marker for a lost probe to `None` itself.

## Equivalent in NAPALM

NAPALM `traceroute(destination, source, ttl, timeout, vrf)`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py), with its defaults in [`napalm/base/constants.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/constants.py):

| NAPALM | `traceroute` | Conversion |
|---|---|---|
| `success[<hop>].probes[<probe>]` | `hops[<hop>].probes[<probe>]` | None. |
| `ip_address`, `host_name` | same names | `"*"` (the NAPALM constants `TRACEROUTE_NULL_IP_ADDRESS` and `TRACEROUTE_NULL_HOST_NAME`) or `""` becomes `None`. |
| `rtt` | `rtt_ms` | `0.0` on a lost probe becomes `None`. |
| `error` | `DiagnosticCommandError(device_output=...)` | Except an error that means that no reply came back, which becomes a normal output. The IOS-XR NETCONF driver returns `"Timed out while waiting for reply"`, and the IOS-XR driver returns `"Device returned empty results."`. It is not verified whether these mean that no probe got a reply or that the command failed. |

NAPALM `traceroute` is implemented by the EOS, IOS, IOS-XR, IOS-XR NETCONF, Junos, NX-OS and NX-OS SSH drivers.

See the [design document](../../design/diagnostics-operations.md#2-traceroute).
