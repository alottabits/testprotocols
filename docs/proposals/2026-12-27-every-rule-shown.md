# Proposal: every rule the device holds is shown

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `every-rule-shown` — maintainer-originated: a test that reads a rule list sees every rule that acts on its traffic, whoever wrote it, before 0.14.0 |
| Round | 2 |
| Status | `accepted` |

## Summary

On some families a rule can decide a test's traffic while no function returns it. `GAPS.md` states these cases as
temporary (`packages/testprotocols/GAPS.md`, the entries of 2026-12-26 "rules without the driver's mark that no function
reports" and "objects that a read leaves out on some families"). This proposal closes the ones on rule lists.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | A `vrf` argument on the rule lists, `StaticRoutes.list_vrfs`, one meaning of `vrf` | extend |
| P2 | `PortForwardRule.lan_ip` may be `None`: the device itself | deprecate, changed at once |
| P3 | `SiteToSiteVpn.get_policy_routes`: every entry that sends a flow around the routing table | extend |
| P4 | `L3Firewall.get_rule_table`: one device rule table in its own order | extend |
| P5 | The same table over several firewall policies | extend |
| P6 | `ShapingRule.limit_group`: rules that share one limit; every packet mark with a queue is listed | defaulted field |
| P7 | `FirewallZones.list_interface_groups`: interface groups that are not zones | extend |
| P8 | Rules in every policy set of a stack | driver-only |
| P9 | `None` in a request: one rule for what it states | extend |

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that the needs of P1 to P8 are met before
0.14.0, and settled the points under "Decisions of the maintainer". The merge accepts the forms, names and texts.

**What it rests on.** `2026-12-25-filter-and-nat-rules.md` (`unreported_matches`, `AccessLists.get_rule_table`,
`VpnExclusion`), `2026-12-25-routing-processes.md` (`vrf` on `Bgp` and `Ospf`) and `2026-12-25-syslog-transport.md`, all
accepted. Names in quotes such as "Matched by key" are rules of `docs/archetypes/README.md`. An *instance* is what `vrf`
names; the *appliance families* are the five reviewed ones with `L3Firewall`, the *router families* the eight of the
managed router.

**Order.** This proposal merges before the other three of 2026-12-27, which use its rules on `vrf` and on `None`. A
`GAPS.md` bullet that it and another one close together stays until both have merged.

## Items

### P1 — capability protocols with a rule list: the `vrf` argument

- **Item.** `L3Firewall`, `L7Firewall`, `NatRules`, `TrafficShaping`, `SdwanPolicyManager`, `SiteToSiteVpn`;
  `StaticRoutes`, one new read; the text on `vrf` in `docs/archetypes/README.md` and in the members named below.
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
class StaticRoutes(Protocol):
    def list_vrfs(self) -> list[str | None]: ...
```

Docstring **added** to each of these members:
> *vrf* names the instance whose rules this call reads or replaces (``docs/archetypes/README.md``, "One meaning of
> ``vrf``"). The rules of other instances are not returned, and a write, the empty list included, leaves them as held. A
> rule the device holds once for several instances is returned for each of them, and a write through one changes it for
> all, which the driver's docstring states ("Shared-object scope"). For a list the device holds once for all instances,
> ``None`` is that list; any other value is refused per value, saying so.

Docstring of `list_vrfs`:
> Return every instance the device holds, by the names *vrf* takes in every member of this device: ``None`` first, the
> others sorted. ``[None]`` means that it holds no other. A name listed here can still be refused per value by a member
> whose list holds for every instance or that does not reach that one. Where the management interface shows only the
> instances in which something is held, the driver's docstring says so.

It stands on `StaticRoutes` because an instance is the part with its own routes, and because every archetype with one of
these lists composes that protocol: the managed router, the appliance and the SD-WAN router. So does the layer 3 switch.

**Added** to `docs/archetypes/README.md`, after "Read and write reach", as two rules:
> **One meaning of `vrf`.** `vrf` names the part of the device that has its own routes, whatever the family calls it: a
> routing instance, a segment, a service VPN. `None`, also when *vrf* is omitted and the member's docstring says nothing
> else, is the instance the driver works in by default, which its docstring names: the main table where the family has
> one. It has no other name here: a driver refuses the family's own name or number for it per value, pointing to `None`,
> and a read reports `None`. Only a record whose docstring says that `None` means "the entry names none" differs.
>
> The name is the device's own; where the family prints none, it is the instance's identifier. The empty string is
> malformed (`ValueError`). An instance the device does not hold raises `KeyError` before anything is sent. Where the
> interface does not list every instance, a name the driver cannot find is not called missing: it is sent and the device
> answers, or, where the write takes only an identifier the driver cannot find, it is refused per value. Where two
> instances have one name, a read that would report it and a call that names it raise the no-acknowledgement error.
>
> **Which lists cover every instance.** A list member without a *vrf* argument whose record has a `vrf` field covers
> every instance, in the read and in a whole-list write. One that takes *vrf* covers the instance named, and no other,
> unless its docstring says that an omitted *vrf* means all.

There, "Read and write reach" names three more exceptions to "every rule is visible in exactly one place", each without
a write: `L3Firewall.get_rule_table`, `SiteToSiteVpn.get_policy_routes` and `FirewallZones.list_interface_groups`.
"Driver-facing rules" counts and names the two rules, and that of P9.

**Replaced** in `Bgp` (with `get_device_router_id`), `Ospf`, `StaticRoutes`, `NetworkProbe`, `RouteEntry`,
`StaticRoute`, `ProbeConfig`, `OspfProcess` and `BgpProcess`: each sentence, short form or field comment that says
"``None`` is the main table", that "the main table has no name in this contract", or that its own name or number is
refused, becomes "``None`` is the instance the driver works in by default, which its docstring names; it has no other
name here (``docs/archetypes/README.md``, "One meaning of ``vrf``")". *One process for all instances* in `Bgp` keeps
"main table". In `StaticRoute`, "A family that numbers its instances reports instance 0 as ``None``" becomes:
> A family that numbers its instances reports instance 0 as ``None``, unless ``None`` is another instance there;
> instance 0 then reads ``"0"``, and is written so.

The text of `SyslogServer.vrf`, and of the README clause on a syslog destination "that no document establishes as a
routing instance", changes in `2026-12-27-servers-channels-bindings.md`, P4.

**Replaced** in `get_outbound_rules`, `L7Firewall.get_rules` and the three inbound reads of `NatRules`: the words on "a
rule of a network segment other than the one the driver's inventory names" go.

*One device list for all instances.* The read returns the rules of the instance asked for, in the list's order; the
write replaces those alone. A rule of another instance counts for the place of a new one like a rule of another function
("Matched by key"). `ContentFiltering`, `get_translations` and `get_class_counters` take no `vrf`; in an instance
`ContentFiltering` does not reach, a URL rule is returned by the firewall read, with its URL in `unreported_matches`.

*Driver work beside the lists.* The other `Bgp` members refuse "for now" the instances that `list_bgp_processes` names.
On two families the members now take those names; a third goes on refusing, since its write has no field for a
neighbour's instance. The routing table of one of the two holds the routes of every instance without saying which: each
route gets its `vrf` once the field is verified. *Changed at once*, `SdwanPolicyManager.get_uplink_selection` and
`set_uplink_selection` on one family. In 0.13.0 the read returned the preferences of another instance among those of the
default one, with nothing to tell them apart, and the write removed them: the result was silently wrong ("Change at
once"). Consumer check: no `testoperations` operation calls either.

- *Other forms.* A `vrf` field on every rule: a 0.13.0 caller's `set_outbound_rules([])` would clear the other
  instances. A listing on `L3Firewall`: routers do not compose it. A capability of its own: too much for one read.
- **Mechanism**: `extend`
  **Placement.** promote: the six protocols; the listing on `StaticRoutes`. **Affected.** 13 drivers take the argument,
  2 extend `Bgp`; the 20 drivers of `StaticRoutes` implement the listing.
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

- *VeloCloud*: no page gives a segment a routing table. **Unverified**; device check: one prefix in two segments.
- *Meraki MX*: `vrf` is the VRF's name, as on `Bgp`; the word `vrf.id=…` goes. The driver finds a name's id only where a
  held object prints both, and refuses another name.
- *Catalyst SD-WAN*: one inventory key names the service VPN that `None` stands for, for every capability; the companion
  proposals use the same key. With one service VPN it can be left out. With several and no key, every member that takes
  or reports a `vrf`, syslog included, raises a configuration error of the driver. It is none of the classes of "Which
  error": neither the call nor the device is at fault. Its message says that the inventory lacks the key, and lists the
  service VPNs. The driver's docstring states this error with its reason ("Stated deviations"). A traffic policy for
  several VPNs is the shared rule of the docstring; today the read raises over it.
- *`Bgp`*: VeloCloud (a process per segment) and Catalyst SD-WAN (a process per VPN) take the names; Meraki MX refuses.
  The routing table is Catalyst SD-WAN's, "Real-Time Monitoring: IP"; the field that holds a route's VPN is
  **unverified**, device check: routes in two VPNs. Until then the driver states that gap.
- *`list_vrfs`*: Meraki MX gives the instances its held objects name, as no read lists them.

### P2 — model `PortForwardRule`: a forward to the device itself

- **Item.** `PortForwardRule.lan_ip`; `NatRules.get_port_forwarding_rules` and `set_port_forwarding_rules`.
- **Need.** A router sends every DNS query from the LAN to its own resolver, whatever server the client asked. A test
  that queries an outside server gets the router's answer. The rule behind it is a destination translation without an
  inside host, and no read returns it. Checked: `lan_ip` is required; `get_translations` shows no rule.
- **Proposed design.** `lan_ip: str | None`, still required. Docstring **added** to `PortForwardRule`:
> *lan_ip* is the inside host the traffic is sent to. ``None`` means the device itself, on the port *local_ports*
> states, or the port the traffic came for where none is stated. It never means that the device gave no address. With
> ``None`` the rule takes the matching traffic whatever address it was sent to; a held rule that takes only traffic for
> the device's own addresses names that in *unreported_matches*. *uplink* is then the interface the traffic arrives on,
> a LAN interface too, by the device's own interface name, which can differ from the uplink name a forward has there
> (``testprotocols.wan_uplinks``); ``"any"``, ``None`` after the narrowing, is every interface. *lan_ip* is not part of
> the key: a held rule and a requested one that differ only in it are one rule, changed in place ("Matched by key"). A
> family that holds no such rule refuses ``None`` per value.

In `get_port_forwarding_rules` the paragraph on "a rule that sends traffic to the device itself" is **replaced** by: "A
rule that sends traffic to the device itself is reported with *lan_ip* ``None``, whoever wrote it." *Write.* A new rule
is written for every destination address. A condition without a field, such as a group of interfaces, is kept on a held
rule; once removed, such a rule cannot be written back. In `OneToManyNatRule.port_forwards`, `None` is a caller error
(`ValueError`): those forwards lead to inside hosts.

- *Other form.* A record and list of its own for local redirects would split one ordered device list over two writes.
- **Mechanism**: `deprecate`
  Changed at once under "The no-period exception" of `docs/architecture/precise-types-design.md`. Both conditions hold:
  the family gives no address for such a rule, and a twin field would leave the required `lan_ip` unfillable. It is the
  fourth instance recorded there. Consumer check: no `testoperations` operation reads `lan_ip`. **Placement.** promote:
  the record that holds port forwards. **Affected.** 13 drivers: 1 reports and writes the form, 12 refuse `None`.
- **Neutrality evidence.**
  - *MikroTik RouterOS holds it.* CLI Reference, `/ip/firewall/nat`: "redirect - replaces the destination port of an IP
    packet with one specified by to-ports parameter and destination address to the address of the virtual or physical
    incoming interface". `in-interface`: "Interface the packet has entered the router." The driver writes other forwards
    with `dst-address-type=local`; a redirect must not have it, or it catches nothing sent elsewhere. **Unverified**:
    without `to-ports` the port stays. Device check: redirect UDP 53 without it.
  - *The other twelve families refuse.* Their drivers' forward records all name an inside address; that no local form
    exists is **unverified** per family, and a page lifts the refusal.

### P3 — capability protocol `SiteToSiteVpn`: every policy route

- **Item.** `SiteToSiteVpn`, one new read and its record.
- **Need.** A test expects traffic to a branch to use the tunnel. A policy route on the LAN interface sends port 443
  straight out of the WAN. `get_vpn_exclusions` returns `[]`, since that policy is not the one the driver keeps its
  exclusions in. Checked: `AccessLists.get_rule_table` tells what passes, not where it goes.
- **Proposed design.**
```python
class RuleInterfaceKind(StrEnum):
    INTERFACE = "interface"
    INTERFACE_LIST = "interface_list"
    ZONE = "zone"
    UNSTATED = "unstated"
@dataclass(frozen=True)
class RuleInterface:
    name: str
    kind: RuleInterfaceKind
class PolicyRouteAction(StrEnum):
    NEXT_HOP = "next_hop"
    INTERFACE = "interface"  # a tunnel interface included
    TUNNEL = "tunnel"        # a tunnel or label-switched path that is no interface
    TABLE = "table"          # looked up in another routing table or instance
    DROP = "drop"
    EXEMPT = "exempt"        # not policy routed: the ordinary routing decides
    UNKNOWN = "unknown"      # the driver does not recognise the action
class PolicyRouteTraffic(StrEnum):
    RECEIVED = "received"    # traffic that arrives on an interface
    OWN = "own"              # traffic the device itself sends
    UNSTATED = "unstated"    # the family does not say which
@dataclass(frozen=True, kw_only=True)
class PolicyRoute:
    match: FlowMatch | None
    action: PolicyRouteAction
    target: tuple[str, ...]
    traffic: PolicyRouteTraffic
    interfaces: tuple[RuleInterface, ...]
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
> decides first. An entry held off is returned. A list that also filters traffic is returned whole where one of its
> entries diverts a flow. A policy bound to nothing is not returned; the driver's docstring says so.
>
> The member has no write, and it is optional. A family refuses it (``NotSupportedError``) where it can hold no such
> entry, or where the driver cannot read them yet; the message says which, and ``GAPS.md`` names the latter.

Docstring of `RuleInterfaceKind`:
> What kind of object a ``RuleInterface`` names.
>
> ``ZONE`` is a zone object of the device. A family that holds its zones as interface lists reads ``INTERFACE_LIST`` for
> them. ``UNSTATED`` is the cannot-tell member: the rule gives the name only, and what else the device holds does not
> settle which kind of object it is.

Docstring of `RuleInterface`:
> What a rule names where it names interfaces: one object of the device, by *name*, in the device's own words, and
> *kind*. On some families an interface and an interface list can have the same name, so the name alone does not say
> which one the rule means.

A field that holds several is sorted by name and then by the kind's value. `AccessLists.get_rule_table` gives the same record in
`TableRule.ingress` and `egress`: `2026-12-25-filter-and-nat-rules.md`, "Design delta (2026-12-27, first review of PR
#145)". There is one definition, in `testprotocols.models.switch`, on `main` since PR #145; its docstring
also says how a driver decides the kind of a rule that gives a name only.

Docstring of `PolicyRoute`:
> *match* is what the entry matches; ``None`` where it has conditions and no ``FlowMatch`` field states any.
> *unreported_matches* names each condition no field states, also one on the routing table (an action taken only where
> no route is found). *action* is the kind of what the entry does with the flow, *target* the rest in the device's own
> words: the address, the interface, the table; ``()`` where the action names none. Where an entry holds several
> actions, *action* is the first the device tries and *target* names what they lead to in that order, one element
> each. An entry that matches and has no forwarding action is ``EXEMPT``. With ``UNKNOWN``, *target* holds the device's
> words for the action, as one element.
>
> *traffic* says whose traffic the entry acts on. *interfaces* are those the traffic arrives on, sorted by name and then
> by the kind's value; ``()`` means every interface. With ``OWN`` it is always ``()``, and says nothing.

In `get_vpn_exclusions` "is reported by no function, for now" becomes "is reported by ``get_policy_routes``".

- *Other forms.* A `managed` flag on `VpnExclusion`: `set_vpn_exclusions([])` would then remove policy that is no
  exclusion. `interfaces=None` for the device's own traffic: a printed record would not say what it means.
- **Mechanism**: `extend`
  **Placement.** promote: `SiteToSiteVpn`, beside the list whose gap it closes. **Affected.** 13 drivers: 8 implement, 2
  refuse as "not read yet", 3 hold none.
- **Neutrality evidence.**

| Family | Where the entries are | Order |
| --- | --- | --- |
| Cisco IOS XE | `ip policy route-map` per interface, `ip local policy route-map` for its own packets [1] | route-map sequence |
| H3C Comware 7 | interface PBR and local PBR [2] | "A smaller node number has a higher priority" |
| Huawei VRP | a traffic policy with `redirect ip-nexthop`; `ip local policy-based-route` [3] | classifier precedence |
| Fortinet FortiOS, FortiGate | `config router policy`, with `status`; `deny`: "Do not search policy route table." [4] | table order |
| Ekinops OneOS6 | `policy-route-map` per interface, `in` or `out`, and `ip local policy-route-map` [6] | "in configuration order" |
| Nokia SR OS | entries of an IP filter with a forward action: next hop, router instance, LSP, policy [7] | "ascending rule entry order" |
| MikroTik RouterOS | IPsec policies with `action=none`; marks set by `mark-routing`; the routing rules [5] | see below |

[1] IP Routing: Protocol-Independent Command Reference. [2] Policy-Based Routing Configuration Guide, "PBR types". [3]
Command Reference V300R019. [4] CLI Reference. [5] RouterOS Manual, "Routing Decision", and the IPsec and mangle pages.
[6] OneOS6 Data Book 6.18, "PBR - Policy Based Routing". [7] Router Configuration Guide 24.10, "Filter policies".

- *The kinds.* `TABLE`: VRP `redirect vpn-instance`, Comware `apply access-vpn`, OneOS6 `set vrf`, RouterOS `lookup`.
  `TUNNEL`: SR OS `lsp`, Comware `apply srv6-policy`. `DROP`: RouterOS `drop`, OneOS6 `set interface null 0`. `EXEMPT`:
  FortiOS `deny`, a Comware node in deny mode ("performs a routing table lookup"), an SR OS `accept`.
- *Whose traffic.* IOS XE, Comware, VRP and OneOS6 document a local form: `OWN`. For FortiOS and for the rules of
  RouterOS no saved page says whether the device's own traffic is included: `UNSTATED`, **unverified**; device check:
  one entry without an interface, and a ping. No reviewed family documents an entry that acts on both, so there is no
  member for it; one can be added if the check shows it.
- *OneOS6*: a map bound `out` acts after routing; its interface is the word `out …` in *unreported_matches*.
- *RouterOS*: the page gives the routing order, `mangle`, `vrf-lookup`, `vrf-unreach`, `local`, `user`, `main`, as the
  default of a setting. An IPsec policy is a separate step. The argument list of `/routing/rule` is on no saved page:
  **unverified**, device check: print one of each form.
- *Not read yet*, for want of a saved page with the form. *Juniper Junos*: a firewall filter another hand bound to an
  interface, whose terms can send a flow to a routing instance. *Cisco Catalyst SD-WAN*: a traffic policy of another
  name; the Manager API 20.12 has its path, without the schema of its actions.
- *Cisco Meraki MX, VeloCloud and Prisma SD-WAN refuse*: their drivers know only exclusions and steering rules.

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
    ingress: tuple[RuleInterface, ...]
    egress: tuple[RuleInterface, ...]
    enabled: bool
    is_default: bool
    unreported_matches: tuple[str, ...]
class L3Firewall(Protocol):
    def get_rule_table(self, *, vrf: str | None = None) -> list[PolicyTableRule]: ...
```
> Return every firewall rule of the instance *vrf* in the order in which the device evaluates them; the first that is on
> and matches decides. This member is for a family that holds the rules of several lists of this contract in one table.
> No rule is left out: not one that is off, not a default rule, and not one that no other function reports. A match
> condition no field states is named in *unreported_matches*. The read raises the no-acknowledgement error, naming the
> rules, only where a reported field would be false, or where two rules differ only in something unreported ("Read and
> write reach"). A family that holds each list apart refuses the member (``NotSupportedError``). The member has no
> write. ``AccessLists.get_rule_table`` is the member for a list bound to an interface.

Docstring of `PolicyTableRule`:
> *lists* names every list whose read returns the rule, one or several; ``()`` means that none does. *rule* is equal to
> the one that read returns; where *lists* is empty it is an ``L7Rule`` if the rule matches an application, else an
> ``L3Rule``. *ingress* and *egress* hold the interfaces, interface lists or zones the rule names on each side, each
> with its kind (``RuleInterface``, as in ``TableRule``), sorted by name and then by the kind's value; ``()`` means that it names
> none: every one. *enabled* is the rule's own state; where *rule* has that field, the two agree. *unreported_matches*
> names the conditions that neither *rule* nor another field here states, for a record without such a field
> (``UrlPattern``); it is ``()`` where *rule* names them itself.
>
> *is_default* marks what the device holds as the answer for traffic no other rule matched: a rule of a default set, or
> a policy's default action. It stands behind every rule it is the answer for: behind the whole table, behind the other
> policy sets of a stack (the rules of the default set in their own order), or behind the rules of its own pair of
> zones. What the device does without any setting is stated in the driver's docstring.

In `get_outbound_rules` and `L7Firewall.get_rules` "no read shows their place among the rules of …" is **replaced** by
"``get_rule_table`` shows their place among …"; a rule "between two zones that none of the three rule lists covers" is
now "returned by ``get_rule_table`` only". **Added** to `AccessLists.get_rule_table`: "``L3Firewall.get_rule_table`` is
the member for an appliance, whose table holds the rules of several rule lists."

- *Other form.* A read of the leftover rules only: it does not answer which rule decides.
- **Mechanism**: `extend`
  **Placement.** promote: `L3Firewall`, which owns three of the five lists. **Affected.** 3 drivers implement, 2 refuse.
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

- **Item.** `PolicyTableRule`, one field; `L3Firewall.get_rule_table`. Accepted by the maintainer on 2026-12-27.
- **Need.** A controller lets an operator make a firewall policy under any name and attach it to a pair of zones. The
  driver reads the policies under its own names. A policy `block-guests` stops the test's traffic, and every read says
  there is no such rule. No member lists policies.
- **Proposed design.** `policy: str | None` on `PolicyTableRule`: "*policy* is the device's name of the policy or policy
  set that holds the rule; ``None`` where the family has neither." **Added** to `get_rule_table`:
> On a family that attaches firewall policies to pairs of zones, the table holds the rules of every attached policy,
> pair by pair, a pair's default action last; between two pairs the order means nothing. A rule of a policy attached to
> two pairs is returned once for each. Where two policies are attached to one pair and their order is not established,
> the read raises the no-acknowledgement error naming both. A rule of a named list whose policy is attached to no pair
> is in that list and not in the table: it decides no traffic.

The rule lists keep to the policies the driver names; the docstrings point to ``get_rule_table`` for the others.

- *Other form.* Lists that follow the zone pair: `set_outbound_rules([])` would then empty an operator's policy.
- **Mechanism**: `extend`
  A field of the new record of P4, not a change of a released one. **Placement.** promote: the record of P4.
  **Affected.** 1 driver, **from controller release 20.15 only. On release 20.12, for which that driver is built, it
  goes on refusing**: no document read shows the policy's content there.
- **Neutrality evidence.**
  - *Cisco Catalyst SD-WAN.* Terraform provider "terraform-provider-sdwan", resources `sdwan_embedded_security_policy`
    (its `assembly` attaches each NGFW policy to zone pairs, `srcZone` and `dstZone`) and
    `sdwan_embedded_security_ngfw_policy` (`sequences`, `disableSequence`, `defaultActionType`); minimum Manager
    20.15.0. The Manager API 20.12 has the policy's path, without its schema. The schema of a 20.15 Manager would be a
    stronger source than the vendor's provider; it is still to be found.
  - **Unverified**, each with its device check: the order of two policies on one pair, or whether that is accepted
    (attach two with opposite actions, send one flow); the form on 20.12 (read a policy there); what a pair without a
    policy does (send a flow). The table gives a zone's name, not its members.

### P6 — model `ShapingRule`: rules that share one limit

- **Item.** `ShapingRule`; `TrafficShaping.get_shaping_rules` and `set_shaping_rules`.
- **Need.** Two rules each show a limit of 10 Mbit/s, for backups and for updates. A test runs both and expects 20. The
  device gives 10: both use one queue. On one family, marks and queues of another hand are not reported at all. Checked:
  `limit_scope` says how the traffic of one rule shares its limit, not how rules do.
- **Proposed design.** `limit_group: str | None = field(default=None, kw_only=True)`. Docstring **added**:
> *limit_group* names the limit this rule shares with other rules of this list, by the device's own name of the object
> that holds it (a queue, a shaper). The rules of one group have the limit together. ``None``: the rule shares its limit
> with no other rule of this list, or has none. The rules of a group state the same *bandwidth_limit_kbps*,
> *limit_scope* and priority. A request in which they differ, in which one rule alone names a group, or in which a rule
> names a group and no limit is a caller error (``ValueError``). It is not part of the key. Each driver makes these
> checks, not the record. A family whose rules cannot share a limit refuses a group per value.

In `get_shaping_rules`, "a rule without the driver's mark" goes from the text on `GAPS.md`. **Added**:
> A family that limits by packet marks and queues returns one rule for each marking rule and each queue that takes its
> mark, whoever wrote them. A condition without a field is named in ``unreported_matches``: a connection mark, the place
> where the packet is marked, the interface a queue is bound to. A rule is on where its mark and its queue are.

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

Not in this list: (1) a queue for packets without a mark, which classifies nothing; `get_uplink_limits` raises over one
that limits an uplink; (2) a queue that selects by address and holds one limit per direction; it gets a GAPS line of its
own; (3) another hand's mark that no queue takes, which has no effect. (4) A limit that is no whole number of kbit/s
makes the read raise, naming the queue. *Write.* A held rule stays with its words. A changed limit changes the queue,
and so every rule of its group. A removed rule goes with its marking rule; the queue goes with its last rule; a
connection mark and a queue above stay. Giving a rule of a group `None` gives it a limit of its own.

- *Other form.* A read-only list of marks and queues: no help where two rules share a shaper.
- **Mechanism**: `defaulted field`
  The wider list is driver work under "Read and write reach". **Placement.** promote: the record that holds the limit.
  **Affected.** 13 drivers compile unchanged; 3 fill the field, 10 refuse a group.
- **Neutrality evidence.**
  - *Fortinet FortiOS and FortiGate.* CLI Reference, `config firewall shaper traffic-shaper`, `per-policy`, off by
    default: "All referring policies share one traffic shaper." Both reads give each policy the limit as if it were its
    own. A firewall policy outside this list can name the shaper too: a `lossy:` line.
  - *MikroTik RouterOS.* CLI Reference, `/queue/tree` (`packet-mark` takes several marks); RouterOS Manual, "Queue
    tree": "With another queue as the parent, the queue is a child of that queue"; "Queue trees have no order: each
    packet goes to the queue with its packet mark." The table above covers that page's voice example, except its queue
    for `no-mark` (case 1). Case 2 is `/queue/simple`. **Unverified**: which of two queues takes a packet whose mark
    both list. Device check: one mark, two queues on `global`, read the counters.
  - *The other ten families refuse a group.* Their drivers write a limit in the rule's own class or policer. That two
    rules cannot share one is **unverified**; device check: let two rules name one.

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
> how to see them. Where a group holds a member that is held off, the read raises the no-acknowledgement error, naming
> the group and the member ("Own state"). The member has no write: ``add_zone`` of a held name is sent, and the device
> answers. A family whose only such groups are its zones refuses the member (``NotSupportedError``).

In `list_zones` "an interface list or a zone without the driver's mark is reported by no function, for now" is
**replaced** by "an interface group that is no zone is reported by ``list_interface_groups``"; in `list_forwarding` "is
left out, for now" becomes "is left out", with its pointer to `get_rule_table`.

- *Other form.* A `Zone` with `managed=False`: the driver would invent its default actions.
- **Mechanism**: `extend`
  One operating system holds the concern. Without the member an empty `list_zones` has two meanings. **Placement.**
  promote: `FirewallZones`, where the names meet. **Affected.** 13 drivers: 2 implement, 11 refuse. The router driver
  creates the list before it touches a rule, so that a rejected name changes nothing.
- **Neutrality evidence.**
  - *MikroTik RouterOS, as router and as home gateway.* CLI Reference, `/interface/list`: built-in lists `all`, `none`,
    `dynamic`, `static`, and `include` and `exclude`; `/interface/list/member`: "Dynamically added interfaces from
    include and exclude statements do not appear in this sub-menu"; `disabled`: "Member entry is disabled." No other
    reviewed family documents that switch, so it has no field. The home-gateway driver treats every list as a zone.
    **Unverified**: that a second list of one name is rejected. Device check: add it.
  - *The other eleven refuse*: where the family has zones, each is an object of its own that `list_zones` returns.

### P8 — rules in every policy set of a stack

- **Item.** On one family: the three inbound lists and the outbound list of `NatRules`, and the lists of `L3Firewall`,
  `L7Firewall`, `TrafficShaping`, `SdwanPolicyManager` and `SiteToSiteVpn`. No contract change.
- **Need.** A site uses two NAT policy sets. The second forwards port 8443 to a camera. `get_port_forwarding_rules`
  returns the first set only, so a test that checks "no forward is open" passes while the port is open. A security, path
  or QoS rule in a set the inventory does not name is hidden too, which `GAPS.md` does not list. The released text asks
  for every rule.
- **Proposed design.** Driver behaviour, stated in its docstrings:
  - a read returns the rules of every set of the stack, set by set in the stack's order;
  - a write changes or removes a held rule in the set that holds it. A new rule goes into the set the docstring names,
    the first of the stack for NAT and the inventory's for the others; behind a later set's rule, into that set;
  - a set serves every site whose stack holds it, so a write there acts on those sites too. That is stated and sent
    ("Shared-object scope"). Only an order the sets cannot hold is refused per value;
  - the outbound NAT write, which refuses a later set today, follows the same rule.
- *Other form.* Write the first set only and refuse the rest: none of the "Refusal grounds" fits.
- **Mechanism**: `driver-only`
  **Placement.** None. **Affected.** 1 driver.
- **Neutrality evidence.**
  - *Palo Alto Prisma SD-WAN.* Published API: each stack holds up to four `policyset_ids`; a rule's update and delete
    name its set in the path. The order is documented for security (P4) and for path and QoS (Administrator's Guide,
    "Advanced Path and QoS Stacks": "ordered from left to right, with the left-most policy set designated as the highest
    priority"). **Unverified** for NAT; device check: two sets that forward one port to two hosts. Until then the
    driver's docstring says that the NAT sets are given in the stack's order, with no documented evaluation order.

### P9 — `None` in a request

- **Item.** `docs/archetypes/README.md`, one rule; `docs/proposals/README.md`, question 12, "Omission", one sentence.
- **Need.** A test builds a BGP configuration from the fields 0.13.0 knows and writes it. A later release has added a
  field, which the test does not fill. Does the write remove what that field stands for? Today each docstring answers
  for itself, and "Omission" forbids "leave as is" for a missing entry without saying what a field with `None` is. The
  companion proposals add such fields and need one answer. Checked: "Read and write reach" speaks of settings the record
  has no field for; "Undo" of a whole object that reads `None`.
- **Proposed design.** **Added** to `docs/archetypes/README.md`, after "Which lists cover every instance":
> **`None` in a request.** It states what the field's docstring says `None` is. For a setting that can be absent that is
> "none held", and a held value is removed. Where the docstring says that `None` makes no statement, the held value
> stays, and a read does not give `None` there while the device holds a value the field can state. Such a field has
> another value for "none held", the empty tuple for a list, unless a write cannot change it at all.

*What it binds.* Every field of a record that a write takes and whose type admits `None`, in the members added or
changed from the release that adds the rule; in a released member a miss is a note. The fields that say "no statement"
are, so far, `BgpConfig.advertisement_rules`, `BgpConfig.neighbor_ranges` and `OspfConfig.unplaced_interfaces`
(`2026-12-27-lan-and-routing-records.md`) and `ProbeConfig.echo_count` (`2026-12-27-probes-and-routes-shown.md`). "None
held" is `()` for `neighbor_ranges` and `EchoCount.UNSTATED` for `echo_count`; no write changes the other two.

*What it replaces.* No rule of `docs/archetypes/README.md`. In question 12, "Omission", "A write that takes a complete
list or record never gives a missing entry a meaning of its own: not "leave as is", not "turn off"." gets the sentence:
"A field whose docstring says that `None` makes no statement is no missing entry (`docs/archetypes/README.md`, "`None`
in a request")." A docstring that names the rule says only which of the two its `None` is.

- *Other form.* A keep member, as `WanKeep.AS_HELD`: a 0.13.0 caller would still remove it.
- **Mechanism**: `extend`
  No contract change: a driver-facing rule, for which the ladder has no rung. **Placement.** promote: the document of
  the driver-facing rules. **Affected.** The drivers of those fields.
- **Neutrality evidence.** Not a matter of a family: the rule is on the contract's own records.

## Consumer action

Every 0.13.0 call still runs. A driver author adds the new members or a stub: `return [None]` for `list_vrfs` where the
device holds no other instance, else `raise NotSupportedError(...)`.

| Call | What is different |
| --- | --- |
| reading `PortForwardRule.lan_ip` | a type checker reports it; handle `None` |
| `set_port_forwarding_rules` without a redirect that is held | removes it (one family); with a condition no field states it cannot be written back |
| `set_shaping_rules` without another hand's marks | removes them and their queues (one family) |
| `set_shaping_rules` built without `limit_group` | gives each rule a limit of its own where two shared a shaper (two families); start from the read to keep it |
| a member that takes or reports a `vrf`, on a device with several service VPNs (one family) | needs the inventory key, else it raises; new for syslog |
| `get_uplink_selection()`, `set_uplink_selection(...)` | the default instance only (one family); pass `vrf` for another |
| any rule list on the family of P8 | returns, and removes, rules of every policy set, shared ones included |

`GAPS.md`: in "rules without the driver's mark", the lines of `NatRules`, `TrafficShaping` and `FirewallZones` close.
The line of `SiteToSiteVpn` stays for the two families that P3 marks "not read yet", and says what is not read: on one
router family the terms of a firewall filter of another hand that send a flow to a routing instance, on one appliance
family a traffic policy of another name. The line on policy containers of another name stays for shaping, steering and
exclusions, and for the firewall below release 20.15 (P5). In "objects that a read leaves out", the bullet on another
segment closes when this proposal and `2026-12-27-lan-and-routing-records.md`, P2 (its `ApplianceVlans` part), have both
merged; the bullet on a rule between two zones closes here. The entry on an order across two lists notes that a read
shows it. The entry on `Vrf` of 2026-06-14 gets an update: the new meaning, the listing, and the members that now take
or report an instance; it stays open for `RoutedInterfaces`. New: the queue without a mark (P6), and, until its field is
verified, the routing table that does not tell the instance (P1).

## Decisions of the maintainer, 2026-12-27

1. **One meaning of `vrf` (P1).** The part of the device with its own routes, segment and service VPN included. This
   replaces the condition accepted for syslog in `2026-12-25-syslog-transport.md`.
2. **`None` on the family with service VPNs (P1).** The inventory's service VPN, for syslog too; transport is `"0"`.
3. **Steering rules that name a VRF (P1).** `vrf` selects them; the call without it shows the default instance only.
4. **A queue above another queue (P6).** The record names it; the driver's docstring states that its limit is not shown.
5. **Firewall policies of another name (P5).** Included, together with P4. It works from controller release 20.15 only.
6. **Writes into policy sets that other sites use (P8).** They are sent, and their reach is stated.

## Verification

Signature, docstring and export tests for each member and record. Not obvious are: `[]` on one instance leaves the
other's rules, and one name taken from `list_vlans` works on rules, routes, syslog and `Bgp` (P1); a rule in no list has
its place in the table (P4); the manual's voice example is a recorded case that reads without a raise, and `set(get())`
sends nothing (P6); a rule of a later set is returned and removed (P8).

Before the `feat:` PR merges, every reference driver named under "Affected" implements its member or refuses it as
stated there, and each of the 13 takes the `vrf` argument. They have the plugin driver shape: they check the immediate
response, raise on a rejection, require a published positive acknowledgement, and read nothing back after a write
(`docs/archetypes/README.md`, "The reference corpus").

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 | The first way: one member, `StaticRoutes.list_vrfs`, which every archetype with such a list composes | P1 |
| C2 | An item of its own, with its need, what it binds and the sentence it changes | P9 |
| C3 | The old result was silently wrong; no `testoperations` operation calls the two members | P1 |
| C4 | The interface the traffic arrives on; the one family that has the form documents it | P2 |
| C5, C6 | `PolicyRouteAction`, with `UNKNOWN`, and *target*; `PolicyRouteTraffic` for the device's own traffic | P3 |
| C7 | Two more router families are read, since saved pages give the form; one of them was wrongly said to hold no such entry. One router and one appliance family keep a `GAPS.md` line | P3; Consumer action |
| C8, C9 | "Read and write reach", with `PolicyTableRule.unreported_matches`; a default stands behind the rules it is the answer for | P4 |
| C10, C11 | The read raises, naming the group and the member: no second family documents the switch. C11 is taken | P7; Verification |
| N1 to N11 | Taken. N4: a configuration error of the driver, from the inventory. N7: the names carry their kind (`RuleInterface`), in P3 too | P1 to P8 |

## Status refresh after round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P3, P4) | The first way: `RuleInterface` and `RuleInterfaceKind` are defined here, with their docstrings and the sort order, and the Design delta that gives `TableRule` the same record is named | P3; "What it rests on" |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | The driver's docstring states the error with its reason | P1 Neutrality evidence |
| N2 (P2) | `None` after the narrowing; the device's interface name can differ from the uplink name | P2 |
| N3 (P9) | Such a field has another value for "none held". The fields are tuples, so it is `()`; `echo_count` has `EchoCount.UNSTATED` | P9 |
| N4 (P9) | Said under the line, which has to name a rung | P9 *Mechanism* |
| N5 (P3) | `BOTH` is dropped: no reviewed family shows it | P3 |
| N6 (P3) | *target* is `tuple[str, ...]`, `()` where the action names none | P3 |

## Outcome

Decided by the maintainer on 2026-12-28, after the last review, which approved every item without a condition.
Each row names what binds the `feat:` PR. The document was merged on that day without this section; the `feat:` PR adds it.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P2 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P3 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P4 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P5 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P6 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P7 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P8 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |
| P9 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge (Verification) |

Its notes N1 and N2 are folded in (P3, P4). N3: the sentence of P9 on `EchoCount.UNSTATED` says what the proposal on
probes and routes says: a probe that holds no number of its own.

## Design delta (2026-12-27)

What building the contract and the reference drivers changed or added to the items above. Where a line differs from an
item, the line is the later reading.

- **`ValueError` cases.** No record of the package checks itself (`docs/architecture/precise-types-design.md`, C1).
  Each `ValueError` is a rule in a docstring, and the driver raises it before anything is sent.
- **P1, `L3Firewall.get_outbound_rules`, `set_outbound_rules`, `L7Firewall.get_rules`, `set_rules`.** The design text
  on a URL rule stands in the docstrings: in an instance `ContentFiltering` does not reach, a marked rule is a
  firewall rule too and is reported with its URL in `unreported_matches`; the writes leave the marked rules alone in
  the instance `ContentFiltering` reaches.
- **P1, `Bgp.get_device_router_id`.** "The setting of the main table is the device-wide one" is now "For ``None`` the
  setting is the device-wide one, where the family has one", and the sentence after it names what is refused: a name.
- **P3, `SiteToSiteVpn.get_policy_routes`.** Added: the entries of every routing instance are returned; an instance
  the entry itself names is a condition and stands in `PolicyRoute.unreported_matches`; an entry bound to an interface
  acts in that interface's instance.
- **P4, `L3Firewall.get_outbound_rules`.** Added to the sentence on a rule between two zones: where the family refuses
  `get_rule_table`, no function reports it.
- **P3, P4, P7, where the records stand.** `PolicyRoute`, `PolicyTableRule`, `InterfaceGroup` and their enums are in
  `testprotocols.models.firewall`; they use `RuleInterface` of `testprotocols.models.switch`.
- **P6, `ShapingRule.limit_group`.** It stands before `unreported_matches`, which stays the last field. Both are
  keyword-only.
- **P2, P6, docstrings of the writes.** `NatRules.set_port_forwarding_rules` and `TrafficShaping.set_shaping_rules`
  carry the sentences on writes that the items give as design text.
- **P3, P4, the reads that point to the new ones.** `SiteToSiteVpn.get_vpn_exclusions` points to `get_policy_routes`,
  and `L3Firewall.get_outbound_rules` and `L7Firewall.get_rules` to `get_rule_table`. Each keeps the `GAPS.md`
  condition for the families that refuse the new member.
- **P6, `ShapingRule.limit_group`, the priority.** The rules of a group state the same limit and the same scope. "And
  priority" goes, from the rule and from the `ValueError`: on a family whose rules take their priority from another
  object than the shared limit, two rules of one group can hold different priorities, and the read had to raise. Where
  one object holds both, different priorities in one group are refused per value.
  *Accepted by the maintainer on 2026-12-28.*
- **P3, `SiteToSiteVpn.get_policy_routes`, who refuses it.** "Where it can hold no such entry" now ends with "beside
  those `get_vpn_exclusions` and `SdwanPolicyManager.get_uplink_selection` return". The 3 families that refuse it hold
  such entries, and each has a member of its own.
- **P7, `FirewallZones.list_interface_groups`, the count.** 3 of the 13 drivers implement it, not 2, and 10 refuse it:
  one more router family has a kind of group beside its zones that a policy can name. So 2 of the 8 router families.
- **P7, `FirewallZones.list_interface_groups`, who refuses it.** "A family whose only such groups are its zones" is
  now "a family that holds no such group beside its zones", so that a family without any named group is covered too.

## Review response (testprotocols review team, 2026-12-27)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound meaning of `vrf`. But the listing can't be reached on two archetypes that compose the lists (C1), a general rule on `None` in a request comes in without a need (C2), and a released steering read narrows without a stated ground (C3) |
| P2 | accept with conditions | yes | Sound use of the no-period exception. What *uplink* means on a rule with `lan_ip` `None` is not stated (C4) |
| P3 | accept with conditions | yes | Right home and need. But *action* is a free `str` over a closed set of kinds, so a diversion and an exemption read alike (C5). `()` in *interfaces* has two meanings (C6). The GAPS line closes while three families still refuse (C7) |
| P4 | accept with conditions | yes | Sound read of the device's own order. Its raise clause conflicts with "Read and write reach", and a URL rule has nowhere to put an extra condition (C8). "It stands last" is false for tables with several defaults (C9) |
| P5 | accept with conditions | yes | Sound and accepted by the maintainer. Shares C9 |
| P6 | accept | yes | Defaulted field restating the released meaning; two families document a shared limit; notes only |
| P7 | accept with conditions | yes | Accepted under question 12's one-family exception. Leaving out a member that is held off breaks "Own state" (C10) |
| P8 | accept | yes | Driver-only: it brings one driver under released text; notes only |

### 0. Neutrality

No organisation, customer, site, host, person or ticket identifiers. `192.0.2.0/24` is a documentation prefix. Vendor names stand in the Neutrality evidence blocks. The few device words in the body (`connection-mark=voice`, `chain=postrouting`, `parent=ether1` in P6; the controller release number in P5 and in the decisions) are product syntax or versions, not vendor or organisation names. The diff adds one file under `docs/proposals/` and nothing else, as `KIND=proposal` requires. **Passes.**

### 1. Recorded decisions

- **P1** changes "`None` is the main table, which has no name in this contract" in `Bgp`, `Ospf`, `StaticRoutes`, `NetworkProbe`, `RouteEntry`, `StaticRoute`, `ProbeConfig`, `OspfProcess` and `BgpProcess`. The change is explicit (`:99-107`) and builds on routing-processes open point 7: a driver bound to one instance keeps `vrf=None`, as its docstring states (`public-main/docs/proposals/2026-12-25-routing-processes.md:1012-1014`). It also replaces a condition accepted for syslog, and says so (Decision 1). Every one of these texts is still under `[Unreleased]` in `CHANGELOG.md` (the `vrf` parameters, `StaticRoute.vrf`, the `RouteEntry.vrf` text and the managed-router archetype itself), so they are edited in place before 0.14.0. The 2026-06-14 `Vrf` GAPS entry ("default → global table") gets an update (`:506-507`). Nothing is reopened silently.
- **P2, P3, P6, P7** close lines of the GAPS entry "rules without the driver's mark that no function reports", each marked "No proposal covers it". **P4** closes the zone-pair bullet of "objects that a read leaves out", and gives the entry "an order across two rule lists" a read. Neither entry recorded a decision against these designs. The design note of the order entry, "the read must report the same order", is what P4 does on the read side.
- **P8** follows the released text ("every rule") and the maintainer's decision of 2026-12-27 on writes to shared policy sets, under "Shared-object scope".
- The six "Decisions of the maintainer" are recorded only in this document (`:510-521`). The merge confirms them.

### 2. Vendor and tool neutrality

Each item uses a recorded list: the five appliance families of `docs/architecture/sdwan-appliance-protocol-design.md` and the eight of `docs/architecture/managed-router-protocol-design.md`. P7 adds the CPE-gateway list through RouterOS as a home gateway. No improvised list.

- **P1**: VeloCloud and Catalyst SD-WAN hold rules per instance, and Meraki MX holds steering per VRF. Prisma SD-WAN and FortiGate hold none in their rule schemas. Static NAT on IOS XE, Comware and VRP can name an instance; the routers refuse for now. The design holds.
- **P2**: RouterOS holds the form (CLI Reference, `redirect`); twelve refuse, a refusal a page can lift. The design holds.
- **P3**: five router families and FortiGate. The design holds against the list, but see C5: FortiOS `deny` ("Do not search policy route table", as the item quotes it) is an exemption, not a diversion.
- **P4, P5**: Prisma SD-WAN, VeloCloud, FortiGate (one table) and Catalyst SD-WAN (policies per zone pair, from 20.15). Meraki MX refuses with a list per endpoint, which is right for a family that holds each list apart.
- **P6**: FortiOS (`per-policy` off: one shaper for every policy that names it) and RouterOS (queue tree).
- **P7**: RouterOS only. Accepted under question 12, see question 7.
- **P8**: Prisma SD-WAN only, driver-only.

I checked the factual crux that P3's condition depends on. The item quotes the FortiOS CLI Reference for `deny`: "Do not search policy route table." I could not load the FortiOS policy-route page with WebFetch (only the navigation index loaded), so the condition rests on the item's own citation.

### 3. Placement ladder walked

- **P1, rung 5 `extend`.** A `vrf` field on every rule would let a 0.13.0 caller's `set_outbound_rules([])` clear the other instances (`:125`). So the argument has to be on the call, as on `Bgp` and `Ospf`. **Met** for the argument. The listing `L3Firewall.list_rule_instances` is not reachable from every archetype that composes a list taking `vrf`. `ManagedRouterDevice` composes `NatRules`, `TrafficShaping` and `SiteToSiteVpn`, and `SdwanRouterDevice` composes `SdwanPolicyManager`; neither composes `L3Firewall` (`public-main/packages/testprotocols/src/testprotocols/devices/router.py:76-82`, `devices/sdwan.py:47-55`). See C1.
- **P1, released result.** Decision 3 makes `get_uplink_selection()` and `set_uplink_selection(...)` without `vrf` cover the default instance only, on Meraki MX (`:499`, `:517`). A released member's result narrows, and its write no longer removes VRF-bound preferences. The item gives no "Change at once" ground and no consumer check. I found no caller in `testoperations` (no reference to `get_uplink_selection` under `packages/testoperations/src`). See C3.
- **P2, rung 5 `deprecate`, changed at once** under "The no-period exception". Both conditions hold. The family gives no inside address for a redirect, and a twin field would leave the required `lan_ip` unfillable. The fourth instance is recorded in `precise-types-design.md`, as the exception asks. The item does not state the result of the consumer check. I found no `testoperations` reader of `lan_ip` (N5).
- **P3, P4, P7, rung 5 `extend`** (a new read on an existing capability). Rungs 1 to 3 fail for stated reasons: no read returns these entries, and a `managed` flag or a `Zone` with invented actions would be false (`:234`, `:308`, `:447`). Each sits beside the list whose gap it closes. **Met.**
- **P5** is named `extend`, but it is a field on P4's record, which is new in the same release (N8).
- **P6, rung 3.** A defaulted field. Existing drivers compile unchanged. **Met.**
- **P8, rung 1.** **Met.**

### 4. Correct home

Every item is a contract in `testprotocols` except P8, which is driver work. No operation logic enters `testprotocols`. The six capabilities are right for the argument. For the listing, see C1.

### 5. Overlap with capability protocols

- `L3Firewall.get_rule_table` (P4) and `AccessLists.get_rule_table` answer for different objects: an appliance's table across several lists, and a list bound to an interface. Each points to the other (`:290`, `:305-306`). No overlap.
- `SiteToSiteVpn.get_policy_routes` (P3) leaves out what `get_vpn_exclusions` returns as such (`is_exclusion`) and what `SdwanPolicyManager.get_uplink_selection` returns. No overlap.
- `FirewallZones.list_interface_groups` (P7) marks the groups `list_zones` returns (`is_zone`). It overlaps by design and says so.
- `Bgp.list_bgp_processes` names only instances that run BGP. That is why `list_rule_instances` is needed, as the item checked.

No overlap the document did not see.

### 6. Overlap with operations

No `testoperations` operation reads these members today: I found no reference to `lan_ip`, `get_port_forwarding_rules`, `get_shaping_rules`, `get_vpn_exclusions`, `list_zones`, `get_outbound_rules` or `get_uplink_selection` under `packages/testoperations/src`. No consumer rebuilds a field.

### 7. One consumer, and why now

**Substitute accepted:** for capability members, neutrality evidence across the ratified lists. Under "The evidence bar", a new field or function needs two reviewed families that document it.

- **P1**: VeloCloud and Catalyst SD-WAN document rules per instance; Meraki MX documents steering per VRF. Met.
- **P2**: one family. This is a new value of an existing field, `None`, with one meaning, and a record that cannot state the object otherwise. Accepted.
- **P3**: six families. P4: three. P5: Catalyst SD-WAN, plus Prisma SD-WAN filling *policy* from its policy sets. P6: two. Met.
- **P7**: one operating system. The item invokes question 12, and I accept that ground. Without `is_zone`, a driver would have to decide whether an interface list is a zone, and the empty `list_zones` would have two meanings. The other families refuse.

**Why now:** the 2026-12-26 GAPS entries make these gaps due before 0.14.0.

**Corpus impact** (reference corpus, commit 541d692). These capabilities reach three corpus archetypes: managed router (8 families), SD-WAN appliance (5) and CPE gateway (5). The counts match the item's own:

- P1: the argument on all 13 drivers of the router and appliance archetypes; the listing on 5 appliances.
- P2: 1 of 13.
- P3: 6 of 13. This is an optional member: three families refuse as "not read yet" and four because they hold no such entry.
- P4: 3 of 5 appliances.
- P5: none in the corpus build, since the Catalyst SD-WAN driver targets 20.12 and refuses there; Prisma SD-WAN fills *policy*.
- P6: 3 of 13 fill *limit_group*.
- P7: 2 of 13 (RouterOS as router and as CPE gateway).

The P1 argument changes a structural protocol, so every driver of the composing archetypes must take it. The companion condition is C11.

### 8. Every write verifiable

No new write members. Changed writes:

- **`set_*` with `vrf` (P1).** The paired read is the same member's `get_*` with the same `vrf`. A rule shared by several instances is stated per "Shared-object scope". **Met.**
- **`set_port_forwarding_rules` with `lan_ip=None` (P2).** The paired read reports it. A condition without a field is kept on a held rule, and the loss on removal is stated (`:176-177`). **Met.**
- **`set_shaping_rules` with *limit_group* (P6).** The read reports the group. The write's reach is stated: a changed limit changes the queue for every rule of the group; a removed rule takes its marking rule; the last rule takes the queue; a connection mark and a queue above stay (`:397-399`). That agrees with "Undo" and "No side effects". **Met.**
- **P8's writes** follow "Shared-object scope", sent and stated. **Met.**
- **P3, P4, P5, P7** add reads with no write, and P7 states that `add_zone` of a held name is sent. **Met.**

No text promises the resulting state or asks for a read-back.

### 9. Precise types

- **P3: `PolicyRoute.action: str`** stands for a closed set of kinds: divert to a next hop, an interface, a tunnel or another table; drop; or exempt from policy routing. The target is open. As a free `str`, a type checker catches nothing, and a test cannot tell an entry that diverts a flow from one that exempts it (C5).
- `PolicyListName` is an enum over the contract's own lists.
- `PolicyTableRule.rule: L3Rule | L7Rule | UrlPattern` is a precise union.
- `InterfaceGroup.interfaces: tuple[str, ...] | None` states its `None`.
- `list_rule_instances() -> list[str | None]` and `limit_group: str | None` are precise. Every record is a frozen dataclass and carries no `Any` or `object`.

### 10. Proportionality

- `PolicyListName` is closed (C4 of the design document does not apply to a new closed enum). `yes`.
- `limit_group` is a defaulted `str | None`, a device name and so open. `yes`. P6's group-consistency `ValueError` is a check for each driver (N9; C1 and C5 of the design document: no `__post_init__`).
- The new records add no runtime code.
- The enum C5 asks for on P3 has an `UNKNOWN` member for an unrecognised word, which is a cannot-tell member, not an `OTHER` (question 12). It is not heavier than needed: it is what lets a test assert anything.

No item is `no` or `heavier than needed`.

### 11. Method grain

- **P1**: each whole-list write now covers one instance. On a device list shared by instances, a rule of another instance counts for placement like a rule of another function (`:115-117`), which agrees with "Matched by key". No window and no overlap.
- **P6**: a group's limit is written through every rule of the group, and a request whose group members differ is a caller error, so one value is never split over two pairs. Removal is whole. No finding.
- **P8**: a new rule's set is fixed by a stated rule, and placement behind a later set's rule puts it in that set. No guess.
- **P3, P4, P5, P7** are read-only. No finding.

### 12. Unambiguous members

- **(a) "Nothing" values.**
  - P2 `lan_ip=None`: one meaning, the device itself; it "never means that the device gave no address".
  - P6 `limit_group=None`: the rule shares with no other rule of this list; whether it has a limit is told by `bandwidth_limit_kbps`.
  - P7 `interfaces=None`: the device works the members out itself.
  - P4 `lists=()`: no list returns the rule.
  - **P3 `interfaces=()`**: "every interface", yet an entry for traffic the device itself sends also reads `()`, told apart only by a word in *unreported_matches*. That tuple narrows a rule (`2026-12-25-filter-and-nat-rules.md`, P1, "Why a field and not a word"). The device's own traffic arrives on no interface, so `()` would be false there. IOS XE, Comware and VRP document the local form: C6.
- **(b) Driver-filled enums**: none added except the one C5 asks for, which needs `UNKNOWN`.
- **(c) Defaults**: `vrf=None` names one object, the instance the driver works in by default, stated in its docstring, as accepted for routing processes (open point 7). It is no choice the call leaves open. No finding.
- **(d) Keys**: PolicyRoute and PolicyTableRule are read-only ordered lists with no key; no member selects by them. `InterfaceGroup.name` is the device's key. For P2, a redirect and a forward of one key differ only in `lan_ip`, which is outside the key, so "Matched by key" applies (N5).
- **(e) One meaning**:
  - **P2**: on a rule with `lan_ip=None`, which takes traffic "whatever address it was sent to", the item does not say what *uplink* means. Released *uplink* is the uplink whose address is forwarded, and a LAN-side redirect has none (C4).
  - **P3 `action`**: C5.
  - **P1 `vrf`**: one meaning across the whole contract (`:73-79`). No finding.
- **(f) Omission**: P1 writes leave the other instances' rules as held, and the empty list too. P6 states what removal takes. No finding.
- **(g) Partial reads**:
  - **P4**: "a rule whose action or match cannot be stated makes the read raise" goes beyond "Read and write reach". A match condition is reported in *unreported_matches*, and a raise is allowed only where a reported field would be false or two rules differ only in something unreported. `UrlPattern` has no *unreported_matches*, so a URL rule of the table with an address condition has nowhere to report it (C8).
  - **P7**: "A member held off is not in *interfaces*" leaves out an entry for its own state (C10).
  - **P3**: closing the GAPS line while Junos, OneOS6 and Catalyst SD-WAN refuse "not read yet" leaves entries reported by no function, outside the GAPS-named interim (C7).
- **(h) One device list**: P4 makes the order across `L3Firewall`, `L7Firewall` and `ContentFiltering` readable on families with one table. P1 states how a shared list is split per instance. P8 states the stack order. No finding.
- **(i) Kinds of state**: `PolicyTableRule.enabled`, `PolicyRoute.enabled` and `InterfaceGroup.is_zone` each hold one kind. No finding.

### Conditions

- **C1 (P1):** The instance names that `NatRules`, `TrafficShaping`, `SiteToSiteVpn` and `SdwanPolicyManager` take cannot be listed on `ManagedRouterDevice` and `SdwanRouterDevice`, which compose those lists but not `L3Firewall` (`devices/router.py:76-82`, `devices/sdwan.py:47-55`). Fix it one of two ways:
  - put the listing where every composing archetype reaches it, for example as a member of each capability that takes `vrf`;
  - or state, in the docstrings this item adds, that on an archetype without `L3Firewall` a non-`None` *vrf* is refused per value until a listing reaches it, and add that to the `Vrf` GAPS update (`:506-507`).
- **C2 (P1):** The third README rule, "`None` in a request" (`:91-93`), is a general driver-facing rule about every field that can be `None`. It is not about `vrf`, and P1's need does not argue it. "Stated deviations" requires a new rule to say which text it replaces, and to remove that text in the same change. Either make it an item of its own, with its need, the records it binds and the texts it replaces, or drop it from this proposal.
- **C3 (P1):** Decision 3 narrows the released `SdwanPolicyManager.get_uplink_selection` and `set_uplink_selection` on one family. Without `vrf`, a VRF-bound preference is no longer returned or replaced. State the "Change at once" ground: for example, that the old read returned another instance's rules with no field saying so, so its result was silently wrong. Also state the result of the consumer check (no `testoperations` caller), as question 3 requires.
- **C4 (P2):** State what `PortForwardRule.uplink` means on a rule with `lan_ip` `None`. Either it is the interface the traffic arrives on, with its own refusals, or it must be `"any"`, with an incoming-interface condition named in *unreported_matches*. Released *uplink* names the uplink whose address is forwarded, and a LAN-side redirect has no such address.
- **C5 (P3):** Type the kind of `PolicyRoute.action` as an enum, keeping the target as `str | None` in the device's words. The enum is driver-filled, so it has `UNKNOWN`, and an unrecognised word reads as it. Its members cover the kinds the evidence shows: to a next hop, to an interface, into a tunnel, to another routing table, drop, and not policy-routed. Without it, the FortiOS `deny` entry ("Do not search policy route table") and a diversion are both a plain string, and a test cannot assert that a flow is diverted.
- **C6 (P3):** Give an entry for traffic the device itself sends a form of its own, for example *interfaces* `None` with that meaning, or a field. `()` then means only "every interface". Three reviewed families document the local form (IOS XE `ip local policy route-map`, Comware local PBR, VRP `ip local policy-based-route`), so under "Visibility" it is a field, not a word in *unreported_matches*.
- **C7 (P3):** Junos, OneOS6 and Catalyst SD-WAN refuse `get_policy_routes` as "not read yet" while they can hold such entries (`:255-256`). The Consumer action closes the `SiteToSiteVpn` line of "rules without the driver's mark" (`:502-503`). That leaves those entries reported by no function, while the README's interim covers only GAPS-named lists. Keep a GAPS line that names the three families and what is not read, or have the three drivers implement the read.
- **C8 (P4):** Replace "a rule whose action or match cannot be stated makes the read raise" with the behaviour of "Read and write reach":
  - a match condition no field states is reported in *unreported_matches*;
  - the read raises only where a reported field would be false, or where two rules differ only in something unreported.

  Also give the conditions that a `UrlPattern` cannot carry a place. For example, add a `PolicyTableRule.unreported_matches` that holds the conditions the inner record cannot state.
- **C9 (P4, P5):** `PolicyTableRule.is_default` says "It stands last". A P5 table holds a default action last for each zone pair, and Prisma SD-WAN's Default Policy Set holds several rules. Say where a default stands in each case: after the rules of its pair or policy set.
- **C10 (P7):** "A member held off is not in *interfaces*" goes against "Own state". A read reports an object whatever its own state, and an entry whose switch fewer than two reviewed families document is held as a plain value, so while it is off the read raises naming it. Either raise naming the group and the member, or, if a second family documents the switch, report the members held off beside the members (the rung-3 form).
- **C11 (P1, P3, P4, P6, P7):** Before the `feat:` PR merges, each reference driver named under "Affected" must implement or stub its member. For P1, every driver of the composing archetypes takes the argument. The implementations have the plugin driver shape: they check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

### Notes

- **N1 (P1):** The README's "Driver-facing rules" paragraph counts "Eighteen named rules" and names their sources. Update it for the rules P1 adds.
- **N2 (P1):** The GAPS closings depend on two companion proposals that are not on `main` (`2026-12-27-lan-and-routing-records.md`, P2, and `2026-12-27-servers-channels-bindings.md`, P4, for the `SyslogServer.vrf` text). Say which merges first, or that the bullet stays until both have merged.
- **N3 (P1):** `list_rule_instances` does not say which list takes which name. A test that finds a name there may still get a per-value refusal on another list. One sentence saying so would help.
- **N4 (P1):** On Catalyst SD-WAN with several service VPNs and no inventory key, "every member that takes or reports a `vrf` raises the no-acknowledgement error" (`:151-152`). That error is for something the device holds that the record cannot state, not for a missing driver setting. Name the class of error once, and say that it comes from the inventory.
- **N5 (P2):** State the result of the consumer check: no `testoperations` operation reads `lan_ip`. Also say that a redirect and a forward of one key, which differ only in `lan_ip`, fall under "Matched by key".
- **N6 (P4):** For an `L3Rule`, `PolicyTableRule.enabled` repeats `rule.enabled`. Say that the two agree.
- **N7 (P4):** *ingress* and *egress* mix interface and zone names in one field. Pointing to `list_zones` and `list_interface_groups` for telling them apart would help a test.
- **N8 (P5):** The Mechanism is better put as part of P4's new record than as `extend`. The evidence is a vendor-maintained Terraform provider, not a product document. A citation of the Manager API schema, once it is found, would be stronger.
- **N9 (P6):** Say that each driver checks the group consistency (the same limit, scope and priority; no group of one; no group without a limit), not the record, as `StaticRoute.tag` says of its range.
- **N10 (P8):** For NAT the order across policy sets is unverified. Until the device check, the driver's docstring should say that the read gives the sets in stack order without a documented evaluation order.
- **N11 (P3):** The member is optional: 6 of 13 drivers implement it. Saying "optional" in the docstring, beside the two refusal grounds, would make that plain to driver authors.

## Review response (testprotocols review team, 2026-12-27)

Not a status refresh: the delta answers all eleven conditions of the approve-with-conditions review on 3a34d60, but in answering a note it types three new fields with `RuleInterface`, a record that no accepted document defines (C1 below). This review counts as a round. Scope: the delta from 3a34d60 to 25e1e9d (one file), the eleven prior conditions, and P9 in full, since it is a new item.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1, C2 and C3 of 3a34d60 met: the listing is on `StaticRoutes`, which every composing archetype reaches; the `None` rule moved to P9; the steering narrowing gives its "Change at once" ground and the consumer check. Notes only |
| P2 | accept | yes | C4 of 3a34d60 met: *uplink* is the interface the traffic arrives on. Notes only |
| P3 | accept with conditions | yes | C5, C6 and C7 of 3a34d60 met. But `PolicyRoute.interfaces` is now typed `tuple[RuleInterface, ...]`, and no accepted document, nor #145, defines `RuleInterface` (C1) |
| P4 | accept with conditions | yes | C8 and C9 of 3a34d60 met. `ingress` and `egress` have the same undefined type (C1) |
| P5 | accept | yes | C9 of 3a34d60 met: a default stands behind the rules of its pair or policy set. The Mechanism now reads as a field of P4's record |
| P6 | accept | yes | Wording only, and the driver-check sentence; carried from 3a34d60 |
| P7 | accept | yes | C10 of 3a34d60 met: the read raises, naming the group and the member, under "Own state" |
| P8 | accept | yes | Wording only, and the NAT-order docstring sentence; carried from 3a34d60 |
| P9 | accept | yes | New item, answering C2 of 3a34d60. It has its own need, binding scope and replaced text. Notes only |

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-27-every-rule-shown.md:58-59`, `:69-76`, `:128-131`. `StaticRoutes` is composed by `ManagedRouterDevice`, `SdwanRouterDevice` and `SdwanApplianceDevice` (`public-main/packages/testprotocols/src/testprotocols/devices/router.py:73`, `devices/sdwan.py:49`, `:85`), which are every archetype that composes a list taking `vrf`. `CpeGatewayDevice` composes none of them |
| C2 | met | `:512-538`: P9, with its need, what it binds and the sentence it adds to question 12; the rule is gone from P1 (`:78-93`) |
| C3 | met | `:122-125`: the old read returned another instance's preferences with nothing to tell them apart ("Change at once"); no `testoperations` caller |
| C4 | met | `:171-172`: *uplink* is the interface the traffic arrives on, a LAN interface included; `"any"` is every interface; RouterOS `in-interface` is cited (`:191`) |
| C5 | met | `:205-212`, `:221-222`, `:244-247`: `PolicyRouteAction` with `UNKNOWN`, and *target* as `str | None` in the device's words; the kinds are sourced per family (`:275-277`) |
| C6 | met | `:213-217`, `:249-250`: `PolicyRouteTraffic`; with `OWN`, *interfaces* is `()` and states nothing, so `()` with `RECEIVED` means only "every interface" |
| C7 | met | `:257-258`, `:285-287`, `:556-558`: OneOS6 and SR OS now implement the read (sourced `:267-268`, `:273`); the `SiteToSiteVpn` GAPS line stays for Junos and Catalyst SD-WAN and says what is not read; the docstring points to `GAPS.md` (`:238-239`) |
| C8 | met | `:319-323`: the "Read and write reach" wording; `PolicyTableRule.unreported_matches` (`:313`, `:330-332`) covers `UrlPattern`, the one inner record without the field (`L3Rule` and `L7Rule` carry their own) |
| C9 | met | `:334-337`: behind the whole table, behind the other sets of a stack, or behind the rules of its zone pair |
| C10 | met | `:466-467`, `:482-483`: the read raises, naming the group and the member; no second family documents the switch |
| C11 | met | `:583-586`: the Verification section binds every reference driver under "Affected", and all 13 for the argument, in the plugin driver shape. The `feat:` PR discharges it |

### 0. Neutrality

The delta adds no organisation, site, host, person or ticket identifiers. The new vendor names (OneOS6, SR OS, RouterOS `in-interface` and `disabled`, the Catalyst SD-WAN Manager release) stand in Neutrality evidence. The PR still adds one file under `docs/proposals/`. **Passes.**

### 1. Recorded decisions

- **P1**: the move to `StaticRoutes` reopens nothing. Routing-processes open point 7 and "One meaning of `vrf`" are unchanged in substance. Decision 2 and the paragraph on the transport VPN are shortened, not changed.
- **P9**: it says it replaces no rule of `docs/archetypes/README.md`. I checked "Undo" (`public-main/docs/archetypes/README.md:859-863`), the default of a missing statement in "Own state" (`:962-964`) and question 12 "Omission" (`public-main/docs/proposals/README.md:402-408`). None of them says what `None` in a request states, so "Stated deviations" is satisfied by the one sentence added to "Omission".
- The new **Order** paragraph (`:37-38`) answers the merge-order question for the companion proposals.

### 2. Vendor and tool neutrality

- **P1, `list_vrfs`**: Meraki MX lists only the instances its held objects name, and its driver says so, as the docstring allows (`:72-73`, `:159`).
- **P3**: the table now holds seven families and FortiGate, from the router and appliance lists. The 8/2/3 split matches the recorded lists: the seven router families other than Junos, plus FortiGate, implement; Junos and Catalyst SD-WAN have not read it yet; Meraki MX, VeloCloud and Prisma SD-WAN hold none.
- **P7**: RouterOS documents the member switch (`disabled`). No other reviewed family does, so a plain value and a raise are right.

### 3. Placement ladder walked

- **P1, the listing**: it is rung 5 `extend` on `StaticRoutes`, and the item now names the rejected alternatives (`:127-128`). It is the cheapest home that every composing archetype reaches. A new capability would add a concern for one read. `Bgp.list_bgp_processes` names only instances that run BGP. **Met.** The cost is a structural member on every driver of `StaticRoutes`, `L3Switch` included, which the item counts (`:131`).
- **P2**: the consumer check is now stated (`:186`). **Met.**
- **P5**: now named as a field of P4's new record (`:378`). **Met.**
- **P9**: a driver-facing rule, not a member. The `extend` label fits it poorly (N4).

### 4. Correct home

The listing is a contract read on a capability; P9 is a rule of the driver-facing document. No logic enters `testprotocols`.

### 5. Overlap with capability protocols

`StaticRoutes.list_vrfs` lists every instance, while `Bgp.list_bgp_processes` lists only the instances that run a process. They are different sets. No other member lists instances. No overlap.

### 6. Overlap with operations

There is still no `testoperations` caller of the touched members (`get_uplink_selection`, `lan_ip`). None of P9's fields is rebuilt by an operation.

### 7. One consumer, and why now

Substitute unchanged from 3a34d60: neutrality evidence across the ratified lists.

- **P9** removes an ambiguity in what `None` states, so it needs no second family (`docs/archetypes/README.md`, "The evidence bar").

**Corpus impact** (reference corpus, commit fd57f50):

- **P1 listing**: 20 drivers of `StaticRoutes` across three corpus archetypes: 8 managed-router families, 5 SD-WAN appliance families and 7 layer 3 switch families. That matches the item's count. Each can return at least `[None]`, so the member is core, and the Verification paragraph binds it.
- **P3**: 8 of 13 now implement it. It stays optional, as the docstring says (`:238`).
- Everything else is unchanged from 3a34d60.

### 8. Every write verifiable

- **P2**: the redirect and the forward of one key are one rule, changed in place, under "Matched by key" (`:172-173`). The paired read reports *lan_ip* and *uplink*. **Met.**
- **P9**: a field whose `None` makes no statement keeps the held value, and its read never gives `None` while a value is held (`:521-523`). So `set(get())` round-trips. See N3 on "Undo".
- **P1, Catalyst SD-WAN**: the error with the inventory key missing is now "a configuration error of the driver", argued as outside "Which error" because neither the call nor the device is at fault (`:152-155`). The item argues the exception, so this is no condition (N1).

No text promises the resulting state or asks for a read-back.

### 9. Precise types

- **`PolicyRouteAction`, `PolicyRouteTraffic`**: closed sets the contract defines. `UNKNOWN` and `UNSTATED` are cannot-tell members. **Precise.**
- **`target: str | None`**: open device words, with `None` stated. **Precise.**
- **`list_vrfs() -> list[str | None]`**: **precise.**
- **`PolicyRoute.interfaces`, `PolicyTableRule.ingress` and `.egress`: `tuple[RuleInterface, ...]`.** `RuleInterface` is defined by no document on `main`, and by no part of this proposal. The item says it "comes with its `feat:` PR #145" (`:32`) and, for P4, "as in `TableRule`" (`:329`).
  - I checked #145 at its head (cb0508f, open). Its delta to `2026-12-25-filter-and-nat-rules.md` holds no `RuleInterface`, nor does any model file I read there.
  - In `models/switch.py` there, `TableRule.ingress` and `.egress` are `tuple[str, ...]`. Their docstring names interfaces, interface lists and zones, and no enum gives the kind.
  - Merged as it stands, the document would type three fields with a record whose fields and kind vocabulary nobody has stated, and would cite a PR for it that does not carry it. See C1.

### 10. Proportionality

- The two new enums are closed sets the contract defines, each with a cannot-tell member and no `OTHER`. **yes.** `BOTH` names a closed remaining case, though no family in the evidence produces it yet (N5).
- *target* joins several actions with `", "` (`:245-246`). That is a small grammar in a `str`. It is acceptable as device words, but a tuple would hold it without a separator (N6).
- `RuleInterface` adds a kind to each name. That is what lets a test tell a zone from an interface. It is proportionate once its kind is a closed enum the contract defines (C1).
- No runtime code is added to `testprotocols`.

### 11. Method grain

- **P1, `list_vrfs`**: read-only.
- **P2**: a redirect and a forward of one key are one entry of one list, changed in place. No window.
- **P9**: adds no member.

No finding.

### 12. Unambiguous members

- **(a) Nothing values**:
  - `PolicyRoute.target=None`: nothing to name, one meaning.
  - `interfaces=()`: every interface with `RECEIVED` or `BOTH`. With `OWN` it is stated as saying nothing, and `OWN` is told by *traffic*, a field. No two meanings remain.
  - `list_vrfs() == [None]`: the device holds no other instance.
  - `PolicyTableRule.unreported_matches=()`: *rule* names the conditions itself, or there are none.
- **(b) Driver-filled enums**: `PolicyRouteAction.UNKNOWN`, with *target* holding the words, and `PolicyRouteTraffic.UNSTATED`. **Met.**
- **(c) Defaults**: none added.
- **(d) Keys**: `PortForwardRule` keeps `(protocol, public ports, uplink)`. With *lan_ip* `None`, *uplink* is an interface name from the device, which need not be a name from `testprotocols.wan_uplinks` (N2).
- **(e) One meaning**: *action* and *target* now separate the kind from the target. The FortiOS `deny` entry reads `EXEMPT`. **Met.**
- **(g) Partial reads**:
  - P3 returns a filter list whole where one of its entries diverts a flow (`:235-236`), so a `DROP` there can be a filtering drop. The docstring says so. No finding.
  - P7 raises over a member held off, under "Own state".
- **(i) Kinds of state**: *traffic* is a setting the device holds, not a finding. No finding.

### Conditions

- **C1 (P3, P4):** `PolicyRoute.interfaces`, `PolicyTableRule.ingress` and `PolicyTableRule.egress` are typed `tuple[RuleInterface, ...]` (`:224`, `:309-310`). No accepted document and no part of this proposal defines `RuleInterface`. #145 (head cb0508f) has no such record, and its `TableRule.ingress`/`egress` are `tuple[str, ...]`. Fix it one of two ways:
  - Define `RuleInterface` in this proposal: its fields (the device's name, and a kind), its kind enum, with members for an interface, an interface list and a zone and the cannot-tell member a driver-filled enum needs, and its sort order. Remove "comes with its `feat:` PR #145" and "as in `TableRule`", or name the delta that adds it to `TableRule`.
  - Or keep `tuple[str, ...]`, as `TableRule` has, and point a test to `list_zones` and `list_interface_groups` for the kind.

### Notes

- **N1 (P1):** The configuration error that Catalyst SD-WAN raises when the inventory key is missing stands only in the Neutrality evidence. "Stated deviations" wants it in the driver's docstring, with its reason. Say that it goes there.
- **N2 (P2):** `PortForwardRule` deprecates `"any"` in favour of `None` for "any uplink" (`public-main/packages/testprotocols/src/testprotocols/models/sdwan_appliance.py:707-712`). The new text says `"any"` is every interface. Add "`None` after the narrowing". Also say that on a redirect *uplink* is the device's interface name, which can differ from the `WanUplinks` name the field names for a forward.
- **N3 (P9):** "Undo" asks that what a test creates, a member or a stated value removes. A field whose `None` makes no statement cannot say "none held" with `None`. Say that such a field keeps another value for "none held" (`[]` for the list fields named), so the way back stays open.
- **N4 (P9):** Its Mechanism, `extend`, is a rung of the placement ladder for protocols. A rule of the driver-facing document has no rung. "No contract change; a driver-facing rule" would describe it better.
- **N5 (P3):** No family in the evidence produces `PolicyRouteTraffic.BOTH`. Name the form that gives it (RouterOS or FortiOS once the device check runs), or say that it is kept for an entry documented to act on both.
- **N6 (P3):** *target* joins several actions with `", "`. A device word that holds a comma makes that ambiguous. A `tuple[str, ...]` would avoid the separator.

<!-- reviewer: reviewing-change-proposals sha: 16cd80d6d27b77b0cee19f445b02c7830db16b96 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on 25e1e9d; not a round. The delta (one file, 25e1e9d to 16cd80d) answers C1 with the first way the review offered. It also takes N1 to N6 in the forms that review suggested: *target* becomes a tuple, `BOTH` is dropped, and the P9 and P2 sentences are added. It adds no member, signature or placement beyond that, and this review raises no new condition.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | The delta adds only the "Stated deviations" sentence for the Catalyst SD-WAN configuration error (N1 of 25e1e9d). Notes only |
| P2 | accept | yes | Docstring wording only: `None` after the narrowing; the device's interface name can differ from the uplink name (N2 of 25e1e9d) |
| P3 | accept | yes | C1 of 25e1e9d met: `RuleInterface` and `RuleInterfaceKind` are defined, and match the record on `main`. *target* is `tuple[str, ...]`; `BOTH` is dropped. Notes only |
| P4 | accept | yes | C1 of 25e1e9d met: `ingress` and `egress` use the record defined in P3, which is the one `TableRule` has on `main`. Notes only |
| P5 | accept | yes | Not touched by the delta; carried from 25e1e9d |
| P6 | accept | yes | Not touched by the delta; carried from 25e1e9d |
| P7 | accept | yes | Not touched by the delta; carried from 25e1e9d |
| P8 | accept | yes | Not touched by the delta; carried from 25e1e9d |
| P9 | accept | yes | The delta adds a "none held" value for no-statement fields (N3 of 25e1e9d) and the Mechanism wording (N4). Notes only |

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-27-every-rule-shown.md:207-215`: the record (`name: str`, `kind: RuleInterfaceKind`) and the enum (`INTERFACE`, `INTERFACE_LIST`, `ZONE`, `UNSTATED`). `:251-261`: their docstrings. `:263`: the sort order. `:31-32`: "comes with its `feat:` PR #145" removed. `:263-265`: names the delta that gives `TableRule` the record. That delta is on `main` (`public-main/docs/proposals/2026-12-25-filter-and-nat-rules.md:1255-1259`), and so is the record itself (`public-main/packages/testprotocols/src/testprotocols/models/switch.py:519-565`) |

### 0. Neutrality

The delta adds no organisation, site, host, person or ticket identifier, and no vendor name outside Neutrality evidence. The PR still adds one file under `docs/proposals/`. **Passes.**

### 1. Recorded decisions

- **P3, P4**: `RuleInterface` is now the record that accepted `2026-12-25-filter-and-nat-rules.md` defines in its Design delta of 2026-12-27. `main` implements it. Reusing it reopens nothing.
- **P9**: the added sentence (`:551-552`) answers "Undo" by keeping a way back for no-statement fields. It replaces no rule.

### 2. Vendor and tool neutrality

- **P3**: the removal of `BOTH` is argued from the evidence (`:307-308`): no reviewed family documents an entry that acts on both. The device checks for FortiOS and RouterOS can add the member later.
- No other change to the family evidence.

### 3. Placement ladder walked

- The delta changes no rung.
- **P9**: the Mechanism line now says "No contract change: a driver-facing rule" (`:567`) under the `extend` label that the line format needs. This meets the point of N4.

### 4. Correct home

Unchanged. Both new records are contract models; no logic enters `testprotocols`.

### 5. Overlap with capability protocols

`RuleInterface` is one shared definition in `testprotocols.models.switch`, not a sibling (`:265`). No overlap.

### 6. Overlap with operations

No `testoperations` operation reads `PolicyRoute`, `PolicyTableRule` or `TableRule.ingress`. No finding.

### 7. One consumer, and why now

Substitute unchanged from 25e1e9d. Corpus impact is unchanged: retyping *target* and dropping `BOTH` change no count. P3 is still optional, and P4 still has 3 implementers and 2 refusals.

### 8. Every write verifiable

The delta adds no write. P2's write is unchanged in substance. P9's added sentence keeps `set(get())` round-tripping, and it now gives a no-statement field its "none held" value. No finding.

### 9. Precise types

- **`RuleInterfaceKind`**: a closed set the contract defines, with a cannot-tell member. **Precise.**
- **`RuleInterface`**: a frozen dataclass with `str` for the device's open name. **Precise.**
- **`PolicyRoute.target: tuple[str, ...]`**: open device words, one element per target. The `", "` grammar is gone. **Precise.**

### 10. Proportionality

- `RuleInterfaceKind` is closed with no `OTHER`, and `UNSTATED` is the cannot-tell member: **yes**.
- Dropping `BOTH` removes a member that no family produced: **yes**.
- The tuple for *target* removes a small grammar from a `str` (C3 territory): **yes**.
- No runtime code is added to `testprotocols`.

### 11. Method grain

The delta adds or changes no member with a write. No finding.

### 12. Unambiguous members

- **(a) Nothing values**:
  - `PolicyRoute.target == ()`: the action names nothing (`:271`). One meaning.
  - With `UNKNOWN`, *target* has one element, the device's words (`:273-274`).
  - `interfaces == ()`: every interface with `RECEIVED` or `UNSTATED`. With `OWN` it says nothing, and *traffic* tells the two apart. One meaning.
- **(b) Driver-filled enums**: `RuleInterfaceKind.UNSTATED` and `PolicyRouteTraffic.UNSTATED` are cannot-tell members, each stated. **Met.**
- **(d) Keys**: `RuleInterface` pairs the name with the kind because one name can stand for two objects on some families (`:259-261`). This is the full key. **Met.**
- **(e) One meaning**: with `BOTH` gone, *traffic* has no member that no family produces. No reviewed family produces an entry on both, so no tag is asked for.

No finding.

### Conditions

None.

### Notes

- **N1 (P3):** "whichever `feat:` PR merges first adds it" (`:265`) is out of date. The record is on `main` (`public-main/packages/testprotocols/src/testprotocols/models/switch.py:519-542`), so P3's `feat:` PR imports it. Also, the `RuleInterfaceKind` docstring quoted here (`:251-256`) leaves out the sentence on `main` that says how a driver decides the kind of a name-only rule (`switch.py:524-526`). There is one definition, so quote it whole or say that it is `main`'s.
- **N2 (P3, P4):** The proposal says "sorted by name and then by kind" (`:263`, `:276-277`, `:357`). `TableRule` says "by the kind's value" (`switch.py:554`). Declaration order puts `ZONE` before `UNSTATED`, and value order puts it after. Write "the kind's value" in all three places, so that a P3 or P4 driver sorts the same way as `TableRule`.
- **N3 (P9):** "'None held' is … `EchoCount.UNSTATED` for `echo_count`" (`:558`) is a request value whose name reads as a cannot-tell member. That design belongs to `2026-12-27-probes-and-routes-shown.md` and is judged in that proposal's review. Here, check that the sentence says what that proposal says.
