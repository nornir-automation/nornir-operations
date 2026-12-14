# Getter and Diagnostics Operations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Define five getter Operations (`get_facts`, `get_interfaces`, `get_lldp_neighbors`, `get_environment`, `get_bgp_neighbors`) and two diagnostics Operations (`ping`, `traceroute`): their names, Pydantic input and output models, the output rules the models enforce, one new exception, and their user and implementer documentation, with no device implementation.

**Architecture:** A private module of shared annotated types expresses the output rules once (no blank text, no negative numbers, MAC address format, percent range). Each getter is one module in `nornir_operations.getters`; `ping` and `traceroute` are modules of a new subpackage, `nornir_operations.diagnostics`. Tests build each model directly, and run each Operation through `Nornir.run_operation` with the existing `run_fake` fixture.

**Tech Stack:** Python 3.10+, Pydantic 2, Nornir 3.7.0b1 (`nornir.core.operations`), pytest, ruff, ty, uv.

**Spec:** `docs/design/getter-operations.md` and `docs/design/diagnostics-operations.md`. They build on `docs/design/config-operations.md`.

## Global Constraints

- `requires-python = ">=3.10"`. Dependencies stay `nornir>=3.7.0b1,<4` and `pydantic>=2.7,<3`. Add no dependency.
- Ruff rules in `pyproject.toml` apply, including Google-style docstrings and annotations; line length 120. `uv run ty check` must pass with `error-on-warning`.
- Every input and output model, including nested records such as `Interface`, is a subclass of `OperationModel` (`extra="forbid"`, `frozen=True`).
- Operation names, class names, field names, types and defaults are exactly those of the spec and of the Interfaces blocks below.
- The output models reject a value that breaks a rule and never convert it (spec: "Rules for every output model").
- Every text field and every dictionary key that holds a name rejects an empty or blank string, in outputs and in inputs. Blank means `value.strip() == ""`.
- Integer inputs of `ping` and `traceroute` are strict, as `revert_in` of `commit_config` is: `True` and `"5"` are rejected.
- Tests and documentation examples pass the input model to `run_operation`, not a dictionary. Only the tests of input that Nornir rejects pass a dictionary.
- Documentation follows the writing rules of the organization: plain English, the most specific term, no jargon, written from the user's point of view, full phrases, neutral tone.
- Run all commands from the repository root with `uv run`.

## Review Focus

1. **An implementation that returns a NAPALM placeholder unconverted**, such as `speed=-1.0`, `description=""` or `uptime=-1`. Expected: building the output model raises `ValidationError`, and when this happens in a task, only that host fails. Tests in Task 1 (the types) and Task 3 (through `run_fake`).
2. **An empty or blank dictionary key**, such as an interface named `""` or a VRF named `" "`. Expected: rejected like a blank text field. Test in Task 1.
3. **`ping` with `count=True`, `count="5"`, `ttl=0` or `ttl=256`.** Pydantic in lax mode turns `True` into `1` and `"5"` into `5`. Expected: all four are rejected. Test in Task 7.
4. **`ping` with 100% loss.** Expected: a valid output with `probes_received=0`, RTT fields `None` and `replies=[]`; an output with `probes_received=0` and an RTT value is rejected. Test in Task 7.
5. **`vrf=""` or `interface=""` passed by a caller who copies NAPALM code.** Expected: the input is rejected before any host runs, so `""` never reaches the device as a VRF name. Tests in Task 4, Task 6 and Task 7.

## File Structure

| File | Responsibility |
|---|---|
| `src/nornir_operations/_types.py` | Shared annotated types for the output rules: `Text`, `MacAddress`, `Percent`. |
| `src/nornir_operations/getters/facts.py` | `get_facts`. |
| `src/nornir_operations/getters/interfaces.py` | `get_interfaces`. |
| `src/nornir_operations/getters/lldp.py` | `get_lldp_neighbors`. |
| `src/nornir_operations/getters/environment.py` | `get_environment`. |
| `src/nornir_operations/getters/bgp.py` | `get_bgp_neighbors`. |
| `src/nornir_operations/getters/__init__.py` | Re-exports the public classes of every getter module. |
| `src/nornir_operations/diagnostics/__init__.py`, `ping.py`, `traceroute.py` | `ping` and `traceroute`, and their re-exports. |
| `src/nornir_operations/exceptions.py` | Add `DiagnosticCommandError`. |
| `pyproject.toml` | Entry points of the seven Operations. |
| `tests/test_types.py`, `tests/getters/test_<module>.py`, `tests/diagnostics/test_ping.py`, `tests/diagnostics/test_traceroute.py` | Tests. |
| `docs/operations/getters/<name>.md` (5 files), `docs/operations/diagnostics/<name>.md` (2 files) | One page per Operation, for users. |
| `docs/implementing-operations.md`, `README.md` | Guide for implementers and the list of Operations. |

