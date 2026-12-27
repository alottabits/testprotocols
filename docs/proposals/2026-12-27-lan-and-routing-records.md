# Proposal: LAN, gateway and routing objects that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `lan-and-routing-records` — maintainer-originated: a test sees every gateway group, LAN network, BGP neighbour range and OSPF interface a device holds, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

Some reads leave objects out on some families, because the record cannot name them. `GAPS.md` (2026-12-26,
"objects that a read leaves out on some families") lists the cases. This proposal takes those of
`GatewayRedundancy`, `ApplianceVlans`, `Bgp` and `Ospf`. The reading for it found more families than the
entry counts, and one further kind of object: BGP neighbours held as an address range.

| Item | Contract | Change | Mechanism |
| --- | --- | --- | --- |
| P1 | `RedundancyGroup`, `GatewayRedundancy` | *protocol* and *family* join the key | extend |
| P2 | `VlanConfig`, `ApplianceVlans` | *vrf* joins the key; every segment is listed | extend |
| P3 | `VlanConfig`, `ApplianceVlans` | *vlan_id* may be `None`; such a network is found by *name* | deprecate, changed at once |
| P4 | `BgpConfig` | `wider_networks`: advertised filters in the device's own words | defaulted field |
| P5 | `BgpConfig`, new `BgpNeighborRange` | `neighbor_ranges` | defaulted field |
| P6 | `OspfConfig` | `unplaced_interfaces`, reported only | defaulted field |
| P7 | `Ospf.list_ospf_processes` | one docstring sentence | driver-only |

`vrf` has one meaning in P2: the part of the device with its own routes, whatever the family calls it.
`docs/proposals/2026-12-27-every-rule-shown.md` proposes that sentence for `docs/archetypes/README.md`.

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that these needs are solved before
0.14.0. That is a decision on the need. The forms, names and defaults below are proposed here and open to
the review.

### P1 — `RedundancyGroup`: the protocol and the address family are part of the key

- **Item**: P1, models (`RedundancyGroup`, new `RedundancyProtocol`) and the members of `GatewayRedundancy`.
- **Need**: a test checks that a virtual gateway fails over. The interface `Vlan10` holds HSRP group 1 and
  VRRP group 1. The driver lists the HSRP group only. The test finds one gateway, and the gateway its hosts
  use is the other one.

  Checked, and why each fails: the driver cannot list both, since both answer to `(interface, group_id)`.
  *role* is the configured side, not the protocol. No other member lists gateway groups.
- **Proposed design**:

  ```python
  class RedundancyProtocol(StrEnum):
      VRRP = "vrrp"
      HSRP = "hsrp"
      WARM_SPARE = "warm_spare"  # a pair of devices, without a group on an interface
      ANYCAST_GATEWAY = "anycast_gateway"  # every node answers for the address; no election

  # RedundancyGroup, added after `enabled`, keyword-only:
      protocol: RedundancyProtocol | None = None
      family: IpFamily = IpFamily.V4

  # GatewayRedundancy:
      def get_group(self, group_id: int, interface: str | None = ..., *,
                    protocol: RedundancyProtocol | None = None,
                    family: IpFamily = IpFamily.V4) -> RedundancyGroup: ...
  # get_group_status and remove_group take the same two keyword arguments.
  ```

  `IpFamily` and the name *family* are those of `AccessLists`.

  *Docstring of `RedundancyGroup`*, **added**:

  > *protocol* is the protocol the group runs. A read always fills it. ``None`` on a write names no protocol
  > (``GatewayRedundancy.set_group``). *family* is the address family of the group's virtual addresses. Both
  > are part of the key. An address of the other family in *virtual_ip* or *secondary_virtual_ips* is
  > malformed (``ValueError``).

  The last sentence **replaces** the one that calls every IPv6 address malformed.

  *Class docstring of `GatewayRedundancy`*: the key is `(interface, group_id, protocol, family)`. The last
  paragraph is **replaced**:

  > A driver that does not cover the IPv6 groups refuses ``IpFamily.V6`` per value, leaves those groups out of
  > ``list_groups``, leaves them as held on every write, and says so. A group of a protocol that
  > ``RedundancyProtocol`` does not name is outside the capability, in the same way.

  *`get_group`, `get_group_status`, `remove_group`*, **added**:

  > *protocol* ``None`` selects the only group that answers to the other parts of the key. Where groups of two
  > protocols answer, the call is refused per value (``NotSupportedError``), naming both.

  *`set_group`*, **added**:

  > A record whose *protocol* is ``None`` updates the only held group that answers to the other parts of the
  > key. It is refused per value where two answer. Where none does, the group is created in the protocol the
  > driver's docstring names. A protocol the family does not have is refused per value. A write never turns a
  > group of one protocol into another: the other protocol is another group.

  *`list_groups`*: the `GAPS.md` paragraph goes.
  - *Read*: every IPv4 group of each protocol the enumeration names, with *protocol* filled.
  - *Write and removal*: a removal takes the selected group only. The group of the other protocol stays.
  - *Migration*: a call that names no protocol works as before where one group answers. `RedundancyGroup`
    already gains required fields in 0.14.0, so no construction breaks for this item alone. *Consumer
    action*: `list_groups` may return more groups; a test that counts them selects by *protocol*.
  - *The other form*: a field beside the key. Rejected: two groups would then share one key, and the read
    would have to raise.
