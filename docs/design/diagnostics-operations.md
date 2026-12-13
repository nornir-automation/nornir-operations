# Design: diagnostics Operations

Status: draft, written on 2026-12-13, before any model is written.

## Summary

Network engineers run `ping` and `traceroute` from their devices to check that a destination can be reached from a given VRF or source address, and which path the traffic takes. NAPALM returns the result as `{"success": ...}` or `{"error": "<text>"}`, and the drivers do not agree on what each value means. On EOS and IOS, `packet_loss` is the number of lost probes. On Junos it is a percentage, and the driver returns an error instead of a result when no probe gets a reply.

This document defines two Operations in a new module, `nornir_operations.diagnostics`: `ping` and `traceroute`. They are not getters, because they send traffic from the device instead of reading its state. For each one, this document defines the name, the input model, the output model, the errors, what an implementation must do, and how it maps to NAPALM. The implementations are written in other repositories.

The output models follow the [rules for every output model](getter-operations.md#rules-for-every-output-model) of the getter design: `None` means "not reported", there are no empty strings, and each field name states its unit.

Not decided yet: whether the round-trip times that NAPALM drivers report are in milliseconds on every driver. See [Open questions](#open-questions).

## Goals

- Define `ping` and `traceroute` in `nornir_operations.diagnostics`.
- Separate the two outcomes that NAPALM puts in one `"error"` key. When the device cannot run the command, the host fails with `DiagnosticCommandError`. When the command runs and no reply comes back, the host succeeds and the output reports it.
- Use the NAPALM default values for the inputs, so that a NAPALM user gets the same probes without changing their code.

## Non-goals

- No implementation for any platform or library in this repository.
- No `reached` field in the `traceroute` output. NAPALM does not report it, and the destination can be a hostname, so comparing it with the last hop is not reliable.
- No input that only one platform has, such as the type of service or the "do not fragment" bit.

## How the Operations are run

As in [How the Operations are run](config-operations.md#how-the-operations-are-run): each Operation is a subclass of `nornir.core.operations.Operation` with a name, an input model and an output model, and each implementation is a task registered for one `(operation, platform, connection)` key.

## Terms

- **Probe**: one packet sent by `ping`, or one packet sent to one hop by `traceroute`.
- **Reply**: the answer to a probe. A probe that gets no reply within `timeout` seconds is lost.
- **Hop**: one router on the path to the destination, numbered from `1`.
- **RTT**: round-trip time, from sending a probe to receiving its reply.

## Errors

This document adds one exception to `nornir_operations.exceptions`.

| Exception | Attributes | Raised when |
|---|---|---|
| `DiagnosticCommandError` | `device_output: str \| None` | The device cannot run the command, for example because the VRF does not exist, the source address is not on the device, or the destination is a hostname that does not resolve. |

`DiagnosticCommandError` is a subclass of `DeviceRejectedError`, like `LoadConfigError`, `CommitConfigError` and `RollbackConfigError`. A caller that already handles `DeviceRejectedError` handles it without changes. One class covers both Operations, because its `operation` attribute names the Operation that failed. As with the other errors of the catalog, it takes `operation` and `device_output` as keyword arguments:

```python
DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist")
```

The other errors:

- **`UnsupportedInput`** when the platform cannot honor an input value, such as a `vrf` on a platform that has no VRF option for the command, or a `size` outside the range the platform accepts. This applies to default values too: a platform that cannot set the TTL of its probes raises `UnsupportedInput` with `field="ttl"`, even when the caller kept the default `255`. An implementation never ignores an input field, as in [Errors](config-operations.md#errors) of the configuration design.
- **No error when no reply comes back.** A `ping` with every probe lost, or a `traceroute` where every probe times out, returns a normal output. Lost probes have `None` values.
- **A connection failure** surfaces as the exception that the connection or the library raises.

## Operations in `nornir_operations.diagnostics`

### 1. `ping`

Sends ICMP echo requests from the device to a destination, and reports how many got a reply and how long each took.

Input `PingInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `destination` | `str` | required | The address or hostname to send the probes to. It cannot be empty. |
| `source` | `str \| None` | `None` | The source address of the probes. `None` lets the device choose. |
| `source_interface` | `str \| None` | `None` | Use an address of this interface as the source address. |
| `vrf` | `str \| None` | `None` | Send the probes in this VRF. `None` and `"global"` both use the global VRF, as in [`get_bgp_neighbors`](getter-operations.md#5-get_bgp_neighbors). |
| `count` | `int` | `5` | The number of probes to send, `> 0`. |
| `size` | `int` | `100` | The size of each probe, in bytes, `> 0`. |
| `ttl` | `int` | `255` | The TTL of each probe, from `1` to `255`. |
| `timeout` | `int` | `2` | Seconds to wait for each reply, `> 0`. |

The defaults of `count`, `size`, `ttl` and `timeout` are the NAPALM defaults, from `napalm/base/constants.py`. NAPALM uses `""` for `source`, `source_interface` and `vrf` when they are not set; the catalog uses `None`, and the input model rejects an empty or blank value, so that `vrf=""` is never sent to the device as a VRF name.

Output `PingOutput`:

| Field | Type | Meaning |
|---|---|---|
| `destination` | `str` | The destination the probes were sent to, as given in the input. |
| `probes_sent` | `int` | The number of probes sent, `> 0`, so that the packet loss can always be computed. |
| `probes_received` | `int` | The number of probes that got a reply, from `0` to `probes_sent`. |
| `rtt_min_ms` | `float \| None` | The shortest RTT, in milliseconds. `None` when no probe got a reply. |
| `rtt_max_ms` | `float \| None` | The longest RTT, in milliseconds. `None` when no probe got a reply. |
| `rtt_avg_ms` | `float \| None` | The average RTT, in milliseconds. `None` when no probe got a reply. |
| `rtt_stddev_ms` | `float \| None` | The standard deviation of the RTT, in milliseconds. `None` when no probe got a reply, or when the device does not report it. |
| `replies` | `list[PingReply]` | One entry for each reply, in the order received. Empty when no probe got a reply. |

`PingReply`:

| Field | Type | Meaning |
|---|---|---|
| `ip_address` | `str \| None` | The address the reply came from. |
| `rtt_ms` | `float \| None` | The RTT of this probe, in milliseconds. |

The output model rejects a `probes_received` greater than `probes_sent`, an RTT field that is set when `probes_received` is `0`, and a `replies` list longer than `probes_received`, in addition to the checks of the [rules for every output model](getter-operations.md#rules-for-every-output-model).

A caller computes the packet loss as `1 - probes_received / probes_sent`. The output gives the two counts instead of a percentage, because NAPALM drivers report the loss either as a count or as a percentage.

An implementation must:

- Raise `DiagnosticCommandError` when the device cannot run the command, with the text of the device in `device_output`.
- Return a normal output, with `probes_received=0` and the RTT fields `None`, when no probe gets a reply.
- Raise `UnsupportedInput` for an input value that the platform cannot honor, including a default value.
- Treat `vrf="global"` as `vrf=None`.

How it maps to NAPALM `ping(destination, source, ttl, timeout, size, count, vrf, source_interface)`:

| NAPALM | Catalog | Conversion |
|---|---|---|
| `success.probes_sent` | `probes_sent` | None. |
| `success.packet_loss` | `probes_received` | On EOS, IOS and NX-OS, `packet_loss` is the number of lost probes: `probes_received = probes_sent - packet_loss`. On Junos it is a percentage: `probes_received = round(probes_sent * (100 - packet_loss) / 100)`. |
| `success.rtt_min`, `rtt_max`, `rtt_avg`, `rtt_stddev` | `rtt_min_ms`, `rtt_max_ms`, `rtt_avg_ms`, `rtt_stddev_ms` | `0.0` becomes `None` when `probes_received` is `0`. |
| `success.results[*].ip_address`, `rtt` | `replies[*].ip_address`, `rtt_ms` | `"*"` or `""` becomes `None`. |
| `error` | `DiagnosticCommandError(device_output=...)` | Except the Junos error `"Packet loss 100"`, which means that no probe got a reply. It becomes a normal output with `probes_received=0` (`junos.py`). |

NAPALM `ping` is implemented by the EOS, IOS, Junos, NX-OS and NX-OS SSH drivers. The IOS-XR and IOS-XR NETCONF drivers do not implement it.

### 2. `traceroute`

Sends probes from the device toward a destination with an increasing TTL, and reports each hop on the path and the RTT of each probe.

Input `TracerouteInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `destination` | `str` | required | The address or hostname to trace the path to. It cannot be empty. |
| `source` | `str \| None` | `None` | The source address of the probes. `None` lets the device choose. |
| `vrf` | `str \| None` | `None` | Send the probes in this VRF. `None` and `"global"` both use the global VRF, as in [`get_bgp_neighbors`](getter-operations.md#5-get_bgp_neighbors). |
| `ttl` | `int` | `255` | The maximum number of hops, from `1` to `255`. |
| `timeout` | `int` | `2` | Seconds to wait for each reply, `> 0`. |

The defaults of `ttl` and `timeout` are the NAPALM defaults, from `napalm/base/constants.py`.

Output `TracerouteOutput`:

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
| `rtt_ms` | `float \| None` | The RTT of the probe, in milliseconds. `None` when the probe was lost. |

The output model rejects a hop or probe number lower than `1`.

The keys are numbers, as in NAPALM, because a hop or a probe has no name. They follow [rule 4](getter-operations.md#rules-for-every-output-model): records stay in dictionaries, so that `output.hops[3].probes[1]` works as it does in NAPALM.

An implementation must:

- Raise `DiagnosticCommandError` when the device cannot run the command, with the text of the device in `device_output`.
- Return a normal output when probes are lost, with `None` in `ip_address`, `host_name` and `rtt_ms` of each lost probe.
- Raise `UnsupportedInput` for an input value that the platform cannot honor, including a default value.
- Treat `vrf="global"` as `vrf=None`.

How it maps to NAPALM `traceroute(destination, source, ttl, timeout, vrf)`:

| NAPALM | Catalog | Conversion |
|---|---|---|
| `success[<hop>].probes[<probe>]` | `hops[<hop>].probes[<probe>]` | None. |
| `ip_address`, `host_name` | same names | `"*"` (the NAPALM constants `TRACEROUTE_NULL_IP_ADDRESS` and `TRACEROUTE_NULL_HOST_NAME`) or `""` becomes `None`. |
| `rtt` | `rtt_ms` | `0.0` on a lost probe becomes `None`. |
| `error` | `DiagnosticCommandError(device_output=...)` | Except an error that means that no reply came back, which becomes a normal output. The IOS-XR NETCONF driver returns `"Timed out while waiting for reply"` (`iosxr_netconf.py`), and the IOS-XR driver returns `"Device returned empty results."` (`iosxr.py`); not verified whether these mean that no probe got a reply or that the command failed. |

NAPALM `traceroute` is implemented by the EOS, IOS, IOS-XR, IOS-XR NETCONF, Junos, NX-OS and NX-OS SSH drivers.

## Left out on purpose

- **`is_alive` of NAPALM.** See [Left out on purpose](getter-operations.md#left-out-on-purpose) in the getter design.
- **A `packet_loss` field.** The caller computes it from `probes_sent` and `probes_received`.
- **A `reached` field in `traceroute`.** See [Non-goals](#non-goals).

## Approaches considered

For the default values of the inputs:

- **The NAPALM values as fixed defaults (chosen).** A NAPALM user gets the same probes. A platform that cannot honor one of these values raises `UnsupportedInput`, even when the caller kept the default.
- **`None` for "use the platform default".** An implementation would raise `UnsupportedInput` only for a value the caller set, but the same call would send a different number of probes, of a different size, on each platform.

For the place of these Operations:

- **A separate module, `nornir_operations.diagnostics`, and a separate document (chosen).** The module name says that these Operations send traffic.
- **In `nornir_operations.getters`.** They are not getters: they take a destination and change nothing, but they do not read the state of the device.

## Proposals made while writing this document

These were not discussed and can be changed:

- `PingInput` rejects setting both `source` and `source_interface`.
- `destination` cannot be empty or blank, and `source`, `source_interface` and `vrf` are `None` or a text that is not blank.
- `vrf="global"` means the global VRF, as in `get_bgp_neighbors`. An implementation sends the probes without a VRF option.
- The output repeats `destination`, so that a caller who runs the Operation with a different input on each host can read which destination each result is for.
- `PingOutput` gives `probes_received` instead of a packet loss, because NAPALM drivers report the loss either as a count or as a percentage.
- The Junos `ping` error `"Packet loss 100"` becomes a normal output with `probes_received=0`.
- `DiagnosticCommandError` is one class for both Operations.

## Open questions

- **RTT units.** The NAPALM docstrings do not state the unit of `rtt`. The examples look like milliseconds. Is it milliseconds on every driver?
- **IOS-XR traceroute errors.** Do `"Timed out while waiting for reply"` and `"Device returned empty results."` mean that no reply came back, or that the command failed?

## Left to the builder

- How the models express the ranges and checks above.
- Tests for each input default, each range, the `source` and `source_interface` check, each output with and without replies, each rejected output value, and the `DiagnosticCommandError` attributes, message and pickling.

## Documentation to write

- A page for each Operation in `docs/operations/diagnostics/`.
- A section on `DiagnosticCommandError` in the page for implementers, [Implementing the configuration Operations](../implementing-operations.md).
- An update of the README to list the module and its Operations.

## Sources

- NAPALM, branch `develop` at commit `691d5a7`: [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py) (`ping` and `traceroute` docstrings), [`napalm/base/constants.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/constants.py) (defaults), [`napalm/base/models.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/models.py), drivers [`eos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/eos/eos.py), [`ios.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/ios/ios.py), [`iosxr.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/iosxr/iosxr.py), [`iosxr_netconf.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/iosxr_netconf/iosxr_netconf.py), [`junos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/junos/junos.py), [`nxos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/nxos/nxos.py).
- [Design: configuration management Operations](config-operations.md), for `DeviceRejectedError` and the rule that an implementation never ignores an input field.
- [Design: getter Operations](getter-operations.md), for the rules for every output model.
