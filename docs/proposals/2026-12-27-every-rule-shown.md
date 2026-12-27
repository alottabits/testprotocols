# Proposal: every rule the device holds is shown

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `every-rule-shown` — maintainer-originated: a test that reads a rule list sees every rule that acts on its traffic, whoever wrote it, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

On some families a rule can decide a test's traffic while no function returns it. `GAPS.md` states these cases as
temporary (`packages/testprotocols/GAPS.md`, the entries of 2026-12-26 "rules without the driver's mark that no function
reports" and "objects that a read leaves out on some families"). This proposal closes the ones on rule lists.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | A `vrf` argument on the rule lists, `L3Firewall.list_rule_instances`, one meaning of `vrf` | extend |
| P2 | `PortForwardRule.lan_ip` may be `None`: the device itself | deprecate, changed at once |
| P3 | `SiteToSiteVpn.get_policy_routes`: every entry that sends a flow around the routing table | extend |
| P4 | `L3Firewall.get_rule_table`: one device rule table in its own order | extend |
| P5 | The same table over several firewall policies; not yet confirmed, can be struck | extend |
| P6 | `ShapingRule.limit_group`: rules that share one limit; every packet mark with a queue is listed | defaulted field |
| P7 | `FirewallZones.list_interface_groups`: interface groups that are not zones | extend |
| P8 | Rules in every policy set of a stack | driver-only |

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that the needs of P1 to P4 and P6 to P8 are
met before 0.14.0. That is a decision on the need; the forms are proposed, but for two points of P1, **accepted by the
maintainer on 2026-12-27**: (1) `vrf` names the part of the device with its own routes, whatever the family calls it, a
segment and a service VPN included, which replaces the condition accepted for syslog in
`2026-12-25-syslog-transport.md`; (2) on the family with service VPNs `None` is the service VPN of the inventory, for
syslog too, and the transport VPN is `"0"`. P5 was **added after the decision on the need and is not yet confirmed by
the maintainer**.

**What it rests on.** `2026-12-25-filter-and-nat-rules.md` (`unreported_matches`, `AccessLists.get_rule_table`,
`VpnExclusion`), `2026-12-25-routing-processes.md` (`vrf` on `Bgp` and `Ospf`) and `2026-12-25-syslog-transport.md`, all
accepted. Names in quotes such as "Matched by key" are rules of `docs/archetypes/README.md`. An *instance* is what `vrf`
names; the *appliance families* are the five reviewed ones with `L3Firewall`, the *router families* the eight of the
managed router.

## Items

### P1 — capability protocols with a rule list: the `vrf` argument

- **Item.** `L3Firewall`, `L7Firewall`, `NatRules`, `TrafficShaping`, `SdwanPolicyManager`, `SiteToSiteVpn`; the text on
  `vrf` in `docs/archetypes/README.md` and in the members and records named below.
- **Need.** An appliance divides a site into a staff part and a guest part, each with its own routes and its own
  firewall list. The guest part blocks port 443. A test reads `get_outbound_rules()`, sees no such rule and expects the
  guests' traffic to pass. The read covers the staff part only, and nothing in the answer says so. Checked:
  `list_bgp_processes` names only parts that run BGP; no rule list takes or reports a part.
- **Proposed design.** A keyword-only argument on the read and the write of each list, and one listing:
```python
def set_outbound_rules(self, rules: list[L3Rule], *, vrf: str | None = None) -> None: ...
def get_outbound_rules(self, *, vrf: str | None = None) -> list[L3Rule]: ...
# the same on: L3Firewall inbound and vpn rules; L7Firewall.set_rules / get_rules;
# NatRules one-to-one, one-to-many, port-forwarding and outbound rules;
# TrafficShaping.*_shaping_rules; SdwanPolicyManager.*_uplink_selection;
# SiteToSiteVpn.*_vpn_exclusions (both overloads)
class L3Firewall(Protocol):
    def list_rule_instances(self) -> list[str | None]: ...
```

Docstring **added** to each of these members:
> *vrf* names the instance whose rules this call reads or replaces (``docs/archetypes/README.md``, "One meaning of
> ``vrf``"). The rules of other instances are not returned, and a write, the empty list included, leaves them as held. A
> rule the device holds once for several instances is returned for each of them, and a write through one changes it for
> all, which the driver's docstring states ("Shared-object scope"). For a list the device holds once for all instances,
> ``None`` is that list; any other value is refused per value, the message saying that the list holds for every
> instance.

Docstring of `list_rule_instances`:
> Return every instance that *vrf* can name in at least one rule list of this device, ``None`` first. ``[None]`` means
> that no list takes another value. Where the interface shows only the instances that hold rules, the driver's docstring
> says so.

**Added** to `docs/archetypes/README.md`, after "Read and write reach", as three rules:
> **One meaning of `vrf`.** `vrf` names the part of the device that has its own routes, whatever the family calls it: a
> routing instance, a segment, a service VPN. `None`, also when *vrf* is omitted and the member's docstring says nothing
> else, is the instance the driver works in by default, which its docstring names: the main table where the family has
> one. That instance has no other name here: a driver refuses the family's own name or number for it per value, the
> message pointing to `None`, and a read reports it as `None`. Only a record whose docstring says that `None` means "the
> entry names none" differs.
>
> The name is the device's own; where the family prints none, it is the instance's identifier. The empty string is
> malformed (`ValueError`). An instance the device does not hold raises `KeyError` before anything is sent. Where the
> interface does not list every instance, a name the driver cannot find is not called missing: it is sent and the device
> answers, or, where the write takes only an identifier the driver cannot find, it is refused per value, saying so.
> Where two instances have one name, a read that would report it and a call that names it raise the no-acknowledgement
> error, naming both.
>
> **Which lists cover every instance.** A list member without a *vrf* argument whose record has a `vrf` field covers
> every instance, in the read and in a whole-list write. One that takes *vrf* covers the instance named, and no other,
> unless its docstring says that an omitted *vrf* means all.
>
> **`None` in a request.** It states what the field's docstring says `None` is. For a setting that can be absent that is
> "none held", and a held value is removed. Where the docstring says that `None` makes no statement, the held value
> stays, and a read does not give `None` there while the device holds a value the field can state.

In the same document, "Read and write reach" names three more exceptions to "every rule is visible in exactly one
place", each without a write: `L3Firewall.get_rule_table`, `SiteToSiteVpn.get_policy_routes` and
`FirewallZones.list_interface_groups`.

**Replaced** in `Bgp` (with `get_device_router_id`), `Ospf`, `StaticRoutes`, `NetworkProbe`, `RouteEntry`,
`StaticRoute`, `ProbeConfig`, `OspfProcess` and `BgpProcess`: each sentence, short form or field comment that says
"``None`` is the main table", that "the main table has no name in this contract", or that its own name or number is
refused, becomes "``None`` is the instance the driver works in by default, which its docstring names; it has no other
name here (``docs/archetypes/README.md``, "One meaning of ``vrf``")". *One process for all instances* in `Bgp` keeps
"main table". In `StaticRoute`, "A family that numbers its instances reports instance 0 as ``None``" becomes:
> A family that numbers its instances reports instance 0 as ``None``, unless ``None`` is another instance there;
> instance 0 then reads ``"0"``, and is written so.

So on a family with numbered service VPNs `None` is the service VPN of the inventory for routes, BGP, VLANs, rules and
syslog, and the transport VPN is `"0"`. The text of `SyslogServer.vrf`, and of the README clause on a syslog destination
"that no document establishes as a routing instance", changes in `2026-12-27-servers-channels-bindings.md`, P4.

**Replaced** in `get_outbound_rules`, `L7Firewall.get_rules` and the three inbound reads of `NatRules`: the words on "a
rule of a network segment other than the one the driver's inventory names" go.

*One device list for all instances.* The read returns the rules of the instance asked for, in the list's order; the
write replaces those alone. A rule of another instance counts for the place of a new one like a rule of another function
("Matched by key"). `ContentFiltering`, `get_translations` and `get_class_counters` take no `vrf`; in an instance
`ContentFiltering` does not reach, a URL rule is returned by the firewall read, with its URL in `unreported_matches`.

*Driver work beside the lists.* `list_bgp_processes` names other instances that every other `Bgp` member refuses "for
now". On two families the members now take those names, since the look-up is built here anyway; a third goes on
refusing, since its write has no field for the instance of a neighbour. The routing table of one of the two holds the
routes of every instance without saying which: each route gets its `vrf` once the field is verified.

- *Other form.* A `vrf` field on every rule: a 0.13.0 caller's `set_outbound_rules([])` would clear the other instances.
- **Mechanism.** `extend`: the instance has to be said on the call, as on `Bgp` and `Ospf`. **Placement.** promote: the
  six protocols; the one listing on `L3Firewall`. **Affected.** 13 drivers take the argument, 5 implement the listing, 2
  extend `Bgp`.
- **Neutrality evidence.**

| Family | Rules per instance | Takes `vrf` |
| --- | --- | --- |
| VeloCloud | firewall and QoS lists per segment; one edge-wide inbound NAT list whose rules name a segment [1] | every list |
| Cisco Meraki MX | one steering list; each preference carries `vrf` with `id` and `name` [2] | steering only |
| Cisco Catalyst SD-WAN | NAT in the service VPN's parcel; a traffic policy names a list of VPNs; firewall policies go by zone pair | NAT, VPN rules, shaping, steering, exclusions |
| Palo Alto Prisma SD-WAN, Fortinet FortiGate | none found in the rule schemas or in `config firewall policy` | none |
| the eight router families | a static NAT entry can name one on IOS XE, Comware and VRP; the read raises over it | none, for now |

1. VeloCloud Orchestrator Developer Guide 3.3, firewall module: "outbound firewall rules and logging are configured on a
   per-segment basis", inbound rules "via a segmentId property". Orchestrator Portal API v1: `device_settings_segment`
   holds a segment's own static routes, BGP and OSPF.
2. Dashboard API v1, "Show uplink selection settings for an MX network"; the update takes `vrf.id` and says "Omit this
   field to use the default VRF". No read that lists a network's VRFs was found.

- *VeloCloud*: no page says that a segment has a routing table. **Unverified**; device check: give two segments one
  prefix with two next hops, and read both.
- *Meraki MX*: `vrf` is the VRF's name, as on `Bgp`; the word `vrf.id=…` the driver gives today goes. The driver finds
  the id of a name only where a held object prints both, so it refuses a name it cannot find.
- *Catalyst SD-WAN*: one inventory key names the service VPN that `None` stands for, for every capability; the companion
  proposals use the same key. With one service VPN it can be left out. With several and no key, every member that takes
  or reports a `vrf` raises the no-acknowledgement error naming the key, syslog included. A traffic policy for several
  VPNs is the shared rule of the docstring; today the read raises over it.
- *`Bgp`*: VeloCloud (a process per segment) and Catalyst SD-WAN (a process per VPN) take the names; Meraki MX refuses.
  The routing table is Catalyst SD-WAN's, "Real-Time Monitoring: IP"; the field that holds a route's VPN is
  **unverified**, device check: read the table with routes in two VPNs. Until then the driver says that the table does
  not tell the instance.

### P2 — model `PortForwardRule`: a forward to the device itself

- **Item.** `PortForwardRule.lan_ip`; `NatRules.get_port_forwarding_rules` and `set_port_forwarding_rules`.
- **Need.** A router sends every DNS query from the LAN to its own resolver, whatever server the client asked. A test
  that queries an outside server gets the router's answer. The rule behind it is a destination translation without an
  inside host, and no read returns it. Checked: `lan_ip` is required, so the record cannot state it; `get_translations`
  shows a translated connection, not the rule.
- **Proposed design.** `lan_ip: str | None`, still required. Docstring **added** to `PortForwardRule`:
> *lan_ip* is the inside host the traffic is sent to. ``None`` means the device itself, on the port *local_ports*
> states, or the port the traffic came for where none is stated. It never means that the device gave no address. With
> ``None`` the rule takes the matching traffic whatever address it was sent to; a held rule that takes only traffic for
> the device's own addresses names that in *unreported_matches*. *lan_ip* is not part of the key. A family that holds no
> such rule refuses ``None`` per value.

In `get_port_forwarding_rules` the paragraph on "a rule that sends traffic to the device itself" is **replaced** by: "A
rule that sends traffic to the device itself is reported with *lan_ip* ``None``, whoever wrote it."

*Write.* A new rule is written for every destination address. A condition without a field, such as a group of
interfaces, is kept on a held rule; once removed, such a rule cannot be written back. In
`OneToManyNatRule.port_forwards`, `None` is a caller error (`ValueError`): those forwards lead to inside hosts.

- *Other form.* A record and list of its own for local redirects would split one ordered device list over two writes.
- **Mechanism.** `deprecate`, changed at once under "The no-period exception" of
  `docs/architecture/precise-types-design.md`. Both conditions hold: the family gives no address for such a rule, and a
  twin field would leave the required `lan_ip` unfillable. The instance is recorded there. **Placement.** promote: the
  record that holds port forwards. **Affected.** 13 drivers: 1 reports and writes the form, 12 refuse `None`.
- **Neutrality evidence.**
  - *MikroTik RouterOS holds it.* CLI Reference, `/ip/firewall/nat`: "redirect - replaces the destination port of an IP
    packet with one specified by to-ports parameter and destination address to the address of the virtual or physical
    incoming interface". The driver writes other forwards with `dst-address-type=local`; a redirect must not have it, or
    it catches nothing sent elsewhere. **Unverified**: without `to-ports` the port stays. Device check: redirect UDP 53
    without it.
  - *The other twelve families refuse.* Their drivers' forward records all name an inside address; that no local form
    exists is **unverified** per family, and a page lifts the refusal.

### P3 — capability protocol `SiteToSiteVpn`: every policy route

- **Item.** `SiteToSiteVpn`, one new read and its record.
- **Need.** A test expects traffic to a branch to use the tunnel. A policy route on the LAN interface sends port 443
  straight out of the WAN. `get_vpn_exclusions` returns `[]`, since that policy is not the one the driver keeps its
  exclusions in. Checked: `AccessLists.get_rule_table` tells what passes, not where it goes.
- **Proposed design.**
```python
@dataclass(frozen=True, kw_only=True)
class PolicyRoute:
    match: FlowMatch | None
    action: str
    interfaces: tuple[str, ...]
    enabled: bool
    is_exclusion: bool
    unreported_matches: tuple[str, ...]
class SiteToSiteVpn(Protocol):
    def get_policy_routes(self) -> list[PolicyRoute]: ...
```
> Return every entry by which the device forwards a flow otherwise than its routing table or its tunnels would, whoever
> wrote it. ``PolicyRoute.is_exclusion`` marks the ones ``get_vpn_exclusions`` returns. A steering rule that
> ``SdwanPolicyManager.get_uplink_selection`` returns is not repeated here. The entries of one device list are in
> evaluation order; where the family keeps them in several places, the driver's docstring names the places and which
> decides first. An entry held off is returned. A policy bound to nothing sends no traffic: it is not returned, and the
> driver's docstring says so.
>
> The member has no write. A family refuses it (``NotSupportedError``) where it can hold no such entry, or where the
> driver cannot read them yet; the message says which.

Docstring of `PolicyRoute`:
> *match* is what the entry matches; ``None`` where it has conditions and no ``FlowMatch`` field states any.
> *unreported_matches* names each condition no field states. *action* is what the entry does with the flow, in the
> device's own words: a next hop, an interface, a drop, "not policy routed". It is never empty. *interfaces* are those
> on whose incoming traffic it acts, sorted; ``()`` means every interface. An entry for traffic the device itself sends
> has the device's word for that in *unreported_matches*.

In `get_vpn_exclusions` "… is reported by no function, for now" is **replaced** by "… is reported by
``get_policy_routes``".

- *Other form.* A `managed` flag on `VpnExclusion`: a foreign entry may lead into another tunnel, which that record
  cannot state, and `set_vpn_exclusions([])` would then remove policy that is no exclusion.
- **Mechanism.** `extend`. **Placement.** promote: `SiteToSiteVpn`, beside the list whose gap it closes. **Affected.**
  13 drivers: 6 implement, 7 refuse.
- **Neutrality evidence.**

| Family | Where the entries are | Order |
| --- | --- | --- |
| Cisco IOS XE | `ip policy route-map` per interface, `ip local policy route-map` for its own packets [1] | route-map sequence |
| H3C Comware 7 | interface PBR and local PBR [2] | "A smaller node number has a higher priority" |
| Huawei VRP | a traffic policy with `redirect ip-nexthop`; `ip local policy-based-route` [3] | classifier precedence |
| Fortinet FortiOS, FortiGate | `config router policy`, with `status`; `deny`: "Do not search policy route table." [4] | table order |
| MikroTik RouterOS | IPsec policies with `action=none`; marks set by `mark-routing`; the routing rules [5] | see below |

[1] IP Routing: Protocol-Independent Command Reference. [2] Policy-Based Routing Configuration Guide, "PBR types". [3]
Command Reference V300R019. [4] CLI Reference. [5] RouterOS Manual, "Routing Decision", and the IPsec and mangle pages.

- *RouterOS*: the page gives the routing order, `mangle`, `vrf-lookup`, `local`, `user`, `main`, as the default of a
  setting. An IPsec policy is a separate step. The argument list of `/routing/rule` is on no saved page: **unverified**,
  device check: print one rule of each form.
- *Juniper Junos and Ekinops OneOS6 refuse as "not read yet"*: a second filter or route map can exist there. So does
  *Cisco Catalyst SD-WAN*, for a policy of another name. *Nokia SR OS, Cisco Meraki MX, VeloCloud and Prisma SD-WAN
  refuse*: their drivers know no such entry beyond exclusions and steering rules.

### P4 — capability protocol `L3Firewall`: the rule table

- **Item.** `L3Firewall`, one new read and its record.
- **Need.** A device holds one list: first "allow 192.0.2.0/24 to any", then "block video streaming". A test reads the
  first rule from `get_outbound_rules` and the second from `L7Firewall.get_rules`, and expects the video to be blocked.
  It passes, since the first rule decides. A rule from the guest zone to the server zone is in no list at all. Checked:
  `AccessLists.get_rule_table` answers for an interface binding with access-list records, and no appliance composes it.
- **Proposed design.**
```python
class PolicyListName(StrEnum):
    OUTBOUND = "outbound"        # L3Firewall.get_outbound_rules
    INBOUND = "inbound"          # L3Firewall.get_inbound_rules
    VPN = "vpn"                  # L3Firewall.get_vpn_rules
    APPLICATION = "application"  # L7Firewall.get_rules
    URL = "url"                  # ContentFiltering.get_url_patterns
@dataclass(frozen=True, kw_only=True)
class PolicyTableRule:
    rule: L3Rule | L7Rule | UrlPattern
    lists: tuple[PolicyListName, ...]
    ingress: tuple[str, ...]
    egress: tuple[str, ...]
    enabled: bool
    is_default: bool
class L3Firewall(Protocol):
    def get_rule_table(self, *, vrf: str | None = None) -> list[PolicyTableRule]: ...
```
> Return every firewall rule of the instance *vrf* in the order in which the device evaluates them; the first that is on
> and matches decides. This member is for a family that holds the rules of several lists of this contract in one table.
> No rule is left out: not one that is off, not a default rule, and not one that no other function reports. A rule whose
> action or match cannot be stated makes the read raise the no-acknowledgement error, naming the rule. A family that
> holds each list apart refuses the member (``NotSupportedError``). The member has no write.
> ``AccessLists.get_rule_table`` is the member for a list bound to an interface.

Docstring of `PolicyTableRule`:
> *lists* names every list whose read returns the rule, one or several; ``()`` means that none does. *rule* is equal to
> the one that read returns; where *lists* is empty it is an ``L7Rule`` if the rule matches an application, else an
> ``L3Rule``. *ingress* and *egress* hold the interfaces or zones the rule names on each side, in the device's own
> words, sorted; ``()`` means any. *enabled* is the rule's own state, also where *rule* has no field for it.
> *is_default* marks what the device holds as the answer for traffic no other rule matched: a rule of a default set, or
> a policy's default action. It stands last. What the device does without any setting is stated in the driver's
> docstring.

In `get_outbound_rules` and `L7Firewall.get_rules` "no read shows their place among the rules of …" is **replaced** by
"``get_rule_table`` shows their place among …"; a rule "between two zones that none of the three rule lists covers" is
now "returned by ``get_rule_table`` only".

- *Other form.* A read of the leftover rules only: it does not answer which rule decides.
- **Mechanism.** `extend`. **Placement.** promote: `L3Firewall`, which owns three of the five lists. **Affected.** 5
  drivers: 3 implement, 2 refuse (one of them until P5).
- **Neutrality evidence.**
  - *Palo Alto Prisma SD-WAN.* Published API: `SecurityPolicyV2Set.policyrule_order`; address and application rules
    share it. A site has a stack of sets. Administrator's Guide, "Add a Security Policy Stack": the device "evaluates
    policy sets from left to right, and policy rules top to bottom within a policy set. The device stops evaluation
    after it finds the first matching rule." At most four sets, then the Default Policy Set
    (`defaultrule_policyset_id`), whose rules are the default rules here. **Unverified**: that `policyset_ids` is the
    order left to right. Device check: two opposite rules in two sets.
  - *VeloCloud.* Orchestrator Portal API v1, `firewall_segment.outbound`: address, application and URL rules in one list
    per segment. The inbound list holds NAT and is not part of it.
  - *Fortinet FortiGate.* CLI Reference, `config firewall policy`: outbound, inbound and VPN policies in one table.
    Application control is a profile a policy names, so its entries are not in the table.
  - *Cisco Meraki MX refuses*: Dashboard API v1 has an endpoint per list. *Cisco Catalyst SD-WAN* refuses until P5.

### P5 — the rule table over several policies

**Added after the maintainer's decision, not yet confirmed by the maintainer.** It can be struck without a change to P4.

- **Item.** `PolicyTableRule`, one field; `L3Firewall.get_rule_table`.
- **Need.** A controller lets an operator make a firewall policy under any name and attach it to a pair of zones. The
  driver reads the policies under its own names. A policy `block-guests` stops the test's traffic, and every read says
  there is no such rule. Checked: no member lists policies.
- **Proposed design.** `policy: str | None` on `PolicyTableRule`: "*policy* is the device's own name of the policy or
  policy set that holds the rule; ``None`` where the family has one table without either." **Added** to
  `get_rule_table`:
> On a family that attaches firewall policies to pairs of zones, the table holds the rules of every attached policy,
> pair by pair, a pair's default action last; between two pairs the order means nothing. A rule of a policy attached to
> two pairs is returned once for each. Where two policies are attached to one pair and their order is not established,
> the read raises the no-acknowledgement error naming both. A rule of a named list whose policy is attached to no pair
> is in that list and not in the table: it decides no traffic.

The rule lists keep to the policies the driver names; the docstrings point to ``get_rule_table`` for the others.

- *Other form.* Lists that follow the zone pair, whatever the policy's name: `set_outbound_rules([])` would then empty
  an operator's policy.
- **Mechanism.** `extend`, with P4; after a release the field would need a default. **Placement.** promote: the record
  of P4. **Affected.** 1 driver, **from controller release 20.15 only. On release 20.12, for which that driver is built,
  it goes on refusing**: no document read shows the policy's content there.
- **Neutrality evidence.**
  - *Cisco Catalyst SD-WAN.* Terraform provider "terraform-provider-sdwan", resources `sdwan_embedded_security_policy`
    (its `assembly` attaches each NGFW policy to zone pairs, `srcZone` and `dstZone`) and
    `sdwan_embedded_security_ngfw_policy` (`sequences`, `disableSequence`, `defaultActionType`); minimum Manager
    20.15.0. The Manager API 20.12 has the policy's path, without its schema.
  - **Unverified**, each with its device check: the order of two policies on one pair, or whether that is accepted
    (attach two with opposite actions, send one flow); the form on 20.12 (read a policy there); what a pair without a
    policy does (send a flow). The table gives a zone's name, not its members.

### P6 — model `ShapingRule`: rules that share one limit

- **Item.** `ShapingRule`; `TrafficShaping.get_shaping_rules` and `set_shaping_rules`.
- **Need.** Two rules each show a limit of 10 Mbit/s, one for backups, one for updates. A test runs both and expects 20.
  The device gives 10: both use one queue. On one family, marks and queues of another hand are not reported at all, so a
  test sees no limit where there is one. Checked: `limit_scope` says how the traffic of one rule shares its limit, not
  how rules do.
- **Proposed design.** `limit_group: str | None = field(default=None, kw_only=True)`. Docstring **added**:
> *limit_group* names the limit this rule shares with other rules of this list, by the device's own name of the object
> that holds it (a queue, a shaper). The rules of one group have the limit together. ``None``: the rule shares its limit
> with no other rule of this list, or has none. The rules of a group state the same *bandwidth_limit_kbps*,
> *limit_scope* and priority. A request in which they differ, in which one rule alone names a group, or in which a rule
> names a group and no limit is a caller error (``ValueError``). It is not part of the key. A family whose rules cannot
> share a limit refuses a group per value.

In `get_shaping_rules`, "a rule without the driver's mark" goes from the text on `GAPS.md`. **Added**:
> A family that limits by packet marks and queues returns one rule for each marking rule and each queue that takes its
> mark, whoever wrote them. A condition without a field is named in ``unreported_matches``: a connection mark, the place
> where the packet is marked, the interface a queue is bound to. A rule is on where its marking rule and its queue are
> both on and in use.

*How the family that marks packets reads.* No common set-up makes the read raise:

| The device holds | The read returns |
| --- | --- |
| a packet mark set from a connection mark | the rule, with the word `connection-mark=voice`; which traffic got that connection mark is not told, a `lossy:` line |
| marking at another place than the driver's | the word `chain=postrouting` |
| a queue on one interface, so a limit in one direction | the word `parent=ether1` |
| a queue under another queue | the word `parent=upload`, and the word of each queue above; the limit of the queue above is a `lossy:` line |
| one mark with two queues, up and down | two rules, one per queue, apart by their `parent` words |
| one queue for several marks, or one mark set by several rules | one rule each, one `limit_group` |
| a DSCP change of another hand, tied to no listed mark | a rule with `dscp_tag` and no limit |
| marks set for IPv6 packets | a rule with the word of that table |

*What remains.* (1) A queue for packets without a mark classifies nothing and is not in this list; `get_uplink_limits`
raises over one that limits an uplink. (2) A queue that selects by address, without a mark, and holds one limit per
direction is not in this list; it gets a GAPS line of its own. (3) A mark no queue takes, of another hand, has no effect
on the traffic and is not returned. (4) A limit that is no whole number of kbit/s makes the read raise, naming the
queue; nothing true can be stated.

*Write.* A held rule stays with its words. A changed limit changes the queue, and so every rule of its group. A removed
rule goes with its marking rule; the queue goes with its last rule; a connection mark and a queue above stay. Giving a
rule of a group `None` gives it a limit of its own.

- *Other form.* A read-only list of marks and queues: it shows one family's objects in that family's terms, and does not
  help where two rules share a shaper.
- **Mechanism.** `defaulted field`; the wider list is driver work under "Read and write reach". **Placement.** promote:
  the record that holds the limit. **Affected.** 13 drivers compile unchanged; 3 fill the field, 10 refuse a group.
- **Neutrality evidence.**
  - *Fortinet FortiOS and FortiGate.* CLI Reference, `config firewall shaper traffic-shaper`, `per-policy`, off by
    default: "All referring policies share one traffic shaper." Both reads give each policy the limit as if it were its
    own. A firewall policy outside this list can name the shaper too: a `lossy:` line.
  - *MikroTik RouterOS.* CLI Reference, `/queue/tree` (`packet-mark` takes several marks); RouterOS Manual, "Queue
    tree": "With another queue as the parent, the queue is a child of that queue"; "Queue trees have no order: each
    packet goes to the queue with its packet mark." That page's voice example uses a connection mark, the `postrouting`
    chain and a queue under a parent on `ether1`; the table above covers it, except its queue for `no-mark` (case 1).
    Case 2 is `/queue/simple`. **Unverified**: which of two queues takes a packet whose mark both list. Device check:
    one mark, two queues on `global`, read the counters.
  - *The other ten families refuse a group.* Their drivers write a limit in the rule's own class or policer. Whether an
    operator can make two rules share one is **unverified**; device check: let two rules name one.

### P7 — capability protocol `FirewallZones`: groups that are not zones

- **Item.** `FirewallZones`, one new read and its record.
- **Need.** A router leaves the factory with interface groups `WAN` and `LAN`, used by its firewall rules.
  `list_zones()` returns `[]`. A test creates a zone `WAN`; a group of that name is there already, and the write meets
  something no read showed. Checked: `AccessLists.get_rule_table` names such a group in a rule, not its members; a
  `Zone` needs three default actions, which the group does not have.
- **Proposed design.**
```python
@dataclass(frozen=True, kw_only=True)
class InterfaceGroup:
    name: str
    interfaces: tuple[str, ...] | None
    is_zone: bool
class FirewallZones(Protocol):
    def list_interface_groups(self) -> list[InterfaceGroup]: ...
```
> Return every named group of interfaces that firewall rules can refer to, whoever made it, the built-in ones included.
> *is_zone* says whether ``list_zones`` returns it. *interfaces* are its members, sorted; ``None``: the device works
> them out itself (a built-in group, or one that takes in or leaves out other groups), and the driver's docstring says
> how to see them. A member held off is not in *interfaces*; the driver's docstring says so. The member has no write:
> ``add_zone`` of a held name is sent, and the device answers. A family whose only such groups are its zones refuses the
> member (``NotSupportedError``).

In `list_zones` "an interface list or a zone without the driver's mark is reported by no function, for now" is
**replaced** by "an interface group that is no zone is reported by ``list_interface_groups``"; in `list_forwarding` "is
left out, for now" becomes "is left out", with its pointer to `get_rule_table`.

- *Other form.* A `Zone` with `managed=False`: the driver would invent its default actions.
- **Mechanism.** `extend`. One operating system of the reviewed families holds the concern. The member is still
  proposed, since without it an empty `list_zones` has two meanings. **Placement.** promote: `FirewallZones`, where the
  names meet. **Affected.** 13 drivers: 2 implement, 11 refuse. The router driver creates the list before it touches a
  rule, so that a rejected name changes nothing.
- **Neutrality evidence.**
  - *MikroTik RouterOS, as router and as home gateway.* CLI Reference, `/interface/list`: built-in lists `all`, `none`,
    `dynamic`, `static`, and `include` and `exclude`; `/interface/list/member`: "Dynamically added interfaces from
    include and exclude statements do not appear in this sub-menu". The home-gateway driver treats every list as a zone.
    **Unverified**: that a second list of one name is rejected. Device check: add it.
  - *The other eleven refuse*: where the family has zones, each is an object of its own that `list_zones` returns.

### P8 — rules in every policy set of a stack

- **Item.** On one family: the three inbound lists and the outbound list of `NatRules`, and the lists of `L3Firewall`,
  `L7Firewall`, `TrafficShaping`, `SdwanPolicyManager` and `SiteToSiteVpn`. No contract change.
- **Need.** A site uses two NAT policy sets. The second forwards port 8443 to a camera. `get_port_forwarding_rules`
  returns the first set only, so a test that checks "no forward is open" passes while the port is open. The same holds
  for a security, path or QoS rule in a set the driver's inventory does not name; `GAPS.md` does not list that case.
  Checked: the released text already asks for every rule.
- **Proposed design.** Driver behaviour, stated in its docstrings:
  - a read returns the rules of every set of the stack, set by set in the stack's order;
  - a write changes or removes a held rule in the set that holds it. A new rule goes into the set the docstring names,
    the first of the stack for NAT and the inventory's for the others; asked for behind a rule of a later set, it goes
    into that set;
  - a set serves every site whose stack holds it, so a write there acts on those sites too. That is stated and sent
    ("Shared-object scope"). Only an order the sets cannot hold is refused per value;
  - the outbound NAT write, which refuses today to touch a later set, follows the same rule.
- *Other form.* Write the first set only and refuse the rest: the refusal has none of the grounds of "Refusal grounds".
- **Mechanism.** `driver-only`. **Placement.** None. **Affected.** 1 driver.
- **Neutrality evidence.**
  - *Palo Alto Prisma SD-WAN.* Published API: the set stacks for NAT, security, path and priority hold up to four
    `policyset_ids`; a rule's update and delete name its set in the path. The order is documented for security (P4) and
    for path and QoS (Administrator's Guide, "Advanced Path and QoS Stacks": "ordered from left to right, with the
    left-most policy set designated as the highest priority"). **Unverified** for NAT; device check: two sets that
    forward one port to two hosts.

## Consumer action

Every 0.13.0 call still runs; the rows below say what is different. A driver author adds the new members or a stub,
`return [None]` for `list_rule_instances` where rules belong to the whole device and `raise NotSupportedError(...)`
otherwise.

| Call | What is different |
| --- | --- |
| reading `PortForwardRule.lan_ip` | a type checker reports it; handle `None` |
| `set_port_forwarding_rules` without a redirect that is held | removes it (one family); with a condition no field states it cannot be written back |
| `set_shaping_rules` without another hand's marks | removes them and their queues (one family) |
| `set_shaping_rules` built without `limit_group` | gives each rule a limit of its own where two shared a shaper (two families); start from the read to keep it |
| a member that takes or reports a `vrf`, on a device with several service VPNs (one family) | needs the inventory key, else it raises; new for syslog |
| `get_uplink_selection()`, `set_uplink_selection(...)` | the default instance only (one family); pass `vrf` for another |
| any rule list on the family of P8 | returns, and removes, rules of every policy set, shared ones included |

`GAPS.md`: in "rules without the driver's mark", the lines of `SiteToSiteVpn`, `NatRules`, `TrafficShaping` and
`FirewallZones` close. The line on policy containers of another name stays for shaping, steering and exclusions, and for
the firewall below release 20.15 (P5). In "objects that a read leaves out", the bullet on another segment is deleted
here, once `2026-12-27-lan-and-routing-records.md`, P2, covers its `ApplianceVlans` part, and the bullet on a rule
between two zones closes. The entry on an order across two lists notes that a read shows it. The entry on `Vrf` of
2026-06-14 gets an update: the new meaning, and the members that now take or report an instance. New: the queue without
a mark (P6), and, until its field is verified, the routing table that does not tell the instance (P1).

## Open choices for the maintainer

1. **Steering rules that name a VRF (P1).** Recommended: `vrf` selects them, so the call without it shows the default
   instance only. The alternative keeps one list and gives `None` a second meaning there.
2. **The limit of a queue above another queue (P6).** Recommended: the record names that queue, and the driver's
   docstring says that its limit is not shown. A field for it would serve one family.
3. **Firewall policies of another name (P5).** Recommended: accept with P4. It gives nothing on release 20.12.
4. **Writes into policy sets that other sites use (P8).** Recommended: send and state it, as for every shared object.
   The alternative is a stated deviation: refuse, and leave the port open.

## Verification

Signature, docstring and export tests for each member and record. Not obvious are: `[]` on one instance leaves the
other's rules, and one name taken from `list_vlans` works on rules, routes, syslog and `Bgp` (P1); a rule in no list has
its place in the table (P4); the manual's voice example is a recorded case that reads without a raise, and `set(get())`
sends nothing (P6); a rule of a later set is returned and removed (P8).