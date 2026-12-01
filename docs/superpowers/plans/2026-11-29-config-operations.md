# Configuration Management Operations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Define the nine configuration management Operations (names, Pydantic input and output models, errors) and their user and implementer documentation, with no device implementation.

**Architecture:** One shared base model and one exceptions module for the whole package. The Operation classes live in `nornir_operations.config` (candidate, commit and configure modules) and `nornir_operations.getters` (config module), and are declared in the `nornir.plugins.operations` entry-point group. Tests run each Operation through `Nornir.run_operation` with a fake task registered for a fake platform.

**Tech Stack:** Python 3.10+, Pydantic 2, Nornir 3.7.0b1 (`nornir.core.operations`), pytest, ruff, ty, uv.

**Spec:** `docs/design/config-operations.md`

## Global Constraints

- `requires-python = ">=3.10"`; the code must run on 3.10 (no `typing.Self`, no `except*` needs).
- Dependencies stay `nornir>=3.7.0b1,<4` and `pydantic>=2.7,<3`. Add no dependency.
- Ruff rules in `pyproject.toml` apply, including Google-style docstrings (`D`) and annotations (`ANN`); line length 120. `uv run ty check` must pass with `error-on-warning`.
- Every input and output model is a subclass of `OperationModel`: `extra="forbid"`, `frozen=True`.
- Operation names, field names, types and defaults are exactly those of the spec.
- Every exception requires `operation: str` as a keyword argument and is a subclass of `nornir.core.exceptions.OperationError` through `NornirOperationsError`.
- Tests and documentation examples pass the input model to `run_operation`, not a dictionary, because a type checker does not check the field names of a dictionary and rejects a function that returns one for each host. Only the tests of input that Nornir rejects pass a dictionary, because an input model with that input cannot be built.
- Documentation follows the writing rules of the organization: plain English, the most specific term, no jargon, written from the user's point of view, full phrases, neutral tone.
- Run all commands from the repository root with `uv run`.

## Review Focus

1. **`load_config` with an empty or blank `config`.** With `replace=True` an implementation would erase the device configuration. Expected: the input is rejected before any host runs. Test in Task 2.
2. **Copying or pickling an exception.** Keyword-only constructors break `copy.copy()` and `pickle` (verified: `copy.copy` raises `TypeError`). Nornir and user code copy errors. Expected: a copy keeps the class, the message and every attribute. Test in Task 1.
3. **`revert_in` set to `0`, a negative number, `True` or `"60"`.** Pydantic in lax mode turns `True` into `1` and `"60"` into `60`. Expected: all four are rejected. Test in Task 3.
4. **A misspelled input field, such as `revert_after`.** Expected: `run_operation` raises `OperationInputError` that names the field, instead of ignoring it. Test in Task 2 and Task 3.
5. **An implementation that raises `UnsupportedInput`.** Expected: only that host fails, and `result.exception.field` holds the field name. Test in Task 1.

## File Structure

| File | Responsibility |
|---|---|
| `src/nornir_operations/_models.py` | `OperationModel`, the base of every input and output model. |
| `src/nornir_operations/exceptions.py` | Every exception of the catalog. |
| `src/nornir_operations/config/candidate.py` | `load_config`, `diff_config`, `discard_config`. |
| `src/nornir_operations/config/commit.py` | `commit_config`, `confirm_commit`, `rollback_config`, `get_commit_status`. |
| `src/nornir_operations/config/configure.py` | `configure`. |
| `src/nornir_operations/config/__init__.py` | Re-exports the classes of the three modules above. |
| `src/nornir_operations/getters/config.py` | `get_config`. |
| `src/nornir_operations/getters/__init__.py` | Re-exports the classes of `getters/config.py`. |
| `pyproject.toml` | Entry points of the nine Operations. |
| `tests/conftest.py` | `run_fake` fixture. |
| `tests/test_exceptions.py`, `tests/config/test_candidate.py`, `tests/config/test_commit.py`, `tests/config/test_configure.py`, `tests/getters/test_config.py`, `tests/test_entry_points.py` | Tests. |
| `docs/operations/config/<name>.md` (8 files), `docs/operations/getters/get_config.md` | One page per Operation, for users. |
| `docs/implementing-operations.md` | Guide for implementers, with the support table. |
| `docs/workflows.md` | Three workflow examples. |
| `README.md` | Lists the Operations and links the documentation. |

