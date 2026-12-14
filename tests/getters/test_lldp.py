import pytest
from nornir.core.exceptions import OperationInputError
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.getters import GetLldpNeighbors, GetLldpNeighborsInput, GetLldpNeighborsOutput, LldpNeighbor


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("get_lldp_neighbors") is GetLldpNeighbors


def test_interface_defaults_to_none():
    assert GetLldpNeighborsInput().interface is None


@pytest.mark.parametrize("interface", ["", "  "])
def test_blank_interface_is_rejected_before_any_host_runs(run_fake, interface):
    calls = []

    def task(task, params):
        calls.append(params)
        return GetLldpNeighborsOutput(neighbors={})

    with pytest.raises(OperationInputError):
        run_fake(GetLldpNeighbors, {"interface": interface}, task)
    assert calls == []


def test_several_neighbors_on_one_interface():
    output = GetLldpNeighborsOutput(
        neighbors={
            "Ethernet1": [
                LldpNeighbor(remote_system_name="junos-unittest", remote_port="519"),
                LldpNeighbor(remote_system_name="ios-xrv-unittest", remote_port="Gi0/0/0/0"),
            ]
        }
    )
    assert len(output.neighbors["Ethernet1"]) == 2


def test_summary_neighbor_has_detail_fields_none():
    neighbor = LldpNeighbor(remote_system_name="junos-unittest", remote_port="520")
    assert neighbor.remote_chassis_id is None
    assert neighbor.remote_system_capabilities is None


def test_capabilities_none_and_empty_are_different():
    assert LldpNeighbor(remote_system_capabilities=[]).remote_system_capabilities == []
    assert LldpNeighbor().remote_system_capabilities is None


def test_unknown_capability_is_rejected():
    with pytest.raises(ValidationError):
        LldpNeighbor(remote_system_capabilities=["mac-bridge"])  # ty: ignore[invalid-argument-type] - rejected


def test_blank_text_is_rejected():
    with pytest.raises(ValidationError):
        LldpNeighbor(remote_port_description="")


def test_empty_neighbor_list_is_rejected():
    with pytest.raises(ValidationError):
        GetLldpNeighborsOutput(neighbors={"Ethernet1": []})


def test_no_neighbors_is_an_empty_dictionary():
    assert GetLldpNeighborsOutput(neighbors={}).neighbors == {}


def test_get_lldp_neighbors_runs_through_nornir(run_fake):
    def task(task, params):
        return GetLldpNeighborsOutput(neighbors={params.interface: [LldpNeighbor(remote_system_name="r2")]})

    result = run_fake(GetLldpNeighbors, GetLldpNeighborsInput(interface="Ethernet1"), task)
    assert result.failed is False
    assert list(result.result.neighbors) == ["Ethernet1"]
