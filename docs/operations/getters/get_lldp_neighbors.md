# `get_lldp_neighbors`

An engineer runs `get_lldp_neighbors` to read the LLDP neighbors of each local interface: the name of each neighbor, its port, its chassis ID, its description and its capabilities. For example, to draw the physical topology of the network, or to check that each uplink is connected to the expected port of the expected switch.

Python classes: `nornir_operations.getters.GetLldpNeighbors`, `GetLldpNeighborsInput`, `GetLldpNeighborsOutput`, `LldpNeighbor`, `LldpCapability`.

```python
from nornir_operations.getters import GetLldpNeighbors, GetLldpNeighborsInput

results = nr.run_operation(GetLldpNeighbors, GetLldpNeighborsInput()).result()
for host, result in results.items():
    if result[0].failed:
        print(host, "could not be read:", result[0].exception)
        continue
    for interface, neighbors in result[0].result.neighbors.items():
        for neighbor in neighbors:
            print(host, interface, "->", neighbor.remote_system_name, neighbor.remote_port)
```

## Input

| Field | Type | Default | Meaning |
|---|---|---|---|
| `interface` | `str \| None` | `None` | Read only the neighbors of this local interface. `None` reads every interface. An empty or blank value is rejected before any host runs. |

## Output

`GetLldpNeighborsOutput`:

| Field | Type | Meaning |
|---|---|---|
| `neighbors` | `dict[str, list[LldpNeighbor]]` | The neighbors, keyed by local interface. One local interface can have several neighbors. An interface without a neighbor is not a key. |

`LldpNeighbor`:

| Field | Type | Meaning |
|---|---|---|
| `parent_interface` | `str \| None` | The aggregate interface that the local interface belongs to, such as `Bundle-Ether8` or `Port-Channel1`. |
| `remote_system_name` | `str \| None` | The system name the neighbor advertises. |
| `remote_system_description` | `str \| None` | The system description the neighbor advertises. |
| `remote_chassis_id` | `str \| None` | The chassis ID the neighbor advertises. |
| `remote_port` | `str \| None` | The port ID the neighbor advertises. |
| `remote_port_description` | `str \| None` | The port description the neighbor advertises. |
| `remote_system_capabilities` | `list[LldpCapability] \| None` | The capabilities the neighbor supports. |
| `remote_system_enabled_capabilities` | `list[LldpCapability] \| None` | The capabilities the neighbor has enabled. |

`LldpCapability` is one of `"other"`, `"repeater"`, `"bridge"`, `"wlan-access-point"`, `"router"`, `"telephone"`, `"docsis-cable-device"` and `"station"`. For the two capability lists, `None` means that they were not read, and `[]` means that the neighbor advertises none.

## Errors

`get_lldp_neighbors` adds no error. An `interface` that does not exist, or that has no neighbor, returns `neighbors={}`. A device or connection failure fails the host with the exception that the connection or the library raises.

## Requirements for an implementation

An implementation must:

- Include a local interface in `neighbors` only when it has at least one neighbor.
- Return `neighbors={}` when `interface` names an interface that has no neighbor or does not exist.
- Use the same local interface names as [`get_interfaces`](get_interfaces.md), so that a caller can join the two outputs.
- Map each capability that the device reports to one of the `LldpCapability` values, such as `mac-bridge` to `bridge`.


See the [design document](../../design/getter-operations.md#3-get_lldp_neighbors).
