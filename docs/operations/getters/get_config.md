# `get_config`

An engineer runs `get_config` to read one configuration from each device: the running configuration, the startup configuration, or the candidate loaded with [`load_config`](../config/load_config.md). With `clean=True`, two reads of the same configuration can be compared, for example before and after a change. With `sanitized=True`, the configuration can be stored or shared without passwords and secrets.

Python classes: `nornir_operations.getters.GetConfig`, `GetConfigInput`, `GetConfigOutput`.

```python
from nornir_operations.getters import GetConfig, GetConfigInput

results = nr.run_operation(GetConfig, GetConfigInput(source="running", sanitized=True)).result()
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `source` | `"running"`, `"startup"` or `"candidate"` | `"running"` | The configuration to read. |
| `sanitized` | `bool` | `False` | Remove passwords and secrets. |
| `clean` | `bool` | `False` | Remove headers and timestamps that change on every read, so that two reads can be compared. |

## Output

| Field | Type | Meaning |
|---|---|---|
| `source` | `"running"`, `"startup"` or `"candidate"` | The configuration that was read. |
| `config` | `str` | The configuration text. |

## Errors

- `UnsupportedInput`: the platform has no such source, such as `startup` on Junos and IOS-XR, or the implementation cannot do `sanitized` or `clean`. `field` names the input.
- `NoCandidateLoaded`: `source="candidate"` and no candidate is loaded.

## Requirements for an implementation

An implementation must:

- Raise `UnsupportedInput` for a source the platform does not have, such as `startup` on Junos and IOS-XR, and for `sanitized` or `clean` when it cannot do them.
- Raise `NoCandidateLoaded` for `source="candidate"` when no candidate is loaded.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `get_config(retrieve="all", full=False, sanitized=False, format="text")`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/base.py), returns the running, startup and candidate configurations in one dictionary, with `""` for those it does not read. This Operation reads one source per call. `full` and `format` are not part of this Operation.
- Scrapli Config: `get_config(source="running")` for `running` and `startup`. `clean` matches the `clean_config()` method of each Scrapli Config platform.

See the [design document](../../design/config-operations.md#9-get_config).
