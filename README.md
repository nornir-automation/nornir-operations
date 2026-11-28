# nornir-operations

A catalog of [Nornir](https://github.com/nornir-automation/nornir) Operations, with input and output models defined in [Pydantic](https://docs.pydantic.dev/).

An Operation, introduced in [Nornir 3.7.0b1](https://github.com/nornir-automation/nornir/releases/tag/v3.7.0b1), defines one action once, with a typed input model and a typed output model. Each platform and connection implements the action with a plain task. `nr.run_operation(...)` runs, on each host, the task registered for the platform of the host. See the [Operations how-to guide](https://nornir.readthedocs.io/en/develop/howto/operations.html).

This library provides Operations similar to the ones in NAPALM and Scrapli Config:

- `nornir_operations.getters`: Operations that read data from network devices.
- `nornir_operations.config`: Operations that change the configuration of network devices.

> [!NOTE]
> This project is at an early stage and does not contain Operations yet. It depends on Nornir 3.7.0b1, which is a pre-release.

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
