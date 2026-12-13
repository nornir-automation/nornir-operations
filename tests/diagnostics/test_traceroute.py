from typing import Any

import pytest
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.diagnostics import (
    Traceroute,
    TracerouteHop,
    TracerouteInput,
    TracerouteOutput,
    TracerouteProbe,
)


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("traceroute") is Traceroute


def test_defaults_are_the_napalm_defaults():
    params = TracerouteInput(destination="8.8.8.8")
    assert (params.ttl, params.timeout) == (255, 2)
    assert params.source is None
    assert params.vrf is None


@pytest.mark.parametrize(("field", "value"), [("ttl", 0), ("ttl", 256), ("ttl", True), ("timeout", "2")])
def test_invalid_numbers_are_rejected(field, value):
    with pytest.raises(ValidationError):
        TracerouteInput(destination="8.8.8.8", **{field: value})


@pytest.mark.parametrize("field", ["destination", "source", "vrf"])
def test_blank_text_input_is_rejected(field):
    kwargs: dict[str, Any] = {"destination": "8.8.8.8", field: " "}
    with pytest.raises(ValidationError):
        TracerouteInput(**kwargs)


def test_output_from_the_napalm_example():
    output = TracerouteOutput(
        destination="8.8.8.8",
        hops={
            1: TracerouteHop(
                probes={
                    1: TracerouteProbe(
                        rtt_ms=1.123, ip_address="206.223.116.21", host_name="eqixsj-google-gige.google.com"
                    )
                }
            )
        },
    )
    assert output.hops[1].probes[1].ip_address == "206.223.116.21"


def test_lost_probe_has_none_values():
    probe = TracerouteProbe()
    assert probe.ip_address is None
    assert probe.host_name is None
    assert probe.rtt_ms is None


@pytest.mark.parametrize("field", ["ip_address", "host_name"])
def test_blank_probe_text_is_rejected(field):
    with pytest.raises(ValidationError):
        TracerouteProbe(**{field: ""})


def test_negative_rtt_is_rejected():
    with pytest.raises(ValidationError):
        TracerouteProbe(rtt_ms=-1.0)


@pytest.mark.parametrize("number", [0, -1])
def test_hop_number_starts_at_one(number):
    with pytest.raises(ValidationError):
        TracerouteOutput(destination="8.8.8.8", hops={number: TracerouteHop(probes={})})


@pytest.mark.parametrize("number", [0, -1])
def test_probe_number_starts_at_one(number):
    with pytest.raises(ValidationError):
        TracerouteHop(probes={number: TracerouteProbe()})


def test_traceroute_runs_through_nornir(run_fake):
    def task(task, params):
        return TracerouteOutput(
            destination=params.destination,
            hops={
                1: TracerouteHop(probes={1: TracerouteProbe(rtt_ms=1.123, ip_address="206.223.116.21")}),
                2: TracerouteHop(probes={1: TracerouteProbe(rtt_ms=1.586, ip_address="209.85.241.171")}),
            },
        )

    result = run_fake(Traceroute, TracerouteInput(destination="8.8.8.8"), task)
    assert result.failed is False
    assert result.result.hops[2].probes[1].rtt_ms == 1.586
