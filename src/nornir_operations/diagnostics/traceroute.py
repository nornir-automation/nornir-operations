"""Operation that traces the path from the device to a destination."""

from __future__ import annotations

from typing import Annotated

from nornir.core.operations import Operation
from pydantic import Field, NonNegativeFloat, PositiveInt

from nornir_operations._models import OperationModel
from nornir_operations._types import Text


class TracerouteInput(OperationModel):
    """Input of ``traceroute``. The defaults of the numbers are the NAPALM defaults.

    Arguments:
        destination: The address or hostname to trace the path to
        source: The source address of the probes; ``None`` lets the device choose
        vrf: Send the probes in this VRF; ``None`` and ``"global"`` use the global VRF
        ttl: The maximum number of hops, from 1 to 255
        timeout: Seconds to wait for each reply

    """

    destination: Text
    source: Text | None = None
    vrf: Text | None = None
    ttl: Annotated[int, Field(strict=True, ge=1, le=255)] = 255
    timeout: Annotated[PositiveInt, Field(strict=True)] = 2


class TracerouteProbe(OperationModel):
    """One probe sent to a hop. Every value is ``None`` when the probe was lost.

    Arguments:
        ip_address: The address that replied
        host_name: The name of the address that replied, when the device resolves it
        rtt_ms: The round-trip time of the probe, in milliseconds

    """

    ip_address: Text | None = None
    host_name: Text | None = None
    rtt_ms: NonNegativeFloat | None = None


class TracerouteHop(OperationModel):
    """One hop on the path.

    Arguments:
        probes: The probes sent to this hop, keyed by probe number, from 1

    """

    probes: dict[PositiveInt, TracerouteProbe]


class TracerouteOutput(OperationModel):
    """Output of ``traceroute``.

    Arguments:
        destination: The destination, as given in the input
        hops: The hops, keyed by hop number, from 1

    """

    destination: Text
    hops: dict[PositiveInt, TracerouteHop]


class Traceroute(Operation[TracerouteInput, TracerouteOutput]):
    """Trace the path from the device to a destination, and report each hop and the round-trip time of each probe.

    See ``docs/operations/diagnostics/traceroute.md``.
    """

    name = "traceroute"