Each Operation page follows the structure of `docs/operations/getters/get_config.md`, in this order: what the engineer does with it (one paragraph), "Python classes" with a short example, "Input", "Output" (one table per model), "Errors", "Requirements for an implementation" (the "An implementation must" list of the spec, copied), "Equivalent in NAPALM" (the mapping table of the spec, with its source links). Each Operation class has a docstring of one or two sentences that names its page.

---

### Task 1: Shared types for the output rules

**Files:**
- Create: `src/nornir_operations/_types.py`, `tests/test_types.py`

**Interfaces:**
- Produces, in `nornir_operations._types`:
  - `Text = Annotated[str, AfterValidator(_reject_blank)]`. `_reject_blank(value: str) -> str` raises `ValueError("must not be empty or blank")` when `value.strip() == ""`, otherwise returns `value` unchanged.
  - `MacAddress = Annotated[str, StringConstraints(pattern=r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")]`
  - `Percent = Annotated[float, Field(ge=0, le=100)]`
- Later tasks use Pydantic's own `NonNegativeInt`, `NonNegativeFloat` and `PositiveInt` for counts, durations, speeds, watts, bytes and RTTs.

- [ ] **Step 1: Write the failing tests in `tests/test_types.py`**, with a test-only model `class Sample(OperationModel): text: Text | None = None; mac: MacAddress | None = None; percent: Percent | None = None; names: dict[Text, int] = {}`.

```python
@pytest.mark.parametrize("value", ["", " ", "\n"])
def test_text_rejects_empty_or_blank(value):
    # pytest.raises(ValidationError): Sample(text=value)

def test_text_keeps_the_value_unchanged():
    # Sample(text=" Gi0/1 ").text == " Gi0/1 "

@pytest.mark.parametrize("key", ["", "  "])
def test_blank_dictionary_key_is_rejected(key):
    # pytest.raises(ValidationError): Sample(names={key: 1})

@pytest.mark.parametrize("mac", ["fa:16:3e:57:33:61", "FA16.3E57.3361", "FA:16:3E:57:33", ""])
def test_mac_address_rejects_other_formats(mac):
    # pytest.raises(ValidationError): Sample(mac=mac)

def test_mac_address_accepts_the_napalm_format():
    # Sample(mac="FA:16:3E:57:33:61").mac == "FA:16:3E:57:33:61"

@pytest.mark.parametrize("percent", [-0.1, 100.1])
def test_percent_rejects_out_of_range(percent):
    # pytest.raises(ValidationError): Sample(percent=percent)
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/test_types.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'nornir_operations._types'`.

- [ ] **Step 3: Implement `_types.py`** with the interfaces above. The module docstring names the spec section "Rules for every output model".

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/test_types.py -v`
Expected: PASS.

- [ ] **Step 5: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 6: Commit**

```bash
git add src/nornir_operations/_types.py tests/test_types.py
git commit -m "feat: add the shared types that enforce the output rules"
```

### Task 2: `get_facts`

**Files:**
- Create: `src/nornir_operations/getters/facts.py`, `tests/getters/test_facts.py`, `docs/operations/getters/get_facts.md`
- Modify: `src/nornir_operations/getters/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`; `run_fake`.
- Produces (re-exported from `nornir_operations.getters`):
  - `GetFactsInput()` (no fields)
  - `GetFactsOutput(hostname: Text | None = None, fqdn: Text | None = None, vendor: Text | None = None, model: Text | None = None, serial_number: Text | None = None, os_version: Text | None = None, uptime_seconds: NonNegativeFloat | None = None)`
  - `GetFacts(Operation[GetFactsInput, GetFactsOutput])`, `name = "get_facts"`

- [ ] **Step 1: Write the failing tests in `tests/getters/test_facts.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("get_facts") is GetFacts

def test_every_fact_defaults_to_none():
    # every field of GetFactsOutput() is None

def test_output_from_the_napalm_example():
    # GetFactsOutput(hostname="eos-router", fqdn="eos-router", vendor="Arista", model="vEOS",
    #   serial_number="SN0123A34AS", os_version="4.14.3-2329074.gaatlantarel", uptime_seconds=151005.57332897186)
    # builds without error

@pytest.mark.parametrize(("field", "value"), [("uptime_seconds", -1.0), ("serial_number", ""), ("fqdn", " ")])
def test_napalm_placeholders_are_rejected(field, value):
    # pytest.raises(ValidationError): GetFactsOutput(**{field: value})

def test_interface_list_is_not_a_field():
    # pytest.raises(ValidationError): GetFactsOutput(interface_list=["Ethernet1"])

