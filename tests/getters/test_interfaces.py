import pytest
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.getters import GetInterfaces, GetInterfacesInput, GetInterfacesOutput, Interface


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("get_interfaces") is GetInterfaces


def test_is_up_and_is_enabled_are_required():
    with pytest.raises(ValidationError):
        Interface(is_up=True)  # ty: ignore[missing-argument] - the test checks that it is rejected


def test_output_from_the_napalm_example():
    output = GetInterfacesOutput(
        interfaces={
            "Ethernet1": Interface(
                is_up=True,
                is_enabled=True,
                description="foo",
                speed_mbps=1000.0,
                mtu_bytes=1500,
                mac_address="FA:16:3E:57:33:62",
                seconds_since_last_flap=3600.0,
            )
        }
    )
    assert output.interfaces["Ethernet1"].speed_mbps == 1000.0


def test_not_reported_values_are_none():
    interface = Interface(is_up=False, is_enabled=True)
    assert interface.description is None
    assert interface.speed_mbps is None
    assert interface.mtu_bytes is None
    assert interface.mac_address is None
    assert interface.seconds_since_last_flap is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("speed_mbps", -1.0),
        ("mtu_bytes", 0),
        ("mtu_bytes", -1),
        ("seconds_since_last_flap", -1.0),
        ("description", ""),
        ("mac_address", "fa:16:3e:57:33:62"),
    ],
)
def test_napalm_placeholders_are_rejected(field, value):
    with pytest.raises(ValidationError):
        Interface(is_up=True, is_enabled=True, **{field: value})


def test_unconverted_value_fails_only_the_host(run_fake):
    def task(task, params):
        return GetInterfacesOutput(interfaces={"Ethernet1": Interface(is_up=True, is_enabled=True, speed_mbps=-1.0)})

    result = run_fake(GetInterfaces, GetInterfacesInput(), task)
    assert result.failed is True
    assert isinstance(result.exception, ValidationError)


def test_get_interfaces_runs_through_nornir(run_fake):
    def task(task, params):
        return GetInterfacesOutput(interfaces={"Ethernet1": Interface(is_up=True, is_enabled=True)})

    result = run_fake(GetInterfaces, GetInterfacesInput(), task)
    assert result.failed is False
    assert result.result.interfaces["Ethernet1"].is_up is True
