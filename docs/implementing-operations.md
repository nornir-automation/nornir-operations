# Implementing the Operations

This repository defines the Operations: their names, input and output models, and errors. The tasks that run them on a platform are written in other packages, for example a package that calls NAPALM or Scrapli Config. This page describes what such a package must do.

The reasons behind each rule are in the design documents: [configuration Operations](design/config-operations.md), [getter Operations](design/getter-operations.md) and [diagnostics Operations](design/diagnostics-operations.md).

## Register a task for a platform and a connection

An implementation is a plain Nornir task that receives the input model as `params` and returns the output model:

```python
from nornir.core.task import Result, Task

from nornir_operations.config import DiffConfigInput, DiffConfigOutput


def diff_config_eos(task: Task, params: DiffConfigInput) -> Result[DiffConfigOutput]:
    device = task.host.get_connection("napalm", task.nornir.config)
    ...
    output = DiffConfigOutput(device_diff=device_diff, changed=bool(device_diff))
    return Result(host=task.host, result=output, diff=output.device_diff, changed=False)
```

A task is registered for one `(operation, platform, connection)` key, in one of two ways:

- In code, with `nornir.core.operations.OperationRegistry.register(operation="diff_config", platform="eos", connection="napalm", task=diff_config_eos)`.
- In the package metadata, in the entry-point group `nornir.plugins.operation_tasks`. The entry-point name is `<operation>.<platform>.<connection>`:

  ```toml
  [project.entry-points."nornir.plugins.operation_tasks"]
  "diff_config.eos.napalm" = "my_package.eos:diff_config_eos"
  ```

The platform is the `platform` of the connection in the inventory (`connection_options.<connection>.platform`), or the `platform` of the host when the connection sets none. NAPALM and Scrapli Config use different platform names, for example `ios` and `cisco_iosxe`; register under the names your users put in their inventory.

Source: the module `nornir.core.operations` of [Nornir 3.7.0b1](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0b1).

## Keep the state of the candidate on the connection

`load_config`, `diff_config`, `commit_config` and `discard_config` can run as separate Nornir runs. Nornir keeps the connections of each host open between runs, so keep the loaded candidate, and its mode, on the connection object, not in the task. NAPALM and Scrapli Config already keep it in their connection objects.

## Report what you cannot do

Never ignore an input field, and never round a value. When the platform or the library cannot do what a field asks, raise `UnsupportedInput` with the name of the field:

```python
from nornir_operations.exceptions import UnsupportedInput

if params.revert_in is not None and params.revert_in % 60:
    raise UnsupportedInput(
        operation="commit_config",
        field="revert_in",
        reason="this platform reverts commits only in multiples of 60 seconds",
    )
```

Nornir marks only that host as failed, and the caller reads `result.exception.field`.

## Follow the rules for output models