- **Mechanism**: `extend`. The released `get_group` gains optional keyword arguments; the other two members
  are new in 0.14.0. The record gains two defaulted fields.
- **Placement**: promote — `testprotocols.models.switch_routing`, `testprotocols.gateway_redundancy`; the enum
  is exported from `testprotocols.models`.
- **Affected**: the drivers of `L3Switch` and `ManagedRouter`. Every driver fills *protocol*. Four list a
  second protocol as well. `GAPS.md`: the bullet on `GatewayRedundancy` closes; the entry "`GatewayRedundancy`:
  IPv6 groups" stays open for the groups themselves, and no longer needs a new key.
- **Neutrality evidence**: 15 reviewed families.
  - *Two protocols on one device, HSRP and VRRP*: Cisco IOS XE (router) and Cisco Catalyst 9300. Sources: the
    IOS First Hop Redundancy Protocols Command Reference (`standby`, `fhrp version vrrp v3`, `vrrp`); Cisco 8100
    Series Secure Routers Software Configuration Guide, "Configure VRRP". The router's driver says that VRRP is
    left out. The switch's driver does not say so.
  - *VRRP and a gateway address every node answers for*: Arista EOS. Sources: EOS User Manual, "Virtual Router
    Redundancy Protocol (VRRP) and DHCP Relay"; `ip virtual-router address`. The driver lists the shared address
    only, under the VLAN id, and does not name VRRP. A VRRP group 10 on `Vlan10` would have that same key today.
    AOS-CX holds the same two kinds: VRRP, and the active-gateway columns `vsx_virtual_ip4` and
    `vsx_virtual_ip6` (AOS-CX REST API reference, "Interface"). Neither is VRRP, HSRP or a warm spare, so the
    enumeration needs a fourth value.
  - *VRRP only*: Junos, Juniper EX4400, SR OS, Comware, VRP, FortiOS, OneOS6, RouterOS, FortiSwitchOS.
  - *A warm spare*: Meraki MS355 (MS documentation, "Warm Spare (VRRP) Overview"). The group has no interface.
  - *Refuses the capability*: UniFi Pro Max.
  - *IPv6 groups as objects of their own*: Junos `vrrp-inet6-group`, SR OS `ipv6 vrrp`, Comware
    `vrrp ipv6 vrid`, VRP `vrrp6 vrid`, FortiOS and FortiSwitchOS `vrrp6`, AOS-CX `virtual_ip6_routers`, IOS XE
    `vrrp <n> address-family ipv6`. One number may stand in both families there, so *family* belongs to the key.
    On OneOS6 one number cannot hold both (OneOS6 Data Book, VRRP: "On a single vrid, an IPv4 address and an
    IPv6 address cannot be configured simultaneously").
  - unverified: GLBP on IOS XE. The command index lists it; no page of its commands was read. Device check:
    configure `glbp 1 ip` and read `show running-config` and `show glbp`.
  - unverified: the lines of an EOS VRRP group in `show running-config`. Device check: configure one and read it.

### P2 — `VlanConfig.vrf`: a VLAN of another segment

- **Item**: P2, model (`VlanConfig`) and the members of `ApplianceVlans`.
- **Need**: a site keeps its guest network in a segment of its own. A test checks that VLAN 40, the guest VLAN,
  has a DHCP server. On one family `list_vlans` leaves VLAN 40 out. On another it lists VLAN 40 as if it were
  in the main table, and a test that expects traffic between VLAN 40 and VLAN 10 fails without a reason.

  Checked, and why each fails: the record has no field for the segment, so a driver either hides the VLAN or
  hides the fact. `StaticRoute`, `Bgp` and `Ospf` name a `vrf`; none of them says which one a VLAN is in.
- **Proposed design**:

  ```python
  # VlanConfig, added, keyword-only:
      vrf: str | None = None  # part of the key

  # ApplianceVlans (P3 adds *name*):
      def get_vlan(self, vlan_id: int, *, vrf: str | None = None) -> VlanConfig: ...
      def delete_vlan(self, vlan_id: int, *, vrf: str | None = None) -> None: ...
      def get_dhcp_leases(self, vlan_id: int | None = None, *,
                          vrf: str | None = None) -> list[DhcpLease]: ...
  ```

  *Docstring of `VlanConfig`*, **added**:

  > *vrf* is the routing instance the VLAN is in, by the device's name for it. ``None`` is the instance the
  > driver works in by default, which its docstring names. It is part of the key.

  *Class docstring of `ApplianceVlans`*: "A VLAN is identified by its id (*vlan_id*): the id is unique on the
  device" is **replaced** by:

  > A VLAN is identified by ``(vrf, vlan_id)``. On a family that holds an id once on the whole device, a
  > write of an id that another instance holds is refused per value (``NotSupportedError``), naming that
  > instance: a write never moves a VLAN between instances.

  "Where a device holds the id on two parent interfaces" becomes "… holds the id on two parent interfaces of
  one instance".

  *`get_vlan`* and *`delete_vlan`*, **added**:

  > *vrf* selects the instance, ``None`` the default one. An id that only another instance holds raises
  > ``KeyError``, and the message names that instance. A *vrf* the device does not hold raises ``KeyError``.

  *`get_dhcp_leases`*, **added**:

  > *vrf* belongs to *vlan_id*. Without a VLAN the call returns the leases of every instance, and *vrf* beside
  > no VLAN is a caller error (``ValueError``).

  *`list_vlans`*: "but those named below" and the `GAPS.md` paragraph go. **Added**: "The VLANs of every
  routing instance are listed."
  - *Read*: every VLAN, with *vrf* filled for each one outside the default instance.
  - *Write and removal*: `set_vlan` writes the VLAN of the record's key and no other. The driver does not create
    an instance: a *vrf* the device does not hold raises `KeyError` before anything is sent.
  - *Migration*: calls without *vrf* mean the default instance. *Consumer action*: `list_vlans` may return more
    VLANs. A loop that deletes every VLAN it lists now passes `vrf=v.vrf` and then reaches VLANs it could not
    see before. On a family that listed such VLANs without their instance, `get_vlan(40)` of a guest VLAN now
    raises `KeyError` and names the instance to pass. `testoperations.homing` passes the *vrf* of its record.
  - *The other form*: one driver object per segment. Rejected: `list_vlans` would still not be every VLAN, and
    a test could not see that VLAN 40 stands elsewhere.
- **Mechanism**: `extend`. Optional keyword arguments on three released members, one defaulted field.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`, `testprotocols.appliance_vlans`.
- **Affected**: the drivers of `SdwanAppliance`; `testoperations.homing`. `GAPS.md`: the VLAN part of the bullet
  on another segment closes.
- **Neutrality evidence**: 5 reviewed families; each holds a routing instance on a LAN network.
  - *VeloCloud (Arista SD-WAN)*: a network has a `segmentId` (Orchestrator Portal API Guide,
    `device_settings_lan_network`). Administration Guide, "Configure VLAN for Edges": "You can configure a maximum
    of 32 VLANs across 16 Segments on an Edge." The driver leaves the other segments out. unverified: whether
    two segments may hold one VLAN id. The driver refuses it today. Device check: create VLAN 40 in two
    segments.
  - *Meraki MX*: a VLAN has a `vrf` with an id and a name, and a create or update sets it (Dashboard API v1,
    "Add a VLAN", "Update a VLAN"). The driver lists such a VLAN and does not report its VRF. The VLAN id
    is unique in the network.
  - *Cisco Catalyst SD-WAN*: a LAN subinterface belongs to a service VPN (configuration groups, "Service VPN").
    The driver reads the one the inventory names, which is the default here, and does not list the others.
  - *Prisma SD-WAN*: a LAN network has a `vrf_context_id` (Prisma SD-WAN API, schema `LANNetworkScreenV3N3`; "Get VRF
    segments (v2.0)"). The driver does not report it.
  - *FortiGate*: an interface, VLAN interfaces included, has `set vrf {integer}`, 0 to 63 (FortiOS CLI
    Reference, `config system interface`). The name is then the number as text, and `None` is VRF 0. The driver
    does not report it.

### P3 — `VlanConfig.vlan_id`: a LAN network without a VLAN id

- **Item**: P3, model (`VlanConfig`) and `ApplianceVlans.get_vlan` and `delete_vlan`.
- **Need**: a small site has one untagged LAN, `office`, `192.0.2.0/24`. A test checks its DHCP server.
  `list_vlans` returns `[]`, because the network has no VLAN id. The test concludes that the site has no LAN.

  Checked, and why each fails: the record requires an `int`, so a driver can only hide the network or make a
  number up. No other member reads the subnet and the DHCP server of a LAN network.
- **Proposed design**: `vlan_id: int | None`, still the first field and still without a default.

  ```python
  # ApplianceVlans, with *vrf* of P2:
      def get_vlan(self, vlan_id: int | None = None, *, name: str | None = None,
                   vrf: str | None = None) -> VlanConfig: ...
      def delete_vlan(self, vlan_id: int | None = None, *, name: str | None = None,
                      vrf: str | None = None) -> None: ...
  ```

  *Docstring of `VlanConfig`*, **added**:

  > *vlan_id* ``None`` is a LAN network the device holds without a VLAN id: untagged, or not attached to a
  > port. Such a network is identified by ``(vrf, name)``; with an id, *name* is a label. ``None`` never means
  > that the id was not read. ``0`` is no VLAN id and is a caller error (``ValueError``).

  *`get_vlan`* and *`delete_vlan`*, **added**:

  > Pass *vlan_id*, or *name* for a network without a VLAN id. Both or neither is a caller error
  > (``ValueError``). *name* is compared with the networks without an id only. ``""`` selects the network that
  > has no name. Where two answer, ``get_vlan`` fails with the no-acknowledgement error, naming both, and
  > ``delete_vlan`` removes both, as for an id held twice.

  *`set_vlan`*, **added**:

  > A record without an id writes the network of that name. A family that holds no network without a VLAN id
  > refuses it per value (``NotSupportedError``), naming the field. So does a family that would have to change a
  > setting of the whole device to create or remove one. A write never gives a held network an id or takes its
  > id away.

  *`DhcpLease`*: its announced narrowing stays. `None` there will mean "the device reports no VLAN id for the
  lease", a lease on a network without one included.
  - *Read*: every LAN network. The `GAPS.md` paragraph of `list_vlans` goes (P2).
  - *Migration*: code that sorts or formats `vlan_id` handles `None`; a type checker shows each place. *Consumer
    action*: a list may hold networks without an id. `get_vlan(10)` and `delete_vlan(10)` stay as they are.
    `testoperations.homing` selects by *name* where its record has no id.
  - *The other form*: `0` for "no id". Rejected: it is a made-up figure, and `0` already means "not reported" in
    `DhcpLease.vlan_id`.
- **Mechanism**: `deprecate`, changed at once: a released field widens without a period. Both conditions of
  "The no-period exception" (`docs/architecture/precise-types-design.md`) hold. A reviewed family holds
  networks that have no id, so its driver could only invent one. A second field beside `vlan_id` would leave the
  released one required and still impossible to fill. The design note gains this instance.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`, `testprotocols.appliance_vlans`.
- **Affected**: the drivers of `SdwanAppliance`; two of them list more. `testoperations.homing`. `CHANGELOG.md`:
  one line under *Breaking for driver authors* and one *Consumer action*. `GAPS.md`: the bullet on a LAN network
  without a VLAN id closes.
- **Neutrality evidence**: 5 reviewed families.
  - *Holds such a network — Prisma SD-WAN*: a LAN network has a name and no VLAN id (Prisma SD-WAN API, schema
    `LANNetworkScreenV3N3`). The id stands on an element's interface, in `attached_lan_networks` and
    `sub_interface` (schemas `LanNetworkVlanMapping`, `SubInterface`). The driver knows a VLAN by a tag of its
    own and leaves a network without that tag out. It has to read the interfaces to tell "no id" from "no tag".
  - *Holds such a network — Meraki MX*: with VLANs switched off, the network has one LAN (Dashboard API v1,
    "Return single LAN configuration": subnet, appliance address, `vrf`; no id and no name). It reads
    `vlan_id=None, name=""`. An update is documented ("Update single LAN configuration"). Creating or removing
    it means switching VLANs on or off for the whole network ("Enable/Disable VLANs for the given network"), so
    both are refused. The driver does not mention this LAN.
  - *Refuses it*: VeloCloud (a network carries `vlanId`), Catalyst SD-WAN (the id is part of the subinterface
    name) and FortiGate (an interface of `type vlan` has a `vlanid`). A routed port without a subinterface is an
    interface there, not a LAN network of this capability.
  - unverified: what a Meraki MX answers for the single LAN while VLANs are on. Device check: read both.

### P4 — `BgpConfig.wider_networks`: an advertised filter that covers more than one network

- **Item**: P4, model (`BgpConfig`).
- **Need**: a policy lets the router advertise every network inside `203.0.113.0/24`. A test compares
  `advertised_networks` with the routes its peer receives. The list is empty, the peer gets four routes, and
  the test reports a leak that is none.

  Checked, and why each fails: `203.0.113.0/24` in `advertised_networks` would say that this one network is
  advertised, which is false. `get_learned_routes` shows what a device learns, not what it is set to send.
- **Proposed design**:

  ```python
  # BgpConfig, added:
      wider_networks: tuple[str, ...] | None = None
  ```

  *Docstring of `BgpConfig`*, **added**:

  > *wider_networks* are the advertised filters that cover more, or other, networks than the one prefix they
  > name, each in the device's own words (such as ``203.0.113.0/24 orlonger``). A read always gives a tuple, ``()``
  > where none is held. It is a set. On a write, ``None`` makes no statement and keeps what is held. A tuple
  > states the whole set: a held filter it leaves out is removed. Words the device does not hold are refused
  > per value (``NotSupportedError``), naming them: this field keeps or removes a filter and never creates one.

  *Docstring of `get_bgp_config`*: the `GAPS.md` paragraph is **replaced** by: "An advertised filter that covers
  more than the network it names is in ``BgpConfig.wider_networks``, never in ``advertised_networks``."
  - *Read*: the prefix and the match words, as the driver's docstring describes them.
  - *Write and removal*: a record read and written back changes nothing. `wider_networks=()` removes them all.
    A network in `advertised_networks` that has the prefix of a wider filter is another entry. A family that
    cannot hold both refuses it per value, naming the filter.
  - *Migration*: none. A record built without the field leaves the filters as held, as 0.13.0 did.
  - *The other form*: records with a prefix and a match type in place of the strings. Rejected: the match types
    differ per family, and a retyped `advertised_networks` breaks every caller for the sake of three.
- **Mechanism**: `defaulted field`.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`.
- **Affected**: every driver of `Bgp`. Three report filters; the others give `()`. `GAPS.md`: the bullet on
  `Bgp.get_bgp_config` closes. It counts one router family; the reading found two, and one switch family.
- **Neutrality evidence**: 18 reviewed families have a `Bgp` driver.
  - *Hold it*: Junos and Juniper EX4400 (`route-filter <prefix>` with `orlonger`, `longer`, `upto` and others
    beside `exact`;
    Junos OS Routing Policy, Firewall Filters, and Traffic Policers User Guide, "Route Filter Match
    Conditions"); SR OS (`prefix-list … prefix … type` with `longer`, `range`, `through`, `to` and `address-mask`
    beside `exact`; MD-CLI Command Reference Guide 24.10.R1, `configure policy-options prefix-list`). The
    EX4400 driver and the SR OS driver name what
    they leave out.
  - *Read `()`; one statement names one network*: IOS XE, Catalyst 9300, EOS, Comware, VRP, OneOS6, FortiOS,
    FortiGate, FortiSwitchOS (`network` statements), RouterOS (an address list), AOS-CX, VeloCloud, Catalyst SD-WAN
    and Prisma SD-WAN (a list of networks).
  - *Read `()`; no list of networks*: Meraki MX.

### P5 — `BgpConfig.neighbor_ranges`: neighbours accepted from an address range

- **Item**: P5, model (`BgpConfig`, new `BgpNeighborRange`).
- **Need**: a hub accepts BGP sessions from any router in `198.51.100.0/24`. A test reads the hub's configuration
  to check that a new spoke will be accepted. `neighbors` is empty, and nothing tells the test that a range is
  held. On one family the whole read raises.

  Checked, and why each fails: `BgpNeighbor.peer_ip` is one address and identifies a neighbour. A range there
  would be a neighbour that never has a session. `get_bgp_neighbors` lists configured neighbours only.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class BgpNeighborRange:
      prefix: str
      remote_as: int | None
      group: str | None = None
      enabled: bool = True

  # BgpConfig, added:
      neighbor_ranges: tuple[BgpNeighborRange, ...] | None = None
  ```

  *Docstring of `BgpNeighborRange`*:

  > An address range the device accepts BGP neighbours from. *prefix* is the range, compared by value.
  >
  > *remote_as* is the one AS number a neighbour in the range must have. ``None`` means that the device does
  > not limit the range to one stated number: it accepts several, or any. It never means "not read".
  >
  > *group* is the device's name of the peer group the range belongs to, ``None`` where it belongs to none. A
  > range is identified by ``(group, prefix)``.
  >
  > *enabled* is the range's own switch, as ``BgpNeighbor.enabled`` is the neighbour's.

  *Docstring of `BgpConfig`*, **added**:

  > *neighbor_ranges* are the ranges the process accepts neighbours from. A read always gives a tuple, ``()``
  > where none is held. It is a set. On a write, ``None`` makes no statement and keeps what is held; a tuple
  > states the whole set. A driver creates no peer group and changes none: a new range is refused per value
  > where its *group* is not held, where the family needs a group and *group* is ``None``, and where the group
  > sets the AS number and *remote_as* states another. ``None`` in *remote_as* keeps what a held range accepts
  > where the range reads ``None``; elsewhere it is written where the family can hold a range without a
  > stated number, and is refused per value where it cannot.

  *Docstring of `get_bgp_neighbors`*, **added**: "A neighbour the device accepted from a range is not a
  configured one and is not listed."
  - *Write and removal*: a range the tuple leaves out is removed; its peer group stays. A family that has no
    ranges refuses a non-empty tuple per value.
  - *Migration*: none for a caller. A record built without the field leaves the ranges as held. The family
    that raises today gives a record.
  - *The other form*: a prefix in `BgpNeighbor.peer_ip`. Rejected: the field is the neighbour's identity, and
    `remote_as` is a plain `int` there. A list of AS ranges in place of `remote_as` is open choice 4.
- **Mechanism**: `defaulted field`, with a new record.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`, exported from `testprotocols.models`.
- **Affected**: every driver of `Bgp`: 13 report ranges, the others give `()`. `GAPS.md` has no bullet for this
  kind, so nothing closes there.
- **Neutrality evidence**: 18 reviewed families; 13 hold ranges on the pages read.
  - *A range in a peer group that holds the AS number*: IOS XE and Catalyst 9300 (`bgp listen range … peer-group
    …`, with `remote-as … alternate-as …`; IOS IP Routing: BGP Command Reference, "bgp listen", "neighbor
    remote-as"); OneOS6 (`bgp listen range … peer-group …`; OneOS6 Data Book, BGP); VRP (`peer <group>
    listen-net`, with further numbers in `optional-as`; Command Reference, BGP); FortiOS and FortiGate
    (`config neighbor-range`: `prefix`, `neighbor-group`; FortiOS CLI Reference, `config router bgp`).
  - *A range in a group, the AS number beside it*: EOS (`bgp listen range … peer-group … remote-as` or
    `peer-filter`; EOS User Manual, BGP); AOS-CX (`listen_ip_range` and `listen_as_range` such as
    `100,65001-65010`; REST API reference, the neighbours of a BGP router); Junos and EX4400 (`allow` with `peer-as`
    or `peer-as-list`; Junos OS, "AutoVPN on Hub-And-Spoke Devices", "[edit protocols]"); SR OS
    (`dynamic-neighbor match prefix … allowed-peer-as`; MD-CLI Command Reference Guide 24.10.R1).
  - *A range without a group*: Comware (`peer <address> <mask-length> as-number`, with its own `ignore`; BGP
    commands, "peer as-number (for a BGP peer)", "peer ignore"); RouterOS (a network as `remote.address`
    with `listen=yes`, and its own `disabled`; RouterOS documentation, "Moving from ROSv6 to ROSv7"). These two
    give *enabled* its meaning. An omitted `remote.as` accepts any number on RouterOS.
  - *What the drivers do today*: Comware, EOS, FortiGate and AOS-CX state that ranges are left out. IOS XE,
    Catalyst 9300, VRP, Junos, EX4400, SR OS, FortiOS and OneOS6 leave them out without saying so. RouterOS
    raises.
  - *No range on the pages read, `()`*: FortiSwitchOS (a neighbour group takes an interface only), Meraki MX,
    Prisma SD-WAN and VeloCloud (a neighbour is one address).
  - *Neighbours accepted on an interface, without an address range* (SR OS, FortiSwitchOS): not covered, since
    the record needs a range. Each of the two drivers is to name them as left out.
  - unverified: Catalyst SD-WAN. The driver raises where a neighbour's address is a prefix; the schema read does
    not settle whether the manager accepts one. Device check: save a BGP parcel with the neighbour address
    `198.51.100.0/24`.

### P6 — `OspfConfig.unplaced_interfaces`: an interface whose OSPF area the configuration does not tell

- **Item**: P6, model (`OspfConfig`).
- **Need**: a switch places interfaces in OSPF by network: `network 192.0.2.0/24 area 0`. Its management port
  gets its address by DHCP. If that address falls in `192.0.2.0/24`, the port runs OSPF. The configuration
  cannot tell. A test that checks "OSPF runs on `Vlan10` only" passes, and the read did not mention the port.

  Checked, and why each fails: an entry in `interfaces` needs an area, which is not known. Raising blocks every
  OSPF read on a switch managed over DHCP. `get_ospf_neighbors` shows an interface only when it has a neighbour.
- **Proposed design**:

  ```python
  # OspfConfig, added, keyword-only:
      unplaced_interfaces: tuple[str, ...] = ()
  ```

  *Docstring of `OspfConfig`*, **added**:

  > *unplaced_interfaces* names the interfaces of the process's routing instance for which the configuration
  > does not tell whether the process runs on them: the process places interfaces by network, and the interface
  > has an address the configuration does not state (from DHCP, for example). ``()`` means there is none. An
  > interface with an area of its own is in *interfaces*, whatever its address. The field is reported only: a
  > write ignores it.

  *Docstring of `get_ospf_config`*: the `GAPS.md` paragraph is **replaced** by: "An interface whose place the
  configuration does not tell is named in ``OspfConfig.unplaced_interfaces``; the read does not raise for it."

  *Docstring of `set_ospf_config`*, **added**:

  > A write that would remove a network statement while the device holds an unplaced interface is refused per
  > value (``NotSupportedError``), naming the statement and the interface: the interface could leave OSPF
  > unseen. ``None`` still removes the whole process.

  - *Read*: names, in no particular order. It takes no live state: the read stays a read of the configuration.
  - *Write*: a record read and written back changes nothing. An interface named in *interfaces* that has no
    stated address is refused per value on a family that can place it by network only.
  - *Migration*: none. A test that must be sure asserts `unplaced_interfaces == ()`.
  - *The other form*: read the live interface table and fill in the area. Rejected: it mixes live state into a
    configuration record, and the area then changes with a DHCP lease.
- **Mechanism**: `defaulted field`.
- **Placement**: promote — `testprotocols.models.switch_routing`.
- **Affected**: the drivers of `Ospf` whose family has network statements. `GAPS.md`: the bullet on
  `Ospf.get_ospf_config` closes. The reading also found drivers that do not report interfaces with a *stated*
  address that a network statement places. The record can hold those today, so each is a correction of the
  driver, needs no contract change, and is due with this item.
- **Neutrality evidence**: 9 of the reviewed families place interfaces by network.
  - *EOS*: `network <prefix> area <area>` (EOS User Manual, "network area (OSPFv2)"). The driver leaves a
    management port with a DHCP address out and says so; for any other such interface the read raises.
  - *IOS XE and Catalyst 9300*: `network <address> <wildcard-mask> area <area>` (IOS IP Routing: OSPF Command
    Reference, "network area"), evaluated against the interface's address. The drivers read the interface
    command only and do not mention the statement.
  - *Comware and VRP*: `network` in the area view (OSPF command references). Both drivers state that these lines
    are not reported; the Comware one also names the interfaces they enable.
  - *OneOS6*: the area comes from the statement that matches the interface's configured address (OneOS6 Data
    Book, "Enabling OSPF"). An interface without a stated address is left out of the read.
  - *FortiOS and FortiSwitchOS*: `config network` under `config router ospf` (CLI references). FortiOS reports
    the interfaces that have an `ospf-interface` entry; one without a stated address reads an empty area.
    FortiSwitchOS leaves an interface without a stated address out.
  - *RouterOS*: a template may name `networks` in place of interfaces (RouterOS documentation, "OSPF", "Matcher").
    The driver raises for such a template.
  - *Always `()`; the area is a setting of the interface*: Junos, EX4400, SR OS, AOS-CX, Meraki MS355. UniFi Pro
    Max refuses the capability.
  - unverified: that a DHCP address is matched by a network statement on each family. Device check: a statement
    that covers the lease, then the live OSPF interface table.

### P7 — `Ospf.list_ospf_processes`: a process only another device can run

- **Item**: P7, docstring of `Ospf.list_ospf_processes`.
- **Need**: a cloud-managed network holds two switch models. The network has one OSPF object, with a setting per
  routing instance. The reviewed model has no routing instances; the other one has. A test of the reviewed switch
  lists its OSPF processes and must know whether the other instance is missing from the answer.
- **Proposed design**: no change of a signature. **Added** to the docstring:

  > Where one management interface serves several devices, the list holds the processes of the device the driver
  > manages. A process that only another device can run is that device's and is not listed.

  - *Read, write and removal*: unchanged. The driver refuses every *vrf* already. Its docstring now states the
    fact as such, and no longer as something the read leaves out.
  - *Migration*: none.
  - *The other form*: read the other instance and list it. Rejected: it would report a process that the device
    under test does not run.
- **Mechanism**: `driver-only`. The sentence states what the member already means.
- **Placement**: promote — `testprotocols.ospf`, docstring only.
- **Affected**: one driver's docstring. `GAPS.md`: the words "on 1 other switch family, added on 2026-12-27, the
  OSPF settings of another routing instance, which stand in a reply the driver does not ask for" close. The
  paragraph of the docstring on virtual devices, logical systems and OSPFv3 stays.
- **Neutrality evidence**:
  - *Meraki MS355*: the network's OSPF call takes `vrf`, "Included on networks with IOS XE 17.18 or higher"
    (Dashboard API v1, "Return layer 3 OSPF routing configuration"). The switches that run IOS XE are other
    models: "Catalyst switches (MS390/C9300-M) running IOS XE firmware version" (MS documentation, "MS Layer 3
    Switching and Routing"). `docs/proposals/2026-12-25-routing-processes.md` (P1) already reads the setting as
    not on this model.
  - unverified: no page read says in one sentence that the MS355 has no VRF. Device check: create a layer 3
    interface on an MS355 with a `vrf`. If the call is accepted, the instance is the switch's own, and the
    driver has to read it by *vrf*; the sentence above stays true.
  - The other reviewed families that hold OSPF give one device's configuration, and the sentence changes nothing
    there.

## Verification

- Unit tests of the records: the new fields, their defaults, and `ValueError` for an address of the other
  family, for `vlan_id=0`, and for `get_vlan` with both or neither selector.
- Tests of the signatures: every call of 0.13.0 still binds.
- Per driver, on recorded output: each new object is read; the record read and written back sends nothing; `None`
  in `wider_networks` and `neighbor_ranges` sends nothing for them; a shorter tuple removes only what it leaves
  out; every refusal comes before the first request.
- `testoperations.homing`: a VLAN in another instance, and a network without an id, are homed and verified.
- On a device, per family: every point marked unverified above.

## Open choices for the maintainer

1. **The meaning of `vrf`** (P2). Recommended: the one sentence that
   `docs/proposals/2026-12-27-every-rule-shown.md` proposes, for both proposals. If it is not accepted there, P2
   needs the same decision.
2. **The address family in the key of a gateway group now, or with the IPv6 groups later?** (P1) Recommended: now,
   so that the key changes once. The IPv6 groups themselves can follow after the release.
3. **A gateway protocol the enumeration does not name, such as GLBP** (P1). Recommended: outside the capability,
   and named in the driver's docstring, until its pages are read. The stricter form is a read that raises, which
   blocks every other group on that device.
4. **One AS number or a list of AS ranges on a neighbour range** (P5). Recommended: `int | None`. At least five
   families can limit a range to several numbers, and `None` then says "not one number" without naming them. A
   list would name them, and no test needs that yet.
5. **`None` or `0` for a LAN network without a VLAN id** (P3). Recommended: `None`, changed at once under the
   no-period exception.
