# Design: configuration management Operations

Status: draft, written on 2026-11-28, before any model is written.

## Summary

Network engineers who change device configuration with Nornir use one of two libraries today, NAPALM or Scrapli Config. They then have to learn two different sets of methods, return types and errors. The two libraries also behave differently on the same platform. For example, committing without loading a candidate first is rejected by Scrapli Config but runs on NAPALM.

This repository defines the configuration management Operations once: the name, the input model, the output model, the errors, and what an implementation must do. The implementations for NAPALM, Scrapli Config or any other library are written in other repositories.

Not decided yet: the behavior of `save` on platforms where a commit already persists across a reload, and whether the catalog provides a shared implementation of `configure`. See [Open questions](#open-questions).

## Goals

- Define nine Operations: eight in `nornir_operations.config` and one in `nornir_operations.getters`.
- Define the input and output models with Pydantic, as the [README](../../README.md) states.
- For each Operation, state what an implementation must do and when it must fail, so that callers get the same behavior on every platform.
- Show how each Operation maps to the NAPALM and Scrapli Config methods, and which platforms each library can support today.

## Non-goals

- No implementation for any platform or library in this repository.
- No configuration templating. The caller renders the configuration before calling `load_config`.
- No locking options, and no options that exist on only one platform, such as the EOS `clear_config_sessions` of Scrapli Config. They stay inside each implementation.

## How the Operations are run

An Operation, introduced in [Nornir 3.7.0b1](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0b1), is a subclass of `nornir.core.operations.Operation` with a `name`, an input model and an output model. An implementation is a task `def task(task: Task, params: Input) -> Output | Result[Output]`. It is registered for one `(operation, platform, connection)` key. `nr.run_operation(...)` runs, on each host, the task registered for the host's platform and connection. A host whose task returns another type fails with `OperationOutputError`. Source: `nornir/core/operations.py` in Nornir 3.7.0b1.

`run_operation` accepts the input as an instance of the input model, a dictionary of its fields, `None` for the defaults, or a function that receives the host and returns its input. Its type annotation is `InT | Mapping[str, Any] | Callable[[Host], InT] | None`, so a type checker does not check the field names of a dictionary, and rejects a function that returns a dictionary. Verified with ty and pyright. The examples in this repository pass the input model, for example `CommitConfigInput(message="CHG-1234", revert_in=300)` or `lambda host: LoadConfigInput(config=rendered_config(host))`, so that a type checker reports a misspelled or missing field before the code runs. Nornir validates a dictionary when the Operation runs, and raises `OperationInputError` for a field that is misspelled or not valid.

Both libraries keep the loaded candidate in the device or in the connection object:

- [NAPALM](https://github.com/napalm-automation/napalm) uses config sessions on EOS, the candidate database on Junos and IOS-XR, and a file on flash on IOS and NX-OS.
- [Scrapli Config](https://github.com/scrapli/scrapli_cfg) uses config sessions on EOS, a configuration session on IOS-XR, and a file on the device on IOS-XE, NX-OS and Junos.

Nornir keeps a host's connections open between runs. So a user can run `load_config` on all hosts, view the diffs with `diff_config`, then run `commit_config`, as three separate runs over the same connections. An implementation must keep the state of the candidate on the connection, not in the task.

## Terms

- **Candidate**: a configuration loaded on a device that is not applied yet.
- **Merge**: the candidate is added to the running configuration.
- **Replace**: the candidate becomes the whole running configuration.
- **Commit that waits for confirmation**: a commit that the device reverts after `revert_in` seconds unless `confirm_commit` runs first. NAPALM calls this "commit confirm".
- **Persistent commit**: a commit that remains after the device reloads, without a copy to the startup configuration. This is the case on Junos and IOS-XR.

## Errors

The package defines these exceptions in one module for the whole package, `nornir_operations.exceptions`, because both `config` and `getters` raise them. An implementation raises them, and Nornir marks the host as failed with the exception.

| Exception | Attributes | Raised when |
|---|---|---|
| `UnsupportedInput` | `field: str`, `reason: str` | The implementation cannot do what an input field asks, such as a `message`, a `revert_in` value, or a `source`. Any Operation can raise it, including future getters. |
| `NoCandidateLoaded` | none | `diff_config`, `commit_config`, or `get_config` with `source="candidate"`, runs and no candidate is loaded on the connection. |
| `CandidateAlreadyLoaded` | none | `load_config` or `configure` runs and a candidate is already loaded on the connection. |
| `NoPendingCommit` | none | `confirm_commit` runs and no commit waits for confirmation. |
| `PendingCommitExists` | none | `commit_config` runs while a commit waits for confirmation. |
| `DeviceRejectedError` | `device_output: str \| None` | Base class of the three errors below, so that a caller can handle every rejection by the device with one class. |
| `LoadConfigError`, `CommitConfigError`, `RollbackConfigError` | `device_output: str \| None` | The device rejects the action. |

All of them are subclasses of one base class, `NornirOperationsError`, which is a subclass of `nornir.core.exceptions.OperationError`. Nornir describes `OperationError` as the "Base class of the errors raised by Operations", and its constructor requires the name of the Operation (`OperationError.__init__(operation, message)` in `nornir/core/exceptions.py` of Nornir 3.7.0b1). So:

- A caller catches `OperationError` to handle the errors of Nornir and of this catalog together, or `NornirOperationsError` to handle only the errors of this catalog.
- Every exception requires `operation: str`, the name of the Operation that raises it, for example `UnsupportedInput(operation="commit_config", field="revert_in", reason="this platform reverts commits only in multiples of 60 seconds")`.

Every exception takes `operation` and its attributes as keyword arguments, and builds its message from them. A caller can therefore act on one field, for example run `commit_config` again without `revert_in` when `UnsupportedInput.field == "revert_in"`, or show the device output on its own.

Why: today NAPALM raises different exceptions for commit errors on each driver. EOS raises `CommitError`, IOS raises `ReplaceConfigException` or `MergeConfigException`, and Junos and IOS-XR pass through the exceptions of the underlying library. Sources: [`napalm/base/exceptions.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/exceptions.py) and the drivers. Scrapli Config raises one exception class for each method, such as `LoadConfigError` and `CommitConfigError`, but only from `raise_for_status()`. Source: [`scrapli_cfg/exceptions.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/exceptions.py).

An implementation must never ignore an input field that it cannot honor. It raises `UnsupportedInput`.

## Operations in `nornir_operations.config`

The order below follows the steps of a change: load, view the diff, commit or discard, then confirm or roll back.

### 1. `load_config`

Loads a candidate on the device without applying it.

Input `LoadConfigInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `config` | `str` | required | The configuration text, already rendered. An empty or blank text is rejected before any host runs, because with `replace=True` it would erase the device configuration. |
| `replace` | `bool` | `False` | `False` merges the candidate, `True` replaces the whole configuration. |

Output `LoadConfigOutput`:

| Field | Type | Meaning |
|---|---|---|
| `replace` | `bool` | The mode of the loaded candidate. |

An implementation must:

- Raise `CandidateAlreadyLoaded` when a candidate is already loaded on the connection. The caller runs `discard_config` first.
- Raise `LoadConfigError` when the device rejects the configuration during loading. Some platforms check the configuration only at commit; on those, loading succeeds and the error comes from `commit_config`.
- Set `Result.changed` to `False`, because the running configuration does not change.

Why a second load fails: the two libraries do different things today. On Junos, EOS and IOS-XR, a second load adds to the candidate in both libraries. On IOS and NX-OS replace, it overwrites the file. With Scrapli Config on Junos, it appends lines to the file. Failing is the only behavior that every implementation can provide.

How it maps:

- NAPALM: `load_replace_candidate(config=...)` and `load_merge_candidate(config=...)` in [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/base.py). NAPALM also accepts `filename`; here the caller reads the file.
- Scrapli Config: `load_config(config, replace=False)` in [`scrapli_cfg/platform/base/sync_platform.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/platform/base/sync_platform.py).

### 2. `diff_config`

Compares the loaded candidate with the running configuration.

Input `DiffConfigInput`: no fields.

Output `DiffConfigOutput`:

| Field | Type | Meaning |
|---|---|---|
| `device_diff` | `str` | The diff as the device or the library reports it. Required. The format depends on the platform. Empty when there is no change. |
| `unified_diff` | `str \| None` | A diff of the cleaned running configuration and the cleaned result of the change, in the format of Python's `difflib.unified_diff`. |
| `additions` | `list[str] \| None` | Lines the change adds. |
| `subtractions` | `list[str] \| None` | Lines the change removes. |
| `changed` | `bool` | `True` when the change modifies the running configuration. |

An implementation must:

- Raise `NoCandidateLoaded` when no candidate is loaded.
- Fill `unified_diff`, `additions` and `subtractions` only when it can compute them correctly for the loaded mode. Otherwise they are `None`.
- Set `Result.changed` to `False` and `Result.diff` to `device_diff`.

Why `device_diff` is always present and the other fields are optional: NAPALM `compare_config()` returns only a string, and its format differs by platform. Scrapli Config `diff_config()` returns the device diff and also computes a diff on the client (`unified_diff`, `side_by_side_diff`, `additions`, `subtractions`), in [`scrapli_cfg/diff.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/diff.py). Scrapli Config computes that client diff by comparing the candidate with the whole running configuration, so it is wrong for a merge. Its documentation says so, in [`docs/user_guide/basic_usage.md`](https://github.com/scrapli/scrapli_cfg/blob/main/docs/user_guide/basic_usage.md).

The side-by-side diff of Scrapli Config is left out, because it is a display format of the same data.

### 3. `commit_config`

Applies the loaded candidate.

Input `CommitConfigInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `message` | `str \| None` | `None` | A comment stored with the commit on the device. |
| `revert_in` | `int \| None` | `None` | Seconds after which the device reverts the commit unless `confirm_commit` runs. A whole number greater than 0; strings such as `"60"`, booleans and floats are rejected. |
| `save` | `bool` | `True` | Copy the running configuration to the startup configuration after the commit. |

Output `CommitConfigOutput`:

| Field | Type | Meaning |
|---|---|---|
| `pending_confirmation` | `bool` | `True` when the commit waits for confirmation. |
| `saved` | `bool` | `True` when the running configuration was copied to startup. |

An implementation must:

- Raise `NoCandidateLoaded` when no candidate is loaded.
- Raise `PendingCommitExists` when a commit already waits for confirmation.
- Raise `UnsupportedInput` when it cannot store `message`, cannot revert a commit, or cannot use the exact `revert_in` value given. For example, NAPALM on IOS and Junos accepts only multiples of 60.
- Not save to startup while the commit waits for confirmation, so that a reload also reverts the change. `saved` is then `False`.
- Clear the candidate after it attempts the commit, whether the commit succeeds or the device rejects it. When it raises `NoCandidateLoaded`, `PendingCommitExists` or `UnsupportedInput`, it has not attempted the commit and leaves the candidate loaded, so the caller can run `commit_config` again with other inputs.
- Raise `CommitConfigError` when the device rejects the commit, after it restores the previous configuration where the platform allows it.
- Set `Result.changed` to `True`.

Why seconds: NAPALM uses seconds on EOS and minutes, as multiples of 60, on IOS and Junos. Source: the EOS, IOS and Junos drivers in [NAPALM](https://github.com/napalm-automation/napalm/tree/develop/napalm). One unit lets a caller use the same input on every platform; an implementation that cannot honor the value fails instead of rounding it.

Why `save` exists: both libraries always copy running to startup on EOS, IOS and NX-OS, except NAPALM during a commit that waits for confirmation. Scrapli Config accepts a `source` argument in `commit_config`, but it only checks the value and does not use it. Source: the platform files under [`scrapli_cfg/platform/core`](https://github.com/scrapli/scrapli_cfg/tree/main/scrapli_cfg/platform/core).

How it maps:

- NAPALM: `commit_config(message="", revert_in=None)`.
- Scrapli Config: `commit_config(source="running")`. No message, no revert timer.

### 4. `discard_config`

Removes the loaded candidate without applying it.

Input `DiscardConfigInput`: no fields.

Output `DiscardConfigOutput`:

| Field | Type | Meaning |
|---|---|---|
| `discarded` | `bool` | `False` when no candidate was loaded. This is not an error. |

An implementation must remove the candidate from the device, including any file it copied to the device. It sets `Result.changed` to `False`.

How it maps: NAPALM `discard_config()` and Scrapli Config `abort_config()`. Scrapli Config raises when no candidate is loaded; here it is not an error, so that a caller can always run `discard_config` to start from a clean state.

### 5. `confirm_commit`

Confirms a commit that waits for confirmation, so the device keeps it.

Input `ConfirmCommitInput`: no fields.

Output `ConfirmCommitOutput`:

| Field | Type | Meaning |
|---|---|---|
| `saved` | `bool` | `True` when the running configuration was copied to startup after the confirmation. |

An implementation must:

- Raise `NoPendingCommit` when no commit waits for confirmation.
- Copy the running configuration to startup when the `commit_config` call had `save=True` and the platform has a startup configuration.
- Set `Result.changed` to `False`, because the running configuration does not change.

How it maps: NAPALM `confirm_commit()`. Scrapli Config has no equivalent.

### 6. `rollback_config`

Restores the configuration that was in place before the last commit.

Input `RollbackConfigInput`: no fields.

Output `RollbackConfigOutput`:

| Field | Type | Meaning |
|---|---|---|
| `cancelled_pending_commit` | `bool` | `True` when a commit waited for confirmation and was cancelled, instead of a rollback of the last confirmed commit. |

An implementation must:

- Cancel the pending commit when one waits for confirmation. Otherwise, restore the configuration from before the last commit.
- Document what "the last commit" means for its platform. For example, NAPALM on EOS restores a copy of the startup configuration taken before its own last commit, so it is correct only when every change went through NAPALM ([`docs/support/eos.rst`](https://github.com/napalm-automation/napalm/blob/develop/docs/support/eos.rst)).
- Raise `RollbackConfigError` when there is nothing to restore or the device rejects the rollback.
- Set `Result.changed` to `True`.

How it maps: NAPALM `rollback()`, which follows the same rule for a pending commit. Scrapli Config has no equivalent.

### 7. `get_commit_status`

Reports whether a commit waits for confirmation.

Input `GetCommitStatusInput`: no fields.

Output `GetCommitStatusOutput`:

| Field | Type | Meaning |
|---|---|---|
| `pending_confirmation` | `bool` | `True` when a commit waits for confirmation. |
| `revert_in` | `int \| None` | Seconds left before the device reverts the commit, when the device reports it. |

How it maps: NAPALM `has_pending_commit()`, which returns only the boolean. Scrapli Config has no equivalent. It is not known from the sources whether each platform reports the time left.

### 8. `configure`

Runs a full change in one call: load, diff, then commit or discard. This is the Operation most users need.

Input `ConfigureInput`: the fields of `LoadConfigInput` and `CommitConfigInput`.

Output `ConfigureOutput`:

| Field | Type | Meaning |
|---|---|---|
| `diff` | `DiffConfigOutput` | The diff of the candidate. |
| `committed` | `bool` | `True` when the candidate was committed. |
| `pending_confirmation` | `bool` | `True` when the commit waits for confirmation. |
| `saved` | `bool` | `True` when the running configuration was copied to startup. |

An implementation must:

- Raise `CandidateAlreadyLoaded` when a candidate is already loaded, as `load_config` does.
- Discard the candidate instead of committing when `task.is_dry_run()` is `True`, or when the diff is empty.
- When a step after the load fails, discard the candidate that `configure` loaded, then raise the error of that step. When the load itself fails, for example with `CandidateAlreadyLoaded`, leave any candidate that was loaded before `configure` ran in place.
- Set `Result.diff` to `diff.device_diff` and `Result.changed` to `diff.changed`, also on a dry run.

How it maps: the [`napalm_configure`](https://github.com/nornir-automation/nornir_napalm/blob/main/nornir_napalm/plugins/tasks/napalm_configure.py) task of `nornir_napalm` does the same sequence, follows `dry_run`, and sets `changed` from the length of the diff, also on a dry run. Neither library has a single method for it. `nornir_scrapli` provides separate tasks (`cfg_load_config`, `cfg_diff_config`, `cfg_commit_config`, `cfg_abort_config`) in [`nornir_scrapli/tasks/cfg`](https://github.com/scrapli/nornir_scrapli/tree/main/nornir_scrapli/tasks/cfg).

## Operation in `nornir_operations.getters`

### 9. `get_config`

Reads one configuration from the device. It is a getter because it does not change the device.

Input `GetConfigInput`:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `source` | `Literal["running", "startup", "candidate"]` | `"running"` | The configuration to read. |
| `sanitized` | `bool` | `False` | Remove passwords and secrets. |
| `clean` | `bool` | `False` | Remove headers and timestamps that change on every read, so that two reads can be compared. |

Output `GetConfigOutput`:

| Field | Type | Meaning |
|---|---|---|
| `source` | `str` | The configuration that was read. |
| `config` | `str` | The configuration text. |

An implementation must:

- Raise `UnsupportedInput` for a source the platform does not have, such as `startup` on Junos and IOS-XR, and for `sanitized` or `clean` when it cannot do them.
- Raise `NoCandidateLoaded` for `source="candidate"` when no candidate is loaded.

How it maps:

- NAPALM: `get_config(retrieve="all", full=False, sanitized=False, format="text")` returns the running, startup and candidate configurations in one dictionary, with `""` for those it does not read. Here one call reads one source. `full` (include default values, such as `show running-config all` on IOS) and `format` are left out; see [Open questions](#open-questions).
- Scrapli Config: `get_config(source="running")` for `running` and `startup`. `clean` comes from the `clean_config()` method of each Scrapli Config platform.

## What each library can support today

This table shows which inputs and outputs an implementation that calls each library can provide without extra code. "N" is NAPALM, "S" is Scrapli Config. IOS is the NAPALM `ios` driver and the Scrapli Config `cisco_iosxe` platform. Sources: the drivers in [NAPALM](https://github.com/napalm-automation/napalm/tree/develop/napalm), the NAPALM [support matrix](https://github.com/napalm-automation/napalm/blob/develop/docs/support/index.rst), and the platforms in [Scrapli Config](https://github.com/scrapli/scrapli_cfg/tree/main/scrapli_cfg/platform/core).

| Operation and field | EOS | Junos | IOS | IOS-XR | NX-OS |
|---|---|---|---|---|---|
| `load_config` merge and replace | N, S | N, S | N, S | N, S | N, S |
| `diff_config.device_diff`, replace | N, S | N, S | N, S | N, S | N, S |
| `diff_config.device_diff`, merge | N, S | N, S | N, S | N (computed on the client by the XML driver), S | N (computed on the client) |
| `diff_config.unified_diff`, `additions`, `subtractions` | S, replace only | S, replace only | S, replace only | S, replace only | S, replace only |
| `commit_config.message` | none | N | none | N (XML driver) | none |
| `commit_config.revert_in` | N | N (multiples of 60, Junos 14.1 or later) | N (multiples of 60, from 60 to 7200, needs `archive`) | none | none |
| `commit_config.save=False` | none | not applicable | none | not applicable | none |
| `discard_config` | N, S | N, S | N, S | N, S | N, S |
| `confirm_commit`, `get_commit_status` | N | N | N | none | none |
| `rollback_config` | N (emulated) | N | N | N | N |
| `get_config` running | N, S | N, S | N, S | N, S | N, S |
| `get_config` startup | N, S | not applicable | N, S | not applicable | N, S |
| `get_config` candidate | N | N | none | N | none |
| `get_config.sanitized` | N | not verified | not verified | not verified (the NETCONF driver raises `NotImplementedError`) | not verified |
| `get_config.clean` | S | S | S | S | S |

A "none" does not mean the platform cannot do it. It means that an implementation must add the code or raise `UnsupportedInput`. For example, pyIOSXR supports a confirmed commit of 30 to 300 seconds, but the NAPALM IOS-XR driver raises `NotImplementedError` for `revert_in`.

## Left out on purpose

- **`render_substituted_config` of Scrapli Config.** It copies sections that match a regular expression from the running configuration into a template, so a full replace keeps sections owned by the device, such as interfaces. It only needs the running configuration, so it does not depend on the platform. It can be a plain function in this package that takes the output of `get_config`. Source: [`scrapli_cfg/platform/base/base_platform.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/platform/base/base_platform.py).
- **`load_template` of NAPALM.** The caller renders templates before calling `load_config`.
- **`get_version` of Scrapli Config.** It belongs with the facts getter.
- **`compliance_report` of NAPALM.** It validates getter output and does not touch the configuration.
- **Timing data from Scrapli Config responses** (`start_time`, `finish_time`, `elapsed_time`). Nornir records the run of each task.

## Approaches considered

- **Separate steps plus `configure` (chosen).** `configure` covers the common case. The separate steps cover review workflows, such as loading on all hosts, viewing the diffs, then committing. This needs the most work from each implementation.
- **Only `configure`, `rollback_config` and `confirm_commit`.** Least work, but a user cannot view the diffs of all hosts before committing on any of them.
- **Only the separate steps.** Mirrors both libraries, but every user writes the load, diff, commit sequence.

## Proposals made while writing this document

These were not discussed and can be changed:

- `discard_config` does not fail when no candidate is loaded.
- `confirm_commit` saves to startup when the `commit_config` call had `save=True`.
- `diff_config.unified_diff` uses the format of `difflib.unified_diff`, not the `difflib.Differ` output that Scrapli Config calls `unified_diff`.
- The error classes listed in [Errors](#errors), in a module for the whole package, with attributes a program can read. The base class is a subclass of Nornir's `OperationError`; this was decided in the discussion.
- `load_config` rejects an empty or blank `config`.
- `commit_config` rejects a `revert_in` that is not a whole number, such as `True` or `"60"`, which Pydantic would otherwise convert to `1` and `60`.
- `commit_config` leaves the candidate loaded when it fails before it attempts the commit, so the caller can retry with other inputs.
- `configure` discards only a candidate it loaded itself, and never one that was loaded before it ran.
- `DeviceRejectedError` as the base class of `LoadConfigError`, `CommitConfigError` and `RollbackConfigError`.
- `get_config` reads one source per call.

## Open questions

- **`save=False` on Junos and IOS-XR.** A commit persists there. Should `save=False` raise `UnsupportedInput`, or be accepted with `saved=False`?
- **Shared implementation of `configure`.** The package could provide a task that calls the `load_config`, `diff_config`, `commit_config` and `discard_config` tasks registered for the same platform and connection. Each library would then implement only the separate steps. Is this wanted in this repository?
- **`full` and `format` in `get_config`.** NAPALM supports both. Should they be added?

## Left to the builder

- Pydantic model settings, such as rejecting unknown fields and making the models immutable.
- The module layout inside `nornir_operations.config` and `nornir_operations.getters`.
- Tests that check each model, each default, and that each Operation is registered under its name.

## Documentation to write

- A page for each Operation: what the user does with it, its input and output fields, the errors, and the requirements for an implementation.
- A page for implementers: how to register a task for a platform and connection, how to report unsupported inputs, and the table in [What each library can support today](#what-each-library-can-support-today).
- Examples of three workflows: a change with `configure` and a dry run; review before commit with the separate steps; a commit that waits for confirmation, then `confirm_commit` or `rollback_config`.
- An update of the README to list the Operations.

## Sources

- Nornir 3.7.0b1: [release](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0b1), `nornir/core/operations.py`.
- NAPALM, branch `develop` at commit `691d5a7`: [`napalm/base/base.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/base.py), [`napalm/base/exceptions.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/exceptions.py), [`napalm/base/models.py`](https://github.com/napalm-automation/napalm/blob/develop/napalm/base/models.py), [`docs/support/index.rst`](https://github.com/napalm-automation/napalm/blob/develop/docs/support/index.rst), drivers [`eos`](https://github.com/napalm-automation/napalm/tree/develop/napalm/eos), [`ios`](https://github.com/napalm-automation/napalm/tree/develop/napalm/ios), [`iosxr`](https://github.com/napalm-automation/napalm/tree/develop/napalm/iosxr), [`iosxr_netconf`](https://github.com/napalm-automation/napalm/tree/develop/napalm/iosxr_netconf), [`junos`](https://github.com/napalm-automation/napalm/tree/develop/napalm/junos), [`nxos`](https://github.com/napalm-automation/napalm/tree/develop/napalm/nxos), [`nxos_ssh`](https://github.com/napalm-automation/napalm/tree/develop/napalm/nxos_ssh).
- Scrapli Config, branch `main` at commit `f146eeb`: [`platform/base`](https://github.com/scrapli/scrapli_cfg/tree/main/scrapli_cfg/platform/base), [`platform/core`](https://github.com/scrapli/scrapli_cfg/tree/main/scrapli_cfg/platform/core), [`diff.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/diff.py), [`response.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/response.py), [`exceptions.py`](https://github.com/scrapli/scrapli_cfg/blob/main/scrapli_cfg/exceptions.py), [`docs/user_guide/basic_usage.md`](https://github.com/scrapli/scrapli_cfg/blob/main/docs/user_guide/basic_usage.md).
- nornir_napalm, branch `main` at commit `82bd1da`: [`napalm_configure.py`](https://github.com/nornir-automation/nornir_napalm/blob/main/nornir_napalm/plugins/tasks/napalm_configure.py).
- nornir_scrapli, branch `main` at commit `814184e`: [`tasks/cfg`](https://github.com/scrapli/nornir_scrapli/tree/main/nornir_scrapli/tasks/cfg).
