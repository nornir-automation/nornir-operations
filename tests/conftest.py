from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from nornir.core import Nornir
from nornir.core.inventory import Defaults, Groups, Host, Hosts, Inventory
from nornir.core.operations import Operation, OperationRegistry
from nornir.plugins.runners import SerialRunner

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from nornir.core.task import Result

PLATFORM = "fake_os"
CONNECTION = "fake"


@pytest.fixture
def run_fake() -> Iterator[Callable[..., Result]]:
    """Run an Operation on one host, with ``task`` registered for the host's platform."""
    registered: list[str] = []

    def _run(operation: type[Operation[Any, Any]], params: Any, task: Callable[..., Any]) -> Result:
        OperationRegistry.register(
            operation=operation.name, platform=PLATFORM, connection=CONNECTION, task=task, replace=True
        )
        registered.append(operation.name)
        inventory = Inventory(
            hosts=Hosts({"h1": Host(name="h1", platform=PLATFORM)}), groups=Groups(), defaults=Defaults()
        )
        nr = Nornir(inventory=inventory, runner=SerialRunner())
        return nr.run_operation(operation, params, connection=CONNECTION).result()["h1"][0]

    yield _run
    for name in registered:
        OperationRegistry.deregister(operation=name, platform=PLATFORM, connection=CONNECTION)
