# nornir-operations

`nornir-operations` defines 16 Operations for configuration management, data collection and diagnostics. Each Operation gives tasks for different vendors a common name and [Pydantic](https://docs.pydantic.dev/) models for input and output.

## Install

The package requires Python 3.10 or later and is tested on Python 3.10 through 3.15. Running the command below also installs [Nornir](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0) (`>=3.7.0,<4`) and Pydantic (`>=2.7,<3`).

```shell
python -m pip install nornir-operations
```

[Nornir 3.7](https://nornir.readthedocs.io/en/v3.7.0/howto/operations.html) discovers the Operations by name. You can list each Operation and count its installed implementations.

```python
from nornir.core.operations import OperationRegistry

for operation in OperationRegistry.operations():
    print(operation.name, len(operation.implementations))
```

A count of zero means Nornir knows the Operation but has no task to run it. Install a package that provides tasks for your platform and connection, or [register your own task](https://github.com/nornir-automation/nornir-operations/blob/main/docs/implementing-operations.md). For example, with NAPALM tasks registered, `nr.run_operation("get_facts", connection="napalm").result()` collects facts from each host.

## Operations

`nornir_operations.config`: Operations that change the configuration of network devices.

- [`load_config`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/load_config.md): load a candidate configuration without applying it.
- [`diff_config`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/diff_config.md): compare the candidate with the running configuration.
- [`discard_config`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/discard_config.md): remove the candidate without applying it.
- [`commit_config`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/commit_config.md): apply the candidate, optionally with a time limit after which the device reverts it.
- [`confirm_commit`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/confirm_commit.md): confirm a commit that waits for confirmation.
- [`rollback_config`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/rollback_config.md): undo the last commit, or cancel a commit that waits for confirmation.
- [`get_commit_status`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/get_commit_status.md): report whether a commit waits for confirmation.
- [`configure`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/config/configure.md): load, compare, then commit or discard, in one call.

`nornir_operations.getters`: Operations that read data from network devices.

- [`get_config`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/getters/get_config.md): read the running, startup or candidate configuration.
- [`get_facts`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/getters/get_facts.md): read the hostname, vendor, model, serial number, software version and uptime.
- [`get_interfaces`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/getters/get_interfaces.md): read the state, description, speed, MTU and MAC address of every interface.
- [`get_lldp_neighbors`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/getters/get_lldp_neighbors.md): read the LLDP neighbors of each interface.
- [`get_environment`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/getters/get_environment.md): read the fans, temperature sensors, power supplies, CPU usage and memory usage.
- [`get_bgp_neighbors`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/getters/get_bgp_neighbors.md): read the BGP peers of each VRF, their state and their prefix counts.

`nornir_operations.diagnostics`: Operations that send traffic from network devices.

- [`ping`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/diagnostics/ping.md): send ICMP echo requests to a destination and count the replies.
- [`traceroute`](https://github.com/nornir-automation/nornir-operations/blob/main/docs/operations/diagnostics/traceroute.md): trace the path to a destination, hop by hop.

The errors are in `nornir_operations.exceptions`.

## Documentation

- [Configuration workflows](https://github.com/nornir-automation/nornir-operations/blob/main/docs/workflows.md): a change with a dry run, a review before the commit, and a commit with a time limit.
- [Implementing the Operations](https://github.com/nornir-automation/nornir-operations/blob/main/docs/implementing-operations.md): what a package that runs the Operations on a platform must do, and the rules for output models.
- [Design of the configuration Operations](https://github.com/nornir-automation/nornir-operations/blob/main/docs/design/config-operations.md): the choices made, and how they compare with NAPALM and Scrapli Config.
- [Design of the getter Operations](https://github.com/nornir-automation/nornir-operations/blob/main/docs/design/getter-operations.md): the rules for every output model, and how each field maps to NAPALM.
- [Design of the diagnostics Operations](https://github.com/nornir-automation/nornir-operations/blob/main/docs/design/diagnostics-operations.md): `ping`, `traceroute` and `DiagnosticCommandError`.

## Development

The project uses [uv](https://docs.astral.sh/uv/) to manage the environment and the dependencies.

```shell
uv sync                     # create .venv and install the dependencies
uv run ruff format          # format the code
uv run ruff check           # lint the code
uv run ty check             # check the types
uv run pytest               # run the tests
uv build                    # build the sdist and the wheel into dist/
```