Each Operation page has these sections, in this order: what the user does with it (one paragraph), "Input" (table of fields), "Output" (table of fields), "Errors", "Requirements for an implementation" (the "An implementation must" list of the spec, copied), "Equivalent in NAPALM and Scrapli Config". The content comes from the matching section of the spec, with its source links.

---

### Task 1: Base model, exceptions and the test fixture

**Files:**
- Create: `src/nornir_operations/_models.py`, `src/nornir_operations/exceptions.py`, `tests/conftest.py`, `tests/test_exceptions.py`
- Modify: `docs/design/config-operations.md` (section "Errors")

**Interfaces:**
- Produces:
  - `OperationModel(pydantic.BaseModel)` with `model_config = ConfigDict(extra="forbid", frozen=True)`.
  - `NornirOperationsError(OperationError)`: `__init__(self, *, operation: str, message: str)`. Stores the keyword arguments given to the constructor of the concrete class so that `__reduce__` rebuilds it with `functools.partial(type(self), **kwargs)`.
  - `UnsupportedInput(*, operation: str, field: str, reason: str)`; attributes `field`, `reason`; message `f"{operation}: cannot honor input {field!r}: {reason}"`.
  - `NoCandidateLoaded(*, operation: str)`; message `f"{operation}: no candidate configuration is loaded"`.
  - `CandidateAlreadyLoaded(*, operation: str)`; message `f"{operation}: a candidate configuration is already loaded; run discard_config first"`.
  - `NoPendingCommit(*, operation: str)`; message `f"{operation}: no commit waits for confirmation"`.
  - `PendingCommitExists(*, operation: str)`; message `f"{operation}: a commit already waits for confirmation; run confirm_commit or rollback_config first"`.
  - `DeviceRejectedError(*, operation: str, device_output: str | None = None)`; attribute `device_output`. Subclasses `LoadConfigError`, `CommitConfigError`, `RollbackConfigError` with the messages `"the device rejected the configuration"`, `"the device rejected the commit"`, `"the device rejected the rollback"`, prefixed with `f"{operation}: "` and followed by `"\n" + device_output` when `device_output` is set.
  - Fixture `run_fake(operation: type[Operation], params: object, task: Callable) -> nornir.core.task.Result`: registers `task` with `OperationRegistry.register(operation=operation.name, platform="fake_os", connection="fake", task=task, replace=True)`, builds `Nornir(inventory=Inventory(hosts=Hosts({"h1": Host(name="h1", platform="fake_os")}), groups=Groups(), defaults=Defaults()), runner=SerialRunner())`, runs `nr.run_operation(operation, params, connection="fake").result()`, deregisters the task, and returns `result["h1"][0]`.

- [ ] **Step 1: Write the failing tests in `tests/test_exceptions.py`**

```python
@pytest.mark.parametrize("error", [
    UnsupportedInput(operation="commit_config", field="revert_in", reason="multiples of 60 only"),
    NoCandidateLoaded(operation="diff_config"),
    CandidateAlreadyLoaded(operation="load_config"),
    NoPendingCommit(operation="confirm_commit"),
    PendingCommitExists(operation="commit_config"),
    LoadConfigError(operation="load_config", device_output="% Invalid input"),
    CommitConfigError(operation="commit_config"),
    RollbackConfigError(operation="rollback_config", device_output="no rollback file"),
])
def test_error_is_an_operation_error(error): ...
    # isinstance(error, NornirOperationsError) and isinstance(error, OperationError)
    # error.operation == the operation given

def test_unsupported_input_attributes_and_message():
    # field == "revert_in", reason == "multiples of 60 only"
    # str(error) == "commit_config: cannot honor input 'revert_in': multiples of 60 only"

def test_device_rejected_message_includes_output():
    # str(LoadConfigError(operation="load_config", device_output="% Invalid input"))
    #   == "load_config: the device rejected the configuration\n% Invalid input"
    # str(CommitConfigError(operation="commit_config")) == "commit_config: the device rejected the commit"
    # LoadConfigError and CommitConfigError and RollbackConfigError are subclasses of DeviceRejectedError

@pytest.mark.parametrize(... same eight errors ...)
def test_error_survives_copy_and_pickle(error):
    # for clone in (copy.copy(error), copy.deepcopy(error), pickle.loads(pickle.dumps(error))):
    #     type(clone) is type(error); str(clone) == str(error); clone.__dict__ == error.__dict__

def test_unsupported_input_fails_only_the_host(run_fake):
    # Define a throwaway Operation in the test module: class _Probe(Operation[_In, _Out]): name = "test_probe",
    # with _In and _Out subclasses of OperationModel (_Out has one field ok: bool).
    # task raises UnsupportedInput(operation="test_probe", field="revert_in", reason="x")
    # result = run_fake(_Probe, None, task)
    # result.failed is True; isinstance(result.exception, UnsupportedInput); result.exception.field == "revert_in"
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/test_exceptions.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'nornir_operations.exceptions'`.

