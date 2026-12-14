import importlib.metadata

from nornir_operations.config import (
    CommitConfig,
    Configure,
    ConfirmCommit,
    DiffConfig,
    DiscardConfig,
    GetCommitStatus,
    LoadConfig,
    RollbackConfig,
)
from nornir_operations.diagnostics import Ping, Traceroute
from nornir_operations.getters import (
    GetBgpNeighbors,
    GetConfig,
    GetEnvironment,
    GetFacts,
    GetInterfaces,
    GetLldpNeighbors,
)

EXPECTED = {
    "load_config": LoadConfig,
    "diff_config": DiffConfig,
    "discard_config": DiscardConfig,
    "commit_config": CommitConfig,
    "confirm_commit": ConfirmCommit,
    "rollback_config": RollbackConfig,
    "get_commit_status": GetCommitStatus,
    "configure": Configure,
    "get_config": GetConfig,
    "get_facts": GetFacts,
    "get_interfaces": GetInterfaces,
    "get_lldp_neighbors": GetLldpNeighbors,
    "get_environment": GetEnvironment,
    "get_bgp_neighbors": GetBgpNeighbors,
    "ping": Ping,
    "traceroute": Traceroute,
}


def test_every_operation_is_declared_as_an_entry_point():
    entry_points = {
        ep.name: ep
        for ep in importlib.metadata.entry_points(group="nornir.plugins.operations")
        if ep.dist is not None and ep.dist.name == "nornir-operations"
    }
    assert set(entry_points) == set(EXPECTED)
    for name, operation in EXPECTED.items():
        assert entry_points[name].load() is operation
