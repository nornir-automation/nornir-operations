# Implementing the getter and diagnostics Operations with NAPALM

The Operation pages describe the Operations without reference to a library. This page is for a team that implements the getter and diagnostics Operations by calling NAPALM. For each Operation, it lists the NAPALM method to call and how to convert its result into the output model. The output models reject the NAPALM placeholder values, such as `""` and `-1`, so an implementation must convert them first; see [Follow the rules for output models](implementing-operations.md#follow-the-rules-for-output-models).

The NAPALM references are to commit [`691d5a7`](https://github.com/napalm-automation/napalm/tree/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm).

## [`get_facts`](operations/getters/get_facts.md)

NAPALM `get_facts()`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py):

| NAPALM | `get_facts` | Conversion |
|---|---|---|
| `hostname`, `fqdn`, `vendor`, `model`, `serial_number`, `os_version` | same names | `""` becomes `None`. |
| `uptime` | `uptime_seconds` | `-1` or `-1.0` becomes `None`. |
| `interface_list` | none | Dropped. [`get_interfaces`](operations/getters/get_interfaces.md) lists the interfaces. |

Outside NAPALM, Scrapli Config `get_version()` returns the software version, and can fill `os_version`.

## [`get_interfaces`](operations/getters/get_interfaces.md)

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

## [`get_lldp_neighbors`](operations/getters/get_lldp_neighbors.md)

NAPALM `get_lldp_neighbors_detail(interface="")`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py), fills every field. Pass `params.interface or ""`.

| NAPALM | `get_lldp_neighbors` | Conversion |
|---|---|---|
| key | key | None. |
| `parent_interface`, `remote_system_name`, `remote_system_description`, `remote_chassis_id`, `remote_port`, `remote_port_description` | same names | `""` becomes `None`. |
| `remote_system_capab` | `remote_system_capabilities` | None. |
| `remote_system_enable_capab` | `remote_system_enabled_capabilities` | None. The NAPALM docstring spells it `remote_system_enabled_capab`, but [`napalm/base/models.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/models.py) and the drivers use `remote_system_enable_capab`. |

NAPALM `get_lldp_neighbors()` fills two fields: `hostname` becomes `remote_system_name`, and `port` becomes `remote_port`. The other fields are `None`. It has no `interface` input, so the implementation drops the other interfaces. It is not verified that the summary `port` holds the same value as the detail `remote_port` on every driver.

## [`get_environment`](operations/getters/get_environment.md)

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

## [`get_bgp_neighbors`](operations/getters/get_bgp_neighbors.md)

NAPALM `get_bgp_neighbors()`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py), has no `vrf` input, so the implementation drops the other VRFs. NAPALM drivers already rename `default` to `"global"`, for example in [`nxos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/nxos/nxos.py) and [`ios.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/ios/ios.py).

| NAPALM | `get_bgp_neighbors` | Conversion |
|---|---|---|
| key | `vrfs` key | None. |
| `router_id` | `router_id` | `""` becomes `None`. |
| `peers[*].local_as`, `remote_as`, `remote_id`, `description` | same names | `""`, `0` or `-1` becomes `None`. |
| `peers[*].is_enabled`, `is_up` | same names | None. |
| `peers[*].uptime` (int) | `uptime_seconds` (float) | `-1` becomes `None`. |
| `peers[*].address_family` | `address_families` | `-1` in a prefix count becomes `None`. Drop any key other than `ipv4` and `ipv6`. It is not verified whether NAPALM drivers report other families. |

## [`ping`](operations/diagnostics/ping.md)

NAPALM `ping(destination, source, ttl, timeout, size, count, vrf, source_interface)`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py), with its defaults in [`napalm/base/constants.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/constants.py). NAPALM uses `""` for `source`, `source_interface` and `vrf` when they are not set.

