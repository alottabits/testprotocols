# Proposal: LAN, gateway and routing objects that a read leaves out

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `lan-and-routing-records` — maintainer-originated: a test sees the gateway groups, LAN networks, BGP rules and OSPF interfaces a device holds, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

## Summary

Some reads leave objects out on some families, because the record cannot name them (`GAPS.md`, 2026-12-26, "objects that
a read leaves out on some families"). This proposal takes the cases of `GatewayRedundancy`, `ApplianceVlans`, `Bgp` and
`Ospf`, and one kind that entry does not list: BGP neighbours held as an address range. The maintainer decided on
2026-12-27 that these needs are solved before 0.14.0, and that `vrf` names the part of the device with its own routes,
whatever the family calls it, a segment and a service VPN included (accepted). The rule itself, "One meaning of `vrf`",
stands in `docs/proposals/2026-12-27-every-rule-shown.md`. The maintainer's other decisions of that day are at the end.
The rest is open to the review.

**Order.** The `feat:` PR lands after `docs/proposals/2026-12-27-every-rule-shown.md` is accepted. P2 uses its rule "One
meaning of `vrf`" (P1 there); P4, P5 and P6 use its rule "`None` in a request" (P9 there). Neither stands in
`docs/archetypes/README.md` yet.
If the text of one changes before or at its acceptance, the items that use it come back for review.

| Item | Contract | Change | Mechanism |
| --- | --- | --- | --- |
| P1 | `RedundancyGroup`, `GatewayRedundancy` | *kind* and *family* join the key | extend |
| P2 | `VlanConfig`, `ApplianceVlans`, `DhcpLease` | *vrf* joins the key; every instance is listed; a lease names its network | extend |
| P3 | `VlanConfig`, `ApplianceVlans` | *vlan_id* may be `None`; such a network is found by *name* | deprecate, changed at once |
| P4 | `BgpConfig`, new `AdvertisementRule`, `PrefixRange` | the rules that decide what is advertised | defaulted field |
| P5 | `BgpConfig`, new `BgpNeighborRange`, `AsRange` | neighbours accepted from a range | defaulted field |
| P6 | `OspfConfig` | `unplaced_interfaces`, reported only | defaulted field |
| P7 | `Ospf.list_ospf_processes` | one docstring sentence | driver-only |

### P1 — `RedundancyGroup`: the kind and the address family are part of the key

- **Item**: P1, model and capability protocol.
- **Need**: a test checks that a virtual gateway fails over. `Vlan10` holds HSRP group 1 and VRRP group 1. The driver
  lists the HSRP group only, and the hosts use the other one. Both have the key `(interface, group_id)`, so the driver
  cannot list both. *role* does not tell them apart, and no other member lists gateway groups.
- **Proposed design**:
  ```python
  class RedundancyKind(StrEnum):
      VRRP = "vrrp"
      HSRP = "hsrp"
      GLBP = "glbp"  # one member answers for the address, several forward
      WARM_SPARE = "warm_spare"  # the device calls the pair so, whatever runs between the two
      ANYCAST_GATEWAY = "anycast_gateway"  # every node answers for the address; no election
  class GlbpBalancing(StrEnum):
      ROUND_ROBIN = "round_robin"
      HOST_DEPENDENT = "host_dependent"  # a host always gets the same forwarder
      WEIGHTED = "weighted"  # in proportion to the weighting of the members
      OFF = "off"  # held switched off: the active gateway does not divide the hosts
  @dataclass(frozen=True, kw_only=True)
  class GlbpSettings:  # as configured on this member; None: not configured, the device's default
      balancing: GlbpBalancing | None
      weighting: int | None
      weighting_lower: int | None  # below it this member stops forwarding
      weighting_upper: int | None  # above it this member forwards again
  # RedundancyGroup, added, keyword-only:
      kind: RedundancyKind  # required, as the other new fields of 0.14.0
      family: IpFamily = IpFamily.V4
      glbp: GlbpSettings | None = None  # held exactly where kind is GLBP
  # GatewayRedundancy:
      def get_group(self, group_id: int, interface: str | None = ..., *,
                    kind: RedundancyKind = ..., family: IpFamily = IpFamily.V4) -> RedundancyGroup: ...
      def get_group_status(self, group_id: int, interface: str | None, *, kind: RedundancyKind,
                           family: IpFamily) -> RedundancyGroupStatus: ...
      def remove_group(self, group_id: int, interface: str | None, *, kind: RedundancyKind,
                       family: IpFamily) -> None: ...
  ```

  *Docstrings*. The key is `(interface, group_id, kind, family)`. **Added** to `RedundancyGroup`:
  > An address of the other family in *virtual_ip* or *secondary_virtual_ips* is malformed (``ValueError``). So are a
  > GLBP group without *glbp*, a group of another kind with it, and a threshold without *weighting*. An anycast gateway
  > has no number of its own: *group_id* is the VLAN id of its interface, on every family. A write with another number
  > is a caller error (``ValueError``), raised before any request. On an interface without a VLAN id a write is refused
  > per value, and a read that finds one raises the no-acknowledgement error naming the interface, since a number would
  > be made up.

  The first sentence **replaces** the one that calls every IPv6 address malformed. **Added** to `get_group`:
  > Deprecated: omitting *kind*. It becomes required together with *interface*, at the same removal. Until then an
  > omitted *kind* selects the one group that has the other parts of the key, and the driver warns as for *interface*.
  > Where groups of two kinds have them, the call is refused per value (``NotSupportedError``), naming both.

  **Added** to `list_groups`: "A group of a protocol that no ``RedundancyKind`` names raises, naming the group."
  **Added** to `remove_group` and `set_group`: "Where no cited page shows how a group of one kind is removed,
  ``remove_group`` refuses that kind and ``set_group`` refuses to create one, per value. Both lift together."

  In the class docstring the paragraph on IPv6 is **replaced**:
  > A driver that does not cover the IPv6 groups refuses ``IpFamily.V6`` per value, leaves those groups out of
  > ``list_groups``, keeps them as held on every write, and says so.

  In `docs/archetypes/README.md`, "Read and write reach", the clause that gives the key as the reason becomes: "and a
  driver of `GatewayRedundancy` that does not cover the IPv6 groups leaves them out and says so".

  The `GAPS.md` paragraph of `list_groups` goes. **Added** to `RedundancyKind`, for a group with several forwarders:
  > ``GLBP``: one member, the active gateway, answers for the virtual address. It assigns a virtual MAC address to each
  > member that forwards and gives hosts different ones, so several members carry traffic at once. *role*, *priority*
  > and *preempt* are this member's settings for the election of the active gateway, not its settings as a forwarder.
  > ``RedundancyState.ACTIVE`` and *active_address* are about the active gateway too: ``STANDBY`` or ``INIT`` never says
  > that this member forwards nothing.

  - *GLBP, not reported*, and named by the driver: the forwarders with their MAC addresses and states, their own
    preemption, tracked objects, timers and authentication. A test of who carries the traffic measures it.
  - *GLBP, a write*: it sends *glbp* too, and keeps the settings above. A `None` over a configured value removes it
    where a page shows that form, and is refused per value elsewhere, as for *preempt*. For *balancing*, `None` (nothing
    configured, the default method) and `OFF` are two states; no page shows the way from a held method back to `None`.
    On a new group the address goes last: the group runs as soon as it has one. A removal takes the whole group: the
    addresses first, so that the group stops, then its other settings (one exception while a *balancing* is held: the
    evidence below, *unverified*). *A read*: a group that learns its address from
    another member holds none.
  - *Write and removal*: only the group of the full key is touched. A kind the family lacks is refused per value.
  - *Migration*: `get_group(10)` works where one group has the id. *Consumer action*: a construction without *kind*
    raises `TypeError`; pass *interface* and *kind* to `get_group`; `list_groups` may return more.
  - *The other form*: *kind* beside the key; two groups would share a key, and the read would raise.
- **Mechanism**: `extend`
  A lower rung cannot change a key. `get_group_status` and `remove_group` are new in 0.14.0. The required *kind* breaks
  construction: a further case of the departure of 2026-12-11, item 3, in `docs/architecture/precise-types-design.md`.
- **Placement**: promote — `testprotocols.models.switch_routing`, `testprotocols.gateway_redundancy`.
- **Affected**: every driver of `L3Switch` and `ManagedRouter` fills *kind*; four list a second kind, two also GLBP.
- **Neutrality evidence**: 15 reviewed families; UniFi Pro Max refuses the capability.
  - *HSRP and VRRP*: Cisco IOS XE (router) and Catalyst 9300 (IOS First Hop Redundancy Protocols Command Reference,
    `standby`, `fhrp version vrrp v3`; Cisco 8100 Series Secure Routers Software Configuration Guide, "Configure VRRP").
  - *VRRP and an anycast gateway*: Arista EOS (`ip virtual-router address`; EOS User Manual, "Virtual Router Redundancy
    Protocol (VRRP) and DHCP Relay") and AOS-CX (VRRP; `vsx_virtual_ip4`, REST API reference, "Interface").
  - *A warm spare*: Meraki MS355 (MS documentation, "Warm Spare (VRRP) Overview"). *VRRP only*: Junos, Juniper EX4400,
    SR OS, Comware, VRP, FortiOS, OneOS6, RouterOS, FortiSwitchOS.
  - *IPv6 groups with numbers of their own* (so *family* belongs to the key): Junos `vrrp-inet6-group`, SR OS `ipv6
    vrrp`, Comware `vrrp ipv6 vrid`, VRP `vrrp6 vrid`, FortiOS and FortiSwitchOS `vrrp6`, AOS-CX `virtual_ip6_routers`,
    IOS XE `vrrp <n> address-family ipv6`.
  - *GLBP*: Cisco IOS XE (router; Network Services Configuration Guide, IOS XE 17.x, "Configuring GLBP") and Catalyst
    9300, since 16.12.1 (IP Addressing Services Configuration Guide, IOS XE 17.16.x, "Configuring GLBP"). Both: the
    active gateway "is also responsible for answering" ARP; `glbp <n> priority` (default 100); `glbp <n> preempt` (off
    by default; that of a forwarder is on, after 30 seconds); a gateway is active, standby or in a listen state. Both
    guides also give `glbp <n> load-balancing [host-dependent | round-robin | weighted]`, a state of its own under `no
    glbp load-balancing`, and `glbp <n> weighting <maximum> [lower <n>] [upper <n>]`.
  - *GLBP, the router guide only*: `glbp <n> ip [<address> [secondary]]`; `secondary` adds an address (the glossary says
    "only one virtual IP address"; the procedure is followed). `show glbp` prints "State is Active" for the gateway, and
    again under each forwarder: the driver reads the first. Speak and Listen are `INIT`.
  - *GLBP, the command reference* (Cisco IOS First Hop Redundancy Protocols Command Reference, A through I, the entries
    "glbp ip" to "glbp weighting"). *Removal*: "To disable GLBP, use the no form", `no glbp <n> ip [<address>
    [secondary]]`, and for IPv6 `no glbp <n> ipv6 [<address> | autoconfig]`. So neither refusal is needed. *Back to the
    default*: `no glbp <n> priority <level>`, `no glbp <n> preempt`, `no glbp <n> weighting` (100, lower 1, upper the
    maximum). *Balancing*: round-robin is the default; `no glbp <n> load-balancing` is "To disable load balancing",
    which is `OFF`. *IPv6*: `glbp <n> ipv6 [<address> | autoconfig]`, without `secondary`; no IOS XE release is named.
  - unverified, on none of the three: whether the last `no glbp <n> ip` takes the group's other lines along (until then
    the driver sends the `no` form of each, and `remove_group` refuses per value a group whose *balancing* is held,
    naming that line: its `no` form is a setting, so the group would still be read. For as long as it does,
    `set_group` refuses per value a *balancing* that is not `None` where the found group holds none, a new group
    included: the ground is "no way back" ("Refusal grounds"), the way out *balancing* `None`. Both refusals lift
    together, when the check or a cited page shows a form that takes the line away); how the lines print, the
    default method included; whether IPv4 and IPv6 may share a number; `show glbp` on a member that is not active (its
    entry is in another volume). Device check: on three members (one a Catalyst 9300) set a group with every setting
    named here and `glbp 1 ipv6 autoconfig`, read `show running-config` and `show glbp`, remove it, and read again.
  - unverified: the lines of an EOS VRRP group. Device check: configure one and read `show running-config`.

### P2 — `VlanConfig.vrf`: a VLAN of another routing instance

- **Item**: P2, model and capability protocol.
- **Need**: a site keeps its guest network, VLAN 40, in a routing instance of its own. On one family `list_vlans` leaves
  VLAN 40 out. On another it lists VLAN 40 as if it were in the main table, and a test that expects traffic between VLAN
  40 and VLAN 10 fails without a reason. No other read says which instance a VLAN is in.
- **Proposed design**, with the *name* and `None` of P3:
  ```python
  # VlanConfig:
      vlan_id: int | None  # P3; still first, still without a default
      vrf: str | None = None  # added, keyword-only
  # ApplianceVlans:
      def get_vlan(self, vlan_id: int | None = None, *, name: str | None = None,
                   vrf: str | None = None) -> VlanConfig: ...
      def delete_vlan(self, vlan_id: int | None = None, *, name: str | None = None,
                      vrf: str | None = None) -> None: ...
      def get_dhcp_leases(self, vlan_id: int | None = None, *,
                          vrf: str | None = ...) -> list[DhcpLease]: ...
  class LeaseVrf(Enum):
      NOT_REPORTED = "not_reported"  # the device does not say which instance the lease is in
  # DhcpLease, added, keyword-only:
      vrf: str | LeaseVrf | None = LeaseVrf.NOT_REPORTED
      network_name: str | None = None
  ```

  *Docstring of `VlanConfig`*, **added**: "*vrf* is the routing instance the VLAN is in, ``None`` the default one. It is
  part of the key." *Class docstring of `ApplianceVlans`*, **replacing** "the id is unique on the device":
  > A VLAN is identified by ``(vrf, vlan_id)``. *vrf* ``None``, also when omitted, is the default instance. An id that
  > is not held in the instance raises ``KeyError``; where only another instance holds it, the error names that
  > instance. For an instance that is not held, see `docs/archetypes/README.md`, "One meaning of `vrf`". Only
  > ``get_dhcp_leases`` differs: there an omitted *vrf* is no filter.

  *`set_vlan`*, **added**:
  > A write of a key the device does not hold creates the VLAN and never changes the one another instance holds under
  > that id. Where the device takes an id once, it rejects the creation, and that is the outcome. A family whose only
  > write form would overwrite the other VLAN refuses it per value, naming its instance; ``delete_vlan`` with that *vrf*
  > is the way out. The write creates no instance.

  *`list_vlans`*: "The VLANs of every routing instance are listed." *`get_dhcp_leases`*, **added**:
  > *vrf* is a filter here, as *vlan_id* is: omitted, it filters nothing, and ``None`` is the default instance. A lease
  > whose instance the device does not say is never left out for it: a call with a *vrf* returns the leases of that
  > instance and those with ``LeaseVrf.NOT_REPORTED``, which may be in it. The caller tells them apart by the field.

  *Docstring of `DhcpLease`*, **added**:
  > *vrf* is the routing instance of the lease's network, ``None`` the default one. A driver takes it from the lease, or
  > from the network the lease names. Where neither tells, it is ``LeaseVrf.NOT_REPORTED``, which never means the
  > default instance. *network_name* is ``VlanConfig.name`` of a network without a VLAN id, and ``None`` where the lease
  > names no such network. *vlan_id* keeps its meaning: "not reported" says that the lease shows no VLAN id.

  `LeaseVrf` has the form of `WanUnreported`, whose text covers the parts of a WAN connection only.
  - *A lever this costs*: a device's move of a VLAN is here a removal and a new VLAN, without the unreported settings.
  - *Migration*: changed at once. A call or a record without *vrf* now means the default instance, as everywhere else.
    The old read did not show the instance, so its result was silently wrong. *Consumer action*: on the three families
    that list such VLANs today, `get_vlan(40)`, `delete_vlan(40)` and `set_vlan` of a hand-built record no longer reach
    VLAN 40 of another instance; the two selectors raise `KeyError` with its name. Pass *vrf*. A clean-up loop becomes
    `delete_vlan(v.vlan_id, name=v.name if v.vlan_id is None else None, vrf=v.vrf)`, and it may reach more VLANs.
  - *The other form*: one driver object per instance; `list_vlans` would still not be every VLAN.
- **Mechanism**: `extend`
  With the one change at once named above. A lower rung cannot change a key.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`, `testprotocols.appliance_vlans`.
- **Affected**: the drivers of `SdwanAppliance`. `testoperations.homing` homes a VLAN of the default instance only,
  since `VpnSubnet` names no instance: it refuses a record with a *vrf* before the first write. It passes *name* only
  for a record without an id, so a 0.13.0 record makes the 0.13.0 call.
- **Neutrality evidence**: 5 reviewed families; each can put a LAN network in a routing instance.

  | Family | Instance of a LAN network | A network without a VLAN id (P3) |
  | --- | --- | --- |
  | VeloCloud (Arista SD-WAN) | `segmentId` (Orchestrator Portal API Guide, `device_settings_lan_network`); "32 VLANs across 16 Segments on an Edge" (Administration Guide, "Configure VLAN for Edges"). Others left out today | none: `vlanId` |
  | Meraki MX | `vrf` (Dashboard API v1, "Add a VLAN", "Update a VLAN"): a request takes the id, the reply gives id and name. The driver reports the name and looks the id up; `"0"` is the default instance, refused in favour of `None`. Listed today without it; the VLAN id is unique in the network | the single LAN; see P3 |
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
    without an id. `DhcpLease.vlan_id` keeps its announced change; `network_name` (P2) tells a network without an id.
  - *The other form*: `0`, a made-up figure that `DhcpLease.vlan_id` uses for "not reported".
- **Mechanism**: `deprecate`
  Changed at once, as an instance of "The no-period exception" (`docs/architecture/precise-types-design.md`). A reviewed
  family holds networks without an id, so its driver could only invent one. A second field would leave the released one
  required and impossible to fill.
- **Placement**, **Affected**: as P2.
- **Neutrality evidence**: the table of P2.
  - *Prisma SD-WAN*: the id stands on an element's interface (Prisma SD-WAN API, schemas `LanNetworkVlanMapping`,
    `SubInterface`). The driver knows a VLAN by its own tag; it has to read the interfaces as well.
  - *Meraki MX, not solved here*: with VLANs off, the network has one LAN (Dashboard API v1, "Return single LAN
    configuration"). The reply does not say whether a DHCP server or a relay runs, nor its options; "Return the DHCP
    subnet information for an appliance" gives used and free addresses only. The product has such settings ("Configuring
    VLANs on the MX Security Appliance"), so `dhcp_mode` would be a guess. Device check: with VLANs off, set a DHCP
    option in the dashboard and look for it in every appliance call (decision 1).

### P4 — `BgpConfig.advertisement_rules`: what decides the advertised networks

- **Item**: P4, model.
- **Need**: an administrator's export policy lets a router advertise every network inside `203.0.113.0/24`. A test
  compares `advertised_networks` with the routes the peer receives. The list is empty, the peer gets four routes, and
  the test reports a leak. A prefix in `advertised_networks` would say that this one network is sent, which is false.
  `get_learned_routes` shows what a device learns.
- **Proposed design**:
  ```python
  @dataclass(frozen=True, kw_only=True)
  class PrefixRange:
      prefix: str
      min_length: int
      max_length: int
  @dataclass(frozen=True, kw_only=True)
  class AdvertisementRule:
      match: PrefixRange | None  # None: the rule is not one prefix with a range of lengths
      words: str  # the rule in the device's own words, with the name of its policy
  # BgpConfig, added:
      advertisement_rules: tuple[AdvertisementRule, ...] | None = None
  ```

  *Docstring of `AdvertisementRule`*:
  > A rule that decides which networks the process advertises, beside the single networks of ``advertised_networks``.
  > With a *match*, the rule accepts every route inside *prefix* whose prefix length is from *min_length* to
  > *max_length*, without a further condition. A rule for ``203.0.113.0/24`` and every longer prefix reads 24 to 32. One
  > network accepted without a condition is never a rule: it stands in ``advertised_networks`` only. Every other rule
  > has ``None``, and *words* alone states it: a rejection, a rule with a further condition, a match that is no range of
  > lengths, a redistribution of another protocol's routes, an aggregate, a policy the driver cannot follow.

  *Docstring of `BgpConfig`*, **added**:
  > *advertisement_rules* covers every policy the neighbours of the process export and every such statement of the
  > process, whoever wrote it. So does ``advertised_networks``, for a single network accepted without a condition. The
  > statements of the process come first, then the policies in the order the configuration first names them, each once,
  > with its rules in its own order. Where one has no *match*, the others alone do not tell what is sent. A filter on
  > one neighbour is not in the list, nor which neighbours a rule serves. A read always gives a tuple. On a write,
  > ``None`` makes no statement, and the value the read gives changes nothing. Any other value is refused per value
  > (``NotSupportedError``): a rule taken away could not be put back through this contract.

  *`get_bgp_config`*: the `GAPS.md` paragraph goes. "A rule of this kind does not make the read raise."
  - *What the test does*: it expects a received route to be in `advertised_networks` or inside a rule with a *match*.
    Where a rule without one is held, it reports "not decided", with the words.
  - *What still raises*: only text the driver cannot take apart into statements. *Write*: a network left out of
    `advertised_networks` is taken out of the policy that holds it, also one another hand wrote. The driver states what
    else uses that policy ("Shared-object scope"). A new one goes where it goes today.
  - *Migration*: a record built without the field keeps the rules. *Consumer action*: on the policy families
    `advertised_networks` may list more, and a write of a shorter list removes those too.
  - *The other form*: strings only. Each test would then parse the words of each vendor.
- **Mechanism**: `defaulted field`
  With two new records.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`.
- **Affected**: every driver of `Bgp`. Three read more than their own policy. The four that raise for a redistribution
  give a rule. The others give a rule for a redistribution or an aggregate they hold, and `()` without one.
- **Neutrality evidence**: 18 reviewed families have a `Bgp` driver.
  - *Policies*: Junos and Juniper EX4400 (`route-filter` with `exact`, `orlonger`, `longer`, `upto`, a length range:
    lengths; `through`: words; Junos OS Routing Policy, Firewall Filters, and Traffic Policers User Guide, "Route Filter
    Match Conditions"). SR OS (prefix list `type` `exact`, `longer`, `range`, `through`: lengths; `to`, `address-mask`:
    words; MD-CLI Command Reference Guide 24.10.R1, `configure policy-options prefix-list`). An SR OS `export` may be a
    logical expression of policies: words. The three drivers read the policy they write themselves, and no other.
  - *`network` statements or a list of networks, and redistribution beside them*: the others but Meraki MX. IOS XE,
    Comware, VRP and OneOS6 raise today where a redistribution is held. The FortiOS, FortiSwitchOS, FortiGate and
    Catalyst SD-WAN drivers leave it out and say so. EOS (`redistribute`) does not.
  - unverified: what Junos and SR OS do with a route no rule names. Device check: read the peer's routes.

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
  > of its peer group, ``None`` where it has none. The same key twice in a request is a caller error (``ValueError``).
  >
  > *accepted_as* holds the AS numbers a neighbour may have, as a set: the numbers that remain where the device also
  > rejects some, and the device's own number where the range is an internal one. ``None``: the device accepts any
  > number. ``()``: it accepts no neighbour from the range until a number is named. Where no page or device check shows
  > what a family does without a number, a read of such a range raises the no-acknowledgement error naming it, and a
  > write of ``()`` is refused per value.
  >
  > *enabled* is the range's own switch, as ``BgpNeighbor.enabled`` is the neighbour's.

  *Docstring of `BgpConfig`*, **added**:
  > *neighbor_ranges* are the ranges the process accepts neighbours from, as a set; a read always gives a tuple. On a
  > write, ``None`` makes no statement and keeps what is held; a tuple states the whole set. A driver creates no peer
  > group and no filter of AS numbers for a range, except where the range's own command creates or removes its group,
  > which the driver's docstring says. A range is refused per value where it needs a group or a filter that is not held.
  >
  > Where the AS numbers stand in a group or a filter that also serves others, they are written there, and the driver's
  > docstring names what changes with them: ``BgpNeighbor.remote_as`` of the group's neighbours, and the other ranges
  > ("Shared-object scope"). A request that states two different values for one such place is refused per value.

  *`get_bgp_neighbors`*, **added**: "A neighbour accepted from a range is not a configured one and is not listed."
  - *The same key twice* is a caller error in every list whose key is stated (decided by the maintainer on 2026-12-27).
  - *Not reported*, and named by each driver: a limit on the number of neighbours, and the group's own switch.
  - *Migration, for P4 and P5*: a 0.13.0 record cannot name what it could not see, and its write must not remove it.
    That departs from question 12, "Omission"; the design note records it, and "Order" above names the rule.
  - *The other form*: one `remote_as: int | None`. `None` would mean both "several" and "any".
- **Mechanism**: `defaulted field`
  With two new records.
- **Placement**: promote — `testprotocols.models.sdwan_appliance`.
- **Affected**: every driver of `Bgp`: 13 report ranges, one of which raises today. The others give `()` and refuse one.
- **Neutrality evidence**: 18 reviewed families; 13 hold ranges. Four of their drivers state today that ranges are left
  out, eight do not, and RouterOS raises.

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

  - *The activation of a range for IPv4 unicast* (added 2026-12-28, "Design delta"): in the peer group, for IOS XE,
    Catalyst 9300, OneOS6 and EOS (`activate`, beside the process's default), VRP (`peer <group> enable`), FortiOS and
    FortiGate (`activate` of the `neighbor-group`), Junos, EX4400 and SR OS (the group's `family`); on the range or in
    its group for Comware (`enable`); on the connection or in its template for RouterOS (`afi`). AOS-CX has no such
    setting: every address family is activated on a dynamic neighbour.
  - *A device reaction*, stated by the driver: a changed EOS range resets the sessions it has accepted. *Shared place*:
    every form above whose numbers stand "in the group", or in a `peer-filter`.
  - *No range, `()`*: Meraki MX, Prisma SD-WAN, VeloCloud, and Catalyst SD-WAN (a neighbour is an address with a
    `remoteAs`; the BGP feature of its Terraform provider, service and transport VPN). FortiSwitchOS and SR OS can also
    accept neighbours on an interface, without a range. The record does not cover that.
  - unverified: a range whose group names no number. Device check, per family: hold one, and let a neighbour connect.

### P6 — `OspfConfig.unplaced_interfaces`: an interface whose OSPF area the configuration does not tell

- **Item**: P6, model.
- **Need**: a switch places interfaces in OSPF by network: `network 192.0.2.0/24 area 0`. Its management port gets an
  address by DHCP. If that falls in `192.0.2.0/24`, the port runs OSPF. A test that checks "OSPF runs on `Vlan10` only"
  passes, and the read did not mention the port. An entry in `interfaces` needs an area, which is not known;
  `get_ospf_neighbors` shows an interface only when it has a neighbour.
- **Proposed design**: `OspfConfig` gains, keyword-only, `unplaced_interfaces: tuple[str, ...] | None = None`.
  *Docstring*, **added**:
  > *unplaced_interfaces* names the interfaces of the routing instance for which the configuration does not tell whether
  > the process runs on them: the process places interfaces by network, and the interface has an address the
  > configuration does not state (from DHCP, for example). An interface with an area of its own is in *interfaces*, and
  > so is one that a statement for every address covers. ``()``: there is none, also where the process holds no network
  > statement. It is a finding, not a setting. A read always gives a tuple. On a write, ``None`` makes no statement, and
  > the value the read gives changes nothing. Any other value is refused per value (``NotSupportedError``). An address
  > may change between the read and the write; a caller that restores a record later passes ``None``.

  *`get_ospf_config`*: the `GAPS.md` paragraph goes; "the read does not raise for such an interface".
  *`set_ospf_config`*, **added**:
  > A write that adds or removes a network statement is sent, also while an interface is unplaced: that interface may
  > join or leave OSPF with it. ``OspfConfig.unplaced_interfaces`` names it before and after the write.

  - *Migration*: none. *The other form*: the area from the live table; the record would change with a DHCP lease.
- **Mechanism**: `defaulted field`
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

  unverified: that a statement matches a DHCP address. Device check: cover the lease, read the live OSPF interfaces.

### P7 — `Ospf.list_ospf_processes`: a process only another device can run

- **Item**: P7, capability protocol, docstring only.
- **Need**: a cloud-managed network holds two switch models and one OSPF object, with a setting per routing instance. A
  test of the model without routing instances must know whether its list is complete.
- **Proposed design**: **added**, with no other change:
  > Where one management interface serves several devices, the list holds the processes of the device the driver
  > manages. A process that only another device can run is that device's and is not listed.
- **Mechanism**: `driver-only`
  The sentence states what the member already means.
- **Placement**: `testprotocols.ospf`, no promotion: rung 1, one sentence added to the text of the contract.
- **Affected**: one driver's docstring, which refuses every *vrf* already.
- **Neutrality evidence**: Meraki MS355. The `vrf` of a layer 3 interface "Requires IOS XE 17.18 or higher" (Dashboard
  API v1, the switch routing interfaces), and the MS switches that run IOS XE are the "MS390/C9300-M" (MS documentation,
  "MS Layer 3 Switching and Routing"). unverified: no page says outright that the MS355 has no VRF. Device check: create
  a layer 3 interface there with a `vrf`. If it is accepted, the driver has to read the instance by *vrf*.

## `GAPS.md`

- *Closed* (2026-12-26): the LAN network without a VLAN id, the wider filter of `Bgp.get_bgp_config`, the interface of
  `Ospf.get_ospf_config`, the OSPF settings of another instance.
- *Closed* too: the group of a second redundancy protocol. The bullet on IPv6 groups stays, with a new reason: the key
  now names the family, and what is missing is the driver's part on the 4 families. Its trigger: a test that needs one.
- *Added*: the single LAN of one appliance family, with its device check; a LAN address on a port itself (2 families),
  which no member of `SdwanAppliance` shows; `VpnSubnet` names no routing instance; the session of a neighbour accepted
  from a range, which no read reports (trigger: a test that needs the state of such a session). The entry
  `RoutingPolicy` of 2026-06-14 gets a note: the rules are now read (P4), not written.
- *Not here*: `2026-12-27-every-rule-shown.md` closes the bullet on another segment, once P2 is in too.

## Verification

- `set(get())` sends nothing with each new field filled; `testoperations.homing` works with a 0.13.0 driver.
- `delete_vlan(40)` leaves VLAN 40 of another instance alone, and names it. On a device: every point marked unverified.
- *Reference drivers*: every one that composes a changed capability implements its items before the `feat:` PR merges,
  so that no `()` stands for "never looked": P1 on 14 families, P2 and P3 on 5, P4 and P5 on 18, P6 on all with `Ospf`.
  Each checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and
  reads no state back after a write.

## Decisions of the maintainer

Accepted on 2026-12-27, beside the meaning of `vrf` in the Summary:

1. **The single LAN of a network without VLANs** (P3): a named gap in `GAPS.md` for 0.14.0, with its device check.
2. **A VLAN call without *vrf*** (P2): the default instance only. The `KeyError` names the instance that holds the id.
3. **The rules that decide what is advertised** (P4): every rule is read, redistribution included; none is written.
4. **The address family** (P1): IPv4 or IPv6 is part of the key of a gateway group now.
5. **GLBP** (P1): it is a value of `RedundancyKind` in 0.14.0. P1 cites its documents and names the open facts.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P2, P4, P5) | The first way: the order is recorded, and what a changed text means. P6 now uses the same rule. | Summary, "Order" |
| C2 (P1) | The call without *kind* is deprecated with the *interface* omission, for the same removal. Released calls omit both, so *kind* cannot be required now. | P1, `get_group` |
| C3 (P1) | A command reference gives the removal, so the refusals fall away. The rule is stated per kind, for a page that does not hold it. | P1, `remove_group`; evidence |
| C4 (P1) | `GlbpSettings` holds the method and the weighting, read and written. | P1 |
| C5 (P1) | Another number is a `ValueError`; without a VLAN id the read raises and the write is refused per value. | P1, `RedundancyGroup` |
| C6 (P2, P3) | `DhcpLease.vrf`, with `LeaseVrf.NOT_REPORTED` where the device does not say, and `DhcpLease.network_name`. *vlan_id* keeps one meaning. No lease is left out. | P2 |
| C7 (P4) | One network without a condition stands in `advertised_networks` only. | P4 |
| C8 (P5) | `()` has the meaning the review proposes; an open case raises or is refused. | P5 |
| C9 (P5) | The numbers are sent, and the driver states the shared place. | P5 |
| C10 (P1–P6) | Stated, with the driver shape. | Verification |

## After round 2 — response to conditions

| Condition or note | Resolution | Where |
| --- | --- | --- |
| C1 (P1–P6) | It is met by the `feat:` PR; the Verification section records it. | Verification |
| C2 (P1) | The first way: `remove_group` refuses per value a GLBP group whose *balancing* is held, until the device check. | P1, evidence |
| N1 (P1) | The device check on how the default method prints stands in P1; the driver states what it shows. | P1, evidence |

Notes, all folded in. N1, N2, N4, N5 (P1): *family* is required on the two new members, the break is named with its
consumer action, the settings are this member's own, and a protocol without a kind raises. N3, N9: the `GAPS.md` texts.
N6, N7 (P2): the driver reports the instance's name; the class docstring states the contrast. N8 (P4): `PrefixRange`,
the order across policies, neutral wording. N10 (P6): P4's form, so the field may be `None`. N11 (P7): rung 1 is named.

## Round 3 — response to conditions

| Condition or note | Resolution | Where |
| --- | --- | --- |
| C1 (P1–P6) | It is met by the `feat:` PR. | Verification |
| C2 (P1) | Taken: `set_group` refuses per value a *balancing* that is not `None` where the found group holds none, for as long as `remove_group` refuses a held one. Both lift together. | P1, evidence |
| N1 (P1) | The sentence on the removal points to the exception. | P1, *GLBP, a write* |

The status refresh of 2026-12-28 approved that text with C1 alone. Its note N1 is this revision: the header, this
table, the Outcome and the two reviews below.

## Outcome

Decided by the maintainer on 2026-12-28, after the status refresh of round 3. Every item is accepted; each row names
what binds the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification); the paired GLBP refusals of `set_group` and `remove_group`; the device checks of its evidence |
| P2 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P3 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P4 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P5 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P6 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P7 | accepted | 2026-12-28 | the docstring of `Ospf.list_ospf_processes` and the driver's docstring say it |

## Design delta (2026-12-27)

What building the contract and the reference drivers changed or added to the items above. Where a line differs from an
item, the line is the later reading.

- **`ValueError` cases.** No record of the package checks itself (`docs/architecture/precise-types-design.md`, C1).
  Each `ValueError` is a rule in a docstring, and the driver raises it before anything is sent.
- **P1, *role* of an anycast gateway.** `RedundancyRole` gets a third member, `ACTIVE_ACTIVE`, the role of every member
  of an `ANYCAST_GATEWAY` group, since each forwards for the address. The item gave no value, and `PRIMARY` and
  `SPARE` are the sides of an election such a group does not hold. The L3-switch design recorded the member as a
  candidate on 2026-06-14. Decided by the maintainer on 2026-12-28, in place of `PRIMARY` on every member. A released
  driver that reported such a group as `PRIMARY` now reports `ACTIVE_ACTIVE`, without a period. The ground is "Change
  at once": the old result was silently wrong, since `PRIMARY` claims an election the group does not hold.
  *Consumer check* (2026-12-28): no `testoperations` operation reads a `RedundancyGroup` or calls `GatewayRedundancy`.
  Of the consumers at hand two implement the capability, for a warm spare and for VRRP; none reports or compares an
  anycast group.
- **P2, `testoperations.homing`.** `home_client`, `realize` and `verify_home` refuse a VLAN with a *vrf*
  (`NotSupportedError`), `realize` over the whole list before its first write. `verify_home` writes nothing; it
  refuses too, because the subnet's advertisement cannot be told apart per instance.
- **P1, *role* in a request.** `PRIMARY` or `SPARE` for an anycast group is a caller error (`ValueError`), and so is
  `ACTIVE_ACTIVE` for a group of another kind. *Why:* the role follows from the kind, so such a pair has no meaning.
- **P3, `get_vlan` and `delete_vlan` by *name*.** Both say that the name is looked for in *vrf* only. A family that
  holds no network without an id raises `KeyError` for every *name*, since it holds none; `set_vlan` of a record
  without an id stays refused per value there.
- **P1, `get_group` without *interface*.** "Selecting by id alone" would be false beside *kind* and *family*. The
  docstring says "selecting by the other parts of the key", and "where two do" became "where groups on two interfaces
  do". A 0.13.0 call behaves the same where the driver lists one kind.
- **P1, `RedundancyGroup`.** "The three fields after *interface* are required" is now a sentence that names the four
  required fields.
- **P1, `set_group`, `remove_group`, `GlbpSettings`.** The docstrings hold the order of a GLBP write: the address last
  on a new group, the addresses first at a removal. `GlbpSettings` states what is not reported.
- **P2, `delete_vlan`.** "Raises `KeyError` where the VLAN is not held in *vrf*" replaces the words that left it to
  the management plane, which contradicted the class docstring.
- **P2, `list_vlans`.** It also points to the single LAN of a network without VLANs, which the item names in `GAPS.md`
  only.
- **P4, P5, `Bgp.set_bgp_config`.** It carries the sentences on writes that the items give as design text.
- **P5, `BgpNeighborRange.ipv4_unicast`.** New field, `bool = True`: `False` says that the sessions of the range
  exchange no IPv4 unicast routes, because the device holds them not activated. A setting on the range's peer group
  counts, since the neighbours of a range have no entry of their own. *Why:* without the field a range could be
  written without its activation, and no read showed it. 12 of the 13 families that hold ranges document the setting
  (P5, "Neutrality evidence"), so the bar of two families for a new field is met; the other reads `True` and refuses
  `False` per value. *Shared place:* the docstring of `BgpConfig` names the setting beside the AS numbers. Where it
  stands in a group that also serves others, configured neighbours included, it is written there, the driver's
  docstring names what changes with it, and a request that states two values for one such place is refused per value.
  *Accepted by the maintainer on 2026-12-28.* Later that day *enabled* and *ipv4_unicast* got one meaning on a range and
  on a configured neighbour, the setting that applies: `docs/proposals/2026-12-18-own-state-per-object.md`, "Design delta
  (2026-12-28)".
- **P4, `AdvertisementRule`, `BgpConfig.advertised_networks`.** A single network accepted without a condition stands
  in `advertised_networks` only where that acceptance announces it by itself. On a family that announces a network by
  a statement of its own, an acceptance in an export policy announces nothing alone: there it is a rule. This narrows
  the answer to condition C7 of round 1 ("in `advertised_networks` only", "never a rule"). *Why:* on such a family the
  network would read as announced while nothing announces it. No value stands in two places still: on one family the
  acceptance is always the one or always the other. *Accepted by the maintainer on 2026-12-28.*
- **P4, a filter on one neighbour.** "A filter on one neighbour is not in the list" is now "a plain filter on one
  neighbour (a prefix or access list set there without a policy)", since a policy set on one neighbour is in the list.
- **P4, `Bgp.set_bgp_config`, a redistribution that names its instance.** On 1 family with one BGP process the
  instance stands on each neighbour and on each redistribution. The section is the neighbours and the redistributions
  of that instance: held while there is one of either, `None` removes both. An instance with a redistribution only is
  listed and reads without neighbours; a configuration without a neighbour is refused only while no redistribution of
  the instance is held. (Also in the Design delta of `2026-12-25-routing-processes.md`, P4, on this branch.)

## Design delta (2026-12-29)

- **P5, `BgpNeighborRange`.** `groups` (peer groups and templates, by kind and name) replaces `group`. `accepted_as`,
  `enabled` and `ipv4_unicast` state what the range holds itself, `None` where it holds none; what its group holds
  stands on `BgpConfig.peer_groups`. `()` in `accepted_as` is a filter that accepts no number, apart from `None`, "the
  range names none" (that proposal's "Design delta (2026-12-29)"); "any number" is `1` to `4294967295`, and a range
  whose group names no number no longer makes the read raise. *Why:* a value the range took from its group would
  otherwise stand in two fields of one request. Proposal `docs/proposals/2026-12-28-bgp-peer-groups.md` P3, accepted by
  the maintainer on 2026-12-29. The record is not released.

## Review response (testprotocols review team, 2026-12-27)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | The key change is earned and the maintainer decided it. Still open: the permanent partial selector on `get_group` (C2), GLBP creation with no removal form shown (C3), GLBP settings two families hold that no read reports (C4), the anycast `group_id` on writes (C5), reference drivers (C10) |
| P2 | accept with conditions | yes | Sound key change on a valid "Change at once" ground. It rests on a rule that is neither on `main` nor in this PR (C1). `DhcpLease` cannot name the instance (C6). Reference drivers (C10) |
| P3 | accept with conditions | yes | A valid instance of "The no-period exception". `DhcpLease.vlan_id` `None` would take two meanings (C6). Reference drivers (C10) |
| P4 | accept with conditions | yes | Read-only rules fit the maintainer's decision 3. An exact single network can be reported in two places (C7). Rests on the unmerged companion's "`None` in a request" (C1). Reference drivers (C10) |
| P5 | accept with conditions | yes | A new defaulted field on a ten-family form. `()` in *accepted_as* is left to each driver (C8). The write refuses AS numbers held in a peer group or filter, which are shared values (C9). Rests on the unmerged companion (C1). Reference drivers (C10) |
| P6 | accept with conditions | yes | A finding-only field that closes a named gap. A driver that does not fill the defaulted `()` would read "none" falsely (C10) |
| P7 | accept | yes | One docstring sentence that states the member's existing meaning |

The whole document was reviewed in `MODE=full`; there is no prior review. The diff adds the one proposal file under `docs/proposals/` and matches `KIND=proposal`. The contract-surface report shows no change, as expected for a proposal.

### 0. Neutrality

No violation. The addresses are documentation ranges (RFC 5737). `Vlan10`, `office`, VLAN 40 and the AS numbers are illustrative. No organisation, site, person or ticket is named. Vendor and product names appear only inside the Neutrality evidence of each item. The use-case id is maintainer-originated. One vendor keyword (`orlonger`, a route-filter word) appears in the proposed public docstring of `AdvertisementRule`. It is not a vendor or tool name, so it is a note (N8), not a violation.

### 1. Recorded decisions

- **P1**: `GAPS.md` 2026-12-26 "`GatewayRedundancy`: IPv6 groups" says the address family in the key "needs a proposal and a deprecation period of its own", with the trigger "after 0.14.0". The proposal does it before 0.14.0, on the maintainer's decision 4. It does so additively: *family* defaults to `V4` on `get_group`, which is the released meaning, so no released call changes meaning and no period is needed. The reopening is therefore argued by decision and mechanism, not silent. The entry's wording needs to follow (N3). Adding a required field to `RedundancyGroup` follows the 2026-12-11 departure recorded in `precise-types-design.md` (item 3: no on value to default to), and `get_group_status` and `remove_group` are unreleased (`CHANGELOG.md`, *Unreleased*). That claim holds.
- **P2**: the released class docstring ("the id is unique on the device") is replaced explicitly, with the "old result was silently wrong" ground of "Change at once" and the result of a consumer check (`testoperations.homing`).
- **P2, P4, P5**: the meaning of `vrf` ("One meaning of `vrf`", cited as a section of `docs/archetypes/README.md` in P2's proposed docstring) and the "`None` in a request" rule that P4 and P5 rely on to depart from question 12, "Omission", both stand in `docs/proposals/2026-12-27-every-rule-shown.md`. That file is neither on `main` nor in this PR. The Summary records the maintainer's acceptance of the `vrf` meaning, but the Omission departure has no recorded basis here, and precedent leans against it (`precise-types-design.md`, 2026-12-20, item 1, which rejected "not stated means as held"). → C1.
- **P3, P6, P7**: consistent with the record. P6 and P4 close the `GAPS.md` 2026-12-26 bullets they name.

### 2. Vendor and tool neutrality

The recorded lists are used. For P1 and P6/P7: the managed-router list (ratified at eight) and the L3-switch families. For P2/P3: the five SD-WAN appliance families. For P4/P5: the 18 families with a `Bgp` driver across the three archetypes. No list was improvised.

- **P1**: 14 families implement the capability (8 router, 6 switch; UniFi Pro Max refuses it). Each family's kinds are cited. GLBP is cited for IOS XE router and Catalyst 9300. Checked: the IOS XE GLBP configuration guide confirms that the active gateway answers ARP, priority defaults to 100, gateway preemption is off by default, and forwarder preemption is on with a 30 s delay. It shows no command that removes a group, which supports the proposal's "unverified" mark (C3). The same guide shows `glbp <n> load-balancing [host-dependent | round-robin | weighted]` and the weighting scheme (C4).
- **P2**: all five families cited. Checked: the Meraki Dashboard API v1 "Update a VLAN" takes `vrf` as an object whose request side holds `id` only ("Use "0" for the default VRF"). `name` appears in the response only (N6).
- **P4, P5, P6**: the families are covered with sections cited. The remaining points are marked `unverified:` with device checks.

### 3. Placement ladder walked

- **P1**: no lower rung can change a key, so `extend` (a defaulted keyword on `get_group`) is right for the signatures. The required `RedundancyGroup.kind` is not an `extend` but a breaking record change. It rides on the same release's required fields and needs to be named as that (N2). The cheapest rung is taken.
- **P2**: a defaulted field (rung 3) plus keyword parameters (rung 5 `extend`), with one "Change at once" on a stated ground. "One driver object per instance" was weighed and rejected for a stated reason.
- **P3**: rung 5 retype under "The no-period exception". Both conditions hold: Prisma SD-WAN holds LAN networks with no id, and a twin field would leave the released one required and unfillable.
- **P4, P5, P6**: rung 3 defaulted fields with new records. Nothing cheaper fits, because no existing record can hold a range or a rule.
- **P7**: rung 1. The Placement line says "promote" (N11).

### 4. Correct home

All are `testprotocols` contracts, except P2's refusal in `testoperations.homing`, which is operation logic and correctly placed there.

### 5. Overlap with capability protocols

- **P4** overlaps `BgpConfig.advertised_networks` on exact single-network rules (C7).
- **P5**: ranges are distinct objects from `BgpNeighbor`. The AS numbers a range accepts can be the same device value that `BgpNeighbor.remote_as` reads for a neighbour of the same peer group (C9).
- No other overlap.

### 6. Overlap with operations

No existing operation reconstructs these records. `testoperations.homing` is adapted (P2) and refuses a record with a *vrf* before the first write.

### 7. One consumer, and why now

The substitute accepted for each capability item is neutrality evidence across the reviewed families, plus the maintainer's decision that these gaps close before 0.14.0 (`GAPS.md` 2026-12-26: "due before 0.14.0").

- **P1**: removal of an ambiguity (bar: none), plus a new value of an existing enumeration (GLBP: two families document it).
- **P2, P3**: removal of an ambiguity.
- **P4**: two or more families (Junos, EX4400, SR OS policies; redistribution on most).
- **P5**: ten families.
- **P6**: nine families.

**Corpus impact** (reference corpus, commit 541d692):

| Item | Capability | Reference families that implement it | Placement |
| --- | --- | --- | --- |
| P1 | `GatewayRedundancy` | 8 of 8 managed-router families; 6 of the 7 L3-tier switch families | *kind* is core; GLBP is per value on 2 |
| P2, P3 | `ApplianceVlans` | 5 of 5 SD-WAN appliance families | core |
| P4, P5 | `Bgp` | 18 families across the three archetypes | core |
| P6 | `Ospf` | 8 router families and 6 of 7 switch families | core; the field is non-empty only on network-statement families |

All four are at the core threshold → C10.

### 8. Every write verifiable

- **`set_group` / `remove_group` (P1)**: read back by `list_groups` / `get_group` with *kind* and *family*. For GLBP, no cited page shows the removal form, so a GLBP group the driver creates could not be taken away. "Undo" and the released `remove_group` text say creation is refused until the removal form is shown. P1 says only "a removal takes the whole group" → C3. The address-last order on a new GLBP group avoids an in-between state. The multi-step failure outcome is the released one.
- **`set_vlan` / `delete_vlan` (P2, P3)**: read back by `get_vlan(vrf=…)` / `get_vlan(name=…)` and `list_vlans`. The move of a VLAN between instances is stated as a removal plus a new VLAN, with the loss named. Met.
- **`set_bgp_config` (P4)**: `advertisement_rules` is not written (refused unless `None` or equal to the read). `advertised_networks` now edits another hand's policy, sent with the shared place stated. Met, subject to C7.
- **`set_bgp_config` (P5)**: read back through `neighbor_ranges`. The refusal "where the numbers stand in a group or a filter that states others" refuses a shared value rather than sending it and stating the shared place. Neither exception of "Shared-object scope" applies (no one-object slot; not a service list) → C9. The refusal where the family needs a peer group that is not held rests on "Undo" and is fine.
- **`set_ospf_config` (P6)**: the added sentence states that a network statement may pull an unplaced interface in or out, and that `unplaced_interfaces` names it before and after. Met.

### 9. Precise types

- `RedundancyKind` is an `Enum` over a closed set (protocols). `IpFamily` is reused.
- `vrf`, `words` and `group` are open `str` values.
- `AdvertisementRule` holds three fields that are either all `None` or all set. A nested optional record would make that invariant static (note, N8).
- No `Any`, no `object`, no `dict`.

### 10. Proportionality

No runtime code enters `testprotocols`, and no enum enumerates vendor words. `words: str` is the honest form, and C5 is respected.

| Item | What a type checker now catches | Cost |
| --- | --- | --- |
| P1 | a group built without its kind | one enum, one required field |
| P2/P3 | each place that must handle `None`; the instance at every call site | none at runtime |
| P4/P5/P6 | nothing new beyond the record shapes | three small records |

All proportionate: `yes`.

### 11. Method grain

- **Atomic**: P1's GLBP creation order avoids a window. The EOS range reset (P5) is the device's documented behaviour, stated by the driver. No finding.
- **Orthogonal**: P4: an exact single-network accept can be written by `advertised_networks` and reported by a rule (C7). P5: the AS numbers in a peer group are one value read by both `BgpNeighbor.remote_as` and `BgpNeighborRange.accepted_as` (C9).
- **Granularity**: no other value is in two pairs.
- **Covered** and **Orchestration**: no finding.

### 12. Unambiguous members

- **(d) Keys, `get_group`**: P1 adds *kind* to the key but keeps a permanent, non-deprecated call without it. Identity asks for every part that makes the object unique. Refusing on two matches avoids a pick, but the partial selector stays, unlike the released *interface* omission on the same member, which is deprecated → C2. *family* defaulting to `V4` names one object, as *vrf* `None` does. On the two members that are new in 0.14.0, `Ospf`'s required *version* is the closer precedent (N1).
- **(d) Keys, anycast groups**: P1 gives an anycast gateway the VLAN id of its interface as *group_id*. The proposal does not say what a write whose *group_id* differs from that VLAN id does, so one driver might ignore it and another refuse → C5.
- **(g) Visibility, GLBP**: the load-balancing method and the weighting are held by two reviewed families (IOS XE router, Catalyst 9300; confirmed above) and reported by no read. "The driver names these settings" fits a value one family holds, not two → C4.
- **(a) Nothing-values and (d) keys, `DhcpLease` (P2, P3)**: once a VLAN id can repeat across instances, and a LAN network can have no id, `DhcpLease.vlan_id` no longer identifies the network. The proposal also rewords the announced narrowing: `None` would cover both "the lease shows no VLAN id" and "not reported" → C6.
- **(a), `accepted_as` (P5)**: `()` means "the configuration names no number, and the driver's docstring says what the device then does", which leaves the meaning to each driver → C8. `None` (any) has one meaning.
- **(f) Omission (P4, P5)**: `None` meaning "no statement, keep what is held" is a missing value given a meaning. The proposal says so and relies on the companion rule → C1.
- **(e) One meaning (P4)**: C7.
- **(b) Cannot-tell members**: `RedundancyKind` is a key part over a closed set, so no cannot-tell member is needed. What a read does with a group of a protocol no member names is unstated (N5).
- **(i) Kinds of state**: `unplaced_interfaces` is a finding only, which is allowed. A write silently ignores it (N10).
- **(h) Shared lists**: C9.
- P3 and P7: no finding.

### Conditions

- **C1 (P2, P4, P5)**: the proposal cites as recorded two rules that stand only in `docs/proposals/2026-12-27-every-rule-shown.md`, which is neither on `main` nor in this PR: "One meaning of `vrf`" (in P2's proposed docstring, as a section of `docs/archetypes/README.md`) and "`None` in a request" (the departure from question 12, "Omission", for P4 and P5). Either record in this document that the `feat:` PR may not land before that proposal is accepted, and that P2, P4 and P5 return for review if it changes, or state here the Omission departure and its argument as the maintainer's decision, as the `vrf` meaning already is.
- **C2 (P1)**: `get_group` without *kind* is a selector that leaves out part of the key. Deprecate that call together with the *interface* omission, on the same removal date, or make *kind* required. The current "Omitting it is not deprecated" does not meet *Identity*.
- **C3 (P1)**: no cited page shows the removal of a GLBP group. Until the device check shows it, `set_group` refuses to create a GLBP group per value and `remove_group` refuses a GLBP group ("Undo"; the released `remove_group` text), the two refusals lifting together. State this per kind in P1.
- **C4 (P1)**: the GLBP load-balancing method and weighting are held by two reviewed families and reported by no read. Add them, as fields typed as the rules ask or as a GLBP-only record reached by a member of its own. "Named by the driver" meets *Visibility* only for a value a single family holds.
- **C5 (P1)**: state what `set_group` does with an anycast group whose *group_id* is not its interface's VLAN id (which error, before any write), and what is read for an anycast gateway on an interface without a VLAN id. Otherwise the driver is left to interpret.
- **C6 (P2, P3)**: `DhcpLease` must name the network a lease belongs to once ids repeat across instances and networks can have no id. Add a defaulted `vrf` (and the network's *name* where it has no id), or state the per-instance answer. Keep `DhcpLease.vlan_id` `None` at one meaning, "not reported" as announced, with a separate form for "the network has no VLAN id".
- **C7 (P4)**: state that a single network accepted without a condition (an exact match) is reported in `advertised_networks` only, and that an `AdvertisementRule` with a *prefix* never states that same exact network, so that no value sits in two places.
- **C8 (P5)**: give `()` in *accepted_as* one meaning on every family. For example, "the device accepts no neighbour from the range until a number is named". A family whose behaviour is not yet shown raises or refuses until the device check settles it, rather than having its driver docstring define the value.
- **C9 (P5)**: the refusal of a range whose AS numbers stand in a peer group or a peer filter that also serves others refuses a shared value. Send it, and have the driver state the shared place: the neighbours of that group whose `BgpNeighbor.remote_as` reads change, and the other ranges of the group. Alternatively, argue one of the two exceptions of "Shared-object scope".
- **C10 (P1–P6)**: every reference driver of the archetypes that compose the changed capabilities implements the change before the `feat:` PR merges. That is: *kind* and *family* on `GatewayRedundancy` (14 families), *vrf* and the id-less network on `ApplianceVlans` (5), `advertisement_rules` and `neighbor_ranges` on `Bgp` (18), and `unplaced_interfaces` on `Ospf` (the network-statement families), so that no defaulted `()` reads "none" on a driver that never looked. Each implementation keeps the plugin driver shape: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write.

### Notes

- **N1 (P1)**: *family* defaults to `V4` on `get_group_status` and `remove_group`, which are new in 0.14.0. `Ospf` made *version* a required argument; consider the same here, since no released call needs the default.
- **N2 (P1)**: the Mechanism names `extend`, but the required `RedundancyGroup.kind` breaks construction. Name it as a further case of the 2026-12-11 departure (item 3), and add the *Consumer action* "a construction without *kind* raises `TypeError`".
- **N3 (P1)**: the `GAPS.md` IPv6 entry says the family "needs a proposal and a deprecation period of its own". Rewrite its reason and trigger, not just drop "a new key".
- **N4 (P1)**: "*role*, *priority* and *preempt* are those of the active gateway" can be read as the current active router's values. "This member's gateway-election settings, not its forwarder settings" says what is meant.
- **N5 (P1)**: state that a group of a protocol no `RedundancyKind` member names makes `list_groups` raise, naming it, rather than leaving it out. No reviewed family is known to hold one.
- **N6 (P2)**: Meraki MX takes the VRF by `id` alone and spells the default instance `"0"`. Under the `vrf` convention that is refused per value, pointing to `None`. Say which of id and name the driver reports as *vrf*.
- **N7 (P2)**: omitting *vrf* means "the default instance" on `get_vlan` and `delete_vlan` but "no filter" on `get_dhcp_leases`. The texts state both; a sentence in the class docstring would make the contrast plain.
- **N8 (P4)**: (a) a nested `PrefixRange | None` would make the all-or-none invariant of *prefix*, *min_length* and *max_length* static. (b) "Rules stand in the device's order" leaves the order across several policies of several neighbours unstated. (c) Use a neutral wording for `orlonger` in the public docstring ("the prefix and every longer one").
- **N9 (P5)**: a session accepted from a range is reported by no read (`get_bgp_neighbors` lists configured neighbours only). Name this in `GAPS.md` with a trigger.
- **N10 (P6)**: "a write ignores it" drops a request value silently. P4's form (equal to the read: nothing; otherwise refused) would be consistent within the proposal.
- **N11 (P7)**: the Placement line says "promote" while the Mechanism is `driver-only`. A docstring sentence on the protocol is a contract text change on rung 1; say so.

## Review response (testprotocols review team, 2026-12-27)

Not a status refresh: the answers to C3 and C4 add a GLBP removal sequence that leaves a line on the device, which raises a new condition (C2 below). This review therefore counts as a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Prior C2–C5 met. New: the GLBP removal leaves a held load-balancing line, so the group is still listed after `remove_group` returns (C2). Reference drivers deferred (C1 [was C10]) |
| P2 | accept with conditions | yes | Prior C1 and C6 met: the order is recorded, and `DhcpLease` names its instance and its id-less network. Reference drivers deferred (C1 [was C10]) |
| P3 | accept with conditions | yes | Prior C6 met: `DhcpLease.vlan_id` keeps one meaning. Reference drivers deferred (C1 [was C10]) |
| P4 | accept with conditions | yes | Prior C1 and C7 met. `PrefixRange` makes the all-or-none invariant static. Reference drivers deferred (C1 [was C10]) |
| P5 | accept with conditions | yes | Prior C1, C8 and C9 met. Reference drivers deferred (C1 [was C10]) |
| P6 | accept with conditions | yes | Now uses "`None` in a request", which is covered by the recorded order. Reference drivers deferred (C1 [was C10]) |
| P7 | accept | yes | The Placement line now names rung 1. No finding |

This is an incremental review covering 91e39f8 to a1334f9. The one changed path is the proposal file. The prior review's ten conditions and the changed hunks were checked against the head file. The contract-surface report shows no change, as expected for a proposal.

### 0. Neutrality

The changed lines contain no violation. The new vendor and command names (the GLBP command reference, the Meraki `vrf` id and name) stand inside Neutrality evidence. The proposed `AdvertisementRule` docstring now uses neutral wording ("every longer prefix") in place of the route-filter keyword. The review response appended at the end of the document is the review team's own text.

### 1. Recorded decisions

- **Summary, "Order"**: the `feat:` PR waits for `2026-12-27-every-rule-shown.md`. The items that use its two rules come back for review if either text changes. This meets prior C1.
- **P5, "same key twice"**: this is now cited as a maintainer decision. It matches the recorded rule: "Which error", question 1 (`docs/archetypes/README.md`), already makes "the same key twice where the contract defines the key" a caller error. Nothing is reopened.
- **P1**: the `GAPS.md` IPv6 bullet gets a new reason and trigger. The construction break is named as a further case of the 2026-12-11 departure, item 3. Both are consistent with the record.

### 2. Vendor and tool neutrality

The reviewed-family lists are unchanged. The new GLBP facts were checked against the Cisco IOS First Hop Redundancy Protocols Command Reference, "glbp ip" to "glbp weighting":

- `glbp group ip [ip-address [secondary]]`, with "To disable GLBP, use the no form of this command."
- `glbp group load-balancing [host-dependent | round-robin | weighted]`, where round-robin is the default and the no form is "To disable load balancing". This supports `OFF` as a state of its own.
- `glbp group weighting maximum [lower lower] [upper upper]`, with defaults 100, lower 1, upper the maximum.
- `glbp group ipv6 [ipv6-address | autoconfig]`.

No entry says that the last `no glbp <n> ip` removes the group's other lines. The proposal marks this unverified (line 146), correctly. It bears on C2.

### 3. Placement ladder walked

No rung changes. The new fields sit on the rung of their item:

- `RedundancyGroup.glbp`, `DhcpLease.vrf` and `DhcpLease.network_name` are defaulted fields.
- `PrefixRange` is a new record inside P4's defaulted field ("With two new records").
- `unplaced_interfaces` becomes `| None = None`, still a defaulted field.
- P7 now names rung 1.

### 4. Correct home

Unchanged: all are `testprotocols` contracts.

### 5. Overlap with capability protocols

- P4: an exact single network now stands in `advertised_networks` only (line 288). The overlap is gone.
- P5: the shared AS numbers are now sent, and the shared place is stated (lines 367–369).
- No new overlap.

### 6. Overlap with operations

No change.

### 7. One consumer, and why now

- **GLBP settings**: a new field held by two reviewed families (IOS XE router, Catalyst 9300). This meets the bar for a new field.
- **`DhcpLease` fields**: the removal of an ambiguity (bar: none).
- **Corpus impact**: the delta changes no capability, and the counts and core placement of the prior review stand (reference corpus, commit db7ad31). The reference-driver condition is deferred to the `feat:` PR, and the Verification section says so → C1 [was C10].

### 8. Every write verifiable

- **`set_group` (P1)**: *glbp* is written and read back through `RedundancyGroup.glbp`.
  - A `None` over a configured value removes it where a page shows the form, and is refused elsewhere.
  - `None` and `OFF` for *balancing* are two states, and the way back to `None` is refused.
  - On a new group the address goes last.
  - Met.
- **`remove_group` (P1)**: the released text says "The removal takes the object whole … It is refused only where the family cannot remove the object, or where the result would not read back". The proposal says "A removal takes the whole group" (line 109), but the evidence tells the driver to send "the `no` form of each but `load-balancing`" until the device check (lines 146–147).
  - A GLBP group that holds a method other than the default keeps its `glbp <n> load-balancing …` line.
  - On IOS any `glbp <n>` line keeps the group configured, so `list_groups` would still report it. It would have no address, which line 110 reads as "a group that learns its address from another member".
  - The removal returns normally, and its paired read shows a group that is no longer meant to exist → C2.
- **`set_vlan` / `delete_vlan` (P2, P3)**: unchanged and met. `get_dhcp_leases` is a read.
- **`set_bgp_config` (P4, P5)**: `advertisement_rules` is not written. Shared AS numbers are sent with the shared place stated, and a request that states two values for one shared place is refused per value. Met.
- **`set_ospf_config` (P6)**: `unplaced_interfaces` takes P4's form (`None`, or the read's value; any other value refused). Met.

### 9. Precise types

- `GlbpBalancing` is an `Enum` over the protocol's closed set of methods, with `OFF` as the held switch-off.
- `GlbpSettings` and `PrefixRange` are plain frozen dataclasses.
- `LeaseVrf` follows `WanUnreported` (`str | LeaseVrf | None`).
- No `Any`, `object` or `dict`.

### 10. Proportionality

No runtime code enters `testprotocols`. The "malformed (``ValueError``)" sentences on `RedundancyGroup` are docstring constraints that the driver checks on a write (C5 of `precise-types-design.md`), as the released address sentence already is. What a type checker now catches:

- a GLBP method outside the set;
- a prefix range missing a bound;
- a lease instance that is not reported, which can no longer be confused with the default instance.

All proportionate: `yes`.

### 11. Method grain

- **Atomic**: the GLBP creation order avoids a window. The removal order (addresses first) stops the group before its other lines go. That is a device behaviour, not a window.
- **Orthogonal**: the prior overlaps (prior C7, C9) are resolved.
- **Granularity**: no value now sits in two pairs.

### 12. Unambiguous members

- **(a), `DhcpLease`**:
  - `vrf` has three distinct values: a name, `None` (the default instance) and `LeaseVrf.NOT_REPORTED`.
  - `vlan_id` keeps its announced meaning, "the lease shows no VLAN id".
  - `network_name` `None` means "the lease names no network without an id".
  - A filtered call keeps the unreported leases and tags them (lines 192–194), so no lease is left out.
  - No finding.
- **(a), `GlbpSettings`**: `None` means "not configured, the device's default", and `OFF` is separate. Whether the device prints an explicitly set default method is unverified (line 148). If it does not, a written `ROUND_ROBIN` reads back as `None` (N1).
- **(a), `accepted_as`**: `()` now has one meaning, and an unshown family raises or refuses. No finding.
- **(d) Keys**:
  - `get_group` without *kind* is deprecated with the *interface* omission, on the same removal.
  - An anycast *group_id* that differs from the interface's VLAN id is a `ValueError`.
  - On an interface without a VLAN id, the read raises and the write is refused.
  - No finding.
- **(b), (g)**: `list_groups` raises over a group of an unnamed protocol, because a reported *kind* would be false. That is allowed under "Read and write reach".
- **(f) Omission (P4, P5, P6)**: rests on the recorded order. No finding.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:20` |
| C2 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:82` |
| C3 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:140`, `:87` |
| C4 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:49`, `:106` |
| C5 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:75` |
| C6 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:171`, `:196` |
| C7 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:288` |
| C8 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:355` |
| C9 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:367` |
| C10 | deferred | `docs/proposals/2026-12-27-lan-and-routing-records.md:478` |

### Conditions

- **C1 [was C10] (P1–P6)**: before the `feat:` PR merges, every reference driver of the archetypes that compose the changed capabilities implements the change:
  - *kind*, *family* and *glbp* on `GatewayRedundancy`;
  - *vrf*, the id-less network and the `DhcpLease` fields on `ApplianceVlans`;
  - `advertisement_rules` and `neighbor_ranges` on `Bgp`;
  - `unplaced_interfaces` on `Ospf`.

  Each implementation checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The Verification section records this, and it is discharged with the `feat:` PR.
- **C2 (P1)**: `remove_group` of a GLBP group must leave nothing the read reports. Until the device check shows that the group's last `no glbp <n> ip` takes its other lines along, either:
  - `remove_group` refuses per value a GLBP group whose *balancing* is held (not `None`), naming the line, as the released "refused … where the result would not read back" asks; or
  - P1 names a form that takes the method line away and cites it.

  Replace the instruction at lines 146–147 accordingly.

### Notes

- **N1 (P1)**: once the device check shows how the default method prints, state the normalisation in `set_group`. If an explicit `round-robin` line is not printed, a written `GlbpBalancing.ROUND_ROBIN` reads back as `None`.

<!-- reviewer: reviewing-change-proposals sha: 0c42203a7840dd8b215f18c7372fc31a1dd964e1 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Not a status refresh: the answer to C2 makes `remove_group` refuse a GLBP group whose *balancing* is held. With the way back to `None` already refused (line 108), a held method that `set_group` writes can no longer be taken away through the contract. That raises a new condition (C2 below), so this review counts as a round. It is round 3, the last the README's cap allows ("Rounds").

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Prior C2 met: the removal of a group with a held method is refused, naming the line. New: `set_group` can still write a held method that no member then takes away (C2). Reference drivers deferred (C1 [was C1]) |
| P2 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from a1334f9 |
| P3 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from a1334f9 |
| P4 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from a1334f9 |
| P5 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from a1334f9 |
| P6 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from a1334f9 |
| P7 | accept | yes | No finding; carried from a1334f9 |

This is an incremental review covering a1334f9 to 0c42203. The one changed path is the proposal file, which has two hunks:

- the P1 evidence instruction for the removal (lines 146–148);
- the table "After round 2 — response to conditions" (lines 509–515).

The review response appended after it is the review team's own text. The prior review's two conditions were checked against the head file. The contract-surface report shows no change, as expected for a proposal.

### 0. Neutrality

The changed lines contain no violation. The only command words (`no glbp <n> ip`, `load-balancing`) stand inside P1's Neutrality evidence.

### 1. Recorded decisions

The delta reopens no decision. The new refusal applies the released `remove_group` text: "It is refused only where the family cannot remove the object, or where the result would not read back" (`gateway_redundancy.py`, `remove_group`). It does not refuse over settings no read reports, because *balancing* is reported through `RedundancyGroup.glbp`. So it is not the refusal that "Undo", on removals, withdrew on 2026-12-24.

### 2. Vendor and tool neutrality

The reviewed-family list is unchanged. The delta rests on two GLBP facts that the prior review checked against the Cisco IOS First Hop Redundancy Protocols Command Reference ("glbp ip" to "glbp weighting"):

- `no glbp <n> load-balancing` is "To disable load balancing", which is a setting (`OFF`), not a removal;
- no entry says that the last `no glbp <n> ip` takes the group's other lines along.

The delta still marks the second fact unverified and keeps the device check (lines 146–151), which is correct.

### 3. Placement ladder walked

No change. The refusal is a per-family application of a released refusal ground and adds no member.

### 7. One consumer, and why now

No capability or member changes. The prior counts and core placement stand (reference corpus, commit 20bd530). The reference-driver condition stays deferred to the `feat:` PR, and the Verification section says so → C1.

### 8. Every write verifiable

- **`remove_group` (P1, GLBP)**: until the device check, the driver sends the `no` form of each line and refuses per value a group whose *balancing* is held, naming the line (lines 146–148). The refusal names the ground: its `no` form is a setting, so the group would still be read. A group whose *balancing* is `None` is removed whole and reads back absent. This meets prior C2.
- **`set_group` (P1, GLBP), escalated**: the delta changes this member's way back, so it was judged in full. "Refusal grounds" (`docs/archetypes/README.md`) refuses a write that keeps or changes an object where it has no *way back*, meaning "the result cannot be taken away through the contract: 'Undo'". The released `set_group` applies that ground per group: "A family that refuses the `remove_group` member refuses a write that would create a group … no member could take such a group away". After this delta, on the two GLBP families:
  - Creating a group with *balancing* held (any `GlbpBalancing` value, `OFF` included) leaves a group that `remove_group` refuses.
  - Writing a held *balancing* onto a group whose found *balancing* is `None` cannot be undone. Writing the found record back would send `None` over a held method, which line 108 refuses ("no page shows the way from a held method back to `None`"). `remove_group` now refuses too.
  - Changing from one held method to another is not affected: the found record written back restores it.

  So a test can create state that no member or stated value removes → C2.
- **`set_vlan` / `delete_vlan`, `set_bgp_config`, `set_ospf_config`**: not touched by the delta. Carried from a1334f9.

### 9. Precise types

No type changes in the delta.

### 10. Proportionality

No typing or contract change in the delta, and no runtime code in `testprotocols`: `yes`.

### 11. Method grain

- **Atomic**: the refusal sends nothing (per value, before any line is removed), so it opens no window. The sequence of `no` forms for a group without a held method is unchanged from the prior review.
- **Orthogonal, Granularity**: no change.

### 12. Unambiguous members

- **(a)**: the refusal keeps `None` and `OFF` for *balancing* distinct, and it keeps `list_groups` from reporting a group with no address after a removal that returned normally. That group would have looked like one that learns its address from another member (line 110–111). No finding.
- The delta touches nothing else under this question.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | `docs/proposals/2026-12-27-lan-and-routing-records.md:479` |
| C2 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:146`, `:514` |

### Conditions

- **C1 [was C1] (P1–P6)**: before the `feat:` PR merges, every reference driver of the archetypes that compose the changed capabilities implements the change:
  - *kind*, *family* and *glbp* on `GatewayRedundancy`;
  - *vrf*, the id-less network and the `DhcpLease` fields on `ApplianceVlans`;
  - `advertisement_rules` and `neighbor_ranges` on `Bgp`;
  - `unplaced_interfaces` on `Ospf`.

  Each implementation checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The Verification section records this (lines 479–482), and it is discharged with the `feat:` PR.
- **C2 (P1)**: for as long as `remove_group` refuses a GLBP group whose *balancing* is held, `set_group` refuses per value (`NotSupportedError`, nothing sent) a write that would leave a held *balancing* where the found group holds none. That covers a new GLBP group with *balancing* not `None`, and a held method written over a found `None`. The refusal names the ground ("Refusal grounds": no way back) and the way out (*balancing* `None`). It lifts together with the `remove_group` refusal, once the device check or a cited page shows a form that takes the method line away. This is how the released `set_group` and P1's line 87 already pair the two refusals. State it beside the instruction at lines 146–148.

### Notes

- **N1 (P1)**: line 109 says "A removal takes the whole group" without pointing to the GLBP exception that now stands only in the evidence (lines 147–148). A short cross-reference there would let a driver author find it without reading the evidence.

<!-- reviewer: reviewing-change-proposals sha: c5ade99d261ba089a6c1b2b87c0079192b2f06aa kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on 0c42203; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Prior C2 met: `set_group` now refuses a held *balancing* where the found group holds none, and the refusal lifts together with the `remove_group` refusal. Reference drivers deferred (C1 [was C1]) |
| P2 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from 0c42203 |
| P3 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from 0c42203 |
| P4 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from 0c42203 |
| P5 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from 0c42203 |
| P6 | accept with conditions | yes | Reference drivers deferred (C1 [was C1]); carried from 0c42203 |
| P7 | accept | yes | No finding; carried from 0c42203 |

This incremental review covers 0c42203 to c5ade99. The only changed path is the proposal file. It has two hunks, both in P1:

- the removal sentence of the proposed design (lines 109–111), which now points to the GLBP exception;
- the unverified-evidence bullet (lines 147–152), which adds the `set_group` refusal next to the `remove_group` refusal.

Both hunks answer the prior review: C2 and N1. Neither adds a member, a signature or a placement, so no item escalates. The contract-surface report shows no change, as expected for a proposal.

### 0. Neutrality

The changed lines contain no violation. The design sentence (lines 110–111) names no vendor. The command words in the evidence bullet (`no glbp <n> ip`) stand inside P1's Neutrality evidence.

### 1. Recorded decisions

The delta reopens no decision. The new `set_group` refusal applies the released `set_group` text: a family that refuses a removal refuses a write that would create what no member could take away. P1's own line 87–88 already pairs the two refusals ("Both lift together"). The refusal is on the "Refusal grounds" ground of no way back. It is not the removal refusal over unreported settings that "Undo" withdrew on 2026-12-24.

### 2. Vendor and tool neutrality

The reviewed-family list is unchanged. The delta rests on the same two GLBP facts the prior review checked against the Cisco IOS First Hop Redundancy Protocols Command Reference (entries "glbp ip" to "glbp weighting"):

- `no glbp <n> load-balancing` is a setting (`OFF`);
- no entry says that the last `no glbp <n> ip` takes the group's other lines along.

The second fact stays marked unverified, with its device check (lines 147–155).

### 3. Placement ladder walked

No change. Both refusals are per-family applications of released refusal grounds and add no member.

### 7. One consumer, and why now

No capability or member changes. The prior counts and core placement stand. The reference-driver condition stays deferred to the `feat:` PR, and the Verification section records it (lines 483–486) → C1.

### 8. Every write verifiable

- **`set_group` (P1, GLBP)**: for as long as `remove_group` refuses a group with a held *balancing*, `set_group` refuses per value a *balancing* that is not `None` where the found group holds none, a new group included (lines 149–152). The refusal names its ground ("no way back", "Refusal grounds") and the way out (*balancing* `None`). That closes the two paths the prior review named:
  - creating a group with a held method, `OFF` included, is refused;
  - writing a held method over a found `None` is refused.

  Changing one held method to another stays open, and writing the found record back undoes it. A found group that already holds a method is the as-found state, which no test created. Every state a test can now reach through `set_group` can be taken back through the contract. "Per value" is the document's `NotSupportedError` refusal (line 84), and nothing is sent.
- **`remove_group` (P1, GLBP)**: unchanged from 0c42203. The two refusals lift together "when the check or a cited page shows a form that takes the line away" (lines 151–152), as C2 asked.
- **`set_vlan` / `delete_vlan`, `set_bgp_config`, `set_ospf_config`**: not touched by the delta. Carried from 0c42203.

### 9. Precise types

No type changes in the delta.

### 10. Proportionality

The delta makes no typing or contract change, and `testprotocols` gains no runtime code: `yes`.

### 11. Method grain

- **Atomic**: the new refusal sends nothing, so it opens no window.
- **Orthogonal, Granularity**: no change.

### 12. Unambiguous members

- **(a)**: `None` and `OFF` for *balancing* stay distinct. The refusal treats both held states the same way ("not `None`"), which is right, because neither has a way back while the removal is refused. No finding.
- The delta touches nothing else under this question.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | `docs/proposals/2026-12-27-lan-and-routing-records.md:483` |
| C2 | met | `docs/proposals/2026-12-27-lan-and-routing-records.md:149`, `:110` |

### Conditions

- **C1 [was C1] (P1–P6)**: before the `feat:` PR merges, every reference driver of the archetypes that compose the changed capabilities implements the change:
  - *kind*, *family* and *glbp* on `GatewayRedundancy`, with the paired GLBP refusals of `set_group` and `remove_group`;
  - *vrf*, the id-less network and the `DhcpLease` fields on `ApplianceVlans`;
  - `advertisement_rules` and `neighbor_ranges` on `Bgp`;
  - `unplaced_interfaces` on `Ospf`.

  Each implementation checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The Verification section records this (lines 483–486), and the `feat:` PR discharges it.

### Notes

- **N1**: round 3 was the last round the README allows ("Rounds"), but the document does not show it yet. The header still says Round 2 (line 7), the round-3 review response is not appended, and no response table lists the answer to its C2 (lines 147–152). A maintainer merges only once every item has an **Outcome** ("Merge"). Adding the Outcome section, with each item's decision and date as in the table above, will let the PR merge.

<!-- reviewer: reviewing-change-proposals sha: e0d5f5607cede4b2793eef9aa0595c112658fb38 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on c5ade99; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Outcome matches the final-round decision. Reference drivers deferred (C1 [was C1]); carried from c5ade99 |
| P2 | accept with conditions | yes | Outcome matches the final-round decision. Reference drivers deferred (C1 [was C1]); carried from c5ade99 |
| P3 | accept with conditions | yes | Outcome matches the final-round decision. Reference drivers deferred (C1 [was C1]); carried from c5ade99 |
| P4 | accept with conditions | yes | Outcome matches the final-round decision. Reference drivers deferred (C1 [was C1]); carried from c5ade99 |
| P5 | accept with conditions | yes | Outcome matches the final-round decision. Reference drivers deferred (C1 [was C1]); carried from c5ade99 |
| P6 | accept with conditions | yes | Outcome matches the final-round decision. Reference drivers deferred (C1 [was C1]); carried from c5ade99 |
| P7 | accept | yes | Outcome matches the final-round decision; no finding (N1 on the Outcome's wording); carried from c5ade99 |

This incremental review covers c5ade99 to e0d5f56. The only changed path is the proposal file. It has three hunks, and none of them touches an item's text:

- the header (lines 7–8): Round 3, Status `accepted with conditions`;
- "Round 3 — response to conditions" (lines 526–535) and **Outcome** (lines 537–550);
- the review responses on 0c42203 (line 859) and c5ade99 (line 957), appended below the earlier ones. The c5ade99 text is the same as the prior review.

This is the record that the prior review's note asked for. It is the status refresh after the final round (round 3, the last the README's "Rounds" allows), so it is judged on three points:

1. **Every final-round condition is answered, with where it lives.** Round 3's C1 is carried to the `feat:` PR (line 530, Verification at lines 483–486). Its C2 is taken in P1's evidence (line 531, lines 149–152). Its N1 is answered too (line 532), although notes need no answer.
2. **The Outcome gives every item a decision and a date and matches the final-round table.** P1–P6 are `accepted with conditions` and P7 `accepted`, all dated 2026-12-28. That is the decision the round-3 review (lines 866–872) and the c5ade99 refresh (lines 964–970) gave each item. No item is raised above its review decision.
3. **No new design.** The delta adds no member, signature, placement or decision, so no item escalates. The P1 Outcome row binds the paired GLBP refusals and the device checks, which P1's evidence (lines 147–155) and the Verification section (line 482) already state. `accepted with conditions` is one of the README's Status values (`docs/proposals/README.md`, header table).

The contract-surface report shows no change, as expected for a proposal.

### 0. Neutrality

The changed lines break no neutrality rule. The new tables name no organisation, site, address or person. The command words in the appended reviews (`no glbp <n> ip`, `load-balancing`) quote P1's Neutrality evidence, inside the review team's own text.

### 1. Recorded decisions

The delta reopens no decision. The Outcome records the maintainer's decision of 2026-12-28. It agrees with "Decisions of the maintainer" (lines 488–496) and with every review response.

### 7. One consumer, and why now

No capability or member changes, and the prior counts and core placement stand. The reference-driver condition stays deferred to the `feat:` PR. The Verification section (lines 483–486) and each Outcome row of P1–P6 record it → C1.

### 8. Every write verifiable

The delta changes no write. `set_group` / `remove_group` (P1), `set_vlan` / `delete_vlan`, `set_bgp_config` and `set_ospf_config` are carried from c5ade99.

### 9. Precise types

No type changes in the delta.

### 10. Proportionality

The delta makes no typing or contract change: `yes`.

### 11. Method grain

No member changes in the delta; carried from c5ade99.

### 12. Unambiguous members

No member, field or value changes in the delta; carried from c5ade99.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | `docs/proposals/2026-12-27-lan-and-routing-records.md:483`, `:530`, `:544` |

### Conditions

- **C1 [was C1] (P1–P6)**: before the `feat:` PR merges, every reference driver of the archetypes that compose the changed capabilities implements the change:
  - *kind*, *family* and *glbp* on `GatewayRedundancy`, with the paired GLBP refusals of `set_group` and `remove_group`;
  - *vrf*, the id-less network and the `DhcpLease` fields on `ApplianceVlans`;
  - `advertisement_rules` and `neighbor_ranges` on `Bgp`;
  - `unplaced_interfaces` on `Ospf`.

  Each implementation checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The Verification section (lines 483–486) and the Outcome (lines 544–549) record this, and the `feat:` PR discharges it.

### Notes

- **N1 (P7)**: the Outcome row (line 550) says "the class docstring of `Ospf`" carries P7's sentence. P7 itself places the sentence on the member `Ospf.list_ospf_processes` (lines 33, 450). The released member docstring already holds the paragraph on processes that a read leaves out. Naming the member in the Outcome row would keep the `feat:` PR from putting the sentence in the class docstring instead.