def test_get_facts_runs_through_nornir(run_fake):
    # task returns GetFactsOutput(hostname="r1"); run_fake(GetFacts, GetFactsInput(), task)
    # result.failed is False; result.result.hostname == "r1"
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/getters/test_facts.py -v`
Expected: FAIL with `ImportError` for `GetFacts`.

- [ ] **Step 3: Implement `getters/facts.py` and re-export its three classes** from `getters/__init__.py`.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/getters/test_facts.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/getters/get_facts.md`** from the spec section "1. `get_facts`", in the page structure of the File Structure section. Include the line on Scrapli Config `get_version()`.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/getters tests/getters/test_facts.py docs/operations/getters/get_facts.md
git commit -m "feat: add the get_facts Operation"
```

### Task 3: `get_interfaces`

**Files:**
- Create: `src/nornir_operations/getters/interfaces.py`, `tests/getters/test_interfaces.py`, `docs/operations/getters/get_interfaces.md`
- Modify: `src/nornir_operations/getters/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`, `MacAddress`; `run_fake`.
- Produces (re-exported from `nornir_operations.getters`):
  - `Interface(is_up: bool, is_enabled: bool, description: Text | None = None, speed_mbps: NonNegativeFloat | None = None, mtu_bytes: PositiveInt | None = None, mac_address: MacAddress | None = None, seconds_since_last_flap: NonNegativeFloat | None = None)`
  - `GetInterfacesInput()` (no fields)
  - `GetInterfacesOutput(interfaces: dict[Text, Interface])`
  - `GetInterfaces(Operation[GetInterfacesInput, GetInterfacesOutput])`, `name = "get_interfaces"`

- [ ] **Step 1: Write the failing tests in `tests/getters/test_interfaces.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("get_interfaces") is GetInterfaces

def test_is_up_and_is_enabled_are_required():
    # pytest.raises(ValidationError): Interface(is_up=True)

def test_output_from_the_napalm_example():
    # GetInterfacesOutput(interfaces={"Ethernet1": Interface(is_up=True, is_enabled=True, description="foo",
    #   speed_mbps=1000.0, mtu_bytes=1500, mac_address="FA:16:3E:57:33:62", seconds_since_last_flap=3600.0)})
    # .interfaces["Ethernet1"].speed_mbps == 1000.0

def test_not_reported_values_are_none():
    # Interface(is_up=False, is_enabled=True): description, speed_mbps, mtu_bytes, mac_address,
    # seconds_since_last_flap are all None

@pytest.mark.parametrize(("field", "value"), [("speed_mbps", -1.0), ("mtu_bytes", 0), ("mtu_bytes", -1),
    ("seconds_since_last_flap", -1.0), ("description", ""), ("mac_address", "fa:16:3e:57:33:62")])
def test_napalm_placeholders_are_rejected(field, value):
    # pytest.raises(ValidationError): Interface(is_up=True, is_enabled=True, **{field: value})

def test_unconverted_value_fails_only_the_host(run_fake):
    # task builds Interface(is_up=True, is_enabled=True, speed_mbps=-1.0) inside GetInterfacesOutput
    # result = run_fake(GetInterfaces, GetInterfacesInput(), task)
    # result.failed is True; isinstance(result.exception, ValidationError)

def test_get_interfaces_runs_through_nornir(run_fake):
    # task returns an output with "Ethernet1"; result.result.interfaces["Ethernet1"].is_up is True
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/getters/test_interfaces.py -v`
Expected: FAIL with `ImportError` for `GetInterfaces`.

- [ ] **Step 3: Implement `getters/interfaces.py` and re-export its four classes.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/getters/test_interfaces.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/getters/get_interfaces.md`** from the spec section "2. `get_interfaces`". Under "Equivalent in NAPALM", copy the `seconds_since_last_flap` row of the spec's driver table, because its conversion differs on each driver.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/getters tests/getters/test_interfaces.py docs/operations/getters/get_interfaces.md
git commit -m "feat: add the get_interfaces Operation"
```

### Task 4: `get_lldp_neighbors`

**Files:**
- Create: `src/nornir_operations/getters/lldp.py`, `tests/getters/test_lldp.py`, `docs/operations/getters/get_lldp_neighbors.md`
- Modify: `src/nornir_operations/getters/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`; `run_fake`.
- Produces (re-exported from `nornir_operations.getters`):
  - `LldpCapability = Literal["other", "repeater", "bridge", "wlan-access-point", "router", "telephone", "docsis-cable-device", "station"]`
  - `LldpNeighbor(parent_interface: Text | None = None, remote_system_name: Text | None = None, remote_system_description: Text | None = None, remote_chassis_id: Text | None = None, remote_port: Text | None = None, remote_port_description: Text | None = None, remote_system_capabilities: list[LldpCapability] | None = None, remote_system_enabled_capabilities: list[LldpCapability] | None = None)`
  - `GetLldpNeighborsInput(interface: Text | None = None)`
  - `GetLldpNeighborsOutput(neighbors: dict[Text, Annotated[list[LldpNeighbor], Field(min_length=1)]])`
  - `GetLldpNeighbors(Operation[GetLldpNeighborsInput, GetLldpNeighborsOutput])`, `name = "get_lldp_neighbors"`

- [ ] **Step 1: Write the failing tests in `tests/getters/test_lldp.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("get_lldp_neighbors") is GetLldpNeighbors

