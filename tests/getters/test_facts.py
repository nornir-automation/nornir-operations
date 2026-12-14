import pytest
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.getters import GetFacts, GetFactsInput, GetFactsOutput


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("get_facts") is GetFacts


def test_every_fact_defaults_to_none():
    assert all(value is None for value in GetFactsOutput().model_dump().values())


def test_output_from_the_napalm_example():
    output = GetFactsOutput(
        hostname="eos-router",
        fqdn="eos-router",
        vendor="Arista",
        model="vEOS",
        serial_number="SN0123A34AS",
        os_version="4.14.3-2329074.gaatlantarel",
        uptime_seconds=151005.57332897186,
    )
    assert output.vendor == "Arista"


@pytest.mark.parametrize(("field", "value"), [("uptime_seconds", -1.0), ("serial_number", ""), ("fqdn", " ")])
def test_napalm_placeholders_are_rejected(field, value):
    with pytest.raises(ValidationError):
        GetFactsOutput(**{field: value})


def test_interface_list_is_not_a_field():
    with pytest.raises(ValidationError):
        GetFactsOutput(interface_list=["Ethernet1"])  # ty: ignore[unknown-argument] - the test checks that it is rejected


def test_get_facts_runs_through_nornir(run_fake):
    def task(task, params):
        return GetFactsOutput(hostname="r1")

    result = run_fake(GetFacts, GetFactsInput(), task)
    assert result.failed is False
    assert result.result.hostname == "r1"
