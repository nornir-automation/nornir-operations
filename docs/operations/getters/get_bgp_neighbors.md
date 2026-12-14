# `get_bgp_neighbors`

An engineer runs `get_bgp_neighbors` to read the BGP peers of each VRF of each device: their AS numbers, whether each session is established, its uptime, and the number of prefixes for each address family. For example, to find the sessions that are down after a change, or the peers that send fewer prefixes than expected.

Python classes: `nornir_operations.getters.GetBgpNeighbors`, `GetBgpNeighborsInput`, `GetBgpNeighborsOutput`, `BgpVrf`, `BgpPeer`, `BgpAddressFamily`, `AddressFamily`.

```python
from nornir_operations.getters import GetBgpNeighbors, GetBgpNeighborsInput

results = nr.run_operation(GetBgpNeighbors, GetBgpNeighborsInput(vrf="global")).result()
for host, result in results.items():
    if result[0].failed:
        print(host, "could not be read:", result[0].exception)
        continue
    for vrf in result[0].result.vrfs.values():
        for address, peer in vrf.peers.items():
            if peer.is_enabled and not peer.is_up:
                print(host, address, "is down")
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `vrf` | `str \| None` | `None` | Read only this VRF. `"global"` reads the global VRF. `None` reads every VRF, including the global VRF. An empty or blank value is rejected before any host runs. |

## Output

`GetBgpNeighborsOutput`:

| Field | Type | Meaning |
|---|---|---|
| `vrfs` | `dict[str, BgpVrf]` | The VRFs that run BGP, keyed by VRF name. The global VRF is `"global"`, whatever the device calls it, such as `default` or `master`. |

`BgpVrf`:

| Field | Type | Meaning |
|---|---|---|
| `router_id` | `str \| None` | The BGP router ID in this VRF. |
| `peers` | `dict[str, BgpPeer]` | The peers, keyed by peer address, as text. |

`BgpPeer`:

| Field | Type | Meaning |
|---|---|---|
| `local_as` | `int \| None` | The local AS number for this peer, `> 0`. |
| `remote_as` | `int \| None` | The AS number of the peer, `> 0`. |
| `remote_id` | `str \| None` | The router ID of the peer. |
| `description` | `str \| None` | The configured description of the peer. |
| `is_enabled` | `bool` | The peer is administratively enabled. |
| `is_up` | `bool` | The session is established. |
| `uptime_seconds` | `float \| None` | Seconds since the session was established. When `is_up` is `False`, the duration of the last session. |
| `address_families` | `dict["ipv4" \| "ipv6", BgpAddressFamily] \| None` | The prefix counts for each address family, keyed by `"ipv4"` or `"ipv6"`. Other address families are not reported. |

`BgpAddressFamily`: `received_prefixes`, `accepted_prefixes` and `sent_prefixes`, each an `int | None`, `>= 0`.

## Errors

`get_bgp_neighbors` adds no error. A `vrf` that does not exist, or that has no BGP peer, returns `vrfs={}`. A device or connection failure fails the host with the exception that the connection or the library raises.

## Requirements for an implementation

An implementation must:

- Name the global VRF `"global"`, whatever the device calls it, and accept `vrf="global"`.
- Return `vrfs={}` when `vrf` names a VRF that has no BGP peer or does not exist.
- Drop any address family other than `"ipv4"` and `"ipv6"`, such as `vpnv4` or `l2vpn`. The output model rejects any other key, and the host would fail.


See the [design document](../../design/getter-operations.md#5-get_bgp_neighbors).