- [ ] **Step 3: Implement `_models.py`, `exceptions.py` and the `run_fake` fixture in `tests/conftest.py`** with the interfaces above.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/test_exceptions.py -v`
Expected: PASS, 19 tests.

- [ ] **Step 5: Update the section "Errors" of the spec**

Add `DeviceRejectedError` as the base of `LoadConfigError`, `CommitConfigError` and `RollbackConfigError`, so a caller can catch every rejection by the device with one class. Add it to "Proposals made while writing this document".

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/_models.py src/nornir_operations/exceptions.py tests/conftest.py tests/test_exceptions.py docs/design/config-operations.md
git commit -m "feat: add the exceptions and the base model of the catalog"
```

### Task 2: `load_config`, `diff_config` and `discard_config`

**Files:**
- Create: `src/nornir_operations/config/candidate.py`, `tests/config/__init__.py`, `tests/config/test_candidate.py`, `docs/operations/config/load_config.md`, `docs/operations/config/diff_config.md`, `docs/operations/config/discard_config.md`
- Modify: `src/nornir_operations/config/__init__.py`, `docs/design/config-operations.md` (section "1. `load_config`")

**Interfaces:**
- Consumes: `OperationModel`; `run_fake`.
- Produces (all re-exported from `nornir_operations.config`):
  - `LoadConfigInput(config: str, replace: bool = False)`. A field validator on `config` raises `ValueError("config is empty")` when `config.strip() == ""`.
  - `LoadConfigOutput(replace: bool)`
  - `LoadConfig(Operation[LoadConfigInput, LoadConfigOutput])`, `name = "load_config"`
  - `DiffConfigInput()` (no fields)
  - `DiffConfigOutput(device_diff: str, unified_diff: str | None = None, additions: list[str] | None = None, subtractions: list[str] | None = None, changed: bool)`
  - `DiffConfig(Operation[DiffConfigInput, DiffConfigOutput])`, `name = "diff_config"`
  - `DiscardConfigInput()` (no fields)
  - `DiscardConfigOutput(discarded: bool)`
  - `DiscardConfig(Operation[DiscardConfigInput, DiscardConfigOutput])`, `name = "discard_config"`

The docstring of each Operation class states, in one or two sentences, what the user does with it, and names its page under `docs/operations/config/`.

- [ ] **Step 1: Write the failing tests in `tests/config/test_candidate.py`**

```python
@pytest.mark.parametrize(("operation", "name"), [(LoadConfig, "load_config"), (DiffConfig, "diff_config"), (DiscardConfig, "discard_config")])
def test_operation_is_registered_under_its_name(operation, name):
    # OperationRegistry.contract(name) is operation

def test_load_config_defaults_to_merge():
    # LoadConfigInput(config="hostname r1").replace is False

@pytest.mark.parametrize("config", ["", "   ", "\n\n"])
def test_load_config_rejects_an_empty_config(config):
    # pytest.raises(ValidationError): LoadConfigInput(config=config, replace=True)

def test_load_config_rejects_an_empty_config_before_any_host_runs(run_fake):
    # task records that it was called; pytest.raises(OperationInputError): run_fake(LoadConfig, {"config": ""}, task)
    # the task was not called

def test_load_config_rejects_a_misspelled_field(run_fake):
    # pytest.raises(OperationInputError, match="replce"): run_fake(LoadConfig, {"config": "x", "replce": True}, task)

def test_models_are_frozen():
    # pytest.raises(ValidationError): LoadConfigInput(config="x").replace = True

def test_diff_config_optional_fields_default_to_none():
    # out = DiffConfigOutput(device_diff="", changed=False)
    # out.unified_diff is None and out.additions is None and out.subtractions is None

def test_load_config_runs_through_nornir(run_fake):
    # task returns LoadConfigOutput(replace=params.replace)
    # result = run_fake(LoadConfig, LoadConfigInput(config="hostname r1", replace=True), task)
    # result.failed is False; result.result == LoadConfigOutput(replace=True)

def test_diff_config_runs_through_nornir(run_fake):
    # task returns DiffConfigOutput(device_diff="+hostname r2", additions=["hostname r2"], subtractions=[], changed=True)
    # result.result.additions == ["hostname r2"]

def test_discard_config_runs_through_nornir(run_fake):
    # task returns DiscardConfigOutput(discarded=False); result.result.discarded is False
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/config/test_candidate.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'nornir_operations.config.candidate'`.

