# Configuration workflows

This page shows three ways an engineer changes the configuration of a group of devices with the configuration Operations. Each example assumes a Nornir object `nr`, a package installed that implements the Operations for the platforms of the hosts, and the connection set with `core.operation_connection` in the Nornir configuration, or with `connection=` on each call. `rendered_config` is a function that returns the configuration of a host.

The examples pass the input models, such as `LoadConfigInput`, rather than dictionaries. Nornir also accepts a dictionary of the fields, but a type checker does not check the field names of a dictionary, and rejects a function that returns a dictionary for each host. With the input model, the type checker reports a misspelled or missing field before the code runs.

## Change the configuration with `configure`, after a dry run

The engineer first views the diff of every device without applying anything, then applies the change.

```python
from nornir import InitNornir

from nornir_operations.config import Configure, ConfigureInput

nr = InitNornir(config_file="config.yaml", dry_run=True)

# 1. Dry run: each device loads the candidate, reports the diff, then discards it.
results = nr.run_operation(Configure, lambda host: ConfigureInput(config=rendered_config(host), replace=True)).result()
for host, multi_result in results.items():
    print(host, multi_result[0].diff)

# 2. Apply the change.
nr.data.dry_run = False
results = nr.run_operation(Configure, lambda host: ConfigureInput(config=rendered_config(host), replace=True)).result()
```

A device without change reports an empty diff, and `configure` discards the candidate instead of committing it. See [`configure`](operations/config/configure.md).

## Review the diffs of all devices before any commit

The engineer loads the candidate on every device, views all the diffs, then commits everywhere or discards everywhere. This works because Nornir keeps the connections open between runs, and the candidate stays on each connection.

```python
from nornir_operations.config import (
    CommitConfig,
    CommitConfigInput,
    DiffConfig,
    DiscardConfig,
    LoadConfig,
    LoadConfigInput,
)

nr.run_operation(LoadConfig, lambda host: LoadConfigInput(config=rendered_config(host), replace=True)).result()

diffs = nr.run_operation(DiffConfig).result()
for host, multi_result in diffs.items():
    print(host, multi_result[0].result.device_diff)

if input("Commit? [y/N] ") == "y":
    nr.run_operation(CommitConfig, CommitConfigInput(message="CHG-1234")).result()
else:
    nr.run_operation(DiscardConfig).result()
```

If a candidate is already loaded on a device, `load_config` fails for that device with `CandidateAlreadyLoaded`. Run [`discard_config`](operations/config/discard_config.md) first to start from a clean state.

## Commit with a time limit, then confirm or roll back

The engineer commits a change that the devices revert after 5 minutes unless it is confirmed. This protects against a change that cuts access to a device.

```python
from nornir_operations.config import (
    CommitConfig,
    CommitConfigInput,
    ConfirmCommit,
    GetCommitStatus,
    LoadConfig,
    LoadConfigInput,
    RollbackConfig,
)

nr.run_operation(LoadConfig, lambda host: LoadConfigInput(config=rendered_config(host))).result()
nr.run_operation(CommitConfig, CommitConfigInput(revert_in=300)).result()

# Check that the devices still work and are still reachable, for example with getters.
if checks_pass():
    nr.run_operation(ConfirmCommit).result()
else:
    # Cancels the pending commit right away instead of waiting 5 minutes.
    nr.run_operation(RollbackConfig).result()

# Each device reports whether a commit still waits for confirmation.
nr.run_operation(GetCommitStatus).result()
```

An implementation that cannot revert a commit, or cannot use exactly 300 seconds, fails that host with `UnsupportedInput` and does not commit. The candidate stays loaded on that host, so the engineer can run `commit_config` again without `revert_in`, or run `discard_config`. See [`commit_config`](operations/config/commit_config.md).
