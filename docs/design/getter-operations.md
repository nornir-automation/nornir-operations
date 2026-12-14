# Design: getter Operations

Status: draft, written on 2026-12-13, before any model is written.

## Summary

Network engineers who read the state of their devices with Nornir get a different result for each library and each platform. The NAPALM getters return dictionaries whose values change meaning from one driver to the next. For example, `last_flapped` is a timestamp on EOS, a number of seconds since the last change on Junos, and always `-1.0` on IOS. NAPALM also uses `""` and `-1` for "not known", so a caller cannot tell an empty description from a description that was not read.

This document defines five getter Operations in `nornir_operations.getters`: `get_facts`, `get_interfaces`, `get_lldp_neighbors`, `get_environment` and `get_bgp_neighbors`. For each one it defines the name, the input model, the output model, what an implementation must do, and how each NAPALM field maps to the catalog. The implementations are written in other repositories, as for the [configuration Operations](config-operations.md).

`ping` and `traceroute` are defined in a separate document, [Design: diagnostics Operations](diagnostics-operations.md), because they send traffic from the device instead of reading its state. That document uses the [rules for every output model](#rules-for-every-output-model) defined here.

Not decided yet: whether the NAPALM summary getter `get_lldp_neighbors` fills `remote_port` with the same value as the detail getter on every driver. See [Open questions](#open-questions).

## Goals

- Define five getter Operations in `nornir_operations.getters`, next to [`get_config`](config-operations.md#9-get_config).
- Define one set of rules for every output model, so that a caller reads `None` the same way on every Operation and every platform.
- For each output field, give its NAPALM source, so that an implementation that calls NAPALM can be written from this document without reading the NAPALM drivers.
- State, for each NAPALM driver, which fields it cannot fill or fills in a way that needs a conversion.

## Non-goals

- No implementation for any platform or library in this repository, and no copy of the NAPALM test fixtures. The package that implements the Operations with NAPALM checks the models against those fixtures.
- No field that NAPALM does not provide. Interface IP addresses, interface counters, interface type, the BGP session state (such as `Idle` or `Active`) and the BGP detail are left for later Operations.
- No `is_alive`. See [Left out on purpose](#left-out-on-purpose).
- No input filters on `get_facts`, `get_interfaces` and `get_environment`.

## How the Operations are run

The Operations are run as described in [How the Operations are run](config-operations.md#how-the-operations-are-run) in the configuration design. Each Operation is a subclass of `nornir.core.operations.Operation` with a `name`, an input model and an output model. An implementation is a task registered for one `(operation, platform, connection)` key. Every model is a subclass of `OperationModel`, which rejects unknown fields and cannot be changed after it is built.

An Operation without inputs still has an input model, with no fields, as `DiscardConfigInput` does today. A caller runs it with `nr.run_operation(GetFacts)`.

## Terms

- **Not reported**: the device or the library did not give a value for a field. The field is `None`.
- **Section**: a part of an output that holds several records, such as the fans in `get_environment` or the address families of a BGP peer.
- **Local interface**: an interface of the device that runs the Operation, as opposed to the interface of an LLDP neighbor.
- **Global VRF**: the routing table that is not in any named VRF. NAPALM names it `"global"`, and so does the catalog. The device may call it `default` (EOS, NX-OS, IOS-XR) or `master` (Junos).

## Rules for every output model

These rules apply to every output model of the getters in this document, and to the output models of `ping` and `traceroute`.

1. **`None` means "not reported".** An output never uses `""`, `-1` or `-1.0` for a value that is not known. A field that can be not reported has the type `X | None`.
2. **No empty strings.** A text field that the device reports as empty, such as an interface without a description, is `None`. NAPALM returns `""` for both cases, so an implementation cannot tell them apart, and the catalog does not try to.
3. **A whole section is `None` when it was not read, and `{}` when it was read and is empty.** For example, `fans` is `None` when the platform or the library cannot report fans, and `{}` when it reports that the device has no fans. A section that is `None` does not fail the host. An implementation that cannot tell the two cases apart, because the library returns `{}` for both, returns `{}`.
4. **Records are in dictionaries keyed by their name.** An interface is keyed by its name, a VRF by its name, a BGP peer by its address, a sensor by its location. This keeps the paths of NAPALM: `output.interfaces["Ethernet1"]`.
5. **Keys are the names the device uses, in full.** An interface key is the full name, such as `GigabitEthernet0/1`, not `Gi0/1`. The keys of local interfaces in `get_lldp_neighbors` are the same names as the keys of `get_interfaces`, so that a caller can join the two outputs.
6. **Field names are valid Python identifiers and state their unit.** For example `speed_mbps`, `uptime_seconds`, `temperature_celsius`, `output_watts`, `total_ram_bytes` and `usage_percent`. The unit of a field is the same on every platform: an implementation converts what the device reports.
7. **A duration is a `float` number of seconds, measured back from the time of the read.** For example `uptime_seconds` and `seconds_since_last_flap`. An implementation that gets a timestamp from the device converts it.
8. **A count is an `int` greater than or equal to `0`.**

The output models enforce these rules: they reject a value that breaks one, and never convert it. When an implementation builds an output model with an unconverted NAPALM value, Pydantic raises `ValidationError` in the task, and Nornir marks the host as failed with that exception. Nornir raises `OperationOutputError` only when the task returns another type than the output model (`nornir/core/operations.py` in Nornir 3.7.0b1). So the implementer finds the mistake in their own tests, and a caller can rely on the rules. The models reject:

- An empty or blank string in any text field (rule 2).
- A negative number in a count, a duration, a speed, an MTU, a memory value or a prefix count (rules 1, 7 and 8). This rejects the NAPALM `-1` placeholder.
- A `usage_percent` outside `0` to `100`.
- A `mac_address` that is not in the format `FA:16:3E:57:33:61`, including a lower-case one.
- An empty list of neighbors for a local interface in `get_lldp_neighbors`.

This follows the configuration Operations, where `OperationModel` rejects unknown fields and `commit_config` rejects a `revert_in` that is not a whole number instead of converting it.

Why: rules 1 to 3 let a caller check "is this known?" with `is None` on every platform. Rules 6 and 7 remove the most common driver differences found in NAPALM, listed in [What each NAPALM driver can provide](#what-each-napalm-driver-can-provide).

## Errors

The getters in this document add no exception.

- **`UnsupportedInput`** is not raised by these getters. The only inputs are filters (`interface` in `get_lldp_neighbors`, `vrf` in `get_bgp_neighbors`), and an implementation can always honor a filter by reading everything and dropping what was not asked for.
- **A filter that matches nothing** returns an empty output, not an error, because "no peer in that VRF" and "no such VRF" often look the same from the device.
- **A device or connection failure** surfaces as the exception that the connection or the library raises, as for `get_config`. Nornir marks the host as failed.
- **A section that cannot be read** is `None` (rule 3), not an error.

## Operations in `nornir_operations.getters`

The Operations are listed from the most general to the most specific.

### 1. `get_facts`

Reads the identity of the device: its name, vendor, model, serial number, software version and uptime.

Input `GetFactsInput`: no field.

Output `GetFactsOutput`:

| Field | Type | Meaning |
|---|---|---|
| `hostname` | `str \| None` | The hostname configured on the device. |
| `fqdn` | `str \| None` | The fully qualified domain name of the device. |
| `vendor` | `str \| None` | The manufacturer, such as `Arista` or `Cisco`. |
| `model` | `str \| None` | The hardware model, such as `vEOS` or `MX480`. |
| `serial_number` | `str \| None` | The serial number of the chassis. |
| `os_version` | `str \| None` | The version of the operating system. |
| `uptime_seconds` | `float \| None` | Seconds since the device started, `>= 0`. |

An implementation must:

- Return `None` for each field the device does not report.

How it maps to NAPALM `get_facts()`:

| NAPALM | Catalog | Conversion |
|---|---|---|
| `hostname`, `fqdn`, `vendor`, `model`, `serial_number`, `os_version` | same names | `""` becomes `None`. |
| `uptime` | `uptime_seconds` | `-1` or `-1.0` becomes `None`. |
| `interface_list` | none | Dropped. `get_interfaces` lists the interfaces, and two lists of names could differ. |

Scrapli Config `get_version()` returns the software version, and can fill `os_version`.

### 2. `get_interfaces`

Reads the state of every interface: up or down, enabled or disabled, description, speed, MTU, MAC address and the time since the last change of state.

Input `GetInterfacesInput`: no field.

Output `GetInterfacesOutput`:

| Field | Type | Meaning |
|---|---|---|
| `interfaces` | `dict[str, Interface]` | Every interface, keyed by its full name. |

`Interface`:

| Field | Type | Meaning |
|---|---|---|
| `is_up` | `bool` | The interface is operationally up. |
| `is_enabled` | `bool` | The interface is administratively enabled, that is, not shut down. |
| `description` | `str \| None` | The configured description. |
| `speed_mbps` | `float \| None` | The speed in Mbit/s, `>= 0`. |
| `mtu_bytes` | `int \| None` | The MTU in bytes, `> 0`. |
| `mac_address` | `str \| None` | The MAC address, in the format `FA:16:3E:57:33:61` (upper case, colon-separated), as produced by `napalm.base.helpers.mac`. |
| `seconds_since_last_flap` | `float \| None` | Seconds since the operational state last changed, `>= 0`. |

`is_up` and `is_enabled` are required, because every NAPALM driver reports them.

An implementation must:

- Key `interfaces` by the full interface name (rule 5).
- Convert a timestamp of the last change into seconds since that change (rule 7).
- Convert the speed into Mbit/s.

How it maps to NAPALM `get_interfaces()`:

| NAPALM | Catalog | Conversion |
|---|---|---|
| key | key | None. |
| `is_up`, `is_enabled` | same names | None. |
| `description` | `description` | `""` becomes `None`. |
| `speed` (float, Mbit/s) | `speed_mbps` | `-1` or `-1.0` becomes `None`. |
| `mtu` | `mtu_bytes` | `-1` or `0` becomes `None`. |
| `mac_address` | `mac_address` | `""` becomes `None`. |
| `last_flapped` | `seconds_since_last_flap` | `-1.0` becomes `None`. Otherwise the conversion depends on the driver; see [What each NAPALM driver can provide](#what-each-napalm-driver-can-provide). |

### 3. `get_lldp_neighbors`

Reads the LLDP neighbors of each local interface: the name of the neighbor, its port, its chassis ID, its description and its capabilities. This one Operation covers both NAPALM `get_lldp_neighbors` and `get_lldp_neighbors_detail`.

Input `GetLldpNeighborsInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `interface` | `str \| None` | `None` | Read only the neighbors of this local interface. `None` reads every interface. |

Output `GetLldpNeighborsOutput`:

| Field | Type | Meaning |
|---|---|---|
| `neighbors` | `dict[str, list[LldpNeighbor]]` | The neighbors, keyed by local interface. One local interface can have several neighbors. |

`LldpNeighbor`:

| Field | Type | Meaning |
|---|---|---|
| `parent_interface` | `str \| None` | The aggregate interface that the local interface belongs to, such as `Bundle-Ether8` or `Port-Channel1`. |
| `remote_system_name` | `str \| None` | The system name the neighbor advertises. |
| `remote_system_description` | `str \| None` | The system description the neighbor advertises. |
| `remote_chassis_id` | `str \| None` | The chassis ID the neighbor advertises. |
| `remote_port` | `str \| None` | The port ID the neighbor advertises. |
| `remote_port_description` | `str \| None` | The port description the neighbor advertises. |
| `remote_system_capabilities` | `list[LldpCapability] \| None` | The capabilities the neighbor supports. |
| `remote_system_enabled_capabilities` | `list[LldpCapability] \| None` | The capabilities the neighbor has enabled. |

`LldpCapability` is `Literal["other", "repeater", "bridge", "wlan-access-point", "router", "telephone", "docsis-cable-device", "station"]`, the values listed in the docstring of NAPALM `get_lldp_neighbors_detail`. For the two capability lists, `None` means "not read" and `[]` means "the neighbor advertises none" (rule 3).

An implementation must:

- Include a local interface in `neighbors` only when it has at least one neighbor.
- Return `neighbors={}` when `interface` names an interface that has no neighbor or does not exist.
- Use the same local interface names as `get_interfaces` (rule 5).
- Map each capability that the device reports to one of the `LldpCapability` values.

How it maps to NAPALM:

- **`get_lldp_neighbors_detail(interface="")`** fills every field. Pass `params.interface or ""`.

  | NAPALM | Catalog | Conversion |
  |---|---|---|
  | key | key | None. |
  | `parent_interface`, `remote_system_name`, `remote_system_description`, `remote_chassis_id`, `remote_port`, `remote_port_description` | same names | `""` becomes `None`. |
  | `remote_system_capab` | `remote_system_capabilities` | None. |
  | `remote_system_enable_capab` | `remote_system_enabled_capabilities` | None. The NAPALM docstring spells it `remote_system_enabled_capab`, but `napalm/base/models.py` and the drivers use `remote_system_enable_capab`. |

- **`get_lldp_neighbors()`** fills two fields: `hostname` becomes `remote_system_name`, and `port` becomes `remote_port`. The other fields are `None`. It has no `interface` input, so the implementation drops the other interfaces.

### 4. `get_environment`

Reads the health of the hardware: fans, temperature sensors, power supplies, CPU usage and memory usage.

Input `GetEnvironmentInput`: no field.

Output `GetEnvironmentOutput`:

| Field | Type | Meaning |
|---|---|---|
| `fans` | `dict[str, Fan] \| None` | The fans, keyed by location. |
| `temperature_sensors` | `dict[str, TemperatureSensor] \| None` | The temperature sensors, keyed by location. |
| `power_supplies` | `dict[str, PowerSupply] \| None` | The power supplies, keyed by their name. |
| `cpus` | `dict[str, Cpu] \| None` | The CPUs, keyed by their ID or name, as text. |
| `memory` | `Memory \| None` | The memory of the device. |

Each section follows rule 3: `None` when it was not read, `{}` when the device has none.

| Model | Field | Type | Meaning |
|---|---|---|---|
| `Fan` | `is_ok` | `bool` | The fan works. |
| `TemperatureSensor` | `temperature_celsius` | `float \| None` | The temperature the sensor reports. |
| `TemperatureSensor` | `is_alert` | `bool \| None` | The temperature is above the alert threshold. |
| `TemperatureSensor` | `is_critical` | `bool \| None` | The temperature is above the critical threshold. |
| `PowerSupply` | `is_ok` | `bool` | The power supply works. |
| `PowerSupply` | `output_watts` | `float \| None` | The power the system draws from it, in watts. |
| `PowerSupply` | `capacity_watts` | `float \| None` | The power it can supply, in watts. |
| `Cpu` | `usage_percent` | `float \| None` | The CPU usage, from `0` to `100`. |
| `Memory` | `total_ram_bytes` | `int \| None` | The RAM installed, in bytes. |
| `Memory` | `used_ram_bytes` | `int \| None` | The RAM in use, in bytes. |

An implementation must:

- Convert memory values into bytes. NAPALM drivers use different units; see [What each NAPALM driver can provide](#what-each-napalm-driver-can-provide).
- Return `None` for a section the platform or the library cannot read, and `{}` only when it read the section and found nothing, or when it cannot tell the two cases apart.

How it maps to NAPALM `get_environment()`:

| NAPALM | Catalog | Conversion |
|---|---|---|
| `fans[*].status` | `fans[*].is_ok` | None. |
| `temperature[*]` | `temperature_sensors[*]` | `temperature` becomes `temperature_celsius`; `-1.0` becomes `None`. |
| `power[*].status`, `output`, `capacity` | `power_supplies[*].is_ok`, `output_watts`, `capacity_watts` | `-1.0` becomes `None`. |
| `cpu[<int>]["%usage"]` | `cpus["<int>"].usage_percent` | The key becomes text. |
| `memory.available_ram` | `memory.total_ram_bytes` | Converted into bytes. NAPALM describes `available_ram` as the "Total amount of RAM installed in the device", not the free RAM. |
| `memory.used_ram` | `memory.used_ram_bytes` | Converted into bytes. |

### 5. `get_bgp_neighbors`

Reads the BGP peers of each VRF: their AS numbers, whether the session is up, its uptime, and the number of prefixes for each address family.

Input `GetBgpNeighborsInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `vrf` | `str \| None` | `None` | Read only this VRF. `"global"` reads the global VRF. `None` reads every VRF, including the global VRF. |

Output `GetBgpNeighborsOutput`:

| Field | Type | Meaning |
|---|---|---|
| `vrfs` | `dict[str, BgpVrf]` | The VRFs that run BGP, keyed by VRF name. The global VRF is `"global"`. |

`BgpVrf`:

| Field | Type | Meaning |
|---|---|---|
| `router_id` | `str \| None` | The BGP router ID in this VRF. |
| `peers` | `dict[str, BgpPeer]` | The peers, keyed by peer address, as text. |

`BgpPeer`:

| Field | Type | Meaning |
|---|---|---|
| `local_as` | `int \| None` | The local AS number for this peer. |
| `remote_as` | `int \| None` | The AS number of the peer. |
| `remote_id` | `str \| None` | The router ID of the peer. |
| `description` | `str \| None` | The configured description of the peer. |
| `is_enabled` | `bool` | The peer is administratively enabled. |
| `is_up` | `bool` | The session is established. |
| `uptime_seconds` | `float \| None` | Seconds since the session was established. When `is_up` is `False`, the duration of the last session, as in NAPALM. |
| `address_families` | `dict[str, BgpAddressFamily] \| None` | The prefix counts for each address family, keyed by `"ipv4"` or `"ipv6"`. |

`BgpAddressFamily`: `received_prefixes`, `accepted_prefixes` and `sent_prefixes`, each an `int | None` count (rule 8).

An implementation must:

- Name the global VRF `"global"`, whatever the device calls it, and accept `vrf="global"`.
- Return `vrfs={}` when `vrf` names a VRF that has no BGP peer or does not exist.
- Drop any address family other than `"ipv4"` and `"ipv6"`, because the output model rejects any other key.

How it maps to NAPALM `get_bgp_neighbors()`. NAPALM has no `vrf` input, so the implementation drops the other VRFs. NAPALM drivers already rename `default` to `"global"`, for example in `nxos.py` and `ios.py`.

| NAPALM | Catalog | Conversion |
|---|---|---|
| key | `vrfs` key | None. |
| `router_id` | `router_id` | `""` becomes `None`. |
| `peers[*].local_as`, `remote_as`, `remote_id`, `description` | same names | `""`, `0` or `-1` becomes `None`. |
| `peers[*].is_enabled`, `is_up` | same names | None. |
| `peers[*].uptime` (int) | `uptime_seconds` (float) | `-1` becomes `None`. |
| `peers[*].address_family` | `address_families` | `-1` in a prefix count becomes `None`. |

## What each NAPALM driver can provide

This table lists what an implementation that calls each NAPALM driver must convert, or cannot fill. Sources: the drivers at NAPALM commit `691d5a7`. "Not verified" means that this document did not check the driver code for that field.

| Getter and field | EOS | IOS | IOS-XR | IOS-XR NETCONF | Junos | NX-OS | NX-OS SSH |
|---|---|---|---|---|---|---|---|
| Getter implemented | all five | all five | all five | all five | all five | all five | all five (LLDP from the shared NX-OS base class) |
| `get_interfaces.seconds_since_last_flap` | timestamp; subtract from the current time | always `-1.0`; `None` | `LastStateTransitionTime / 1e9`; not verified whether it is a timestamp or a duration | always `-1.0`; `None` | already seconds since the change | timestamp computed by the driver; subtract from the current time | always `-1.0`; `None` |
| `get_environment.memory` units | KiB; multiply by 1024 | bytes, from `show memory statistics` | not verified | not verified | MB from `memory-dram-size`; the used value is computed by the driver from a percentage | the driver multiplies by 1000; not verified | KiB; multiply by 1024 |
| `get_environment` empty section | not verified | not verified | not verified | not verified | not verified | not verified | not verified |
| `get_lldp_neighbors` summary `port` equal to detail `remote_port` | not verified | not verified | not verified | not verified | not verified | not verified | not verified |

On every driver, a NAPALM-based implementation cannot tell an empty section from a section that was not read (rule 3), so it returns `{}`.

## Left out on purpose

- **`is_alive` of NAPALM.** It reports whether the connection that NAPALM holds can still be used, not data read from the device: "Returns a flag with the connection state" (`napalm/base/base.py`). In Nornir, the state of a connection belongs to the connection plugin, not to a platform. When the connection has failed, the task fails before it can return `False`, so the output would only ever be `True`. A caller who wants to check that a device is reachable can run `get_facts` and treat a failed host as not reachable.
- **A separate `get_lldp_neighbors_detail`.** `get_lldp_neighbors` returns the detail fields, with `None` for those the implementation does not read.
- **`interface_list` of `get_facts`.** `get_interfaces` lists the interfaces.
- **Fields that NAPALM puts in other getters**: `get_interfaces_ip`, `get_interfaces_counters` and `get_bgp_neighbors_detail`. They are candidates for later Operations.

## Approaches considered

For the shape of the output models:

- **Improve on NAPALM, keep the dictionaries keyed by name (chosen).** `None` for "not reported", units in field names, and the same paths as NAPALM. An implementation needs a conversion for each field, which the mapping tables give.
- **Copy NAPALM field for field.** No conversion, but the catalog would keep `-1`, `""`, `"%usage"` and the units that change between drivers.
- **Lists of records instead of dictionaries.** Closer to some data formats, but `output.interfaces["Ethernet1"]` would no longer work, and NAPALM users would need to change every path.

For the documents:

- **Two documents, one for getters and one for diagnostics (chosen).** Each one is shorter. The diagnostics document links to the output rules defined here.
- **One document for both modules.** The output rules would be in one place, but the document would mix reading state with sending traffic.
- **Extend [config-operations.md](config-operations.md).** That document is about configuration changes, and would double in length.

## Proposals made while writing this document

These were not discussed and can be changed:

- No empty strings in outputs (rule 2): an interface without a description has `description=None`.
- Every duration is a `float`, including the BGP `uptime_seconds`, which NAPALM returns as an `int` (rule 7).
- `seconds_since_last_flap` is a duration, not a timestamp, so that it uses the same reference as `uptime_seconds`.
- `is_up` and `is_enabled` in `Interface`, `is_ok` in `Fan` and `PowerSupply`, and `is_up` and `is_enabled` in `BgpPeer` are required, because every NAPALM driver reports them.
- `LldpCapability` is a closed list of the eight values that NAPALM documents. A device that reports another value is mapped by the implementation, such as `mac-bridge` to `bridge`.
- `cpus` keys are text, because Junos names its CPUs after the routing engine.
- The global VRF is `"global"`, as in NAPALM.
- The input models reject an empty or blank `interface` or `vrf`. NAPALM uses `""` for "not set"; the catalog uses `None`.
- `remote_as` is `int | None` and not required, because some drivers report `0` or `-1` for a peer that is down.

## Open questions

- **LLDP `remote_port` from the summary getter.** Does the NAPALM summary `port` hold the port ID on every driver, or the port description on some? If it differs, an implementation built on the summary getter must leave `remote_port` as `None`.
- **IOS-XR `last_flapped`.** Is `LastStateTransitionTime` a timestamp or a duration? The answer changes the conversion for the IOS-XR XML driver.

## Left to the builder

- The module layout inside `nornir_operations.getters`.
- How the models express the checks above, such as `ge=0`, a pattern for `mac_address`, or a shared validator for text fields.
- Tests that build each output model from the example in the NAPALM docstring of its getter, converted with the mapping table, and that check each default, each `None` case, each `{}` case and each rejected value.

## Documentation to write

- A page for each Operation in `docs/operations/getters/`: what the engineer uses it for, the input and output fields, the errors, and the requirements for an implementation. The pages do not mention NAPALM, because NAPALM is a starting point, not a reference the Operations must stay aligned with.
- A section in the page for implementers, [Implementing the Operations](../implementing-operations.md), for the output rules.
- A page for teams that implement the Operations with NAPALM, [Implementing the getter and diagnostics Operations with NAPALM](../implementing-with-napalm.md), with the mapping of each Operation to NAPALM and the table in [What each NAPALM driver can provide](#what-each-napalm-driver-can-provide).
- An update of the README to list the Operations.

## Sources

- Nornir 3.7.0b1: [release](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0b1), `nornir/core/operations.py`.
- NAPALM, branch `develop` at commit `691d5a7`: [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/base.py) (getter docstrings), [`napalm/base/models.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/base/models.py) (return types), drivers [`eos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/eos/eos.py), [`ios.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/ios/ios.py), [`iosxr.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/iosxr/iosxr.py), [`iosxr_netconf.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/iosxr_netconf/iosxr_netconf.py), [`junos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/junos/junos.py), [`junos_views.yml`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/junos/utils/junos_views.yml), [`nxos.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/nxos/nxos.py), [`nxos_ssh.py`](https://github.com/napalm-automation/napalm/blob/691d5a7b7d976db666e73002397e8710b30e4cc1/napalm/nxos_ssh/nxos_ssh.py).
- [Design: configuration management Operations](config-operations.md), for the base model, the errors and the way the Operations are run.