The output models of the getters, `ping` and `traceroute` follow eight rules, from the section [Rules for every output model](design/getter-operations.md#rules-for-every-output-model) of the getter design:

1. `None` means that the device or the library did not report the value. An output never uses `""`, `-1` or `-1.0` for "not known".
2. A text field that the device reports as empty, such as an interface without a description, is `None`.
3. A whole section, such as the fans of `get_environment`, is `None` when it was not read, and `{}` when it was read and is empty. When the library returns `{}` for both cases, return `{}`.
4. Records are in dictionaries keyed by their name: an interface by its name, a VRF by its name, a BGP peer by its address.
5. Keys are the full names the device uses, such as `GigabitEthernet0/1`, not `Gi0/1`. The local interface names of `get_lldp_neighbors` are the same as the keys of `get_interfaces`.
6. Each field name states its unit, such as `speed_mbps` or `total_ram_bytes`, and the unit is the same on every platform. Convert what the device reports.
7. A duration is a `float` number of seconds, measured back from the time of the read. Convert a timestamp into a duration.
8. A count is an `int` greater than or equal to `0`.

The models enforce these rules: they reject a value that breaks one, and never convert it. They reject an empty or blank string in a text field or a key, a negative count, duration, speed, wattage, memory value or prefix count, an MTU or an AS number of `0` or less, a `usage_percent` outside `0` to `100`, a MAC address that is not in the format `FA:16:3E:57:33:61`, and an empty list of LLDP neighbors for an interface. When a task builds an output model with such a value, Pydantic raises `ValidationError` in the task, and Nornir marks the host as failed with it.

So convert each NAPALM value before you build the model:

```python
from nornir.core.task import Result, Task

from nornir_operations.getters import GetInterfacesInput, GetInterfacesOutput, Interface


def _none_if_unknown(value: float) -> float | None:
    return None if value < 0 else value


def get_interfaces_eos(task: Task, params: GetInterfacesInput) -> Result[GetInterfacesOutput]:
    device = task.host.get_connection("napalm", task.nornir.config)
    interfaces = {
        name: Interface(
            is_up=data["is_up"],
            is_enabled=data["is_enabled"],
            description=data["description"] or None,
            speed_mbps=_none_if_unknown(data["speed"]),
            mtu_bytes=data["mtu"] if data["mtu"] > 0 else None,
            mac_address=data["mac_address"] or None,
        )
        for name, data in device.get_interfaces().items()
    }
    return Result(host=task.host, result=GetInterfacesOutput(interfaces=interfaces))
```

The example leaves `seconds_since_last_flap` as `None` for brevity; EOS reports a timestamp, which an implementation subtracts from the current time.

## Which error to raise

All errors are in `nornir_operations.exceptions`. Each one requires `operation`, the name of the Operation, as a keyword argument. Their base class, `NornirOperationsError`, is a subclass of Nornir's `OperationError`.

| Exception | Attributes | Raise it when |
|---|---|---|
| `UnsupportedInput` | `field`, `reason` | The implementation cannot do what an input field asks. |
| `NoCandidateLoaded` | none | `diff_config`, `commit_config`, or `get_config` with `source="candidate"`, runs and no candidate is loaded. |
| `CandidateAlreadyLoaded` | none | `load_config` or `configure` runs and a candidate is already loaded. |
| `NoPendingCommit` | none | `confirm_commit` runs and no commit waits for confirmation. |
| `PendingCommitExists` | none | `commit_config` runs while a commit waits for confirmation. |
| `LoadConfigError`, `CommitConfigError`, `RollbackConfigError` | `device_output` | The device rejects the action. Their base class is `DeviceRejectedError`. |
| `DiagnosticCommandError` | `device_output` | The device cannot run the `ping` or `traceroute` command, for example because the VRF does not exist. Its base class is `DeviceRejectedError`. |

The getters add no error. A filter that matches nothing, such as an unknown `vrf` in `get_bgp_neighbors`, returns an empty output, and a section that cannot be read is `None`. A `ping` or `traceroute` that runs and gets no reply is not an error either: return a normal output with `None` for each lost probe.

The requirements of each Operation are on its page:

- [`load_config`](operations/config/load_config.md)
- [`diff_config`](operations/config/diff_config.md)
- [`discard_config`](operations/config/discard_config.md)
- [`commit_config`](operations/config/commit_config.md)
- [`confirm_commit`](operations/config/confirm_commit.md)
- [`rollback_config`](operations/config/rollback_config.md)
- [`get_commit_status`](operations/config/get_commit_status.md)
- [`configure`](operations/config/configure.md)
- [`get_config`](operations/getters/get_config.md)
- [`get_facts`](operations/getters/get_facts.md)
- [`get_interfaces`](operations/getters/get_interfaces.md)
- [`get_lldp_neighbors`](operations/getters/get_lldp_neighbors.md)
- [`get_environment`](operations/getters/get_environment.md)
- [`get_bgp_neighbors`](operations/getters/get_bgp_neighbors.md)
- [`ping`](operations/diagnostics/ping.md)
- [`traceroute`](operations/diagnostics/traceroute.md)

## What each library can support today

This table shows which inputs and outputs an implementation that calls each library can provide without extra code. "N" is NAPALM, "S" is Scrapli Config. IOS is the NAPALM `ios` driver and the Scrapli Config `cisco_iosxe` platform. Sources: the drivers in [NAPALM](https://github.com/napalm-automation/napalm/tree/develop/napalm), the NAPALM [support matrix](https://github.com/napalm-automation/napalm/blob/develop/docs/support/index.rst), and the platforms in [Scrapli Config](https://github.com/scrapli/scrapli_cfg/tree/main/scrapli_cfg/platform/core).

| Operation and field | EOS | Junos | IOS | IOS-XR | NX-OS |
|---|---|---|---|---|---|
| `load_config` merge and replace | N, S | N, S | N, S | N, S | N, S |
| `diff_config.device_diff`, replace | N, S | N, S | N, S | N, S | N, S |
| `diff_config.device_diff`, merge | N, S | N, S | N, S | N (computed on the client by the XML driver), S | N (computed on the client) |
| `diff_config.unified_diff`, `additions`, `subtractions` | S, replace only | S, replace only | S, replace only | S, replace only | S, replace only |
| `commit_config.message` | none | N | none | N (XML driver) | none |
| `commit_config.revert_in` | N | N (multiples of 60, Junos 14.1 or later) | N (multiples of 60, from 60 to 7200, needs `archive`) | none | none |
| `commit_config.save=False` | none | not applicable | none | not applicable | none |
| `discard_config` | N, S | N, S | N, S | N, S | N, S |
| `confirm_commit`, `get_commit_status` | N | N | N | none | none |
| `rollback_config` | N (emulated) | N | N | N | N |
| `get_config` running | N, S | N, S | N, S | N, S | N, S |
| `get_config` startup | N, S | not applicable | N, S | not applicable | N, S |
| `get_config` candidate | N | N | none | N | none |
| `get_config.sanitized` | N | not verified | not verified | not verified (the NETCONF driver raises `NotImplementedError`) | not verified |
| `get_config.clean` | S | S | S | S | S |

A "none" does not mean the platform cannot do it. It means that an implementation must add the code or raise `UnsupportedInput`.

## What each NAPALM driver provides for the getters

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
