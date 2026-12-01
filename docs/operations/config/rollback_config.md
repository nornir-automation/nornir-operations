# `rollback_config`

An engineer runs `rollback_config` to undo the last commit. When a commit waits for confirmation, `rollback_config` cancels it right away instead of waiting for the device to revert it.

Python classes: `nornir_operations.config.RollbackConfig`, `RollbackConfigInput`, `RollbackConfigOutput`.

```python
from nornir_operations.config import RollbackConfig

nr.run_operation(RollbackConfig).result()
```

## Input

No fields.

## Output

| Field | Type | Meaning |
|---|---|---|
| `cancelled_pending_commit` | `bool` | `True` when a commit waited for confirmation and was cancelled, instead of a rollback of the last confirmed commit. |

## Errors

- `RollbackConfigError`: there is nothing to restore, or the device rejected the rollback. `device_output` holds what the device returned.

## Requirements for an implementation

An implementation must:

- Cancel the pending commit when one waits for confirmation. Otherwise, restore the configuration from before the last commit.
- Document what "the last commit" means for its platform. For example, NAPALM on EOS restores a copy of the startup configuration taken before its own last commit, so it is correct only when every change went through NAPALM ([`docs/support/eos.rst`](https://github.com/napalm-automation/napalm/blob/develop/docs/support/eos.rst)).
- Raise `RollbackConfigError` when there is nothing to restore or the device rejects the rollback.
- Set `Result.changed` to `True`.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `rollback()`, which follows the same rule for a pending commit.
- Scrapli Config: no equivalent.

See the [design document](../../design/config-operations.md#6-rollback_config).
