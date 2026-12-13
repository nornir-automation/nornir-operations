"""Operation that sends ICMP echo requests from the device to a destination."""

from __future__ import annotations

from typing import Annotated

from nornir.core.operations import Operation
from pydantic import Field, NonNegativeFloat, NonNegativeInt, PositiveInt, model_validator

from nornir_operations._models import OperationModel
from nornir_operations._types import Text


class PingInput(OperationModel):
    """Input of ``ping``. The defaults of the numbers are the NAPALM defaults.

    Arguments:
        destination: The address or hostname to send the probes to
        source: The source address of the probes; ``None`` lets the device choose
        source_interface: Use an address of this interface as the source address
        vrf: Send the probes in this VRF; ``None`` and ``"global"`` use the global VRF
        count: The number of probes to send
        size: The size of each probe, in bytes
        ttl: The TTL of each probe, from 1 to 255
        timeout: Seconds to wait for each reply

    """

    destination: Text
    source: Text | None = None
    source_interface: Text | None = None
    vrf: Text | None = None
    count: Annotated[PositiveInt, Field(strict=True)] = 5
    size: Annotated[PositiveInt, Field(strict=True)] = 100
    ttl: Annotated[int, Field(strict=True, ge=1, le=255)] = 255
    timeout: Annotated[PositiveInt, Field(strict=True)] = 2

    @model_validator(mode="after")
    def _one_source(self) -> PingInput:
        if self.source is not None and self.source_interface is not None:
            msg = "set source or source_interface, not both"
            raise ValueError(msg)
        return self


class PingReply(OperationModel):
    """One reply to a probe.

    Arguments:
        ip_address: The address the reply came from
        rtt_ms: The round-trip time of this probe, in milliseconds

    """

    ip_address: Text | None = None
    rtt_ms: NonNegativeFloat | None = None


class PingOutput(OperationModel):
    """Output of ``ping``. The round-trip times are ``None`` when no probe got a reply.

    Arguments:
        destination: The destination the probes were sent to, as given in the input
        probes_sent: The number of probes sent
        probes_received: The number of probes that got a reply
        rtt_min_ms: The shortest round-trip time, in milliseconds
        rtt_max_ms: The longest round-trip time, in milliseconds
        rtt_avg_ms: The average round-trip time, in milliseconds
        rtt_stddev_ms: The standard deviation of the round-trip time, in milliseconds
        replies: One entry for each reply, in the order received

    """

    destination: Text
    probes_sent: NonNegativeInt
    probes_received: NonNegativeInt
    rtt_min_ms: NonNegativeFloat | None = None
    rtt_max_ms: NonNegativeFloat | None = None
    rtt_avg_ms: NonNegativeFloat | None = None
    rtt_stddev_ms: NonNegativeFloat | None = None
    replies: list[PingReply] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent_counts(self) -> PingOutput:
        if self.probes_received > self.probes_sent:
            msg = "probes_received is greater than probes_sent"
            raise ValueError(msg)
        rtts = (self.rtt_min_ms, self.rtt_max_ms, self.rtt_avg_ms, self.rtt_stddev_ms)
        if self.probes_received == 0 and any(rtt is not None for rtt in rtts):
            msg = "a round-trip time is set, but no probe got a reply"
            raise ValueError(msg)
        if len(self.replies) > self.probes_received:
            msg = "replies has more entries than probes_received"
            raise ValueError(msg)
        return self


class Ping(Operation[PingInput, PingOutput]):
    """Send ICMP echo requests from the device, and report how many got a reply and how long each took.

    See ``docs/operations/diagnostics/ping.md``.
    """

    name = "ping"