def test_interface_defaults_to_none():
    # GetLldpNeighborsInput().interface is None

@pytest.mark.parametrize("interface", ["", "  "])
def test_blank_interface_is_rejected_before_any_host_runs(run_fake, interface):
    # task records that it was called
    # pytest.raises(OperationInputError): run_fake(GetLldpNeighbors, {"interface": interface}, task)
    # the task was not called

def test_several_neighbors_on_one_interface():
    # GetLldpNeighborsOutput(neighbors={"Ethernet1": [LldpNeighbor(remote_system_name="junos-unittest", remote_port="519"),
    #   LldpNeighbor(remote_system_name="ios-xrv-unittest", remote_port="Gi0/0/0/0")]})
    # len(.neighbors["Ethernet1"]) == 2

def test_summary_neighbor_has_detail_fields_none():
    # n = LldpNeighbor(remote_system_name="junos-unittest", remote_port="520")
    # n.remote_chassis_id is None and n.remote_system_capabilities is None

def test_capabilities_none_and_empty_are_different():
    # LldpNeighbor(remote_system_capabilities=[]).remote_system_capabilities == []
    # LldpNeighbor().remote_system_capabilities is None

def test_unknown_capability_is_rejected():
    # pytest.raises(ValidationError): LldpNeighbor(remote_system_capabilities=["mac-bridge"])

def test_empty_neighbor_list_is_rejected():
    # pytest.raises(ValidationError): GetLldpNeighborsOutput(neighbors={"Ethernet1": []})

def test_no_neighbors_is_an_empty_dictionary():
    # GetLldpNeighborsOutput(neighbors={}).neighbors == {}

def test_get_lldp_neighbors_runs_through_nornir(run_fake):
    # task returns neighbors for params.interface; run_fake(..., GetLldpNeighborsInput(interface="Ethernet1"), task)
    # result.result.neighbors keys == ["Ethernet1"]
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/getters/test_lldp.py -v`
Expected: FAIL with `ImportError` for `GetLldpNeighbors`.

- [ ] **Step 3: Implement `getters/lldp.py` and re-export its five names.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/getters/test_lldp.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/getters/get_lldp_neighbors.md`** from the spec section "3. `get_lldp_neighbors`", with both NAPALM mappings (detail getter and summary getter) and the note on the spelling `remote_system_enable_capab`.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/getters tests/getters/test_lldp.py docs/operations/getters/get_lldp_neighbors.md
git commit -m "feat: add the get_lldp_neighbors Operation"
```

### Task 5: `get_environment`

**Files:**
- Create: `src/nornir_operations/getters/environment.py`, `tests/getters/test_environment.py`, `docs/operations/getters/get_environment.md`
- Modify: `src/nornir_operations/getters/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`, `Percent`; `run_fake`.
- Produces (re-exported from `nornir_operations.getters`):
  - `Fan(is_ok: bool)`
  - `TemperatureSensor(temperature_celsius: float | None = None, is_alert: bool | None = None, is_critical: bool | None = None)`. The temperature can be negative.
  - `PowerSupply(is_ok: bool, output_watts: NonNegativeFloat | None = None, capacity_watts: NonNegativeFloat | None = None)`
  - `Cpu(usage_percent: Percent | None = None)`
  - `Memory(total_ram_bytes: NonNegativeInt | None = None, used_ram_bytes: NonNegativeInt | None = None)`
  - `GetEnvironmentInput()` (no fields)
  - `GetEnvironmentOutput(fans: dict[Text, Fan] | None = None, temperature_sensors: dict[Text, TemperatureSensor] | None = None, power_supplies: dict[Text, PowerSupply] | None = None, cpus: dict[Text, Cpu] | None = None, memory: Memory | None = None)`
  - `GetEnvironment(Operation[GetEnvironmentInput, GetEnvironmentOutput])`, `name = "get_environment"`

- [ ] **Step 1: Write the failing tests in `tests/getters/test_environment.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("get_environment") is GetEnvironment

def test_every_section_defaults_to_not_read():
    # every field of GetEnvironmentOutput() is None

def test_empty_section_is_kept_apart_from_not_read():
    # out = GetEnvironmentOutput(fans={}, power_supplies=None)
    # out.fans == {} and out.power_supplies is None

def test_cpu_keys_are_text():
    # GetEnvironmentOutput(cpus={"0": Cpu(usage_percent=4.0), "re0": Cpu(usage_percent=7.5)}) builds

@pytest.mark.parametrize("model_and_kwargs", [
    (PowerSupply, {"is_ok": True, "output_watts": -1.0}), (PowerSupply, {"is_ok": True, "capacity_watts": -1.0}),
    (Cpu, {"usage_percent": 101.0}), (Memory, {"total_ram_bytes": -1}), (Memory, {"used_ram_bytes": -1})])
