# `commit_config`

An engineer runs `commit_config` to apply the candidate loaded with [`load_config`](load_config.md). With `revert_in`, the device reverts the commit after that many seconds unless the engineer runs [`confirm_commit`](confirm_commit.md) first. This protects against a change that cuts the engineer's access to the device.

Python classes: `nornir_operations.config.CommitConfig`, `CommitConfigInput`, `CommitConfigOutput`.

```python
from nornir_operations.config import CommitConfig, CommitConfigInput

nr.run_operation(CommitConfig, CommitConfigInput(message="CHG-1234", revert_in=300)).result()
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `message` | `str \| None` | `None` | A comment stored with the commit on the device. |
| `revert_in` | `int \| None` | `None` | Seconds after which the device reverts the commit unless `confirm_commit` runs. A whole number greater than 0. Strings such as `"60"`, booleans and floats are rejected. |
| `save` | `bool` | `True` | Copy the running configuration to the startup configuration after the commit. |

## Output

| Field | Type | Meaning |
|---|---|---|
| `pending_confirmation` | `bool` | `True` when the commit waits for confirmation. |
| `saved` | `bool` | `True` when the running configuration was copied to startup. |

## Errors

- `NoCandidateLoaded`: no candidate is loaded on the connection.
- `PendingCommitExists`: a commit already waits for confirmation. Run `confirm_commit` or [`rollback_config`](rollback_config.md) first.
- `UnsupportedInput`: the implementation cannot store `message`, cannot revert a commit, or cannot use the exact `revert_in` value. `field` names the input.
- `CommitConfigError`: the device rejected the commit. `device_output` holds what the device returned.

## Requirements for an implementation

An implementation must:

- Raise `NoCandidateLoaded` when no candidate is loaded.
- Raise `PendingCommitExists` when a commit already waits for confirmation.
- Raise `UnsupportedInput` when it cannot store `message`, cannot revert a commit, or cannot use the exact `revert_in` value given. For example, NAPALM on IOS and Junos accepts only multiples of 60. It never rounds the value and never ignores an input.
- Not save to startup while the commit waits for confirmation, so that a reload also reverts the change. `saved` is then `False`.
- Clear the candidate after it attempts the commit, whether the commit succeeds or the device rejects it. When it raises `NoCandidateLoaded`, `PendingCommitExists` or `UnsupportedInput`, it has not attempted the commit and leaves the candidate loaded, so the caller can run `commit_config` again with other inputs.
- Raise `CommitConfigError` when the device rejects the commit, after it restores the previous configuration where the platform allows it.
- Set `Result.changed` to `True`.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `commit_config(message="", revert_in=None)`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/base.py). NAPALM uses seconds for `revert_in` on EOS, and minutes in multiples of 60 on IOS and Junos. This Operation uses seconds on every platform.
- Scrapli Config: `commit_config(source="running")`. It has no message and no revert timer, and always copies running to startup on IOS-XE, NX-OS and EOS.

See the [design document](../../design/config-operations.md#3-commit_config).
