# Proposal: every rule the device holds is shown

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `every-rule-shown` — maintainer-originated: a test that reads a rule list sees every rule that acts on its traffic, whoever wrote it, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

On some families a rule can decide a test's traffic while no function returns it. The contract states
these cases as temporary gaps (`packages/testprotocols/GAPS.md`, the entries of 2026-12-26 "rules
without the driver's mark that no function reports" and "objects that a read leaves out on some
families"). This proposal closes the ones that concern rule lists.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | A `vrf` argument on the rule lists, `L3Firewall.list_rule_instances`, one meaning of `vrf` | extend |
| P2 | `PortForwardRule.lan_ip` may be `None`: the device itself | extend |
| P3 | `SiteToSiteVpn.get_policy_routes`: every entry that sends a flow around the routing table | extend |
| P4 | `L3Firewall.get_rule_table`: one device rule table in its own order | extend |
| P5 | The same table over several firewall policies (separable, not yet confirmed) | extend |
| P6 | `ShapingRule.limit_group`: rules that share one limit | defaulted field |
| P7 | `FirewallZones.list_interface_groups`: interface groups that are not zones | extend |
| P8 | NAT rules of a later policy set | driver-only |

### What is decided, and what is not

The maintainer decided on 2026-12-27 that the needs of P1 to P4 and P6 to P8 are to be met before
0.14.0. The form of each is proposed here and is not accepted. P5 was **added after the maintainer's
decision and is not yet confirmed by the maintainer**: the document that made it possible was found
later. It can be struck without a change to the other items.

### What this rests on

The text changed here is that of the accepted proposals `2026-12-25-filter-and-nat-rules.md`
(`unreported_matches`, `AccessLists.get_rule_table`, `VpnExclusion` and the outbound NAT list),
`2026-12-25-routing-processes.md` (`vrf` on `Bgp` and `Ospf`), `2026-12-25-router-and-switch-records.md`
and `2026-12-25-syslog-transport.md`, whose implementations land in the same release. Rule names in
quotes ("Read and write reach", "Matched by key", "Per-value refusal", "Which error", "Nothing
derived") are sections of `docs/archetypes/README.md`.

"Instance" below means what the `vrf` argument names. "Appliance families" are the five reviewed
families that implement `L3Firewall`, `L7Firewall` and `SdwanPolicyManager`; "router families" are the
eight reviewed families of the managed router. Both groups implement `NatRules`, `TrafficShaping` and
`SiteToSiteVpn`.

## Items

### P1 — capability protocols with a rule list: the `vrf` argument

**Item.** `L3Firewall`, `L7Firewall`, `NatRules`, `TrafficShaping`, `SdwanPolicyManager` and
`SiteToSiteVpn`; one sentence in `docs/archetypes/README.md`.

**Need.** An appliance divides a site into a staff part and a guest part, each with its own routes and
its own firewall list. The guest part holds a rule that blocks port 443. A test reads
`get_outbound_rules()`, sees no such rule and reports that the guests' traffic should pass. The rule is
there; the read covers the staff part only, and nothing in the answer says so.

**Proposed design.** Each of these members gains one keyword-only argument, on the read and the write:

```python
# L3Firewall: outbound, inbound and vpn rules; the same form on the members below
def set_outbound_rules(self, rules: list[L3Rule], *, vrf: str | None = None) -> None: ...
def get_outbound_rules(self, *, vrf: str | None = None) -> list[L3Rule]: ...
# L7Firewall.set_rules / get_rules
# NatRules: the one-to-one, one-to-many, port-forwarding and outbound pairs
# TrafficShaping.set_shaping_rules / get_shaping_rules
# SdwanPolicyManager.set_uplink_selection / get_uplink_selection
# SiteToSiteVpn.set_vpn_exclusions / get_vpn_exclusions (both overloads)

class L3Firewall(Protocol):
    def list_rule_instances(self) -> list[str | None]: ...
```

Docstring text **added** to each member:

> *vrf* names the part of the device whose rules this call reads or replaces
> (`docs/archetypes/README.md`, "One meaning of `vrf`"); ``None`` is the instance the driver works in by
> default, which its docstring names. The call answers for that instance alone: a read never mixes in a
> rule of another one, and a write, the empty list included, leaves the rules of every other instance as
> held. A name the device does not hold raises ``KeyError``. A family that holds this list for one
> instance only refuses any other value than ``None`` (``NotSupportedError``, "Per-value refusal").

Docstring of the new member:

> Return every instance that holds rule lists of its own, by the name *vrf* takes, ``None`` first for the
> default one. An instance with empty lists is listed. A family whose rules belong to the whole device
> returns ``[None]``. The list covers the rule lists of every capability of this device that takes
> *vrf*: an instance that a capability cannot reach is refused there, per value.

Text **replaced**: in `get_outbound_rules`, `L7Firewall.get_rules` and the three inbound reads of
`NatRules`, the words about "a rule of a network segment other than the one the driver's inventory
names … is left out of this read, for now" go. In `get_outbound_rules` the part on two zones stays,
pointing to `get_rule_table` (P4). In `docs/archetypes/README.md` this is **added** after "Read and
write reach":

> **One meaning of `vrf`.** Wherever a member or a record says `vrf`, it names the part of the device
> that has its own routes, whatever the family calls it: a routing instance, a segment, a service VPN.
> The name is the device's own. `None` is the instance the family's driver works in by default, which the
> driver's docstring names; on a family whose inventory names a service VPN, it is that one for routes,
> BGP, VLANs and rules.

*One list for all instances.* A device can hold the rules of all instances in one list, each rule naming
its instance. The read then returns the rules of the instance asked for, in the list's order, and the
instance is not repeated in `unreported_matches`. The write replaces those rules alone. For the place of a
new rule a rule of another instance counts like a rule of another function ("Matched by key"): two port
forwards for one public address and port meet before the device knows the inside instance, so the request
is refused per value where its place relative to such a rule is not determined.

*URL rules.* `ContentFiltering` takes no `vrf`. In an instance it does not reach, no rule is a URL rule:
the firewall read returns every rule there, a condition without a field as a word in
`unreported_matches`.

*Migration.* A 0.13.0 call compiles and does what it did. A driver author adds the argument and refuses
other values than `None`; the one-line stub for `list_rule_instances` is `return [None]` where the rules
belong to the whole device, else `raise NotSupportedError`.

*Consumer action.* None for a call without `vrf`, with one exception: on the family that today reports
steering preferences of every instance in one list, the call without `vrf` returns and replaces those of
the default instance alone.

*Other form.* A `vrf` field on every rule, with one list over all instances. It shows everything in one
call, but a 0.13.0 caller's `set_outbound_rules([])` would then clear the other instances too, and rules
of two instances would look ordered where the device has separate lists.

**Mechanism.** `extend`. No lower rung: the instance has to be said on the call, as it is on `Bgp` and
`Ospf`. One listing serves all six capabilities, since all describe one device's instances.

**Placement.** The six protocols; the listing on `L3Firewall`, which every archetype with an instance-wise
rule list composes.

**Affected.** 13 drivers take the argument; 5 implement the listing. GAPS "objects that a read leaves out"
loses the segment case of `L3Firewall`, `L7Firewall` and `NatRules`; the cases of `ApplianceVlans`,
`StaticRoutes` and `SyslogConfig` are not decided here.

**Neutrality evidence.**

- *VeloCloud: holds it.* VeloCloud Orchestrator Developer Guide 3.3, firewall module: "outbound firewall
  rules and logging are configured on a per-segment basis. Inbound rules are also applied to per-segment
  sources via a segmentId property in a rule's action specification". Orchestrator Portal API v1:
  `firewall_segment.outbound` and `QOSSegments.rules` are per segment; `device_settings_segment` holds a
  segment's own static routes, BGP and OSPF. This is the ground for calling a segment an instance.
  No page read says "routing table"; **unverified**, device check: give two segments one destination
  prefix with two next hops and read both. The inbound rules are one edge-wide list, which speaks against
  half of the reason for an argument there: their order is common. The other half, that an old
  `set(...)` must not touch another segment, holds. `list_bgp_processes` names segments already.
- *Cisco Meraki MX: holds it for steering.* Dashboard API v1, "Show uplink selection settings for an MX
  network": each preference carries `vrf` with `id` and `name`, in one list; the update takes `vrf.id`
  and says "Omit this field to use the default VRF". The driver reports the id as a word today. No read
  that lists a site's VRFs was found: "Return the VRF setting for an organization" gives `enabled` only,
  and the hub mapping lists those of a VPN hub. So the driver can name only a VRF some held object names.
  **Unverified**, device check: which read lists every VRF of a network. The other rule lists show no VRF:
  refused.
- *Cisco Catalyst SD-WAN: holds it for NAT.* NAT entries sit in the service VPN's parcel, so
  `NatRules` takes the service VPN. A traffic policy names a list of target VPNs; one that names others
  than the inventory's makes the read raise today and is reported with that `vrf` once the driver takes
  it. Firewall policies are bound to zone pairs, not to a VPN: `L3Firewall` refuses (P5).
- *Palo Alto Prisma SD-WAN: refuses.* The published API schemas of security, NAT, path and priority
  rules have no VRF field, though BGP and routes do.
- *Fortinet FortiGate: refuses.* The CLI Reference of `config firewall policy` was not found to name a
  VRF; **unverified** for the newest release.
- *The eight router families: refuse, for now.* On IOS XE, Comware and VRP a static translation can name
  a VRF or VPN instance; the read raises over it, so nothing is hidden. Each can take the argument later
  without a contract change.

### P2 — model `PortForwardRule`: a forward to the device itself

**Item.** `PortForwardRule.lan_ip`; `NatRules.get_port_forwarding_rules` and `set_port_forwarding_rules`.

**Need.** A router sends every DNS query from the LAN to its own resolver, whatever server the client
asked. A test that queries an outside server gets the router's answer. The rule that causes it is a
destination translation without an inside host, and no read returns it.

**Proposed design.**

```python
class PortForwardRule:
    lan_ip: str | None  # required, as today; None = the device itself
```

Docstring **added** to `PortForwardRule`:

> *lan_ip* is the inside host the traffic is sent to. ``None`` means the device itself: the traffic goes
> to an address of the device, on the port *local_ports* states, or on the port it came for where none is
> stated. It never means that the device gave no address; an entry whose target cannot be told makes the
> read raise. A family that holds no such rule refuses ``None`` per value. It is not part of the key.

In `get_port_forwarding_rules` the paragraph on "a rule that sends traffic to the device itself …
reported by no function, for now" is **replaced** by:

> A rule that sends traffic to the device itself is reported with *lan_ip* ``None``, whoever wrote it.

*Write.* Such a rule is created, changed and removed like any other. In `OneToManyNatRule.port_forwards`
`None` is a caller error (`ValueError`): that record's forwards lead from one public address to inside
hosts, and a rule to the device itself is reported in the port-forwarding list.

*Migration.* A 0.13.0 caller that builds rules changes nothing. One that reads `rule.lan_ip` gets a type
checker's report and handles `None`.

*Consumer action.* `set_port_forwarding_rules([])`, or any list without them, now removes these rules on
the family that holds them. A caller that wants to keep them starts from the read.

*Other form.* A separate record and list for local redirects. It would split one ordered device list over
two writes and create the order problem GAPS already tracks. A text such as `"self"` would make an address
field hold a word that is no address.

**Mechanism.** `extend`: a released field is widened in place, as `public_port` is in the same release. A
defaulted boolean beside a required `lan_ip` would need an invented address, so no lower rung fits.

**Placement.** The record that already holds port forwards; no new member.

**Affected.** 13 drivers: 1 reports and writes the form, 12 refuse `None`. GAPS "rules without the driver's
mark" loses its `NatRules` line.

**Neutrality evidence.**

- *MikroTik RouterOS: holds it.* RouterOS CLI Reference, `/ip/firewall/nat`: "redirect - replaces the
  destination port of an IP packet with one specified by to-ports parameter and destination address to the
  address of the virtual or physical incoming interface". **Unverified**: that a redirect without
  `to-ports` keeps the port. Device check: redirect UDP 53 without `to-ports` and look at the connection
  table.
- *The seven other router families and the five appliance families: refuse.* The forward records the
  drivers read from their documents all name an inside address. No page was searched to the end for a
  local form, so "holds none" is **unverified** per family; the refusal is per value and lifts with a page.

### P3 — capability protocol `SiteToSiteVpn`: every policy route

**Item.** `SiteToSiteVpn`, one new read and its record.

**Need.** A test expects traffic to a branch to use the tunnel. Somebody has put a policy route on the LAN
interface that sends port 443 straight out of the WAN. `get_vpn_exclusions` returns `[]`, because that
policy is not the one the driver keeps its exclusions in. The test fails, and no read says why.

**Proposed design.**

```python
@dataclass(frozen=True, kw_only=True)
class PolicyRoute:
    match: FlowMatch | None
    exit: str
    interfaces: tuple[str, ...]
    enabled: bool
    is_exclusion: bool
    unreported_matches: tuple[str, ...]

class SiteToSiteVpn(Protocol):
    def get_policy_routes(self) -> list[PolicyRoute]: ...
```

Docstring of the member:

> Return every entry by which the device forwards a flow otherwise than its routing table or its tunnels
> would, whoever wrote it: the policy routes in force and, on a family that lets traffic past a tunnel by a
> tunnel policy, those policies. ``get_vpn_exclusions`` returns the ones this capability writes;
> ``PolicyRoute.is_exclusion`` marks them here. The entries of one interface are in the order in which the
> device evaluates them; between two interfaces the order means nothing. An entry held off is returned. A
> policy bound to nothing sends no traffic and is not returned.
>
> The member has no write. An entry that is no exclusion is changed by no function of this contract. A
> family that shows no such entry beyond its exclusions refuses the member (``NotSupportedError``).

Docstring of the record:

> *match* is what the entry matches; ``None`` where the entry has conditions and no ``FlowMatch`` field
> states any of them. *unreported_matches* names each condition no field states (``VpnExclusion``). An
> entry without any condition has the default ``FlowMatch`` and no word. *exit* is what the entry does
> with the flow, in the device's own words, an exemption ("not policy routed") included; it is never
> empty. *interfaces* are the interfaces on whose incoming traffic it acts, sorted; the empty tuple means
> every interface. An entry for traffic the device itself sends names the device's word for that in
> *unreported_matches*.

In `get_vpn_exclusions` the paragraph on "a policy entry … without the driver's mark is reported by no
function, for now" is **replaced** by "… is reported by ``get_policy_routes``".

*Migration.* None for callers. A driver author adds the member or the one-line stub
`raise NotSupportedError(...)`.

*Consumer action.* None. No write reaches more than before.

*Other form.* A `managed` flag on `VpnExclusion`, in the same list. `VpnExclusion.exit` takes an uplink, a
class or the device's choice; a foreign entry may lead into another tunnel, to a next hop or nowhere, so
the read would raise over it. And `set_vpn_exclusions([])` would remove policy that is no exclusion.

**Mechanism.** `extend`. `reuse` fails: `AccessLists.get_rule_table` tells which packets pass, not where
they go.

**Placement.** `SiteToSiteVpn`, beside the list whose gap it closes. A capability of its own would hold one
read.

**Affected.** 13 drivers: 6 implement, 7 refuse. GAPS "rules without the driver's mark" loses its
`SiteToSiteVpn` line, except the policy container, which P5 does not settle either.

**Neutrality evidence.**

- *Cisco IOS XE: holds it.* IP Routing: Protocol-Independent Command Reference, `ip policy route-map`
  (per interface) and `ip local policy route-map` (for the router's own packets); `route-map`: on a
  `deny` entry "the packet is not policy routed".
- *H3C Comware 7: holds it.* Policy-Based Routing Configuration Guide, "PBR types": "Interface PBR—Guides
  the forwarding of packets received on an interface", "Local PBR—Guides the forwarding of locally
  generated packets"; "A smaller node number has a higher priority."
- *Huawei VRP: holds it.* Command Reference V300R019, `redirect ip-nexthop` in a traffic behavior with
  `traffic-policy … inbound`, and `ip local policy-based-route`, "applies only to locally generated
  packets".
- *Fortinet FortiOS and FortiGate: hold it.* CLI Reference, `config router policy`: one table, with
  `input-device`, `output-device`, `gateway`, `status` and `action`; `deny` means "Do not search policy
  route table."
- *MikroTik RouterOS: holds it in another form.* The gap is an IPsec policy with `action=none` ("pass the
  packet unchanged"), which leads past a tunnel; *exit* reads `action=none`. Packets with a routing mark
  (`/ip/firewall/mangle`, `mark-routing`, "used for policy routing purposes only") belong to the read too.
  **Unverified**: the full form of `/routing/rule`, on no saved page. Device check: print a routing rule
  and a marking rule and see which decides.
- *Juniper Junos, Ekinops OneOS6: refuse for now.* A filter that forwards into another instance, or
  another policy route map, can exist there. The two drivers do not state it, and GAPS does not count
  it. **Unverified**; device check: bind a second one and read.
- *Nokia SR OS, Cisco Catalyst SD-WAN, Cisco Meraki MX: refuse.* No entry beyond the exclusions is known
  to the drivers. *VeloCloud, Prisma SD-WAN: refuse.* An untagged rule there is a steering rule, which
  `get_uplink_selection` returns.

### P4 — capability protocol `L3Firewall`: the rule table

**Item.** `L3Firewall`, one new read and its record.

**Need.** A device holds one list: first "allow 192.0.2.0/24 to any", then "block video streaming". The
test reads the first rule from `get_outbound_rules` and the second from `L7Firewall.get_rules`, and
expects the video to be blocked. The first rule decides, and it passes. No read shows which of the two
comes first. A rule from the guest zone to the server zone is in no list at all.

**Proposed design.**

```python
class PolicyRuleList(StrEnum):
    OUTBOUND = "outbound"        # L3Firewall.get_outbound_rules
    INBOUND = "inbound"          # L3Firewall.get_inbound_rules
    VPN = "vpn"                  # L3Firewall.get_vpn_rules
    APPLICATION = "application"  # L7Firewall.get_rules
    URL = "url"                  # ContentFiltering.get_url_patterns

@dataclass(frozen=True, kw_only=True)
class PolicyTableRule:
    rule: L3Rule | L7Rule | UrlPattern
    lists: tuple[PolicyRuleList, ...]
    ingress: tuple[str, ...]
    egress: tuple[str, ...]

class L3Firewall(Protocol):
    def get_rule_table(self, *, vrf: str | None = None) -> list[PolicyTableRule]: ...
```

Docstring of the member:

> Return every firewall rule of the instance *vrf* in the order in which the device evaluates them; the
> first that is on and matches decides. This member is for a family that holds the rules of several lists
> of this contract in one table. No rule is left out: not one that is off, and not one that no other
> function reports. A rule whose action or match its record cannot state makes the read raise the
> no-acknowledgement error, naming the rule. What the device does with traffic no rule matches is stated in
> the driver's docstring.
>
> A family that holds each list apart refuses the member (``NotSupportedError``): there is no one order to
> return. The member has no write; the lists' own members write the rules.

Docstring of the record:

> *lists* names every list whose read returns the rule, in the order of ``PolicyRuleList``; the empty tuple
> means that no other function returns it. *rule* is equal to the one that read returns; where *lists* is
> empty, it is an ``L7Rule`` if the rule matches an application, else an ``L3Rule``. *ingress* and
> *egress* hold the interfaces or zones the rule names on each side, in the device's own words, sorted;
> the empty tuple means that it names none: any.

In `get_outbound_rules` and `L7Firewall.get_rules`, "no read shows their place among the rules of …" is
**replaced** by "``get_rule_table`` shows their place among …", and the words on a rule "between two zones
that none of the three rule lists covers" now end "… is returned by ``get_rule_table`` only". GAPS "an
order across two rule lists that share one device list" gets the update that a read shows the order here
too; a caller still cannot choose it.

*Migration.* None for callers; the stub is `raise NotSupportedError(...)`.

*Consumer action.* None. A rule in no list is shown and stays out of every write's reach.

*Other form.* A read of the leftover rules only. It is smaller, but does not answer which rule decides,
and one rule would mean nothing without its place.

**Mechanism.** `extend`. It is the appliance's form of `AccessLists.get_rule_table`, which cannot be
reused: it answers for an interface binding and returns access-list records.

**Placement.** `L3Firewall`, which owns three of the five lists. `lists` is a tuple and not one source, as
`TableRule.source` is: on one family a rule of several zone pairs is in more than one list.

**Affected.** 5 drivers: 3 implement, 2 refuse (one of them until P5). GAPS "objects that a read leaves
out" loses the zone case.

**Neutrality evidence.**

- *Palo Alto Prisma SD-WAN: holds one table.* Published API, `SecurityPolicyV2Set.policyrule_order` (one
  order) and the V2 rule: `app_def_ids`, `source_zone_ids`, `destination_zone_ids`, `enabled`. Address
  and application rules share the order, and a rule may name several zones. A site binds a stack of up to
  four sets (`SecurityPolicyV2SetStack.policyset_ids`), and the driver reads only the one set its inventory
  names. For the table it has to read every set of the stack; what that means for the lists is in P8.
  **Unverified**: that the sets are evaluated in that field's order. Device check: two opposite rules in
  two sets. Until then the read raises where two sets hold rules.
- *VeloCloud: holds one table per segment.* Orchestrator Portal API v1, `firewall_segment.outbound`:
  address, application and URL rules in one list. The inbound rules are another list and hold NAT, so they
  are not in this table. The gain here is the order.
- *Fortinet FortiGate: holds one table.* CLI Reference, `config firewall policy`: outbound, inbound and
  VPN policies in one table, each with `srcintf`, `dstintf` and `status`. Application control is a
  profile a policy names, not a rule of the table, so its entries are not in it and the docstring says so.
- *Cisco Meraki MX: refuses.* Dashboard API v1 has separate endpoints for the outbound L3, inbound L3,
  VPN and L7 rules.
- *Cisco Catalyst SD-WAN: refuses until P5.* Several policies, each with its own order.

### P5 — `L3Firewall.get_rule_table` over several policies

**Added after the maintainer's decision, not yet confirmed by the maintainer.** Separable from P4.

**Item.** `L3Firewall.get_rule_table` and `PolicyTableRule`.

**Need.** A controller lets an operator make a firewall policy under any name and attach it to a pair of
zones. The driver reads the policies under the names it uses itself. A policy named `block-guests` stops
the test's traffic, and every read says there is no such rule.

**Proposed design.** One field on `PolicyTableRule`:

```python
    policy: str | None  # the device's own name of the policy that holds the rule
```

Text **added** to the record:

> *policy* is the device's own name of the policy that holds the rule; ``None`` where the family has one
> table and no policies.

Text **added** to `get_rule_table`:

> On a family that attaches firewall policies to pairs of zones, the table holds the rules of every
> attached policy, pair by pair. A rule of a policy attached to two pairs is returned once for each, with
> that pair in *ingress* and *egress*. Between two pairs the order means nothing, since traffic belongs to
> one pair. Where two policies are attached to one pair and the device's order between them is not
> established, the read raises the no-acknowledgement error naming both. A policy attached to no pair
> decides no traffic and is not returned.

The four rule lists keep reading the policies the driver names. In their docstrings, for the firewall
members only, "a rule in a policy container of another name … is reported by no function, for now" is
**replaced** by "… is reported by ``get_rule_table`` only".

*Write, migration, consumer action.* As P4: no write, no caller changes.

*Other form.* Let the lists follow the zone pair: every policy from the service zone to the outside zone
is outbound, whatever its name. It would make the named lists complete, but `set_outbound_rules([])` would
then empty an operator's policy, perhaps one that also serves other pairs.

**Mechanism.** `extend`, as part of P4's new member. After a release the same field would need a default.

**Placement.** The same record as P4.

**Affected.** 1 driver implements instead of refusing; the 3 of P4 fill `None`, or the set's name on the
family with policy sets. GAPS "rules without the driver's mark" keeps its policy-container line for
`TrafficShaping`, `SdwanPolicyManager` and the VPN exclusions.

**Neutrality evidence.**

- *Cisco Catalyst SD-WAN: holds it.* Public Terraform provider "terraform-provider-sdwan", resources
  `sdwan_embedded_security_policy` and `sdwan_embedded_security_ngfw_policy`, with their model
  definitions. The security policy holds an `assembly` list; each entry names one NGFW policy
  (`ngfirewall.refId`) and its zone pairs (`ngfirewall.entries`, `srcZone` and `dstZone`: `self`,
  `default`, `untrusted`, or a zone list). An NGFW policy holds `sequences` with `sequenceId`,
  `sequenceName`, `baseAction` and `disableSequence`, and a `defaultActionType`. The definitions name
  Manager 20.15.0 as minimum.
- What stays **unverified**, with its device check:
  - the order between two policies on one zone pair, or whether the controller accepts that: attach two
    with opposite actions, deploy, send one flow;
  - whether release 20.12 holds the same `policy` form: read it there. Until then the driver refuses the
    member on that release;
  - what a zone list holds (VPNs, interfaces): read one. The table returns the zone's name only;
  - what happens to a pair without a policy: send a flow between two such zones.
- *The four other appliance families* have no policy attached to zone pairs: see P4.

### P6 — model `ShapingRule`: rules that share one limit

**Item.** `ShapingRule`; `TrafficShaping.get_shaping_rules` and `set_shaping_rules`.

**Need.** Two rules each show a limit of 10 Mbit/s, one for backups and one for updates. A test runs both
and expects 20. The device gives 10, since both rules use the same queue. On one family a queue written by
another hand is not reported at all, because a rule there may share its queue and the record cannot say so.

**Proposed design.**

```python
class ShapingRule:
    limit_group: str | None = field(default=None, kw_only=True)
```

Docstring **added**:

> *limit_group* names the limit this rule shares with other rules of the list, by the device's own name of
> the object that holds it (a queue, a shaper). Rules of one group have the limit together, not each.
> ``None`` means that the rule shares its limit with no other rule, or has none. All rules of a group
> state the same *bandwidth_limit_kbps*, *limit_scope* and priority; a request in which they differ, or in
> which a rule names a group and no limit, is a caller error (``ValueError``). A group that one rule alone
> names is written as that rule's own limit and reads back ``None``. It is not part of the key. A family
> whose rules cannot share a limit refuses a group per value.

In `get_shaping_rules` the words "a rule without the driver's mark … is reported by no function, for now"
go; those on a policy container of another name stay. **Added**:

> Every rule is reported that marks or limits traffic by a queue or shaper of this list, whoever wrote it.

*Write.* Rules that name one group get one limiter of that name, new or held. A rule that gives a held
group up (`None`) gets its own limiter; the group's other rules keep theirs. A limiter goes with its last
rule.

*Migration.* The default reads as before on a device where no two rules share a limit. A caller that
builds rules changes nothing.

*Consumer action.* On the family that did not report other hands' marks and queues,
`set_shaping_rules([])`, or any list without them, now removes them.

*Other form.* A read-only list of marks and queues. It would leave the write's reach as it is, but shows
one family's objects in one family's terms, and does not help on the family whose rules share a shaper
while the read says nothing of it.

**Mechanism.** `defaulted field`. The wider list it makes possible is a driver change under "Read and write
reach".

**Placement.** The record that holds the limit, beside `limit_scope`: that field says how the traffic of
one rule shares a limit, this one how rules do.

**Affected.** 13 drivers compile unchanged; 3 fill the field, 10 refuse a group. GAPS "rules without the
driver's mark" loses the packet-mark case.

**Neutrality evidence.**

- *MikroTik RouterOS: holds it.* CLI Reference, `/queue/tree`: `packet-mark` takes several marks, so one
  queue limits several rules. Several mangle rules may also set one mark.
  Three facts speak against a simple mapping:
  - a queue under a parent queue is limited by the parent too (Hierarchical Token Bucket page). The
    record states the rule's own limit; the parent's is a loss the docstring names (open choice 3);
  - a queue on one interface limits one direction, and `no-mark` takes the unmarked traffic. Neither is
    a rule of this record; the read raises where it would state a false limit;
  - a mangle rule can match a connection mark another rule set. The word `connection-mark=…` names it.
- *Fortinet FortiOS and FortiGate: hold it.* CLI Reference, `config firewall shaper traffic-shaper`,
  `per-policy`: by default "All referring policies share one traffic shaper". Two shaping policies may
  name one shaper; both drivers report each policy's limit as if it were its own. This second product
  line is why the field is not one family's.
- *The six other router families and the four other appliance families: refuse a group.* Their drivers
  write a limit in the rule's own class or policer. **Unverified** whether an operator can make two rules
  share one there, a policer named by two terms for instance. Device check per family: let two rules name
  one policer, send both flows. Until then the driver's docstring says that the case is open.

### P7 — capability protocol `FirewallZones`: groups that are not zones

**Item.** `FirewallZones`, one new read and its record.

**Need.** A router leaves the factory with interface groups `WAN` and `LAN`, and its firewall rules use
them. `list_zones()` returns `[]`. A test therefore creates a zone `WAN`; the device already holds a group
of that name, and the write fails on something no read showed.

**Proposed design.**

```python
@dataclass(frozen=True, kw_only=True)
class InterfaceGroup:
    name: str
    interfaces: tuple[str, ...]
    interfaces_off: tuple[str, ...]
    includes: tuple[str, ...]
    excludes: tuple[str, ...]
    is_zone: bool

class FirewallZones(Protocol):
    def list_interface_groups(self) -> list[InterfaceGroup]: ...
```

Docstring of the member:

> Return every named group of interfaces that firewall rules can refer to, whoever made it, the ones the
> device brings itself included. ``InterfaceGroup.is_zone`` says whether ``list_zones`` returns it. A name
> in this list is taken: ``add_zone`` of a group that is no zone is refused per value, naming the group,
> before anything is sent. The member has no write. A family whose only such groups are its zones refuses it
> (``NotSupportedError``): ``list_zones`` returns them all.

Docstring of the record:

> *interfaces* are the members the group's own entries name and that are on, *interfaces_off* those held
> switched off; *includes* and *excludes* name the groups whose members the device adds or takes away. The
> driver does not work the result out ("Nothing derived"). All are sorted.

In `list_zones` the paragraph "an interface list or a zone without the driver's mark is reported by no
function, for now" is **replaced** by "an interface group that is no zone is reported by
``list_interface_groups``". In `list_forwarding`, "is left out, for now" becomes "is left out"; the
pointer to `AccessLists.get_rule_table` there stays.

*Migration.* None for callers; the stub is `raise NotSupportedError(...)`.

*Consumer action.* None. A write that failed at the device is now refused before it.

*Other form.* Report such a group as a `Zone` with a `managed=False` flag. A zone has three default actions
and the group has none, so the driver would invent them.

**Mechanism.** `extend`. `reuse` fails for the reason just given.

**Placement.** `FirewallZones`, where the name clash arises.

**Affected.** 13 drivers (8 router, 5 home-gateway families): 2 implement, 11 refuse. GAPS "rules without
the driver's mark" loses its `FirewallZones` line.

**Neutrality evidence.**

- *MikroTik RouterOS, as router and as home gateway: holds it.* CLI Reference, `/interface/list`:
  predefined lists `all`, `none`, `dynamic` and `static`, and `include` and `exclude` naming other lists.
  `/interface/list/member`: "Dynamically added interfaces from include and exclude statements do not appear
  in this sub-menu". Building Advanced Firewall uses lists `WAN` and `LAN`. The router driver knows its
  zones by a mark on the list; the home-gateway driver treats every list as a zone, so all read
  `is_zone=True` there. **Unverified**: that creating a list of a held name is rejected. Device check: do it.
- *Cisco IOS XE, H3C Comware 7, Huawei VRP, Juniper Junos, Fortinet FortiOS, Ekinops OneOS6: refuse.*
  Where the family has zones, a zone is an object of its own and `list_zones` returns each. *Nokia SR OS*
  has no zones, and its driver refuses the whole capability.
- *OpenWrt, RDK-B, prplOS, FRITZ!OS: refuse.* A zone, or the family's fixed zones, are what `list_zones`
  returns. **Unverified** for groups outside the firewall settings.

### P8 — `NatRules`: the rules of a later policy set

**Item.** `NatRules.get_one_to_one_rules`, `get_one_to_many_rules` and `get_port_forwarding_rules` on one
family. No contract change.

**Need.** A site uses two NAT policy sets, one of the company and one of the site. The second forwards port
8443 to a camera. `get_port_forwarding_rules` returns the first set only, so a test that checks "no
forwards are open" passes while the port is open.

**Proposed design.** The released text already asks for every rule. The driver changes:

- the three inbound reads return the rules of every set of the stack, in the order of the sets;
- a write still changes the first set. A list that changes, moves or leaves out a rule of another set is
  refused per value, naming the set, the empty list included. This is what the outbound pair does already;
- where two sets hold a rule for the same traffic, the read raises until the order of the sets is
  established.

*Migration and consumer action.* None in the contract. On this family, `set_port_forwarding_rules([])` is
now refused where a later set holds a forward. Before, it returned and left the port open.

*Other form.* Write each rule in the set that holds it. A set can serve many sites, and the caller cannot
see which; the refusal is safer and can be lifted later.

**Mechanism.** `driver-only`.

**Placement.** None.

**Affected.** 1 driver.

**Neutrality evidence.**

- *Palo Alto Prisma SD-WAN: holds it.* Published API, `NATPolicySetStack.policyset_ids`: "Should be between
  1-4"; `NATPolicySet` has `source_zone_policyrule_order` and `destination_zone_policyrule_order`;
  `NATPolicyRule` has `enabled` and `actions`. **Unverified**: that the sets are evaluated in the order
  of `policyset_ids`. Device check: two sets that forward one port to two hosts.
  The security, path and priority policies of this family are stacks of up to four sets too, and their
  drivers read the one set the inventory names. That is the same gap in `L3Firewall`, `L7Firewall`,
  `TrafficShaping`, `SdwanPolicyManager` and the VPN exclusions, and GAPS does not name it. The rule above
  fits it unchanged; whether it is done now is open choice 6.
- *All other families* hold no stack of NAT sets in the pages their drivers rest on; their reads return the
  one list there is.

## Consumer action

For the changelog, the writes that now remove something the caller could not see before:

- `set_port_forwarding_rules` removes a forward to the device itself that the list leaves out (P2);
- `set_shaping_rules` removes a mark and queue of another hand that the list leaves out (P6).

Both are on one reviewed family. `set_uplink_selection` reaches less than before on one family (P1), and
`set_port_forwarding_rules`, `set_one_to_one_rules` and `set_one_to_many_rules` are refused in one case
more on another (P8).

## Out of scope

- A policy container of another name for shaping, steering and VPN exclusions.
- A write that chooses the order across two lists (GAPS, 2026-12-26).
- Listing the instances of a router family for NAT and shaping.

## Open choices for the maintainer

1. **One meaning of `vrf` for a segment and a service VPN (P1).** The accepted syslog proposal left the
   segment out, for want of a document that says it has a routing table. The evidence now is that a
   segment holds its own static routes, BGP and OSPF, and that `list_bgp_processes` returns it as `vrf`.
   *Recommendation:* yes, one meaning.
2. **Steering preferences that name a VRF inside one list (P1).** Follow the argument, so that the call
   without `vrf` returns the default instance only; or keep one list with the instance as a word.
   *Recommendation:* follow the argument. Otherwise `None` means "all instances" in one place.
3. **The limit of a parent queue (P6).** State it as a loss in the driver's docstring; or raise over every
   rule under a parent queue. *Recommendation:* state it. A parent queue is the usual way to build such a
   tree, and raising would block the whole read.
4. **P5, policies of another name.** *Recommendation:* accept it with P4, since the field is free before
   the release. The named lists stay as they are.
5. **What waits if time is short.** *Recommendation:* P6 first. It needs the most driver work, and its
   field has a default, so it can follow in a later release; its GAPS line would stay.
6. **The other policy sets of the family in P8.** Bring the security, path and priority lists under the same
   rule now, or add them to GAPS. *Recommendation:* now, in the same driver change: the reads return every
   set's rules, and a write that would touch another set is refused.

## Verification

Of the contract: signature and docstring tests for each changed member; `PolicyRoute`, `PolicyTableRule`,
`PolicyRuleList` and `InterfaceGroup` exported and constructed; the changelog and the GAPS entries updated
as each item says. Of each driver, against its recorded device answers:

| Item | Test |
| --- | --- |
| P1 | two instances hold rules: each read returns its own; `set(...[])` on one leaves the other; an unknown name raises `KeyError`; a write of `None` sends what it sent before |
| P2 | a redirect reads `lan_ip=None`; `set(get())` sends nothing; `[]` removes it; other families refuse `None` before any request |
| P3 | a second policy on an interface is returned with `is_exclusion=False`, and `get_vpn_exclusions` is unchanged |
| P4 | an address rule, an application rule and a rule between two other zones come back in device order, each with its `lists` |
| P5 | a policy of another name on a zone pair is returned with its name; two on one pair raise |
| P6 | two rules on one queue read one group; different limits in one group raise `ValueError`; `set(get())` sends nothing |
| P7 | a factory group is returned with `is_zone=False`; `add_zone` of its name is refused before any request |
| P8 | a forward of the second set is returned; a list without it is refused, naming the set |