def test_napalm_placeholders_are_rejected(model_and_kwargs):
    # model, kwargs = model_and_kwargs; pytest.raises(ValidationError): model(**kwargs)

def test_negative_temperature_is_accepted():
    # TemperatureSensor(temperature_celsius=-5.0).temperature_celsius == -5.0

def test_get_environment_runs_through_nornir(run_fake):
    # task returns GetEnvironmentOutput(fans={"Fan1": Fan(is_ok=True)}, memory=Memory(total_ram_bytes=8_000_000_000, used_ram_bytes=2_000_000_000))
    # result.result.memory.used_ram_bytes == 2_000_000_000
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/getters/test_environment.py -v`
Expected: FAIL with `ImportError` for `GetEnvironment`.

- [ ] **Step 3: Implement `getters/environment.py` and re-export its eight classes.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/getters/test_environment.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/getters/get_environment.md`** from the spec section "4. `get_environment`". Under "Equivalent in NAPALM", copy the memory-units row of the spec's driver table, and state that a NAPALM-based implementation returns `{}` for an empty section because it cannot tell it from a section that was not read.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/getters tests/getters/test_environment.py docs/operations/getters/get_environment.md
git commit -m "feat: add the get_environment Operation"
```

### Task 6: `get_bgp_neighbors`

**Files:**
- Create: `src/nornir_operations/getters/bgp.py`, `tests/getters/test_bgp.py`, `docs/operations/getters/get_bgp_neighbors.md`
- Modify: `src/nornir_operations/getters/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`; `run_fake`.
- Produces (re-exported from `nornir_operations.getters`):
  - `AddressFamily = Literal["ipv4", "ipv6"]`
  - `BgpAddressFamily(received_prefixes: NonNegativeInt | None = None, accepted_prefixes: NonNegativeInt | None = None, sent_prefixes: NonNegativeInt | None = None)`
  - `BgpPeer(is_enabled: bool, is_up: bool, local_as: PositiveInt | None = None, remote_as: PositiveInt | None = None, remote_id: Text | None = None, description: Text | None = None, uptime_seconds: NonNegativeFloat | None = None, address_families: dict[AddressFamily, BgpAddressFamily] | None = None)`
  - `BgpVrf(router_id: Text | None = None, peers: dict[Text, BgpPeer])`
  - `GetBgpNeighborsInput(vrf: Text | None = None)`
  - `GetBgpNeighborsOutput(vrfs: dict[Text, BgpVrf])`
  - `GetBgpNeighbors(Operation[GetBgpNeighborsInput, GetBgpNeighborsOutput])`, `name = "get_bgp_neighbors"`
- `PositiveInt` for the AS numbers rejects both `0` and `-1`, which the spec maps to `None`.

- [ ] **Step 1: Write the failing tests in `tests/getters/test_bgp.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("get_bgp_neighbors") is GetBgpNeighbors

def test_vrf_defaults_to_every_vrf():
    # GetBgpNeighborsInput().vrf is None

@pytest.mark.parametrize("vrf", ["", " "])
def test_blank_vrf_is_rejected_before_any_host_runs(run_fake, vrf):
    # task records that it was called
    # pytest.raises(OperationInputError): run_fake(GetBgpNeighbors, {"vrf": vrf}, task); the task was not called

def test_output_from_the_napalm_example():
    # GetBgpNeighborsOutput(vrfs={"global": BgpVrf(router_id="10.0.1.1", peers={"10.0.0.2": BgpPeer(
    #   local_as=65000, remote_as=65000, remote_id="10.0.1.2", is_up=True, is_enabled=True, description="internal-2",
    #   uptime_seconds=4838400.0, address_families={"ipv4": BgpAddressFamily(sent_prefixes=637213, accepted_prefixes=3142,
    #   received_prefixes=3142)})})})
    # .vrfs["global"].peers["10.0.0.2"].address_families["ipv4"].accepted_prefixes == 3142

@pytest.mark.parametrize(("field", "value"), [("remote_as", 0), ("remote_as", -1), ("local_as", -1),
    ("uptime_seconds", -1.0), ("description", ""), ("remote_id", "")])
def test_napalm_placeholders_are_rejected(field, value):
    # pytest.raises(ValidationError): BgpPeer(is_up=False, is_enabled=True, **{field: value})

def test_negative_prefix_count_is_rejected():
    # pytest.raises(ValidationError): BgpAddressFamily(received_prefixes=-1)

def test_unknown_address_family_is_rejected():
    # pytest.raises(ValidationError): BgpPeer(is_up=True, is_enabled=True, address_families={"l2vpn": BgpAddressFamily()})

def test_no_matching_vrf_is_an_empty_output():
    # GetBgpNeighborsOutput(vrfs={}).vrfs == {}

