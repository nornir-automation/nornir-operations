# `discard_config`

An engineer runs `discard_config` to remove a candidate loaded with [`load_config`](load_config.md) without applying it, for example after [`diff_config`](diff_config.md) shows an unwanted change. It does not fail when no candidate is loaded, so the engineer can run it at any time to start from a clean state.

Python classes: `nornir_operations.config.DiscardConfig`, `DiscardConfigInput`, `DiscardConfigOutput`.

```python
from nornir_operations.config import DiscardConfig

nr.run_operation(DiscardConfig).result()
```

## Input

No fields.

## Output

| Field | Type | Meaning |
|---|---|---|
| `discarded` | `bool` | `False` when no candidate was loaded. This is not an error. |

## Errors

No error is specific to this Operation. An implementation may raise other errors of `nornir_operations.exceptions` when the device fails.

## Requirements for an implementation

An implementation must:

- Remove the candidate from the device, including any file it copied to the device.
- Return `discarded=False`, without an error, when no candidate is loaded.
- Set `Result.changed` to `False`.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `discard_config()`.
- Scrapli Config: `abort_config()`, which raises an error when no candidate is loaded.

See the [design document](../../design/config-operations.md#4-discard_config).
