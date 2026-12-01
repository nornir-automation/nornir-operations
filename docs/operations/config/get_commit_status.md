# `get_commit_status`

An engineer runs `get_commit_status` to find out whether a commit waits for confirmation on each device, for example before they run [`confirm_commit`](confirm_commit.md) or [`rollback_config`](rollback_config.md), or before a new [`commit_config`](commit_config.md).

Python classes: `nornir_operations.config.GetCommitStatus`, `GetCommitStatusInput`, `GetCommitStatusOutput`.

```python
from nornir_operations.config import GetCommitStatus

nr.run_operation(GetCommitStatus).result()
```

## Input

No fields.

## Output

| Field | Type | Meaning |
|---|---|---|
| `pending_confirmation` | `bool` | `True` when a commit waits for confirmation. |
| `revert_in` | `int \| None` | Seconds left before the device reverts the commit, when the device reports it. `0` or more. |

## Errors

No error is specific to this Operation.

## Requirements for an implementation

An implementation must:

- Return `revert_in=None` when the device does not report the time left.
- Set `Result.changed` to `False`.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `has_pending_commit()`, which returns only the boolean.
- Scrapli Config: no equivalent.

It is not known from the sources whether each platform reports the time left. See the [design document](../../design/config-operations.md#7-get_commit_status).
