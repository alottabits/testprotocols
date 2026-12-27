# Proposal: LAN, gateway and routing objects that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `lan-and-routing-records` — maintainer-originated: a test sees the gateway groups, LAN networks, BGP rules and OSPF interfaces a device holds, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

Some reads leave objects out on some families, because the record cannot name them (`GAPS.md`, 2026-12-26,
"objects that a read leaves out on some families"). This proposal takes the cases of `GatewayRedundancy`,
`ApplianceVlans`, `Bgp` and `Ospf`, and one kind that entry does not list: BGP neighbours held as an address range.
The maintainer decided on 2026-12-27 that these needs are solved before 0.14.0. The forms below are proposed and
open to the review. What `vrf` means is proposed in `docs/proposals/2026-12-27-every-rule-shown.md`.

| Item | Contract | Change | Mechanism |
| --- | --- | --- | --- |
| P1 | `RedundancyGroup`, `GatewayRedundancy` | *kind* and *family* join the key | extend |
| P2 | `VlanConfig`, `ApplianceVlans` | *vrf* joins the key; every instance is listed | extend |
| P3 | `VlanConfig`, `ApplianceVlans` | *vlan_id* may be `None`; such a network is found by *name* | deprecate, changed at once |
| P4 | `BgpConfig`, new `AdvertisementRule` | the rules that decide what is advertised | defaulted field |
| P5 | `BgpConfig`, new `BgpNeighborRange`, `AsRange` | neighbours accepted from a range | defaulted field |
| P6 | `OspfConfig` | `unplaced_interfaces`, reported only | defaulted field |
| P7 | `Ospf.list_ospf_processes` | one docstring sentence | driver-only |

### P1 — `RedundancyGroup`: the kind and the address family are part of the key

- **Item**: P1, model and capability protocol.
- **Need**: a test checks that a virtual gateway fails over. `Vlan10` holds HSRP group 1 and VRRP group 1. The
  driver lists the HSRP group only, and the hosts use the other one. Both have the key `(interface, group_id)`, so
  the driver cannot list both. *role* does not tell them apart, and no other member lists gateway groups.
- **Proposed design**:

  ```python
  class RedundancyKind(StrEnum):
      VRRP = "vrrp"
      HSRP = "hsrp"
      WARM_SPARE = "warm_spare"  # the device calls the pair so, whatever runs between the two
      ANYCAST_GATEWAY = "anycast_gateway"  # every node answers for the address; no election

  # RedundancyGroup, added, keyword-only:
      kind: RedundancyKind  # required, as the other new fields of 0.14.0
      family: IpFamily = IpFamily.V4

  # GatewayRedundancy:
      def get_group(self, group_id: int, interface: str | None = ..., *,
                    kind: RedundancyKind = ..., family: IpFamily = IpFamily.V4) -> RedundancyGroup: ...
      def get_group_status(self, group_id: int, interface: str | None, *, kind: RedundancyKind,
                           family: IpFamily = IpFamily.V4) -> RedundancyGroupStatus: ...
      def remove_group(self, group_id: int, interface: str | None, *, kind: RedundancyKind,
                       family: IpFamily = IpFamily.V4) -> None: ...
  ```

  *Docstrings*. The key is `(interface, group_id, kind, family)`. **Added** to `RedundancyGroup`:

  > An address of the other family in *virtual_ip* or *secondary_virtual_ips* is malformed (``ValueError``). An
  > anycast gateway has no number of its own: *group_id* is the VLAN id of its interface, on every family.

  The first sentence **replaces** the one that calls every IPv6 address malformed. **Added** to `get_group`:

  > Omitted, *kind* selects the one group that has the other parts of the key. Where groups of two kinds have them,
  > the call is refused per value (``NotSupportedError``), naming both.

  In the class docstring the paragraph on IPv6 is **replaced**:

  > A driver that does not cover the IPv6 groups refuses ``IpFamily.V6`` per value, leaves those groups out of
  > ``list_groups``, keeps them as held on every write, and says so.

  The `GAPS.md` paragraph of `list_groups` is reworded: "a group of a kind that ``RedundancyKind`` does not name".
  - *Write and removal*: only the group of the full key is touched. A kind the family does not have is refused per value.
  - *Migration*: `get_group(10)` works where one group has the id. Every construction of the record already breaks in
    0.14.0. *Consumer action*: `list_groups` may return more groups.
  - *The other form*: *kind* beside the key. Two groups would then share a key, and the read would have to raise.
