# `load_config`

An engineer runs `load_config` to place a configuration on the device as a candidate, without applying it. They then view the change with [`diff_config`](diff_config.md), and apply it with [`commit_config`](commit_config.md) or remove it with [`discard_config`](discard_config.md). The candidate stays on the connection between runs, so the three steps can be separate runs over the same Nornir object.

Python classes: `nornir_operations.config.LoadConfig`, `LoadConfigInput`, `LoadConfigOutput`.

```python
from nornir_operations.config import LoadConfig, LoadConfigInput

results = nr.run_operation(LoadConfig, LoadConfigInput(config=rendered_config, replace=True)).result()
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `config` | `str` | required | The configuration text, already rendered. An empty or blank text is rejected before any host runs, because with `replace=True` it would erase the device configuration. |
| `replace` | `bool` | `False` | `False` merges the candidate into the running configuration. `True` replaces the whole running configuration. |

An unknown field, such as a misspelled `replce`, is rejected with `OperationInputError`.

## Output

| Field | Type | Meaning |
|---|---|---|
| `replace` | `bool` | The mode of the loaded candidate. |

## Errors

- `CandidateAlreadyLoaded`: a candidate is already loaded on the connection. Run `discard_config` first.
- `LoadConfigError`: the device rejected the configuration during loading. `device_output` holds what the device returned.
- `UnsupportedInput`: the implementation cannot load in the requested mode.

All errors are in `nornir_operations.exceptions`.

## Requirements for an implementation

An implementation must:

- Raise `CandidateAlreadyLoaded` when a candidate is already loaded on the connection. The caller runs `discard_config` first.
- Raise `LoadConfigError` when the device rejects the configuration during loading. Some platforms check the configuration only at commit; on those, loading succeeds and the error comes from `commit_config`.
- Set `Result.changed` to `False`, because the running configuration does not change.
- Keep the state of the candidate on the connection, not in the task.

## Equivalent in NAPALM and Scrapli Config

- NAPALM: `load_replace_candidate(config=...)` and `load_merge_candidate(config=...)`, in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/base.py). NAPALM also accepts `filename`; with this Operation, the caller reads the file.
- Scrapli Config: `load_config(config, replace=False)`, in [`scrapli_cfg/platform/base/sync_platform.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/platform/base/sync_platform.py).

On a second load before a commit or a discard, both libraries add to the candidate on some platforms and overwrite it on others. This Operation fails instead, the same way on every platform. See the [design document](../../design/config-operations.md#1-load_config).