| NAPALM | `ping` | Conversion |
|---|---|---|
| `success.probes_sent` | `probes_sent` | None. |
| `success.packet_loss` | `probes_received` | On EOS, IOS and NX-OS, `packet_loss` is the number of lost probes: `probes_received = probes_sent - packet_loss`. On Junos it is a percentage: `probes_received = round(probes_sent * (100 - packet_loss) / 100)`. |
| `success.rtt_min`, `rtt_max`, `rtt_avg`, `rtt_stddev` | `rtt_min_ms`, `rtt_max_ms`, `rtt_avg_ms`, `rtt_stddev_ms` | `0.0` becomes `None` when `probes_received` is `0`. |
| `success.results[*].ip_address`, `rtt` | `replies[*].ip_address`, `rtt_ms` | `"*"` or `""` becomes `None`. |
| `error` | `DiagnosticCommandError(device_output=...)` | Except the Junos error `"Packet loss 100"`, which means that no probe got a reply. It becomes a normal output with `probes_received=0` ([`junos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/junos/junos.py)). |

NAPALM `ping` is implemented by the EOS, IOS, Junos, NX-OS and NX-OS SSH drivers. The IOS-XR and IOS-XR NETCONF drivers do not implement it. The NAPALM docstrings do not state the unit of `rtt`; the examples look like milliseconds, which is not verified on every driver.

## [`traceroute`](operations/diagnostics/traceroute.md)

NAPALM `traceroute(destination, source, ttl, timeout, vrf)`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py), with its defaults in [`napalm/base/constants.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/constants.py):

| NAPALM | `traceroute` | Conversion |
|---|---|---|
| `success[<hop>].probes[<probe>]` | `hops[<hop>].probes[<probe>]` | None. |
| `ip_address`, `host_name` | same names | `"*"` (the NAPALM constants `TRACEROUTE_NULL_IP_ADDRESS` and `TRACEROUTE_NULL_HOST_NAME`) or `""` becomes `None`. |
| `rtt` | `rtt_ms` | `0.0` on a lost probe becomes `None`. |
| `error` | `DiagnosticCommandError(device_output=...)` | Except an error that means that no reply came back, which becomes a normal output. The IOS-XR NETCONF driver returns `"Timed out while waiting for reply"`, and the IOS-XR driver returns `"Device returned empty results."`. It is not verified whether these mean that no probe got a reply or that the command failed. |

NAPALM `traceroute` is implemented by the EOS, IOS, IOS-XR, IOS-XR NETCONF, Junos, NX-OS and NX-OS SSH drivers.

## What each NAPALM driver provides

This table lists what an implementation that calls each NAPALM driver must convert, or cannot fill. Source: the drivers at NAPALM commit [`691d5a7`](https://github.com/napalm-automation/napalm/tree/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm). "Not verified" means that the design did not check the driver code for that field.

| Getter and field | EOS | IOS | IOS-XR | IOS-XR NETCONF | Junos | NX-OS | NX-OS SSH |
|---|---|---|---|---|---|---|---|
| Getter implemented | all five | all five | all five | all five | all five | all five | all five (LLDP from the shared NX-OS base class) |
| `get_interfaces.seconds_since_last_flap` | timestamp; subtract from the current time | always `-1.0`; `None` | `LastStateTransitionTime / 1e9`; not verified whether it is a timestamp or a duration | always `-1.0`; `None` | already seconds since the change | timestamp computed by the driver; subtract from the current time | always `-1.0`; `None` |
| `get_environment.memory` units | KiB; multiply by 1024 | bytes, from `show memory statistics` | not verified | not verified | MB from `memory-dram-size`; the used value is computed by the driver from a percentage | the driver multiplies by 1000; not verified | KiB; multiply by 1024 |
| `get_environment` empty section | not verified | not verified | not verified | not verified | not verified | not verified | not verified |
| `get_lldp_neighbors` summary `port` equal to detail `remote_port` | not verified | not verified | not verified | not verified | not verified | not verified | not verified |
| `ping` | implemented | implemented | not implemented | not implemented | implemented; `packet_loss` is a percentage, and 100% loss is returned as an error | implemented | implemented |
| `traceroute` | implemented | implemented | implemented | implemented | implemented | implemented | implemented |
