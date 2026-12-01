# `configure`

An engineer runs `configure` to make a full change in one call: the configuration is loaded as a candidate, compared with the running configuration, then committed. With Nornir's `dry_run`, the engineer views the diff of every device and nothing is applied. Most changes only need this Operation. For a review of the diffs of all devices before any commit, use the separate steps described in [the workflows](../../workflows.md).

Python classes: `nornir_operations.config.Configure`, `ConfigureInput`, `ConfigureOutput`.

```python
from nornir_operations.config import Configure, ConfigureInput

results = nr.run_operation(Configure, ConfigureInput(config=rendered_config, replace=True)).result()
for host, multi_result in results.items():
    print(host, multi_result[0].diff)
```

## Input

The fields of [`load_config`](load_config.md) and [`commit_config`](commit_config.md), with the same defaults and the same validation:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `config` | `str` | required | The configuration text, already rendered. An empty or blank text is rejected. |
| `replace` | `bool` | `False` | `False` merges the candidate, `True` replaces the whole running configuration. |
| `message` | `str \| None` | `None` | A comment stored with the commit on the device. |
| `revert_in` | `int \| None` | `None` | Seconds after which the device reverts the commit unless [`confirm_commit`](confirm_commit.md) runs. A whole number greater than 0. |
| `save` | `bool` | `True` | Copy the running configuration to startup after the commit. |

## Output

| Field | Type | Meaning |
|---|---|---|
| `diff` | `DiffConfigOutput` | The diff of the candidate, as [`diff_config`](diff_config.md) returns it. |
| `committed` | `bool` | `True` when the candidate was committed. |
| `pending_confirmation` | `bool` | `True` when the commit waits for confirmation. |
| `saved` | `bool` | `True` when the running configuration was copied to startup. |

`Result.diff` holds `diff.device_diff`, and `Result.changed` holds `diff.changed`, also on a dry run.

## Errors

The errors of `load_config`, `diff_config` and `commit_config`:

- `CandidateAlreadyLoaded`: a candidate is already loaded on the connection. Run [`discard_config`](discard_config.md) first.
- `LoadConfigError`, `CommitConfigError`: the device rejected the configuration or the commit.
- `PendingCommitExists`: a commit already waits for confirmation.
- `UnsupportedInput`: the implementation cannot honor an input field.

## Requirements for an implementation

An implementation must:

- Raise `CandidateAlreadyLoaded` when a candidate is already loaded, as `load_config` does.
- Discard the candidate instead of committing when `task.is_dry_run()` is `True`, or when the diff is empty.
- When a step after the load fails, discard the candidate that `configure` loaded, then raise the error of that step. When the load itself fails, for example with `CandidateAlreadyLoaded`, leave any candidate that was loaded before `configure` ran in place.
- Set `Result.diff` to `diff.device_diff` and `Result.changed` to `diff.changed`, also on a dry run.
- Follow the requirements of `load_config`, `diff_config` and `commit_config` for each step.

## Equivalent in NAPALM and Scrapli Config

- The [`napalm_configure`](https://github.com/nornir-automation/nornir_napalm/blob/main/nornir_napalm/plugins/tasks/napalm_configure.py) task of `nornir_napalm` runs the same sequence, follows `dry_run`, and sets `changed` from the length of the diff, also on a dry run.
- Neither NAPALM nor Scrapli Config has a single method for it. `nornir_scrapli` provides separate tasks in [`nornir_scrapli/tasks/cfg`](https://github.com/scrapli/nornir_scrapli/tree/main/nornir_scrapli/tasks/cfg).

See the [design document](../../design/config-operations.md#8-configure).
