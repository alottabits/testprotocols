# Proposal: reversible writes

| Field | Value |
| --- | --- |
| Date | 2026-12-11 |
| Use case | `reversible-writes` — maintainer-originated: every write the managed router composes can be undone through the contract, and a static route is one record per next hop, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

## Summary

A project is about to build on the managed-router archetype, which has never been released. It
should start on a complete shape. This proposal carries the two things the maintainer listed on
2026-12-10 as "complete":

1. **Every write can be undone.** A test can restore what it changed through the contract alone:
   each thing a capability of the managed router manages has a read, a write, and a way to take
   it away again.
2. **One record per next hop.** `StaticRoute` states one next hop (an address, an interface, or
   both) with its distance, so that every static route entry a device holds is one statable
   record. Today the list read raises for a route with several next hops or an interface as next
   hop.

The items apply three principles, which P1 writes into `docs/archetypes/README.md` as named
driver-facing rules:

> **Undo.** Each thing a capability manages has its own read, its own write, and its own way to
> take it away again: a removal member, or writing the found value back through the same write.
>
> **Secrets.** A read returns a secret in the form the device gives it, tagged: clear,
> device-stored, or unreadable. A write accepts the clear or the device-stored form.
>
> **No side effects.** A write changes only what its own read reports. It changes no other
> setting of the device as a side effect, whether device-wide or not. A setting that a write
> depends on is a thing of its own. It has its own read, its own write, and its own way to take
> it away again: a removal member, or writing the found value back where the setting only has
> values and cannot be absent. A write whose prerequisite is not met is refused before it
> starts, naming the setting and the member that writes it. The driver never sets the
> prerequisite itself.

Both aims are done for the managed router before 0.14.0. The same work for the capabilities
only the SD-WAN appliance, the managed switch or the CPE gateway compose is deferred to a pass
per archetype after 0.14.0 (Out of scope). Where a capability is shared, a member that changes
for the router changes for every archetype that composes it, and each item states its reach
on the shared families.

| Item | Kind and subject | Released in 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | rule: "Undo", "Secrets", "No side effects" in `docs/archetypes/README.md`, and one sentence in `docs/proposals/README.md`; the side-effect sweep of the router drivers | — (rules) | extend |
| P2 | model `StaticRoute`, capability `StaticRoutes`: one record per next hop, with distance | `StaticRoutes`, `StaticRoute` (`name`, `destination_cidr`, `next_hop`), `remove_static_route(name)` | deprecate |
| P3 | capability `RoutedInterfaces`: `remove_interface`; an empty address on a write; the interface service state | `RoutedInterfaces`, `RoutedInterface` | extend |
| P4 | capability `GatewayRedundancy`: `remove_group`; further virtual addresses, `priority`, `preempt` | `GatewayRedundancy`, `RedundancyGroup` | extend |
| P5 | capability `FirewallZones`: `remove_forwarding`; the `delete_zone` refusal; the zone firewall switch; the masquerade sentence | `FirewallZones`, `ZonePolicy` | extend |
| P6 | capability `InterfaceDhcp`: the DHCP service switch; the reserved-range and `DISABLED` sentences | `InterfaceDhcp`, `InterfaceDhcpConfig` | extend |
| P7 | capabilities `Bgp`, `Ospf`: no process is `None`; `enabled=False`; the router IDs | `Bgp`, `Ospf`, `BgpConfig`, `OspfConfig` | extend |
| P8 | capability `OperatorLogin`: orders per level; `None` for nothing configured; the AAA model switch; the remote-login lines | none (new in 0.14.0) | extend |
| P9 | capability `SiteToSiteVpn`: hubs under a non-spoke role; the subnet-off refusal | `SiteToSiteVpn`, `SiteToSiteVpnConfig` | extend |
| P10 | model: the tagged secret; `SnmpCommunity`, `AaaClient`, `AaaServerConfig`; the AAA server order | `RadiusClient`, `RadiusServerConfig` (the released names) | extend |
| P11 | capability `DeviceLifecycle`: `remove_image`; the upgrade and factory-reset sentences | `DeviceLifecycle` (`factory_reset`, `reset`); the image members are new in 0.14.0 | extend |
| P12 | capability `TrafficShaping`: `NORMAL` removes a held priority; a limit of `0` removes what the limit put on the uplink | `TrafficShaping`, `ShapingRule` | extend |
| P14 | capability `NatRules`: the NAT interface marks and the 1:1 uplinks, settings of their own | `ApplianceNat` (the released name of `NatRules`), `set_one_to_one_rules` | extend |
| P13 | capability `AccessLists`: the bound list's name, bind and unbind; the open-binding sentence | none (new in 0.14.0) | extend |

P14 stands before P13 in "Items": P13 is the last block because it is detachable. It rests on P1
and P3 only, so it can move to a proposal of its own without editing the others.

Release status is read from the tag `v0.13.0`. A name, member, field or meaning present there is
released, and its change takes a rung-5 path of the placement ladder or is stated as a departure
from it, with the reason (Release and migration). Four departures are the maintainer's decisions
of 2026-12-11: the `StaticRoute` record breaks in 0.14.0 with no deprecation period (P2);
`get_bgp_config()` / `get_ospf_config()` return `None` for no process from 0.14.0, with no
selector period (P7); `RedundancyGroup`'s three new fields are required keyword-only, so a
released construction fails loudly (P4); and `""` on a `RoutedInterface` write removes the held
primary address (P3). One exception to the request/result rule is the maintainer's decision of
the same date: `SecretForm` stays one enum for read and write (P10).

Vendor and tool names appear only in Neutrality evidence. "Router families" are the eight
reviewed families of the managed router (`docs/architecture/managed-router-protocol-design.md`,
"Reviewed-family list"); the switch, appliance and CPE gateway families are those of their
archetypes' designs. Counts are from the reference corpus, whose drivers cite their sources.

**Evidence level.** A new read is implemented where the family's cited documentation shows the
command and the output field; what the page leaves open is marked `unverified:` in the driver.
A new write or removal is sent only where its command form is on a cited page; where the form
would be inferred (a "no" form the page does not show), the member refuses per value
(`NotSupportedError`) and the family is a `GAPS.md` entry. A device-stored secret is read only
where the documented command syntax has an input form for stored text (P10). The vendor pages
the maintainer supplied on 2026-12-11, and the follow-up pages of the same day, are folded into
every count. A form or output shown for the family's own operating system on another release or
hardware platform, or in the vendor's knowledge-base articles, troubleshooting guides, published
schema or official automation module for that operating system, counts as cited, as the
maintainer settled on 2026-12-11; so does a page that names a product line running that operating
system without printing the operating system's name: the item names the document under Neutrality
evidence, the count says how many rest on such a source, and each carries a device check. A
document of another of the vendor's operating systems does not count, nor do sources of one
operating system that disagree with each other (Settled by the maintainer). Where the
family's own command reference is complete and has no such form, the refusal is a documented
unsupported case. A form a page shows only through a generic rule it states (a generic delete or
remove of a table entry or statement, applied to an object the pages show) is sent, and the family
carries a device check. The refusals left are lifted by a further page or a device check; each item
says which and counts them per family set, and "Release and migration" lists them.

## Items

### P1 — rule: "Undo", "Secrets" and "No side effects"

**Item**: `P1`, a driver-facing rule in `docs/archetypes/README.md` (three named rules), one
sentence in question 8 of `docs/proposals/README.md`, and the side-effect sweep of the router
drivers that applies them.

**Need**: the contract has no rule that a write can be undone. "Read and write reach" makes a
write stay within what its read reports, so that `set(get())` sends no write, but it does not
require that a test can return to the state it found: a capability may create an object no
member removes (a redundancy group, a zone pair, a staged image), a read may report "nothing
held" as a value its write cannot take (`BgpConfig(enabled=False, as_number=0)` for no process),
and a secret is never read, so a removed server cannot be put back. Nor does any rule stop a
write from changing a setting outside its own object: a sweep of every write member of the
eight router drivers found writes that switch on a device-wide service, activate a device-wide
profile, or reorder a list other services use, none of which any read reports.

*How a test is misled today.* A test adds a redundancy group and cannot remove it. A test
writes a DHCP server on an interface and then writes `DISABLED`; the read shows the interface
as found, while the device-wide DHCP service the first write switched on stays on.

**Proposed design**: three bullets added to "Driver-facing rules" of `docs/archetypes/README.md`,
after "Named statistic", and the count in the section's first sentence raised from twelve to
fifteen. They read:

- **Undo.** Each thing a capability manages has its own read, its own write, and its own way to take
  it away again: a removal member, or writing the found value back through the same write. What a
  test creates, a member or a stated value removes. `set(get())` restores every found state,
  "nothing held" included: where "nothing held" is a state of its own, the read returns `None` for
  it and the write accepts `None` to return to it (`FlowExport.get_flow_export` /
  `set_flow_export(None)`). Where a restore would lose something, in this order: fix the record so
  that the read carries it; if that is not possible, refuse the write before it starts
  (`NatRules.set_uplink_translation`); state the loss on the member only where the device itself
  imposes it, or where nothing is hidden. A member's way to take its effect away takes away
  everything the write put inside the write's own object to make it work: a policy the write bound
  for the object, a value it set beside the one the record holds. Such a leftover is never a setting
  of its own. A setting something else on the device can depend on is not inside the object: it is a
  thing of its own ("No side effects").
- **Secrets.** A read returns a secret in the form the device gives it, as a `Secret` tagged
  with its `SecretForm`: `CLEAR` (the secret itself), `DEVICE_STORED` (the device's own stored
  text, valid for writing back to the device it was read from), or `UNREADABLE` (the read gives
  no form a write can take). A family reads `DEVICE_STORED` only where its documented command
  syntax has an input form for stored text (a keyword or a type marker); a stored or masked form
  with no documented input form reads `UNREADABLE`. A write accepts the clear or the
  device-stored form; an `UNREADABLE` secret carries no text and is malformed on a write
  (`ValueError`). The secret stays out of `repr` and out of every error ("Error text"). A write
  that would replace a held secret the read gives as `UNREADABLE` without the caller supplying
  it is refused per value ("Undo").
- **No side effects.**
  1. A write changes only what its own read reports. It changes no other setting of the device
     as a side effect, whether device-wide or not.
  2. A setting that a write depends on is a thing of its own. It has its own read, its own
     write, and its own way to take it away again: a removal member, or writing the found value
     back where the setting only has values and cannot be absent.
  3. A write whose prerequisite is not met is refused before it starts, naming the setting and
     the member that writes it. The driver never sets the prerequisite itself.

  Whether a setting is a thing of its own is decided by one test: can anything else on the
  device depend on it? A setting inside the write's own object that nothing else uses is a
  leftover, taken away by the member's removal or restoring write ("Undo"). A shared or
  device-wide setting (a service switch, a profile active for the whole device, a mark other
  rules rely on, a list other services read) is a thing of its own. The refusal of sentence 3 is
  a per-value refusal (`NotSupportedError`), as `AaaClient.add_server` refuses an entry that
  does not match the login accounting switch. Where the family has no cited form for the
  setting's own write, the dependent write is refused while the prerequisite is not met, and the
  setting's member is a `GAPS.md` entry for that family. A write that would send nothing, because
  the device already holds exactly what it states, is not refused for an unmet prerequisite: the
  found value of a dependent written back while its prerequisite is off sends no write.

  A removal this proposal adds or changes (a removal member, or a write of `None` that removes an
  object) is refused per value while the object holds settings neither the capability's reads nor
  another member's read report, naming them: the removal could not be undone. An object a test
  created through the contract never holds such settings.

One sentence is added to question 8 ("Every write verifiable") of `docs/proposals/README.md`,
after "no driver could ever show that it worked.", so that the review questions carry "No side
effects":

> A write changes nothing its paired read does not show; a setting it depends on has its own
> read and write, and the write refuses while that prerequisite is not met
> (`docs/archetypes/README.md`, "No side effects").

**Whom the rules bind.** The three principles bind every write of the managed router from
0.14.0: the members 0.14.0 adds, the members not yet released, and the write members of every
capability `ManagedRouterDevice` composes, released ones included, which this proposal brings
under them (P2 to P14, and the side-effect table below). The specific refusal of a removal while
the object holds settings its record does not report (above) binds the removals this proposal
adds or changes. The managed-router removals it does not touch keep today's stated behaviour
this cycle: `FirewallZones.remove_zone_interface` and `remove_zone_network`,
`LinkAggregation.remove_group`, `ReachabilityProbe.remove_probe` and `AaaClient.remove_server`
(as the maintainer settled on 2026-12-11). A released member of a capability only the SD-WAN
appliance, the managed switch or the CPE gateway compose keeps the behaviour its docstring states
until that archetype's pass brings it under the rules (Out of scope); a member shared with the
router is brought under them here.

**How the new rules relate to the rules they touch.**

- *"Read and write reach".* "No side effects" sentence 1 extends it beyond the object: "Read and
  write reach" keeps a write within the parameters its read reports of the object it writes;
  sentence 1 keeps it within what its read reports of the whole device. "Undo" adds to its
  consequence that `set(get())` sends no write: the found value written back restores the found
  state. One clause is narrowed: "Read and write reach" says that removing a reported object
  removes it whole, its neutral parameters included. For the removals this proposal adds or
  changes, an object holding a setting no read reports is refused instead (above), because the
  removal could not be undone; the clause stays for the managed-router removals named under
  "Whom the rules bind" this cycle, and for the removals of the deferred archetypes until their
  pass.
- *"One device setting has one writer"* (question 11 *Orthogonal*, question 12 *One device
  list*). "No side effects" sentence 2 makes it hold for prerequisites: a setting a write
  depends on gets one writer, its own member, and the dependent write stops writing it.
- *"Reads back"* already says a write sets nothing its paired read does not report; sentence 1
  applies the same to settings outside the record.
- *"Error text"* already keeps a secret out of every error; "Secrets" adds `repr` and the tagged
  form, and replaces the released "secret is never read" of `AaaServerConfig` (P10).
- *"Write outcome"*: the refusal of sentence 3 is raised before any write, as the three
  statements every member follows require; a check that needs a value read from the device
  follows that read ("Caller error").

**The side-effect sweep.** Every write member of every capability module of the eight router
reference drivers was swept: the commands or request bodies each sends were listed and every
command naming a setting outside the record's own object was read in the driver. The sweep's
limit: a command built in a helper shared across modules was seen only where the module passes
it as a literal. Every case found is brought under the rules in this cycle, sorted by the test above
(can anything else on the device depend on the setting?):

| Case | Families | Write | Setting | Sort | Treatment |
| --- | --- | --- | --- | --- | --- |
| DHCP service switch | 2 of 8 | `InterfaceDhcp.set_interface_dhcp` (server, relay) | the device-wide DHCP service, switched on, never off | own thing | P6: its own read and write; the dependent write refused while it is off |
| Gateway exclusion | 2 of 8 | `InterfaceDhcp.set_interface_dhcp` (server, pool created) | a global excluded range holding the pool's gateway, never removed | judgement: a reserved range of the pool | P6: reported as a reserved range, written only when listed, removed by `DISABLED` |
| Pool-scoped gateway exclusion | 1 of 8 | `InterfaceDhcp.set_interface_dhcp` (server) | an excluded address inside the pool | leftover | P6: reported as a reserved range, removed with the pool |
| AAA model | 1 of 8 | the three `OperatorLogin` writes | the device-wide AAA model | own thing | P8: its own read and write; the order writes refused while it is off |
| Zone firewall activation | 1 of 8 | `FirewallZones.add_zone`, `set_zone_defaults`, `set_forwarding` | the zone firewall activated for the whole device | own thing | P5: its own read and write; the dependent writes refused while it is off |
| Zone pair as one object | 1 of 8 | `FirewallZones.set_forwarding` on a pair with no policy | the opposite direction of the pair, which the read reports | device-imposed | P5: the opposite direction's treatment carried across; stated |
| Service administrative state | 1 of 8 | `RoutedInterfaces.set_interface(enabled=True)` | the administrative state of the service the interface belongs to, which its other interfaces share | own thing | P3: its own read and write; the interface write refused while the service is down |
| Physical port administrative state | 1 of 8 | `RoutedInterfaces.set_interface(enabled=True)` on a sub-interface | the physical interface's `disable`, which enables its other sub-interfaces too | own thing, already written by its own record | `set_interface` on the physical interface's own record writes it; the sub-interface write refused while the physical interface is disabled, naming that record. No new member |
| Flow export record fields | 1 of 8 | `FlowExport.set_flow_export(config)` | device-wide export record fields switched on, left on by `None` | judgement: nothing but the export uses them | leftover: `set_flow_export(None)` returns them to the device's documented default; stated on the member |
| Flow export collector port and source | 1 of 8 | `FlowExport.set_flow_export(None)` | the port and source address an earlier write set, left behind | leftover | `None` takes them away |
| Per-uplink 1:1 NAT enable | 1 of 8 | `NatRules.set_one_to_one_rules` | a per-interface switch that every 1:1 mapping on the uplink relies on, never removed | judgement: own thing | P14: its own read and write; the rule write refused while a rule's uplink lacks it |
| Inside and outside NAT marks | 1 of 8 | `NatRules.set_outbound_rules` | per-interface inside and outside marks other NAT rules rely on, never removed | own thing | P14: their own read and write; the rule write refused while a mark it needs is missing |
| Static translations on the NAT marks | 1 of 8 | `NatRules.set_one_to_one_rules`, `set_one_to_many_rules`, `set_port_forwarding_rules` | the inside and outside marks the static translations rely on | own thing (the marks above) | P14: the rule writes refused while a mark they need is missing, naming `set_nat_interface_marks` |
| Shared router ID | 1 of 8 | `Ospf.set_ospf_config(router_id)` | a device-wide router ID both protocols read, held in neither protocol's context | own thing, reported | P7: both capabilities report and write it, a write through one refused while the other's process is held; `get_device_router_id` reports it too (on 4 more families BGP only falls back to a device-wide ID, which no write of this contract sets: P7's per-family table) |
| Accounting audit flags | 1 of 8 | `OperatorLogin.set_accounting` | three audit flags of the accounting slot, switched on, left on | judgement: nothing but the slot's accounting uses them | leftover: `set_accounting([])`, and a write that leaves the slot's server out, return them to the documented default; stated on the member |
| Remote-login authentication mode | 1 of 8 | `OperatorLogin.set_login_order` | the authentication mode of every remote-login line | own thing | P8: its own read and write; the order write refused while a line does not use the login order |
| Shared RADIUS order | 1 of 8 | `OperatorLogin.set_login_order` | the order of the RADIUS server list every RADIUS-using service of the device reads | own thing | P10: its own read and write on `AaaClient`; the order write refused while the server order does not hold its servers in the order given |
| Login use of the RADIUS servers | 1 of 8 | `OperatorLogin.set_login_order` | the login service flag on each named server, and the device's switch for RADIUS logins | judgement: nothing but logins uses them | leftover of the login order: an order that leaves the server out takes them away (P8) |
| SNMP agent switched on by its first community | 1 of 8 | `SnmpAgent.set_communities` | the agent's running state (`ManagementServices`) | device-imposed | stated on the member (P10); whether `[]` switches it off is a device check |
| Uplink policy binding | 7 of 8 | `TrafficShaping.set_uplink_bandwidth` | the shaping-rule policy or filter bound to the uplink for the limit, left bound after a limit of `0` | judgement: the shaping rules and the limit share it | P12: removed when neither the rules nor a limit hold anything that needs it |
| Configuration saved on image activation | 1 of 8 | `DeviceLifecycle.activate_image`, `rollback_image` | the whole running configuration saved to startup | stated | stated on both members (P11); not fixed this cycle |
| Accounting destination removed with its server | 1 of 8 | `AaaClient.remove_server` | the accounting destination at the server's address, which `OperatorLogin.get_accounting` reports | stated | stated on the member (P10); not fixed this cycle |

Three capabilities whose contract reads as fully undoable are not so on every family as the
drivers stand: the uplink limits (the binding above), outbound and one-to-one NAT on one family
each (the NAT settings above), and flow export on two families (above; a third refuses the
capability). At sweep depth, these router capabilities need no change: `NtpConfig` and
`SyslogConfig` (a list replace), `PortLink` (the found configuration written back),
`ReachabilityProbe` (`remove_probe`) and `LinkAggregation` (`remove_group`, with an identifier
the caller chooses on all 8); the actions of `DhcpClient`, `PcapCapture` and `WanSession` showed
no side effect. The cases whose sort is a judgement are listed under "Choices made by
the author".

**Mechanism**: extend
The rules change no signature. Each item below applies them to the members it changes; the
side-effect treatments narrow what the released router-composed writes may do, effective at
once, and are recorded under *Breaking for driver authors*, as the narrowings of P7 of the
unambiguous-members proposal were recorded under `extend`. Nothing is deprecated: a
narrowing has no old form a caller could keep. No lower rung fits: a driver-only fix would leave
the next driver free to write a side effect, and the docstrings would still promise nothing.

**Placement**: promote (maintainer change) — `docs/archetypes/README.md`, "Driver-facing rules";
`docs/proposals/README.md`, question 8; the docstrings of the members the side-effect table names,
where their refusal or statement is a sentence of the contract (`RoutedInterfaces.set_interface`,
`NatRules.set_one_to_one_rules` and `set_outbound_rules`, `OperatorLogin.set_login_order` and
`set_accounting`, `FlowExport.set_flow_export`); the rest is in P3, P5, P6, P7, P8, P10, P11, P12
and P14.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): no member of its own; the rules bind every member the other items
place.

**Affected**: `docs/archetypes/README.md` and `docs/proposals/README.md`; every reference driver
of the managed router, through the write members it implements; the switch, appliance and CPE
gateway drivers through the shared members the items change. *Breaking for driver authors*: a driver
that set a prerequisite or left a leftover stops, per the table.

**Neutrality evidence**: the rules are family-neutral. The sweep's cases, per family:

| Case | Family and form |
| --- | --- |
| DHCP service switch | Comware 7 and VRP, `dhcp enable`; its `undo dhcp enable` cited on both (03-DHCP commands; CR Issue 15 §9.3.19, where it deletes all DHCP configuration of the device) |
| Gateway exclusion | IOS-XE and OneOS6, `ip dhcp excluded-address <gateway>`; its `no` form cited on both |
| Pool-scoped exclusion | Comware 7, `forbidden-ip` in the pool view |
| AAA model | IOS-XE, `aaa new-model`; `no aaa new-model` documented as "not recommended", the device prompting "Changing configuration back to no aaa new-model is not supported" |
| Zone firewall activation | OneOS6, `ip firewall <profile>` and `ipv6 firewall <profile>` at the top level; `no ip firewall`, `no ipv6 firewall` cited (DB Ed. 17.1 §11.1.3.1.2 p.1972) |
| Zone pair as one object | VRP, `firewall interzone`, one object for both directions |
| Service administrative state | SR OS, the IES or VPRN service `admin-state enable` |
| Physical port | Junos OS, `disable` on the physical interface |
| Flow export record fields | RouterOS, `/ip/traffic-flow/ipfix` record toggles, `set <field>=no`; "All fields are on by default" (RouterOS Manual 7.26) |
| Collector port and source | FortiOS, `collector-port`, `source-ip`, defaults `2055` and `0.0.0.0` (FortiOS 7.2.0 CLI Reference, `config system netflow`) |
| 1:1 NAT interface switch | Comware 7, `nat static enable` on the interface; `undo nat static enable` cited (NAT commands) |
| Inside and outside marks | IOS-XE, `ip nat inside`, `ip nat outside`; `no ip nat { inside \| outside }` cited (IP Addressing Services Command Reference [4000 Series ISRs]) |
| Static translations on the marks | IOS-XE, the static-translation task marks `ip nat inside` (step 6) and `ip nat outside` (step 10) (IP Addressing Configuration Guide, Cisco IOS XE 17.x, "Configuring NAT for IP Address Conservation") |
| Shared router ID | Junos OS, `routing-options router-id`; SR OS, the `router "Base"` `router-id`, which "is used by both OSPF and BGP" where the protocol holds none of its own (Router Configuration Guide 24.10.R1) |
| Accounting audit flags | FortiOS, `login-audit`, `config-change-audit`, `cli-cmd-audit` (each "default enable" in its cited reference) |
| Remote-login mode | Comware 7, `authentication-mode scheme` in `line class vty` and each overriding `line vty` view |
| Shared RADIUS order, login use | RouterOS, the `/radius` order, the `login` service of each entry, `/user aaa use-radius` |
| SNMP agent | IOS-XE, "the first snmp-server command that you enter enables the supported versions of SNMP" |
| Uplink policy binding | IOS-XE, Comware 7, VRP, OneOS6, Junos OS, SR OS and RouterOS; FortiOS writes the two bandwidth fields only |
| Configuration saved on activation | IOS-XE, `write memory` after the boot lines |
| Accounting destination | Junos OS, `system accounting destination` |

### P2 — model `StaticRoute` and capability `StaticRoutes`: one record per next hop

**Item**: `P2`, model (`StaticRoute`, released) and capability protocol (`StaticRoutes`,
released; `remove_static_route` gets a key form and its name form is deprecated).

**Need**: `StaticRoute` states one route by a name and one next-hop address. A route a device
holds with several next hops, or with an interface as its next hop, cannot be stated, so
`list_static_routes` raises for it and a test cannot read, write back or restore the device's
static routes once such a route is held. The name is the handle, yet on several families the
name is per route while the next hops are per entry, and on others there is no name field at
all. The distance is not in the record, so a route found with a distance of 250 comes back at
the default after a restore, and two paths to one destination with different distances cannot
be told apart. `RoutingRead` reports the routing table, not the configuration; no other
capability writes static routes.

*How a test is misled today.* A test reads the routes, adds a backup path with a higher
distance, and restores by writing the found routes back: the read raised before the test began
on any device that already held a route with two next hops, and on the others the backup path
cannot be written.

**Proposed design**:
```python
@dataclass(kw_only=True)
class StaticRoute:
    """One static route entry: a destination and one next hop."""

    destination_cidr: str
    gateway: str | None      # the next-hop address; None = the entry names none
    interface: str | None    # the exit interface; None = the entry names none
    vrf: str | None = None   # the routing instance; None = the main table
    name: str | None = None  # a label; None = the entry holds none
    probe: str | None = None  # the ReachabilityProbe probe this next hop follows; None = none
    distance: int | None = None  # the device's own scale; None = none configured


# StaticRoutes, during the period
def add_static_route(self, route: StaticRoute) -> None: ...
def remove_static_route(
    self,
    name: str | None = None,
    vrf: str | None = None,
    *,
    destination_cidr: str | None = None,
    gateway: str | None = ...,
    interface: str | None = ...,
) -> None: ...
def list_static_routes(self) -> list[StaticRoute]: ...

# StaticRoutes, at removal of the name form
def remove_static_route(
    self, *, destination_cidr: str, gateway: str | None, interface: str | None, vrf: str | None
) -> None: ...
```

*The record.* A `StaticRoute` is one entry: one destination and one next hop. The next hop is
an address (`gateway`), an interface (`interface`), or both, the address then reached through
that interface. At least one of the two is given: both `None` is malformed (`ValueError`) in
every family. `gateway` is an address of the destination's address family (another family is
a `ValueError`, as today). Both fields are required, with no default: the caller states both
parts of the next hop, `None` included. The record is keyword-only (`kw_only=True`).

- `name` is a label, not a key. `None` means the entry holds no name: the family's name,
  description or comment field is empty, or the family has none. A family with no such field
  reads `None` and refuses a non-`None` name per value. The unreleased rule that a family with no
  name field takes the destination prefix as the name, and that an empty field reads as the
  prefix, goes: an empty field reads `None` and a write of `None` leaves the field empty.