- [ ] **Step 3: Implement `config/candidate.py` and re-export its nine classes from `config/__init__.py`** with the interfaces above.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/config/test_candidate.py -v`
Expected: PASS.

- [ ] **Step 5: Write the three Operation pages** under `docs/operations/config/`, in the page structure of the File Structure section. The `load_config` page states that an empty or blank `config` is rejected before any host runs, because with `replace=True` it would erase the device configuration.

- [ ] **Step 6: Add the empty-config rule to the section "1. `load_config`" of the spec**, and to "Proposals made while writing this document".

- [ ] **Step 7: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 8: Commit**

```bash
git add src/nornir_operations/config tests/config docs/operations/config docs/design/config-operations.md
git commit -m "feat: add the load_config, diff_config and discard_config Operations"
```

### Task 3: `commit_config`, `confirm_commit`, `rollback_config` and `get_commit_status`

**Files:**
- Create: `src/nornir_operations/config/commit.py`, `tests/config/test_commit.py`, `docs/operations/config/commit_config.md`, `docs/operations/config/confirm_commit.md`, `docs/operations/config/rollback_config.md`, `docs/operations/config/get_commit_status.md`
- Modify: `src/nornir_operations/config/__init__.py`, `docs/design/config-operations.md` (section "3. `commit_config`")

**Interfaces:**
- Consumes: `OperationModel`; `run_fake`.
- Produces (all re-exported from `nornir_operations.config`):
  - `CommitConfigInput(message: str | None = None, revert_in: int | None = Field(default=None, gt=0, strict=True), save: bool = True)`
  - `CommitConfigOutput(pending_confirmation: bool, saved: bool)`
  - `CommitConfig`, `name = "commit_config"`
  - `ConfirmCommitInput()`, `ConfirmCommitOutput(saved: bool)`, `ConfirmCommit`, `name = "confirm_commit"`
  - `RollbackConfigInput()`, `RollbackConfigOutput(cancelled_pending_commit: bool)`, `RollbackConfig`, `name = "rollback_config"`
  - `GetCommitStatusInput()`, `GetCommitStatusOutput(pending_confirmation: bool, revert_in: int | None = Field(default=None, ge=0))`, `GetCommitStatus`, `name = "get_commit_status"`

- [ ] **Step 1: Write the failing tests in `tests/config/test_commit.py`**

```python
@pytest.mark.parametrize(("operation", "name"), [
    (CommitConfig, "commit_config"), (ConfirmCommit, "confirm_commit"),
    (RollbackConfig, "rollback_config"), (GetCommitStatus, "get_commit_status"),
])
def test_operation_is_registered_under_its_name(operation, name): ...

def test_commit_config_defaults():
    # CommitConfigInput() == CommitConfigInput(message=None, revert_in=None, save=True)

def test_commit_config_accepts_revert_in_in_seconds():
    # CommitConfigInput(revert_in=90).revert_in == 90

@pytest.mark.parametrize("revert_in", [0, -60, True, "60", 60.0])
def test_commit_config_rejects_an_invalid_revert_in(revert_in):
    # pytest.raises(ValidationError): CommitConfigInput(revert_in=revert_in)

def test_commit_config_rejects_a_misspelled_field(run_fake):
    # pytest.raises(OperationInputError, match="revert_after"): run_fake(CommitConfig, {"revert_after": 60}, task)

def test_get_commit_status_rejects_a_negative_time_left():
    # pytest.raises(ValidationError): GetCommitStatusOutput(pending_confirmation=True, revert_in=-1)

def test_commit_config_runs_through_nornir(run_fake):
    # task returns CommitConfigOutput(pending_confirmation=params.revert_in is not None, saved=False)
    # result = run_fake(CommitConfig, CommitConfigInput(revert_in=300), task); result.result.pending_confirmation is True

