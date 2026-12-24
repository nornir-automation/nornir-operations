from typing import Any

import pytest
from nornir.core.exceptions import OperationInputError
from nornir.core.operations import OperationRegistry
from pydantic import ValidationError

from nornir_operations.diagnostics import Ping, PingInput, PingOutput, PingReply
from nornir_operations.exceptions import DiagnosticCommandError


def test_operation_is_registered_under_its_name():
    assert OperationRegistry.contract("ping") is Ping


def test_defaults_are_the_napalm_defaults():
    params = PingInput(destination="10.0.0.1")
    assert (params.count, params.size, params.ttl, params.timeout) == (5, 100, 255, 2)
    assert params.source is None
    assert params.source_interface is None
    assert params.vrf is None


@pytest.mark.parametrize(
    ("field", "value"),
    [("count", True), ("count", "5"), ("count", 0), ("ttl", 0), ("ttl", 256), ("timeout", 0), ("size", 0)],
)
def test_invalid_numbers_are_rejected(field, value):
    with pytest.raises(ValidationError):
        PingInput(destination="10.0.0.1", **{field: value})


@pytest.mark.parametrize("field", ["destination", "source", "source_interface", "vrf"])
def test_blank_text_input_is_rejected(field):
    kwargs: dict[str, Any] = {"destination": "10.0.0.1", field: ""}
    with pytest.raises(ValidationError):
        PingInput(**kwargs)


def test_blank_vrf_is_rejected_before_any_host_runs(run_fake):
    calls = []

    def task(task, params):
        calls.append(params)
        return PingOutput(destination=params.destination, probes_sent=5, probes_received=0)

    with pytest.raises(OperationInputError):
        run_fake(Ping, {"destination": "10.0.0.1", "vrf": ""}, task)
    assert calls == []


def test_source_and_source_interface_together_are_rejected():
    with pytest.raises(ValidationError, match="set source or source_interface, not both"):
        PingInput(destination="10.0.0.1", source="10.0.0.2", source_interface="Loopback0")


def test_output_from_the_napalm_example():
    output = PingOutput(
        destination="8.8.8.8",
        probes_sent=5,
        probes_received=5,
        rtt_min_ms=72.158,
        rtt_max_ms=72.433,
        rtt_avg_ms=72.268,
        rtt_stddev_ms=0.094,
        replies=[PingReply(ip_address="1.1.1.1", rtt_ms=72.248), PingReply(ip_address="2.2.2.2", rtt_ms=72.299)],
    )
    assert len(output.replies) == 2


def test_no_reply_is_a_normal_output():
    output = PingOutput(destination="10.0.0.9", probes_sent=5, probes_received=0)
    assert output.rtt_avg_ms is None
    assert output.replies == []


@pytest.mark.parametrize("field", ["rtt_min_ms", "rtt_max_ms", "rtt_avg_ms", "rtt_stddev_ms"])
def test_rtt_without_replies_is_rejected(field):
    rtt: dict[str, Any] = {field: 0.0}
    with pytest.raises(ValidationError):
        PingOutput(destination="10.0.0.9", probes_sent=5, probes_received=0, **rtt)


def test_more_received_than_sent_is_rejected():
    with pytest.raises(ValidationError):
        PingOutput(destination="10.0.0.9", probes_sent=5, probes_received=6)


def test_more_replies_than_received_is_rejected():
    with pytest.raises(ValidationError):
        PingOutput(
            destination="10.0.0.9",
            probes_sent=5,
            probes_received=1,
            rtt_min_ms=1.0,
            rtt_max_ms=1.0,
            rtt_avg_ms=1.0,
            replies=[PingReply(rtt_ms=1.0), PingReply(rtt_ms=1.0)],
        )


def test_device_rejection_fails_only_the_host(run_fake):
    def task(task, params):
        raise DiagnosticCommandError(operation="ping", device_output="% VRF RED does not exist")

    result = run_fake(Ping, PingInput(destination="10.0.0.1", vrf="RED"), task)
    assert result.failed is True
    assert result.exception.device_output == "% VRF RED does not exist"


def test_zero_probes_sent_is_rejected():
    with pytest.raises(ValidationError):
        PingOutput(destination="10.0.0.9", probes_sent=0, probes_received=0)
