# `ping`

An engineer runs `ping` to send ICMP echo requests from each device to a destination, and to read how many probes got a reply and how long each took. For example, to check that a server can be reached from every site in a VRF after a routing change.

Python classes: `nornir_operations.diagnostics.Ping`, `PingInput`, `PingOutput`, `PingReply`.

```python
from nornir_operations.diagnostics import Ping, PingInput

results = nr.run_operation(Ping, PingInput(destination="10.0.0.1", vrf="RED")).result()
for host, result in results.items():
    if result[0].failed:
        print(host, "could not run the ping:", result[0].exception)
        continue
    output = result[0].result
    print(host, f"{output.probes_received}/{output.probes_sent} replies")
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `destination` | `str` | required | The address or hostname to send the probes to. It cannot be empty. |
| `source` | `str \| None` | `None` | The source address of the probes. `None` lets the device choose. |
| `source_interface` | `str \| None` | `None` | Use an address of this interface as the source address. It cannot be set together with `source`. |
| `vrf` | `str \| None` | `None` | Send the probes in this VRF. `None` and `"global"` both use the global VRF. |
| `count` | `int` | `5` | The number of probes to send, `> 0`. |
| `size` | `int` | `100` | The size of each probe, in bytes, `> 0`. |
| `ttl` | `int` | `255` | The TTL of each probe, from `1` to `255`. |
| `timeout` | `int` | `2` | Seconds to wait for each reply, `> 0`. |

The defaults of `count`, `size`, `ttl` and `timeout` are the NAPALM defaults. The numbers must be whole numbers: `True` and `"5"` are rejected. An empty or blank `destination`, `source`, `source_interface` or `vrf` is rejected before any host runs.

## Output

`PingOutput`:

| Field | Type | Meaning |
|---|---|---|
| `destination` | `str` | The destination the probes were sent to, as given in the input. |
| `probes_sent` | `int` | The number of probes sent, `> 0`. |
| `probes_received` | `int` | The number of probes that got a reply, from `0` to `probes_sent`. |
| `rtt_min_ms` | `float \| None` | The shortest round-trip time, in milliseconds. `None` when no probe got a reply. |
| `rtt_max_ms` | `float \| None` | The longest round-trip time, in milliseconds. `None` when no probe got a reply. |
| `rtt_avg_ms` | `float \| None` | The average round-trip time, in milliseconds. `None` when no probe got a reply. |
| `rtt_stddev_ms` | `float \| None` | The standard deviation of the round-trip time, in milliseconds. `None` when no probe got a reply, or when the device does not report it. |
| `replies` | `list[PingReply]` | One entry for each reply, in the order received. Empty when no probe got a reply. |

`PingReply`:

| Field | Type | Meaning |
|---|---|---|
| `ip_address` | `str \| None` | The address the reply came from. |
| `rtt_ms` | `float \| None` | The round-trip time of this probe, in milliseconds. |

To compute the packet loss, use `1 - probes_received / probes_sent`.

## Errors

- `DiagnosticCommandError`: the device cannot run the command, for example because the VRF does not exist, the source address is not on the device, or the destination is a hostname that does not resolve. `device_output` holds the text of the device. It is a subclass of `DeviceRejectedError`.
- `UnsupportedInput`: the platform cannot honor an input value, such as a `vrf` or a `size`. This applies to default values too: a platform that cannot set the TTL of its probes raises `UnsupportedInput` with `field="ttl"`, even when the caller kept the default `255`.

A ping where no probe gets a reply is not an error. The host succeeds with `probes_received=0`.

## Requirements for an implementation

An implementation must:

- Raise `DiagnosticCommandError` when the device cannot run the command, with the text of the device in `device_output`.
- Return a normal output, with `probes_received=0` and the round-trip time fields `None`, when no probe gets a reply.
- Raise `UnsupportedInput` for an input value that the platform cannot honor, including a default value.
- Treat `vrf="global"` as `vrf=None`.

The output model rejects a `probes_received` greater than `probes_sent`, a round-trip time that is set when `probes_received` is `0`, and more `replies` than `probes_received`.

## Equivalent in NAPALM

NAPALM `ping(destination, source, ttl, timeout, size, count, vrf, source_interface)`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py), with its defaults in [`napalm/base/constants.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/constants.py). NAPALM uses `""` for `source`, `source_interface` and `vrf` when they are not set.

| NAPALM | `ping` | Conversion |
|---|---|---|
| `success.probes_sent` | `probes_sent` | None. |
| `success.packet_loss` | `probes_received` | On EOS, IOS and NX-OS, `packet_loss` is the number of lost probes: `probes_received = probes_sent - packet_loss`. On Junos it is a percentage: `probes_received = round(probes_sent * (100 - packet_loss) / 100)`. |
| `success.rtt_min`, `rtt_max`, `rtt_avg`, `rtt_stddev` | `rtt_min_ms`, `rtt_max_ms`, `rtt_avg_ms`, `rtt_stddev_ms` | `0.0` becomes `None` when `probes_received` is `0`. |
| `success.results[*].ip_address`, `rtt` | `replies[*].ip_address`, `rtt_ms` | `"*"` or `""` becomes `None`. |
| `error` | `DiagnosticCommandError(device_output=...)` | Except the Junos error `"Packet loss 100"`, which means that no probe got a reply. It becomes a normal output with `probes_received=0` ([`junos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/junos/junos.py)). |

NAPALM `ping` is implemented by the EOS, IOS, Junos, NX-OS and NX-OS SSH drivers. The IOS-XR and IOS-XR NETCONF drivers do not implement it. The NAPALM docstrings do not state the unit of `rtt`; the examples look like milliseconds, which is not verified on every driver.

See the [design document](../../design/diagnostics-operations.md#1-ping).