def test_get_bgp_neighbors_runs_through_nornir(run_fake):
    # task returns vrfs={params.vrf: BgpVrf(peers={})}; run_fake(..., GetBgpNeighborsInput(vrf="global"), task)
    # list(result.result.vrfs) == ["global"]
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/getters/test_bgp.py -v`
Expected: FAIL with `ImportError` for `GetBgpNeighbors`.

- [ ] **Step 3: Implement `getters/bgp.py` and re-export its seven names.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/getters/test_bgp.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/getters/get_bgp_neighbors.md`** from the spec section "5. `get_bgp_neighbors`", including the rule that the global VRF is `"global"` whatever the device calls it.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/getters tests/getters/test_bgp.py docs/operations/getters/get_bgp_neighbors.md
git commit -m "feat: add the get_bgp_neighbors Operation"
```

### Task 7: `DiagnosticCommandError` and `ping`

**Files:**
- Create: `src/nornir_operations/diagnostics/__init__.py`, `src/nornir_operations/diagnostics/ping.py`, `tests/diagnostics/__init__.py`, `tests/diagnostics/test_ping.py`, `docs/operations/diagnostics/ping.md`
- Modify: `src/nornir_operations/exceptions.py`, `tests/test_exceptions.py`, `tests/test_package.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`; `DeviceRejectedError`; `run_fake`.
- Produces:
  - In `nornir_operations.exceptions`: `class DiagnosticCommandError(DeviceRejectedError)` with `action = "the command"`. Its message is `"ping: the device rejected the command"`, followed by `"\n<device_output>"` when `device_output` is set.
  - Re-exported from `nornir_operations.diagnostics`:
    - `PingInput(destination: Text, source: Text | None = None, source_interface: Text | None = None, vrf: Text | None = None, count: PositiveInt = 5, size: PositiveInt = 100, ttl: int = 255, timeout: PositiveInt = 2)`. `count`, `size`, `ttl` and `timeout` use `Field(strict=True)`; `ttl` uses `ge=1, le=255`. A model validator raises `ValueError("set source or source_interface, not both")` when both are set.
    - `PingReply(ip_address: Text | None = None, rtt_ms: NonNegativeFloat | None = None)`
    - `PingOutput(destination: Text, probes_sent: NonNegativeInt, probes_received: NonNegativeInt, rtt_min_ms: NonNegativeFloat | None = None, rtt_max_ms: NonNegativeFloat | None = None, rtt_avg_ms: NonNegativeFloat | None = None, rtt_stddev_ms: NonNegativeFloat | None = None, replies: list[PingReply] = [])`. A model validator rejects `probes_received > probes_sent`, any RTT field set when `probes_received == 0`, and `len(replies) > probes_received`.
    - `Ping(Operation[PingInput, PingOutput])`, `name = "ping"`

- [ ] **Step 1: Write the failing tests**

In `tests/test_exceptions.py`, add `DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist")` to the parametrized lists of the existing tests `test_error_is_an_operation_error`, `test_error_survives_copy_and_pickle` and `test_device_errors_share_a_base`, and add:

```python
def test_diagnostic_command_error_message():
    # str(DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist"))
    #   == "ping: the device rejected the command\n% VRF RED does not exist"
```

In `tests/test_package.py`, add `"nornir_operations.diagnostics"` to `test_subpackages_import`.

In `tests/diagnostics/test_ping.py`:

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("ping") is Ping

def test_defaults_are_the_napalm_defaults():
    # PingInput(destination="10.0.0.1") has count=5, size=100, ttl=255, timeout=2, source=None,
    # source_interface=None, vrf=None

@pytest.mark.parametrize(("field", "value"), [("count", True), ("count", "5"), ("count", 0), ("ttl", 0),
    ("ttl", 256), ("timeout", 0), ("size", 0)])
def test_invalid_numbers_are_rejected(field, value):
    # pytest.raises(ValidationError): PingInput(destination="10.0.0.1", **{field: value})

@pytest.mark.parametrize("field", ["destination", "source", "source_interface", "vrf"])
def test_blank_text_input_is_rejected(field):
    # kwargs = {"destination": "10.0.0.1", field: ""}; pytest.raises(ValidationError): PingInput(**kwargs)

def test_blank_vrf_is_rejected_before_any_host_runs(run_fake):
    # task records that it was called
    # pytest.raises(OperationInputError): run_fake(Ping, {"destination": "10.0.0.1", "vrf": ""}, task)
    # the task was not called

def test_source_and_source_interface_together_are_rejected():
    # pytest.raises(ValidationError): PingInput(destination="10.0.0.1", source="10.0.0.2", source_interface="Loopback0")

def test_output_from_the_napalm_example():
    # PingOutput(destination="8.8.8.8", probes_sent=5, probes_received=5, rtt_min_ms=72.158, rtt_max_ms=72.433,
    #   rtt_avg_ms=72.268, rtt_stddev_ms=0.094, replies=[PingReply(ip_address="1.1.1.1", rtt_ms=72.248),
    #   PingReply(ip_address="2.2.2.2", rtt_ms=72.299)]) builds

