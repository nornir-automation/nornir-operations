import pytest
from nornir.core.exceptions import OperationInputError
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.getters import (
    BgpAddressFamily,
    BgpPeer,
    BgpVrf,
    GetBgpNeighbors,
    GetBgpNeighborsInput,
    GetBgpNeighborsOutput,
)


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("get_bgp_neighbors") is GetBgpNeighbors


def test_vrf_defaults_to_every_vrf():
    assert GetBgpNeighborsInput().vrf is None


@pytest.mark.parametrize("vrf", ["", " "])
def test_blank_vrf_is_rejected_before_any_host_runs(run_fake, vrf):
    calls = []

    def task(task, params):
        calls.append(params)
        return GetBgpNeighborsOutput(vrfs={})

    with pytest.raises(OperationInputError):
        run_fake(GetBgpNeighbors, {"vrf": vrf}, task)
    assert calls == []


def test_output_from_the_napalm_example():
    output = GetBgpNeighborsOutput(
        vrfs={
            "global": BgpVrf(
                router_id="10.0.1.1",
                peers={
                    "10.0.0.2": BgpPeer(
                        local_as=65000,
                        remote_as=65000,
                        remote_id="10.0.1.2",
                        is_up=True,
                        is_enabled=True,
                        description="internal-2",
                        uptime_seconds=4838400.0,
                        address_families={
                            "ipv4": BgpAddressFamily(
                                sent_prefixes=637213, accepted_prefixes=3142, received_prefixes=3142
                            )
                        },
                    )
                },
            )
        }
    )
    address_families = output.vrfs["global"].peers["10.0.0.2"].address_families
    assert address_families is not None
    assert address_families["ipv4"].accepted_prefixes == 3142


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("remote_as", 0),
        ("remote_as", -1),
        ("local_as", -1),
        ("uptime_seconds", -1.0),
        ("description", ""),
        ("remote_id", ""),
    ],
)
def test_napalm_placeholders_are_rejected(field, value):
    with pytest.raises(ValidationError):
        BgpPeer(is_up=False, is_enabled=True, **{field: value})


def test_negative_prefix_count_is_rejected():
    with pytest.raises(ValidationError):
        BgpAddressFamily(received_prefixes=-1)


def test_unknown_address_family_is_rejected():
    with pytest.raises(ValidationError):
        BgpPeer(
            is_up=True,
            is_enabled=True,
            address_families={"l2vpn": BgpAddressFamily()},  # ty: ignore[invalid-argument-type] - rejected
        )


def test_no_matching_vrf_is_an_empty_output():
    assert GetBgpNeighborsOutput(vrfs={}).vrfs == {}


def test_get_bgp_neighbors_runs_through_nornir(run_fake):
    def task(task, params):
        return GetBgpNeighborsOutput(vrfs={params.vrf: BgpVrf(peers={})})

    result = run_fake(GetBgpNeighbors, GetBgpNeighborsInput(vrf="global"), task)
    assert result.failed is False
    assert list(result.result.vrfs) == ["global"]