- **Mechanism**: `extend`. A lower rung cannot change a key. `get_group_status` and `remove_group` are new in 0.14.0.
- **Placement**: promote — `testprotocols.models.switch_routing`, `testprotocols.gateway_redundancy`.
- **Affected**: every driver of `L3Switch` and `ManagedRouter` fills *kind*; four list a second kind.
- **Neutrality evidence**: 15 reviewed families; UniFi Pro Max refuses the capability.
  - *HSRP and VRRP*: Cisco IOS XE (router) and Catalyst 9300 (IOS First Hop Redundancy Protocols Command Reference,
    `standby`, `fhrp version vrrp v3`; Cisco 8100 Series Secure Routers Software Configuration Guide, "Configure VRRP").
  - *VRRP and an anycast gateway*: Arista EOS (`ip virtual-router address`; EOS User Manual, "Virtual Router Redundancy
    Protocol (VRRP) and DHCP Relay") and AOS-CX (VRRP; `vsx_virtual_ip4`, REST API reference, "Interface").
  - *A warm spare*: Meraki MS355 (MS documentation, "Warm Spare (VRRP) Overview").
  - *VRRP only*: Junos, Juniper EX4400, SR OS, Comware, VRP, FortiOS, OneOS6, RouterOS, FortiSwitchOS.
  - *IPv6 groups with numbers of their own* (so *family* belongs to the key): Junos `vrrp-inet6-group`, SR OS
    `ipv6 vrrp`, Comware `vrrp ipv6 vrid`, VRP `vrrp6 vrid`, FortiOS and FortiSwitchOS `vrrp6`, AOS-CX
    `virtual_ip6_routers`, IOS XE `vrrp <n> address-family ipv6`.
  - unverified: GLBP on IOS XE (the command index lists it; its pages were not read), and the lines of an EOS VRRP group.
    Device check: configure `glbp 1 ip`, or a VRRP group, and read `show running-config`.

### P2 — `VlanConfig.vrf`: a VLAN of another routing instance

- **Item**: P2, model and capability protocol.
- **Need**: a site keeps its guest network, VLAN 40, in a routing instance of its own. On one family `list_vlans`
  leaves VLAN 40 out. On another it lists VLAN 40 as if it were in the main table, and a test that expects traffic
  between VLAN 40 and VLAN 10 fails without a reason. `StaticRoute`, `Bgp` and `Ospf` name a `vrf`; none says which one
  a VLAN is in.
- **Proposed design**, with the *name* and `None` of P3:

  ```python
  # VlanConfig:
      vlan_id: int | None  # P3; still first, still without a default
      vrf: str | None = None  # added, keyword-only

  # ApplianceVlans:
      def get_vlan(self, vlan_id: int | None = None, *, name: str | None = None,
                   vrf: str | None = ...) -> VlanConfig: ...
      def delete_vlan(self, vlan_id: int | None = None, *, name: str | None = None,
                      vrf: str | None = ...) -> None: ...
      def get_dhcp_leases(self, vlan_id: int | None = None, *,
                          vrf: str | None = ...) -> list[DhcpLease]: ...
  ```

  *Docstring of `VlanConfig`*, **added**: "*vrf* is the routing instance the VLAN is in, ``None`` the default one. It
  is part of the key." *Class docstring of `ApplianceVlans`*, **replacing** "the id is unique on the device":

  > A VLAN is identified by ``(vrf, vlan_id)``. In a selector, an omitted *vrf* selects by id alone: the one VLAN that
  > holds the id, in whichever instance. Where VLANs of two instances hold it, the call is refused per value
  > (``NotSupportedError``), naming the instances. ``None`` is the default instance. The family's own name or number for
  > that instance is refused per value, pointing to ``None``. An instance or an id that is not held raises ``KeyError``.

  *`set_vlan`*, **added**:

  > A write of a key the device does not hold creates the VLAN and never changes the one another instance holds under
  > that id. Where the device takes an id once, it rejects the creation, and that is the outcome. A family whose only
  > write form would overwrite the other VLAN refuses it per value, naming its instance; ``delete_vlan`` with that *vrf*
  > is the way out. The write creates no instance: a *vrf* the device does not hold raises ``KeyError``.

  *`get_dhcp_leases`*, **added**: "*vrf* without a VLAN gives the leases of that instance; both omitted, of every one. A
  lease does not name its instance." *`list_vlans`*: "The VLANs of every routing instance are listed."
  - *A lever this costs*: a device may move a VLAN between instances. Here that is a removal and a new VLAN, and the
    settings no read reports are lost.
  - *Migration*: a 0.13.0 call of the three selectors still finds every VLAN it found. One change is at once:
    `set_vlan` of a record without *vrf* now means the default instance. The two meanings cannot stand side by side, and
    the old read did not show the instance. *Consumer action*: a hand-built record for a VLAN of another instance needs
    its *vrf*; build it from the read. `delete_vlan(40)`, and a loop over the list, reach VLANs they could not see before.
  - *The other form*: one driver object per instance; `list_vlans` would still not be every VLAN.
- **Mechanism**: `extend`, with the one change at once named above. A lower rung cannot change a key.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`, `testprotocols.appliance_vlans`.
- **Affected**: the drivers of `SdwanAppliance`. `testoperations.homing` passes *vrf* and *name* only where the record
  has them, so a 0.13.0 record makes the 0.13.0 call. It compares the *vrf* it read before it verifies or deletes: a
  VLAN of another instance under the same id is never taken for the record's. It homes a VLAN of the default instance
  only: `VpnSubnet` names no instance, so another *vrf* is refused before the first write.
- **Neutrality evidence**: 5 reviewed families; each can put a LAN network in a routing instance.

  | Family | Instance of a LAN network | A network without a VLAN id (P3) |
  | --- | --- | --- |
  | VeloCloud (Arista SD-WAN) | `segmentId` (Orchestrator Portal API Guide, `device_settings_lan_network`); "32 VLANs across 16 Segments on an Edge" (Administration Guide, "Configure VLAN for Edges"). Others left out today | none: `vlanId` |
  | Meraki MX | `vrf` with id and name (Dashboard API v1, "Add a VLAN", "Update a VLAN"). Listed today without it; the id is unique in the network | the single LAN; see P3 |
  | Catalyst SD-WAN | the service VPN of the subinterface (configuration groups, "Service VPN"). Others left out today | none: the id is in the name |
  | Prisma SD-WAN | `vrf_context_id` (Prisma SD-WAN API, schema `LANNetworkScreenV3N3`). Not reported today | yes: a name, and no id |
  | FortiGate | `set vrf {integer}` (FortiOS CLI Reference, `config system interface`); the name is the number as text. Not reported today | none: `type vlan` has a `vlanid` |

  unverified: whether two VeloCloud segments may hold one VLAN id. Device check: create VLAN 40 in two segments.

### P3 — `VlanConfig.vlan_id`: a LAN network without a VLAN id

- **Item**: P3, model and capability protocol.
- **Need**: a small site has one untagged LAN, `office`, `192.0.2.0/24`. A test checks its DHCP server. `list_vlans`
  returns `[]`, and the test concludes that the site has no LAN. The record requires an `int`, so the driver can only
  hide the network or make a number up. No other member reads it.
- **Proposed design**: the signatures of P2. *Docstring of `VlanConfig`*, **added**:

  > *vlan_id* ``None`` is a LAN network the device holds without a VLAN id: untagged, or not attached to a port. It is
  > identified by ``(vrf, name)``; with an id, *name* is a label. ``None`` never means that the id was not read.

  *`get_vlan`* and *`delete_vlan`*, **added**:

  > Pass *vlan_id*, or *name* for a network without an id; both or neither is a caller error (``ValueError``). *name* is
  > compared with the networks without an id only. Where two have it, ``get_vlan`` fails with the no-acknowledgement
  > error, naming both, and ``delete_vlan`` removes both, as for an id held twice.

  *`set_vlan`*, **added**: "A record without an id writes the network of that name. A family that holds no such network
  refuses it per value, naming the field." *`list_vlans`*, **added**: "An address on a port itself, on a family that
  holds it as an interface and not as a LAN network, is not listed; ``GAPS.md`` names the case."
  - *Migration*: a type checker shows each place that has to handle `None`. *Consumer action*: a list may hold networks
    without an id. `DhcpLease.vlan_id` keeps its announced change: `None` will mean that the lease shows no VLAN id.
  - *The other form*: `0` for "no id". It is a made-up figure, and `DhcpLease.vlan_id` uses it for "not reported".
- **Mechanism**: `deprecate`, changed at once, as an instance of "The no-period exception"
  (`docs/architecture/precise-types-design.md`). A reviewed family holds networks without an id, so its driver could
  only invent one. A second field would leave the released one required and impossible to fill.
- **Placement**: as P2.
- **Affected**: as P2; the driver of one family lists more.
- **Neutrality evidence**: the table of P2.
  - *Prisma SD-WAN*: the id stands on an element's interface (Prisma SD-WAN API, schemas `LanNetworkVlanMapping`,
    `SubInterface`). The driver knows a VLAN by its own tag; it has to read the interfaces to tell "no id" from "no tag".
  - *Meraki MX, not solved here*: with VLANs off, the network has one LAN (Dashboard API v1, "Return single LAN
    configuration"). The reply holds the subnet, the appliance address, IPv6, `vrf` and a "mandatory DHCP" switch. It does
    not say whether a DHCP server or a relay runs, nor its options. "Return the DHCP subnet information for an
    appliance" gives used and free addresses only. `dhcp_mode` would be a guess, and a read that raises would hide the
    rest. The product has such settings ("any DHCP settings that were configured while VLANs were disabled will be
    deleted", "Configuring VLANs on the MX Security Appliance"). Device check: with VLANs off, set a DHCP option in the
    dashboard and look for it in every appliance call (open choice 1).

### P4 — `BgpConfig.advertisement_rules`: what decides the advertised networks

- **Item**: P4, model.
- **Need**: an administrator's export policy lets a router advertise every network inside `203.0.113.0/24`. A test
  compares `advertised_networks` with the routes the peer receives. The list is empty, the peer gets four routes, and
  the test reports a leak. A prefix in `advertised_networks` would say that this one network is sent, which is false.
  `get_learned_routes` shows what a device learns.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class AdvertisementRule:
      prefix: str | None  # None: the rule is not one prefix with a range of lengths
      min_length: int | None
      max_length: int | None
      words: str  # the rule in the device's own words

  # BgpConfig, added:
      advertisement_rules: tuple[AdvertisementRule, ...] | None = None
  ```

  *Docstring of `AdvertisementRule`*:

  > A rule that decides which networks the process advertises, beside the single networks of ``advertised_networks``.
  > With a *prefix*, the rule accepts every route inside it whose prefix length is from *min_length* to *max_length*,
  > without a further condition. ``orlonger`` on ``203.0.113.0/24`` reads 24 to 32. Every other rule has ``None`` in the
  > three fields, and *words* alone states it: a rejection, a rule with a further condition, a match that is no range of
  > lengths, a redistribution of another protocol's routes, an aggregate, a policy the driver cannot follow.

  *Docstring of `BgpConfig`*, **added**:

  > *advertisement_rules* covers every policy the neighbours of the process export and every such statement of the
  > process, whoever wrote it. So does ``advertised_networks``, for a single network accepted without a condition.
  > Rules stand in the device's order. Where one has no *prefix*, the others alone do not tell what is sent. A filter
  > on one neighbour is not in the list, nor which neighbours a rule serves. A read always gives a tuple. On a write,
  > ``None`` makes no statement, and the value the read gives changes nothing. Any other value is refused per value
  > (``NotSupportedError``): a rule taken away could not be put back through this contract.

  *`get_bgp_config`*: the `GAPS.md` paragraph goes. "A rule of this kind does not make the read raise."
  - *What the test does*: it expects a received route to be in `advertised_networks` or inside a rule with a prefix.
    Where a rule without a prefix is held, it reports "not decided by the configuration read", with the words.
  - *What stays unreadable*: only text the driver cannot take apart into statements raises ("Ambiguous object").
  - *Write*: a network left out of `advertised_networks` is taken out of the policy that holds it, also one another
    hand wrote. The driver states what else uses that policy ("Shared-object scope"). A new one goes where it goes today.
  - *Migration*: a record built without the field keeps the rules. *Consumer action*: on the policy families
    `advertised_networks` may list more, and a write of a shorter list removes those too.
  - *The other form*: strings only. Each test would then parse the words of each vendor.
- **Mechanism**: `defaulted field`, with a new record.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`.
- **Affected**: every driver of `Bgp`. Three read more than their own policy. The four that raise for a redistribution
  give a rule. The others give a rule for a redistribution or an aggregate they hold, and `()` without one.
- **Neutrality evidence**: 18 reviewed families have a `Bgp` driver.
  - *Policies*: Junos and Juniper EX4400 (`route-filter` with `exact`, `orlonger`, `longer`, `upto`, a length range:
    lengths; `through`: words; Junos OS Routing Policy, Firewall Filters, and Traffic Policers User Guide, "Route Filter
    Match Conditions"). SR OS (prefix list `type` `exact`, `longer`, `range`, `through`: lengths; `to`, `address-mask`:
    words; MD-CLI Command Reference Guide 24.10.R1, `configure policy-options prefix-list`). An SR OS `export` may be a
    logical expression of policies: words. The three drivers read the policy they write themselves, and no other.
  - *`network` statements or a list of networks, and redistribution beside them*: the other families. IOS XE, Comware,
    VRP and OneOS6 raise today where a redistribution is held. The FortiOS, FortiSwitchOS, FortiGate and Catalyst SD-WAN
    drivers leave it out and say so. EOS holds it too (`redistribute`; EOS User Manual, BGP), and its driver does not name it.
  - *No list of networks*: Meraki MX.
  - unverified: the default a Junos and an SR OS device applies after the last policy, for a route no rule names. The
    driver states it with its page, or as a device check.

### P5 — `BgpConfig.neighbor_ranges`: neighbours accepted from an address range

- **Item**: P5, model.
- **Need**: a hub accepts BGP sessions from any router in `198.51.100.0/24`, for the AS numbers 65001 to 65010. A test
  reads the configuration to check that a new spoke with AS 65004 will be accepted. `neighbors` is empty, and nothing
  tells that a range is held. `BgpNeighbor.peer_ip` is one address; `get_bgp_neighbors` lists configured neighbours.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class AsRange:
      first: int
      last: int  # equal to first for one number

  @dataclass(frozen=True, kw_only=True)
  class BgpNeighborRange:
      prefix: str
      accepted_as: tuple[AsRange, ...] | None
      group: str | None = None
      enabled: bool = True

  # BgpConfig, added:
      neighbor_ranges: tuple[BgpNeighborRange, ...] | None = None
  ```

  *Docstring of `BgpNeighborRange`*:

  > An address range the device accepts neighbours from, identified by ``(group, prefix)``. *group* is the device's name
  > of its peer group, ``None`` where it has none.
  >
  > *accepted_as* holds the AS numbers a neighbour may have, as a set: the numbers that remain where the device also
  > rejects some, and the device's own number where the range is an internal one. ``None``: the device accepts any
  > number. ``()``: the configuration names no number, and the driver's docstring says what the device then does.
  >
  > *enabled* is the range's own switch, as ``BgpNeighbor.enabled`` is the neighbour's.

  *Docstring of `BgpConfig`*, **added**:

  > *neighbor_ranges* are the ranges the process accepts neighbours from, as a set; a read always gives a tuple. On a
  > write, ``None`` makes no statement and keeps what is held; a tuple states the whole set. A driver sends no command
  > whose only purpose is a peer group or a filter of AS numbers. Where the range's own command creates or removes its
  > group, it is sent, and the driver's docstring says so. A range is refused per value where the family needs a held
  > group and that group is not held, and where the numbers stand in a group or a filter that states others.

  *`get_bgp_neighbors`*, **added**: "A neighbour accepted from a range is not a configured one and is not listed."
  - *Not reported*, and named by each driver: a limit on the number of neighbours, and the group's own switch.
  - *Migration, for P4 and P5*: `None` as "makes no statement" departs from the usual meaning of an omission (question
    12). A 0.13.0 record cannot name what it could not see, and its write must not remove it. The design note records it.
  - *The other form*: one `remote_as: int | None`. `None` would mean "several" and "any", and the test above needs to
    know which.
- **Mechanism**: `defaulted field`, with two new records.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`.
- **Affected**: every driver of `Bgp`: 13 report ranges, and one of them stops raising for the whole read. The others
  give `()` and refuse a range per value.
- **Neutrality evidence**: 18 reviewed families; 13 hold ranges. Four of their drivers state today that ranges are left out,
  eight do not, and RouterOS raises.

  | Family | Form | AS numbers |
  | --- | --- | --- |
  | IOS XE, Catalyst 9300 (IOS IP Routing: BGP Command Reference, "bgp listen", "neighbor remote-as") | `bgp listen range … peer-group` | in the group: `remote-as`, and up to five `alternate-as` |
  | OneOS6 (Data Book, BGP) | `bgp listen range … peer-group` | in the group |
  | VRP (Command Reference, BGP) | `peer <group> listen-net` | in the group: `as-number`, `optional-as` |
  | FortiOS, FortiGate (CLI Reference, `config router bgp`) | `config neighbor-range` | in the `neighbor-group` |
  | EOS (User Manual, "Dynamic BGP Peer Groups", "Peer Filter") | `bgp listen range … peer-group`; creates the group, and its `no` form deletes it | `remote-as`, or a `peer-filter` that accepts and rejects ranges; a missing or empty filter accepts any |
  | AOS-CX (REST API reference, the neighbours of a BGP router) | `listen_ip_range`, one per group | `listen_as_range`, such as `100,65001-65010` |
  | Junos, EX4400 (Junos OS, "AutoVPN on Hub-And-Spoke Devices", "[edit protocols]") | `allow` in a group | `peer-as`, `peer-as-list`; none in an internal group |
  | SR OS (MD-CLI Command Reference Guide 24.10.R1) | `dynamic-neighbor match prefix` in a group | `allowed-peer-as`, such as `65001..65005` |
  | Comware (BGP commands, "peer as-number (for a BGP peer)", "peer ignore") | `peer <address> <mask-length>`, no group; own switch `ignore` | in the same command |
  | RouterOS ("Moving from ROSv6 to ROSv7") | a network as `remote.address`, `listen=yes`, no group; own switch `disabled` | `remote.as`; omitted: any |

  - *A device reaction*: an EOS range that is changed resets the sessions it has accepted. The driver states it.
  - *No range, `()`*: Meraki MX, Prisma SD-WAN, VeloCloud, and Catalyst SD-WAN (a neighbour is an address with a
    `remoteAs`; the BGP feature of its Terraform provider, service and transport VPN). FortiSwitchOS and SR OS can also
    accept neighbours on an interface, without a range. The record does not cover that.
  - unverified: what a device does with a range whose group names no number. Device check, per family: hold one, and let
    a neighbour connect.

### P6 — `OspfConfig.unplaced_interfaces`: an interface whose OSPF area the configuration does not tell

- **Item**: P6, model.
- **Need**: a switch places interfaces in OSPF by network: `network 192.0.2.0/24 area 0`. Its management port gets an
  address by DHCP. If that falls in `192.0.2.0/24`, the port runs OSPF. A test that checks "OSPF runs on `Vlan10` only"
  passes, and the read did not mention the port. An entry in `interfaces` needs an area, which is not known;
  `get_ospf_neighbors` shows an interface only when it has a neighbour.
- **Proposed design**: `OspfConfig` gains, keyword-only, `unplaced_interfaces: tuple[str, ...] = ()`. *Docstring*, **added**:

  > *unplaced_interfaces* names the interfaces of the routing instance for which the configuration does not tell whether
  > the process runs on them: the process places interfaces by network, and the interface has an address the
  > configuration does not state (from DHCP, for example). An interface with an area of its own is in *interfaces*, and
  > so is one that a statement for every address covers. ``()``: there is none, also where the process holds no network
  > statement. It is a finding, not a setting: a write ignores it.

  *`get_ospf_config`*: the `GAPS.md` paragraph goes; "the read does not raise for such an interface". *`set_ospf_config`*,
  **added**:

  > A write that adds or removes a network statement is sent, also while an interface is unplaced: that interface may
  > join or leave OSPF with it. ``OspfConfig.unplaced_interfaces`` names it before and after the write.

  - *Migration*: none. A test that must be sure asserts `unplaced_interfaces == ()`.
  - *The other form*: the area from the live interface table; the configuration record would change with a DHCP lease.
- **Mechanism**: `defaulted field`.
- **Placement**: promote — `testprotocols.models.switch_routing`.
- **Affected**: the drivers of the families with network statements. Some of them also leave out interfaces with a
  *stated* address that a statement places. The record can hold those today, so that is a correction of the driver.
- **Neutrality evidence**: 9 reviewed families place interfaces by network. The others give the interface its area, and
  read `()`: Junos, EX4400, SR OS, AOS-CX, Meraki MS355. UniFi Pro Max refuses the capability.

  | Family | Statement | The driver today |
  | --- | --- | --- |
  | EOS (User Manual, "network area (OSPFv2)") | `network <prefix> area` | leaves a management port with DHCP out, raises for another such interface |
  | IOS XE, Catalyst 9300 (IOS IP Routing: OSPF Command Reference, "network area") | `network <address> <wildcard> area` | reads the interface command only |
  | Comware, VRP (OSPF command references) | `network` in the area view | states that the lines are not reported |
  | OneOS6 (Data Book, "Enabling OSPF") | `network <prefix> area` | leaves an interface without a stated address out |
  | FortiOS, FortiSwitchOS (CLI References, `config router ospf`) | `config network` | reads an empty area; leaves the interface out |
  | RouterOS ("interface-template", "Matcher") | `networks` in a template | raises for a template that names no interface |

  unverified: that a statement matches a DHCP address, per family. Device check: a statement that covers the lease,
  then the live OSPF interface table.

### P7 — `Ospf.list_ospf_processes`: a process only another device can run

- **Item**: P7, capability protocol, docstring only.
- **Need**: a cloud-managed network holds two switch models and one OSPF object, with a setting per routing instance. A
  test of the model without routing instances must know whether its list is complete.
- **Proposed design**: **added**, with no other change:

  > Where one management interface serves several devices, the list holds the processes of the device the driver
  > manages. A process that only another device can run is that device's and is not listed.
- **Mechanism**: `driver-only`. The sentence states what the member already means.
- **Placement**: promote — `testprotocols.ospf`.
- **Affected**: one driver's docstring, which refuses every *vrf* already.
- **Neutrality evidence**: Meraki MS355. The `vrf` of a layer 3 interface "Requires IOS XE 17.18 or higher" (Dashboard API
  v1, the switch routing interfaces), and the MS switches that run IOS XE are the "MS390/C9300-M" (MS documentation, "MS
  Layer 3 Switching and Routing"). unverified: no page says outright that the MS355 has no VRF. Device check: create a
  layer 3 interface there with a `vrf`. If it is accepted, the driver has to read the instance by *vrf*.

## `GAPS.md`

- *Closed* in the entry of 2026-12-26: the VLANs of another segment, the LAN network without a VLAN id, the wider
  filter of `Bgp.get_bgp_config`, the interface of `Ospf.get_ospf_config`, the OSPF settings of another instance.
- *Reworded*: `GatewayRedundancy.list_groups` names a group of a kind without a value (GLBP), with its device check. The
  entry on IPv6 groups stays; it no longer needs a new key.
- *Added*: the single LAN of one appliance family, with its device check; a LAN address on a port itself (2 families),
  which no member of `SdwanAppliance` shows; `VpnSubnet` names no routing instance.

## Verification

- `set(get())` sends nothing with each new field filled; every 0.13.0 call still binds.
- `testoperations.homing` works with a driver of the 0.13.0 signatures, and leaves VLAN 40 of another instance alone.
- On a device: every point marked unverified above.

## Open choices for the maintainer

1. **The single LAN of one family** (P3). Its interface does not show the DHCP settings, so the record would hold a
   guess. Recommended: a `GAPS.md` entry for 0.14.0, and the device check first. The alternative is
   `dhcp_mode: DhcpMode | None`, with `None` for "the device does not report it".
2. **A call without *vrf*** (P2). Recommended: it finds the one VLAN with that id, wherever it is, so that no 0.13.0 call
   changes. The alternative is the default instance only.
3. **How far P4 reaches.** Recommended: every rule of the process, redistribution included, reported and not written.
   The alternative is prefix filters alone; four drivers then keep raising for a redistribution.
4. **The address family in the gateway key now** (P1). Recommended: yes, so that the key changes once. The IPv6 groups
   themselves can follow after the release.
5. **GLBP** (P1). Recommended: a `GAPS.md` entry until its pages are read; then it is one more value of the enum.
