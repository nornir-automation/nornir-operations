# `diff_config`

An engineer runs `diff_config` after [`load_config`](load_config.md) to view what the candidate would change in the running configuration, before they decide to run [`commit_config`](commit_config.md) or [`discard_config`](discard_config.md).

Python classes: `nornir_operations.config.DiffConfig`, `DiffConfigInput`, `DiffConfigOutput`.

```python
from nornir_operations.config import DiffConfig

for host, multi_result in nr.run_operation(DiffConfig).result().items():
    print(host, multi_result[0].result.device_diff)
```

## Input

No fields.

## Output

| Field | Type | Meaning |
|---|---|---|
| `device_diff` | `str` | The diff as the device or the library reports it. Always present. The format depends on the platform. Empty when there is no change. |
| `unified_diff` | `str \| None` | A diff of the cleaned running configuration and the cleaned result of the change, in the format of Python's `difflib.unified_diff`. |
| `additions` | `list[str] \| None` | Lines the change adds. |
| `subtractions` | `list[str] \| None` | Lines the change removes. |
| `changed` | `bool` | `True` when the change modifies the running configuration. |

`unified_diff`, `additions` and `subtractions` are `None` when the implementation cannot compute them correctly for the loaded mode. For example, comparing a merge candidate with the whole running configuration gives a wrong result, so these fields are `None` for a merge in an implementation that compares that way.

## Errors

- `NoCandidateLoaded`: no candidate is loaded on the connection.

## Requirements for an implementation

An implementation must:

- Raise `NoCandidateLoaded` when no candidate is loaded.
- Fill `unified_diff`, `additions` and `subtractions` only when it can compute them correctly for the loaded mode. Otherwise they are `None`.
- Set `Result.changed` to `False` and `Result.diff` to `device_diff`.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `compare_config()` returns only a string, whose format differs by platform. It maps to `device_diff`.
- Scrapli Config: `diff_config()` returns the device diff and also computes a diff on the client, in [`scrapli_cfg/diff.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/diff.py). Scrapli Config compares the candidate with the whole running configuration, so its client diff is wrong for a merge, as its [documentation](https://github.com/scrapli/scrapli_cfg/blob/main/docs/user_guide/basic_usage.md) says. Its field named `unified_diff` holds the output of `difflib.Differ`, which is a different format from this Operation's `unified_diff`.

See the [design document](../../design/config-operations.md#2-diff_config).
