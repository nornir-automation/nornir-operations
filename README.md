# nornir-operations

A catalog of [Nornir](https://github.com/nornir-automation/nornir) Operations, with input and output models defined in [Pydantic](https://docs.pydantic.dev/).

An Operation, introduced in [Nornir 3.7.0b1](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0b1), defines one action once, with a typed input model and a typed output model. Each platform and connection implements the action with a plain task. `nr.run_operation(...)` runs, on each host, the task registered for the platform of the host. See the [Operations how-to guide](https://nornir.readthedocs.io/en/develop/howto/operations.html).

This library defines Operations similar to the methods of NAPALM and Scrapli Config: their names, input and output models, and errors. It does not contain the tasks that run them on a platform; other packages provide those tasks.

> [!NOTE]
> This project is at an early stage. It depends on Nornir 3.7.0b1, which is a pre-release.

## Operations

`nornir_operations.config`: Operations that change the configuration of network devices.

- [`load_config`](docs/operations/config/load_config.md): load a candidate configuration without applying it.
- [`diff_config`](docs/operations/config/diff_config.md): compare the candidate with the running configuration.
- [`discard_config`](docs/operations/config/discard_config.md): remove the candidate without applying it.
- [`commit_config`](docs/operations/config/commit_config.md): apply the candidate, optionally with a time limit after which the device reverts it.
- [`confirm_commit`](docs/operations/config/confirm_commit.md): confirm a commit that waits for confirmation.
- [`rollback_config`](docs/operations/config/rollback_config.md): undo the last commit, or cancel a commit that waits for confirmation.
- [`get_commit_status`](docs/operations/config/get_commit_status.md): report whether a commit waits for confirmation.
- [`configure`](docs/operations/config/configure.md): load, compare, then commit or discard, in one call.

`nornir_operations.getters`: Operations that read data from network devices.

- [`get_config`](docs/operations/getters/get_config.md): read the running, startup or candidate configuration.

The errors are in `nornir_operations.exceptions`.

## Documentation

- [Configuration workflows](docs/workflows.md): a change with a dry run, a review before the commit, and a commit with a time limit.
- [Implementing the configuration Operations](docs/implementing-operations.md): what a package that runs the Operations on a platform must do.
- [Design of the configuration Operations](docs/design/config-operations.md): the choices made, and how they compare with NAPALM and Scrapli Config.

## Install

```shell
pip install nornir-operations
```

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