def test_confirm_rollback_and_status_run_through_nornir(run_fake):
    # one run each, with a task returning ConfirmCommitOutput(saved=True),
    # RollbackConfigOutput(cancelled_pending_commit=True), GetCommitStatusOutput(pending_confirmation=False);
    # each result.failed is False and result.result equals the returned model
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/config/test_commit.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'nornir_operations.config.commit'`.

- [ ] **Step 3: Implement `config/commit.py` and re-export its twelve classes from `config/__init__.py`.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/config/test_commit.py -v`
Expected: PASS.

- [ ] **Step 5: Write the four Operation pages** under `docs/operations/config/`. The `commit_config` page states that `revert_in` must be a whole number of seconds greater than 0, and that strings and booleans are rejected.

- [ ] **Step 6: Add the `revert_in` validation rule to the section "3. `commit_config`" of the spec**, and to "Proposals made while writing this document".

- [ ] **Step 7: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 8: Commit**

```bash
git add src/nornir_operations/config tests/config docs/operations/config docs/design/config-operations.md
git commit -m "feat: add the commit, confirm, rollback and commit status Operations"
```

### Task 4: `configure`

**Files:**
- Create: `src/nornir_operations/config/configure.py`, `tests/config/test_configure.py`, `docs/operations/config/configure.md`
- Modify: `src/nornir_operations/config/__init__.py`

**Interfaces:**
- Consumes: `LoadConfigInput`, `CommitConfigInput`, `DiffConfigOutput`; `run_fake`.
- Produces (re-exported from `nornir_operations.config`):
  - `ConfigureInput(LoadConfigInput, CommitConfigInput)`: no field of its own; inherits `config`, `replace`, `message`, `revert_in`, `save` and their validation.
  - `ConfigureOutput(diff: DiffConfigOutput, committed: bool, pending_confirmation: bool, saved: bool)`
  - `Configure`, `name = "configure"`

- [ ] **Step 1: Write the failing tests in `tests/config/test_configure.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("configure") is Configure

def test_configure_input_has_the_fields_of_load_and_commit():
    # set(ConfigureInput.model_fields) == {"config", "replace", "message", "revert_in", "save"}

def test_configure_input_keeps_the_validation_of_load_and_commit():
    # pytest.raises(ValidationError): ConfigureInput(config="")
    # pytest.raises(ValidationError): ConfigureInput(config="x", revert_in=0)

def test_configure_runs_through_nornir(run_fake):
    # task returns ConfigureOutput(diff=DiffConfigOutput(device_diff="", changed=False),
    #                              committed=False, pending_confirmation=False, saved=False)
    # result = run_fake(Configure, ConfigureInput(config="hostname r1"), task); result.result.diff.changed is False
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/config/test_configure.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'nornir_operations.config.configure'`.

- [ ] **Step 3: Implement `config/configure.py` and re-export its three classes.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/config/test_configure.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/config/configure.md`.** It states that an implementation follows Nornir's `dry_run` through `task.is_dry_run()`, and sets `Result.diff` and `Result.changed`.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/config tests/config docs/operations/config
git commit -m "feat: add the configure Operation"
```

### Task 5: `get_config`

**Files:**
- Create: `src/nornir_operations/getters/config.py`, `tests/getters/__init__.py`, `tests/getters/test_config.py`, `docs/operations/getters/get_config.md`
- Modify: `src/nornir_operations/getters/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `run_fake`.
- Produces (re-exported from `nornir_operations.getters`):
  - `ConfigSource = Literal["running", "startup", "candidate"]`
  - `GetConfigInput(source: ConfigSource = "running", sanitized: bool = False, clean: bool = False)`
  - `GetConfigOutput(source: ConfigSource, config: str)`
  - `GetConfig`, `name = "get_config"`

- [ ] **Step 1: Write the failing tests in `tests/getters/test_config.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("get_config") is GetConfig

def test_get_config_defaults():
    # GetConfigInput() == GetConfigInput(source="running", sanitized=False, clean=False)

def test_get_config_rejects_an_unknown_source():
    # pytest.raises(ValidationError): GetConfigInput(source="all")

def test_get_config_runs_through_nornir(run_fake):
    # task returns GetConfigOutput(source=params.source, config="hostname r1")
    # result = run_fake(GetConfig, GetConfigInput(source="startup"), task); result.result.source == "startup"

