# Implementing the configuration Operations

This repository defines the Operations: their names, input and output models, and errors. The tasks that run them on a platform are written in other packages, for example a package that calls NAPALM or Scrapli Config. This page describes what such a package must do.

The reasons behind each rule are in the [design document](design/config-operations.md).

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