def test_no_reply_is_a_normal_output():
    # out = PingOutput(destination="10.0.0.9", probes_sent=5, probes_received=0)
    # out.rtt_avg_ms is None and out.replies == []

def test_rtt_without_replies_is_rejected():
    # pytest.raises(ValidationError): PingOutput(destination="10.0.0.9", probes_sent=5, probes_received=0, rtt_min_ms=0.0)

def test_more_received_than_sent_is_rejected():
    # pytest.raises(ValidationError): PingOutput(destination="x", probes_sent=5, probes_received=6)

def test_more_replies_than_received_is_rejected():
    # pytest.raises(ValidationError): PingOutput(destination="x", probes_sent=5, probes_received=1,
    #   rtt_min_ms=1.0, rtt_max_ms=1.0, rtt_avg_ms=1.0, replies=[PingReply(rtt_ms=1.0), PingReply(rtt_ms=1.0)])

def test_device_rejection_fails_only_the_host(run_fake):
    # task raises DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist")
    # result = run_fake(Ping, PingInput(destination="10.0.0.1", vrf="RED"), task)
    # result.failed is True; result.exception.device_output == "% VRF RED does not exist"
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/test_exceptions.py tests/test_package.py tests/diagnostics/test_ping.py -v`
Expected: FAIL with `ImportError` for `DiagnosticCommandError` and `ModuleNotFoundError` for `nornir_operations.diagnostics`.

- [ ] **Step 3: Add `DiagnosticCommandError` to `exceptions.py`, implement `diagnostics/ping.py`, and re-export its four classes** from `diagnostics/__init__.py`. The package docstring says that these Operations send traffic from the device instead of reading its state.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/test_exceptions.py tests/test_package.py tests/diagnostics/test_ping.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/diagnostics/ping.md`** from the spec section "1. `ping`", including the rule that a platform that cannot honor a default value raises `UnsupportedInput`, the Junos `"Packet loss 100"` conversion, and the drivers that do not implement `ping`.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/exceptions.py src/nornir_operations/diagnostics tests/test_exceptions.py tests/test_package.py tests/diagnostics docs/operations/diagnostics/ping.md
git commit -m "feat: add the ping Operation and DiagnosticCommandError"
```

### Task 8: `traceroute`

**Files:**
- Create: `src/nornir_operations/diagnostics/traceroute.py`, `tests/diagnostics/test_traceroute.py`, `docs/operations/diagnostics/traceroute.md`
- Modify: `src/nornir_operations/diagnostics/__init__.py`

**Interfaces:**
- Consumes: `OperationModel`; `Text`; `DiagnosticCommandError`; `run_fake`.
- Produces (re-exported from `nornir_operations.diagnostics`):
  - `TracerouteInput(destination: Text, source: Text | None = None, vrf: Text | None = None, ttl: int = 255, timeout: PositiveInt = 2)`. `ttl` and `timeout` use `Field(strict=True)`; `ttl` uses `ge=1, le=255`.
  - `TracerouteProbe(ip_address: Text | None = None, host_name: Text | None = None, rtt_ms: NonNegativeFloat | None = None)`
  - `TracerouteHop(probes: dict[PositiveInt, TracerouteProbe])`
  - `TracerouteOutput(destination: Text, hops: dict[PositiveInt, TracerouteHop])`
  - `Traceroute(Operation[TracerouteInput, TracerouteOutput])`, `name = "traceroute"`

- [ ] **Step 1: Write the failing tests in `tests/diagnostics/test_traceroute.py`**

```python
def test_operation_is_registered_under_its_name():
    # OperationRegistry.contract("traceroute") is Traceroute

def test_defaults_are_the_napalm_defaults():
    # TracerouteInput(destination="8.8.8.8") has ttl=255, timeout=2, source=None, vrf=None

@pytest.mark.parametrize(("field", "value"), [("ttl", 0), ("ttl", 256), ("ttl", True), ("timeout", "2")])
def test_invalid_numbers_are_rejected(field, value):
    # pytest.raises(ValidationError): TracerouteInput(destination="8.8.8.8", **{field: value})

def test_output_from_the_napalm_example():
    # TracerouteOutput(destination="8.8.8.8", hops={1: TracerouteHop(probes={1: TracerouteProbe(rtt_ms=1.123,
    #   ip_address="206.223.116.21", host_name="eqixsj-google-gige.google.com")})})
    # .hops[1].probes[1].ip_address == "206.223.116.21"

def test_lost_probe_has_none_values():
    # p = TracerouteProbe(); p.ip_address is None and p.host_name is None and p.rtt_ms is None