def test_get_config_unsupported_source_fails_the_host(run_fake):
    # task raises UnsupportedInput(operation="get_config", field="source", reason="no startup configuration")
    # result.failed is True; result.exception.field == "source"
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/getters/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'nornir_operations.getters.config'`.

- [ ] **Step 3: Implement `getters/config.py` and re-export its four names.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/getters/test_config.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/getters/get_config.md`.**

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/getters tests/getters docs/operations/getters
git commit -m "feat: add the get_config Operation"
```

### Task 6: Entry points

**Files:**
- Modify: `pyproject.toml`
- Create: `tests/test_entry_points.py`

**Interfaces:**
- Consumes: the nine Operation classes of Tasks 2 to 5.
- Produces: the group `[project.entry-points."nornir.plugins.operations"]` in `pyproject.toml`, one line per Operation, for example `load_config = "nornir_operations.config:LoadConfig"` and `get_config = "nornir_operations.getters:GetConfig"`.

- [ ] **Step 1: Write the failing test in `tests/test_entry_points.py`**

```python
EXPECTED = {
    "load_config": LoadConfig, "diff_config": DiffConfig, "discard_config": DiscardConfig,
    "commit_config": CommitConfig, "confirm_commit": ConfirmCommit, "rollback_config": RollbackConfig,
    "get_commit_status": GetCommitStatus, "configure": Configure, "get_config": GetConfig,
}

def test_every_operation_is_declared_as_an_entry_point():
    # eps = {ep.name: ep for ep in importlib.metadata.entry_points(group="nornir.plugins.operations")
    #        if ep.dist is not None and ep.dist.name == "nornir-operations"}
    # set(eps) == set(EXPECTED); for each name, eps[name].load() is EXPECTED[name]
```

- [ ] **Step 2: Run the test and check that it fails**

Run: `uv run pytest tests/test_entry_points.py -v`
Expected: FAIL, the set of entry points is empty.

- [ ] **Step 3: Add the nine entry points to `pyproject.toml`, then reinstall the package**

Run: `uv sync --reinstall-package nornir-operations`
Expected: the package is rebuilt, so its metadata lists the entry points.

- [ ] **Step 4: Run the test and check that it passes**

Run: `uv run pytest tests/test_entry_points.py -v`
Expected: PASS.

- [ ] **Step 5: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml tests/test_entry_points.py
git commit -m "feat: declare the configuration Operations as Nornir entry points"
```

### Task 7: Guide for implementers, workflows and README

**Files:**
- Create: `docs/implementing-operations.md`, `docs/workflows.md`
- Modify: `README.md`

No code and no test. Each code example in the two pages imports only names defined in Tasks 1 to 6, uses `nr.run_operation`, and passes the input model, such as `LoadConfigInput(...)`, or a function that returns it for each host. It never passes a dictionary.

- [ ] **Step 1: Write `docs/implementing-operations.md`**, with these sections:
  - How to register a task for a platform and a connection: `OperationRegistry.register(...)` and the entry-point group `nornir.plugins.operation_tasks` with names `<operation>.<platform>.<connection>`, from the module docstring of `nornir/core/operations.py`.
  - How to keep the state of the candidate on the connection, from the section "How the Operations are run" of the spec.
  - How to report an input that cannot be honored: `UnsupportedInput`, with one example.
  - Which exception to raise for each failure: the table of the section "Errors" of the spec.
  - The table of the section "What each library can support today" of the spec, with its sources.

- [ ] **Step 2: Write `docs/workflows.md`**, with three examples:
  - A change with `configure`, first with `dry_run=True` to view the diffs, then without it.
  - A review before the commit: `load_config` on all hosts, `diff_config`, then `commit_config` on all hosts, or `discard_config` on all hosts.
  - A commit that waits for confirmation: `commit_config` with `revert_in=300`, a check of the device, then `confirm_commit` or `rollback_config`.

- [ ] **Step 3: Update `README.md`**: remove the note that the project contains no Operations yet, list the nine Operations with a link to each page, and link the two new pages.

- [ ] **Step 4: Check every relative link of the new pages**

Run: `grep -ohE '\]\([^)#:]+\.md' README.md docs/*.md docs/operations/*/*.md | sort -u`
Expected: every listed path exists, relative to the file that contains it.

- [ ] **Step 5: Commit**

```bash
git add docs/implementing-operations.md docs/workflows.md README.md
git commit -m "docs: add the guide for implementers and the configuration workflows"
```

## Not in this plan

The three open questions of the spec stay open, and no task depends on their answers:

- What `save=False` does on Junos and IOS-XR. It changes only the requirements for an implementation, not a model.
- A shared implementation of `configure` in this repository.
- `full` and `format` in `get_config`.
