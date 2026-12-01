# `confirm_commit`

An engineer runs `confirm_commit` after a [`commit_config`](commit_config.md) with `revert_in`, once they have checked that the device still works and is still reachable. The device then keeps the change instead of reverting it.

Python classes: `nornir_operations.config.ConfirmCommit`, `ConfirmCommitInput`, `ConfirmCommitOutput`.

```python
from nornir_operations.config import ConfirmCommit

nr.run_operation(ConfirmCommit).result()
```

## Input

No fields.

## Output

| Field | Type | Meaning |
|---|---|---|
| `saved` | `bool` | `True` when the running configuration was copied to startup after the confirmation. |

## Errors

- `NoPendingCommit`: no commit waits for confirmation.

## Requirements for an implementation

An implementation must:

- Raise `NoPendingCommit` when no commit waits for confirmation.
- Copy the running configuration to startup when the `commit_config` call had `save=True` and the platform has a startup configuration.
- Set `Result.changed` to `False`, because the running configuration does not change.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `confirm_commit()`, supported by the EOS, IOS and Junos drivers.
- Scrapli Config: no equivalent.

See the [design document](../../design/config-operations.md#5-confirm_commit).