@pytest.mark.parametrize("field", ["ip_address", "host_name"])
def test_blank_probe_text_is_rejected(field):
    # pytest.raises(ValidationError): TracerouteProbe(**{field: ""})
    # The NAPALM marker "*" is valid text for the model; the page tells implementers to convert it to None.

@pytest.mark.parametrize("number", [0, -1])
def test_hop_and_probe_numbers_start_at_one(number):
    # pytest.raises(ValidationError): TracerouteOutput(destination="x", hops={number: TracerouteHop(probes={})})
    # pytest.raises(ValidationError): TracerouteHop(probes={number: TracerouteProbe()})

def test_traceroute_runs_through_nornir(run_fake):
    # task returns an output with two hops; result.result.hops[2].probes[1].rtt_ms == 1.586
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `uv run pytest tests/diagnostics/test_traceroute.py -v`
Expected: FAIL with `ImportError` for `Traceroute`.

- [ ] **Step 3: Implement `diagnostics/traceroute.py` and re-export its five classes.**

- [ ] **Step 4: Run the tests and check that they pass**

Run: `uv run pytest tests/diagnostics/test_traceroute.py -v`
Expected: PASS.

- [ ] **Step 5: Write `docs/operations/diagnostics/traceroute.md`** from the spec section "2. `traceroute`", including the conversion of the NAPALM `"*"` markers to `None` and the two IOS-XR error texts that are not verified.

- [ ] **Step 6: Run the checks**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: no error, every test passes.

- [ ] **Step 7: Commit**

```bash
git add src/nornir_operations/diagnostics tests/diagnostics/test_traceroute.py docs/operations/diagnostics/traceroute.md
git commit -m "feat: add the traceroute Operation"
```

### Task 9: Entry points

**Files:**
- Modify: `pyproject.toml`, `tests/test_entry_points.py`

**Interfaces:**
- Consumes: the seven Operation classes of Tasks 2 to 8.
- Produces: seven new lines in `[project.entry-points."nornir.plugins.operations"]`: `get_facts = "nornir_operations.getters:GetFacts"`, `get_interfaces = "nornir_operations.getters:GetInterfaces"`, `get_lldp_neighbors = "nornir_operations.getters:GetLldpNeighbors"`, `get_environment = "nornir_operations.getters:GetEnvironment"`, `get_bgp_neighbors = "nornir_operations.getters:GetBgpNeighbors"`, `ping = "nornir_operations.diagnostics:Ping"`, `traceroute = "nornir_operations.diagnostics:Traceroute"`.

- [ ] **Step 1: Add the seven Operations to `EXPECTED` in `tests/test_entry_points.py`.**

- [ ] **Step 2: Run the test and check that it fails**

Run: `uv run pytest tests/test_entry_points.py -v`
Expected: FAIL, the seven names are missing from the entry points.

- [ ] **Step 3: Add the seven entry points to `pyproject.toml`, then reinstall the package**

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
git commit -m "feat: declare the getter and diagnostics Operations as Nornir entry points"
```

### Task 10: Guide for implementers and README

**Files:**
- Modify: `docs/implementing-operations.md`, `README.md`

No code and no test. Each code example imports only names defined in Tasks 1 to 9 and passes the input model to `nr.run_operation`.

- [ ] **Step 1: Update `docs/implementing-operations.md`:**
  - Rename the title to "Implementing the Operations", because the page now covers every module, and link the three design documents.
  - Add a section "Follow the rules for output models", with the eight rules of the spec section "Rules for every output model", the list of values the models reject, and one example: a task that converts the NAPALM `speed=-1.0` to `speed_mbps=None`.
  - Add `DiagnosticCommandError` to the section "Which error to raise", with the rule that a ping or traceroute without a reply is not an error.
  - Add the table of the spec section "What each NAPALM driver can provide", with its sources.

- [ ] **Step 2: Update `README.md`:** list the five getters under `nornir_operations.getters` and add a `nornir_operations.diagnostics` list with `ping` and `traceroute`, each with a link to its page and a one-line description. Link the two new design documents under "Documentation", and rename the implementer guide link to "Implementing the Operations".

- [ ] **Step 3: Check every relative link of the changed and new pages**

Run: `grep -ohE '\]\([^)#:]+\.md' README.md docs/*.md docs/operations/*/*.md docs/design/*.md | sort -u`
Expected: every listed path exists, relative to the file that contains it.

- [ ] **Step 4: Commit**

```bash
git add docs/implementing-operations.md README.md
git commit -m "docs: add the getter and diagnostics Operations to the implementer guide and README"
```

## Not in this plan

The open questions of the two design documents stay open. None of them changes a model, so no task depends on their answers:

- Whether the NAPALM summary LLDP `port` equals the detail `remote_port` on every driver.
- Whether IOS-XR `LastStateTransitionTime` is a timestamp or a duration.
- Whether NAPALM RTT values are in milliseconds on every driver.
- What the two IOS-XR traceroute error texts mean.