- `distance` is the administrative distance configured on the entry, in the family's own scale
  as its documentation states it (the driver's docstring names the scale and the source).
  `None` means none is configured on the entry and the device default applies, except on the
  released switch family that holds a preference per route and one per next hop, where until its
  switch pass `None` is also read where only a per-route preference is held, which then applies
  (its `lossy:` line and `GAPS.md` entry). It is never
  scaled to a neutral range. A family whose entry holds no distance reads `None` and refuses a
  non-`None` one per value. Where a family holds two such settings (a distance and a priority, or a
  cost and a preference flag), `distance` is the one its documentation names the administrative
  distance; the other is a `GAPS.md` entry for that family. Where a family holds a preference per
  route and one per next hop, both named so by its documentation (1 router family), `distance` is
  the per-next-hop one, the only one a record per next hop states: the driver never picks between
  them. On that managed-router family, whose driver of the member is new in 0.14.0, a held per-route
  preference is an entry the read cannot state, so the read raises naming it, as for the other
  entries it cannot state (*`list_static_routes`* below); the write never writes one, and the
  per-route setting is a `GAPS.md` entry for that family. The released switch family of the same
  operating system keeps its released reading: the route is listed and the per-route preference
  is not reported, a loss its driver states in a `lossy:` line, with a `GAPS.md` entry lifted in
  the switch pass.
- `vrf` and `probe` keep their meaning; `probe` is the probe this next hop follows.
- `interface` is reported wherever the entry holds one, also where the family stores the
  interface the gateway lies behind. A family whose entry always names an exit interface reads
  it on every entry and refuses `interface=None` per value: the entry could not read back
  without one.

*Identity.* An entry is identified by `(vrf, destination_cidr, gateway, interface)`
(`docs/proposals/README.md`, question 12, *Identity*), addresses and prefixes compared by
value ("Reads back"). On a family that holds one device entry per next hop it is that entry's
key; on a family that holds one route object with a list of next hops it is the next hop's key
within the route. The raise for "two routes that share one `(vrf, name)`" and the raise for
"several next hops" go: every next hop the device holds is one record. Where the device holds
two entries of one key (a family whose own key is a number it assigns), the read raises naming
them ("Ambiguous object"), and a removal by the key removes every one ("Where two or more held
objects answer to the key itself").

*`add_static_route`* creates the entry `route` states, or updates its non-key fields (`name`,
`probe`, `distance`) in place where the entry is held. Changing a next hop is a removal and an
add. On a family that holds a field per route rather than per next hop (a name, a distance),
a write that would give one entry a value its sibling entries of the same route do not hold is
refused per value (`NotSupportedError`), naming the siblings: the write would change what the
read reports for them. On a family whose route object holds a list of next hops, the write adds
the next hop to the route object, creating the object where none is held. The sentences on the
overlay's default route, on `vrf` and `probe` that the device does not hold (`KeyError` from
the driver's own read), on a destination with host bits set (`ValueError`) and on the failure
outcome stay; the overlay's default route keeps its reserved name.

*`remove_static_route`*, key form: `destination_cidr`, `gateway` and `interface` given, `vrf`
given or `None` for the main table, removes the entry of that key. `gateway` and `interface`
are passed explicitly in the key form, `None` meaning the entry names none: the protocol
declares the default `...` only so that the name form stays callable (as
`GatewayRedundancy.get_group` declares one), and omitting either in the key form is a
`ValueError`. Raises `KeyError` where no entry answers. On a family whose route object holds a
list of next hops, removing the last next hop removes the route object. The removal is refused
per value while the entry holds a setting the record does not report (P1, "No side effects"),
naming it.

*`remove_static_route`*, name form (deprecated): `name` given, `destination_cidr` `None`,
`gateway` and `interface` omitted (given with `name`, a `ValueError`). It selects, on the
pattern of `LinkAggregation.remove_group`, the entry whose `name` is *name* in *vrf*: `KeyError`
where none answers, and refused per value (`NotSupportedError`, naming the entries, nothing
removed) where two or more answer ("Nothing picked"), since a name is a label. On a family with
no name field no entry answers to a name. The driver warns (`DeprecationWarning`, attributed to
the caller's line) when the name form is used; nothing in `testprotocols` warns. A consumer
that runs with warnings as errors migrates the call before it upgrades, or filters this
`DeprecationWarning` for the period. Exactly one of `name` and `destination_cidr` is given
(`ValueError` otherwise).

*`list_static_routes`* reports every entry the device holds, of every instance, one record per
next hop, in no particular order. An entry it cannot state still raises naming it, as today: a
discard or blackhole entry, a next hop learned from DHCP, a next hop in another routing
instance. No released read newly raises for the new fields: the raise for a held per-route
preference (the `distance` bullet above) applies only on the managed-router family, whose driver
of the member is new in 0.14.0. Where the family's cited
pages do not show the distance or the interface next hop but the driver's parse already carries it,
the read reports it, with an `unverified:` mark on the driver's line; a write of such a value is
refused per value until the page shows its form. Where a family's driver does not parse the value
yet, it parses it from the output its read already fetches and reports it the same way, with
`unverified:` where no cited page shows the field. A family whose read output cannot carry the
value is brought to the maintainer before the `feat!:` PR is opened; its read never reports
`None` for a value it did not read (Settled by the maintainer; Device checks). An entry the
read refuses today for an interface next hop is still refused, as today, until the page arrives. The
record states the next hop and the distance; nothing else of the entry becomes a key.

**Mechanism**: deprecate
`remove_static_route(name)` is a released member whose selector changes from the name to the
key: the name form stays declared for the period, deprecated, and a key form is added (rung 5,
`deprecate`, as `LinkAggregation.remove_group`). The record itself breaks in 0.14.0 with no
period: this is a stated departure from the deprecation period of rung 5, the maintainer's
decision of 2026-12-11. The reason: `next_hop: str` and "the name is the handle" are released
since 0.1.0, and no released call may keep working with a changed meaning. Re-adding a held name
with another next hop used to update the route in place; under one record per next hop it would
add a second path, silently. Neither form can be kept beside the other for a period (one route
would have two identities at once), and a warning would be ignored where warnings are ignored.
So the record changes such that every released way of building a `StaticRoute` fails at once:
the record is keyword-only (a positional construction raises `TypeError`) and `next_hop` is
renamed `gateway` (a construction or read naming `next_hop` raises; the name `gateway`, the
vocabulary of `RouteEntry`, is the maintainer's decision of 2026-12-11). The departure is recorded
beside the earlier ones in `docs/architecture/precise-types-design.md` (the paragraph dated
2026-12-10) and as a *Breaking* changelog row with the migration below. No lower rung fits: a
defaulted field cannot change the key, and a second record type would leave the released one
unable to state the routes the device holds.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance` (`StaticRoute`),
`testprotocols.static_routes`; a dated delta in
`docs/architecture/static-routes-protocol-design.md`; a `DEPRECATIONS.md` row for the name form; the
departure in `docs/architecture/precise-types-design.md`; `GAPS.md` entries (Release and migration).

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): the key form of `remove_static_route` and the changed `StaticRoute`,
`add_static_route` and `list_static_routes`: core (8 of 8, every trigger family among them).

**Affected**: `StaticRoutes`, composed by the managed router (8 families), the SD-WAN appliance
(5) and the managed switch (7). Every driver changes its read and write to one record per next
hop and adds the key form. Released in 0.13.0: `StaticRoutes`, `StaticRoute` with `name`,
`destination_cidr` and `next_hop`, `remove_static_route(name)` and the name as the handle; new
in 0.14.0 and changed freely: `vrf`, `probe`, the second argument of `remove_static_route`, the
prefix-as-name rule and the "several next hops" raise. `testoperations` holds no operation over
static routes. Counts, from the reference corpus, router families: several next hops are
statable on 8 of 8. The distance: its form is cited on 8 of 8, so it is read and written on all 8;
the drivers of 3 parse it today, and the drivers of the other 5 add the parse from the output
their read already fetches (whether that output carries it is a device check). On 1 family the
entry holds a second setting, a priority, which is a `GAPS.md` entry; on 1 a per-next-hop
preference sits beside the per-route one: `distance` is the per-next-hop one, and a held
per-route preference makes the read raise naming the entry (a `GAPS.md` entry). The released
switch family that runs the same operating system keeps its released reading: the route is listed
and the per-route preference is not reported, a `lossy:` line and a `GAPS.md` entry lifted in the
switch pass. The interface
next hop: cited on 6 of 8 (on 2 of them an interface alone only on a point-to-point interface, with
an address on a broadcast one), so it is read and written there; on the other 2 the read refuses
such an entry, as today, until a page shows the form. The `GAPS.md` entry of 2026-12-09 on several
next hops and an interface next hop closes, narrowed on those 2 to that remainder (Release and
migration). On the appliance and switch families the new identity and the key form are implemented
in full; `distance` and the interface next hop on the same terms (cited on 1 appliance family for
the distance; cited on 1 switch family for the interface next hop; carried by the driver's parse, or
`unverified:`, on others), and the rest are listed for their archetype's pass.

**Neutrality evidence**: how each family holds several next hops of one destination, and where
the name, the distance, the probe and an interface next hop sit:

| Family | Shape | Name sits | Distance | Probe | Interface next hop |
| --- | --- | --- | --- | --- | --- |
| IOS-XE | one line per next hop (`ip route [vrf v] p m <nh>`) | `name` on the line | positional `[distance]`, 1 to 255, default 1 (IP Routing: Protocol-Independent Command Reference [IOS XE 17]) | `track <n>` on the line | `{ ip-address \| interface-type interface-number [ip-address] }`, cited (same reference) |
| Comware 7 | one line per next hop (`ip route-static … <nh>`) | `description` | `preference`, default 60 (02-Static routing commands) | `track <n>` on the line | an output interface, cited; alone only on a point-to-point interface, with a next hop on a broadcast one |
| VRP | one line per next hop | `description` | `preference`, default 60 (CR Issue 15 §10.1.4) | `track nqa <admin> <test>` on the line | `interface-type interface-number [ nexthop-address ]`, cited; alone only on a point-to-point interface |
| OneOS6 | one line per next hop, ties broken by configuration order (Data Book Ed. 17.1) | `name` | `[<distance>]`, cited, also as a trailing number in the entered examples | `track <obj-id>` on the line; the syntax line puts `name` after `track`, an example before it (a device check) | `<interface> [<gateway>]`, cited (print form `unverified:`; `vrf`, `permanent`, `name` and `track` cited as entered) |
| Junos OS | one `static route <prefix>` with `next-hop [a b]` | `description` per route, not per next hop | `preference` per route and `qualified-next-hop <nh> preference` per next hop, default 5 (CLI Reference, `static (Routing Options)`, `qualified-next-hop (Static Routes)`, `preference (Routing Options)`); `distance` is the `qualified-next-hop` one, a held per-route `preference` raises on read | a separate `rpm-tracking route <prefix> next-hop <nh>` object, per next hop | `next-hop <interface>`; refused on read today |
| SR OS | `static-routes route <p>` with `next-hop <nh>` entries | `description` per next hop | `preference`, 1 to 255, default 5, "Priority of this static route over the routes from different sources" (MD-CLI Command Reference 24.10.R1); "The lower the preference value the more preferred the route is considered" (Classic CLI Command Reference Guide, Release 24.10.R1, Edition 01) | none on the route (refused) | `interface "<name>"` under the route, cited (same reference) |
| FortiOS | one `router static` entry per gateway, keyed by a sequence number the device assigns | `comment` | `distance`, "Administrative distance", 1 to 255, default 10; a second setting, `priority`, "Administrative priority", default 1, a `GAPS.md` entry (FortiOS 7.2.0 CLI Reference, `config router static`) | none (refused) | `device`, cited; derived by the driver today and not reported |
| RouterOS | one `/ip route` entry per `.id` the device assigns | `comment` | `distance`, default 1 for a static route (RouterOS Manual 7.26, IP Routing) | none (refused) | form not in the cited pages; whether one `gateway` value holds several next hops is a device check (the manual shows several next hops as several entries) |
| Catalyst SD-WAN (appliance) | one entry per destination with a `nextHop[]` list | none | `distance` per next hop, `unverified:` (SDK models) | per next hop (`nextHopWithTracker`) | refused on read |
| Prisma SD-WAN (appliance) | a route with `nexthops[]` | `name` per route | `admin_distance` per next hop, cited | a route-level flag (refused) | not stated |
| FortiGate (appliance) | one entry per sequence number | `comment` | `distance` and `priority` carried, not among the cited fields: `distance` is the administrative distance, `priority` a `GAPS.md` entry | none (refused) | `device`, written as the interface holding the next hop |
| Meraki MX (appliance) | one gateway field per route object | `name` | none | none (refused) | `gatewayVlanId` exists, not carried |
| VeloCloud (appliance) | one gateway field per route entry | `description` | `cost` and `preferred`, `unverified:`: `cost` is the distance, `preferred` a `GAPS.md` entry | none | `wanInterface`, `subinterfaceId`: left out today |
| Arista EOS (switch) | one line per next hop | `name` | carried, form not in the cited pages | not stated | refused on read |
| Aruba AOS-CX (switch) | `Static_Route` per prefix with `static_nexthops` | none | not among the cited fields | refused | refused on read |
| Catalyst 9300 IOS-XE (switch) | one line per next hop | `name` | carried, not quoted | — | `ip route prefix mask {address \| interface}`, cited |
| FortiSwitch (switch) | one entry per sequence number | `comment` | "kept at the unit's defaults", not cited | — | `device` = interface holding the next hop |
| Junos OS on EX (switch) | as Junos OS | `description` per route | `preference`, `metric` carried; form not in the cited pages; the per-route `preference` not reported, in a `lossy:` line (released read, no raise) | — | refused on read |
| Meraki MS (switch) | one gateway field (`nextHopIp`) | `name` | none (preference flags have no field) | — | management next hop kept |
| UniFi (switch) | refuses every member | — | — | — | — |

The list-holding families (Junos OS on both archetypes, SR OS, Catalyst SD-WAN, Prisma SD-WAN,
Aruba AOS-CX) write one record by reading the route object and writing it back with one next hop
more or less; the name sits per route on Junos OS and per next hop on SR OS. The one-gateway
families (Meraki MX and MS, VeloCloud) hold one record per route object. That FortiOS,
FortiGate, FortiSwitch and RouterOS hold one next hop per entry is inferred from their one
`gateway` field; it is a device check.

**Migration**: old shape — `StaticRoute(name, destination_cidr, next_hop)`, the name the
handle, one route per name; new shape — one entry per next hop, keyed by
`(vrf, destination_cidr, gateway, interface)`, the name a label. *Breaking for driver authors*
and *Consumer action*, effective at once:

```python
# Before (0.13.0)
routes.add_static_route(StaticRoute("office", "192.0.2.0/24", "198.51.100.1"))
routes.add_static_route(StaticRoute("office", "192.0.2.0/24", "198.51.100.2"))  # moved the route
routes.remove_static_route("office")
for r in routes.list_static_routes():
    print(r.name, r.next_hop)

# After (0.14.0)
office = StaticRoute(
    destination_cidr="192.0.2.0/24", gateway="198.51.100.1", interface=None, name="office"
)
routes.add_static_route(office)
# moving the route is a removal and an add:
routes.remove_static_route(
    destination_cidr="192.0.2.0/24", gateway="198.51.100.1", interface=None, vrf=None
)
routes.add_static_route(dataclasses.replace(office, gateway="198.51.100.2"))
for r in routes.list_static_routes():
    print(r.name, r.gateway, r.interface, r.distance)
```

A driver reads and writes one record per next hop, reports `interface` and `distance` where its
cited pages show them or its parse carries them (with `unverified:`), implements the key form, and
keeps the name form for the period with its `DeprecationWarning`. A test that built a `StaticRoute`
positionally, read `next_hop`, or moved a route by re-adding its name, migrates as above.
*Deprecated*: the name form of `remove_static_route`, register row kind `parameter`, earliest
removal six months after 0.14.0; at removal the member takes the key alone, keyword-only, so a
positional call fails loudly.

### P3 — capability protocol `RoutedInterfaces`: `remove_interface`; an empty address; the service state

**Item**: `P3`, capability protocol (`RoutedInterfaces`, released) and model
(`RoutedInterface`, released).

**Need**: no member removes an interface. A test that creates a loopback, a sub-interface or a
VLAN interface through `set_interface` cannot remove it again. And `""` means two things: a read
reports `ip_address=""` and `subnet=""` for an interface that holds no primary address, while a
write treats `""` as "address not given" and leaves the held address in place. So a test that
finds an interface bare, gives it an address, and writes the found record back, keeps the
address. Neither the released text nor the current text states what `""` means; the write's
meaning is driver behaviour on all eight router families. On one family every routed interface
sits in a service with an administrative state of its own, which the interfaces of that service
share: `set_interface(enabled=True)` switches the service on, `enabled=False` switches only the
interface off, and the read's `enabled` is the interface's state and the service's together, so
no read reports the service and nothing switches it off again.

**Proposed design**:
```python
# RoutedInterfaces, new
def remove_interface(self, name: str) -> None: ...
def list_interface_services(self) -> list[InterfaceService] | None: ...
def set_interface_service_enabled(self, service: str, enabled: bool) -> None: ...


@dataclass(frozen=True)
class InterfaceService:
    """A service that holds routed interfaces, as RoutedInterfaces reads it."""

    name: str                    # the device's own key of the service; the key
    enabled: bool                # its administrative state
    interfaces: tuple[str, ...]  # the routed interfaces it holds, as list_interfaces names them
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| an interface the device can remove (loopback, sub-interface, VLAN interface) | `get_interface`, `list_interfaces` | `set_interface` | `remove_interface` (new) |
| a physical port's addressing and state | `get_interface` | `set_interface` | the found record written back |
| the primary address | `get_interface` | `set_interface` | `set_interface` with `ip_address=""`, `subnet=""` (new meaning) |
| secondary addresses | `get_interface` | `set_interface` | `set_interface` with `secondary_addresses=()` |
| MTU, administrative state | `get_interface` | `set_interface` | the found value written back |
| the administrative state of a service holding interfaces | `list_interface_services` (new) | `set_interface_service_enabled` (new) | the found value written back |

*An empty address.* On a write, `ip_address=""` and `subnet=""` together state that the interface
holds no primary address, and the driver removes a held one: `""` means the same in both directions.
One of the two empty and the other not is malformed (`ValueError`) in every family. A non-empty
`secondary_addresses` with an empty primary is refused per value where the family cannot hold a
secondary address without a primary. `""` is a configured address only: an address the interface
leases as a DHCP client (`DhcpClient`) is not a configured primary address and reads `""`; writing
`""` does not stop the client. A write that only changes the administrative state or the MTU passes
the held address, as `set(get())` does; the form that wrote `""` to mean "leave the address" goes.
The field stays `str` in 0.14.0; its change to `None`, "no primary address", is announced on the
deprecation path of the other empty-string fields (`DEPRECATIONS.md`, a `field` row). The removal of
a held address is sent where the family's cited pages show the form; elsewhere a write of `""` to an
interface that holds an address is refused per value (`NotSupportedError`), and a write of `""` to a
bare interface is accepted (nothing to send). The removal names the held primary address: a form
that removes every address of the interface at once is not used. Where the device requires the
secondary addresses to be deleted before the primary, a write of `""` with secondary addresses still
given is refused per value, naming them.

*`remove_interface(name)`* removes the interface *name*. Raises `KeyError` where no interface of
that name is held. A physical port, which the device cannot remove, is refused per value
(`NotSupportedError`, naming it): its way back is the found record written back. The removal is
refused per value (P1, "No side effects") while the interface holds a setting no read reports,
naming it, and while it holds one that another member's read reports, naming that member (the table
below): a test takes those away first. Objects elsewhere that only name the interface (a static
route through it) are left to the device: the device rejects the removal, which raises naming the
step, or the object goes inactive and its read still reports it. A family whose cited pages show no
removal form refuses the member (`NotSupportedError`) and is a `GAPS.md` entry; a family whose pages
show it for some kinds of interface only refuses the others per value, naming the kind. A write
rejected at any step raises naming the step; the driver puts nothing back.

*The service state.* `list_interface_services()` returns every service that holds routed
interfaces, in no particular order: its own key as the device holds it (its name), its
administrative state, and the routed interfaces it holds, which is how a test finds the service
of an interface. An interface in no service is in no entry's `interfaces`. `[]` means the device
holds no such service; `None` means the family holds its routed interfaces in no service with a
state of its own. `set_interface_service_enabled(service, enabled)` writes the state of the
service *service*, and so of every interface it holds; writing the state it reports sends no
write; a service the device does not hold raises `KeyError`. On a family that holds such
services, `RoutedInterface.enabled` is the interface's own state only, and
`set_interface(enabled=True)` is refused per value while the interface's service is down,
naming the service and `set_interface_service_enabled` (P1, "No side effects"); the interface
write no longer switches the service on. Switching a service off while its interfaces are
enabled is allowed: both are readable. A family whose cited pages do not show the setting
refuses both members (`NotSupportedError`) until it is established whether the family holds
such services; it never reads `None` for "not read". The write is sent where the cited pages
show its form, otherwise refused per value.

*A physical port's state.* On a family where a sub-interface's write would have to enable the
physical interface it sits on, which enables the physical interface's other sub-interfaces too,
the physical interface's state is written by `set_interface` on the physical interface's own
record; the sub-interface write is refused per value while the physical interface is disabled,
naming that record (P1).

*What the contract can put on an interface, and the member that takes it away:*

| On the interface | Taken away by |
| --- | --- |
| the primary address | `RoutedInterfaces.set_interface`, `ip_address=""` and `subnet=""` (above) |
| secondary addresses | `RoutedInterfaces.set_interface`, `secondary_addresses=()` with the address given |
| DHCP server or relay | `InterfaceDhcp.set_interface_dhcp`, `DhcpMode.DISABLED` (P6) |
| zone membership | `FirewallZones.remove_zone_interface` |
| OSPF participation | `Ospf.set_ospf_config` without the interface, or `set_ospf_config(None)` (P7) |
| shaping rules | `TrafficShaping.set_shaping_rules([])` |
| uplink limits | `TrafficShaping.set_uplink_bandwidth` with `0`, which also takes away the binding once no shaping rule needs it (P12) |
| a filter the driver bound | `AccessLists.set_acl` with an empty list |
| a filter bound by another hand | the unbind form of `AccessLists` (P13) |
| a redundancy group | `GatewayRedundancy.remove_group` (P4) |

**Mechanism**: extend
Three new members of a released protocol (rung 5): *Breaking for driver authors*, with the stubs
as the migration line, and one new record, `InterfaceService`. The service is a device object of
its own, so it is read as one, keyed by its own name, rather than as a field of every interface
record. The meaning of `""` on a write is a correction of behaviour the released
text never stated: the read already reports `""` for no address, and the write now agrees. It is
recorded under *Breaking for driver authors* and *Consumer action*, effective at once, since a
caller that wrote `""` to leave the address now removes it. It is a stated departure from the
rule on released defaults, the maintainer's decision of 2026-12-11, recorded beside P2 and P7 and
in `docs/architecture/precise-types-design.md` by the `feat!:` PR. The reason: `""` already means
"no address" on a read, so the write becomes its mirror; a loud form would need a new way to state
a removal on fields already on their announced path to `None`. A defaulted field cannot remove an
interface, and the `None` retype of the field keeps its own announced path, so no lower rung
fits.

**Placement**: promote (maintainer change) — `testprotocols.routed_interfaces`,
`testprotocols.models.switch_routing` (`RoutedInterface`, and the new `InterfaceService`); a
`DEPRECATIONS.md` row for the announced `None`; `GAPS.md` entries for the families that refuse.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): `remove_interface`: a documented per-method unsupported case (7 of 8;
2 of the 3 trigger families), with its `GAPS.md` entry on the family that refuses; the
interface-service pair: a documented per-method unsupported case (1 of 8; no trigger family), with
its `GAPS.md` entry on the other 7; the changed `set_interface` meaning: core, as its row is.

**Affected**: `RoutedInterfaces`, composed by the managed router (8 families) and the managed switch
(7). *Breaking for driver authors*: every driver adds `remove_interface`, or the stub
`raise NotSupportedError("interface removal")`, and the service pair or its stub
`raise NotSupportedError("interface service state")`; every driver removes the primary address on
`""` or refuses per value. Released in 0.13.0: the protocol, `RoutedInterface` with its required
`ip_address` and `subnet`; `remove_interface` is new. Counts, from the reference corpus:
`remove_interface` can be built on 7 of 8 router families: on 2 for every logical interface they
hold; on 5 for the kinds their pages show, any other kind refused per value until a page shows its
form: the loopback and the VLAN interface on 2, with the dial interface on one of them and the
routed aggregate interface and its sub-interface on the other (the Ethernet sub-interface on the
first, its form taken from another platform and release of the same operating system, a device
check; refused on the second), the loopback and the sub-interface on 1, the VLAN interface and the
loopback on 1, the bridge and the VLAN interface on 1. On 4 of these 7 the form rests in whole or in
part on a generic delete or remove rule the pages state (a device check each); on 1 of them the
request path of the removal is derived from the vendor's published automation module for the same
operating system (a device check); of the 7, 2 rest in part on another release or platform of the
same operating system or its automation module. It is refused on 1, whose own command reference says
the command has no `no` form while pages of the same operating system for other platforms disagree
with each other on it; a device check lifts it. The removal of a primary address on `""` is sent on
8 of 8 (on 2 by a generic rule, and on 1 by a line printed in knowledge-base articles of the same
operating system, a device check each). The service state: 1 of 8 holds such services; its driver
already reads the service's state (today folded into `enabled`) and writes its switch-on form, both
now cited; the other 7 refuse the pair until it is established that they hold no such services. On
the switch families the empty-address meaning is implemented in full, and `remove_interface` where
their cited pages show the removal form, otherwise refused for now. The 7 switch families refuse the
service pair until it is established whether they hold such services.

**Neutrality evidence**: every router family reads a bare interface as `ip_address=""`, `subnet=""`,
and every one treats `""` on a write as "not given" today. Primary-address removal: cited on OneOS6
("To delete an address, use the no form"), Junos OS (`delete`, "removes a statement and everything
below it"), SR OS (MD-CLI `delete` of a list entry), RouterOS (`DELETE /rest/ip/address/<.id>`) and
IOS-XE (`no ip address ip-address mask`, IP Addressing Services Command Reference [4000 Series
ISRs]); on Comware 7 and VRP as `undo ip address <address> <mask>`, where a bare `undo ip address`
removes every address of the interface (02-IP addressing commands; CR Issue 15 §9.1.2, which also
has the secondary addresses removed before the primary); on FortiOS by `unset`, which
returns `ip` to its default `0.0.0.0 0.0.0.0` (FortiOS 7.2.0 CLI Reference), printed as `unset ip`
in FortiGate knowledge-base articles, which show it failing while the address is referenced (a BFD
neighbour, an OSPF interface, a `source-ip` setting). Interface removal:
cited on Junos OS and SR OS (the generic `delete`; SR OS interfaces are all logical, so no
physical-port refusal applies there, and each sits in an IES or VPRN service whose `admin-state`
takes `enable` and `disable`, default `disable`, MD-CLI Command Reference 24.10.R1); on Comware 7
(`undo interface loopback`, `undo interface vlan-interface`) and VRP (`undo interface loopback`,
`undo interface vlanif`, `undo interface dialer <number>`, NetEngine AR600-AR6300 V300R019 Command
Reference Issue 15 §6.20.11, §7.3.22, §8.1.25, whose notice warns that the device may reset when
a dial interface is removed while dial-on-demand is active, so its removal waits until those
settings are gone, as the general refusal requires); on Comware 7 also
`undo interface route-aggregation { <n> | <n>.<s> }` (Ethernet link aggregation commands,
MSR610-3600), with no Ethernet sub-interface removal; on VRP also the Ethernet sub-interface,
`undo interface <type> <n>.<m>` ("Sub-interfaces can be deleted", S9300 and S9300X V200R024C00
Command Reference, a switch platform of the same operating system; the page names the product, not
the operating system); on OneOS6 (`no interface loopback`;
a sub-interface by the sentence "To delete a VLAN interface, use the no form of the command", Data
Book Ed. 17.1); on FortiOS (a VLAN interface by a printed `delete`, a loopback by the generic
`delete <table_row>`, FortiOS 7.2.0 CLI Reference, the printed `delete lo1` of a FortiProxy article
not counted, another operating system; the REST paths
`DELETE /api/v2/cmdb/system/interface/<name>` derived from the vendor's published automation module,
the Fortinet Ansible collection's system-interface module, FortiOS 6.0.0 to 7.4.0); on RouterOS by
the generic `remove` of the per-type menus `/interface/bridge` and `/interface/vlan`, `/interface`
itself having none, `/interface/vlan/remove` printed (RouterOS Manual 7.26). On IOS-XE the Interface
and Hardware Component Command Reference [4000 Series ISRs] says the command has no `no` form except
on one platform; pages of the same operating system for other platforms disagree: the Catalyst
SD-WAN Qualified Command Reference (17.2.1v-17.15.1a) prints `no interface` for a sub-interface, the
Catalyst 9300 pages of IOS XE 17.17.x print `no interface vlan` on one page and say "You can not use
the "no" form of this command" on another. A leased address reads `""` on RouterOS.

What takes each thing away today, per router family (`—`: the capability is refused):

| On the interface | IOS-XE | Comware 7 | VRP | OneOS6 | Junos OS | SR OS | FortiOS | RouterOS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| secondary addresses | empty set | same | same | same | same | same | same | same |
| DHCP server or relay | `DISABLED` | same | same | same | same | same | same | same |
| zone membership | `remove_zone_interface` | same | same | same | same | — | same | same |
| OSPF participation | `set_ospf_config` without it | same | same | same | same | same | same | same |
| shaping rules | `[]` deletes the driver's classes; the empty policy stays bound | `[]`, the empty policy re-applied | `[]`, the empty policy re-applied | `[]` | `[]` | `[]` | `[]` | `[]` |
| uplink limits | `0`; the output policy stays bound | `0`; the outbound policy stays | `0`; the outbound policy stays | `0`; the output policy stays | `0`; the output filter stays | `0`; the egress filter stays | `0` ("0 means unlimited") | `0`; mark rule and queues kept |
| a filter the driver bound | `set_acl([])` | same | same | same | same | same | `[]` removes the driver's policy block | `[]` deletes the jump and the chain |
| a redundancy group | new (P4) | new | new | new | new | new | new | new |
| a filter bound by another hand | today `set_acl([])` unbinds it | today `set_acl([])` unbinds it | left bound | left bound (inferred) | not stated | only marked entries deleted | no binding object | no binding object |

The shaping-rule and uplink-limit rows become "taken away" on every family with P12; the last
row becomes P13's unbind form on the six families with a list object.

**Migration**: old shape — `""` on a write leaves the address; no interface removal; new shape —
`""` removes the primary address, `remove_interface` removes a removable interface.
*Breaking for driver authors*: implement the members, or the stubs and the per-value refusal.
*Consumer action*: a test that wrote `""` to change only the administrative state or the MTU
passes the held address (write back the found record with the change); on the family with
services, a test switches the service on with `set_interface_service_enabled` before it enables
an interface in it.

### P4 — capability protocol `GatewayRedundancy`: `remove_group`; virtual addresses, priority, preemption

**Item**: `P4`, capability protocol (`GatewayRedundancy`, released) and model
(`RedundancyGroup`, released; three required keyword-only fields).

**Need**: no member removes a redundancy group, so a group a test creates stays. The record
holds one virtual address, and a group holding several reads back with its first: writing it
back drops the others. The priority is not in the record: the driver maps the role to a number
of its own (above or below the default of 100), so a group found at 150 comes back at the
driver's number after a role round trip, and two members at 150 and 120 both read `PRIMARY`
with nothing to tell them apart. Preemption is not in the record either, and the families'
defaults differ: documented on by default on five router families, off on one, and not stated on
two.

**Proposed design**:
```python
from dataclasses import dataclass, field

@dataclass
class RedundancyGroup:            # released fields unchanged; three required keyword-only fields
    group_id: int
    virtual_ip: str
    role: RedundancyRole
    interface: str
    secondary_virtual_ips: tuple[str, ...] = field(kw_only=True)  # further addresses; () = none
    priority: int | None = field(kw_only=True)  # configured number, family's scale; None = none
    preempt: bool | None = field(kw_only=True)  # configured preemption; None = none configured

# GatewayRedundancy, new
def remove_group(self, group_id: int, interface: str | None) -> None: ...
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| a redundancy group | `get_group`, `list_groups` | `set_group` | `remove_group` (new) |
| its further virtual addresses | `secondary_virtual_ips` | `set_group` | `set_group` with `()` |
| its priority | `priority` | `set_group` | `set_group` with the found value |
| its preemption | `preempt` | `set_group` | `set_group` with the found value |

*`remove_group(group_id, interface)`* removes the group `(interface, group_id)`, the full key,
`interface` `None` for a group that holds none (as `get_group_status`; `""` is read alike while
`RedundancyGroup.interface` keeps its announced narrowing). Raises `KeyError` where none answers.
Refused per value (P1, "No side effects") while the group holds a setting the record does not
report (authentication, timers, a tracked object, a name), naming it. A family whose cited pages
show no group-removal form refuses the member and is a `GAPS.md` entry.

*`secondary_virtual_ips`* are the group's virtual addresses beyond `virtual_ip`, which stays the
primary one where the family names one; the read reports them in no particular order. A write
replaces the set. A family whose group holds one virtual address reads `()` and refuses a
non-empty set per value. `()` means the group holds no further address, never "not read" (a
family whose cited pages do not show the form: below). The sentence of the
`GatewayRedundancy` class docstring that a group holding several addresses reads back with its
first one goes.

*`priority`* is the group's configured priority number in the family's own scale, as the
driver's docstring states it with its source. On a read, `None` means no priority is configured
on the group, and the family's default applies. On a family that has no priority setting,
nothing is configured because nothing can be, so its `None` states the same thing. On a write:

- a number is written as given. It agrees with `role` on the family's scale (above the family's
  default for `PRIMARY`, at or below it for `SPARE`), or is refused per value
  (`NotSupportedError`, naming the number and the role): the role is read from the number on
  every family, so a disagreeing pair could not read back. A family with no priority setting
  refuses a number per value;
- `None` asks for no number of the caller's. Where the family's default agrees with `role`, the
  group then holds no number (a held one is removed), so a found group with none reads back with
  none. Where it does not (`PRIMARY` over a default that reads `SPARE`), the driver keeps a held
  number that agrees with the role and otherwise writes the number it maps the role to, which
  its docstring states: the read then reports that number, a normalisation the member states,
  and the released behaviour of a write that gives only a role.

So `set(get())` is exact, and a test that needs a given number passes it.

*`preempt`* is whether the group is configured to preempt a lower-priority active member. On a
read, `None` means no preemption is configured on the group, and the family's default applies,
which the driver's docstring states with its source; on a family that has no preemption
setting, its `None` states the same thing. `None` means the same for `priority` and `preempt`.
On a write, a value is written as given; `None` removes a configured value, so that the
family's default applies, where the cited pages show the removal form (otherwise a `None` over a
configured value is refused per value). A family that cannot configure a value equal to its
default (on such a family that value is only ever the absence of the setting, as off is where no
preempt line is held) refuses that value per value, naming `None` as the way to ask for the
default: a written value always reads back as written. A family with no preemption setting
refuses a value per value.

*A family whose cited pages do not show a new field's form* (a further virtual address, a
priority, a preemption setting): no released read newly raises for it, and it does not report
`None` or `()` for a value it does not read. Its driver parses the value from the output its
read already fetches and reports it, with an `unverified:` mark on the driver's line where no
cited page shows the field; a family whose read output cannot carry the value is brought to the
maintainer before the `feat!:` PR is opened (Settled by the maintainer; Device checks). Its
write refuses a value per value until the page shows the form.

No driver writes a preemption today, so no write of 0.14.0 needs `preempt` to be undone;
the maintainer decided on 2026-12-11 to keep the field in 0.14.0.

**Mechanism**: extend
A new member of a released protocol (rung 5), with the stub as its migration line, and three
required keyword-only fields on a released record: a break in 0.14.0 with no period, a stated
departure from the deprecation period of rung 5, the maintainer's decision of 2026-12-11, argued as
P2 argues the `StaticRoute` break. Rung 3 (defaulted fields) was the earlier shape and is not taken:
its "no cost" holds for drivers and readers, but not for a released caller of `set_group`, whose
hand-built record would take away, through the defaults, further virtual addresses, a configured
preemption and, where the family's default agrees with the role, a held priority, silently. A
released call must not keep working with a changed meaning, and a default cannot carry "leave it as
held" beside "none configured" with one meaning. So every released construction of `RedundancyGroup`
fails at once: a construction that does not name the three fields raises `TypeError`. The cost:
every construction of the record names the three fields (a *Breaking* row with its *Consumer
action*); drivers build the record from their read, which fills the fields anyway. The departure is
recorded beside P2 and P7 (Release and migration, *Recorded departures*) and in
`docs/architecture/precise-types-design.md` by the `feat!:` PR. The member is the reason the item
needs rung 5 at all: no field removes a group.

**Placement**: promote (maintainer change) — `testprotocols.gateway_redundancy`,
`testprotocols.models.switch_routing` (`RedundancyGroup`); the `GatewayRedundancy` class
docstring's sentence on the first address replaced; `GAPS.md` entries for the families that
refuse.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): `remove_group`: a documented per-method unsupported case (6 of 8; 1 of
the 3 trigger families), with its `GAPS.md` entry on the 2 families that refuse; the three fields:
core, as `RedundancyGroup`'s row is.

**Affected**: `GatewayRedundancy`, composed by the managed router (8 families) and the managed
switch (7). *Breaking for driver authors*: every driver adds `remove_group`, or the stub
`raise NotSupportedError("redundancy group removal")`; a driver that dropped further virtual
addresses or a held priority reports them. Released in 0.13.0: the protocol and `RedundancyGroup`
with its four fields; the three fields and the member are new. *Consumer action*: every
construction of `RedundancyGroup` names `secondary_virtual_ips`, `priority` and `preempt`;
a test changes a group by reading it and writing it back with the changed field.
`RedundancyGroupStatus` is unchanged; its docstring's "the priority and preemption in use are not
read" now points to the record. Counts, from the reference corpus, router families: `remove_group`
can be built on 6 of 8: on 2 by a form of the group's own, on 4 by a generic delete or remove rule
the pages state (a device check each; on 1 of them the request path derived from the vendor's
published automation module for the same operating system). It is refused on 2: on one, the pages
show a removal form for each setting of the group but no one-line removal of the group, lifted by a
page showing one or by a device check that removing each held line removes the group; on the other a
page showing the form lifts it. `priority`: the role is read from the number against a default of
100 on all 8, and a held number is kept while the role stays on all 8, so the number is read on 8 of
8. `preempt`: the default is documented on 6 of 8 and not stated on 2; its write and removal forms
are cited on 3; no driver reads a configured value today; on 2 the driver's parse carries the line
and reports it with `unverified:`, and the other 6 add the parse from the output their read fetches,
with `unverified:`; whether that output carries it is a device check. Further virtual addresses:
their form is cited on 2 of 8, and 1 holds one virtual address per group, where `()` is exact; on 3
of the others the driver's parse sees them today (one carries the line, two report only the first)
and reports them, with `unverified:` where the form is not cited; on the other 2 (one fails the read
for such a group today, one leaves the group out) the driver adds the parse on the same terms, and a
family whose output cannot carry them is brought to the maintainer. Switch families: `priority`
sourced on 4 of 7; 2 have no priority setting, where `None` is true; 1 refuses the capability.
`preempt` read on 1 of 7; `None` true on the same 2; not seen on 3, which add the parse on the same
terms. Further virtual addresses: `()` exact on 2 of 7; on 3 the driver sees only the first or
carries the line (reported with `unverified:` once parsed); on 1 not stated.

**Neutrality evidence**: router families:

| Family | Role numbers | Several virtual addresses | Preemption default | Unreported settings (removal refusal) | Group removal form |
| --- | --- | --- | --- | --- | --- |
| IOS-XE (HSRP) | 110 / 90, `standby <g> priority` | a carried `standby … secondary` line | off ("where the group holds no `standby <group> preempt`, a higher priority does not" take over); `standby [g] preempt` and its `no` form cited | `timers`, `authentication`, `name`, `track` | no one-line removal in the cited pages; each setting's `no standby [g] …` form cited (First Hop Redundancy Protocols Command Reference) |
| Comware 7 | 120 / 90 | held; the first is read | on ("Preemption is the default") | none further named | `undo vrrp vrid <id>` without an address, "remove all configurations of an IPv4 VRRP group" (07-VRRP commands) |
| VRP | 120 / 90 | another address refused today; `undo vrrp vrid <id> virtual-ip <address>` cited, up to 16 addresses (CR Issue 15 §20.6.38) | on ("Preemption is VRP's default") | not listed | `undo vrrp vrid <id>`; "If all the virtual IP addresses in a VRRP group are deleted, the VRRP group is deleted automatically" (same page) |
| OneOS6 | 120 / 90 | held (`address` adds a secondary); the first read | on (DB §8.16.2) | not listed | `no vrrp <vrid>`, not in the cited pages (only `no address`, `no ipv6 address`) |
| Junos OS | 120 / 90 | `virtual-address [ … ]`: the group is left out of the read | not stated on the `vrrp-group` page; `preempt` and `no-preempt` cited | any statement beyond `virtual-address` and `priority` leaves the group out | generic `delete`, cited |
| SR OS | 120 / 90 | several `backup` addresses: the first read | on (`preempt true`) | `authentication-key` | generic `delete`, cited |
| FortiOS | 120 / 90, default 100 | one `vrip` per entry | on (`preempt` default `enable`, FortiOS 7.2.0 CLI Reference, `config system interface`) | the fields beside `vrip` and `priority` | the generic `delete <table_row>` on the `vrrp` table (same reference); the REST path `DELETE /api/v2/cmdb/system/interface/<name>/vrrp/<vrid>` derived from the vendor's published automation module (Fortinet Ansible collection, system-interface module, FortiOS 6.0.0 to 7.4.0) |
| RouterOS | 120 / 90 | a VRRP interface holding several addresses fails the read | not stated | not stated | the generic `remove` of `/interface/vrrp` (RouterOS Manual 7.26) |

Switch families: Catalyst 9300 reads `priority` and `preempt` (`show standby brief`) and holds
secondary addresses it does not read; Aruba AOS-CX `priority` (0-255), FortiSwitch
`priority <1-255>` and Junos OS on EX `priority`, each with a default of 100, preemption not seen;
Arista EOS (VARP) and Meraki MS (warm spare) have no priority or preemption setting, and the warm
spare no virtual address; UniFi refuses the capability; several virtual addresses are read as the
first on Arista EOS and Junos OS on EX, FortiSwitch holds one per entry, and Aruba AOS-CX does not
state it.

**Migration**: *Breaking for driver authors*: `remove_group` or its stub; report the three
fields, parsed from the read's output (with `unverified:` where no page shows them). *Consumer
action*: a released construction of `RedundancyGroup` that does not name `secondary_virtual_ips`,
`priority` and `preempt` raises `TypeError`, so no released call silently takes a held setting away.
Every construction names the three. To keep what the group holds, a test passes the found values: it
reads the group with `get_group` and writes it back with the changed field (`dataclasses.replace`).
To remove, it passes `()` for the further virtual addresses, `None` for `preempt` (where the family
shows the removal form, otherwise refused per value) and `None` for `priority` (no number of the
caller's; where the family's default disagrees with the role, the driver writes the number the
member states). A test that needs a number or a preemption passes it. A comparison of a read with a
hand-built record compares the fields it cares about, not whole records.

### P5 — capability protocol `FirewallZones`: `remove_forwarding`, the `delete_zone` refusal, the zone firewall switch

**Item**: `P5`, capability protocol (`FirewallZones`, released).

**Need**: `set_forwarding` writes a zone pair's policy and no member removes it, so a pair a
test writes stays. "Absent from `list_forwarding`" has no stated meaning, and on one family a
written `DROP` removes the pair, so the write does not read back as written. On another family a
pair is one device object for both directions: writing one direction of a pair that held no
policy also changes the other direction's traffic treatment. On a third, the first zone write
activates the zone firewall for the whole device, and nothing reports or removes the
activation. `delete_zone` on one family deletes every policy between the zone and any other,
also those the read does not report.

**Proposed design**:
```python
# FirewallZones, new
def remove_forwarding(self, src_zone: str, dst_zone: str) -> None: ...
def get_zone_firewall_enabled(self) -> bool | None: ...
def set_zone_firewall_enabled(self, enabled: bool) -> None: ...
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| a zone | `get_zone`, `list_zones` | `add_zone` | `delete_zone` |
| a zone's members | `get_zone` | `add_zone_interface`, `add_zone_network` | `remove_zone_interface`, `remove_zone_network` |
| a zone's defaults | `get_zone` | `set_zone_defaults` | the found values written back |
| a zone pair's policy | `list_forwarding` | `set_forwarding` | `remove_forwarding` (new) |
| the device-wide zone firewall switch | `get_zone_firewall_enabled` (new) | `set_zone_firewall_enabled` (new) | the found value written back |

*`remove_forwarding(src_zone, dst_zone)`* removes the policy the pair holds. Raises `KeyError`
where either zone is unknown or the pair holds no policy. A pair absent from `list_forwarding`
means, on every family, that it holds no policy and the device's default for traffic between
zones with no policy applies; the driver's docstring states that default with its source. On a
family that holds a pair as one device object for both directions, the removal removes both
directions: it is refused per value while the other direction holds an action that differs from
the treatment its absence gives, naming the other direction, and otherwise both directions leave
`list_forwarding` (a `lossy:` line states it; the device imposes it). A family whose cited pages
show no removal form refuses the member and is a `GAPS.md` entry. Refused per value while the
policy holds a setting the record does not report (P1).

*`set_forwarding`*, two sentences added. A family on which a written action would not read back
(a `DROP` that the family holds as "no pair") refuses that action per value and names
`remove_forwarding`, unless its cited pages show that it can hold the action as a pair. On a
family that holds a pair as one object for both directions, a write to one direction of a pair
that holds no policy also writes the other direction's action, as the treatment it had (the
traffic passes where no policy is held), so that the other direction's traffic is unchanged;
`list_forwarding` then lists both directions (a `lossy:` line).

*`delete_zone`* removes the zone with its memberships and the pairs that name it, which
`list_forwarding` reports. It is refused per value while a pair naming the zone holds a policy
the read does not report, naming the pair.

*The zone firewall switch.* `get_zone_firewall_enabled` reads whether the family's zone
firewall is active for the whole device: `True`, `False`, or `None` where the family has no
such device-wide switch (the zones apply as soon as they exist); it never raises for want of a
switch. `set_zone_firewall_enabled` writes it, and is refused (`NotSupportedError`) where the
family has no such switch. `add_zone`, `set_zone_defaults` and `set_forwarding` no longer
switch it on: on a family that has the switch, each is refused per value while it is off,
naming `set_zone_firewall_enabled` (P1, "No side effects"). Switching it off while zones are
held is allowed: both are readable. The switch-off form is sent only where the family's cited
pages show it.

*The switch per address family.* On 1 router family the switch is two device settings, an activation
of a named firewall profile for IPv4 and one for IPv6, and the capability's zone pairs are held
inside a named profile (Neutrality evidence). The driver never picks either. There
`get_zone_firewall_enabled` reads `True` where both address families activate the profile that holds
the capability's zone pairs, and `False` where neither activates a profile; where the two differ in
state or in profile, or activate a profile that does not hold the zone pairs, the read raises naming
them ("Ambiguous object"). Where more than one held profile holds the capability's zone pairs, the
read raises naming the profiles ("Ambiguous object") whatever is activated, as the write refuses
`True` there: the read reports `True` only where exactly one held profile holds them.
`set_zone_firewall_enabled(False)` removes both activations.
`set_zone_firewall_enabled(True)` is accepted wherever exactly one held profile holds the
capability's zone pairs, whatever other profiles the device holds: the profile is then determined
without a choice, the state the read requires for `True`, so a found `True` can always be written
back after a `False`; the write activates that profile for both address families. Where no held
profile, or more than one, holds the zone pairs, `True` is refused per value, naming them or that
none holds them, and the family is a `GAPS.md` entry;
the zone writes' prerequisite refusal then names the device-side step: a profile holding the zone
pairs, activated for both address families outside the contract. The evidence supports this case and
no other: the cited pages print the zone pairs inside a named profile and the activation naming that
profile; no page shows the device choosing a profile, and the name the driver writes for its zone
pairs today is its own, so no profile is invented here.

On this one family the refusal of `set_zone_firewall_enabled(True)`, and the zone writes'
prerequisite refusal while the switch is off, name a device-side step and not a member, as P1's
rule otherwise requires ("naming the setting and the member that writes it"): no member of this
contract creates the profile. A device holding no profile therefore cannot be brought to the
enabled state through the contract. This is a stated gap against the Undo principle on that
family, a `GAPS.md` entry lifted by a member that names the profile, not a silent exception.

*`set_zone_defaults(masquerade=False)`*, one sentence: on a device whose `NatRules` owns
outbound translation, `masquerade=False` removes a held masquerade rule of the zone and is one
way through this member (`masquerade=True` stays refused there, one writer per device); the
traffic effect is restored with `NatRules.set_outbound_rules`.

**Mechanism**: extend
Three new members of a released protocol (rung 5): *Breaking for driver authors*, with the stubs
as the migration line; the sentences narrow released docstrings at once. No lower rung fits: a
field cannot remove a policy, and the switch is a setting of its own (P1).

**Placement**: promote (maintainer change) — `testprotocols.firewall_zones`; `GAPS.md` entries.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): `remove_forwarding`: core (7 of 8, every family that composes the
capability, every trigger family among them); the zone firewall pair: a documented per-method
unsupported case (1 of 8; 1 of the 3 trigger families), with its `GAPS.md` entry on the other
families that compose the capability.

**Affected**: `FirewallZones`, composed by the managed router (8 families) and the CPE gateway (5).
*Breaking for driver authors*: every driver adds the three members, or the stubs
`raise NotSupportedError("zone pair removal")` and, for the switch, a read returning `None` and
`raise NotSupportedError("zone firewall switch")`. Released in 0.13.0: the protocol, `ZonePolicy`,
`set_forwarding`, `delete_zone`, `set_zone_defaults`; the three members are new. Counts, from the
reference corpus: one router family refuses the capability whole; `remove_forwarding` is sent on the
other 7, each with a cited form. The switch: 1 of 8 router families has one, and its switch-off form
is cited; the other 6 that compose the capability read `None`. On that family the switch is one
activation per address family; `True` is accepted wherever exactly one held profile holds the zone
pairs, whatever other profiles are held, and refused per value where none or more than one does (a
`GAPS.md` entry); the read raises naming the profiles where more than one holds them, so it reports
`True` only where `True` can be written back. The `DROP` refusal
applies to 1 family, and its pages now show a bare pair between two different zones discarding, so
there `DROP` is held as a pair and the refusal stays only within one zone, where two of its pages
disagree (a device check), for the pair from the management zone to the device itself, which
forwards with no policy, and for a pair with the `any` zone, which no page settles (refused until
the device check); the one-object pair to 1; the `delete_zone` refusal is needed on 1 as the drivers
stand. Masquerade: 1 of 8 holds a masquerade rule. On the CPE gateway families `remove_forwarding`
is implemented where their cited pages show the removal form, otherwise refused for now; their
switch reads `None` unless their pages show one.

**Neutrality evidence**: what a pair is, and its removal form: IOS-XE a `zone-pair security` with an
inspect policy, `no zone-pair security` cited; Comware 7 a `zone-pair security` with `packet-filter`
ACLs, `undo zone-pair security` cited, a written `DROP` removes the pair today (no pair means
"discarded", and a bare pair reads `DROP` in the driver, marked unverified; the security zone pages
show a bare pair between two different zones discarding, a pair from the Management zone to the
Local zone forwarding, and disagree within one zone); VRP `firewall interzone a b` with
`firewall enable` and `packet-filter default {permit|deny} {inbound|outbound}`, one object for both
directions, `undo firewall interzone` cited, an interzone without a firewall passing traffic both
ways, and enabling it setting the other direction to the device default (inbound deny, outbound
permit; one display table of the Command Reference states the reverse), `undo firewall enable` cited
(CR Issue 15), and `packet-filter default` with no undo form (the command reference lists none,
CR V300R019 Issue 15 §21.8.62), so a changed default action is taken away by writing the found
action again; OneOS6 a `zone-pair` with a policy, `no zone-pair` cited ("a zone pair without a
configured policy will drop all traffic"); Junos OS a `from-zone … to-zone … policy` of the
driver's, the generic `delete` cited, and `delete_zone` deleting every `from-zone … to-zone …`
context naming the zone; SR OS refuses the capability; FortiOS a `firewall policy` (`srcintf`,
`dstintf`, `action`), REST `DELETE` cited; RouterOS a `forward` filter rule on interface lists, REST
`DELETE` cited, and the one family that holds a `srcnat` masquerade rule on a zone's list. The
device-wide switch: OneOS6, `ip firewall <profile>` and `ipv6 firewall <profile>` at the top level,
written by the zone writes and never removed, with `no ip firewall <profile>` and
`no ipv6 firewall <profile>` cited (Data Book Ed. 17.1 §11.1.3.1.2); the zone pairs printed inside
`firewall <name>` by the running configuration (Data Book Ed. 17.1, p.297); the profile name the
driver writes today is one of its own; VRP's `firewall enable` is per
interzone and reported, not device-wide.

**Migration**: *Breaking for driver authors*: the three members or their stubs; a family with
the switch stops writing it from the zone writes and refuses them while it is off.
*Consumer action*: on a family with the switch, a test switches the zone firewall on with
`set_zone_firewall_enabled(True)` before its first zone write; a test that wrote `DROP` on the
family that holds it as no pair uses `remove_forwarding`.

### P6 — capability protocol `InterfaceDhcp`: the DHCP service switch; reserved ranges and `DISABLED`

**Item**: `P6`, capability protocol (`InterfaceDhcp`, released).

**Need**: two families switch on a device-wide DHCP service with every server or relay write and
never switch it off; no read reports it, so after `DISABLED` the interface reads as found while
the service stays on. Two families add a global excluded range holding the pool's gateway when
they create a pool, and never remove it; a third adds one inside the pool. None is reported as
a reserved range, so the read does not show what the device holds, and a restore leaves them.
That `DISABLED` removes the interface's server and relay configuration is what every router
driver does, but the released text does not say it.

**Proposed design**:
```python
# InterfaceDhcp, new
def get_dhcp_service_enabled(self) -> bool | None: ...
def set_dhcp_service_enabled(self, enabled: bool) -> None: ...
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| an interface's DHCP server or relay | `get_interface_dhcp` | `set_interface_dhcp` | `set_interface_dhcp` with `DhcpMode.DISABLED` |
| a reserved range of the pool | `InterfaceDhcpConfig.reserved_ranges` | `set_interface_dhcp` | the list written without it, or `DISABLED` |
| the device-wide DHCP service switch | `get_dhcp_service_enabled` (new) | `set_dhcp_service_enabled` (new) | the found value written back |

*`DISABLED`*, stated: `set_interface_dhcp` with `DhcpMode.DISABLED` removes the interface's
server and relay configuration, its reported reserved ranges included, and `DISABLED` is what
the read reports for an interface that holds none. The pool's removal is refused per value while
the pool holds a setting no read reports (P1), naming it. On a family that keeps a reported range
as a global excluded range, `DISABLED` takes several steps: the interface's server or relay lines,
the pool, then each global excluded range inside the pool's subnet; a step rejected raises naming
it, the driver puts nothing back, and the state is the steps applied before it, or the as-found
state where the family commits atomically ("Write outcome").

*Reserved ranges.* A range the device holds that excludes addresses of the interface's pool is
reported in `reserved_ranges`, wherever the family keeps it (in the pool, or as a global
excluded range inside the pool's subnet). It is written only when the caller lists it, and
removed by a write that leaves it out or by `DISABLED`. The driver adds no range of its own (the
gateway excluded on pool creation goes): a family whose device leases the gateway address
unless it is excluded states that in a `lossy:` line, and a test lists the range.

*The switch.* `get_dhcp_service_enabled` reads the family's device-wide DHCP service switch: `True`,
`False`, or `None` where the family has no such switch; it never raises for want of a switch.
`set_dhcp_service_enabled` writes it, and is refused (`NotSupportedError`) where the family has
none. `set_interface_dhcp` no longer touches the switch: a server or relay write while it is off is
refused per value, naming `set_dhcp_service_enabled` (P1, "No side effects"). Switching it off while
interfaces hold a configuration is allowed: both are readable. Where a family's switch has a third,
"not configured" state beside on and off, the read reports all three, and the meaning of `None` is
brought back to the maintainer; no reference family shows one. The switch-off form is sent only
where the family's cited pages show it; until then a write of `False` is refused per value on that
family. On a family whose switch-off form also deletes the device's DHCP configuration, a write of
`False` is refused per value while the device holds any, naming what is held; `set_interface_dhcp`
with `DISABLED` removes the per-interface part (P1, "No side effects"; settled by the maintainer on
2026-12-11). A family that has the switch but whose cited pages show no read of it refuses both
members until a page shows the read.

**Mechanism**: extend
Two new members of a released protocol (rung 5), with the stubs as the migration line. The
sentences on `DISABLED` and on reserved ranges narrow the released docstring at once. No lower
rung fits: the switch is device-wide, so a field of the per-interface record would give one
setting as many writers as there are interfaces.

**Placement**: promote (maintainer change) — `testprotocols.interface_dhcp`,
`testprotocols.models.switch_routing` (`InterfaceDhcpConfig`, the sentences); `GAPS.md` entries.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): the DHCP service pair: a documented per-method unsupported case (3 of
8; 2 of the 3 trigger families), with its `GAPS.md` entry on the other 5; the changed sentences of
`set_interface_dhcp`: core, as its row is.

**Affected**: `InterfaceDhcp`, composed by the managed router (8 families), the managed switch
(7) and the CPE gateway (5). *Breaking for driver authors*: every driver adds the two members,
or a read returning `None` and the stub `raise NotSupportedError("DHCP service switch")`; a
driver that switched the service on stops and refuses while it is off; a driver that added a
range of its own stops and reports the held ranges. Released in 0.13.0: the protocol,
`InterfaceDhcpConfig` and `DhcpMode.DISABLED` as the default; the meaning of `DISABLED` as a
removal is now stated. Counts, from the reference corpus: `DISABLED` removes the server and
relay configuration on 8 of 8 router families. The switch: 3 of 8 have one, and its switch-off
form is cited on all 3. Its read is cited on all 3: on 1 a DHCP status display, on 2 the printed
configuration as pages of the same operating system for another release or platform show it (a
device check each; on 1 of them the driver writes no switch today, and the device's default is
on). On 1 of the 3 the switch-off deletes all DHCP configuration of the device, so a write of
`False` is refused there while any is held. The other 5 read `None`. Ranges: 3 of 8 stop adding the
gateway exclusion and report held ranges; the removal form of the global exclusion is cited on both
families that add one. On the switch families the read returns `None` and the write refuses, except
one family whose cited pages show a DHCP server switch per routing instance, which reads and writes
the switch of the main instance (the one this capability's interfaces are in); there a server or
relay write for an interface in another routing instance is refused per value, naming the
instance, since no member reads that instance's switch; and one that runs the operating system of
one of these router families, which reads and writes it as that family does. The
CPE gateway families read `None` unless their pages show a switch.

**Neutrality evidence**: the switch, Comware 7 (`dhcp enable` and `undo dhcp enable`, CR 03-DHCP;
printed as `dhcp enable` by `display this` in the system view, H3C Access Controllers Command
References (E5208P03 E5215P01 R5215P01)-6W102, Comware V7) and VRP (`dhcp enable` and
`undo dhcp enable`, CR Issue 15 §9.3.19, where "all DHCP-related configurations of the device are
deleted"; read with `display dhcp configuration`, `DHCP : Enable`, §9.3.70), each written in the
system view before every server or relay write and never undone; IOS-XE, `service dhcp` and
`no service dhcp`, "To disable the DHCP server and relay agent features", enabled by default (IP
Addressing Services Command Reference [4000 Series ISRs]), which its driver neither writes nor
reads, read from the configuration: "If they have been disabled, the no service dhcp command will
appear in the configuration file" (IP Addressing: DHCP Configuration Guide, Cisco IOS XE Release 2);
OneOS6, Junos OS and SR OS, whose drivers write no switch; FortiOS and RouterOS, whose server state
is per server (`status`, `disabled`), not device-wide. Switch families: Aruba AOS-CX, a DHCP server
`enable` per VRF (AOS-CX REST), which the server write switches on and never off; Catalyst 9300
(IOS-XE), as on IOS-XE; Arista EOS, FortiSwitch, Junos OS on EX, Meraki MS and UniFi, none in the
driver. The gateway exclusion: IOS-XE and OneOS6 `ip dhcp excluded-address <gateway>`, global, never
negated, its `no` form cited on both (on OneOS6 a `… all` form removes every exclusion, so the
driver names the range); Comware 7 `forbidden-ip <gateway>` in the pool view, removed with the pool;
VRP excludes the gateway itself ("the device keeps the pool's gateway and the interface's own
address out of the leases itself"); Junos OS and SR OS write pool ranges "of its hosts without the
gateway", part of the reported bounds. `DISABLED`: "disabling only removes the as-found pool and
relay" (IOS-XE, SR OS), the same on Comware 7, VRP and OneOS6; Junos OS removes the driver's pool
and relay; FortiOS removes the server by its key; RouterOS deletes the server and relay it does not
want (inferred from its owned-object replace).

**Migration**: *Breaking for driver authors*: the two members or their stubs; stop writing the
switch and the gateway exclusion; report held ranges. *Consumer action*: on a family with the
switch, a test switches the service on with `set_dhcp_service_enabled(True)` before its first
server or relay write, and lists the gateway in `reserved_ranges` where it wants it excluded.

### P7 — capability protocols `Bgp` and `Ospf`: no process, a switched-off process, the router IDs

**Item**: `P7`, capability protocols (`Bgp`, `Ospf`, released) and models (`BgpConfig`,
`OspfConfig`, released).

**Need**: a device with no BGP process reads `BgpConfig(enabled=False, as_number=0)`, the same
as a process that is held and switched off on the families that can hold one. Writing that
record back creates a switched-off process on some families and removes the process on others:
`enabled=False` means "remove" on five router families for BGP and four for OSPF, "switch off"
on others, and on two families an OSPF write of `enabled=False` creates a switched-off process
on a device that had none. So `set(get())` does not restore "no process", and a test cannot
remove a process it created. `OspfConfig.router_id` reports the ID the device chose where none
is configured on five families, so writing the record back pins the chosen ID as configured.
`BgpConfig` holds no router ID at all, so a configured one is neither read nor written, and a
removal of the process would take it away unseen. On one family the router ID is one device setting
for both protocols, held in neither protocol's context; on four more, BGP falls back to a
device-wide router ID when its own context holds none.

**Proposed design**:
```python
# Bgp
def get_bgp_config(self) -> BgpConfig | None: ...            # None = no BGP process held
def set_bgp_config(self, config: BgpConfig | None) -> None: ...  # None removes the process
def get_bgp_router_id(self) -> str | None: ...                # new: the ID the process runs with
def get_configured_bgp_router_id(self) -> str | None: ...     # new: the configured ID; None = none
def set_configured_bgp_router_id(self, router_id: str | None) -> None: ...  # new; None removes it
def get_device_router_id(self) -> str | None: ...             # new: the device-wide ID; None = none

# Ospf
def get_ospf_config(self) -> OspfConfig | None: ...          # None = no OSPF process held
def set_ospf_config(self, config: OspfConfig | None) -> None: ...  # None removes the process
def get_ospf_router_id(self) -> str | None: ...               # new: the ID the process runs with
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| the BGP process | `get_bgp_config` | `set_bgp_config` | `set_bgp_config(None)` |
| its configured router ID | `get_configured_bgp_router_id` (new) | `set_configured_bgp_router_id` (new) | `set_configured_bgp_router_id(None)` |
| the router ID configured device-wide | `get_device_router_id` (new) | none added (on 1 family the shared router ID's writes) | none added |
| the OSPF process | `get_ospf_config` | `set_ospf_config` | `set_ospf_config(None)` |
| its configured router ID | `OspfConfig.router_id` | `set_ospf_config` | `set_ospf_config` with `router_id=""` |

*No process.* `get_bgp_config()` and `get_ospf_config()` return `None` where the device holds
no process, on every family that implements them. `set_bgp_config(None)` and
`set_ospf_config(None)` remove the process; on a device that holds none they send nothing. The
removal is refused per value while the process holds a setting no read reports, naming it (P1),
a configured router ID that no member of the family reads included. A driver that removes the
process on `enabled=False` today sends that same form on `None`, so that no family loses its way
to remove a process. Where the family holds the configured BGP router ID in the BGP process,
`set_bgp_config(None)` removes it with the process, and `get_configured_bgp_router_id()` then
reads `None`; where the family holds the router ID outside the process (the shared router ID
below), neither `set_bgp_config(None)` nor `set_ospf_config(None)` removes it, and the shared ID
stays for the other protocol. On a family whose interface-level OSPF settings stay on the
interfaces after the process is removed (1 router family), `set_ospf_config(None)` also removes
those its read reports, so that no OSPF setting the record reported is left behind (a device
check). There the removal takes two steps, the process and then each interface's OSPF lines; a
step rejected raises naming it, the driver puts nothing back, and the state is the steps applied
before it ("Write outcome").

*`enabled=False`* means one thing on every family: the process is held and switched off. Written
on a device with no process, it creates the process switched off. A family that cannot hold a
switched-off process (its cited pages show no off form, or the device has none) refuses
`enabled=False` per value (`NotSupportedError`), naming `set_bgp_config(None)` or
`set_ospf_config(None)` as the removal. The sentences "a device that removes a disabled process
reports it as `enabled=False`, AS 0 and no neighbours or networks" (`Bgp`) and "… with no router
ID, areas or interfaces" (`Ospf`), added since 0.13.0 and not released, go. The `BgpConfig` sentence
"on a plane with no form that switches BGP off, `enabled=False` is refused per value" stays and
now covers every such family.

*The AS number on a family where it is a device setting.* Where the family holds the local AS
number as a device-wide setting that BGP uses (and `as_number` reports), removing BGP leaves it:
stated in a `lossy:` line, since the device holds it outside the process.

*`OspfConfig.router_id`* is the configured router ID only, on every family: `""` where none is
configured. A driver never reports the ID the device chose in it. The released field and its
announced change of `""` to `None` stay on their path; the announced `None` now means "none
configured" (the register row is amended). The `Ospf.set_ospf_config` sentence "a device that
chooses a router ID reports it for an empty `router_id`" goes. The configured router ID is the
setting of the OSPF context: on a family whose OSPF instance falls back to a device-wide router ID
(1 family reads that fallback into the field today), the field reports the instance's own setting
only, and the device-wide one is read through `get_device_router_id`, so `set(get())` on an
instance that holds none writes none. That family is a family of the managed router, whose drivers
are new in 0.14.0: no released driver or consumer reads the value there, so the change is a row
of *Breaking for driver authors* only, with no *Consumer action*. On the family that holds the
router ID in neither protocol's context, the field reports the device-wide setting, the only one
there is (the shared router ID below).

*The running router IDs.* `get_ospf_router_id()` returns the router ID the OSPF process runs
with, configured or chosen by the device; `None` where no OSPF process runs.
`get_bgp_router_id()` is the same for BGP, kept in 0.14.0 by the maintainer's decision of
2026-12-11. Both are reads only; a family whose cited pages show no such output refuses the member
(`NotSupportedError`).

*The configured BGP router ID* is a member pair of its own on `Bgp`, not a field of `BgpConfig`.
`get_configured_bgp_router_id()` returns the router ID configured for BGP, `None` where none is
configured. `set_configured_bgp_router_id(router_id)` writes it; `None` removes the configured
one. A family whose cited pages do not show the setting refuses both members
(`NotSupportedError`): with a field, its `None` would have meant both "none configured" and "not
read". An address that is not an IPv4 dotted quad is malformed (`ValueError`), as for
`OspfConfig.router_id`. On a family where the configured BGP router ID is a setting of the BGP
process, a device with no BGP process reads `None` (none can be configured). There a write of
`None` sends nothing and is accepted, so the found value written back restores it, and a value
is refused before it starts, naming `set_bgp_config` (P1, "No side effects", sentence 3). On a
family that holds the router ID outside the process (the shared router ID below), the read reports
the held ID with or without a BGP process, the write is sent with no BGP process held, and `None`
removes it there too.

*A router ID the device holds once for both protocols.* On a family whose BGP and OSPF read one
device setting, `OspfConfig.router_id` and `get_configured_bgp_router_id()` both report it. A
write through one member that would change what the other capability's read reports is refused
per value while the other protocol's process is held, naming the other member
(`set_configured_bgp_router_id` or `set_ospf_config`), on the precedent of
`SiteToSiteVpn.set_vpn_config` and `Bgp.set_bgp_config` sharing one device list (question 12,
*One device list*). With the other process absent, the write is sent, and the driver's docstring
states that the setting is shared. This holds on 1 router family, whose one device-wide router ID
both protocols read and neither holds one of its own. Where the family also holds a router ID in
the BGP context of its own, which BGP uses before a device-wide one that OSPF also falls back to (4
router families), the configured BGP router ID is that one.

*The device-wide router ID* (the maintainer's decision of 2026-12-11) has a read of its own:
`get_device_router_id()` returns the router ID configured device-wide, outside any one protocol's
context, as configured; `None` where none is configured. The ID BGP runs with is
`get_bgp_router_id()`. Reach, one rule: the member is implemented on every router family whose
cited pages show such a device-wide setting, also where another member reports the same setting,
and refused (`NotSupportedError`) where they show none, until a page shows one; the switch and
appliance families refuse it this cycle, the rule applied to them in their own pass. It sits on
`Bgp`, beside the configured BGP router ID: it exists to make BGP's fallback readable, and `Bgp` is
composed wherever that question arises; OSPF falls back to the same setting on 4 families, and
`OspfConfig.router_id` reports the OSPF instance's own setting only, `""` where it holds none, on
every family, so this member is where the fallback is read. No write is added:
the table shows the one family where members of this contract write the device-wide setting;
elsewhere no write of this contract sets it and none depends on it (BGP uses it only where its own
is not configured), so P1's rule for a setting a write depends on does not reach it.

What each router-ID member reads and writes is stated once, per router family, in the table "The
router IDs, per router family" under Neutrality evidence; where a family holds no router ID in
either protocol's context, the members report one device setting by device fact. Implemented on 5
of 8 router families, refused on 3.

**Mechanism**: extend
Five new members of released protocols (rung 5), with stubs as the migration line, and the
widened write parameters (`BgpConfig | None`, `OspfConfig | None`), which every implementer
takes (*Breaking for driver authors*). The return retype `BgpConfig` → `BgpConfig | None`
(and the same for OSPF) is a value coming out, whose rung-5 path is the opt-in selector
(`form="legacy"` / `form="current"`). That path exists and is not taken: the legacy form cannot
tell "absent" from "switched off", so a caller that writes its legacy read back keeps creating a
switched-off process, which is the defect this item removes. The retype is therefore a break in
0.14.0 with no period, a stated departure, the maintainer's decision of 2026-12-11, recorded
beside the earlier departures in `docs/architecture/precise-types-design.md` and as a *Breaking*
changelog row with the migration below. The narrowed meaning of `enabled=False` and of
`OspfConfig.router_id` is effective at once: the released text did not state either.

**Placement**: promote (maintainer change) — `testprotocols.bgp`, `testprotocols.ospf`,
`testprotocols.models.sdwan_appliance` (`BgpConfig`), `testprotocols.models.switch_routing`
(`OspfConfig`); the departure in `docs/architecture/precise-types-design.md`; the amended
`DEPRECATIONS.md` row; a dated delta in `docs/architecture/bgp-protocol-design.md`; `GAPS.md`
entries.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): the `None` forms of `get_bgp_config`, `set_bgp_config`,
`get_ospf_config` and `set_ospf_config`, and `get_configured_bgp_router_id` and
`set_configured_bgp_router_id`: core (8 of 8); `get_ospf_router_id` and `get_bgp_router_id`: core (5
of 8 each, every trigger family among them), with a `GAPS.md` entry on each family that refuses;
`get_device_router_id`: a documented per-method unsupported case (5 of 8; 1 of the 3 trigger
families), with its `GAPS.md` entry on the 3 router families that refuse.

**Affected**: `Bgp`, composed by the managed router (8), the managed switch (5) and the SD-WAN
appliance (5); `Ospf`, composed by the managed router (8) and the managed switch (7). *Breaking for
driver authors*: every driver returns `None` for no process and removes the process on `None`;
refuses `enabled=False` where it cannot hold a switched-off process; reports only the configured
OSPF router ID, the OSPF context's own (on 1 family no longer the device-wide fallback); adds the
new members or their stubs (`raise NotSupportedError("running router ID")`,
`raise NotSupportedError("configured BGP router ID")`,
`raise NotSupportedError("device router ID")`). *Consumer action*: a reader of `get_bgp_config()` or
`get_ospf_config()` handles `None`. Released in 0.13.0: both protocols, `BgpConfig` and `OspfConfig`
with `enabled`, `as_number`, `router_id`; the return types `BgpConfig` and `OspfConfig`. Counts,
from the reference corpus, router families: the `None` read and the removal on 8 of 8. A
switched-off process can be held for BGP on 5 of 8 and for OSPF on 5 of 8 (on 1 for BGP and 1 for
OSPF the off form is cited but no page shows how the read reports it, so the driver's parse carries
`unverified:`, a device check; for BGP on 1 more the read is taken from a troubleshooting guide of
the same operating system, a device check); the others refuse `enabled=False`: for BGP on 1 because
the family's command reference has no such form (a documented unsupported case), on 1 because the
off form is not in its cited pages, lifted by a page showing one, and on 1 because the device has no
off state; for OSPF on 2 because the off form is not in their cited pages, and on 1 because the
device has no off state. The running OSPF router ID is read on 5 of 8 (the 5 that reported the
chosen ID in the record) and refused on 3. The running BGP router ID is read on 5 of 8, whose pages
print it, and refused on 3, whose pages show no such output (on one of them only a single session's
local ID; a page showing one lifts it). The configured BGP router ID is written on 8 of 8; its
configured value is read from a cited page on 4 and from the printed configuration with
`unverified:` on 4 (a device check each); on 1 no removal form is shown, so `None` over a held ID is
refused per value there; on 1 the setting sits on the BGP instance object. On 4 the BGP context
holds a router ID of its own beside a device-wide one that BGP falls back to and OSPF also uses,
each shown on the family's own pages. `get_device_router_id` is implemented on 5 of 8: on those 4,
and on the 1 whose one device-wide router ID both protocols' members already report; on those 4 no
other member reads the device-wide setting, and it reads it from the printed configuration (on 1 of
them the driver parses it today; on 3 it adds the parse), with `unverified:` where no page shows its
print, a device check each. It is refused on 3 router families, whose cited pages show no
device-wide setting, and on the 5 switch and the 5 appliance families that compose `Bgp`. The shared
router ID, one device setting both protocols' members read and write: 1 of 8, cited. Shared
families: the `None` read in full; the removal on `None` in the form the driver sends today, so that
none loses its removal; the running-ID reads where sourced, otherwise refused for now; the
configured BGP router ID on 2 switch families whose pages show it, refused on the other 3 switch and
5 appliance families (one appliance driver names the setting without a quoted page). This cycle's
evidence does not grade what `enabled=False` does today on the 10 shared families that compose `Bgp`
(5 switch, 5 appliance) or the 7 switch families that compose `Ospf`, nor whether their off form is
sourced. By the maintainer's decision of 2026-12-11 they are graded before the `feat!:` PR (what
`enabled=False` does today on each, and whether an off form is sourced under the source rule;
Release and migration): `enabled=False` is implemented where the grading establishes the off form,
and refused per value where it does not, with the *Consumer action* row (remove with `None`); each
removes the process on `None` in the form its driver sends today.

**Neutrality evidence**: router families:

| Family | BGP `enabled=False` today | BGP off state held | OSPF `enabled=False` today | OSPF off state held | Chosen OSPF router ID read today | BGP router ID |
| --- | --- | --- | --- | --- | --- | --- |
| IOS-XE | removes (`no router bgp <as>`) | none: the IP Routing: BGP Command Reference, complete in its five command chapters, has no such form | `shutdown` | yes (`shutdown`) | `show ip ospf` | `bgp router-id` and `no bgp router-id`; in use: `BGP router identifier` (IP Routing: BGP Command Reference) |
| Comware 7 | removes (`undo bgp <as>`) | `shutdown process` in the BGP instance view (BGP commands); read as that line in the instance's `display this` (MSR Router Series Troubleshooting Guide (V7)-R6749-6W100, Comware 7) | removes | `shutdown process` (OSPF commands) | `display ospf` | `router-id` and `undo router-id` in the BGP instance view, else the global `router id`, which OSPF also uses; in use: `BGP local router ID` |
| VRP | removes (`undo bgp`) | `shutdown` in the BGP view (CR Issue 15 §10.8.167) | removes; the interface-view OSPF lines stay after the process goes (V300R019 CLI-based Configuration Guide - IP Unicast Routing, Issue 13, §5.7) | none in the cited pages | `display ospf brief` | `router-id` and `undo router-id` in the BGP view, else the device-wide router ID, which OSPF also uses; in use: `BGP Local router ID` (§10.8.162, §10.8.56) |
| OneOS6 | removes (`no router bgp <asn>`, the driver's form; no saved page shows it, while `no neighbor <ip>`, `no peer-group <name>` and `no network <n>/<len>` are cited) | none in the cited pages | removes | none (a per-neighbour `shutdown` only, DB §8.11.2.2.7) | `show ip ospf` | `bgp router-id <A.B.C.D>`, printed under `router bgp <asn>` by `show running-config`, no `no` form shown; in use: `BGP router identifier` (Data Book Ed. 17.1) |
| Junos OS | `set protocols bgp disable` | yes (`disable`) | writes the off form, also with no process held | yes | `show ospf overview` | `routing-options router-id`, "which OSPF and BGP share" |
| SR OS | `admin-state disable` where BGP is held | yes (`admin-state disable`) | writes the off form, also with no process held | yes | configured values only (the instance `router-id`, else the `router "Base"` `router-id`) | a `router-id` in the BGP context, else the `router "Base"` `router-id`, which "is used by both OSPF and BGP" (Unicast Routing Protocols Guide, Router Configuration Guide, Release 24.10.R1, Edition 01, October 2024) |
| FortiOS | writes `as 0`, empties the neighbours ("FortiOS has no enable switch") | none (AS 0 and absence are one state) | empties the process | none | the configured `router-id`, `0.0.0.0` as none | `set router-id` in `config router bgp`, no default printed (FortiOS 7.2.7 CLI Reference), removed by the generic `unset`; in use: `BGP router identifier` (FortiOS 7.2.0 CLI Reference and Administration Guide); unset, the highest active address, a loopback first, changing only at a restart (FortiGate knowledge-base articles) |
| RouterOS | deletes the driver's template | yes (a `disabled` template, which the read conflates with an absent one today) | removes | yes | the configured instance `router-id` | `router-id` on `/routing/bgp/instance`, which "Without router-id, … uses the ID of the main entry in /routing/id", the entry OSPF's default `main` also names; in use only as a session's `local.id` (RouterOS Manual 7.26) |

The router IDs, per router family (P7's table of what each member reads and writes):

| Family | `OspfConfig.router_id` (read; `set_ospf_config` writes it) | `get_configured_bgp_router_id` / `set_configured_bgp_router_id` | `get_device_router_id` | the device-wide setting written by |
| --- | --- | --- | --- | --- |
| IOS-XE | the OSPF process's `router-id` | `bgp router-id` in the BGP process | refused: no device-wide setting on the cited pages | — |
| Comware 7 | the OSPF process's `router-id` | `router-id` in the BGP instance view | the global `router id` of the system view ("the BGP instance uses the global router ID configured by the router id command in system view"; "If you do not specify an OSPF router ID, the global router ID is used") | none in this contract |
| VRP | the OSPF process's `router-id` | `router-id` in the BGP view | the `router id` of the route management module ("By default, no BGP router ID is configured, and the router ID configured for the route management module through the router id command is used", CR Issue 15 §10.8.162; "If no OSPF router ID is manually configured, the device selects the global router ID as the OSPF router ID", CR Issue 15, `ospf` command) | none in this contract |
| OneOS6 | the OSPF process's `router-id` | `bgp router-id` under `router bgp` | refused: no device-wide setting on the cited pages | — |
| Junos OS | `routing-options router-id` (no OSPF-context setting) | the same `routing-options router-id` (no BGP-context setting) | the same `routing-options router-id` | `set_ospf_config` and `set_configured_bgp_router_id`, each refused while the other protocol's process is held |
| SR OS | the OSPF instance's own `router-id`, `""` where it holds none; the write sets the instance's | the BGP context's `router-id` | the `router "Base"` `router-id`, which "is used by both OSPF and BGP" | none in this contract |
| FortiOS | `router-id` in `config router ospf` | `router-id` in `config router bgp` | refused: no device-wide setting on the cited pages (unset, BGP takes the highest active address) | — |
| RouterOS | the OSPF instance's `router-id` (default `main`, a name for the `/routing/id` entry) | `router-id` on `/routing/bgp/instance` | the `main` entry of `/routing/id` | none in this contract |

The AS as a device setting: Junos OS `routing-options autonomous-system`, SR OS
`router "Base" autonomous-system`, both reported as `as_number`. Switch and appliance families:
Junos OS on EX (`routing-options router-id`) and FortiSwitch (BGP `router-id`, printed and carried)
show the configured BGP router ID; Catalyst SD-WAN "keeps the router id" without a quoted page;
Arista EOS, Aruba AOS-CX, Catalyst 9300, FortiGate, Meraki MX, Prisma SD-WAN and VeloCloud never
name it.

**Migration**: old shape — `get_bgp_config() -> BgpConfig`, `BgpConfig(False, 0)` for no
process, `enabled=False` removing the process on most families, `OspfConfig.router_id` the
chosen ID; new shape — `None` for no process and for its removal, `enabled=False` a held
switched-off process, the configured router ID only, the running ID a read of its own.
*Breaking for driver authors* and *Consumer action*, effective at once:

```python
# Before (0.13.0)
cfg = device.bgp.get_bgp_config()
if not cfg.enabled:          # no process, or a switched-off one
    ...
device.bgp.set_bgp_config(BgpConfig(enabled=False, as_number=0))  # "remove" on most families

# After (0.14.0)
cfg = device.bgp.get_bgp_config()
if cfg is None:              # no process
    ...
elif not cfg.enabled:        # a process held and switched off
    ...
device.bgp.set_bgp_config(None)   # removes the process
```

A test that read the chosen OSPF router ID from the record reads `get_ospf_router_id()`.

### P8 — capability protocol `OperatorLogin`: orders per level, nothing configured, the AAA model, the remote-login lines

**Item**: `P8`, capability protocol (`OperatorLogin`, new in 0.14.0).

**Need**: three families authorise commands per privilege level, and two of them account per
level too. The members write one order for every level and read that of the top level, so a
device whose levels hold different orders is changed on every level by a restore of the top
level's order. "Nothing configured" is a state of its own on three families (the device falls
back to its line or console authentication), yet the read reports it as `[]` or as
`[LOCAL_ACCOUNTS]`, and `[]` is refused on a write: a test cannot return to it. On one family
every order write switches on the device-wide AAA model, which no read reports. On another, the
login-order write switches every remote-login line to authenticate by the login order, and no
write puts a line's own mode back; the read then reports `[]` while the lines use another mode,
folding two settings into one value.

**Proposed design**:
```python
# OperatorLogin
def get_login_order(self) -> list[LoginSource] | None: ...
def set_login_order(self, order: list[LoginSource] | None) -> None: ...
def get_command_authorization(self, *, level: int | None) -> list[LoginSource] | None: ...
def set_command_authorization(
    self, order: list[LoginSource] | None, *, level: int | None
) -> None: ...
def get_accounting(self, *, level: int | None) -> list[str]: ...
def set_accounting(self, servers: list[str], *, level: int | None) -> None: ...
def get_aaa_model_enabled(self) -> bool | None: ...      # new
def set_aaa_model_enabled(self, enabled: bool) -> None: ...  # new
def get_remote_login_auth(self) -> list[RemoteLoginLine] | None: ...  # new
def set_remote_login_auth(self, modes: dict[str, RemoteLoginAuth]) -> None: ...  # new


class RemoteLoginAuth(StrEnum):
    """How a remote-login line is to authenticate: the request enum."""

    LOGIN_ORDER = "login_order"  # by the login order (get_login_order)
    PASSWORD = "password"        # by a password of the line's own
    NONE = "none"                # no authentication
    AS_HELD = "as_held"          # keep the mode the line holds, whatever it is


class RemoteLoginAuthKind(StrEnum):
    """How a remote-login line authenticates, as read: the result enum."""

    LOGIN_ORDER = "login_order"
    PASSWORD = "password"
    NONE = "none"
    UNKNOWN = "unknown"          # a mode word the driver does not recognise


@dataclass(frozen=True)
class RemoteLoginLine:
    """One remote-login line's authentication mode, as OperatorLogin reads it."""

    line: str              # the device's own name of the line, line range or line class; the key
    auth: RemoteLoginAuthKind
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| the login order | `get_login_order` | `set_login_order` | `set_login_order(None)` |
| the command-authorization order, per level | `get_command_authorization(level=…)` | `set_command_authorization(…, level=…)` | `set_command_authorization(None, level=…)` |
| the accounting servers, per level | `get_accounting(level=…)` | `set_accounting(…, level=…)` | `set_accounting([], level=…)` |
| the device-wide AAA model | `get_aaa_model_enabled` (new) | `set_aaa_model_enabled` (new) | the found value written back |
| the remote-login lines' modes | `get_remote_login_auth` (new) | `set_remote_login_auth` (new) | the found modes written back, keyed by line name |

*Per level.* `level` is the privilege level the order applies to, a number on the family's own
scale, a required keyword-only parameter with no default: the caller always states the scope.
`None` means, explicitly, every level, and is the only value on a family without levels: on a
write the order is written for every level the family authorises or accounts separately; on a read
the order every such level holds is returned. Where the levels hold different orders, a read with
`level=None` cannot state
one and raises naming the levels ("Ambiguous object"); the caller reads per level. A family
without levels refuses a non-`None` level per value, and a level outside the family's scale is
refused per value. The sentences "the read reports that of the top privilege level" go.

*Nothing configured.* Where "nothing configured" is a state of its own on the family (the
device then authenticates logins, or authorises commands, by its own line or console
configuration), the read returns `None` for it, per level where levels exist, and a write of
`None` removes the configured order and returns to it. `[]` stays a `ValueError` on the order
writes; `[LOCAL_ACCOUNTS]` stays an explicit local-only order. A family on which the device
applies a default order when none is configured reads that order, never `None`, and refuses a
write of `None` per value: the default order is written back explicitly, which reads the same.
The accounting servers are unchanged: `[]` already means "no accounting" and is the way to take
them away. On a family where it is not yet established whether "nothing configured" is a state of
its own, a device check settles it before the `feat!:` PR; until then a write of `None` is
refused per value there.

*The AAA model.* `get_aaa_model_enabled` reads the device-wide AAA model switch: `True`,
`False`, or `None` where the family has no such switch; it never raises for want of one.
`set_aaa_model_enabled` writes it and is refused (`NotSupportedError`) where the family has
none. The three order writes no longer switch it on: on a family with the switch, each is
refused per value while it is off, naming `set_aaa_model_enabled` (P1, "No side effects").
Switching it off while orders are held is allowed where the family's cited pages show the form
and its effect; where they show the form but document switching back as unsupported, or do not
state what it does to the held orders, a write of `False` is refused per value (settled by the
maintainer on 2026-12-11).

*The remote-login lines.* `get_remote_login_auth` returns one entry for each remote-login line
object that holds a mode, in no particular order: a line class, a line range or a single line,
each keyed by its name exactly as the device holds it, with the mode that object holds. A single
line with a view of its own is an entry of its own beside the range or class it sits in, and the
mode it runs with is its own entry's (the device's precedence, which the driver's docstring
states with its source). `None` means the family's remote logins always use the login order (it
holds no mode per line). `set_remote_login_auth(modes)` replaces the modes as a whole-set write, a
mapping keyed by the line object's name, so two entries of one name cannot arise: every line object
the read reports is in the request, and a held object left out is refused per value, naming it, so
an omission never carries a meaning; `{}` is therefore accepted only where the device holds no line
object. A name the device does not hold raises `KeyError` from the driver's own read, before any
write: the write changes modes and creates no line object. The read and the write take two enums
(`docs/architecture/precise-types-design.md`, "The cannot-tell member", rule 2): the read tags each
line with `RemoteLoginAuthKind`, whose `UNKNOWN` is a mode word the driver does not recognise,
reported, never raised and never mapped to another mode, as `UplinkTranslationState.UNKNOWN` is; the
write asks with `RemoteLoginAuth`, which has no cannot-tell member. Its `AS_HELD` is a choice of its
own: keep the mode the line holds, whatever it is; the write sends nothing for that line. A line
read as `UNKNOWN` is written back with `AS_HELD`. A read-back written back maps each
`RemoteLoginAuthKind` member to the `RemoteLoginAuth` member of the same name and `UNKNOWN` to
`AS_HELD`, so writing back the found modes, mapped in this way, sends nothing. `PASSWORD`
switches a line to the password it holds; a line that holds none is refused per value, since the
contract writes no line password. A mode is written only where the family's cited pages show its
form, otherwise refused per value. A family whose cited pages do not show the setting refuses both
members (`NotSupportedError`) until it is established whether it holds such lines; it never reads
`None` for "not read". On a family with such lines, `set_login_order` with an order is refused per
value while a line does not authenticate by the login order, naming the lines and
`set_remote_login_auth` (P1, "No side effects"); it no longer switches the lines, and
`get_login_order` reports the configured order whatever the lines use. Switching a line away from
the login order while an order is held is allowed: both are readable.

*Login use of the AAA servers.* On a family whose login order also needs a login flag on each
server it names and a device switch for logins through those servers, which nothing but logins
uses, these belong to the login order (P1, a leftover): `set_login_order` writes them for the
servers it names, and an order that leaves a server out takes them away from that server.

*One device list.* Where the device tries its servers in one order that every service using them
reads (`AaaClient.get_server_order`, P10), `get_login_order` reports the login servers in that
order, so the two members read one device list (question 12, *One device list*). Each write
refuses what would change the other's read, on the precedent of the shared router ID (P7):
`set_login_order` is refused per value while the server order does not hold the order's servers
in the order given, naming `AaaClient.set_server_order`, and it no longer reorders the
servers; `set_server_order` is refused per value while the held login order names servers whose
order the write would change, naming `set_login_order`. A test that changes both first writes a
login order without those servers, then the server order, then the login order.

**Mechanism**: extend
`OperatorLogin` is new in 0.14.0: its *Added* changelog row is amended in place, with no
deprecation, and no consumer of a released version has anything to do. The item is recorded as
`extend` because it adds members and parameters to that unreleased protocol. A defaulted field
cannot carry a level, a switch or a line's mode, so no lower rung fits. `RemoteLoginAuth`,
`RemoteLoginAuthKind` and `RemoteLoginLine` are new. `level` loses its default: the protocol is
unreleased, so making it required costs no consumer anything.

**Placement**: promote (maintainer change) — `testprotocols.operator_login`, with
`RemoteLoginAuth`, `RemoteLoginAuthKind` and `RemoteLoginLine` in `testprotocols.models.router`;
the unreleased row
amended; `GAPS.md` entries.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): the amended order members: core, as their unreleased rows are; the AAA
model pair (1 of 8; 1 of the 3 trigger families) and the remote-login pair (1 of 8; no trigger
family): documented per-method unsupported cases, each with its `GAPS.md` entry on the other 7.

**Affected**: `OperatorLogin`, composed by the managed router only (8 families). Counts, from the
reference corpus: command authorization per level on 3 of 8 families, accounting per level on 2
of 8; the other families refuse a level. `None` for nothing configured on 3 of 8; 4 read the
order the device applies; on 1 it is not established whether "nothing configured" is a state of
its own there (Device checks). The AAA model switch on 1 of 8; the other 7 read `None`.
The switch's off form is cited there, but documented as not recommended and not supported, its
effect on the held orders is not stated, and two pages disagree on how a remote login
authenticates afterwards; so `set_aaa_model_enabled(False)` is refused there (settled by the
maintainer on 2026-12-11). The remote-login lines: 1 of 8 holds a
mode per line; its driver reads and writes the login-order mode today, and whether its cited
pages show the other modes' forms is a device check (until then a write of another mode is
refused there); the other 7 refuse the pair until it is established whether they hold such
lines. The login flag, the login switch and the shared server order: 1 of 8.

**Neutrality evidence**: levels 0-15: IOS-XE (`aaa authorization commands <n> default`,
`aaa accounting commands <n> default`), OneOS6 (`aaa authorization command <level>`, accounting per
level) and VRP (`authorization-cmd <n> hwtacacs [local]` per level; its accounting is per domain);
none on Comware 7 (domain methods), Junos OS ("no privilege levels to authorise … separately"), SR
OS, FortiOS and RouterOS. Nothing configured as a state: IOS-XE (no
`aaa authentication login default` line; command authorization with no line), VRP (the admin
domain), Junos OS (an empty `authentication-order`). Not established: Comware 7, whose only evidence
is the `[]` read while the remote-login lines do not use scheme authentication (now the lines' own
read); its command authorization falls back to `authorization default`. The device's default order
read instead: SR OS (`radius tacplus ldap local`, from `show system security authentication`),
OneOS6, FortiOS and RouterOS (local accounts). The AAA model: IOS-XE `aaa new-model`, written at the
head of each order write, read by no member today; `no aaa new-model` is cited (Security Command
Reference: Commands A to C), "We do not recommend removing the aaa new-model command" (Command
Reference IOS XE 17.18.x, Catalyst 9400), and a technical note shows the device prompting
"Changing configuration back to no aaa new-model is not supported" (Doc ID 200173); the two
disagree on the line's login afterwards. The remote-login lines: Comware 7,
`authentication-mode scheme` in `line class vty` and in each `line vty` view that overrides it,
written by the login-order write; the other modes, `password` and `none`, are never written back.
Login use of the servers: RouterOS, `login` added to each named `/radius` entry's `service`, and
`/user aaa use-radius` (default `no`); the `/radius` order reordered with `mover`, and its `move`
command cited, "The entries are used in the order of the list" (RouterOS Manual 7.26).

**Migration**: none for a released consumer. A driver implements the parameters and the four
members, returns `None` for nothing configured where it is a state of its own, and stops writing
the AAA model, the lines' mode and the server order.

### P9 — capability protocol `SiteToSiteVpn`: hubs under a non-spoke role; turning a subnet off

**Item**: `P9`, capability protocol (`SiteToSiteVpn`, released) and model
(`SiteToSiteVpnConfig`, released).

**Need**: `SiteToSiteVpnConfig.hubs` "is only meaningful for `VpnRole.SPOKE`" (released). A write
that gives hubs with another role drops them without a word on every router family that
publishes the member, so the write does not read back and the caller is not told. And on a
family whose advertisement is an ordered prefix list, turning a subnet's flag off removes the
subnet's admitting entry; where a later held entry then decides the prefix, turning it back on
would add the admitting entry after that entry, which the write refuses: the found state cannot
be restored.

**Proposed design**: no new member; two sentences.

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| the overlay role and hubs | `get_vpn_config` | `set_vpn_config` | the found record written back |
| a subnet's advertisement | `get_vpn_config` (`VpnSubnet.advertise`) | `set_vpn_config` | the found flag written back |
| the exclusions | `get_vpn_exclusions` | `set_vpn_exclusions` | the found list written back |

*Hubs under another role* (the maintainer's decision of 2026-12-11). Hubs outside the spoke role are
shown on 2 of 8 router families, where a page of the family's operating system shows, as printed
design text or as an explicit statement, that a device in the hub role holds configured entries for
other hubs, and are probable on 1 more, whose unlabelled example is read that way (a device check).
The read changes on those 3: `get_vpn_config` reports the hubs the device holds entries for under
any role, with `unverified:` where no page shows how the entries print (a device check each). The
write is scoped by role. Under `VpnRole.SPOKE` it is unchanged. Under `VpnRole.HUB` a write carrying
hubs is accepted only on the family where the command that holds a hub entry is a cited interface
command with no role restriction (the probable family; its device check stays). On the other 2 it is
refused per value (`NotSupportedError`, naming the role): on one, the documented hub form is a
different object from the spoke form, one static entry per other hub beside the hub's own dynamic
entry for its spokes, while the spoke form writes one entry that holds one hub, so it would rewrite
the hub's dynamic entry and take one hub only; on the other, no page names the command that holds
the entries. On those 2 a read-back of a hub that holds entries for other hubs cannot be written
back whole: that is the stated gap, a `GAPS.md` entry on each ("hub entries under the hub role are
read, not written"), lifted by a page showing the hub's own form for an entry for another hub. Under
`VpnRole.DISABLED` a write carrying hubs stays refused, on every family. On the router families
whose pages are silent, a write carrying hubs under a non-spoke role is refused per value, before
any write: the hubs could not read back ("Reads back"), and the read reports none for such a role,
as today. A write with an empty hub list under a non-spoke role is accepted on every family, as
today; the family with no overlay role refuses the member as today. The appliance families'
behaviour is unchanged this cycle; their read and write of hubs under any role are the SD-WAN
appliance pass's (Out of scope).

The released and unreleased sentences the change touches, old → new:

- The module docstring (released): "role and hubs are semantically coupled (hubs are only meaningful
  for a spoke)" → "role and hubs are semantically coupled (a spoke's hubs on every family; under
  another role, the entries for other hubs a device in that role holds, where the family holds
  them)"; and "the hubs a spoke connects to" → "the hubs a spoke connects to (and a hub's entries
  for other hubs, where the family holds them)".
- `SiteToSiteVpn.set_vpn_config` (released): "The config is complete — role, hubs (spoke only,
  priority order)," → "The config is complete — role, hubs (a spoke's in priority order; a hub's
  entries for other hubs where the family holds them and its hub-role write form is cited),".
- `SiteToSiteVpn.set_vpn_config` (unreleased, amended in place): "Reading the configuration back
  (`get_vpn_config`) reports no hubs for any role but `VpnRole.SPOKE`, whatever hubs were written."
  → "Reading the configuration back (`get_vpn_config`) reports the hubs the device holds entries
  for, under any role. A write carrying hubs is accepted under `VpnRole.SPOKE`, and under
  `VpnRole.HUB` on a family whose hub-role form for an entry for another hub is cited; otherwise it
  is refused per value (`NotSupportedError`, naming the role). An empty hub list is accepted under
  every role."
- `SiteToSiteVpnConfig` (released): "`hubs` is only meaningful for `VpnRole.SPOKE` and is ordered by
  priority." → "`hubs` lists the hubs the device holds entries for, under any role; under
  `VpnRole.SPOKE` it is ordered by priority."

*Turning a subnet off.* On a family whose advertisement is a prefix list evaluated in order, a
write of `advertise=False` is refused per value, naming the entry, where a later held entry
would decide the subnet's prefix once the subnet's own admitting entry is removed: the write
that turns it back on would add its entry after that one and be refused, so the change could
not be undone (P1, "Undo"). This joins the refusals the member already states for a flag that
would not read back.

**Mechanism**: extend
A narrowing of a released member's behaviour, effective at once: a value it dropped is now
refused on the families that hold no hubs under another role, and one more value is refused (rung
5, recorded under *Breaking for driver authors*, as the narrowings of P7 of the unambiguous-members
proposal were). No signature changes. A lower rung would leave the silent drop. On the 3 families
that hold hubs under another role, the read's value changes: it reports held entries where it
reported `[]`. The released text gave `hubs` no meaning outside the spoke role, so the reworded
sentence is effective at once, with no selector period, on the precedent of a released read in this
document, P7's `OspfConfig.router_id`, whose value changes at once because the released text did
not state it; recorded as a *Breaking* changelog row with its *Consumer action*.

**Placement**: promote (maintainer change) — `testprotocols.site_to_site_vpn`
(the module docstring, `get_vpn_config`, `set_vpn_config`), `testprotocols.models.sdwan_appliance`
(`SiteToSiteVpnConfig`, one sentence reworded); each old → new text above.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): no new member; `get_vpn_config` and `set_vpn_config` keep their core
rows.

**Affected**: `SiteToSiteVpn`, composed by the managed router (8 families) and the SD-WAN appliance
(5). *Breaking for driver authors*: on the 3 families (2 shown, 1 more probable) whose hub-role
devices hold other hubs, the driver reads them under any role, and writes them under the hub role
on the 1 whose form is cited, refusing them per value on the other 2; on the other router
families a driver that dropped hubs for a non-spoke role refuses them; a driver on an ordered-list
family adds the refusal. *Consumer action*: on the 3 families, a test that compares a hub-role
device's `hubs` with `[]` reads the held entries; elsewhere a test that passed hubs with another
role passes an empty list. Released in 0.13.0: the member, the record, and "`hubs` is only
meaningful for `VpnRole.SPOKE`". Counts, from the reference corpus: of the 7 router families that
publish `set_vpn_config` (1 refuses it), hubs under any role read on 3 and written under the hub
role on 1 of them, the hub refusal under a non-spoke role on the other 6; of those 7, the subnet
refusal applies on the 2 with an ordered list, 1 holds an unordered one, on 1 the lines its driver
reads hold no such list, and on 3 whether the list is ordered is a device check. A device in the hub
role holding configured entries for other hubs, by that one test: shown on 2 of 8 router families (1
by printed design text on other releases of its operating system, a device check; 1 by a statement
in its own guide), 1 more probable (an unlabelled example in its own command reference, a device
check), silent on 4, and 1 has no overlay role. The appliance families are unchanged until their
pass.

**Neutrality evidence**: hubs for a non-spoke role dropped today on IOS-XE ("Hubs are only held for
a spoke"), Comware 7, VRP, OneOS6, Junos OS, FortiOS (a hub only for a spoke, one at most) and
RouterOS (a spoke needs exactly one hub; other roles' hubs not written); SR OS refuses
`set_vpn_config` (no overlay role model). Ordered prefix lists: IOS-XE
(`ip prefix-list <list> seq N permit|deny`, "entries evaluated by sequence") and RouterOS (IPsec
policies, first match); OneOS6 explicitly unordered ("the prefix list keeps no entry order", DB
§8.8.1); not established on Comware 7, VRP and Junos OS. A device in the hub role holding
configured entries for other hubs, per family. IOS-XE, probable: the command reference's example
for `ip nhrp shortcut` prints `ip nhrp nhs` beside `ip nhrp redirect` on one tunnel interface (IP
Addressing Services Command Reference [4000 Series ISRs]); the example is not labelled a hub, and
no page says the next-hop server it names is another hub; how the device's role is decided is not
stated. `ip nhrp nhs` is an interface configuration command with no role restriction (IP
Addressing Services Command Reference [4000 Series ISRs]), so a hub-role write sends it. FortiOS,
shown by printed design text and a
statement: a hub's static phase 1 entries for the other hubs, with `auto-discovery-forwarder`,
beside the dynamic one for the spokes (FortiOS 6.0.0 Handbook, "Example ADVPN configuration"), and
hubs that "build IPsec tunnels between them" (FortiOS 7.4.0 SD-WAN/SD-Branch Architecture for MSSPs,
"IPsec overlay"); no page prints the hub's `remote-gw` for them; the spoke form the driver writes is
one phase 1 holding one hub ("a hub only for a spoke, one at most"), so on a hub it would rewrite
the dynamic phase 1 for the spokes and take one hub only: the hub-role write is refused. VRP, shown
by a statement: "Static mGRE tunnels need to be set up between Hubs" (V300R019 CLI-based
Configuration Guide - VPN, Issue 13); no page names the command, so the hub-role write is refused.
Silent on Comware 7, OneOS6, Junos OS and RouterOS: no page shows a hub holding entries for other
hubs, and none forbids it. SR OS has no overlay role. Appliance families: Meraki MX writes hubs for
a spoke only; Prisma SD-WAN neither writes nor reads the hub list; FortiGate, VeloCloud and Catalyst
SD-WAN hold hub lists.

**Migration**: *Consumer action*: on the 3 families, read the held hubs of a hub-role device
rather than expect `[]`; elsewhere pass `hubs=[]` with a non-spoke role; read a refusal of
`advertise=False` as "this change could not be undone on this family".

### P10 — model: the tagged secret; `SnmpCommunity`, `AaaClient`, `AaaServerConfig`; the AAA server order

**Item**: `P10`, model (`Secret`, `SecretForm`, new; `SnmpCommunity`, new in 0.14.0;
`AaaServerConfig`, released as `RadiusServerConfig`) and capability protocol (`AaaClient`,
released as `RadiusClient`: two parameters widened, two members added).

**Need**: no read returns a secret, so a test cannot put back what it changed. `SnmpAgent` reads
communities with `name=None`, so `set_communities(get_communities())` is refused and a test that
changes the communities cannot restore them. `AaaClient` reads servers "without secrets", so a
test that removes or rewrites a server cannot register it again with its secret. Yet five router
families give the community in clear, and four print the AAA key in a stored form their
documented syntax takes as input. And on one family the login-order write reorders the device's
one list of AAA servers, which every service that uses them reads; no read reports the order and
nothing puts it back.

**Proposed design**:
```python
class SecretForm(StrEnum):
    """The form in which a read gives a secret."""

    CLEAR = "clear"                  # the secret itself
    DEVICE_STORED = "device_stored"  # the device's own stored text, for writing back to it
    UNREADABLE = "unreadable"        # the read gives no form a write can take


@dataclass(frozen=True)
class Secret:
    """A secret as a read gives it or a write takes it."""

    form: SecretForm
    text: str | None = field(default=None, repr=False)  # None exactly when form is UNREADABLE


@dataclass(frozen=True)
class SnmpCommunity:                 # new in 0.14.0; name retyped
    name: Secret = field(repr=False)
    access: SnmpAccess
    allowed_sources: tuple[str, ...] = ()


@dataclass
class AaaServerConfig:               # released as RadiusServerConfig; one defaulted field added
    name: str
    address: str
    port: int
    acct_port: int | None
    protocol: AaaProtocol = AaaProtocol.RADIUS
    secret: Secret = field(default=Secret(SecretForm.UNREADABLE), repr=False, kw_only=True)

# AaaClient, parameters widened
def add_server(
    self,
    name: str,
    address: str,
    secret: str | Secret,
    port: int | None = None,
    acct_port: int | None = None,
    protocol: AaaProtocol = AaaProtocol.RADIUS,
) -> None: ...
def update_server(
    self,
    name: str,
    *,
    address: str | None = None,
    secret: str | Secret | None = None,
    port: int | None = None,
    acct_port: int | None = None,
    protocol: AaaProtocol | None = None,
) -> None: ...

# AaaClient, new
def get_server_order(self) -> list[str] | None: ...
def set_server_order(self, names: list[str]) -> None: ...
```

*`Secret`* (P1, "Secrets"). `CLEAR`: `text` is the secret itself. `DEVICE_STORED`: `text` is
the device's own stored form (a cipher or hash text with its type marker, as the device prints
it), valid for writing back to the device it was read from; it is not a portable value, and a
test never compares it across devices. `UNREADABLE`: the read gives no form a write can take
(the device prints none, or prints a stored or masked form for which the family's documented
syntax has no input form); `text` is `None`. `text` is `None` exactly when `form` is
`UNREADABLE`; the record holds no check (rule C5), and a driver given a `Secret` that breaks it
raises `ValueError`. `text` is left out of `repr`, and no error holds it ("Error text"). A
family reads `DEVICE_STORED` only where its documented command syntax has an input form for
stored text, never on a form marked `unverified:`. One record serves every secret, so that later
secrets (a Wi-Fi passphrase, a PPPoE password) take it.

*On a write*, `CLEAR` text is written as the secret, and `DEVICE_STORED` text is written in the
family's input form for stored text; a family with no such form refuses `DEVICE_STORED` per value
(`NotSupportedError`). An `UNREADABLE` secret carries no text and is malformed on a write
(`ValueError`) in every family. On `AaaClient`, a plain `str` stays the clear secret, as released.

*`SnmpAgent`.* `SnmpCommunity.name` is the community string as a `Secret`: on a read in the form the
family gives it, on a write `CLEAR` or `DEVICE_STORED`. `set_communities(get_communities())` then
restores the found communities on a family that reads them as `CLEAR` or `DEVICE_STORED`; on a
family that reads `UNREADABLE`, a request holding an `UNREADABLE` community is malformed
(`ValueError`, naming its position, as above): the write would replace a held community it cannot
write back, and the caller supplies the string (P1, "Secrets"). `SnmpAgent` needs no add or remove
member: the list write is the way to take a community away. The sentences "the read reports the
communities … without their names" and "a read never returns it: `name=None` on every family" go;
the community is still left out of `repr`. On the family whose first community switches the SNMP
agent on (`ManagementServices` reports it), the member says so in a `lossy:` line: the device
imposes it.

*`AaaClient`.* `AaaServerConfig.secret` is the server's shared secret as the family gives it.
`list_servers` and `get_server` return it, and every driver fills it from its read: `UNREADABLE`
only where the family's read gives no form a write can take. The field's default serves a record
a caller builds without a secret, which indeed holds no form a write can take; a driver never
leaves it at the default for a secret it did not read. A family whose secret read is not yet
established is settled by a device check before the `feat!:` PR (Device checks). On a family whose
documented command prints the plain text of a secret stored in a reversible form, the read reports
that secret as `CLEAR`, obtained through that command and marked `unverified:` until a device check;
a secret stored there in a non-reversible form reads `UNREADABLE`, a per-value outcome. `add_server`
and `update_server` take the secret as a plain `str` (clear) or a `Secret`. A server removed by a
test is put back with `add_server(…, secret=found.secret)` where the read gave `CLEAR` or
`DEVICE_STORED`; where it gave `UNREADABLE`, the caller supplies the secret. The released
docstring sentences "*secret* is intentionally absent … re-set it via `update_server`" and "(without
secrets)" go. On the family whose `remove_server` also removes the accounting destination held at
the server's address, which `OperatorLogin.get_accounting` reports, the member says so; the
removal is not changed this cycle (Choices made by the author).

*The server order.* `get_server_order()` returns the names of the held servers (as
`list_servers` reports them) in the one order in which the device tries them for every service
that uses them; `[]` where the family holds such an order and no server is held; `None` where
the family holds no such device-wide order (each service names its servers in an order of its
own, as `OperatorLogin` does). `set_server_order(names)` writes that
order. *names* holds every held server once: a held server left out is refused per value
(`NotSupportedError`, naming it), so an omission never carries a meaning; a name given twice is
malformed (`ValueError`); a name the device does not hold raises `KeyError` from the driver's own
read, before any write. The way to take a change away is the found order written back. A family
whose cited pages do not show the setting refuses both members (`NotSupportedError`) until it is
established whether it holds such an order; it never reads `None` for "not read". The write is
sent where the cited pages show its form, otherwise refused per value. On a family where
`OperatorLogin.get_login_order` reports its servers in this order, the two read one device list:
`set_server_order` is refused per value while the held login order names servers whose order the
write would change, naming `OperatorLogin.set_login_order`, and `set_login_order` is refused while
the server order does not hold its servers in the order given (P8).

**Mechanism**: extend
`AaaServerConfig.secret` is a defaulted field on a released record (rung 3): released readers and
drivers compile unchanged. The widened parameters of `add_server` and `update_server` are values
going in, widened with no narrowing to follow (`str` stays the clear form): every implementer
accepts `Secret` too, so a driver changes its signature (*Breaking for driver authors*, rung 5,
`extend`). The server-order pair is two new members of a released protocol (rung 5), with the
stub `raise NotSupportedError("AAA server order")` as the migration line. `SnmpCommunity` is new
in 0.14.0: its *Added* row is amended in place, with no deprecation. A field holding the secret
as plain text would leave its form unstated, so no lower rung fits. `SecretForm` is one enum for
the read and the write although `UNREADABLE` is a member only a device reports: a recorded
exception to the request/result rule (`docs/proposals/README.md`, question 12; the cannot-tell
member's rule 2), the maintainer's decision of 2026-12-11, recorded in
`docs/architecture/precise-types-design.md` by the `feat!:` PR. The reason: one `Secret` type lets
a value that was read be written back unchanged, which the Undo principle rests on; two types would
make every restore convert. The write rejects `UNREADABLE` with `ValueError`.

**Placement**: promote (maintainer change) — `Secret` and `SecretForm` in
`testprotocols.models.networking`, exported from `testprotocols.models`; `SnmpCommunity` in
`testprotocols.models.router`; `AaaServerConfig` in `testprotocols.models.radius`;
`testprotocols.snmp_agent`, `testprotocols.aaa_client`; `GAPS.md` entries for the families that
read `UNREADABLE`.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): the `Secret` fields and the retyped `SnmpCommunity.name`: core, as
their members' rows are; the server-order pair: a documented per-method unsupported case (1 of 8; no
trigger family), with its `GAPS.md` entry on the other 7.

**Affected**: `SnmpAgent`, composed by the managed router only (8 families); `AaaClient`, composed
by the managed router (8) and the managed switch, through the released `RadiusClient` alias, on the
9 switch reference families that implement it (a set other than the 7 switch families that compose
the routing capabilities of P2 to P7; "switch families" below means these 9). *Breaking for driver
authors*: an `AaaClient` driver accepts `str | Secret` and fills `secret` from its read, and adds
the server-order pair or its stub; an `SnmpAgent` driver reads the community in its form. The
`RadiusClient` and `RadiusServerConfig` aliases follow, being the same classes. Released in 0.13.0:
`RadiusClient.add_server(secret: str)`, `update_server(secret=None)`, `RadiusServerConfig` with no
secret field. Counts, from the reference corpus. SNMP community on the router families: `CLEAR` on 5
of 8 (on 1 the print taken from a knowledge-base article of the same operating system, whose read
by the driver's request is a device check), `DEVICE_STORED` on 2 of 8 (on 1 the input form derived
from the vendor's published schema, and restored only on the device it was read from, since the
family's own pages say such a value "cannot be copied and pasted" and is node-specific; a device
check), `UNREADABLE` on 1 of 8, because its pages state the stored input only by a length rule, not
as the form the device prints (Settled by the maintainer); of the 7 read, 2 from other
sources of the same operating system. AAA shared secret on the router families: `DEVICE_STORED` on 4
of 8 (one of them also reads `CLEAR` where the key is held in clear), `CLEAR` on 3 of 8 (on 1
through a plain-text read of the primary server's secret, shown in a knowledge-base article of the
same operating system, a device check, a masked key there reading `UNREADABLE`; on 1 through the
generic option that shows sensitive values, a device check; on 1 through its documented decrypt
command, `unverified:`, a device check, a non-reversible stored form there reading `UNREADABLE`
per value), `UNREADABLE` on 1 of 8 (a page showing the stored input for the key lifts it; Settled
by the maintainer). On the 9 switch families the field is filled where sourced: `DEVICE_STORED` on
1; `UNREADABLE` on 6 (write-only on 2, an input form unverified on 1, no read stated on 3); on 2 the
read of the secret is not established in the reference driver, and a device check settles it before
the `feat!:` PR (Device checks). The server order: 1 of 8 router families holds one device-wide
order, written today by the login-order write; its reorder form and its use by every service are
cited. The other 7 router families and the 9 switch families refuse the pair until it is established
whether they hold such an order.

**Neutrality evidence**: SNMP community. IOS-XE: the running configuration line
`snmp-server community string [view view-name] [ro | rw] [access-list-number]` carries the string
(`CLEAR`). Comware 7: `snmp-agent community { read | write } [ simple | cipher ] community-name`
(`DEVICE_STORED`, `cipher` the input form). VRP: prints the community as cipher text after `cipher`,
but its quoted syntax `snmp-agent community { read | write } community-name …` has no cipher input
form; a community of 88 characters "is processed as cipher text by default", while the printed
example is shorter (CR Issue 15 §23.1.18), and the configuration-file listings print the cipher
text with no keyword, in two forms that differ, `%^%#…%^%#` in one example and `%@%@…%@%@` in
the other (V300R019 CLI-based Configuration Guide - Network Management and Monitoring, Issue 12)
(`UNREADABLE`; Settled by the maintainer). OneOS6: `show snmp community` "prints the string
in clear" (DB §2.6.9) (`CLEAR`; an encrypted input form `<encryption>` 1 is also documented, DB
§2.6.2). Junos OS: the configuration examples hold the community in clear ("SNMP Communities"), and
`show snmp` and `show configuration snmp` print a v1/v2c community in clear, a v3 community name
obfuscated (CLI Reference pages) (`CLEAR`; whether the driver's `display set` form prints it alike,
and the access the read needs, since keys and passwords print as `SECRET-DATA` without the secret
permission, are device checks). SR OS: a hashed key (`"<…> hash2"`); the community's key leaf
takes "clear text or encrypted formats" as input (derived from the vendor's published schema, YANG
`nokia-types-sros` `encrypted-leaf` and `nokia-conf-system-security-snmp`, major release 24); the
Classic CLI Command Reference Guide 24.10.R1 has the `hash2` input keyword for that CLI and says a
`hash2` value "cannot be copied and pasted", the Basic System Configuration Guide 24.10.R1 that the
`hash2` scheme "is node-specific" (`DEVICE_STORED`, restored only on the device it was read from; a
device check). FortiOS: `config system snmp community`, `set name <string>`, typed `string` (FortiOS
7.2.0 CLI Reference), printed in clear by `show system snmp community` (a FortiGate knowledge-base
article) (`CLEAR`; the REST body the driver reads is a device check). RouterOS:
`/snmp community print value-list` shows `name` (`CLEAR`). The agent switched on by the first
community: IOS-XE; that it stays on after the last community is removed is said only in an advisory
for the vendor's earlier operating system (IOS 12.0S to 12.3), not counted (a device check).

AAA shared secret. IOS-XE: `key {0 string | 6 string | 7 string} string`, Security CR
(`DEVICE_STORED` for types 6 and 7; `CLEAR` for type 0). Comware 7:
`key { accounting | authentication | authorization } { cipher | simple } string` (`DEVICE_STORED`).
VRP: `radius-server shared-key cipher`, `hwtacacs-server shared-key cipher` ("the command takes
both"; a cipher text serves only the feature it was set for) (`DEVICE_STORED`). OneOS6:
`radius-server <host> <shared-key> [{clear-text|encrypted|clear-text-AES-256|encrypted-AES-256}]`
(DB §2.3.1) (`DEVICE_STORED`). SR OS: the MD-CLI User Guide's section on pasting printed output back
says only that `info` output can be pasted into a load file, and the guides state the stored input
for encrypted secrets in general only (`UNREADABLE`; Settled by the maintainer). Junos OS: a
`$9$` secret, `secret password;` with no `$9$` input shown, its `$9$` form printed with
`## SECRET-DATA` on the RADIUS and TACACS+ pages, a print form only, so no `DEVICE_STORED`;
`request system decrypt password` prints the plain text of a `$9$` value (CLI Reference), through
which the read reports `CLEAR` (`unverified:`; the privilege the command needs, and that a
non-reversible stored form, where a master password is configured, cannot be read and reports
`UNREADABLE`, are device checks). FortiOS: the plain secret
through `?plain-text-password=1` on the REST read of `user radius` (`secret`) and `user tacacs+`
(`key`), for the primary server only (a Fortinet Community article; the field names in the FortiOS
7.2.0 CLI Reference) (`CLEAR`); a masked `ENC …` value written back becomes a new key
(`UNREADABLE`); a FortiGate article shows `set key ENC <text>` entered for a TACACS+ server, but the
read gives only the mask, and stored text is bound to the device's private-data encryption key;
`set secret ENC …` for a RADIUS server is printed only for other operating systems of the vendor
(FortiNAC-F 7.6.0, FortiSwitch, FortiManager 8.0.2), not counted.
RouterOS: `/radius add … secret=…`, a plain `string`; sensitive values, the `/radius` `secret`
among them, are left out of print and export unless `show-sensitive` is given, which needs the
`sensitive` policy (RouterOS Manual 7.26) (`CLEAR` by that generic rule; Device checks). The
accounting destination removed with its server: Junos OS. Switch families: Arista EOS (`key 7 …`,
"either in clear text or as an encrypted" input) `DEVICE_STORED`; Junos OS on EX `$9$` as on the
router (`UNREADABLE`); Aruba AOS-CX and FortiSwitch write-only ("the passkey is write-only", "the
unit prints no secret"); Aruba Instant On, Omada and UniFi write it with no read stated; Catalyst
9200 (prints `key 7 …`, not read by the driver) and Meraki MS (`secret` among the server fields;
whether the read returns it is not stated) are device checks. The server order: RouterOS, the one
`/radius` list ("The entries are used in the order of the list", for every service that uses
RADIUS), reordered by the login-order write with `mover`; `move` cited (RouterOS Manual 7.26).

**Migration**: *Breaking for driver authors*: an `AaaClient` driver widens the two parameters, fills
`secret` and adds the server-order pair or its stub; an `SnmpAgent` driver returns the community as
a `Secret`. A test that passed a `str` secret is unchanged. A test that restored a server or the
communities by hand reads the secret and writes it back. *Consumer action*: a comparison of a read
`AaaServerConfig` with a hand-built one fails once the read fills `secret`; a test compares the
fields it cares about, not whole records.

### P11 — capability protocol `DeviceLifecycle`: `remove_image`; the way back after an upgrade or a reset

**Item**: `P11`, capability protocol (`DeviceLifecycle`, released; its image members are new in
0.14.0).

**Need**: `stage_image` places an image on the device and no member removes it, so a test that
stages an image leaves it on the device's storage. The way back after `upgrade_firmware` and
after `factory_reset` is not stated, though it differs by family: one family keeps no previous
image, two families stage into a second bank and so overwrite the image held there.

**Proposed design**:
```python
# DeviceLifecycle, new
def remove_image(self, image_id: str) -> None: ...
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| a staged image | `list_images` | `stage_image` | `remove_image` (new) |
| the next-boot image | `list_images` (`next_boot`) | `activate_image`, `rollback_image` | `activate_image` with the found next-boot image |
| the running software | `DeviceInfo.software_version` | `upgrade_firmware` (a lever) | stated below |
| the configuration | `export_configuration` | `import_configuration`, `factory_reset` | `import_configuration` of the exported archive |

*`remove_image(image_id)`* deletes the staged image *image_id* from the device's storage; it is then
absent from `list_images`. Raises `KeyError` where no image of that id is held. The image the device
runs and the image set to boot next are refused per value (`NotSupportedError`, naming the image),
on every family and before any write: the contract never removes either, whatever the device would
allow. A family that holds its images in banks, where staging replaces the image of the other bank,
refuses the member (`NotSupportedError`); its docstring states that staging replaces the other
bank's image and that getting that image back needs the caller's own copy of it. A family whose
cited pages show no removal form refuses the member and is a `GAPS.md` entry.

*`upgrade_firmware`*, a sentence: on a family that publishes the staged members, the way back is
`activate_image` with the previously running image, then `reset`; on a family that keeps no
previous image, the way back is staging the previous version again (an image the driver staged
earlier stays listed and can be activated again by its id); on a bank family, the previous image
is in the other bank until the next staging.

*`factory_reset`*, a sentence: the way back is `import_configuration` of an archive
`export_configuration` returned before; what that archive does not hold (keys, logs, other
stored data, per family) is not restored.

*`activate_image` and `rollback_image`*, a sentence: on a family that saves the running
configuration to the startup configuration when it sets the boot image, the member also saves
every pending configuration change; the driver states it in a `lossy:` line (not fixed this
cycle: Choices made by the author).

**Mechanism**: extend
A new member of a released protocol (rung 5): *Breaking for driver authors*, with the stub as
the migration line. The image members it pairs with are new in 0.14.0, so the sentences on them
change no released text; the sentences on `upgrade_firmware` and `factory_reset` add what the
docstrings left unstated. No lower rung removes an image.

**Placement**: promote (maintainer change) — `testprotocols.device_lifecycle`; `GAPS.md` entries.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): `remove_image`: a documented per-method unsupported case (6 of 8; 2 of
the 3 trigger families), with its `GAPS.md` entry on the 2 bank families, whose devices have no form
for it.

**Affected**: `DeviceLifecycle`, composed by the managed router (8 families) and the CPE gateway
(5), the two archetypes this cycle reaches. *Breaking for driver authors*: every driver adds
`remove_image`, or the stub `raise NotSupportedError("image removal")`. Released in 0.13.0:
`DeviceLifecycle` with `factory_reset`, `reset`, `finalize_boot`, `wait_for_boot`; `list_images`,
`stage_image`, `activate_image`, `rollback_image` and `upgrade_firmware` on this protocol are new in
0.14.0. Counts, from the reference corpus: the 6 router families that hold images as files all have
a cited removal form now, so `remove_image` is sent on 6 of 6 (on 1 a directory removal, on local
and FTP storage only; on 2 the form keeps the file in a recycle bin unless its flag to bypass the
bin is given, a flag the cited form has; on 1 two pages disagree on whether the removed file can be
recovered, a device check). The 2 bank families refuse the member. The configuration is saved on
activation on 1 of 8. On the CPE gateway families `remove_image` is implemented where sourced,
otherwise refused for now.

**Neutrality evidence**: images as files: IOS-XE (a file on flash, boot variable), Comware 7 (an
`.ipe` package decompressed into `.bin` images; the driver answers "N" to the device's "delete …
now?" prompt, so the package stays), VRP (a file, `startup system-software`), Junos OS (a package in
`/var/tmp/`), SR OS (a directory `cf3:/images/<id>/` of `.tim` files; `file remove [url]` and
`file remove-directory` cited), RouterOS (an `.npk` package file in the driver's directory; the
Files page `remove` cited, verified, and the REST form `DELETE /rest/file/<name>`, RouterOS Manual
7.26). Removal forms: IOS-XE `delete [/force] [/recursive] filesystem:file` (Configuration
Fundamentals Command Reference "D through E", which says a deleted file is marked deleted; the
System Management Configuration Guide 17.18.x says it cannot be recovered); Comware 7
`delete [ /unreserved ] file`, to the recycle bin without `/unreserved` (File system management
commands); VRP `delete [ /unreserved ] [ /force ]` in the user view, the same bin (CR Issue 15
§4.11.13); Junos OS `file delete filename` (CLI Reference); SR OS
`file remove-directory <url> recursive [force]`, on local and FTP URLs (MD-CLI Command Reference and
Basic System Configuration Guide 24.10.R1). Two banks: FortiOS (default and backup partitions;
staging writes the backup, `execute restore secondary-image`) and OneOS6 (installing as alternate
"overwrites the alternate flash bank"). No previous image: RouterOS. The configuration saved on
activation: IOS-XE (`write memory` after the `boot system` lines).

**Migration**: *Breaking for driver authors*: `remove_image` or its stub.

### P12 — capability protocol `TrafficShaping`: `NORMAL` removes a held priority; a limit of `0` removes what the limit put on

**Item**: `P12`, capability protocol (`TrafficShaping`, released) and model (`ShapingRule`,
released): two sentences.

**Need**: that a write of `ShapingPriority.NORMAL` to a rule holding a priority removes that
priority is what six router families do, but the text says only that `NORMAL` "sends no priority
command" to a rule or family that holds none; a driver could leave a held priority in place, and
a restore of a rule found with no priority would then not restore it. And on seven router
families `set_uplink_bandwidth` binds the driver's shaping policy or filter to the uplink beside
writing the rates, and a later limit of `0` removes the rates only: the binding stays, the
shaping rules keep applying on that uplink, and no read reports it.

**Proposed design**: no new member.

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| the shaping rules | `get_shaping_rules` | `set_shaping_rules` | `set_shaping_rules([])` |
| a rule's priority | `ShapingRule.priority`, `priority_level` | `set_shaping_rules` | the rule written with `NORMAL` (below) |
| an uplink limit | `get_uplink_limits` | `set_uplink_bandwidth` | `set_uplink_bandwidth` with `0` in the direction |
| the policy or filter bound to the uplink | through the two rows above | `set_uplink_bandwidth`, `set_shaping_rules` | removed when neither the rules nor a limit need it (below) |
| the declared capacity | `get_uplink_declared_capacities` | `set_uplink_declared_capacity` | both directions `None` |
| the client limit | `get_global_client_limit` | `set_global_client_bandwidth` | the found value written back |

*`NORMAL`.* On a family where "no priority" is the device's default scheduling, a write of
`NORMAL` (with `priority_level` `None`) to a rule that holds a priority removes it, so the rule
reads back `NORMAL`: the two are one device state there. On a family whose rule with a limit
holds `NORMAL` as a level of its own on its scale, `NORMAL` is written as that level, which the
driver's docstring states with its source; and a family that documents no value for `NORMAL`
where the rule has a limit refuses it per value, as the record already states ("Nothing
picked").

*A limit of `0`.* `set_uplink_bandwidth` with `0` in a direction takes away what the limit write put
on the uplink for that direction. The policy or filter the driver binds to the uplink belongs to the
shaping rules and the limit together (P1, "Undo": a leftover of both, which nothing else uses): it
is removed when neither holds anything that needs it, that is, after a limit of `0` while no shaping
rule is held and no other direction's limit needs it, and after `set_shaping_rules([])` while no
limit is held. While one of them still needs it, it stays, and the driver's docstring states that.
The unbind is sent where the family's cited pages show its form; elsewhere the write sends what it
sends today, the binding stays, and the driver states that in a `lossy:` line; the family is a
`GAPS.md` entry (Choices made by the author). Where the unbind is sent, a limit of `0` takes two
steps, the direction's rates and then the unbind (and the removal of the policy or filter, where
the family holds it as an object of its own); a step rejected raises naming it, the driver puts
nothing back, and the state is the steps applied before it ("Write outcome").

**Mechanism**: extend
A narrowing of released docstrings, effective at once, with no signature change (rung 5,
recorded under *Breaking for driver authors* as P7 of the unambiguous-members proposal
recorded its narrowings). The `NORMAL` sentence amends the unreleased changelog row of the
`ShapingRule.priority` retype; the `0` sentence narrows the released `set_uplink_bandwidth`.

**Placement**: promote (maintainer change) — `testprotocols.models.sdwan_appliance`
(`ShapingRule`), `testprotocols.traffic_shaping` (`set_uplink_bandwidth`).

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): no new member; `set_uplink_bandwidth` and `ShapingRule` keep their
core rows.

**Affected**: `TrafficShaping`, composed by the managed router (8 families) and the SD-WAN appliance
(5). *Breaking for driver authors*: a driver that left a held priority or the uplink's binding in
place removes it. Counts, from the reference corpus: `NORMAL` removes a held priority on 6 of 8
router families (on 2 of them inferred from the rule being rebuilt; a test is added where one is
missing); on 1 `NORMAL` with a limit is the device's middle level; on 1 `NORMAL` with a limit is
refused. The binding stays after `0` on 7 of 8; the 8th writes the two rates only. Of the 7, the
unbind form is cited on 6 (on 3 of them by the generic delete or remove rule the pages state, a
device check each) and the binding is removed there; on 1 no page shows it, and the binding stays
there after the write, stated in a `lossy:` line, until a page shows the form. The declared-capacity
pair stays refused on all 8, and the client limit refused on all 8. On the appliance families the
sentences apply as written; their one-direction declared capacity is deferred (Out of scope).

**Neutrality evidence**: `NORMAL` over a held priority: IOS-XE negates the held `priority` or
`bandwidth remaining` line; Comware 7 and VRP rebuild the behaviour with no `queue` line; OneOS6
negates the lines not wanted; Junos OS deletes `then forwarding-class`; SR OS deletes `action fc`.
FortiOS writes `NORMAL` as the value `medium` where the rule has a limit; RouterOS refuses `NORMAL`
with a limit (no documented neutral level on its 1-8 scale). The uplink binding left after `0`:
IOS-XE `service-policy output <policy>`; Comware 7 `qos apply policy <p> outbound`; VRP
`traffic-policy <p> outbound`; OneOS6 `service-policy output <p>`; Junos OS the output filter; SR OS
the egress `filter ip` (and `default-action accept` on a new filter); RouterOS a mangle mark rule
and two queue-tree queues. FortiOS writes the two bandwidth fields only. The unbind: IOS-XE
`no service-policy output <policy>` (Quality of Service Solutions Command Reference); Comware 7
`undo qos apply policy <p> outbound` (QoS commands); VRP `undo traffic-policy outbound`, with no
policy name (CR Issue 15 §22.1.52); Junos OS and SR OS by the generic `delete` of the filter
statement (Junos OS on EX4300 and QFX5100, 19.1R1, prints
`delete interfaces <if> unit <u> family inet6 filter output <name>`; the SR OS Classic CLI Command
Reference Guide 24.10.R1 prints `no filter [ip <id>]` for its CLI, while the driver's MD-CLI has
the generic `delete` only); RouterOS `remove` of the queue-tree queues, cited, and of the mangle
rule by the generic rule (RouterOS Manual 7.26, where a `max-limit` of `0` "means no limit");
OneOS6 not in the cited pages (neither the interface `no service-policy output` nor
`no bandwidth`), and two of its pages disagree on whether the interface `bandwidth` limits traffic
or is informational.

**Migration**: *Breaking for driver authors*: remove a held priority on `NORMAL`, and the
uplink's binding once neither the rules nor a limit need it.

### P14 — capability protocol `NatRules`: the NAT interface marks and the 1:1 uplinks

**Item**: `P14`, capability protocol (`NatRules`, released as `ApplianceNat`): four new members
and three new types, for the two NAT settings P1's sweep found.

**Need**: on one router family, `set_outbound_rules` marks the rule's uplink as the outside of
the translation and every other addressed routed interface as the inside, where they hold no
mark. On another, `set_one_to_one_rules` switches 1:1 translation on at each uplink a rule
names. No read reports either setting and no write removes it, so a test that writes a rule and
then removes it leaves the marks or the switch on the device. Other NAT rules on the device rely
on the marks, and every 1:1 mapping on an uplink relies on its switch, so by P1's test each is a
setting of its own, with its own read, write and way to take it away.

**Proposed design**:
```python
class NatInterfaceRole(StrEnum):
    """Which side of the translation an interface is marked as."""

    INSIDE = "inside"    # traffic arriving here is translated when it leaves by an outside one
    OUTSIDE = "outside"  # traffic leaving here is translated


@dataclass(frozen=True)
class NatInterfaceMark:
    """One interface's NAT mark, as NatRules reads it."""

    interface: str           # the routed interface name, as RoutedInterfaces lists it; the key
    role: NatInterfaceRole


@dataclass(frozen=True)
class OneToOneUplinkState:
    """Whether one uplink applies the 1:1 mappings, as NatRules reads it."""

    uplink: str              # the uplink name (testprotocols.wan_uplinks); the key
    enabled: bool


# NatRules, new
def get_nat_interface_marks(self) -> list[NatInterfaceMark] | None: ...
def set_nat_interface_marks(self, marks: list[NatInterfaceMark]) -> None: ...
def get_one_to_one_uplink_states(self) -> list[OneToOneUplinkState] | None: ...
def set_one_to_one_uplink_enabled(self, uplink: str, enabled: bool) -> None: ...
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| the interfaces' inside and outside marks | `get_nat_interface_marks` (new) | `set_nat_interface_marks` (new) | the list written without the mark |
| whether an uplink applies the 1:1 mappings | `get_one_to_one_uplink_states` (new) | `set_one_to_one_uplink_enabled` (new) | the write with `enabled=False` |

*The marks.* `get_nat_interface_marks()` returns every routed interface that holds a mark, one
entry each, in no particular order; `[]` means no interface holds one; `None` means the family
holds no such marks (its NAT rules apply without them). `set_nat_interface_marks(marks)`
replaces the held marks within the read's reach: a listed interface gets its role, and a held
mark not listed is removed, as the capability's other list writes do. Two entries of one
interface are malformed (`ValueError`); an interface the device does not hold raises `KeyError`
from the driver's own read, before any write. The key is the routed interface name as
`RoutedInterfaces` lists it. An outbound rule's `uplink` is an uplink name
(`testprotocols.wan_uplinks`), a different key: on a family with marks, the driver resolves the
uplink to the routed interface traffic leaves through, as its rule write already does, and
every refusal names that routed interface.

*The 1:1 uplinks.* This pair follows the capability's own precedent,
`get_uplink_translation` / `set_uplink_translation(uplink, enabled)`.
`get_one_to_one_uplink_states()` returns one entry for every uplink the device holds, in no
particular order, keyed by the uplink name (`testprotocols.wan_uplinks`), the key
`OneToOneNatRule.uplink` uses; `enabled` says whether the device applies the 1:1 mappings there.
`[]` means the device holds no uplink. `None` means the family holds no such switch per uplink (a
1:1 mapping applies by its rule alone). `set_one_to_one_uplink_enabled(uplink, enabled)` switches
one uplink; no other uplink changes. An uplink the device does not hold raises `KeyError` from the
driver's own read, before any write; writing the state the uplink already reports sends no write.
The two pairs differ on purpose: a mark is an object that is held or not, so leaving it out of a
list replace removes it, as in every list replace of the capability; the switch is a state every
uplink has, so it is set one uplink at a time and nothing is ever switched off by being left out.

*The dependent writes.* `set_outbound_rules` is refused per value, before any write, while the
rule's uplink does not hold the `OUTSIDE` mark, or an addressed routed interface other than an
outside one does not hold the `INSIDE` mark (the rule's inside is every routed interface other
than the uplink), naming the interfaces and `set_nat_interface_marks`. `set_one_to_one_rules` is
refused per value while a rule's uplink reads `enabled=False` in
`get_one_to_one_uplink_states()`, naming it and `set_one_to_one_uplink_enabled`; a rule whose
`uplink` is `None` or the deprecated `"any"` (both mean any uplink) needs every uplink the device
holds enabled. Neither rule write sets the marks or the switch any more (P1, "No side effects").
On the family with the marks the static translations depend on them too: the family's own
static-translation task marks an inside and an outside interface (Neutrality evidence). So
`set_one_to_one_rules`, `set_one_to_many_rules` and `set_port_forwarding_rules` are refused per
value there, before any write, while a rule's uplink does not hold the `OUTSIDE` mark, or the routed
interface whose subnet holds a rule's `lan_ip` does not hold the `INSIDE` mark, naming the
interfaces and `set_nat_interface_marks`; a rule whose `uplink` is `None` or the deprecated `"any"`
needs the `OUTSIDE` mark on every uplink the device holds. Which interfaces the device needs marked
for a static translation is a device check.
Removing a mark or switching an uplink off while rules that need it are held is allowed: both
are readable, the rule stays listed, and its translation does not apply there.

*Reach.* A family whose cited pages do not show the setting refuses both members of the pair
(`NotSupportedError`) until it is established whether it holds the setting; it never reads
`None` for "not read". A mark is removed, or an uplink switched off, only where the family's
cited pages show that form; elsewhere such a write is refused per value. A write
rejected at any step raises naming the step; the driver puts nothing back.

**Mechanism**: extend
Four new members of a protocol released under its former name, `ApplianceNat` (rung 5), with
the stubs as the migration line; `NatInterfaceRole`, `NatInterfaceMark` and
`OneToOneUplinkState` are new. The refusal
narrows the released `set_one_to_one_rules`, `set_one_to_many_rules` and
`set_port_forwarding_rules` and the unreleased `set_outbound_rules`, effective at once. No lower
rung fits: a field of a rule record would give one device setting as many writers as there are
rules.

**Placement**: promote (maintainer change) — `testprotocols.nat_rules` (the four members and the
two refusals), `testprotocols.models.router` (`NatInterfaceRole`, `NatInterfaceMark`,
`OneToOneUplinkState`); `GAPS.md`
entries for the families that refuse.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): the marks pair (1 of 8; 1 of the 3 trigger families) and the
1:1-uplink pair (1 of 8; no trigger family): documented per-method unsupported cases, each with its
`GAPS.md` entry on the other 7; the narrowed rule writes: core, as their rows are.

**Affected**: `NatRules`, composed by the managed router (8 families) and the SD-WAN appliance
(5). *Breaking for driver authors*: every driver adds the four members or their stubs
(`raise NotSupportedError("NAT interface marks")`, `raise NotSupportedError("1:1 NAT uplinks")`);
a driver that set the marks or the switch stops and refuses while they are missing. *Consumer
action*: on the family with the 1:1 switch, a test switches the uplinks on with
`set_one_to_one_uplink_enabled` before its 1:1 rules; on the family with the marks, a test sets
them with `set_nat_interface_marks` before its outbound, 1:1, one-to-many and port-forwarding
rules. Released in 0.13.0: `ApplianceNat` with
`set_one_to_one_rules`, `set_one_to_many_rules` and `set_port_forwarding_rules`;
`set_outbound_rules` and the `NatRules` name are new in 0.14.0. Counts, from the reference corpus:
the marks are written today on 1 of 8 router families and the 1:1 switch on another 1 of 8; on each,
the setting's form and its removal form are cited, and the read is implemented from the lines the
driver already parses, with `unverified:`, since no page shows how the read reports it (a device
check). The other 7 router families and the 5 appliance families refuse each pair until it is
established whether they hold the setting (Device checks).

**Neutrality evidence**: the marks, IOS-XE: `interface <i>` / `ip nat outside` on each rule's uplink
lacking it, and `ip nat inside` on every addressed interface that holds neither mark; the driver
reads the outside marks today only to resolve an uplink of `"any"`; no `no ip nat inside` or
`no ip nat outside` is sent; `no ip nat { inside | outside }` is cited (IP Addressing Services
Command Reference [4000 Series ISRs]). The static translations depend on the marks: the task
"Configuring Static Translation of Inside Source Addresses" sets `ip nat inside source static` and
then marks one interface `ip nat inside` (step 6) and another `ip nat outside` (step 10) (IP
Addressing Configuration Guide, Cisco IOS XE 17.x, "Configuring NAT for IP Address Conservation").
The 1:1 switch, Comware 7: `interface <i>` / `nat static enable` on each target interface, never
undone (no `undo nat static enable` is sent); `undo nat static enable` is cited (NAT commands).

**Migration**: *Breaking for driver authors*: the four members or their stubs; stop writing the
marks and the switch from the rule writes. *Consumer action*: as above.

### P13 — capability protocol `AccessLists`: the bound list, bind and unbind; an open binding

This item stands alone: it rests on P1 (the "Undo" and "No side effects" rules) and on P3 (the
table of what the contract can put on an interface, whose last row names this item's unbind
form), and on nothing else in this document, so that it can move to a proposal of its own
without editing the others.

**Item**: `P13`, capability protocol (`AccessLists`, new in 0.14.0).

**Need**: `set_acl` writes the rules of a binding and `get_acl` reads them, but neither says
which device list a binding holds. Two cases cannot be undone. First, a shared list: where the
binding held a list that other bindings also name, `set_acl` gives the binding a list of its own
(or refuses), so after the write the binding no longer names the shared list, and no member can
make it name it again. Second, a list bound by another hand: on two router families an empty
`set_acl` unbinds whatever list the slot holds, on the others it leaves a list it did not bind,
so `set_acl([])` means two things, and a binding a test removed cannot be put back. P3's table
of what the contract can put on an interface has no member for a filter another hand bound.

**Proposed design**:
```python
# AccessLists, new
def get_bound_list(self, binding: AclBinding, direction: AclDirection) -> str | None: ...
def set_bound_list(
    self, binding: AclBinding, direction: AclDirection, list_name: str | None
) -> None: ...
```

| Thing managed | Read | Write | Way to take it away |
| --- | --- | --- | --- |
| the rules a binding filters with | `get_acl` | `set_acl` | `set_acl` with an empty list, where the list carries the driver's mark |
| which device list a binding holds | `get_bound_list` (new) | `set_bound_list` (new) | `set_bound_list(…, None)` |

*`get_bound_list(binding, direction)`* returns the device's own name of the list the binding
holds in *direction*, whoever bound it; `None` where the binding holds no list in that
direction. A family with no list object a binding can name (its filter is a block of rules or
policies of the binding's own) refuses both members (`NotSupportedError`), so that `None` keeps
one meaning: no list is bound to the slot. Two bindings that return one name share that list.

*`set_bound_list(binding, direction, list_name)`* makes the binding hold the list
*list_name*, an existing list the device holds (`KeyError` where it holds none of that name),
in *direction*, replacing the list the slot held. Where the slot held the driver's own list (one
carrying the driver's name mark) that no other binding names, that list is deleted, as
`set_acl([])` deletes it. `list_name` `None` unbinds the list the slot holds, whoever bound it,
and deletes it only where it carries the driver's mark and no other binding names it; a list
without the mark stays on the device. The member writes no rule: what the binding then filters
is what `get_acl` reports of the list. A family with no list object refuses the member
(`NotSupportedError`). A family whose cited pages do not show the unbind form refuses `None` per
value. The member is refused per value while the slot holds a setting no read reports (P1),
naming it. A write rejected at any step raises naming the step; the driver puts nothing back.

*`set_acl` with an empty list*, one meaning on every family: it takes away what the capability
manages, the slots holding a list with the driver's mark and the marked objects, as the module
states. Where the slot holds a list without the mark (bound by another hand), `get_acl` reports
that list's rules, so an empty `set_acl` could not read back empty: it is refused per value
(`NotSupportedError`), naming the list and `set_bound_list(binding, direction, None)`, which
takes such a binding away. The two families that unbind any list at the slot today stop doing
so.

*Undoing `set_acl` on a shared list.* The binding found holding a shared list (its name from
`get_bound_list`) is given a list of its own by `set_acl`; the test restores it with
`set_bound_list(binding, direction, found_name)`, which binds the shared list again and deletes
the driver's own copy.

*An open binding*, stated: a binding that lets unmatched traffic through reads back as its rules
followed by an allow-any rule. Writing that read back gives the same read and the same traffic
treatment, with the open end written as an explicit allow-any rule (the driver's closing
deny-all then follows it and matches nothing).

**Mechanism**: extend
`AccessLists` is new in 0.14.0: its *Added* changelog row, and the row on the shared list of
`set_acl`, are amended in place, with no deprecation; no consumer of a released version has
anything to do. Recorded as `extend` because it adds two members to that unreleased protocol.
A field on the rule record cannot name a list, and the binding is a device object of its own
(P1, "Undo"), so no lower rung fits.

**Placement**: promote (maintainer change) — `testprotocols.access_lists`; the unreleased rows
amended; `GAPS.md` entries for the families that refuse.

*Core threshold* (every trigger family and 5 of 8 router families; Release and migration, *Placement
against the core threshold*): `get_bound_list` and `set_bound_list`: core (6 of 8, every trigger
family among them); on the 2 rule-block families each is a documented per-method unsupported case,
with its `GAPS.md` entry.

**Affected**: `AccessLists`, composed by the managed router only (8 families); the deprecated
`SwitchAcl` keeps its released behaviour. Counts, from the reference corpus: 6 of 8 router families
hold a list object a binding names; 2 hold rule blocks of the binding's own and refuse both members
(one of them already refuses a write to a list another binding's rules also name). The bind is sent
on all 6 with the form their `set_acl` already uses. The unbind form is cited on 1 of the 6, by
slot, with no list name; the drivers of the other 5 name one, and whether each named form is on
a cited page is not recorded in the reference corpus and is a device check made before the
`feat!:` PR, a
family whose form is not cited refusing `None` per value. The open-binding read with a trailing
allow-any is confirmed on 8 of 8. On two of the six list families the binding's behaviour was
recorded at the level of the empty `set_acl` only; the bound-list read and the shared-list case
there are checked in the reference drivers (Device checks).

**Neutrality evidence**: list objects: IOS-XE named ACLs (`ip access-group <name> in|out`, unbound
by `no ip access-group`; today an empty write unbinds "every slot of the binding (whatever list it
held)"); Comware 7 numbered or named ACLs (`packet-filter`, `undo packet-filter`; today "every list
bound at the slot is unbound"); VRP ACLs (`traffic-filter`, `undo traffic-filter`; today "a binding
to another list, and that list, are left alone"); OneOS6 named ACLs
(`no ip access-group { in | out }`, one list per slot, no list name, Data Book Ed. 17.1); Junos OS
firewall filters (`delete … filter input|output`); SR OS `filter ip-filter` and `ipv6-filter`
objects a binding names, where a filter another binding names is "neither rebuilt nor deleted". Rule
blocks: FortiOS (a block of firewall policies per binding; it refuses per value a list one of whose
policies also names another interface) and RouterOS (filter rules in a chain reached by a jump). An
open binding reads with a trailing allow-any on all eight families.

**Migration**: none for a released consumer. A driver implements the two members, or refuses them
where the family has no list object, and narrows its empty `set_acl` as above.

**Release** (carried with the item if it moves): the *Added* row of `AccessLists` and the
*Breaking for driver authors* row on `set_acl`'s shared list are amended in place; `GAPS.md`
entries for the two rule-block families (both members).

## Out of scope

Deferred, each to be recorded when this cycle closes; every "refused for now" below is a
`GAPS.md` entry naming the family and the member.

- **SD-WAN appliance pass** (after 0.14.0): the undo inventory of the capabilities only the
  appliance composes; the one-direction declared capacity of `TrafficShaping`; `StaticRoute`
  `distance` and the interface next hop on the appliance families whose pages do not show them
  now; the read and write of hubs under any role on the appliance families that hold such a list
  (P9; on the router families the read comes in this cycle on the 2 of 8 shown and the 1 more
  probable, the write under the hub role on 1 of them, and on the other 2 it is refused per value
  with a `GAPS.md` entry).
- **Managed switch pass**: the undo inventory of the switch-only capabilities; a
  `LinkAggregation.remove_group` under an identifier the device assigns (on all eight router
  families the caller chooses it); the members this proposal leaves refused for now on the
  switch families (P2 to P7).
- **CPE gateway pass**: the undo inventory, the largest; the upgrade in one action; the Wi-Fi
  passphrase and `PppoeCredentials.password` as tagged secrets (P10's `Secret` is shaped for
  them); the members refused for now on the gateway families (P5, P6, P11).
- `StaticRoute` forms still not statable: a discard or blackhole entry, a next hop learned from
  DHCP, a next hop in another routing instance. They keep raising and stay on the gaps list.
- The vendor-documentation review of `unverified:` marks, per vendor, after 0.14.0.
- A way for a read to say why it leaves objects out, after 0.14.0.
- Several gateways on a DHCP pool, after 0.14.0.
- Any `testoperations` operation over the new members (a restore helper, a wait for a switch),
  among them the restore mapping of the remote-login modes (`RemoteLoginAuthKind` to
  `RemoteLoginAuth`, `UNKNOWN` to `AS_HELD`), a transition that belongs in `testoperations` under
  rule C6 of the precise-types design (P8).
- `WanMode.UNKNOWN`, carried on a write, outside rule 2 of "The cannot-tell member"
  (`docs/architecture/precise-types-design.md`): a released member this proposal does not touch.
  It is recorded beside `StpMode` for a split into a request enum and a result enum (rung 5), a
  `GAPS.md` addition of this cycle (Release and migration); P8 no longer cites it as a precedent.

## Release and migration

- **All in 0.14.0**, already a MINOR release. 0.14.0 waits for every item, P13 included.
- **Breaks of released forms**, each with its reason and migration line as written in its item:
  - P2: `StaticRoute` keyword-only, `next_hop` renamed `gateway`, `interface` and `distance`
    added, the name a label; a stated departure from the deprecation period (two identities for
    one route cannot coexist, and a re-add by name would silently add a path). Migration: build
    the record by keyword; move a route by a removal and an add.
  - P7: `get_bgp_config()` and `get_ospf_config()` return `… | None`; a stated departure (the
    opt-in selector's legacy form cannot tell "absent" from "switched off"). Migration: handle
    `None`. The write parameters widened to `… | None`.
  - P7: `enabled=False` means a held switched-off process, refused where none can be held;
    `OspfConfig.router_id` the configured ID only. Migration: remove with `None`; read the
    running ID with `get_ospf_router_id()`.
  - P3: `""` on a `RoutedInterface` write removes the primary address (the released text was
    silent; the drivers treated it as "not given"); a recorded departure. *Consumer action*: a
    caller that passed `""` to leave the address alone now removes it; pass the held address to
    change only the state or the MTU.
  - P9: hubs with a non-spoke role refused rather than dropped, on the router families that hold
    none under such a role; on the 3 that hold them (2 shown, 1 more probable), a hub-role read
    reports the held entries where it reported `[]`, the released sentences reworded, and a
    hub-role write carrying them is accepted on 1 of them and refused on 2; one more
    refusal of `advertise=False`. Migration: read the held hubs, or pass `hubs=[]`.
  - P1, P3, P5, P6, P12 and P14: the narrowed behaviours of released writes (no zone firewall, DHCP
    service or interface service switched on implicitly; no driver-added reserved range; `DROP`
    refused where it does not read back; the one-object pair; the `delete_zone` refusal; `NORMAL`
    and `0` taking away what they should; the side-effect refusals on
    `RoutedInterfaces.set_interface` and `ApplianceNat`/`NatRules.set_one_to_one_rules`,
    `set_one_to_many_rules` and `set_port_forwarding_rules`; on the
    family with interface services, `RoutedInterface.enabled` the interface's own state). Migration:
    as each item states. The same treatment reaches writes new in 0.14.0, amended in place with no
    consumer action: `NatRules.set_outbound_rules` (P14), the `OperatorLogin` writes (P8: the AAA
    model, the remote-login lines, the login use of the servers, the server order, the accounting
    audit flags) and `FlowExport.set_flow_export` (P1: the record fields, the collector port and
    source).
  - P10: `AaaClient.add_server` and `update_server` take `str | Secret` (implementers widen; a
    caller passing `str` is unchanged).
  - P4: `RedundancyGroup` gains three required keyword-only fields, `secondary_virtual_ips`,
    `priority` and `preempt`; a construction that does not name them raises `TypeError`, a stated
    departure (a hand-built record would otherwise take held settings away through defaults).
    Migration: name the three fields in every construction; read the group and write it back
    with the changed field.
  - P10: the defaulted field `AaaServerConfig.secret` changes equality: a read that fills it no
    longer equals a hand-built record. Migration: compare fields, not whole records.
- *Breaking for driver authors*, new members with their stubs: `RoutedInterfaces.remove_interface`
  (P3); `GatewayRedundancy.remove_group` (P4); `FirewallZones.remove_forwarding`,
  `get_zone_firewall_enabled`, `set_zone_firewall_enabled` (P5);
  `InterfaceDhcp.get_dhcp_service_enabled`, `set_dhcp_service_enabled` (P6);
  `Ospf.get_ospf_router_id`, `Bgp.get_bgp_router_id`, `get_configured_bgp_router_id`,
  `set_configured_bgp_router_id`, `get_device_router_id` (P7); `DeviceLifecycle.remove_image` (P11);
  the key form of `StaticRoutes.remove_static_route` (P2);
  `RoutedInterfaces.list_interface_services`, `set_interface_service_enabled` (P3);
  `NatRules.get_nat_interface_marks`, `set_nat_interface_marks`, `get_one_to_one_uplink_states`,
  `set_one_to_one_uplink_enabled` (P14);
  `AaaClient.get_server_order`, `set_server_order` (P10). On the unreleased `OperatorLogin` the new
  members `get_aaa_model_enabled`, `set_aaa_model_enabled`, `get_remote_login_auth` and
  `set_remote_login_auth` are amended into its *Added* row (P8).
- *Added*: `Secret`, `SecretForm` (P10); `RedundancyGroup.secondary_virtual_ips`, `priority`,
  `preempt` (P4); `AaaServerConfig.secret` (P10); `InterfaceService` (P3); `NatInterfaceRole`,
  `NatInterfaceMark`, `OneToOneUplinkState` (P14); `RemoteLoginAuth`, `RemoteLoginAuthKind`,
  `RemoteLoginLine` (P8, amended into the unreleased row).
- *Changed*: the docstrings of `StaticRoutes`, `RoutedInterfaces`, `RoutedInterface`, `NatRules`,
  `FlowExport`, `GatewayRedundancy`, `RedundancyGroupStatus`, `FirewallZones`, `InterfaceDhcp`,
  `InterfaceDhcpConfig`, `Bgp`, `Ospf`, `BgpConfig`, `OspfConfig`, `SiteToSiteVpn`,
  `SiteToSiteVpnConfig`, `AaaClient`, `AaaServerConfig`, `DeviceLifecycle`, `TrafficShaping`,
  `ShapingRule`, and of the members P1's table names; `docs/archetypes/README.md` and question 8
  of `docs/proposals/README.md` (P1).
- *Deprecated*, each with a `DEPRECATIONS.md` row, earliest removal six months after 0.14.0:
  - `testprotocols.static_routes:StaticRoutes.remove_static_route(name)` — replacement: the key
    form (`destination_cidr`, `gateway`, `interface`, `vrf`); at removal the member takes the key
    alone, keyword-only; kind `parameter` (P2);
  - `RoutedInterface.ip_address` and `subnet` (`""`: no primary address) — replacement:
    `str | None`, `None` no primary address (announced); kind `field` (P3).
- *Amended register row* (unreleased, never doubled): `OspfConfig.router_id` — the announced
  `None` means "none configured", and "a device that chooses a router ID reports it" goes (P7).
- *Consumer action*: P2 (build `StaticRoute` by keyword, read `gateway`, move a route by a removal
  and an add, remove by the key); P3 (pass the held address when writing the state or the MTU);
  P5 and P6 (switch the zone firewall or the DHCP service on first, on a family that has the
  switch; list the gateway as a reserved range where wanted); P7 (handle `None`; remove with
  `None`; read the running OSPF router ID with its member); P9 (read a hub-role device's held hubs
  on the 3 families that hold them; `hubs=[]` with a non-spoke role elsewhere);
  P3 (switch an interface's service on first, on the family with such services); P14 (switch the 1:1
  uplinks on before the 1:1 rules, on the family with that switch; set the marks before the NAT
  rules, on the family with the marks); P4 (read a held group and
  write it back with the changed field, rather than a hand-built record; compare a read group
  field by field); P10 (compare a read `AaaServerConfig` field by field, as its `secret` is now
  filled).
- **Unreleased changelog rows amended in place**: `OperatorLogin` (P8); `SnmpAgent`,
  `SnmpCommunity` (P10); `AccessLists` and the `set_acl` shared-list row (P13);
  `StaticRoutes.remove_static_route(vrf)`, the `list_static_routes` row on two routes sharing one
  `(vrf, name)`, the `StaticRoute.name` rows on the prefix-as-name rule (*Changed* and *Consumer
  action*) and the `StaticRoute` `vrf` and `probe` row (P2); the docstrings row stating what the
  paired reads report "a disabled BGP or OSPF process … the chosen router ID … hubs outside the
  spoke role" (P7, P9); the `ShapingRule.priority` row (P12); the `DeviceLifecycle` image members
  row (P11).
- **Recorded departures**, each the maintainer's decision of 2026-12-11: the `StaticRoute` break
  (P2); the `None` return of the two configuration reads (P7); the three required keyword-only
  fields of `RedundancyGroup` (P4); `""` on a `RoutedInterface` write removing the held primary
  address (P3). Recorded exception, the same date: `SecretForm` one enum for read and write (P10).
  All are recorded by the `feat!:` PR beside the departures of 2026-12-10 in
  `docs/architecture/precise-types-design.md`.
- **`GAPS.md` entries**, per member and family set, each lifted when the family's page arrives:
  - Every documented per-method unsupported case of the placement table below, on each family
    that refuses the member, stating that the member is below the core threshold; the entries
    listed per item follow.
  - P2: the write of an interface next hop, 2 of 8 router families; the second distance-like
    setting on 1 router family and 2 appliance families; the per-route preference beside the
    per-next-hop one, 1 router family (the read raises on it) and the switch family of the same
    operating system (listed with the per-route preference not reported, a `lossy:` line; lifted in
    the switch pass); the appliance and switch families whose pages show neither. The entry of
    2026-12-09 ("`StaticRoute`: several next hops, and an interface as next hop") is closed by P2;
    on the 2 router families that still refuse an interface next hop on read it is narrowed to that
    remainder.
  - P3: `remove_interface`, 1 of 8 router families, and on 5 more the interface kinds beyond those
    P3 names as cited (among them the Ethernet sub-interface on 1); the
    switch families without a cited removal form; the interface-service pair, 7 of 8 router families
    and the 7 switch families until it is established whether they hold such services.
  - P4: `remove_group`, 2 of 8 router families; the writes of the new fields where a family's
    cited pages do not show their form.
  - P5: `DROP` within one zone, from the management zone to the device and with the `any` zone, 1
    router family; `set_zone_firewall_enabled(True)` where no held firewall profile, or more than
    one, holds the zone pairs, 1 router family, lifted by a member that names the profile;
    `remove_forwarding` on the CPE gateway families without a cited form.
  - P6: `set_dhcp_service_enabled(False)` while DHCP configuration is held, 1 router family.
  - P7: `enabled=False`, 1 of 8 router families for BGP and 2 of 8 for OSPF (the family whose
    device has no off state, and the family whose BGP command reference has no off form, refuse by
    design, not a gap), and the shared families whose grading establishes no off form; the running
    OSPF router ID, 3 of 8; the running BGP router ID, 3 of 8; the removal of a configured BGP
    router ID, 1 router family; `get_device_router_id` on 3 router families until a page shows
    a device-wide router ID setting, and on the 10 switch and appliance
    families that compose `Bgp`, with the trigger that a family composing `Ospf` without `Bgp`
    whose pages show the setting OSPF falls back to brings the member's home back for review (it
    sits on `Bgp`, which such a family does not compose); the configured BGP router ID on 8 switch
    and appliance families.
  - P8: per-level orders on the families without levels are not gaps (the device has none); the
    AAA model's switch-off, 1 family; the remote-login pair, 7 of 8 until established; the
    other modes' forms, 1 family; a write of `None` for the login order on the 1 family where
    "nothing configured" is not yet established.
  - P10: the `UNREADABLE` families, 1 of 8 for the SNMP community and 1 of 8 for the AAA secret,
    and 6 of the 9 `AaaClient` switch families for the AAA secret; the server-order pair, 7 of 8
    router families and the 9 `AaaClient` switch families until established.
  - P9: hubs under a non-spoke role, refused on 4 router families whose pages are silent, until a
    page shows whether their hub-role devices hold entries for other hubs; "hub entries under the
    hub role are read, not written" on 2 router families, until a page shows the hub's own form for
    an entry for another hub.
  - P11: none on the router families (the 2 bank families refuse by design, not a gap).
  - Beside the `StpMode` entry of 2026-12-07: `WanMode`, both the request and the result enum of
    the released WAN members, its `UNKNOWN` carried on a write, recorded for a split into a
    request enum and a result enum (rung 5), as the round-one review noted.
  - P12: the removal of the uplink binding, 1 router family, lifted by a page showing the
    interface's unbind of its output policy.
  - P13: both members on 2 rule-block families; `set_bound_list(…, None)` on each family whose
    unbind form proves uncited.
  - P14: the two `NatRules` pairs, 7 of 8 router families and 5 appliance families until
    established; a mark's removal or an uplink's switch-off where its form is not cited.
- **Dated deltas** in `docs/architecture/managed-router-protocol-design.md` (every item),
  `static-routes-protocol-design.md` (P2), `bgp-protocol-design.md` (P7),
  `l3-switch-protocol-design.md` (P3, P4, P6, P7 on the switch families) and
  `site-to-site-vpn-protocol-design.md` (P9).
- **Precondition of the `feat!:` PR** (the maintainer's decision of 2026-12-11): the grading of
  `enabled=False` on the 10 switch and appliance families that compose `Bgp` and the 7 switch
  families that compose `Ospf`: what `enabled=False` does today on each, and whether an off form is
  sourced under the source rule; and what the removal (`None`) sends on each, and whether that
  removal form is sourced. Its result is recorded, before the `feat!:` PR is reviewed, as dated
  deltas in `bgp-protocol-design.md` and `l3-switch-protocol-design.md` (the dated-deltas
  convention above) and in this proposal's record; `enabled=False` is implemented where it
  establishes the off form and refused per value where it does not, and the removal likewise.
- **Reference corpus**, before the `feat!:` PR merges: every router driver implements or refuses
  each new and changed member with its cited source, and the switch, appliance and CPE gateway
  drivers do so for the shared members; each refusal "for now" is a `GAPS.md` entry; the device
  checks below are recorded per family, not guessed. Those implementations have the plugin driver
  shape and acknowledge every call: they check the device's immediate response, raise on a
  rejection, require a published positive acknowledgement, and read no state back after a write
  (`docs/archetypes/README.md`, "The reference corpus").
- **Placement against the core threshold** (C1 of the round-one review). The managed router's core
  threshold is every trigger family and 5 of the 8 router families (`docs/archetypes/README.md`,
  "The evidence bar"). A member counts on a family where the family implements it on a setting the
  device holds; a read that returns `None` because the family holds no such setting, and a refusal,
  do not count. A member below the threshold is a documented per-method unsupported case, with its
  `GAPS.md` entry on each family that refuses it; none becomes a tier. This PR adds only the
  proposal file, so the manifest rows of `docs/architecture/managed-router-protocol-design.md` ("12.
  Landing manifest") are updated by the `feat!:` PR with exactly these placements. Changed members
  keep the placement of their rows (core). Each item's *Core threshold* paragraph states the same.

| Member | Item | Router families | Trigger families | Placement |
| --- | --- | --- | --- | --- |
| `remove_static_route` (key form) | P2 | 8 of 8 | 3 of 3 | core |
| `remove_interface` | P3 | 7 of 8 | 2 of 3 | documented per-method unsupported case |
| `list_interface_services`, `set_interface_service_enabled` | P3 | 1 of 8 | 0 of 3 | documented per-method unsupported case |
| `remove_group` | P4 | 6 of 8 | 1 of 3 | documented per-method unsupported case |
| `remove_forwarding` | P5 | 7 of 8 (every family that composes `FirewallZones`) | 3 of 3 | core |
| `get_zone_firewall_enabled`, `set_zone_firewall_enabled` | P5 | 1 of 8 | 1 of 3 | documented per-method unsupported case |
| `get_dhcp_service_enabled`, `set_dhcp_service_enabled` | P6 | 3 of 8 | 2 of 3 | documented per-method unsupported case |
| `get_bgp_router_id` | P7 | 5 of 8 | 3 of 3 | core |
| `get_configured_bgp_router_id`, `set_configured_bgp_router_id` | P7 | 8 of 8 | 3 of 3 | core |
| `get_device_router_id` | P7 | 5 of 8 | 1 of 3 | documented per-method unsupported case |
| `get_ospf_router_id` | P7 | 5 of 8 | 3 of 3 | core |
| `get_aaa_model_enabled`, `set_aaa_model_enabled` | P8 | 1 of 8 | 1 of 3 | documented per-method unsupported case |
| `get_remote_login_auth`, `set_remote_login_auth` | P8 | 1 of 8 | 0 of 3 | documented per-method unsupported case |
| `get_server_order`, `set_server_order` | P10 | 1 of 8 | 0 of 3 | documented per-method unsupported case |
| `remove_image` | P11 | 6 of 8 | 2 of 3 | documented per-method unsupported case |
| `get_nat_interface_marks`, `set_nat_interface_marks` | P14 | 1 of 8 | 1 of 3 | documented per-method unsupported case |
| `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled` | P14 | 1 of 8 | 0 of 3 | documented per-method unsupported case |
| `get_bound_list`, `set_bound_list` | P13 | 6 of 8 | 3 of 3 | core |

Of the 27 new members, 7 are core and 20 are documented per-method unsupported cases; the key form
of `remove_static_route` is a changed member, core as its row shows. The `None`
forms of the four process reads and writes (P7) are core on 8 of 8, as their rows are.

## Reviewer questions

0. **Neutrality.** Vendor and tool names appear only in Neutrality evidence; the use case is a
   neutral id; no consumer, customer or site is named. Counts are per family set.
1. **Recorded decisions.** The items amend: "Read and write reach" (P1 narrows its clause that a
   removal takes the neutral parameters with it, for the removals this proposal adds or changes); P7
   of the unambiguous-members proposal (it brought the released pairs under "Read and write reach";
   P1 brings the same writes under "Undo" and "No side effects"); the managed-router design's
   `OperatorLogin` "top privilege level" read (P8); the static-routes design's name as the handle
   (P2); the harmonisation proposal's P2 row for `OspfConfig.router_id` (P7: `None` now "none
   configured"). The four departures (P2, P7, P4, P3) and the `SecretForm` exception (P10) are the
   maintainer's decisions of 2026-12-11, recorded beside the departures of 2026-12-10. New evidence
   for each reopening is the item's Need. Rule C1 is kept: nothing in `testprotocols` warns or
   checks; the name form of `remove_static_route` warns in each driver, as
   `LinkAggregation.remove_group` does; `Secret` holds no check (C5).
2. **Vendor and tool neutrality.** Each item grades the eight router families of the managed
   router's list, and P2 to P7, P9, P10, P12 and P14 grade the shared families of the switch,
   appliance and gateway lists where the evidence reaches them.
3. **Placement ladder.** Rung 3 beside rung 5 in P10 (`secret`). Rung 5 for
   every item: `extend` (new members; narrowings of released docstrings, effective at once; P8 and
   P13 amend unreleased protocols) and `deprecate` (P2's name form). Four stated departures (P2,
   P7, P4's required fields, P3's `""`). No rung 6: every concern has an owning capability,
   including the switches P5, P6 and P8 add, which are prerequisites of that capability's own
   writes.
4. **Correct home.** All in `testprotocols`: the meanings are contract meanings every consumer
   reads. No `testoperations` change.
5. **Overlap with capability protocols.** `remove_interface` beside `set_interface` (the only
   writer of a routed interface); the interface-service pair on `RoutedInterfaces`, since the
   service is what holds the routed interfaces and no other capability reads it; `remove_group`
   beside `set_group`; `remove_forwarding` beside `set_forwarding`; the zone firewall switch is
   not `ManagementServices` (a read of management services) nor `ConfigOwnership`; the DHCP
   service switch is not `DhcpServer` (the host-side server of other archetypes); the AAA model
   and the remote-login lines are `OperatorLogin`'s (they decide how operators log in), the server
   order `AaaClient`'s (the server registry); the NAT marks and the 1:1 uplinks are `NatRules`'
   (no other capability writes NAT); the BGP router ID pair sits beside `BgpConfig` and, on the
   shared families, beside `OspfConfig.router_id` (question 11), and `get_device_router_id` beside
   it on `Bgp`: it exists to make BGP's fallback readable, and `Bgp` is composed wherever that
   question arises, though OSPF falls back to the same setting; `remove_image` beside
   `stage_image`; `set_bound_list` beside `set_acl`. A physical port's state stays on its own
   `RoutedInterface` record (P1), with no new member.
6. **Overlap with operations.** None: no `testoperations` operation reads or writes static routes,
   redundancy groups, zone pairs, the DHCP switch, the router IDs, NAT marks, login lines, the
   server order or the bound list. A restore helper is out of scope.
7. **One consumer, and why now.** The need is the maintainer's: an archetype new in 0.14.0 should
   start complete. The substitute for a second consumer is the neutrality evidence across the eight
   router families and the shared families. Why now: the managed router is unreleased, so its own
   members change free; the released members it shares already carry breaking rows in 0.14.0; and
   each later change would need a deprecation. **Corpus impact** per new member, router families,
   with the vendor pages and the follow-up pages of 2026-12-11 folded in, and with the sources of
   each family's own operating system for other releases and platforms counted as the maintainer
   settled: `remove_interface` 7 of 8 (5 of them for the kinds
   their pages show), the interface-service pair 1 of 8, `remove_group` 6 of 8, `remove_forwarding`
   7 of 8, the zone firewall switch 1 of 8 (6 read `None`, 1 refuses the capability), the DHCP
   switch pair 3 of 8 (on 2 of them its read from another release or platform of the same
   operating system; 5 read `None`),
   `get_ospf_router_id` 5 of 8, `get_bgp_router_id` 5 of 8, the configured BGP router ID written on
   8 of 8 (its value read from a cited page on 4, with `unverified:` on 4), `get_device_router_id`
   5 of 8, hubs under any role read on 3 of 8 (2 shown, 1 more probable) and written under the hub
   role on 1, the AAA model 1 of 8 (7 read `None`), the remote-login pair 1 of 8, the server-order
   pair 1 of 8, the NAT-mark pair 1 of 8, the 1:1-uplink pair 1 of 8, `remove_image` 6 of 8 (2
   refuse by design), the key form of `remove_static_route` 8 of 8, `set_bound_list` binding on 6 of
   8 and unbinding on 6, the `None` reads 8 of 8. On 4 of the families counted for
   `remove_interface`, on 4 for `remove_group` and on 3 for the uplink unbind (P12), the form rests
   on a generic delete or remove rule the pages state, and a device check confirms it; each form
   taken from another source of the family's operating system carries one too. What still refuses,
   and what lifts it: `remove_interface` on 1 family whose pages disagree (a device check), and the
   interface kinds no page shows on 5 (a page each); `remove_group` on 2 (a page each, or on one a
   device check that removing each setting's line removes the group); the switch-offs the pages show
   doing more than switching off, refused on 2 families, as the maintainer settled; the running BGP
   router ID on 3 (a page showing its output). For the removals the reason is missing pages, not a
   family without the concern: they are documented operations of each family, and the refusals are
   `GAPS.md` entries lifted page by page. Seven pairs are held by one family each: the zone firewall
   switch and the AAA model, which read `None` on the families that compose their capability and
   hold none, and five pairs (the interface service, the remote-login lines, the server order, the
   NAT marks, the 1:1 uplinks) that refuse on the other 7 until it is established whether they hold
   the setting (Settled by the maintainer). They rest on question 12, *One meaning*: where a driver
   would otherwise interpret (here, write a setting the read does not show), the item adds a member,
   "also when only one reviewed family shows the concept today", and the other families report a
   fixed value or refuse. Each pair, and `remove_interface`, `remove_group`, `remove_image`, the
   DHCP service pair and `get_device_router_id`, is below the core threshold: a documented
   per-method unsupported case with its `GAPS.md` entry, never a tier (Release and migration,
   *Placement against the core threshold*: 7 core members, 20 below). They are proposed at 1 of 8
   because "No side effects" requires a setting a write depends on to have its own members, wherever
   the sweep found the dependency. The members a family's device has no form for (`remove_image` on
   the bank families) refuse by design.
8. **Every write verifiable.** Each new write names its paired read: `remove_interface` /
   `list_interfaces`; `set_interface_service_enabled` / `list_interface_services`;
   `remove_group` / `list_groups`; `remove_forwarding` / `list_forwarding`;
   `set_zone_firewall_enabled` / `get_zone_firewall_enabled`; `set_dhcp_service_enabled` /
   `get_dhcp_service_enabled`; `set_bgp_config(None)` / `get_bgp_config` (`None`);
   `set_ospf_config(None)` / `get_ospf_config`; `set_configured_bgp_router_id` /
   `get_configured_bgp_router_id`; `set_aaa_model_enabled` / `get_aaa_model_enabled`;
   `set_remote_login_auth` / `get_remote_login_auth`; `set_server_order` / `get_server_order`;
   `set_nat_interface_marks` / `get_nat_interface_marks`; `set_one_to_one_uplink_enabled` /
   `get_one_to_one_uplink_states`; `remove_image` / `list_images`; `remove_static_route` (key form)
   / `list_static_routes`; `set_bound_list` / `get_bound_list` and `get_acl`. The new reads
   (`get_ospf_router_id`, `get_bgp_router_id`) are reads. Each multi-step write carries the
   failure-outcome sentence (`remove_interface`, `remove_group`, `set_bound_list`, the two NAT
   writes, the list-holding families' route writes). Normalisations stated: `priority` `None`
   with `PRIMARY` (P4), the one-object pair and its both directions (P5), the device default
   order on four `OperatorLogin` families (P8), `NORMAL` as a level (P12), the service state
   shared by the interfaces of one service (P3).
9. **Precise types.** No `Any` or `object`. Closed sets are enums (`SecretForm`,
   `NatInterfaceRole`, `RemoteLoginAuth` and `RemoteLoginAuthKind`, a request enum without a
   cannot-tell member and a result enum with one). `str` for open values: names, addresses, a list
   name, a router ID, a line name. `int` for a distance and a priority on the family's own scale (C4
   does not apply: the values are numbers). Absence is `X | None`, each `None` stated in its item;
   the one `""` the items rely on (`RoutedInterface`) is released and keeps its announced path to
   `None`, and `OspfConfig.router_id`'s `""` likewise. `Secret`, `InterfaceService`,
   `NatInterfaceMark`, `OneToOneUplinkState`, `RemoteLoginLine` and the amended `SnmpCommunity`
   are frozen dataclasses
   with no checks (C5).
10. **Proportionality.** Fourteen items with one origin and one deadline. Twenty-seven new members
    (eighteen of them the read and write of nine settings of their own), three required
    keyword-only fields (P4) and one defaulted field (P10's `secret`), five new records and four new
    enums, none of them with an `OTHER` member. Each setting of its own is a pair on the capability
    that owns it, never a new capability. `Secret` is one record for every secret rather than a
    field per secret. No transition code in `testprotocols`.
11. **Method grain.** *Atomic*: `remove_static_route` and `add_static_route` on the list-holding
    families rewrite one route object with one next hop more or less, one commit where the family
    commits a candidate; `set_bound_list` replaces the slot's list in one bind where the family's
    bind replaces it, and states the window in a `lossy:` line where it needs an unbind first.
    *Orthogonal*: the shared router ID on one family is one device
    setting read and written by `Ospf` and `Bgp`; each write refuses while the other protocol's
    process is held, so neither changes what the other reports; `get_device_router_id` writes
    nothing, so it changes no other read, on the precedent of `set_vpn_config` and
    `set_bgp_config`. The AAA server order is one device list read by `AaaClient` and, through the
    order of the login servers, by `OperatorLogin`, on one family; each of `set_server_order` and
    `set_login_order` refuses what would change the other's read (P8, P10). The DHCP service switch
    is split from `set_interface_dhcp`, which no longer writes it: one writer. The zone firewall
    switch, the AAA model, the interface service, the NAT marks, the 1:1 uplinks, the remote-login
    lines and the server order likewise. `set_acl([])` and `set_bound_list(None)` take away
    different things (the driver's marked list; any list), and `set_acl([])` refuses where only the
    other can act. *Covered*: each split member is refused or reads `None` on the families that hold
    no such setting, and the dependent writes stay whole there. *Orchestration*: no member waits;
    none prescribes an order beyond refusing a write whose prerequisite is not met.
12. **Unambiguous members.** *Values carry their meaning*: every `None`, `""` and empty collection
    the items introduce or change is stated once, in its item: P2 (the record's fields, the key
    form), P3 (`""` on a routed interface, the service read), P4 (`priority`, `preempt`, `()`), P5
    and P6 (the switches), P7 (no process, the router IDs), P8 (orders, `level`, the AAA model, the
    lines, `{}` on the lines' write), P10 (`Secret.text`, the server order), P14 (the NAT reads),
    P13 (the bound list, `set_acl([])`). A family that cannot read a new setting refuses the
    member rather than read `None`. For the new fields of released reads (P2, P4), every family
    parses the value from the output its read already fetches, with `unverified:` where no page
    shows it, and a family whose output cannot carry it goes to the maintainer; whether each
    output carries it is not yet established (Device checks 2 and 4; Settled by the maintainer).
    *One meaning*: `enabled=False` (P7), `set_acl([])` (P13) and `RoutedInterface.enabled`
    on the family with interface services (P3) each lose their second meaning; `""` on a routed
    interface (P3) means the same in both directions; `priority` and `preempt` share one meaning of
    `None` (P4); `get_device_router_id` is the router ID configured device-wide on every family,
    `None` none configured, also where another member reports the same setting (P7). *Identity*:
    P2's key is the device's key, complete, and the name is a selector refused when two entries
    answer; P4's removal takes the full `(interface, group_id)`; the interface service (P3), the NAT
    marks (P14) and the lines (P8) are keyed by the device's own names. *Omission*: the key form of
    `remove_static_route` takes both next-hop parts explicitly; the lines' write and the server
    order refuse a held object left out, so no omission carries a meaning. *Ask or tag*: `level` is
    asked, required with no default, `None` stating every level (P8); a remote-login line's mode
    is asked with `RemoteLoginAuth` (`AS_HELD` the caller's choice to keep it) and tagged with
    `RemoteLoginAuthKind` (P8); `SecretForm` is a tag of what the device gives (P10). *One device
    list*: the shared router ID (P7, on one family, where `get_device_router_id` also reports it);
    the server order, read by `AaaClient` and by `OperatorLogin` on one family, each write refusing
    what would change the other's read (P8, P10).

## Open points for the maintainer

No point is open. The maintainer answered the six points of this section on 2026-12-11; the answers
are recorded under "Settled by the maintainer" and applied in the items.

## Settled by the maintainer

Settled by the maintainer on 2026-12-11, and applied as decisions: every side-effect case the sweep
found is brought under the rules in this cycle, sorted by the one test, each setting of its own with
its own read, write and way to take it away (P1, P3, P8, P10, P14); on hubs the earlier answer was:
the released sentence stays, hubs are refused under a non-spoke role, and the any-role read goes
with the appliance pass (P9); the decision on hubs below replaced it on the router families: the
released sentences are reworded, the read reports held hub entries under any role on 3, the
hub-role write is accepted on 1 of them, and the refusal under a non-spoke role stays elsewhere,
with the appliance families still in their pass; an empty `set_acl` removes only what the
capability manages, and a list it does not manage is unbound through the new unbind member (P13);
the configured BGP router ID is a read and write member pair on `Bgp`, refused with
`NotSupportedError` where unsourced (P7).

Decisions of 2026-12-11 on the six points this proposal put to the maintainer:

- **Hubs outside the spoke role** (P9). On the 2 router families shown and the 1 more probable to
  hold entries for other hubs under the hub role, the read reports the held entries under any role
  in this cycle, and a write under that role carrying them is accepted where no page leaves its form
  unshown (confirmed on 2026-12-11: only the non-spoke write stays refused where no page shows its
  form, on 2 of the 3); on the families whose pages are silent the write under a non-spoke role
  stays refused, and the family with no overlay role is unchanged.
- **`enabled=False` on the shared families** (P7). The switch and appliance families that compose
  `Bgp` or `Ospf` are graded before the `feat!:` PR, a precondition stated in Release and migration;
  `enabled=False` is implemented where the grading establishes the off form and refused per value
  where it does not.
- **Switch-offs that do more than switch off** (P6, P8). Refused per value: the DHCP service
  switch-off while the device holds DHCP configuration, and the AAA model's switch-off on the family
  whose pages do not state its effect.
- **The device-wide router ID** (P7). A read in this cycle, `Bgp.get_device_router_id()`, of the
  router ID configured device-wide, implemented on every router family whose cited pages show such
  a setting (5 of 8) and refused elsewhere; no write is added.
- **The scope of the removal refusal** (P1). It binds the removals this proposal adds or changes;
  the managed-router removals it does not touch keep today's stated behaviour this cycle.
- **What stays in for 0.14.0** (P2, P4, P7). `preempt`, the running BGP router ID read and the name
  `gateway` all stay.

Decisions of 2026-12-11 on the round-one review (C3, C8):

- **`RedundancyGroup`'s new fields fail loudly** (P4). `secondary_virtual_ips`, `priority` and
  `preempt` are required keyword-only fields with no default, so a released hand-built record
  raises `TypeError` rather than take held settings away; a departure beside P2 and P7.
- **`""` on a `RoutedInterface` write removes the held primary address** (P3). A departure beside
  P2 and P7: `""` already means "no address" on a read, and the write becomes its mirror.
- **`SecretForm` stays one enum for read and write** (P10). An exception to the request/result
  rule: one `Secret` type lets a read value be written back unchanged; the write rejects
  `UNREADABLE` with `ValueError`.

All three are recorded in `docs/architecture/precise-types-design.md` by the `feat!:` PR.

The rules below are applied in every item.

- **Which sources count.** Proof for the family's own operating system counts as a citation, also
  for another release or hardware platform of it, also on a page that names a product line running
  that operating system without printing the operating system's name, and also from the vendor's
  knowledge-base articles, troubleshooting guides, published schema or official automation module
  for it; each such fact names its document under Neutrality evidence and carries a device check.
  Not counted: a document of another of the vendor's operating systems (another product, or
  another major version), sources of one operating system that contradict each other, and claims
  no saved page supports; the item records each such case as not established.
- **A stored secret needs its input form shown.** A secret is read as `DEVICE_STORED` only where a
  page of the family's operating system shows the stored text as input to the command that holds
  it; a printed form or a statement for every secret leaves it without `DEVICE_STORED`, and
  `UNREADABLE` unless a documented read gives the clear text, a `GAPS.md` entry (P10: the SNMP
  community on 1 router family, the AAA secret on 1). The earlier alternative, accepting a general
  statement as an input form, is closed by this rule.
- **A new field a read cannot state from a page is reported with `unverified:`.** Every family
  that composes the capability parses the value from the output its read already fetches; a
  family whose output cannot carry it is brought to the maintainer before the `feat!:` PR and is
  not reported as `None` or `()`, and no read newly raises (P2 the interface next hop, which stays
  refused on read on 2 router families; P4's three fields, required on construction).
- **A setting a family may or may not hold refuses until established.** The pair refuses
  (`NotSupportedError`) on every family until its cited pages establish whether the family holds
  the setting; `None` is then read only where it does not (P3 interface service, P8 remote-login
  lines, P10 server order, P14 NAT pairs; question 7).

### Check against the maintainer's decisions

Every decision the maintainer recorded for this change maps to a sentence of an item, the answers
and decisions of 2026-12-11 and the rules of this section included, except these, which the items
replace for the reasons given: the earlier answer on hubs (the released sentence stays; hubs refused
under a non-spoke role; the any-role read with the appliance pass), which assumed no router family
holds hubs outside the spoke role, replaced on the router families by the decision on hubs above
(P9: read under any role on 3, the hub-role write on 1); "`None` keeps today's behaviour" for
`priority`, and the `ValueError` for a priority that disagrees with the role (P4; Choices made by
the author); the read of the top privilege level's order where the levels differ (P8; Choices made
by the author); the read of `None` for `get_bound_list` on the rule-block families, which the design
had (P13; Choices made by the author); "routers in full" for `remove_interface`, `remove_group`, the
two switch-offs the maintainer settled as refused, the uplink unbind of P12 and the `StaticRoute`
interface next hop, which the evidence level limits this cycle (each item's Affected, and Release
and migration); the router IDs, where the running BGP router ID is refused on 3 of 8 router
families, the removal of a configured one on 1, and `get_device_router_id` on the 3 router families
whose cited pages show no device-wide router ID (P7's Affected); and `enabled=False`, refused for
BGP on 1 router family whose command reference has no off form and on 1 for want of a cited one, for
OSPF on 2 for want of a cited off form, and on the shared families whose grading establishes no off
form (P7; Release and migration).

## Choices made by the author

Each is stated as design in its item; listed here so that a reviewer can weigh it.

- The refusal for an unmet prerequisite is a per-value `NotSupportedError`, as `AaaClient` refuses
  an entry that does not match the login accounting switch (P1, "No side effects", sentence 3).
- On the one family whose zone firewall switch activates a named profile, `True` is accepted
  wherever exactly one held profile holds the zone pairs, whatever other profiles are held, and the
  read raises naming the profiles where more than one holds them, so a found `True` is always
  writable back; the refusals name a device-side step instead of a member,
  since no member creates the profile; a device holding no profile cannot be brought to the enabled
  state through the contract, a stated gap against the Undo principle with its `GAPS.md` entry
  (P5).
- `SnmpCommunity.name` takes the tagged secret only; the released `AaaClient` parameters keep `str`
  as the clear form beside it (P10).
- `get_bound_list` and `set_bound_list` refuse on the 2 rule-block families, so that `None` keeps
  one meaning: no list is bound to the slot (P13).
- `get_command_authorization(level=None)` and `get_accounting(level=None)` raise naming the levels
  where they differ ("Ambiguous object"); `level` has no default, and `get_login_order` takes none
  (P8).
- A line's mode is a prerequisite of the login order: `set_login_order` with an order is refused
  while a line does not authenticate by it, so a test is told before the write that logins do not
  use it (P8).
- On the switch family with a DHCP switch per routing instance, the members read and write the main
  instance's (P6).
- On the router family with no documented unbind of the shaping policy from the uplink, a limit of
  `0` and `set_shaping_rules([])` keep today's behaviour, the binding a loss stated in a `lossy:`
  line and a `GAPS.md` entry (P12).
- What a group write's defaults take away: a `priority` that disagrees with the role is a per-value
  refusal, and `None` and `()` remove what is held, so `set(get())` restores a group found with none
  (P4).
- The judgement sorts of the side-effect table (P1): the global gateway exclusion is a reserved
  range of the pool; the flow export record fields, the accounting audit flags and the login use of
  the AAA servers are leftovers; the uplink binding is a leftover shared by the shaping rules and
  the limit; a physical port's state needs no member. The closest call is the per-uplink one-to-one
  NAT switch, a setting of its own (P14), which by the one test could equally be a leftover of the
  one-to-one list.
- Two side effects stated, not fixed, this cycle: the configuration saved on image activation (P11)
  and the accounting destination removed with its AAA server (P10), where a cheap fix would refuse
  `remove_server` while `OperatorLogin.get_accounting` reports the server.

## Device checks

Each is made on the family's documentation or a device, recorded per family with its source by
the reference driver, and not guessed; until it is made, the driver acts as stated. A form
cited only through a generic rule its pages state is sent, and checked here; so is each form
taken from the same operating system on another release or platform, or from the vendor's
knowledge-base articles, troubleshooting guides, published schema or automation module.

1. **P1**: the removal of the collector port and source address by the generic `unset` on 1
   family, and its request body.
2. **P2**: whether the drivers of 5 router families can parse the cited distance from the output
   their read fetches; the interface next-hop form on 2; whether the families with a
   device-assigned entry key hold one next hop per entry (4 families), and whether one gateway
   value can hold several next hops on one of them; the order of a route's name and tracking on 1
   family, whose syntax line and example disagree; which setting is the administrative distance
   on the two appliance families with two settings.
3. **P3**: the interface-removal form on 1 router family, whose pages disagree, and the forms of
   the interface kinds no page shows on 5; on 1 the Ethernet sub-interface form, taken from a switch
   platform of the same operating system; the removal by the generic delete or remove rule on 4 (on
   one per interface type; on one a loopback, and the request path, derived from the vendor's
   published automation module); the primary-address removal by a generic rule on 2, and on 1 the
   `unset` line taken from knowledge-base articles of the same operating system and that the
   default it returns to is no address; on the 1 family with interface services, whether the read
   of the services and their interfaces is on a cited page; whether the other 7 router families and
   the 7 switch families hold their interfaces in services with a state of their own.
4. **P4**: the group removal by the generic delete or remove rule on 4 router families (on one the
   request path of the nested entry, derived from the vendor's published automation module); on 1,
   whether removing each held setting's line removes the group; a configured preemption on 8 router
   families (2 of them through the line the parse carries); further virtual addresses on 7 router
   families (4 through the parse) and 4 switch families; preemption on 3 switch families; the
   removal form of a configured preemption on 5 router families.
5. **P5**: that the 7 other router families have no device-wide zone firewall switch; on the
   family that removes a pair on `DROP`, what a bare pair within one zone does (its own pages
   disagree, and pages of other platforms of its operating system say deny) and what one with the
   `any` zone does; on the family whose pair is one object, what an interzone without the firewall
   passes in each direction, and which direction takes which default (one display table states the
   reverse); the pair-removal form on the CPE gateway families.
6. **P6**: the read of the switch from the printed configuration on 2 router families, forms taken
   from the same operating system on another release or platform, and on the switch family that
   runs the operating system of one of them; that 3 router families whose drivers write none have
   none.
7. **P7**: the off form of a BGP process on 1 router family and of an OSPF process on 2; how the
   read reports a held switched-off process on the families whose off form is cited without it (BGP
   on 1, OSPF on 1), and on 1 the read of a held-off BGP process taken from a troubleshooting guide
   of the same operating system; the running OSPF router ID on 3; the running BGP router ID on 3;
   the removal of a configured BGP router ID on 1; the read of the device-wide router ID on 3, from
   the printed configuration; on 1, that removing the OSPF process with its
   interface-level settings leaves none behind; on 1, whether the router ID setting, which can
   name another object, always reads as an address; the router ID removal by the generic `unset` on
   1; on the 10 shared families that compose `Bgp` and the 7 that compose `Ospf`, what
   `enabled=False` does today and whether their off form and their removal form are on a cited
   page (the grading made before the `feat!:` PR).
8. **P8**: on the 1 family with the AAA model switch, what switching it off does to the held
   orders and to the remote-login lines (two pages disagree on the lines); on the 1 family with
   remote-login lines,
   whether the read of the lines' modes and the login-order mode's form are on a cited page, and
   the forms of the other modes; whether the other 7 hold a mode per remote-login line; whether
   "nothing configured" is a login-order state of its own on the 1 family where it is not
   established, its only evidence being the `[]` read while the remote-login lines do not use the
   login order. This one is made before the `feat!:` PR; until then a write of `None` is refused
   per value there.
9. **P9**: whether the advertisement prefix list is ordered on 3 router families; how the role
   of a device that holds a hub list is decided on 1, and whether its unlabelled example is a hub
   holding another hub; on 1, how a hub holds its tunnels to the
   other hubs, taken from other releases of the same operating system; on 1, which command holds
   the tunnels to the other hubs that its guide says must be set up; on those 3, how the entries for
   other hubs print and that the read reports them; on the 1 whose hub-role write is accepted, that
   a hub-role device takes the interface command for an entry for another hub.
10. **P10**: the SNMP community read on 3 router families: on 1 through the request its driver
    sends, the print taken from a knowledge-base article of the same operating system; on 1 through
    its read form and the access the read needs; on 1 that the device takes back a stored community
    it printed, the input form derived from the vendor's published schema; on 1 the plain-text read
    of the AAA secret, taken from a knowledge-base article of the same operating system, and the
    read of the secondary and tertiary secrets; on 1 the `CLEAR` read of the AAA secret through its
    documented decrypt command, the privilege that command needs, and that a non-reversible stored
    form, where a master password is configured, cannot be read and reports `UNREADABLE`; the print
    of the AAA secret through the generic option for sensitive values on 1, and the access it needs;
    the secret read on 2 switch families, made before the `feat!:` PR, after which they fill the
    field from their read (the field's default is never left standing for a secret not read);
    whether `set_communities([])` switches the agent off on the family whose first community
    switches it on; whether the other 7 router families and the 9 `AaaClient` switch families hold
    one device-wide order.
11. **P11**: whether a removed image can be recovered on 1 family, whose two pages disagree.
12. **P12**: a test per family that `NORMAL` removes a held priority (2 router families are
    inferred from the rule being rebuilt); the unbind by the generic delete or remove rule on 3
    families; on 1, whether a queue with a limit of `0` still applies; on 1, whether the interface
    bandwidth setting limits traffic at all (two of its pages disagree).
13. **P13**: whether the named unbind form is on a cited page on 5 list families; the bound-list
    read and the shared-list case on the 2 list families whose binding behaviour was recorded at
    the empty-write level only.
14. **P14**: on the 1 family with NAT marks, whether the marks' read is on a cited page, and which
    interfaces the device needs marked for a static translation; the same
    for the 1:1 switch on its 1 family; whether the other 7 router families and the 5 appliance
    families hold NAT marks or a per-uplink 1:1 switch.

## Round 2 — response to conditions

Every item above is revised in place.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1–P14) | Each new member is placed against the core threshold (every trigger family and 5 of 8): of the 27 new members, 7 core (`remove_forwarding`, `get_bgp_router_id`, the configured BGP router ID pair, `get_ospf_router_id`, the bound-list pair) and 20 documented per-method unsupported cases with their `GAPS.md` entries (`remove_interface`, `remove_group`, `remove_image`, `get_device_router_id`, the DHCP service pair and the seven one-family pairs); none becomes a tier; the key form of `remove_static_route`, a changed member, is core too. The manifest rows of the managed-router design are updated by the `feat!:` PR with exactly these placements. The driver-shape and acknowledgement sentence is in "Reference corpus". | each item's *Core threshold* paragraph; "Release and migration", *Placement against the core threshold* and "Reference corpus"; question 7 |
| C2 (P2) | On the family that holds a preference per route and one per next hop, `distance` is the per-next-hop one; a held per-route preference is an entry the read cannot state, so the read raises naming it, and the write never writes one; the per-route setting is a `GAPS.md` entry. The raise applies on the managed-router family only, where the member's driver is new in 0.14.0. The released switch family of the same operating system keeps its released reading (the route is listed, the per-route preference not reported), stated in a `lossy:` line with a `GAPS.md` entry lifted in the switch pass: no released read newly raises. | P2 Proposed design (`distance`, `list_static_routes`), Affected, Neutrality evidence; "Release and migration" |
| C3 (P3, P4) | The maintainer's choices of 2026-12-11. P4 fails loudly: `secondary_virtual_ips`, `priority` and `preempt` are required keyword-only fields with no default, so a released hand-built record raises `TypeError`; argued as P2's break, a departure beside P2 and P7, with its *Breaking* row and *Consumer action* (every construction names the three fields); the rung-3 "no cost" is replaced by the real rung and cost. P3 is recorded as a departure beside P2 and P7: `""` already means "no address" on a read, so the write is its mirror; *Consumer action*: pass the held address to leave it. Both are recorded in `docs/architecture/precise-types-design.md` by the `feat!:` PR. | P3 Mechanism; P4 Item, Proposed design, Mechanism, Affected; Summary; "Release and migration"; Settled by the maintainer; questions 1, 3, 10 |
| C4 (P5) | On the family whose switch is an activation per address family, the read raises under "Ambiguous object" where the two differ in state or profile, or activate a profile that does not hold the zone pairs; `False` removes both; `True` activates the profile for both address families only where the device holds one profile and it holds the capability's zone pairs, and is otherwise refused per value with a `GAPS.md` entry, the zone writes' refusal naming the device-side step. The evidence supports this case: the zone pairs are printed inside a named profile, and no page shows the device choosing one. No profile is invented. | P5 Proposed design (*The switch per address family*), Affected, Neutrality evidence; "Release and migration" |
| C5 (P7) | `OspfConfig.router_id` reports the OSPF context's own setting only on every family, `""` where it holds none; the device-wide fallback is read through `get_device_router_id`. On the family where this changes the read value, the driver is new in 0.14.0 with the unreleased archetype: the row is *Breaking for driver authors* only, with no *Consumer action*. The router-ID table and the placement sentence are corrected. | P7 Proposed design, Affected, Neutrality evidence (the router-ID table) |
| C6 (P8) | Two enums: the request enum `RemoteLoginAuth` (`LOGIN_ORDER`, `PASSWORD`, `NONE`, and `AS_HELD`, "keep the line's mode as held") and the result enum `RemoteLoginAuthKind` (the same three and `UNKNOWN`), as rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`) requires, with the `StpMode` entry recorded there for a split as the precedent. The write changes from a list of `RemoteLoginLine` to `dict[str, RemoteLoginAuth]`, keyed by line name: the request and the read now carry different enums, so the read's record cannot be the write's input, and a mapping makes two entries of one name impossible, so the duplicate-name `ValueError` no longer arises. A read-back written back maps each result member to the request member of the same name and `UNKNOWN` to `AS_HELD`. The `WanMode.UNKNOWN` precedent is no longer cited. | P8 Proposed design, Mechanism, Placement; "Release and migration"; questions 9, 10, 12 |
| C7 (P8) | `level` is a required keyword-only parameter with no default on the four members; `None` states every level and is the only value on a family without levels. | P8 Proposed design, Mechanism |
| C8 (P10) | The maintainer's choice of 2026-12-11: `SecretForm` stays one enum for read and write, a recorded exception to the request/result rule. Reason: one `Secret` type lets a value that was read be written back unchanged, which the Undo principle rests on; two types would make every restore convert. The write rejects `UNREADABLE` with `ValueError`. Recorded in `docs/architecture/precise-types-design.md` by the `feat!:` PR. | P10 Mechanism; Summary; "Release and migration"; Settled by the maintainer |
| C9 (P14) | On the family with the marks, `set_one_to_one_rules`, `set_one_to_many_rules` and `set_port_forwarding_rules` are refused per value while a mark they need is missing, naming `set_nat_interface_marks`; the family's static-translation task is cited, and which interfaces the device needs marked is a device check. The case is a row of P1's sweep table. | P14 Proposed design, Mechanism, Affected, Neutrality evidence; P1 table and Neutrality evidence; "Release and migration"; Device checks 14 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P2) | The `GAPS.md` entry of 2026-12-09 on several next hops and an interface next hop is closed by P2, narrowed on the 2 router families that still refuse an interface next hop on read. | P2 Affected; "Release and migration" |
| N2 (P7) | The `GAPS.md` entry for `get_device_router_id` carries the trigger: a family composing `Ospf` without `Bgp` whose pages show the setting brings the member's home back for review. | "Release and migration" |
| N3 (P6, P7, P12) | A sentence each names the steps and the outcome of a rejected step: `DISABLED` with a global excluded range, `set_ospf_config(None)` with interface-level lines, a limit of `0` with the unbind. | P6, P7 and P12 Proposed design |
| N4 | `WanMode`, request and result enum of released members with `UNKNOWN` carried on a write, is recorded beside `StpMode` for a split (rung 5); the member is not redesigned here. | Out of scope; "Release and migration" |
| N5 (P6) | On the switch family with a DHCP switch per routing instance, a server or relay write for an interface in another instance is refused per value, naming the instance. | P6 Affected |

## Round 2 review — response to conditions

The review of round 2 (2026-12-11) accepted every item with conditions: C1, carried from round 1
and deferred to the `feat!:` PR, and C2 (P5), with notes N1 to N4. Each is answered in this
revision; the author took the first option of C2.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1–P14) | Carried: it binds the `feat!:` PR (the manifest rows with exactly the placements of the table, the `GAPS.md` entries, the reference drivers with the plugin driver shape and acknowledgement), as the document states; nothing further in this file. | "Release and migration"; Outcome |
| C2 (P5) | The first option: `set_zone_firewall_enabled(True)` is accepted wherever exactly one held profile holds the capability's zone pairs, whatever other profiles the device holds, the state the read requires for `True`, so a found `True` can always be written back after a `False`; it is refused per value only where no held profile, or more than one, holds the zone pairs, naming them. The "no profile" case stays the stated gap. | P5 Proposed design, Affected; "Release and migration" (`GAPS.md` entries); "Choices made by the author" |
| N1 (P2) | The `None` sentence of `distance` names the released switch family's exception until its switch pass: `None` is also read there where only a per-route preference is held. | P2 Proposed design |
| N2 (P8) | The restore mapping of the remote-login modes is named among the deferred `testoperations` operations. | Out of scope |
| N3 (P8) | The round-2 response cites rule 2 of "The cannot-tell member" and the `StpMode` entry as the precedent for the split. | "Round 2 — response to conditions", C6 |
| N4 (P14) | *Affected* lists `set_one_to_one_rules`, `set_one_to_many_rules` and `set_port_forwarding_rules` as released on `ApplianceNat`. | P14 Affected |

## Round 3 review — response to conditions

The review of the revision that answered round 2 (2026-12-11, round 3, the last) accepted every
item with conditions: C1, carried and deferred to the `feat!:` PR, C2 (P5) and C3 (the Outcome),
with notes N1 to N3. Each is answered in this revision.

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1–P14) | Carried: it binds the `feat!:` PR, as the document states; nothing further in this file. | "Release and migration"; Outcome |
| C2 (P5) | `get_zone_firewall_enabled` raises naming the profiles ("Ambiguous object") where more than one held profile holds the capability's zone pairs, as the write refuses `True` there; the read reports `True` only where exactly one holds them, so a found `True` can always be written back. | P5 Proposed design, *The switch per address family*; P5 Affected; "Choices made by the author" |
| C3 (P1–P14) | The Outcome records every item as `accepted with conditions`; the binding column is kept, and P5 also binds C2. | Outcome |
| N1 | The header reads round 3. | Header |
| N2 | The pull request's description states four enums, three required keyword-only fields and one defaulted field. | The pull request |
| N3 (P8) | The bullet names `get_command_authorization(level=None)` and `get_accounting(level=None)` as the reads that raise where levels differ. | "Choices made by the author" |

## Outcome

Decided by the maintainer on 2026-12-11, after the round-3 review. Every item is accepted with the
conditions its row binds on the `feat!:` PR.

| Item | Decision | Date | Binds the `feat!:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 1 |
| P2 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 2; the departure recorded in `precise-types-design.md` |
| P3 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 3; the departure recorded in `precise-types-design.md` |
| P4 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 4; the departure recorded in `precise-types-design.md` |
| P5 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 5; C2 of the round-3 review (the read raises naming the profiles where more than one held profile holds the zone pairs), stated in this revision |
| P6 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 6 |
| P7 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 7; the departure recorded in `precise-types-design.md`; the grading of the shared switch and appliance families before that PR ("Release and migration", *Precondition of the `feat!:` PR*) |
| P8 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 8 |
| P9 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 9 |
| P10 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 10; the exception recorded in `precise-types-design.md` |
| P11 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 11 |
| P12 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 12 |
| P14 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 14 |
| P13 | accepted with conditions | 2026-12-11 | C1 (the manifest rows with the placements of "Release and migration"; the `GAPS.md` entries of each documented per-method unsupported case; the reference drivers in the plugin driver shape, acknowledging every call); the item's device check 13 |

---

## Review response (testprotocols review team, 2026-12-11)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound rules (no signature change). The corpus condition C1 binds the side-effect sweep's driver changes. |
| P2 | accept with conditions | yes | One record per next hop with a complete key. The departure is argued and recorded. On Junos OS, `distance` is left for the driver to interpret: two preferences (C2). |
| P3 | accept with conditions | yes | `remove_interface` and the service pair are sound. A released `""` write now removes an address silently, and this is not recorded as a departure (C3). |
| P4 | accept with conditions | yes | `remove_group` and the three fields are sound. The defaults change what a released hand-built `set_group` takes away, with no recorded departure (C3). `remove_group` misses two trigger families (C1). |
| P5 | accept with conditions | yes | `remove_forwarding` and the switch pair are sound. One `bool` stands for two per-address-family switches that name a profile on the one family that has the switch (C4). |
| P6 | accept with conditions | yes | The DHCP switch pair and the reserved-range sentences are sound. C1 only. |
| P7 | accept with conditions | yes | The `None` departure is argued. On SR OS, `OspfConfig.router_id` still reports the device-wide ID, so the item's own pinning defect remains there (C5). |
| P8 | accept with conditions | yes | `RemoteLoginAuth.UNKNOWN` is a cannot-tell member on an enum the caller passes (C6). `level` is a scope choice with a default (C7). |
| P9 | accept with conditions | yes | The hub-role scoping and the subnet-off refusal are stated per family. C1 only. |
| P10 | accept with conditions | yes | The tagged secret is the right shape. `SecretForm` serves both request and result, and `UNREADABLE` is result-only (C8). |
| P11 | accept with conditions | yes | `remove_image` is sound, and the bank families refuse by design. C1 only. |
| P12 | accept with conditions | yes | Narrowings of released docstrings, sourced per family. C1 only. |
| P14 | accept with conditions | yes | The marks pair and the 1:1 pair are sound. On the marks family the static-table writes depend on the marks too and are not refused (C9). |
| P13 | accept with conditions | yes | The bound-list pair gives `set_acl([])` one meaning. C1 only. |

### 0. Neutrality

Passes. Every vendor, product and document name in the file sits inside a **Neutrality evidence** block:
P1 284–303, P2 489–514, P3 705–744, P4 903–917, P5 1022–1042, P6 1132–1153, P7 1357–1383, P8 1564–1584,
P9 1697–1721, P10 1912–1972, P11 2049–2065, P12 2132–2149, P14 2275–2279 and P13 2377–2386.
The Summary, the items' design text, "Release and migration", "Reviewer questions", "Settled by the maintainer",
"Choices made by the author" and "Device checks" name families only by count. The examples use documentation
address ranges (192.0.2.0/24, 198.51.100.0/24). The use case is a neutral id. The diff adds exactly one file under
`docs/proposals/`, which matches `KIND=proposal`.

### 1. Recorded decisions

The document names each decision it reopens, with the item's Need as the new evidence:

- "Read and write reach" (the removal clause, narrowed for the removals this proposal adds).
- The static-routes design's name-as-handle (P2).
- The managed-router design's top-privilege-level read (P8).
- The harmonisation proposal's `OspfConfig.router_id` row (P7).
- The released `SiteToSiteVpnConfig.hubs` sentence (P9).

The two departures from the deprecation period (P2 record, P7 return type) are argued as the 2026-12-10 departures
in `docs/architecture/precise-types-design.md` were ("two forms could not coexist with one meaning"). They are to
be recorded beside them. Nothing is reopened silently.

Two further changes depart from the rule on released defaults in the same way and are not recorded: P3's `""` and
P4's defaults (C3). P2 resolves the `GAPS.md` entry of 2026-12-09 ("`StaticRoute`: several next hops, and an
interface as next hop"), but the item does not say that the entry closes (N1).

### 2. Vendor and tool neutrality

Every item uses the managed-router design's recorded list (`managed-router-protocol-design.md`, "Reviewed-family
list", 8 families, 3 trigger families). The shared items grade the switch, appliance and gateway families from
their own designs' lists, where the evidence reaches them. No list is borrowed, and none is improvised. The family
tables are per family and cited. Where a citation rests on another release or platform of the same operating
system, or on a generic delete rule, it is counted and carries a device check, as the maintainer's source rule
requires.

### 3. Placement ladder walked

- **P1**: `extend`. The narrowings are effective at once, on the precedent of the unambiguous-members proposal (P7)
  and of the managed-router design's M78 row.
- **P2**: `deprecate` for the name form of `remove_static_route`, modelled on `LinkAggregation.remove_group`. The
  warning is in the driver, so C1 is kept. The record break is a stated departure.
- **P3, P5, P6, P11, P14**: `extend`. These are new members of released protocols, with stubs as the migration
  line.
- **P4, P10**: rung 3 beside rung 5. Rung 3 is "no cost: existing drivers compile unchanged". That holds for
  drivers and readers. It does not hold for a released caller of `set_group`, whose hand-built record now takes
  things away through the defaults (C3).
- **P8, P13**: amend protocols that are new in 0.14.0.
- **P7**: rung 5 widened inputs, plus the stated return-type departure.

I searched for a cheaper rung:

- Each switch that P5, P6 and P8 add is device-wide, so a field on a per-object record would give the setting
  several writers. Rung 3 does not fit.
- A white-box level (rung 4) would leave the side effect in the base write.
- No rung 6 is proposed. Every concern has an owning capability.

`testoperations` holds no caller of any member that is renamed or retyped. I searched its package for
`get_bgp_config`, `get_ospf_config`, `list_static_routes`, `next_hop`, `get_communities`, `list_servers`,
`RedundancyGroup(`, `get_login_order` and `get_command_authorization` and found no matches. So no fallback is owed.

### 4. Correct home

All items belong in `testprotocols`. They are contract meanings and members with no logic of their own. No
forwarder enters, and no `testoperations` change is proposed. A restore helper is rightly left out of scope.

### 5. Overlap with capability protocols

No unseen overlap:

- The DHCP service switch is not `DhcpServer` (the host-side server).
- The zone firewall switch is neither `ManagementServices` nor `ConfigOwnership`.
- The AAA server order belongs to `AaaClient`, and its one-device-list relation to `OperatorLogin` is stated in
  both directions.
- The router-ID members are placed with the shared setting handled under *One device list*.

`get_device_router_id` sits on `Bgp`, although OSPF falls back to the same setting on four families (N2).

### 6. Overlap with operations

None. No operation in `testoperations` reads or writes static routes, redundancy groups, zone pairs, the DHCP
switch, the router IDs, NAT marks, login lines, the server order or the bound list.

### 7. One consumer, and why now

**Substitute accepted:** the maintainer-originated need, with neutrality evidence across the 8 router families, and
for the shared members across the shared families. The "why now" holds: the archetype is unreleased, and the
released members it shares already carry breaking rows in 0.14.0.

**Corpus impact** (reference corpus, commit b0eb27a). The managed-router matrix lists 8 families for every
capability touched. `FirewallZones` is refused whole by one family, as P5 states. The core threshold of this
archetype is every trigger family plus a majority of the eight. Several new members miss it as the evidence stands:

- `GatewayRedundancy.remove_group`, 6 of 8. Both families that refuse are trigger families.
- `RoutedInterfaces.remove_interface`, 7 of 8. The family that refuses is a trigger family.
- `DeviceLifecycle.remove_image`, 6 of 8. One of the two bank families is a trigger family.
- The seven pairs held by one family each.

The proposal counts majorities but does not state any member's placement against the trigger families. For the
one-family pairs it says "not a tier". The public rule (`docs/proposals/README.md`, question 7 and question 12 *One
meaning*) has the count place such a member in the core, or else make it a tier or optional member. The archetypes
README allows the second case to be "a documented per-method unsupported case". That is an acceptable outcome, but
it has to be recorded as such. The members that meet the threshold are:

- the `None` reads;
- the key form of `remove_static_route`;
- `remove_forwarding` (7 of the 7 that compose the capability);
- `set_bound_list` (6 of 8).

The "Reference corpus" bullet of "Release and migration" also leaves out the driver shape and acknowledgement
requirement. Both points are C1.

### 8. Every write verifiable

Members judged, with their paired reads:

| Write | Paired read |
| --- | --- |
| `remove_static_route` (key form), `add_static_route` | `list_static_routes` |
| `remove_interface` | `list_interfaces` |
| `set_interface_service_enabled` | `list_interface_services` |
| `remove_group` | `list_groups` |
| `set_group` with the new fields | `get_group` |
| `remove_forwarding` | `list_forwarding` |
| `set_zone_firewall_enabled` | `get_zone_firewall_enabled` |
| `set_dhcp_service_enabled` | `get_dhcp_service_enabled` |
| `set_bgp_config(None)`, `set_ospf_config(None)` | `get_bgp_config`, `get_ospf_config` → `None` |
| `set_configured_bgp_router_id` | `get_configured_bgp_router_id` |
| `set_aaa_model_enabled` | `get_aaa_model_enabled` |
| `set_remote_login_auth` | `get_remote_login_auth` |
| `set_server_order` | `get_server_order` |
| `set_nat_interface_marks` | `get_nat_interface_marks` |
| `set_one_to_one_uplink_enabled` | `get_one_to_one_uplink_states` |
| `remove_image` | `list_images` |
| `set_bound_list` | `get_bound_list`, `get_acl` |
| `set_communities` with `Secret` | `get_communities` |
| `add_server` / `update_server` with `Secret` | `get_server` |

- No write is left without a read.
- No member asks the driver to read back. The removal texts state what the paired read then shows, as
  `LinkAggregation.remove_group` does.
- The stated normalisations are: `priority=None` with a role that the default contradicts (P4); the one-object
  pair (P5); the device default order (P8); `NORMAL` as a level (P12); the configuration saved on activation
  (P11, a `lossy:` line).
- The failure outcomes of the multi-step writes are stated where the item lists them. A few further multi-step
  writes rely on the general "Write outcome" rule (N3).

### 9. Precise types

No `Any` or `object`. The new closed sets are enums (`SecretForm`, `NatInterfaceRole`, `RemoteLoginAuth`).
`distance` and `priority` are `int` on the family's own scale, which is honest for a number. Absence is
`X | None`, with each `None` stated. The new records are frozen dataclasses with no checks (C5 of the
precise-types design). `StaticRoute` and `RedundancyGroup` stay mutable, as released.

The two `""` sentinels the items rely on (`RoutedInterface.ip_address`/`subnet`, `OspfConfig.router_id`) are
released fields already on their announced path to `None`. I list no imprecise member.

### 10. Proportionality

27 members, 5 records and 3 enums, each setting of its own as a pair on its owning capability. None of them has an
`OTHER`, a raw-word companion, or runtime code in `testprotocols`:

- C1: the name-form warning is in the driver.
- C5: `Secret` holds no check.

What a checker catches afterwards:

- A driver missing a removal member or a switch pair.
- A `StaticRoute` built positionally or reading `next_hop`.
- A caller passing a plain `str` where `SnmpCommunity.name` takes a `Secret`.
- A read of `get_bgp_config()` that ignores `None`.

The cost is the stubs, two stated departures and the `GAPS.md` entries. This is proportionate: `yes` on every row.

### 11. Method grain

- **Atomic.**
  - `add_static_route`/`remove_static_route` on the list-holding families rewrite one route object, in one commit
    where the family has a candidate configuration.
  - `set_bound_list` binds in one step where the family's bind replaces the list, and otherwise states the window
    in a `lossy:` line.
  - Moving a route is two calls, not a window inside one.
  - No avoidable window found.
- **Orthogonal.** This is the core of P1, and it is applied consistently:
  - Each switch the sweep found (DHCP service, zone firewall, AAA model, interface service, NAT marks, 1:1
    uplinks, remote-login lines, server order) gets one writer, and the dependent write stops writing it.
  - The shared router ID (Junos OS) and the AAA server order (RouterOS) are each one device setting with two
    readers, and each write refuses what would change the other's read.
  - One dependent write is missed: on the marks family, the static NAT tables depend on the marks (C9).
- **Covered.** On families that hold no such setting, each split member refuses or reads `None`, and the dependent
  writes stay whole there.
- **Orchestration.** No member waits, and none prescribes an order beyond refusing an unmet prerequisite.

### 12. Unambiguous members

Method (a)–(h) applied per added or changed member. Findings:

- **P2 `distance` (one meaning).** Junos OS holds a per-route `preference` and a per-next-hop
  `qualified-next-hop … preference` (the item's own table, line 493). Both are the administrative distance in that
  family's documentation. The item's tie-break ("the one its documentation names the administrative distance") does
  not pick one. Line 475 records the second setting without assigning it, and the `GAPS.md` list at line 518 names
  only the FortiOS `priority`. A driver must interpret (C2).
- **P5 `get_zone_firewall_enabled` (one meaning).** On the one family with the switch it is two settings,
  `ip firewall <profile>` and `ipv6 firewall <profile>`, each naming a profile. The item says neither what the
  `bool` reads when only one is set, nor which profile `set_zone_firewall_enabled(True)` activates (C4).
- **P7 `OspfConfig.router_id` (values carry their meaning).** The item says this field "is the configured router ID
  only, on every family: `""` where none is configured". Yet the router-ID table keeps SR OS reporting "the OSPF
  instance's `router-id`, else the `router "Base"` `router-id`, its released meaning; the write sets the
  instance's" (line 1375). Line 1279 says the same. On SR OS the value therefore means either the instance's own
  setting or the device-wide fallback. `set(get())` on an instance holding none writes the Base ID into the
  instance, which is the pinning the item's Need calls a defect (line 1172). `get_device_router_id` already reports
  the Base ID there (C5).
- **P8 `RemoteLoginAuth.UNKNOWN` (ask or tag).** `set_remote_login_auth` accepts it. Rule 2 of "The cannot-tell
  member" (`precise-types-design.md`) says: "It is a member of result enums only. An enum a caller passes has no
  cannot-tell member". The cited precedent, `WanMode.UNKNOWN`, is in the contract but is not a recorded exception.
  The one recorded rule-2 breach, `StpMode`, is on `GAPS.md` for a split (C6; N4 for `WanMode`).
- **P8 `level` (ask or tag).** `level: int | None = None` chooses between one level and every level. That is a
  choice of scope with a default, like `CpuScope`, whose "whichever" member the caller must pass. The protocol is
  unreleased, so making it required costs no consumer anything (C7).
- **P10 `SecretForm` (ask or tag).** The enum tags the read and is also passed on the write through `Secret`.
  `UNREADABLE` is "one only a device can report", and the write rejects it with `ValueError`.
  `docs/proposals/README.md` (question 12, lines 366–368) requires two enums where request and result members
  differ (C8).
- **Identity.** Complete in every item:
  - P2 `(vrf, destination_cidr, gateway, interface)`, with a duplicate device entry raising under "Ambiguous
    object";
  - P4 `(interface, group_id)`;
  - the device's own names for services, lines, marks and uplinks.
  No finding.
- **Omission.** The key form of `remove_static_route` takes both next-hop parts explicitly. The lines' write and the
  server order refuse a held object that is left out, and the marks' list replace removes only what its read
  reports. No finding.
- **Partial reads.** P2 keeps the raise for entries it cannot state. No read newly omits objects. No finding.
- **One device list.** Stated for the shared router ID and the AAA server order. No further finding.

### Conditions

- C1 (P1–P14): State the placement of each new or changed member against the managed-router core threshold (every
  trigger family and 5 of 8). A member below it is an optional member, or a documented per-method unsupported case,
  with its `GAPS.md` entry, never core. This applies to `remove_group`, `remove_interface`, `remove_image`, the
  seven one-family pairs, and any other member found below the threshold. Record the placement in the
  `managed-router-protocol-design.md` manifest rows.

  Before the `feat!:` PR merges, every router reference driver implements or refuses each member with its source.
  So do the switch, appliance and gateway drivers for the shared members. Those implementations have the plugin
  driver shape and acknowledge every call: they check the device's immediate response, raise on a rejection,
  require a published positive acknowledgement, and read no state back after a write (`docs/archetypes/README.md`,
  "The reference corpus"). Add that sentence to "Release and migration", "Reference corpus".
- C2 (P2): For Junos OS, say which of the per-route `preference` and the per-next-hop `qualified-next-hop …
  preference` is `distance`, and how a held value of the other reads and writes. One option is that the per-next-hop
  value is `distance` and a per-route value is refused per value. Add the other setting to the `GAPS.md` list under
  "Release and migration".
- C3 (P3, P4): Two changes alter what a released write call does, with no period and no fail-loud form:
  - P3: `""` on a `RoutedInterface` write now removes the held primary address.
  - P4: a hand-built `RedundancyGroup` with the new defaults now removes a configured preemption and, where the
    family's default agrees with the role, a held priority.

  Each departs from the rule on released defaults in the same way as P2 and P7. Either record both as maintainer
  departures beside P2 and P7 (in `precise-types-design.md` and under "Recorded departures"), with the reason. Or
  give each a form that fails loudly, as P2 argues a released call must. In P4's Mechanism, replace "no cost"
  rung 3 with the cost the item itself lists at line 922.
- C4 (P5): On the family whose switch is `ip firewall <profile>` / `ipv6 firewall <profile>`, state:
  - what `get_zone_firewall_enabled` reads when the two address families differ (for example, the read raises
    under "Ambiguous object");
  - which profile `set_zone_firewall_enabled(True)` activates.

  Alternatively, give the switch a form that carries the address family and the profile. The driver must not pick
  either.
- C5 (P7): On SR OS, make `OspfConfig.router_id` report the OSPF instance's own `router-id` only, with `""` where the
  instance holds none, as the item states for every family. The `router "Base"` `router-id` is then read through
  `get_device_router_id`. Correct the router-ID table (line 1375) and the sentence at line 1279.
- C6 (P8): Split `RemoteLoginAuth` into a result enum with `UNKNOWN` and a request enum without it. Rule 2 of "The
  cannot-tell member" applies. With no request member for `UNKNOWN`, a line that reads `UNKNOWN` must be listed in a
  way that says "keep as held". One option is a request member of its own that names that choice. The other is to
  refuse the write while such a line is held, naming the line. Do not reuse the cannot-tell member.
- C7 (P8): Make `level` a required keyword-only parameter with no default, on `get_command_authorization`,
  `set_command_authorization`, `get_accounting` and `set_accounting`. `None` then means, explicitly, every level,
  and is the only value on a family without levels.
- C8 (P10): Give the write side a type whose form has no `UNREADABLE` member, for example a request enum
  `{CLEAR, DEVICE_STORED}`, and keep `SecretForm` with `UNREADABLE` as the read tag. Alternatively, record the
  shared enum as a maintainer exception in `precise-types-design.md`, with the reason.
- C9 (P14): Some writes on the marks family produce static inside-source translations: `set_one_to_one_rules`,
  `set_one_to_many_rules` and `set_port_forwarding_rules`. In the vendor's static-translation configuration task,
  the steps that set those translations up mark the interfaces `ip nat inside` and `ip nat outside`: IP Addressing:
  NAT Configuration Guide, "Configuring NAT for IP Address Conservation", static translation task, steps 6 and 10.
  These writes therefore depend on the marks just as `set_outbound_rules` does. Apply P1 sentence 3 to them: refuse
  per value while a mark they need is missing, naming `set_nat_interface_marks`. Otherwise, state why they do not
  depend on the marks. Add the case to P1's sweep table.

### Notes

- N1 (P2): Say that the `GAPS.md` entry of 2026-12-09 ("`StaticRoute`: several next hops, and an interface as next
  hop") is closed by P2. On the two families that still refuse an interface next hop on read, say that it is
  narrowed to that remainder.
- N2 (P7): `get_device_router_id` sits on `Bgp`, so a switch family that composes `Ospf` without `Bgp` can never read
  the setting its OSPF falls back to. That is acceptable this cycle, since those families refuse it. Consider a
  one-line trigger in the `GAPS.md` entry.
- N3 (P6, P7, P12): Three multi-step writes rely on the general "Write outcome" rule rather than a sentence of
  their own:
  - `DISABLED` that also removes a global exclusion (P6);
  - `set_ospf_config(None)` that also removes interface-level lines on one family (P7);
  - a limit of `0` that also unbinds the policy (P12).

  A sentence each, naming the steps, would help the driver author.
- N4: `WanMode.UNKNOWN` carried on a write is in the released contract but outside rule 2 of "The cannot-tell
  member". That is a released member this proposal does not touch. Record it beside `StpMode` for a split
  (rung 5), or record the exception.
- N5 (P6): On the switch family with a DHCP switch per routing instance, the members read and write only the main
  instance's switch. A line saying that an interface in another instance is refused per value would keep the read
  from looking complete.

---

## Review response (testprotocols review team, 2026-12-11)

Not a status refresh: the new P5 text on the switch per address family (lines 1054–1076) raises a condition beyond the fold-back (C2), so this review counts as round 2.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | The sweep table now carries the static-translation row (line 243). C1 is deferred to the `feat!:` PR. |
| P2 | accept with conditions | yes | `distance` is the per-next-hop preference on the router family that holds both. A held per-route preference makes the new read raise there, and the released switch read keeps its `lossy:` reading. C1 only. |
| P3 | accept with conditions | yes | The `""` removal is a recorded departure with its reason and its *Consumer action*. C1 only. |
| P4 | accept with conditions | yes | The required keyword-only fields fail loudly, and the cost is stated in place of rung 3. `remove_group` is below the threshold and recorded as such. C1 only. |
| P5 | accept with conditions | yes | The per-address-family read and write no longer leave the driver a choice. On a device holding several profiles, `set_zone_firewall_enabled(False)` from a read of `True` cannot be written back (C2). |
| P6 | accept with conditions | yes | The `DISABLED` steps and the other-instance refusal are stated. C1 only. |
| P7 | accept with conditions | yes | `OspfConfig.router_id` is the OSPF context's own setting on every family, and the SR OS row is corrected. C1 only. |
| P8 | accept with conditions | yes | There are now two enums: the request enum carries `AS_HELD` and no cannot-tell member. `level` is required. C1 only. |
| P9 | accept with conditions | yes | Carried from efe152e. Only the *Core threshold* paragraph changed. C1 only. |
| P10 | accept with conditions | yes | The shared `SecretForm` is a recorded maintainer exception with its reason. C1 only. |
| P11 | accept with conditions | yes | Carried from efe152e. `remove_image` is placed below the threshold. C1 only. |
| P12 | accept with conditions | yes | Carried from efe152e. The limit-`0` steps are stated. C1 only. |
| P14 | accept with conditions | yes | The three static-translation writes are refused while a needed mark is missing, with the source cited. C1 only. |
| P13 | accept with conditions | yes | Carried from efe152e. The bound-list pair is core at 6 of 8 with every trigger family. C1 only. |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred: the placement is stated in full; the manifest rows and the reference-driver work bind the `feat!:` PR, as the PR says | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:2797`, `:2807`, `:2828`, `:2793`; each item's *Core threshold* paragraph (e.g. `:1090`) |
| C2 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:380`, `:447`, `:522` |
| C3 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:698`, `:830`, `:906`, `:912`, `:2718` |
| C4 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:1054`, `:1071` |
| C5 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:1344`, `:1500` |
| C6 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:1564`, `:1567`, `:1576`, `:1644` |
| C7 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:1555`, `:1601` |
| C8 | met (recorded exception; its entry in `precise-types-design.md` lands with the `feat!:` PR, as P2's and P7's departures do) | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:2024`, `:2718` |
| C9 | met | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:243`, `:304`, `:2412`, `:2433` |

How each prior condition was met:

- **C1.** The table at line 2807 places all 27 new members: 7 core and 20 documented per-method unsupported cases, none a tier. The counts match the round-one corpus reading:
  - `remove_group` meets 1 of 3 trigger families.
  - `remove_interface` meets 2 of 3.
  - `remove_image` meets 2 of 3.
  - `remove_forwarding` and the bound-list pair meet 3 of 3.

  The counting rule is stated: a `None` read and a refusal do not count. The acknowledgement sentence is in "Reference corpus" (line 2793). What remains can only be done by the `feat!:` PR: the manifest rows of `managed-router-protocol-design.md`, and the reference drivers. It is carried as C1 below.
- **C2.** On the router family, `distance` is the per-next-hop preference. A held per-route preference is an entry the read cannot state, so the read raises naming it, and the write never writes one. It has a `GAPS.md` entry. The raise is confined to the managed-router family, whose driver of the member is new, so no released read newly raises (line 447).
- **C3.**
  - P4 now fails loudly: three required keyword-only fields. A released construction raises `TypeError`. The rung-3 "no cost" is replaced by the real cost, with a *Consumer action*.
  - P3's `""` is a recorded maintainer departure with its reason (line 698). Both are listed under "Recorded departures" (line 2718).
  - `field(kw_only=True)` with no default is valid on the package's `requires-python = ">=3.12"`.
  - The search for `RedundancyGroup(` in `testoperations` still finds no caller.
- **C4.** The read raises when the two address families differ, or when they activate a profile that does not hold the zone pairs. `False` removes both activations. `True` activates only a profile that is determined without a choice. The driver picks nothing.
- **C5.** The SR OS row (line 1500) and the placement sentence now report the instance's own setting. The "chosen OSPF router ID read today" column at line 1487 records today's behaviour and agrees with line 1346.
- **C6.**
  - There are two enums now: `RemoteLoginAuth` (request, with `AS_HELD`, no cannot-tell member) and `RemoteLoginAuthKind` (result, with `UNKNOWN`). `AS_HELD` is a caller's choice, as C6 asked, not the cannot-tell member reused.
  - The write's signature changed to `dict[str, RemoteLoginAuth]`. This follows from the split, since the read's record can no longer be the write's input, and the protocol is unreleased. It is within the fold-back, so there is no escalation.
- **C7.** `level` has no default on all four members.
- **C8.** The second alternative C8 offered was taken: a maintainer exception with its reason, the restore without conversion.
- **C9.** All three writes are refused per value while a needed mark is missing, naming `set_nat_interface_marks`. The case is added to P1's sweep table and to the evidence. Which interfaces must be marked is a device check ("Device checks", item 14, line 3224).

### 0. Neutrality

Passes on the delta. The new vendor and document names sit inside **Neutrality evidence** blocks:

- P1's evidence row at line 304;
- P2's Junos OS rows;
- P5's profile citation;
- P14's static-translation task.

The new design text, *Core threshold* paragraphs, "Release and migration", "Settled by the maintainer" and the round-2 response name families only by count. The PR still adds exactly one file under `docs/proposals/`.

### 1. Recorded decisions

The delta reopens nothing silently. It adds two recorded departures (P3, P4) and one recorded exception (P10). Each is the maintainer's decision of 2026-12-11, with its reason, listed at line 2718. Each is bound to `precise-types-design.md` by the `feat!:` PR, as P2's and P7's departures were. The `GAPS.md` entry of 2026-12-09 is stated as closed by P2. `WanMode` is recorded beside `StpMode` for a split.

### 2. Vendor and tool neutrality

The delta uses the managed-router design's recorded list. Its only new evidence is P2's Junos OS rows (router and switch), P5's profile pages and P14's static-translation task. No list is borrowed or improvised.

### 3. Placement ladder walked

- P4 is now rung 5 `extend` for `remove_group`. The fields are a stated departure from the deprecation period, and rung 3 is argued away at line 906.
- P10 keeps rung 3 for `secret` beside rung 5.
- P8's request/result split amends an unreleased protocol.
- P14 narrows three released writes, effective at once, as its round-one design did for `set_one_to_one_rules`.
- No cheaper rung was missed. `testoperations` holds no caller of a changed member.

### 4. Correct home

The delta does not change any item's home. The `RemoteLoginAuthKind` → `RemoteLoginAuth` mapping for a restore is caller-side. Under rule C6 of the precise-types design, a helper for it would belong in `testoperations` (N2).

### 5. Overlap with capability protocols

The delta adds no new overlap.

### 6. Overlap with operations

None.

### 7. One consumer, and why now

**Substitute accepted:** the maintainer-originated need with neutrality evidence across the 8 router families, carried from efe152e.

**Corpus impact:** the placement table now records each new member against the core threshold, with the round-one counts. Seven members are core, and every one of them is reached by every trigger family. The 20 below the threshold are documented per-method unsupported cases with `GAPS.md` entries. The driver-shape and acknowledgement requirement is in "Reference corpus". Both bind the `feat!:` PR (C1).

### 8. Every write verifiable

The delta adds no write and leaves each paired read unchanged:

- `set_remote_login_auth` → `get_remote_login_auth`.
- `set_zone_firewall_enabled` → `get_zone_firewall_enabled`.

Its new multi-step outcomes name each step and say the driver puts nothing back:

- P6 `DISABLED` with a global exclusion.
- P7 `set_ospf_config(None)` with interface lines.
- P12 a limit of `0` with the unbind.

No member promises the resulting state or asks for a read-back. P8's `AS_HELD` sends nothing for its line, so a read-back written back sends nothing.

### 9. Precise types

- `RemoteLoginAuth` and `RemoteLoginAuthKind` are closed enums.
- The write is a `dict` keyed by the device's own line name, with no `Any` or `object`.
- P4's fields keep their types, with each `None` stated.

No imprecise member is added.

### 10. Proportionality

The delta adds one enum (`RemoteLoginAuthKind`, so four new enums in all) and turns three defaulted fields into required keyword-only fields. There is no `OTHER` member, and no runtime code goes into `testprotocols`.

What a type checker catches afterwards that it did not catch before:

- a released `RedundancyGroup(...)` that omits the new fields, which now raises at construction instead of silently removing settings;
- a caller passing a cannot-tell value to `set_remote_login_auth`.

The cost: every construction names three fields, and a restore maps one enum to the other. This is proportionate: `yes` on every row.

### 11. Method grain

- **Atomic.** No new window.
- **Orthogonal.** The static-translation writes no longer write the marks (P14, C9 met). On the profile family, P5's `set_zone_firewall_enabled` writes only the two activations. It creates no profile and refuses rather than choose one.
- **Covered.** The new refusals each carry a `GAPS.md` entry.
- **Orchestration.** Nothing new.

No finding.

### 12. Unambiguous members

- **P5 one meaning:** met. The read raises instead of folding two address families or two profiles into one `bool`, and `True` is accepted only where no choice is involved.
- **P5 undo (new, on changed lines 1054–1076).** The read reports `True` on a device that holds several profiles, as long as both address families activate the one holding the zone pairs. From that state:
  - `set_zone_firewall_enabled(False)` is accepted and removes both activations.
  - `set_zone_firewall_enabled(True)` is then refused because the device holds several profiles.

  So the found value cannot be written back. That breaches P1's "Undo" ("every write has a removal member, or a found value that can be written back"). The gap stated at line 1074 covers only a device that holds no profile (C2).
- **P8 ask or tag:** met. The request enum has no cannot-tell member, and the result enum has `UNKNOWN` with the "unrecognised word" sentence. `AS_HELD` is an explicit caller choice, and `level` has no default. Identity: the write is keyed by the device's own line name, so a duplicate cannot arise.
- **P2 values carry their meaning:** see N1 for the released switch family.
- **P14 identity:** each refusal names its interfaces, and a rule with `uplink` `None` or `"any"` needs every uplink. No finding.

### Conditions

- C1 [was C1] (P1–P14): Deferred to the `feat!:` PR, as the proposal states (line 2797):
  - Update the manifest rows of `docs/architecture/managed-router-protocol-design.md` ("12. Landing manifest") with exactly the placements in the table at line 2807.
  - Record each documented per-method unsupported case in `GAPS.md` on every family that refuses it.
  - Before that PR merges, every router reference driver implements or refuses each new and changed member with its source. So do the switch, appliance and CPE gateway drivers for the shared members.
  - Those implementations have the plugin driver shape and acknowledge every call: they check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write (`docs/archetypes/README.md`, "The reference corpus").
- C2 (P5): On the family whose switch activates a named profile per address family, make the found value of `set_zone_firewall_enabled` writable back on every device where the read reports `True`. Two options:
  - Accept `True` wherever exactly one held profile holds the capability's zone pairs, whatever other profiles the device holds. The profile is then determined without a choice, which is the state the read already requires for `True`.
  - Refuse `False` per value where `True` would then be refused (the device holds several profiles), naming the profiles.

  Either way, keep the "no profile" case as the stated gap of line 1074. State the result in P5's design text, its *Affected* sentence (line 1104), the `GAPS.md` bullet in "Release and migration" and "Choices made by the author".

### Notes

- N1 (P2): On the released switch family of the same operating system, `distance` reads `None` where only a per-route preference is held. The bullet at line 380 gives `None` the meaning "none is configured on the entry and the device default applies", but there the per-route preference applies, not the default. The `lossy:` line and the `GAPS.md` entry state this. A clause in the `None` sentence naming that family's exception until its switch pass would keep the field's stated meaning true on every family.
- N2 (P8): A read-back written back to `set_remote_login_auth` has to be mapped (`RemoteLoginAuthKind` → `RemoteLoginAuth`, `UNKNOWN` → `AS_HELD`). Under rule C6 of the precise-types design, that transition belongs in `testoperations`. Consider naming the restore mapping among the deferred `testoperations` operations under "Out of scope".
- N3 (P8): The round-2 response cites `UrlMatch` / `UrlMatchKind` as the precedent for the split. In the contract, `UrlMatch` serves both request and result, and `UrlMatchKind` is a separate result tag, not a request/result pair of one vocabulary. The precedent the rule names is rule 2 of "The cannot-tell member" and the `StpMode` entry. Citing those would be more exact.
- N4 (P14): *Affected* (line 2455) still lists only `set_one_to_one_rules` as released on `ApplianceNat`. The Mechanism (line 2433) and the changelog of public `main` show that `set_one_to_many_rules` and `set_port_forwarding_rules` were released there too. Align the sentence.

## Review response (testprotocols review team, 2026-12-11)

This is round 3, the last the cap allows for this proposal. The revision answers the round-2 review (C1 carried, C2 on P5) and adds an Outcome. The full question set was re-applied to the current text. The new findings come from the P5 text written for round-2 C2, and from the Outcome.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Rules unchanged since round 2. The sweep table is complete. C1 carried to the `feat!:` PR. |
| P2 | accept with conditions | yes | One record per next hop with a complete key. The per-route/per-next-hop preference and the switch family's `None` exception are stated. C1 only. |
| P3 | accept with conditions | yes | `""` is a recorded departure with a *Consumer action*. C1 only. |
| P4 | accept with conditions | yes | Required keyword-only fields fail loudly. `remove_group` is placed below the threshold. C1 only. |
| P5 | accept with conditions | yes | Round-2 C2 is met for one profile holding the zone pairs. The read still reports `True` on a device where two profiles hold them, and that found value cannot be written back (C2). |
| P6 | accept with conditions | yes | Carried. C1 only. |
| P7 | accept with conditions | yes | Carried. The grading of the shared families is a stated precondition of the `feat!:` PR. C1 only. |
| P8 | accept with conditions | yes | Request/result enums and the required `level` stand. C1 only. |
| P9 | accept with conditions | yes | Carried. C1 only. |
| P10 | accept with conditions | yes | The shared `SecretForm` is a recorded maintainer exception. C1 only. |
| P11 | accept with conditions | yes | Carried. C1 only. |
| P12 | accept with conditions | yes | Carried. C1 only. |
| P14 | accept with conditions | yes | The static-translation writes refuse while a needed mark is missing. C1 only. |
| P13 | accept with conditions | yes | The bound-list pair is core at 6 of 8, including every trigger family. C1 only. |

### Round-2 conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 (P1–P14) | deferred to the `feat!:` PR, as the document states | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:2799`, `:2806`–`:2839`, `:3272` |
| C2 (P5) | met for a device on which exactly one profile holds the zone pairs. A remaining case is raised as C2 below. | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:1064`–`:1069`, `:1109`–`:1111`, `:2752`, `:3112` |

The round-2 notes N1 to N4 are answered at `:383`–`:385`, `:2623`–`:2626`, `:3251` and in P14 *Affected*. Notes bind nothing, and they are not re-checked here.

### 0. Neutrality

Passes. Every vendor, product and document name in the design text sits inside a **Neutrality evidence** block: P1 288–312, P2 516–547, P3 746–800, P4 962–982, P5 1121–1144, P6 1244–1267, P7 1484–1516, P8 1716–1737, P9 1853–1879, P10 2079–2140, P11 2221–2238, P12 2311–2331, P14 2470–2480, P13 2580–2591. The only other occurrences are in the appended review responses.

The Summary, the item design text, "Out of scope", "Release and migration", "Reviewer questions", "Settled by the maintainer", "Choices made by the author", "Device checks", both response tables and the Outcome name families by count only. The use case is a neutral id. The diff adds exactly one file under `docs/proposals/`, which matches `KIND=proposal`.

### 1. Recorded decisions

Nothing is reopened silently. The reopened decisions are listed in "Reviewer questions" §1, each with the item's Need as evidence:

- "Read and write reach", the removal clause;
- the static-routes design's name as the handle;
- the managed-router design's top-privilege-level read;
- the harmonisation `OspfConfig.router_id` row;
- the `SiteToSiteVpnConfig.hubs` sentence.

The four departures (P2, P7, P4, P3) and the `SecretForm` exception (P10) are maintainer decisions of 2026-12-11, listed under "Recorded departures" (`:2727`). The `feat!:` PR records them in `precise-types-design.md`.

### 2. Vendor and tool neutrality

The items use the managed-router design's reviewed-family list. It is ratified (`managed-router-protocol-design.md`, review record: "family list ratified"; 8 families, 3 trigger families). The shared items grade the switch, appliance and gateway families from their own designs' lists. No list is borrowed or improvised.

### 3. Placement ladder walked

No change since round 2, and no cheaper rung was missed:

- P2's name form is `deprecate`, on the pattern of `LinkAggregation.remove_group`. The record break is a stated departure.
- P10's `secret` is rung 3, beside rung-5 widened parameters.
- P3–P7, P11, P12 and P14 are `extend`: new members, plus narrowings of released docstrings.
- P8 and P13 amend protocols that are new in 0.14.0.
- The protocol-level `...` default for the key form's `gateway` and `interface` has a released precedent in `GatewayRedundancy.get_group(group_id, interface=...)`.
- `testoperations` holds no caller of a renamed or retyped member, so no fallback is owed.

### 4. Correct home

All items are contract meanings and members in `testprotocols`. The restore mapping of the remote-login modes is named as a deferred `testoperations` operation (`:2623`), in line with rule C6.

### 5. Overlap with capability protocols

No unseen overlap. Each switch is a pair on the capability whose writes depend on it. The two shared device settings (the router ID and the AAA server order) are stated as one device list with two readers, and each write refuses what would change the other's read.

### 6. Overlap with operations

None.

### 7. One consumer, and why now

**Substitute accepted:** the maintainer-originated need, with neutrality evidence across the 8 router families and, for the shared members, across the shared families. "Why now" holds: the archetype is unreleased.

**Corpus impact** (reference corpus, commit b0eb27a). The placement table (`:2816`–`:2835`) adds up to 27 new members: 7 core and 20 documented per-method unsupported cases, none a tier. Every core row reaches all 3 trigger families and at least 5 of 8. The router matrix agrees that one family refuses `FirewallZones` whole, so `remove_forwarding` is 7 of the 7 families that compose the capability.

The manifest rows, the `GAPS.md` entries and the reference drivers can only land with the `feat!:` PR. So can the plugin driver shape and acknowledgement of every call, which the document states at `:2799`–`:2805`. They stay C1.

### 8. Every write verifiable

Unchanged since round 2. Every new write has its paired read, as listed in "Reviewer questions" §8. No member promises the resulting state or asks for a read-back. The multi-step writes name their steps and their failure outcome. P5's `set_zone_firewall_enabled` pairs with `get_zone_firewall_enabled`; its undo gap is a question-12 matter (C2).

### 9. Precise types

No `Any` or `object`. The closed sets are enums: `SecretForm`, `NatInterfaceRole`, `RemoteLoginAuth` and `RemoteLoginAuthKind`. The five new records (`Secret`, `InterfaceService`, `NatInterfaceMark`, `OneToOneUplinkState`, `RemoteLoginLine`) are frozen dataclasses with no checks. `AaaServerConfig.secret` defaults to a frozen `Secret`, which a dataclass accepts as a default. No imprecise member is added.

### 10. Proportionality

27 members, 5 records and 4 enums; three required keyword-only fields (P4) and one defaulted field (P10). There is no `OTHER` member, no raw-word companion, and no runtime code in `testprotocols`: the name-form warning lives in the driver (C1), and `Secret` holds no check (C5).

What a type checker catches afterwards:

- a driver missing a removal member or a switch pair;
- a positional or `next_hop` `StaticRoute`;
- a released `RedundancyGroup(...)` that omits the new fields;
- a cannot-tell value passed to `set_remote_login_auth`;
- a `get_bgp_config()` caller that ignores `None`.

This is proportionate: `yes` on every row.

### 11. Method grain

- **Atomic:** no new window.
- **Orthogonal:** on the profile family, `set_zone_firewall_enabled` writes only the two activations, creates no profile, and refuses rather than choose a profile.
- **Covered:** each refusal carries a `GAPS.md` entry.
- **Orchestration:** nothing new.

No finding.

### 12. Unambiguous members

- **P5, one meaning and undo (on lines changed for round-2 C2).** The read says `True` "where both address families activate the profile that holds the capability's zone pairs" (`:1060`). It raises only where the families differ, or where they activate a profile that does not hold the pairs (`:1061`–`:1063`). The write refuses `True` "where no held profile, or more than one, holds the zone pairs" (`:1067`–`:1068`).
  - On a device where two profiles hold the zone pairs and both address families activate one of them, the read text gives `True`: the activated profile does hold the pairs, and no raise condition applies. Its definite article ("the profile that holds") leaves the driver to interpret a case it does not cover.
  - From that state, `set_zone_firewall_enabled(False)` is accepted, and the found `True` is then refused.
  - So the claim at `:1066` and in "Choices made by the author" (`:3113`), "a found `True` can always be written back", does not hold there. This breaches P1's "Undo" on the very member C2 was about (C2).
- **P8, ask or tag:** met. `level` is required. The request enum has no cannot-tell member, and the result enum has `UNKNOWN` with the unrecognised-word sentence. The write is keyed by the device's own line name. One stale wording is N3.
- **P2, values carry their meaning:** met. The `None` of `distance` names the released switch family's exception until its pass (`:382`–`:385`).
- **Identity, omission, partial reads, one device list:** unchanged since round 2. No finding.

### Conditions

- C1 [was C1] (P1–P14): deferred to the `feat!:` PR, as the proposal states (`:2799`, `:2806`):
  - update the "12. Landing manifest" rows of `docs/architecture/managed-router-protocol-design.md` with exactly the placements of the table at `:2816`;
  - record every documented per-method unsupported case in `GAPS.md`, on each family that refuses it;
  - before that PR merges, every router reference driver implements or refuses each new and changed member with its source, and the switch, appliance and CPE gateway drivers do the same for the shared members;
  - those implementations have the plugin driver shape and acknowledge every call: they check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write (`docs/archetypes/README.md`, "The reference corpus").
- C2 (P5): on the family whose switch activates a named profile per address family, state that `get_zone_firewall_enabled` raises naming the profiles ("Ambiguous object") where more than one held profile holds the capability's zone pairs, as the write already refuses `True` there. The read then reports `True` only where exactly one profile holds them, which makes "a found `True` can always be written back" true. Apply this in P5's *The switch per address family* paragraph (`:1059`–`:1063`), its *Affected* sentence (`:1109`) and the "Choices made by the author" bullet (`:3112`).
- C3 (P1–P14): the Outcome records every item as `accepted`, yet every item's review decision is `accept with conditions`, and each still binds C1 (and, after this round, P5 binds C2). Record each item as `accepted with conditions`, as the merged managed-router-scope proposal does for items with a binding condition. Keep the binding column, adding C2 for P5. Then the Outcome, the header Status and this table agree.

### Notes

- N1: the header still reads `Round | 2`. This revision answers the round-2 review, so this is round 3. Setting the field to 3 keeps the record exact.
- N2: the PR body says "3 new enums, 4 defaulted fields". The document now has four enums (`:2955`, with `RemoteLoginAuthKind`), three required keyword-only fields and one defaulted field. The PR body is not the record, so this only misleads a reader of the PR page.
- N3 (P8): the "Choices made by the author" bullet "The login-order read without a level raises naming the levels where they differ" (`:3122`) predates round-2 C7. `get_login_order` takes no level, and `level` now has no default. The raise belongs to `get_command_authorization(level=None)` and `get_accounting(level=None)` (`:1611`–`:1613`). Rewording the bullet would match the item.

## Review response (testprotocols review team, 2026-12-11)

Status refresh after the final round (round 3, the last the cap allows). This is not a further round. Scope: the answers to the round-3 conditions, the Outcome, and the item text revised to meet them. The round-3 notes are not conditions and are not re-checked.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Carried from round 3. C1 binds the `feat!:` PR. |
| P2 | accept with conditions | yes | Carried from round 3. C1 only. |
| P3 | accept with conditions | yes | Carried from round 3. C1 only. |
| P4 | accept with conditions | yes | Carried from round 3. C1 only. |
| P5 | accept with conditions | yes | Round-3 C2 met: the read raises where more than one held profile holds the zone pairs, so a found `True` can be written back. C1 only. |
| P6 | accept with conditions | yes | Carried from round 3. C1 only. |
| P7 | accept with conditions | yes | Carried from round 3. The grading of the shared families stays a precondition of the `feat!:` PR. C1 only. |
| P8 | accept with conditions | yes | Carried from round 3. C1 only. |
| P9 | accept with conditions | yes | Carried from round 3. C1 only. |
| P10 | accept with conditions | yes | Carried from round 3. C1 only. |
| P11 | accept with conditions | yes | Carried from round 3. C1 only. |
| P12 | accept with conditions | yes | Carried from round 3. C1 only. |
| P14 | accept with conditions | yes | Carried from round 3. C1 only. |
| P13 | accept with conditions | yes | Carried from round 3. C1 only. |

### Final-round conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 (P1–P14) | carried: it binds the `feat!:` PR, and the document says so | `pr-head/docs/proposals/2026-12-11-reversible-writes.md:2803`–`:2809`, `:2810`–`:2843`, `:3293`, Outcome `:3307`–`:3320` |
| C2 (P5) | met | `:1063`–`:1065` (the read raises naming the profiles "whatever is activated", and reports `True` only where exactly one held profile holds the zone pairs); *Affected* `:1112`–`:1115`; "Choices made by the author" `:3116`–`:3122`; response table `:3294` |
| C3 (P1–P14) | met | Outcome `:3300`–`:3320`: each of the 14 items is `accepted with conditions`, dated 2026-12-11, and the binding column keeps C1 for every row and adds round-3 C2 for P5. The header Status (`:8`) and the PR body agree. |

### What changed since the final-round review

- **Scope of the revision.** Lines before P5's *The switch per address family* paragraph keep the line numbers the round-3 review cited (for example `:1060` and `:382`). Every later reference moves by a uniform +4 or +5 lines (`:2727`→`:2731`, `:2816`→`:2820`, `:3122`→`:3127`). That shift is exactly the added P5 sentences and the reworded "Choices" bullet. So the revision touches only the text that the round-3 conditions and notes asked for.
- **No new design.** P5's change narrows when `get_zone_firewall_enabled` reports a value on the one family with the profile switch. It adds a per-value raise ("Ambiguous object") that round-3 C2 asked for word for word. The revision adds no member, changes no signature, and adds no placement. The placement table (`:2820`–`:2843`) still has 27 new members: 7 core and 20 documented per-method unsupported cases. The `GAPS.md` bullet for P5 (`:2755`–`:2758`) already covered "more than one" held profile and needs no change.
- **Outcome against the final-round table.** All 14 items, in the document's order (P14 before P13), carry the round-3 decision `accept with conditions`. None is upgraded.
- **Neutrality.** The revised lines (`:1063`–`:1065`, `:1112`–`:1115`, `:3116`–`:3122`, `:3285`–`:3320`) name families by count only. Vendor names stay inside the Neutrality evidence blocks.
- **Round-3 notes.** N1 (the header reads round 3, `:7`), N2 (the PR body counts four enums, three required keyword-only fields and one defaulted field) and N3 (the bullet now names `get_command_authorization(level=None)` and `get_accounting(level=None)`, `:3127`–`:3129`) are answered. Notes bind nothing.

### Conditions

- C1 [was C1] (P1–P14): carried. It can only be met by the `feat!:` PR, as the document states (`:2803`–`:2843`):
  - update the "12. Landing manifest" rows of `docs/architecture/managed-router-protocol-design.md` with exactly the placements of the table at `:2820`;
  - record every documented per-method unsupported case in `GAPS.md`, on each family that refuses it;
  - before that PR merges, every router reference driver implements or refuses each new and changed member with its source, and the switch, appliance and CPE gateway drivers do the same for the shared members;
  - those implementations have the plugin driver shape and acknowledge every call. They check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write (`docs/archetypes/README.md`, "The reference corpus");
  - the departures and the `SecretForm` exception are recorded in `precise-types-design.md`, and the shared switch and appliance families are graded before that PR is reviewed (`:2795`–`:2802`), as the Outcome rows state.

### Notes

- N1 (P5): on the profile family, a device where more than one held profile holds the zone pairs now reads as "Ambiguous object". Even so, `set_zone_firewall_enabled(False)` is still accepted there (`:1066`), and `True` is then refused. The test was told, because the read raised before the write, so this does not break the rule that a reported value can be written back. It does leave a write whose prior state the contract cannot report. A later revision could refuse `False` per value where the read raises, naming the profiles (the second option of round-2 C2). This binds nothing.

---

## Record — shared families graded for `enabled=False` (2026-12-12)

The precondition of the `feat!:` PR ("Release and migration", *Precondition of the `feat!:` PR*,
the maintainer's decision of 2026-12-11): the 10 switch and appliance families that compose `Bgp`
(5 switch, 5 appliance) and the 7 switch families that compose `Ospf` were graded on what
`enabled=False` does today on each, whether an off form is on a page of the family's own
operating system, and what the removal (`None`) sends and whether that form is on such a page.
The drivers were read as claims and the decision follows the documentation where the two differ.
Families are named here by count only. Recorded on 2026-12-12, after the maintainer's rulings of
that date (below), and before the `feat!:` PR is reviewed; the dated deltas of
`docs/architecture/bgp-protocol-design.md` and `docs/architecture/l3-switch-protocol-design.md`
(2026-12-13) restate it per archetype.

### Per-set summary

| set | families | hold an off state | refuse `enabled=False` (of which accepted only with AS 0) | remove on `None` by today's form | by a newly cited form | by the never-configured state | refuse `None` | refuse the capability whole |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| switch `Bgp` | 5 | 3 | 2 (1) | 2 | 2 | 1 | 0 | 0 |
| appliance `Bgp` | 5 | 1 | 4 (1) | 0 | 1 | 2 | 2 | 0 |
| switch `Ospf` | 7 | 5 | 1 (0) | 1 | 3 | 1 | 1 | 1 |

What each decision rests on, one value per cell: the family's page re-read and agreeing with the
driver's present form; re-read and disagreeing, the decision following the page; the driver's
citation only; no source named; or an absence established over the family's full reference.

| set | re-read, agrees | re-read, disagrees | driver's citation only | no source named | absence established |
| --- | --- | --- | --- | --- | --- |
| switch `Bgp` (5) | 4 | 1 | 0 | 0 | 0 |
| appliance `Bgp` (5) | 2 | 2 | 0 | 0 | 1 |
| switch `Ospf` (7) | 4 | 1 | 0 | 0 | 2 |

- 9 cells hold an off state: 3 on a mode-level shutdown statement of a command line (in 2 of
  them the driver removes the process on `enabled=False` today, so the write changes), 2 on a
  flag of the instance object of a REST interface, 2 on an enabled flag of an object that always
  exists, and 2 on a protocol-level disable statement (where the read also recognises a generic
  deactivation of the protocol). All 9 carry a device check: the page does not print how the read
  shows the off state, or does not say that the configuration is kept, or is of another release
  or platform of the family's operating system (5 of the 9).
- 7 cells refuse `enabled=False`: 2 accept it only with AS 0, the documented disabling value, so
  the device holds a switched-off process only without its AS (counted as refusals); 4 because
  the family's reference shows no process switch, over full command chapters, a full schema or a
  full field list (one of them on another release); 1 because the page names the field but not
  its effect, and the driver's write may not apply.
- Of the 6 removals by a newly cited form, 2 replace the form the driver sends on `enabled=False`
  today (in 1 the page's form differs literally), 2 are forms the driver sends today only on a
  protocol-version change, and 2 are forms the driver never sends, 1 of them offered only together
  with a reverse path (the object's creation and its association) that is not built today. The 3
  removals by today's form rest wholly on a re-read page.
- The 4 removals by the never-configured state write an object that always exists back to that
  state, by the maintainer's rulings; in all 4, emptying a list or table through the interface is
  printed on no page (a device check). Each is refused per value, naming the field or table, while
  a field outside the record is held at a value other than its documented default or a table
  outside the record holds an entry; only scalars with no documented default are listed as lossy.
  In 1 of the 4 the removal never writes a field the device shares beyond the managed object, and
  the `None` read ignores that field.
- The 3 refusals of `None` sit on 3 families, none in two sets: 2 because the never-configured
  state of an object that always exists is on no page (the read never returns `None`, a stated gap
  of the family), and 1 because no operation removes the section and the pages describe an omitted
  part as following an inherited profile. None of the 3 families can switch the process off or
  remove it: each also refuses `enabled=False`.
- A write that changes the AS of a held process is refused per value in 2 appliance `Bgp` cells,
  neither changing a count above: in 1 the page states that the AS is shared beyond the managed
  object and that changing it disrupts other devices and tunnels; in 1 the documentation prints a
  remove-then-configure procedure for an AS change in another configuration workflow of the same
  product, applied to the driver's object under the maintainer's principle below (ruling 11),
  and a device check may relax it.
- 13 differences between a driver and the current documentation stand, each fixed by the driver
  task that owns the family.

### The maintainer's rulings of 2026-12-12, as rules

Given on the grading, they bind every `Bgp` and `Ospf` cell whose object cannot be created or
deleted (an object that always exists, with only a read and a write), and the drivers that
implement them.

- **Ruling 1.** Where the disabling value of an always-present object is its documented default, its
  never-configured state is the `None` state: the read returns `None` exactly for it, and
  `set(None)` writes it.
- **Ruling 2.** For an always-present object in general: (1) where the never-configured state is on a
  page, it is the `None` state, and parts of the write no page shows (emptying a table) are sent
  with a device check; (2) where it is on no page, there is no guess: `set(None)` is refused per
  value, the read never returns `None`, and the family's docstring states the gap, naming the
  page or device check that closes it.
- **Ruling 3.** Where the only off state carries AS 0, a record with AS 0 and held neighbour or network
  tables reads as a disabled record, never `None`; `enabled=False` is accepted with AS 0 (so a
  read value can be written back) and refused per value with any other AS.
- **Ruling 4.** Where a family has two documented markers for a switched-off protocol (a disable
  statement and a generic deactivation), the write uses the one its pages show for that protocol,
  and the read recognises both on every protocol; the configuration read keeps the lines that
  carry them.
- **Ruling 5.** Where a routing object takes effect only through its association with a service
  context, the read reports that association (a detached object is not reported as running);
  `enabled=False` stays refused until a page or device check shows what detaching does; `None`
  (the association removed, then the object) is offered only together with the reverse path, the
  object's creation and its association.
- **Ruling 6.** An `enabled=False` write on an always-present object sends the held record fields with
  the flag, so it does not depend on the interface keeping fields it is not sent; a device check
  confirms they are still held.
- **Ruling 7.** Where the never-configured state is only an inference (no empty configuration printed,
  table emptiness inferred from entry keys, a required field with no default), ruling 2(2) applies, not
  ruling 2(1).
- **Ruling 8.** The removal is refused per value while the process holds a setting no read reports,
  naming it (P7): the read returns `None` only when the record's fields are empty and no field
  outside the record is held at a value other than its documented default; `set(None)` is refused
  per value naming such a field; a field whose default is on no page cannot be judged and is listed
  in the family's `lossy:` note; the BGP router ID is read and written by its own members and is
  not such a field. No record changes; timers and authentication stay candidates for a later cycle.
- **Ruling 9.** A table of the object that the record does not carry blocks `None` whenever it holds any
  entry: the read returns a record and `set(None)` is refused per value naming the table; "no
  entry" is checked directly, with no documented default needed; only scalar fields without a
  documented default stay `lossy:`. An interface placed in an area is a record field and blocks
  `None` too.
- **Ruling 10.** A setting the documentation says is shared beyond the managed object (a value that holds
  for a whole organization) is never written by this capability: `set(None)` leaves it, the `None`
  read ignores it, a write whose value differs from the held one is refused per value naming the
  effect, a write whose value equals it is sent without it, and the driver's docstring states that
  the capability reads the setting and does not change it.
- **Ruling 11.** A principle: the reference drivers were written from a reading of the documentation
  then at hand; where the current documentation counters that reading, the driver is aligned with
  the current documentation, the difference recorded and what the page does not settle left as a
  device check.
- With them, a rule accepted the same day: `set(get())` over a held state equal to the request
  compares first and sends nothing, also on a family that refuses the value per value.

## Record — the reference corpus against the proposal (2026-12-14)

Recorded before the `feat!:` PR is reviewed, under condition C1 ("before that PR merges, every
router reference driver implements or refuses each new and changed member with its source"), and
with the maintainer's decisions of 2026-12-14. The accepted items above stand as written; this
record states where the drivers, as built, count differently from them and what the maintainer
decided on what the drivers found. Families are named by count only.

### Counts as built, against the placement table

A member counts on a family where the family implements it on a setting the device holds
("Release and migration", *Placement against the core threshold*). Members whose count differs
from the table:

| Member | Item | Table | As built | Placement |
| --- | --- | --- | --- | --- |
| `list_interface_services`, `set_interface_service_enabled` | P3 | 1 of 8; 0 of 3 | 2 of 8; 1 of 3 | unchanged (documented per-method unsupported case) |
| `get_zone_firewall_enabled`, `set_zone_firewall_enabled` | P5 | 1 of 8; 1 of 3 | 2 of 8; 2 of 3 | unchanged (documented per-method unsupported case) |
| `get_bgp_router_id` | P7 | 5 of 8; 3 of 3 | 7 of 8; 3 of 3 | unchanged (core) |
| `get_ospf_router_id` | P7 | 5 of 8; 3 of 3 | 8 of 8; 3 of 3 (on 1 the running ID of an OSPFv3 process refused per value until a page shows its output) | unchanged (core) |
| `get_remote_login_auth`, `set_remote_login_auth` | P8 | 1 of 8; 0 of 3 | 3 of 8; 2 of 3 | unchanged (documented per-method unsupported case) |
| `get_server_order`, `set_server_order` | P10 | 1 of 8; 0 of 3 | 4 of 8; 1 of 3 | unchanged (documented per-method unsupported case) |
| `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled` | P14 | 1 of 8; 0 of 3 | 2 of 8; 1 of 3 | unchanged (documented per-method unsupported case) |

Every other row of the table counts as built. No member crosses the core threshold in either
direction, so every placement stands; the manifest rows carry the counts as built
(`docs/architecture/managed-router-protocol-design.md`, §12, the paragraph of 2026-12-14).

- **P10, the server order.** The order is held on 4 of 8 router families: on 3 one order per
  protocol, on 1 a single list for the one protocol it holds; the found order is accepted and
  any other refused per value where no reorder form is cited. By the maintainer's decision of
  2026-12-14 the pair takes a per-protocol form before 0.14.0; that signature, its docstrings
  and this item's amended text follow in a change of their own, and this record changes no
  signature. The switch family that holds an order per profile keeps refusing the pair, a
  `GAPS.md` entry, not settled.
- **P10, the secrets.** One counting rule for both secrets: a family is counted by the form its
  read gives for a secret the device prints in its stored form, and as `CLEAR` only where the
  device prints the secret itself. The AAA secret reads `DEVICE_STORED` on 4 of 8 router
  families, `CLEAR` on 2 and `UNREADABLE` on 2 (*Affected* counted 4, 3 and 1); the SNMP
  community `CLEAR` on 5, `DEVICE_STORED` on 2 and `UNREADABLE` on 1, as *Affected* states. On
  the switch families the set is every family that implements the AAA server read: 11 of the
  14 switch reference families (*Affected* counted 9). On all 11 a key the device prints in a
  stored form, or does not print, reads `UNREADABLE`, and none reads `DEVICE_STORED`; a key
  held in clear reads `CLEAR` on 5 of them (on 2 under a cited source, on 3 `unverified:`). On
  the same 11 the server order: none returns an order, 2 read `None` (no device-wide order),
  and 9 refuse the pair until it is established whether they hold one.
- **P13, the unbind.** The device check made before the `feat!:` PR found the unbind cited on
  the 5 list families it covered: on 3 a form that names the list, on 2 a form that names the
  slot only, which the driver sends; with the 1 cited before, `set_bound_list(…, None)` is
  sent on all 6 list families and refused on none.
- **P3, P6 and P7 on the shared families.** `enabled=False` is refused as the grading of
  2026-12-12 records (the record above): on 2 of 5 switch `Bgp` families, 4 of 5 appliance `Bgp`
  families and 1 of 7 switch `Ospf` families, an acceptance only with AS 0 counted as a refusal
  (a further switch family refuses `Ospf` whole); on the appliance family whose BGP object takes
  effect only through its association with a service context it stays refused, by Ruling 5. The
  configured BGP router ID pair (*Affected* of P7 counted 2 switch and 0 appliance families)
  is implemented on the 5 switch `Bgp` families and, on the 5 appliance families, the read on
  4 of 5, the write on 3 of 5, the pair refused on 1, and `get_device_router_id` on 1
  switch family, whose one router ID setting it reads (the parenthetical on *Affected* moved
  2026-12-17 to follow the pair it corrects; no change of meaning). The running router IDs are
  read on 3 of the 5 switch `Bgp` families and 3 of the 7 switch `Ospf` families. The DHCP service switch
  pair is read and written on 3 switch families (P6). The interface-service pair (P3) reads
  `None` on 2 switch families, whose cited pages establish that they hold no such service.
- **Device checks.** The three made before the `feat!:` PR have their outcomes: P8 (device
  check 8), "nothing configured" is not a login-order state of its own on that family, whose
  read reports the methods the device applies, so a write of `None` stays refused per value
  there, by design; P10 (device check 10), both switch families read `UNREADABLE` (on 1 the
  secret is write-only; on the other for a stored key, a key held in clear reading `CLEAR`);
  P13 (device check 13), as above. Over all 14 checks, the reference drivers record 228 rows on
  32 families: 74 answered yes, 28 answered no and 126 open, each open row with the behaviour
  its driver states until the check is made.

### The maintainer's decisions of 2026-12-14

1. **`LOCAL_ACCOUNTS`** is a member of `RemoteLoginAuth` and `RemoteLoginAuthKind` (P8), with
   one meaning: the line itself checks the device's local user table, whatever the login order
   holds; `LOGIN_ORDER` is the line following the device's login order, which may itself name
   the local accounts. A family whose lines have no such mode refuses the value per value.
2. **A switch read's `None`.** `get_zone_firewall_enabled` (P5) and `get_dhcp_service_enabled`
   (P6) have three cases: where the family holds the switch, the read returns its state; where
   the family's cited pages establish that it has no such switch, the read returns `None` and the
   write refuses; where the cited pages neither show the switch nor establish its absence, both
   members of the pair raise `NotSupportedError`. The sentence "it never raises for want of a
   switch" goes.
3. **The bound list stays single-name** (P13): while a slot holds more than one list, the read
   raises naming them ("Ambiguous object") and `set_bound_list` refuses the slot per value. A
   list-valued pair is a later candidate, additive (`GAPS.md`, 2026-12-14).
4. **The removal rule binds `DhcpMode.DISABLED` and the empty shaping list.**
   `set_interface_dhcp(…, DISABLED)` (P6) and `set_shaping_rules([])` (P12) are refused per
   value, nothing sent, naming the object and the setting (never the held text), while what
   they would remove holds a setting no read reports or state their read cannot state. The
   removals P1 keeps ("Whom the rules bind") keep their stated behaviour this cycle.
5. **`remove_static_route` by key over an entry the read cannot state** (P2): refused per value,
   naming the entry, wherever `list_static_routes` would raise over the entry that answers. The
   fix, after 0.14.0, makes discard and interface-only entries statable in the record, with the
   work on why a read leaves objects out ("Out of scope").
6. **The server order per protocol**, before 0.14.0 (P10, above); its signature follows in its
   own change.
7. **`StaticRoute.distance` reads `None` for "none configured"** (P2), also where the family
   documents a default; a read of the effective distance would be a later member of its own,
   not a second meaning of this field.
8. **`AaaClient.remove_server` keeps its behaviour before this cycle**, as the list in P1 ("Whom
   the rules bind") states; bringing the five kept removals under the rules is a candidate after
   0.14.0 (`GAPS.md`, 2026-12-14).
9. **A burst size.** A rate limit the device holds with a burst size other than its documented
   default makes the read raise naming it, for 0.14.0; an optional burst field is added after
   it, additive, with the work on why a read leaves objects out (`GAPS.md`, 2026-12-14).
10. **A field whose form no saved page shows yet** keeps `None` or `()` on that family for
    0.14.0, with the gap stated in the driver (its `unverified:` mark and `lossy:` line) and
    closed per family when the page arrives. `RedundancyGroup.preempt` reads `None` for "none
    configured" (P4), as its field states.
11. **A YANG model dumped from a device** of the family's operating system confirms data-model
    facts (keys, limits, cardinality, the states an object can hold, list ordering, defaults);
    it does not confirm command forms, removal forms, prints or operational output. Where the
    manual and the model disagree, a device check decides. This adds to the source rule
    ("Settled by the maintainer").

*Note (2026-12-14), to the record of 2026-12-12 above:* of the 3 refusals of `None`, the 2 for
want of a never-configured state on a page are those of 1 appliance `Bgp` family and the 1
switch `Ospf` family; the refusal of `None` because no operation removes the section is that of 1
appliance `Bgp` family.

*Note (2026-12-15), to the record of 2026-12-14 above:* two counts there are corrected against the
reference drivers as built. The AAA secret counts of the P10 bullet are per protocol: for a RADIUS
key, `DEVICE_STORED` on 4 of 8 router families, `CLEAR` on 2 and `UNREADABLE` on 2; for a
TACACS+ key, on the 7 router families that hold a TACACS+ client, `DEVICE_STORED` on 5, `CLEAR`
on 1 and `UNREADABLE` on 1 (on 1 family a stored TACACS+ key reads `DEVICE_STORED` while its
stored RADIUS key stays `UNREADABLE`). The device-check totals of the "Device checks" bullet are
229 rows on 32 families: 74 answered yes, 28 answered no and 127 open.

*Note (2026-12-15), to item P10 above:* by the maintainer's decision, the server-order pair is per
protocol, before 0.14.0, as the record of 2026-12-14 announces: `get_server_order(protocol:
AaaProtocol) -> list[str] | None` and `set_server_order(protocol: AaaProtocol, names: list[str]) ->
None` on `AaaClient`, in place of the pair without *protocol* in *The server order* above (the pair
is new in this cycle, so no deprecation path). One meaning per answer: a list where the family holds
one order for this protocol, the names of its held servers of that protocol, as `list_servers`
reports them, in the order the device tries them; `[]` where the family holds such an order and no
server of this protocol is held; `None` where the family holds servers of this protocol but no order
of its own across them (each service names its servers in an order of its own, as `OperatorLogin`
does); `NotSupportedError` where the family cannot answer for this protocol, because it has no
client for it or its cited pages do not show whether an order exists, the message saying which,
never `None` or `[]` for either. A family whose one list serves every service and holds one protocol
only answers that protocol with its list and refuses the other. A held list of one protocol that the
record cannot state makes that protocol's read raise; the other protocol's read and write are
unaffected. `set_server_order(protocol, names)` takes every held server of that protocol once: a
held server of it left out is refused per value, a name given twice is `ValueError`, a name not held
raises `KeyError`, and a name held under the other protocol, held but not in this order, is refused
per value, naming it. The interplay with `OperatorLogin.get_login_order` and `set_login_order`
stands, per protocol. The count of 1 of 8 for the order (*Affected*: "1 of 8 router families holds
one device-wide order", and the tables above) is corrected: 4 of 8 router families hold an order, on
3 one order per protocol and on 1 a single list of its one protocol, as the record of 2026-12-14
counts.

*Note (2026-12-15), to item P13 above:* by the maintainer's decision, the bound-list pair names its
slot, before 0.14.0: `get_bound_list(self, binding: AclBinding, direction: AclDirection, family:
IpFamily | None) -> str | None` and `set_bound_list(self, binding: AclBinding, direction:
AclDirection, family: IpFamily | None, list_name: str | None) -> None` on `AccessLists`, in place of
the pair without *family* in *Proposed design* above (the pair is new in this cycle, so no
deprecation path). Why: on some families one binding covers several slots (an IPv4 and an IPv6
filter slot; one slot per management service), so a name read back could not say at which slots it
was found, and a restore by name could bind more slots than were found. One call names exactly one
slot of the device: the binding (a management binding with its `service`), the direction and the
address family. `family` `None` and `ManagementBinding()` each mean that on this family the slot is
not divided along that axis (one filter covers both address families; one filter covers every
management service); a call that names several slots, or a part of one, is refused per value, the
message saying how the family divides its slots, before any write, so `None` never means "all of
them", and `set_acl` refuses a single-service binding on a shared slot by the same rule. The read
returns the name of the list that slot holds, whoever bound it, `None` where it holds none; lists in
different slots of one binding are separate answers. The write makes that slot hold the list named,
or none, and leaves every other slot of the binding untouched; after it the read of the same slot
returns the name written, or `None`, and the found name written back sends nothing. The driver's own
list that no binding names after the write is deleted, a list without the mark never; where the
driver's own lists of a binding come in an address-family pair, as `set_acl` writes them, each is
the list of its own slot. A test restores by reading each slot, changing it and writing each found
name back to its own slot. The bound list's single name, as the record of 2026-12-14 decides it,
stands for several lists in one slot only: the read raises naming them and the write refuses the
slot per value; a pair for several lists in one slot remains the later candidate.

*Note (2026-12-15, a further note), to item P13 above:* by the maintainer's decision, any one
service of a shared management slot names it for the bound-list pair, in place of the sentence of the
note above that a single-service binding on a shared slot is refused "by the same rule" as in
`set_acl`. Why: that sentence left a slot covering some management services but not all (terminal
lines for SSH and Telnet, say, with other services in slots of their own) unnameable, since
`ManagementBinding()` names several slots and a single service named part of one. Now
`ManagementBinding(service=X)` names the slot that filters service X; where several services share
that slot, the read through either returns the same list and the write through one changes the
filter of every service sharing the slot, and two services may address one slot.
`ManagementBinding()` names the slot only where one filter covers every management service; where
the family holds several management slots it is refused per value, the message saying how the slots
are divided. The address-family axis is unchanged. This differs from `set_acl`, which keeps its
refusal of a single-service binding on a shared slot: its rules select a service by protocol and
port, so filtering the other services would be a side effect of a rule the caller did not write,
while this pair binds a whole existing list to a slot and writes no rule. `IpFamily` is described
also as the address family of a slot here, its values unchanged.

*Note (2026-12-15), to item P8 above:* by the maintainer's decision, `get_aaa_model_enabled` takes
the three cases the record of 2026-12-14 states for the switch reads (*A switch read's `None`*), in
place of "it never raises for want of one" in *The AAA model*: where the family holds the switch,
the read returns its state; where the family's cited pages establish that it has no such switch,
the read returns `None` and the write refuses; where they neither show the switch nor establish
its absence, both members raise `NotSupportedError`. Only a complete command reference, or command
tree, of the family's own operating system that shows no such switch establishes the absence
(`docs/archetypes/README.md`, "The reference corpus"), for this pair as for the zone-firewall and
DHCP-service reads; a procedure, one cited section or the listing of one hierarchy does not. As
built, the pair reads the switch on 1 of 8 router families, reads `None` on 3 and raises on 4.

*Note (2026-12-15), to "Which sources count" (Settled by the maintainer) and to the counts of
item P10:* by the maintainer's decisions, an entry of a command-reference book that the vendor
shares between operating systems counts as a citation for the family's operating system where a
document of that operating system names the book as its command reference for the feature, also
through a list of command references the document points to; whatever operating systems the
entry's own history names. Each such fact names its real source, says that the entry's history
names no release of the family's operating system, and carries a device check. A shared-book entry
that no document of the operating system points to does not count. This adds to the source rule.
With it, 1 router family and the 2 switch families that run the same operating system read a
stored RADIUS or TACACS+ key `DEVICE_STORED`, its input form documented by such an entry. The
counts of the note of 2026-12-15 above (the AAA secret per protocol) and of the record of
2026-12-14 change: for a RADIUS key, `DEVICE_STORED` on 5 of 8 router families, `CLEAR` on 2 and
`UNREADABLE` on 1; for a TACACS+ key, on the 7 router families that hold a TACACS+ client,
unchanged, `DEVICE_STORED` on 5, `CLEAR` on 1 and `UNREADABLE` on 1; on the 11 switch families
that implement the `AaaClient` read, a key printed in a stored form reads `DEVICE_STORED` on 2 and
`UNREADABLE` on 9 (the record said none reads `DEVICE_STORED`). The SNMP community counts are
unchanged.

*Note (2026-12-15), to item 10 of the maintainer's decisions of 2026-12-14 above:* by the
maintainer's decision, the item is replaced: a read never reports `None` or `()` for a value it did
not read. A field whose form no saved page shows yet is parsed from the output the read already
fetches and reported with an `unverified:` mark; where no such output carries it, the read raises
naming the object and the field, the one case in which a released read newly raises for a new field
(`RedundancyGroup`, `StaticRoutes.list_static_routes`). The two cells the item kept at `None`, a
switch family's static-route distance and a switch family's preemption, are closed from saved pages
of the families' own operating systems: both are read. `RedundancyGroup.preempt` reads `None` for
"none configured" only, as its field states.

*Note (2026-12-15), to item P2 above and to its condition C2:* by the maintainer's decision,
`StaticRoute.distance` has one meaning on every family: `None` is "none configured on the entry,
the device default applies", also where the family documents a default, as item 7 of the decisions
of 2026-12-14 states. The second meaning the item allowed on the released switch family that holds
a preference per route and one per next hop (`None` also read where only a per-route preference is
held, until its switch pass) is dropped, and that family no longer keeps its released reading:
there, as on the router family, a held per-route preference is an entry the read cannot state, so
`list_static_routes` raises naming the route and a write onto that route is refused per value. So
the clause of C2 "no released read newly raises" no longer holds for that one family. A family
that cannot state its distance refuses, never reads `None` for it.

*Note (2026-12-16), to the note of 2026-12-15 on item P8 above:* by the maintainer's decision, the
complete reference of the feature's whole configuration tree of the family's own operating system
also establishes the absence of such a switch, beside a complete command reference or command
tree; the rule binds the three device-wide switch reads that state three cases
(`get_aaa_model_enabled`, `get_zone_firewall_enabled`, `get_dhcp_service_enabled`), and no other
`None` (`docs/archetypes/README.md`, "The reference corpus").

*Note (2026-12-16), to the note of 2026-12-15 on item P2 and its condition C2 above:* its "one
meaning on every family" excludes only the meaning it drops: `StaticRoute.distance` reads `None`
where none is configured on the entry, and also where the family's entry holds no distance; it
never reads `None` for a value not read or one that cannot be stated.

*Note (2026-12-16), to the note of 2026-12-15 on item 10 of the maintainer's decisions of 2026-12-14
above:* "the one case in which a released read newly raises for a new field" reads "a case": the
note of the same date on item P2 adds another, a held per-route preference on the released switch
family.

*Note (2026-12-16), to the neutrality table of item P2 above:* on the appliance family whose
"Interface next hop" cell says that the entry's WAN interface and its sub-interface identifier
are left out today, the entry's WAN interface is read and written as the record's `interface`, a
part of the key. An entry whose sub-interface identifier and advertised scope sit at the defaults
the family's sources give reads; either off its default makes the read raise naming the entry and
the setting. (Reworded 2026-12-17 to name the two fields generically outside the neutrality
table; no change of meaning.)

*Note (2026-12-16), to items P1 and P10 above:* by the maintainer's decision, the rule that no
error holds a secret is withdrawn before the release. The sentences that rest on "Error text"
keeping a secret out of every error are superseded: in P1, "out of every error" in the
"Secrets" rule and the bullet that "Error text" already keeps a secret out of every error; in
P10, "no error holds it" of *`Secret`*. An error may show a value the caller passed or the
device returned, a secret among them; what a test run keeps of its errors, its logs and its read
results is the concern of the test execution. A secret stays out of `repr`. The rest of "Error
text" stands.

*Note (2026-12-16), to item 4 of the maintainer's decisions of 2026-12-14 and to the note of the
same date on items P1 and P10 above:* by the maintainer's decision, the clause of "Error text"
that a device-side error never quotes a whole line the device holds is taken out before the
release. A device-side error names the object by its key and the field; it may quote the line the
device holds or the reply the device gave. In item 4, "(never the held text)" is superseded: the
refusal names the object and the setting and may quote the held text. "The rest of "Error text"
stands" reads without that clause.

*Note (2026-12-17), to the "Device checks" bullet of the record of 2026-12-14 and to the note of
2026-12-15 on it above:* at the merge of the implementation PR (PR #124), the reference drivers
record 257 rows on 32 families over the 14 device checks: 83 answered yes, 27 answered no and 147
open, each open row with the behaviour its driver states until the check is made. Against the totals of
2026-12-15 (229 rows: 74 yes, 28 no, 127 open), one row moved out of "no": check 14 keeps its 26
rows, and one of its answers moved from no to open (3 yes, 9 no, 14 open on 2026-12-15; 3, 8 and
15 at the merge). Per check at the merge:

| Check | Yes | No | Open | Rows |
| --- | --- | --- | --- | --- |
| 1 | 0 | 0 | 1 | 1 |
| 2 | 8 | 0 | 14 | 22 |
| 3 | 6 | 3 | 23 | 32 |
| 4 | 16 | 0 | 12 | 28 |
| 5 | 2 | 1 | 11 | 14 |
| 6 | 6 | 0 | 5 | 11 |
| 7 | 22 | 4 | 15 | 41 |
| 8 | 6 | 3 | 8 | 17 |
| 9 | 0 | 2 | 7 | 9 |
| 10 | 10 | 4 | 21 | 35 |
| 11 | 0 | 0 | 2 | 2 |
| 12 | 0 | 0 | 8 | 8 |
| 13 | 4 | 2 | 5 | 11 |
| 14 | 3 | 8 | 15 | 26 |
| All | 83 | 27 | 147 | 257 |

*Note (2026-12-17), to item P4 above:* by the maintainer's decision of 2026-12-17, taken in the
maintainer's reply to the records review's note on P4 of the implementation PR (PR #124; note N3 of
that review), on a family that refuses `remove_group`, `set_group` refuses to create a group
(`NotSupportedError`, nothing sent); a write onto a group the device already holds stays allowed,
since the found record written back restores it. The refusal lifts per family, with that of
`remove_group`, by a cited page or a device check showing the removal form. The reasons: the
contract's shape does not change, since what is open is what a family's sources show, not what the
member means; and "Undo" (`docs/archetypes/README.md`) asks for the refusal of the write before it
starts ahead of a stated loss. The `GAPS.md` entry of 2026-12-13 had called the group a test could
create and no member remove "a stated gap against 'Undo'"; that gap is closed. A device check of the
same date on 1 router family, whose pages show a removal for each setting of the group but none for
the group, showed that removing each held setting of a group with its own removal form removes the
group, and that one removal form naming the group removes it whole. The check was observed with the
interface administratively down, and the one-line removal over a group of two settings only: the
same removal over a group on a live interface, and the one-line removal over a group holding a
preemption setting or a further virtual address (which the check took apart setting by setting
only), were not observed and stay open within device check 4 on that family; the driver's
`unverified:` lines state both limits. By the device check on 1 router family and, under the rule of
the proposal's *Device checks* (which sends and checks "each form taken from the same operating
system on another release or platform"), on 1 switch family that runs the same operating system
(with an open device check of its own), both now implement `remove_group`. So `remove_group` is
refused on 1 of 8 router families (2 before) and is built on 7 of 8: on 3 by a form of the group's
own (on 1 of them by that device check), on 4 by a generic delete or remove rule. It meets 2 of the
3 trigger families (1 before); the family that still refuses is a trigger family, so the member
stays below the core threshold, a documented per-method unsupported case, and its placement stands.
On the switch families `remove_group` is built on 3 of 7 (2 before) and refused on 4 of 7 (5
before): on 3 whose cited pages show no group-removal form, and on the 1 that refuses the
capability, whose `set_group` is refused already. With the decision, no family can create a group
that no member of the contract removes (before it, 2 router families and 4 switch families could).
The counts of 6 of 8 and 1 of 3 in P4's *Core threshold* and *Affected*, in the placement table and
the list of `GAPS.md` entries ("Release and migration"), in the answer to question 7 and in device
check 4 read as above; `GAPS.md` (the 2026-12-13 refusals entry) and row M99 of
`docs/architecture/managed-router-protocol-design.md` carry them with a dated mark, and the switch
counts are in the P4 part of the 2026-12-13 delta of
`docs/architecture/l3-switch-protocol-design.md`.

*Addendum (2026-12-17), PR #127, to the per-check tally of the note on the "Device checks" bullet
above:* the device check of 2026-12-17 on 1 router family answered 3 open rows of check 4 (yes),
and 1 open row was added to check 4 on 1 switch family (the note to item P4 above), so check 4
reads 19 yes, 0 no, 10 open, 29 rows (16, 0, 12 and 28 at the merge), and all checks 86 yes, 27
no, 145 open, 258 rows.
