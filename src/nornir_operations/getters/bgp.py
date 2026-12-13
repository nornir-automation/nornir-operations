"""Operation that reads the BGP peers of each VRF."""

from __future__ import annotations

from typing import Literal

from nornir.core.operations import Operation
from pydantic import NonNegativeFloat, NonNegativeInt, PositiveInt

from nornir_operations._models import OperationModel
from nornir_operations._types import Text

AddressFamily = Literal["ipv4", "ipv6"]
"""The address families of a BGP peer, as named by NAPALM ``get_bgp_neighbors``."""


class BgpAddressFamily(OperationModel):
    """Prefix counts of one address family of a BGP peer. A count that is not reported is ``None``.

    Arguments:
        received_prefixes: The prefixes received from the peer
        accepted_prefixes: The prefixes accepted from the peer
        sent_prefixes: The prefixes sent to the peer

    """

    received_prefixes: NonNegativeInt | None = None
    accepted_prefixes: NonNegativeInt | None = None
    sent_prefixes: NonNegativeInt | None = None


class BgpPeer(OperationModel):
    """One BGP peer. A value that the device does not report is ``None``.

    Arguments:
        is_enabled: The peer is administratively enabled
        is_up: The session is established
        local_as: The local AS number for this peer
        remote_as: The AS number of the peer
        remote_id: The router ID of the peer
        description: The configured description of the peer
        uptime_seconds: Seconds since the session was established; when it is down, the duration
            of the last session
        address_families: The prefix counts, keyed by ``"ipv4"`` or ``"ipv6"``

    """

    is_enabled: bool
    is_up: bool
    local_as: PositiveInt | None = None
    remote_as: PositiveInt | None = None
    remote_id: Text | None = None
    description: Text | None = None
    uptime_seconds: NonNegativeFloat | None = None
    address_families: dict[AddressFamily, BgpAddressFamily] | None = None


class BgpVrf(OperationModel):
    """The BGP peers of one VRF.

    Arguments:
        router_id: The BGP router ID in this VRF
        peers: The peers, keyed by peer address, as text

    """

    router_id: Text | None = None
    peers: dict[Text, BgpPeer]


class GetBgpNeighborsInput(OperationModel):
    """Input of ``get_bgp_neighbors``.

    Arguments:
        vrf: Read only this VRF; ``"global"`` reads the global VRF, and ``None`` reads every VRF

    """

    vrf: Text | None = None


class GetBgpNeighborsOutput(OperationModel):
    """Output of ``get_bgp_neighbors``.

    Arguments:
        vrfs: The VRFs that run BGP, keyed by VRF name. The global VRF is ``"global"``

    """

    vrfs: dict[Text, BgpVrf]


class GetBgpNeighbors(Operation[GetBgpNeighborsInput, GetBgpNeighborsOutput]):
    """Read the BGP peers of each VRF, with their AS numbers, session state, uptime and prefix counts.

    See ``docs/operations/getters/get_bgp_neighbors.md``.
    """

    name = "get_bgp_neighbors"
