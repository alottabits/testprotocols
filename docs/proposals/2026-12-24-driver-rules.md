# Proposal: one set of driver rules

| Field | Value |
| --- | --- |
| Date | 2026-12-24 |
| Use case | `driver-rules` — maintainer-originated: a test can rely on one consistent answer, on every family, to when a write is sent, when it is refused, what a read reports, and which error says so, before 0.14.0 |
| Round | 3 |
| Status | `accepted` |

## Summary

The rules a driver follows grew one case at a time. Some now contradict each other, and a number of
docstrings promise a refusal that a later rule withdrew. Three examples:

- Removing a BGP process is refused while it holds a setting no read reports. The caller cannot see
  the setting, cannot remove it, and is told there is no way out.
- A list that holds two entries of one key cannot be written at all, not even cleared.
- A caller may replace an access list someone else bound to an interface, but may not clear it.

This proposal sets one consistent set of rules, and changes the docstrings that contradict it.

The rules rest on one principle:

> **A write does what was asked on the named object, and is refused only where that cannot be done
> exactly, cannot be read back, or cannot be undone. A read is true, and leaves no object out.**

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | The rule text in `docs/archetypes/README.md` and design questions 11 and 12 | extend |
| P2 | Removals are sent | extend |
| P3 | Whole-list writes, and two held entries of one key | extend |
| P4 | Reads report every object they can report truthfully; a rule names the match conditions it does not state | extend, with one defaulted field |
| P5 | No refusal over another object or another function | extend |
| P6 | Access lists: clearing, sharing, time ranges, one management service | extend |
| P7 | One test decides which error is raised | extend |

**One defaulted field, no other shape change.** P4 adds *unreported_matches* to the rule records. Every
other item changes what a docstring promises. The mechanism is `extend`, the rung that changes an existing
protocol, because the promise is part of the contract.

**Released behaviour.** 0.13.0 stated almost none of this: most of the sentences changed here were
added after it and have never been released. "Release and migration" names what a released function
does differently.

**Relation to own state.** The accepted proposal `docs/proposals/2026-12-18-own-state-per-object.md`
is implemented first. This proposal builds on its "Own state" rule. It reopens one part of it: that a
setting two functions reach keeps one writer (P5).

**What it reopens.** This proposal replaces several recorded decisions. "Decisions reopened" lists each one
with its reason.

## Items

### P1 — rule text: one set of driver-facing rules

- **Item**: P1, rule (`docs/archetypes/README.md`, "Driver-facing rules"; `docs/proposals/README.md`,
  questions 11 and 12, and "How rung 5 is done"). It carries the wording for P2 to P7.
- **Need**: read together, the current rules disagree. "Undo" refuses a removal over an unreported
  setting, while "Read and write reach" says that a read may leave such a setting unreported.
  "Shared-object scope" lets a driver refuse for a write's reach on some families and requires it to
  write on others. No rule says what a refusal may rest on, or which error fits which case, so
  drivers of similar families chose differently.
- **Proposed design**: the following is added or replaced. A rule that replaces a text removes it in
  the same change, and every rule carries its reason.

  1. **Terms.** *Function*, *object*, *record*, *driver* and *family* are defined once. A driver stands
     for the interaction with one device.
  2. **Stated deviations.** What binds without exception stays so: every public docstring, and the three
     statements that are contract for every member. For the other rules, a driver may deviate where
     following one on one family costs clearly more than it returns, or gives the caller a worse result.
     The deviation is stated with its reason in the driver's docstring and listed in the pull request,
     where the review grades it: an unstated deviation fails, a stated one is accepted or refused there.
     A rule that a member's docstring cites by name binds for that member as its docstring does.
     *Why:* deviations exist today and are silent; a stated one can be judged.
  3. **Refusal grounds** (new). For a write that keeps or changes an object: it is refused only where, on the
     named object, it cannot be *exact* (it would lose something the driver can neither read nor carry
     across), cannot *round trip* (the value would not read back), or has no *way back* (the result cannot be
     taken away through the contract). Two more grounds are not about a condition: no documented form exists,
     or the family has no such object. The refusal names the ground and the way out. What happens outside the
     named object is not a ground, except in the two cases item 5 names; nor is the fact that another
     function can do the same. A documented form whose effect is not documented is sent, and the open
     question is listed.

     A *removal* is judged differently, because the caller asked for the object to be gone. It is exact
     when the named object is gone. Its way back is the object's own write, which restores what the record
     states and not the settings no read reports. That loss is stated by the member and is no ground to
     refuse.
  4. **Exact, on a change of kind.** Where the device holds two kinds as separate objects (a DHCP pool
     and a relay, an OSPFv2 and an OSPFv3 process), changing the kind is a removal and a new object:
     it is sent, the old object goes whole, and the driver's docstring states the loss. Where one
     object only changes mode (a switch port), its other settings stay or the write is refused.
     *Why:* a refusal would protect nothing, since the caller loses the same settings in two calls.
  5. **Shared-object scope** (replaced). A setting several objects share is written, never refused for
     its reach. The driver changes the named object alone where the device allows it; otherwise it
     writes the shared place and states who else is affected. Two exceptions stay refused:

     - **A slot that holds one object at a time**, needed by two functions, such as one filter slot for an
       access list and a QoS classifier. Writing one object displaces the other: the other function's read
       loses its object instead of reporting a new value. The write is refused with `NotSupportedError`,
       nothing is sent, and the message names what occupies the slot, so the caller can clear it first.
       *Why:* the driver's own command would destroy an object the caller did not name.
     - **One management service on a shared list** (P6, item 4).

     Questions 11 (*Orthogonal*) and 12 (*One device list*) follow. The sentence of question 11 about the
     shared filter slot stays, limited to displacement. Where two functions share a *value*, the write is
     sent, both reads report the new value, and the driver states the shared place. It is no longer
     refused.
  6. **No side effects** (extended). The driver prepares no ground: it sends its write and the device
     holds or rejects it. A family may need several steps to reach what others reach in one; the
     function then sends those steps. The one stated exception: switching a remote-login line to the
     password it holds stays refused where it holds none, since the device may then admit nobody and
     the contract cannot write such a password.
  7. **Undo** (replaced in part). "`set(get())` restores every found state" is limited to what the record
     states: after a removal, or after a list write that left an entry out, writing the found value back
     brings the object back without the settings no read reported. Removals: P2. For an object that is always
     present, `None` means that the record's fields are at their documented never-configured values. The way
     back restores the named object, not what the device changed elsewhere in reaction to the write.
  8. **Read and write reach**, **Ambiguous object**, **Matched by key**: P3 and P4. **Which error**: P7.
  9. **Bars for changing a contract.** This says when a change may be proposed: a new field or function
     when two reviewed families document it, a new enum value when one does, the removal of an ambiguity
     without a bar, as question 12 (*One meaning*) has it. Where the member is then placed is unchanged:
     "The evidence bar" decides whether it is core, a tier, or a documented per-method unsupported case.
  10. **Question 11, "Granularity"** (new). The object is the unit the device operates on. Several
      read/write pairs may share the values of one object, no value in two pairs, and its removal stays
      with one function. This is a rule for designing a member. Where the contract has one setting in two
      pairs today, P5 says how a driver behaves until the contract is corrected.
  11. **Question 12, "Visibility"** (replaces "Partial reads"). The contract, not each single pair,
      gives visibility of every value the reviewed families hold on an object. A value no read reports
      and two families hold is a field; one that a single family holds goes to a product-specific function
      or is listed as not covered. This is about a missing value. A member with two meanings is split or
      tagged also for one family, as *One meaning* says today.
  12. **"Change at once"** (rung 5). A released function changes without a period only where the old
      and new behaviour cannot exist side by side with one meaning, or the old result was silently
      wrong. The proposal states the result of a consumer check. "The no-period exception" of
      `docs/architecture/precise-types-design.md` is one case of the first ground, for a record field, and
      stays as it is.
- **Mechanism**: `extend`
  No lower rung fits: a driver cannot follow a rule its contract contradicts.
- **Placement**: promote; the rules bind every driver of a public capability.
- **Affected**: the two README files; the tests that pin rule text. No symbol.
- **Neutrality evidence**: the rules were checked against 20 reference drivers: 8 managed routers
  (IOS XE, Comware, VRP, Junos, SR OS, OneOS6, FortiOS, RouterOS), 5 SD-WAN appliances (Meraki MX,
  FortiGate, Prisma SD-WAN, Catalyst SD-WAN, VeloCloud), 4 switches (Catalyst 9300 and 9200L, EX4400,
  EX2300) and 3 CPE gateways (RouterOS, prplOS, OpenWrt). For round 2 the other 12 were read on P2 to P6:
  10 switches (Arista 720D and 720XP, Meraki MS225 and MS355, CX 6300, FortiSwitch 400, UniFi Pro 48 and
  Pro Max, Omada SG3452P, Instant On 1960) and 2 CPE gateways (RDK-B, FRITZ!OS). Similar families answer the
  same case differently under today's text: an entry with an unreported match is left out by one and makes
  the whole read raise on another; a removal over an unreported setting is refused by 15 of the 20 for a
  static route and by 5 for a VLAN; one state the read cannot state raises two different errors (P7).

### P2 — capability protocols with a removal: a removal is sent

- **Item**: P2, capability protocols `StaticRoutes`, `Bgp`, `Ospf`, `RoutedInterfaces`,
  `GatewayRedundancy`, `InterfaceDhcp`, `FirewallZones`, `TrafficShaping`, `SiteToSiteVpn`,
  `SwitchVlans`, `ApplianceVlans`, `ReachabilityProbe`.
- **Need**: their docstrings refuse a removal while the object holds a setting no read reports, or
  state the read cannot state, and add that "there is no way out through the contract". The caller asked
  for the object to be gone. The refusal leaves a test with an object it can neither remove nor repair.
  That dead end was known when the refusal was decided, and it was accepted because "no write takes away
  what its read does not show". What was not weighed is that the refusal protects nothing the caller could
  keep: the read does not show the setting, the message is the first the caller hears of it, and the only
  remaining step is to delete the object by hand, setting included. The number of drivers that refuse shows
  that they follow the rule; it is a measure of the reach of the change, not of a defect.
- **Proposed design**: the refusal is dropped from each docstring and replaced by one sentence:

  > The removal takes the object whole, settings no read reports included. It is refused only where the
  > family cannot remove the object, or where the result would not read back.

  - Every object that answers to the key is removed.
  - Something elsewhere that only names the object does not block its removal. This replaces "an object
    referenced elsewhere is not removed" (`docs/archetypes/README.md`). `delete_vlan` no longer
    refuses while a port, a routed interface or an access-list binding names the VLAN,
    `remove_interface` no longer refuses while an OSPF area or a DHCP server names the interface, and
    `remove_probe` no longer refuses while a static route follows the probe. What the device then does is its
    reaction; a rejection is reported as one.
  - Removing the last LAN VLAN is sent. `ApplianceVlans.delete_vlan` says today that a plane that
    cannot remove it raises unsupported-capability; no reviewed document states such a limit, so the
    device decides, and its rejection is reported as one.
  - `remove_forwarding` keeps its refusal on a family that holds a pair as one object for both
    directions, since the removal would take a reported object the caller did not name.
  - Clearing an interface address removes the address with its own settings, where a document shows the
    form. Where a redundancy group is nested in it, the clear is refused, naming
    `GatewayRedundancy.remove_group`.
  - An object the family always holds cannot be taken away. There the removal is refused, or, where the
    record defines `None` for it, `None` sets the never-configured values (P1, item 7).
- **Mechanism**: `extend`
  The refusal is written in the contract, so a driver cannot drop it alone.
- **Placement**: promote.
- **Affected**: the removal and `None` paragraphs of the twelve protocols; the BGP, OSPF, static-route
  and router design documents that repeat them. Drivers: a removal that was refused is sent.
- **Neutrality evidence**: a family whose documents show no removal form keeps its refusal on that
  ground: a redundancy group on OneOS6, Arista 720XP, CX 6300 and FortiSwitch 400; an interface on CX 6300
  and FortiSwitch 400; the OSPF process on FortiSwitch 400; an interface address on 4 switches. Of the first
  20, drivers that refuse today where the rule sends:
  `remove_static_route` on 15 of the 20, `set_bgp_config` and `set_interface_dhcp` on 13,
  `set_shaping_rules` on 12, `remove_group` on 11, `set_ospf_config` on 10, `remove_interface` on 9,
  `remove_forwarding` and `delete_zone` on 6, `delete_vlan` and `remove_probe` on 5. Of the other 12:
  `delete_vlan` on 5, `remove_static_route` and `set_interface_dhcp` on 4, `set_bgp_config` and
  `set_ospf_config` on 3, `remove_interface` on 2, `remove_group` on 1. UniFi Pro 48 and Pro Max, Instant On
  1960, Meraki MS225, RDK-B and FRITZ!OS are unaffected: each removal they have is refused whole, already
  sent, or refused on a ground the rule keeps.

### P3 — list writes: a whole-list write, and two held entries of one key

- **Item**: P3, capability protocols `NatRules`, `InterfaceDhcp`, `ApplianceVlans`, `SiteToSiteVpn`,
  `TrafficShaping`, `SwitchQos`, `SdwanPolicyManager`, `ContentFiltering`; and, for the second sentence
  below, `L3Firewall`, `L7Firewall`, `NtpConfig` and `SyslogConfig`.
- **Need**: two sentences recur.
  - "Every write of the list is refused" while the device holds two entries of one key. The read shows
    the caller the problem, and no write can repair it.
  - "An unreported entry is left alone, and a write that would have to remove it is refused." Once P4
    applies, hardly any entry is unreported. The sentence then gives one answer to three cases that need
    their own.
- **Proposed design**: the first sentence becomes:

  > Where the device holds two entries of one key, the read reports both. A write whose list leaves
  > that key out is sent and removes both, the empty list included. A write whose list keeps the key is
  > refused per value (`NotSupportedError`), naming the entries, and nothing is sent, since the driver cannot
  > tell which of the two to keep; writing the list without that key first is the way out.

  It follows that writing back exactly what was read stays refused while a duplicate is held. The second
  sentence is replaced by three:

  - **An entry the read raises over** (P4, item 4). A non-empty list raises the same no-acknowledgement
    error, and nothing is sent, since the driver cannot tell whether the caller meant to keep it. The empty
    list is sent and removes it.
  - **An entry that belongs to another function of the same device list** (P4, item 5) is not part of this
    list. It is left as held.
  - **An entry the docstring leaves out by design**, because it is not the caller's configuration (an NTP
    server learnt from DHCP) or because the record cannot name where it applies (a server of another
    routing instance). It is left as held, and the driver's docstring says so.

  A reported entry that holds an unreported part (a syslog server that also carries a message class with no
  `SyslogRole`) goes whole when the list leaves it out. For the server lists of `NtpConfig` and
  `SyslogConfig`, two entries of one key keep making the read raise, and the empty list is sent.
- **Mechanism**: `extend`
- **Placement**: promote.
- **Affected**: the list paragraphs of the twelve protocols. Drivers: a clear or a repair is sent.
- **Neutrality evidence**: a list the device keys by something other than the contract's key (an identifier
  it assigns, a name, an address) can hold two entries of one contract key. All 5 SD-WAN appliance families,
  VRP among the routers and the Catalyst switches show the case in a list of this item. Of the other 12
  families, 7 switches can hold two QoS rules of one selection, and 4 families (Meraki MS355, CX 6300,
  FortiSwitch 400, RDK-B) two DHCP reservations of one MAC. An entry left out makes a write refuse for NTP on
  4 and for syslog on 7. The two UniFi families, Instant On 1960 and FRITZ!OS are unaffected. A family that
  keys the entry as the contract does cannot hold two, and nothing changes there.

### P4 — reads: every object that can be reported truthfully is reported

- **Item**: P4, capability protocols `StaticRoutes`, `TrafficShaping`, `ContentFiltering`,
  `SdwanPolicyManager`, `L3Firewall`, `L7Firewall`, `NatRules`, `SyslogConfig`, `SwitchQos`, `PacketFilter`;
  models `StaticRoute` and the rule records (below); operation
  `testoperations.segmentation.find_matching_deny`.
- **Need**: a read today leaves an object out, or raises for the whole list, over a setting the record
  has no field for. The first hides device state. The second makes one unusual rule block the reading, and
  so the writing, of all the others.
- **Proposed design**: one rule for every read.

  1. **An unreported setting is no obstacle.** The object is reported with the fields the record has.
     The driver's docstring states which settings it knows it does not report. A write that keeps the
     object keeps those settings.
  2. **A match condition with no field is named on the rule.** A firewall rule that also matches on an
     application or a DSCP value, or only applies in a time range, is reported, and its new field says so:

     ```python
     unreported_matches: tuple[str, ...] = ()
     ```

     It holds the device's own words for the conditions the record has no field for. The empty tuple means
     that the reported fields are the whole match. The field is keyword-only and last, on `L3Rule`,
     `L7Rule`, `FirewallRule`, `NatRule`, `SwitchAclRule`, `QosRule`, `ShapingRule`, `UplinkSelectionRule`,
     `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule` and `OutboundNatRule`.

     *Why a field:* without it, a rule that blocks one application reads as a rule that blocks everything
     between two networks, and a test cannot see the difference.

     *On a write*, a rule equal to a held one keeps that rule and its conditions. A rule that names a
     condition no held rule carries is refused per value, since the record cannot say what the condition
     is. A rule given without the held rule's conditions is another rule: it is written as asked, without
     them.

     *Operation.* `testoperations.segmentation.find_matching_deny` skips a rule whose *unreported_matches* is
     not empty: it blocks part of the traffic only, so it does not confirm the block. Its docstring
     says so, and a test covers it.
  3. **A setting that is not a match condition** and has no field is named in the driver's docstring only,
     as item 1 says.
  4. **A read raises in two cases only**: a reported field would itself be false (a negated match, several
     values where the field holds one, `probe=None` on a route that follows a health check the record
     cannot name), or two objects differ only in something unreported.
  5. **Who created an object plays no part.** A mark the driver writes decides only which of two functions
     a rule of one device list belongs to, where its content does not show it. The driver's docstring names
     the one function that reports the unmarked rules, so every rule is visible in exactly one place.
     Public docstrings that define a mark today keep it.
  6. **A read-only operational list** leaves out a row it cannot attribute and says so.

  Applied to the docstrings: `list_static_routes` keeps its raise for a second ranking and a bound
  health check and drops the blanket raise over any other setting; a burst size no longer makes a rate
  limit unreadable; `get_url_patterns` raises, naming the entry, where it refused the whole read.
  `get_blocked_categories` states that it reads only the categories `ContentCategory` has a word for,
  and raises where only part of one word's categories is blocked. `get_syslog_servers` keeps leaving out a
  destination that no role selects a message for: an empty role list means every message, so reporting it
  would be false. Making it visible is the follow-up the own-state proposal records.
- **Mechanism**: `extend`
  The item changes what released reads promise, so it sits on that rung as a whole; its one new field is a
  defaulted one (rung 3). The field names a condition and does not state its value. Which conditions deserve a field of their own is
  the subject of the visibility review that precedes 0.14.0; each one added there leaves the tuple.
- **Placement**: promote.
- **Affected**: the read paragraphs named above. **Released reads whose result changes**: rule, route and
  NAT lists now hold entries they left out. Consumers that count such a list are affected ("Release and
  migration").
- **Neutrality evidence**: every one of the 5 SD-WAN appliance families holds a match condition the
  records do not state (VeloCloud and Prisma SD-WAN: application, DSCP; Meraki MX: VLAN; FortiGate:
  internet service, user, referrer host; Catalyst SD-WAN: further match keys), as do FortiOS and
  RouterOS among the routers. Reads that depart from the rule today: `list_static_routes` on 15 of the
  first 20 drivers, `get_shaping_rules` on 10. Of the other 12, `list_static_routes` raises on all 4 that read
  routes, `get_syslog_servers` leaves out a destination on 4, and `SwitchQos.get_rules` leaves out rules on 4
  (FortiSwitch 400, Omada SG3452P, Arista 720D and 720XP). Reading only the driver's own marks: RouterOS,
  FortiGate, Prisma SD-WAN and VeloCloud.

### P5 — writes: no refusal over another object or another function

- **Item**: P5, capability protocols `StaticRoutes`, `Bgp`, `Ospf`, `SiteToSiteVpn`, `RoutedInterfaces`,
  `PortLink`, `SwitchPorts`, `OperatorLogin`, `AaaClient`, `FirewallZones`, `NatRules`.
- **Need**: these docstrings keep "one writer per setting" by refusing. One writer per setting is the right
  design, and P1, item 10, says so. But a refusal in the driver does not give the setting one writer: both
  functions still exist and both read it. Where two functions reach one
  device setting, each refuses while the other's read would change. Two of them refuse over each other, so
  the caller must know a three-step order to change either.
- **Proposed design**: both functions are sent, both reads agree afterwards, and each driver states the
  shared place. Dropped are the refusals of:
  - a router ID shared by BGP and OSPF, in both protocols;
  - an overlay advertisement flag that shares its list with `BgpConfig.advertised_networks`;
  - the login order and the server order over each other;
  - an accounting port on a server while login accounting is one switch for all servers;
  - a port's administrative state that `PortLink`, `SwitchPorts` and `RoutedInterfaces` reach, and an
    overlay tunnel's, reached by `RoutedInterfaces` and `SiteToSiteVpn`;
  - outbound translation, written through the zone defaults or through the NAT rules;
  - a route field the device keeps per route: writing it on one next hop changes its siblings, and the
    read shows that.

  **Kept**, because the ground is the named object itself: a flag that would not read back because another
  entry decides it; a rate limit where one packet mark must serve two limits; a router ID on a family that
  holds it inside a process that does not exist.
- **Mechanism**: `extend`
  Giving each such setting one function would be the better design where most
  families hold it once. That is a contract change of its own. The `feat:` PR records it as a `GAPS.md` entry
  that lists every setting above with the functions that reach it. *Trigger to act:* the contract review
  before the 0.14.0 release, which must decide each row, since a pair can only be merged without a period
  while it is unreleased.
- **Placement**: promote.
- **Affected**: the paragraphs named; design documents of the router and of site-to-site VPN that record
  "one writer".
- **Neutrality evidence**: one device-wide router ID that both protocols read: Junos and EX4400. An overlay
  flag refused because its list is, or may be, the one BGP advertises from: IOS XE, Comware, OneOS6.
  Login and server order refused over each other: 6 of the 8 managed routers (Junos, SR OS, VRP, OneOS6,
  FortiOS, RouterOS). Route-level description and state shared by next hops: Junos and EX4400. Of the other 12
  families one refuses over another function: Arista 720XP, a routed port's state, naming
  `SwitchPorts.set_port`. On a family that holds these settings apart nothing changes.

### P6 — capability protocol `AccessLists`: clearing, sharing, time ranges, one service

- **Item**: P6, capability protocol `AccessLists`.
- **Need**: `set_acl` replaces a list someone else bound, but refuses to clear it. It refuses to write a
  list another binding shares. It refuses any write, and `get_acl` any read, over an entry tied to a time
  range.
- **Proposed design**:
  1. **Clearing.** `set_acl` with an empty list unbinds whatever list the binding holds. A list without the
     driver's mark stays on the device, and `set_bound_list` with the name read before is the way back. It
     is refused only where the driver cannot unbind the list or the result would not read back empty.
  2. **A shared list.** The driver gives the binding a list of its own, under a free name. Where the family
     cannot, it writes the shared list and states who else uses it. On such a family the list belongs to
     the network or the device and no binding can have another one, so a refusal would leave the filter
     unwritable. This does not reach a list that a `ManagementBinding` also uses: item 4 applies there, for
     the same reason, that the test's own connection could be cut off. The way out for that caller is to write
     the list through the `ManagementBinding`, with every rule the list needs.
  3. **A time range** is a condition the record has no field for. The rule is returned with the time range
     named in *unreported_matches* (P4, item 2), and a write that keeps the rule keeps its time range.
  4. **One management service on a shared list stays refused**, as a stated exception to "Shared-object
     scope". Every list ends by denying everything else, so a list meant for one service would cut off
     the others, possibly the test's own connection. The refusal names `ManagementBinding()` with rules
     that select the service by protocol and port.
  5. **`set_bound_list(…, None)`** unbinds a slot also where it holds several lists or a line the read
     cannot state: the caller asked for the slot to be empty, and that needs nothing the read could not
     state. Binding a name to such a slot stays refused, and so does the read.
  6. **An open binding** is reported as its rules followed by an allow rule for each part left open.
     Today's text says "an allow-any rule", one rule for everything. Where only one address family or
     one management service is open, the rule names that part alone (`0.0.0.0/0`, `::/0`, or the
     service's protocol and port), and it is allow-any where everything is open. A single allow-any
     rule would be false for the closed part, and writing it back would open that part.
- **Mechanism**: `extend`
- **Placement**: promote.
- **Affected**: `set_acl`, `get_acl`, `set_bound_list` and `get_bound_list`; the L2 switch design document's
  count of the time-range case.
- **Neutrality evidence**: named lists that can be unbound and kept: IOS XE, Comware, VRP, Junos, SR OS,
  OneOS6. Rules in one shared chain, where the driver removes its own marked rules only: RouterOS,
  FortiOS. No binding can have a list of its own: Meraki MS225 and MS355, one list per network. The 12
  families read for round 2 implement the deprecated `SwitchAcl` or neither, so nothing changes there today;
  of those that will adopt `AccessLists`, Arista and CX 6300 hold named lists, and FortiSwitch 400 and Omada
  entries that name their ports. One list for all management services: Junos, SR OS, RouterOS, FortiOS; one
  place for some of them: IOS XE, VRP.

### P7 — error classes: one test decides which error is raised

- **Item**: P7, rule ("Which error") and the docstrings that name another class.
- **Need**: the error class should tell a caller what to do next: correct the call, choose another value, or
  look at the device. Today a driver that cannot read what the device holds often raises
  `NotSupportedError`, which says that the family cannot do it.
- **Proposed design**: six questions in this order.

  | The case | The error |
  | --- | --- |
  | The call is wrong on every family | `ValueError` |
  | This family cannot do this value | `NotSupportedError`, naming the value and the way out |
  | The call names an object the device does not hold | `KeyError` |
  | The device holds something the record cannot state | the no-acknowledgement error, naming the object |
  | This family cannot do this read at all | `NotSupportedError`, the function refused whole, nothing sent |
  | The device rejects what was sent | a rejection error |

  The order says which error fits a case that two rows describe. It replaces the paragraph "Recommended order"
  only where that paragraph ranks a caller error before a refusal; in which order a driver makes its checks
  stays outside the contract.

  Two cases that were left open:
  - **A write that would keep or change an object its read raises over** raises the same
    no-acknowledgement error. The README no longer leaves this to each docstring.
  - **A held entry that cannot be read and may be the one named.** Where any readable part of its key
    differs from the request, it is another object, and the write goes ahead. Where nothing readable
    differs, the call raises the no-acknowledgement error, naming the entry, and nothing is sent. It never
    raises `KeyError`, because the driver cannot know that the object is absent.
- **Mechanism**: `extend`
- **Placement**: promote.
- **Affected**: `StaticRoutes.remove_static_route`, `ContentFiltering.get_url_patterns`, and
  `SiteToSiteVpn.set_vpn_exclusions` over an exclusion whose exit cannot be stated. A test that expects
  `NotSupportedError` there expects the no-acknowledgement error instead.
- **Neutrality evidence**: the case does not depend on a product: 11 of the 20 drivers read show the case for
  static routes, and they do not treat it alike.

## Out of scope

- **New fields.** Which values the records should state is decided by the visibility review before 0.14.0.
- **Several OSPF or BGP processes**, by routing instance and version: a proposal of its own before 0.14.0
  (`GAPS.md`, 2026-06-14).
- **A repeated key in one request as a caller error.** P1 states the rule; bringing each list docstring
  under it needs the key stated per list, and belongs to the same review. That review also records the lists
  whose contract key a device does not keep unique (question 12, *Identity*).
- **Content and application categories** built on the device's own names: after 0.14.0.
- **How a driver carries out a write.** The contract states the outcome only.

## Release and migration

- **All in 0.14.0**, after the own-state change.
- **Unreleased text edited in place**, no migration: `AccessLists`, `NatRules`, `PortLink`, `AaaClient`,
  `OperatorLogin` and `ReachabilityProbe` are new in 0.14.0. The refusals of P2, P3 and P5 in released
  protocols were added after 0.13.0.
- **Released reads whose result changes**, at once: the lists of P4 now report entries they left out. The
  old list and the new one cannot both be returned under one name ("Change at once", first ground); the
  released docstrings did state that entries were left out. *Consumer action*: a test that counts entries, or
  treats an empty list as "nothing configured", reads the list again.
- **Released writes whose effect changes**, at once: a whole-list write also replaces entries another hand
  created, now that the read reports them. *Consumer action*: read the list first, and write back the
  entries to keep. Settings no read reports are lost on an entry that was removed and written again.
- **Consumer check.** The known consumers were searched. The consumer on the released version calls the
  functions of P2 to P5, and handles no refusal this proposal withdraws outside its driver tests. A consumer
  that develops against `main` has drivers and driver tests that implement the refusals; it adopts the
  rules with the release.
- **New field.** *unreported_matches* is keyword-only with a default, so a record built today is unchanged. A
  driver that does not fill it says nothing false only once it follows P4; the reference drivers all do
  before the `feat:` PR merges.
- **Driver authors.** No signature breaks. The changelog files the changed promises under *Breaking for driver
  authors* with a migration line per capability ("a removal that was refused is sent"), and the changed
  results of released functions under *Changed*.
- **Reference drivers.** Every reference driver follows the rules before the `feat:` PR merges, for each
  docstring this proposal changes. Departures that touch no public promise may follow later.

## Decisions reopened

Each row is a recorded decision this proposal replaces. The `feat:` PR updates or closes the `GAPS.md` entries
named.

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| A removal is refused over settings no read reports | `docs/proposals/2026-12-11-reversible-writes.md`, P1; README "No side effects", last paragraph | P2 | The refusal protects nothing the caller could keep, and leaves no way out |
| The same for `DhcpMode.DISABLED` and the empty shaping list | the same document, decisions of 2026-12-14, item 4 | P2 | The same |
| `remove_static_route` over an entry the read cannot state | the same, item 5, and the decision of 2026-12-15; README "there is no way out through the contract" | P2, P7 | A removal by key needs nothing the read could not state |
| The five kept removals, `remove_probe` among them, brought under the refusal later | the same, item 8; `GAPS.md`, 2026-12-14 (candidates) | P2 | There is no refusal left to bring them under; the entry's second bullet closes |
| An object referenced elsewhere is not removed | README, "A device can hold such text all the same" | P2 | The reference is another object; the device answers for it |
| A burst size other than the default makes the read raise | decisions of 2026-12-14, item 9; `GAPS.md`, 2026-12-14 | P4 | The reported rate is true without it; the later burst field stays a candidate |
| A static route with any unreported setting makes the read raise | decision of 2026-12-15; `GAPS.md`, 2026-12-15 (`StaticRoute`) | P4 | One such route hides all others; the entry's list of settings stays as input for new fields |
| A meaning-changing parameter: the object is left out | README, "Read and write reach"; question 12, *Partial reads* | P4 | The rule is reported and names the condition, so the caller sees both |
| `set_bound_list` refuses a slot that holds several lists | decisions of 2026-12-14, item 3; `GAPS.md`, 2026-12-14 | P6 | Only for `None`: emptying the slot picks nothing. The list-valued pair stays a candidate |
| `set_acl` refuses a list another binding shares, and an entry with a time range | `AccessLists.set_acl` (unreleased) | P6 | The filter would be unwritable where the family has one list; the time range is named on the rule |
| One device setting has one writer, kept by a refusal | `docs/proposals/2026-12-05-unambiguous-members.md`, P1; its addendum of 2026-12-07, P12; the router design, "2026-12-06 — one writer covers both pairs"; questions 11 (*Orthogonal*, except its shared-slot sentence, which stays: P1, item 5) and 12 (*One device list*) | P1, P5 | Two functions that refuse over each other do not make one writer. For a declared capacity and an enforced limit (P1 and P12 there) the design stays as decided: each family implements the pair its setting is |
| A port's and an overlay tunnel's state keep one writer by a refusal | `docs/proposals/2026-12-18-own-state-per-object.md`, P3, P4 and P16 | P5 | The same. Both reads already report the one setting |
| A setting shared beyond the managed object is read and never written | `docs/proposals/2026-12-11-reversible-writes.md`, Ruling 10; the BGP and L3 switch designs, rule (d) of 2026-12-12 | P1, item 5 | A setting several objects share is written, whatever its reach; the driver states it (row added 2026-12-25) |
| A setting outside the record can refuse `set(None)` | the BGP and L3 switch designs, rule (c) of 2026-12-12 | P1, item 7 | `None` is judged on the record's fields alone (row added 2026-12-25) |
| A write is refused where its position relative to the entries of another member in the same device list is not determined by the request | `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P10 (*One device list on the business-policy family*) and condition C3 of its review; the same words in P4 for exclusions and steering rules | P3, Design delta | Kept where nothing fixes the position. Where the meaning of the two lists fixes it, it counts as determined and the write is sent: a block goes ahead of an allow, and an order that cannot give this is refused (row added 2026-12-26) |
| The driver-facing rules are followed by every driver | README, "Driver-facing rules" | P1 | Docstrings and the three contract statements still bind; a stated deviation from another rule is graded in review |

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor neutrality.** Each item names the families that show the case. A family that does not is not
   affected.
3. **Placement ladder.** Rung 5, because the promise in the docstring changes; rung 3 for the field of P4. No
   new function or capability.
4. **Correct home.** `testprotocols`; `testoperations.segmentation.find_matching_deny` learns the new field.
5. **Overlap with capability protocols.** P5 names the settings two functions share and keeps both
   functions.
6. **Overlap with operations.** `find_matching_deny` confirms a block from a rule read.
   It skips a rule with an unreported condition (P4, item 2).
7. **One consumer, and why now.** Maintainer-originated. The sentences are cheapest to correct before
   0.14.0 releases them.
8. **Every write verifiable.** Each write that is now sent has its paired read. "Round trip" stays a ground
   for refusal.
9. **Precise types.** One field, `tuple[str, ...]`: the device's own words are an open vocabulary.
10. **Proportionality.** The change removes conditions from docstrings and drivers. It adds one field and one
    rule, and replaces parts of seven.
11. **Method grain.** "Granularity" is added; no function changes its concern. *Orthogonal* is amended, except
    its shared-slot sentence (P1, item 5), and the overlaps that remain are listed with a trigger (P5).
12. **Unambiguous members.** A read raises only where a value would be false, and an error class has one
    meaning.

## Settled with the maintainer (2026-12-24)

1. **Driver work before the release**: all of it that follows from a docstring this proposal changes.
   Departures that touch no public promise may follow after 0.14.0.
2. **A caller's own duplicate key** stays out of scope here. It belongs to the contract review before
   0.14.0, which first states the key of each list.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P2) | The refusal grounds have their own paragraph for a removal. "Undo" is limited to what the record states. "An object referenced elsewhere is not removed" is replaced by name. | P1, items 3 and 7; P2 |
| C2 (P2) | The decisions and the `GAPS.md` entry are cited, with what the `feat:` PR does to them. The argument is specific to the removal, and the count is no longer used as evidence of a defect. | P2 *Need*; "Decisions reopened" |
| C3 (P2, P3, P5, P6) | The other 12 reference families were read. Counts and unaffected families are stated per item, and what they showed changed the text of P2, P3, P4 and P5. | Neutrality evidence of P1 to P6 |
| C4 (P3) | `NotSupportedError`, nothing sent. The dropped sentence is replaced by three, one per kind of entry. | P3 |
| C5 (P4, P6) | A per-entry indication: the defaulted field *unreported_matches*. | P4, item 2; P6, item 3 |
| C6 (P4) | Corrected: `find_matching_deny` skips a rule with an unreported condition. | P4, item 2; question 6 |
| C7 (P4) | Both decisions are cited, with their `GAPS.md` entries. | "Decisions reopened" |
| C8 (P6) | Item 2 stays, and questions 11 and 12 are named as reopened, with the family that shows the case. Item 5 cites its decision and is limited to `None`. | P1, item 5; P6; "Decisions reopened" |
| C9 (P1) | Item 2 is narrowed and named as reopened. Item 9 no longer touches "The evidence bar", and item 11 no longer touches *One meaning*: both say so. Questions 11 and 12 are amended in item 5. Item 10 and P5 agree. Item 12 is related to "The no-period exception". | P1 |
| C10 (P5) | Each one-writer decision is named as reopened, "reopens none of it" is corrected, and the follow-up is a `GAPS.md` entry with a trigger. | Summary; P5; "Decisions reopened" |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Filed under *Breaking for driver authors*, with a migration line. | Release and migration |
| N2 | The table ranks errors, not the driver's checks. The class of a member refused whole is named. | P7 |
| N3 | The key review records it. | Out of scope |
| N4 | The first ground is used. | Release and migration |
| N5 | Replaced by cases that similar families answer differently. | P1 Neutrality evidence |

## Round 3 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | The refusal stays where one function's object displaces another's in a slot that holds one, as a second stated exception. Question 11's sentence stays, limited to that case, and item 3 names both exceptions. | P1, items 3 and 5 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | A rule that a docstring cites by name binds as the docstring does. | P1, item 2 |
| N2 | The docstring of `find_matching_deny` names the field and the skip, with a test beside the existing ones. | P4, item 2 |
| N3 | Item 2 does not reach a list a `ManagementBinding` also uses. | P6, item 2 |

## Outcome

Decided by the maintainer on 2026-12-24, after the round-3 review, which accepted every item with
no condition. Every item is accepted; each row names what binds the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*); the third review's note N1, folded in this revision |
| P2 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*) |
| P3 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*) |
| P4 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*) |
| P5 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*) |
| P6 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*); the third review's note N2, folded in this revision |
| P7 | accepted | 2026-12-24 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*) |

## Review response (testprotocols review team, 2026-12-24)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | decline | yes | Items 2, 9 and 11 reopen recorded decisions the document does not name; item 10 contradicts P5 and item 3 contradicts P2 |
| P2 | accept with conditions | yes | Sound, but the refusal grounds and "Undo" must say what a removal loses; dated decisions it supersedes are not cited |
| P3 | accept with conditions | yes | The error class for the refused write is not named; the dropped sentence still covers entries |
| P4 | accept with conditions | yes | A rule reported without its match condition reads as a different rule; `find_matching_deny` is affected |
| P5 | decline | yes | Silently reopens the accepted own-state one-writer decisions, while the document says it reopens none of them |
| P6 | accept with conditions | yes | Writing a shared list disturbs another binding (Q11); item 5 reopens a dated decision without naming it |
| P7 | accept | yes | One stated class per case; remaining points are notes |

### 0. Neutrality
Met. Product names appear only under Neutrality evidence (P1 to P7). The use-case id is `driver-rules`. No organisation, site, host, address, person or ticket identifiers appear. The PR adds one file under `docs/proposals/`, which matches `proposal:`.

### 1. Recorded decisions
The document names four reopened decisions (reviewer question 1): reversible-writes P1, "one writer per setting" in the router design, the static-route blanket raise, and question 12 "Partial reads". It reopens more than those four:

- **P1, item 2 ("Strong guidance")** makes the driver-facing rules something a driver may depart from at its own judgement. `docs/archetypes/README.md`, "Driver-facing rules", records them as rules "every driver of a capability follows", says "three statements are contract for every member", and has them graded by the `conformance` check. The only passage marked "not contract" is "Recommended order". This change is not named. It also works against the item's own use case ("one consistent answer, on every family") and against question 12 ("Nothing is left for a driver to interpret").
- **P1, item 9 ("Bars for changing a contract")**: "a new field or function: two reviewed families document it". This lowers "The evidence bar" (`docs/archetypes/README.md`: every trigger family and a majority of the ratified list for a core member) and question 7. The accepted own-state proposal kept that bar explicitly ("A new member for a state that no record reads meets the existing bar"). Not named.
- **P1, item 11 ("Visibility")** sends a value only one family holds to "a product-specific function or … not covered". Question 12, *One meaning*, requires a member or tag "also when only one reviewed family shows the concept today". Only the *Partial reads* half of question 12 is named as replaced.
- **P1, item 5** replaces "Shared-object scope" so that the driver writes the shared place. It leaves question 11 *Orthogonal* in place ("refuses … it never disturbs the other concern") and question 12 *One device list* ("a write that would change what another member's read reports is refused", whose own example is outbound translation). The record would then contradict itself.
- **P5** drops the refusals for a port's administrative state where `RoutedInterfaces` reaches it and for the overlay tunnel's state. The accepted `docs/proposals/2026-12-18-own-state-per-object.md` set exactly these: P16 has `set_port_enabled` refuse "so the setting keeps one writer", and P3/P4 give the overlay tunnel's state one writer, `SiteToSiteVpn` (that proposal's question 5). This proposal says it "reopens none of" own-state. P5 also reopens "one device setting has one writer" from `docs/proposals/2026-12-05-unambiguous-members.md` P1 and addendum P12, and the managed-router design's "2026-12-06 — one writer covers both pairs". Only "the router design" is named.
- **P2** reopens the maintainer's decisions of 2026-12-14, items 4 and 8, which applied the removal refusal to `DhcpMode.DISABLED` and the empty shaping list and kept the five removals, `remove_probe` among them. It also reopens the `GAPS.md` 2026-12-14 candidates entry, whose stated reason is "no write takes away what its read does not show". The document names only the general rule (reversible-writes P1). Separately, it reverses "an object referenced elsewhere is not removed" (`docs/archetypes/README.md`, under "A device can hold such text all the same") without naming it.
- **P4** reopens 2026-12-14 item 9 (a rate limit with a non-default burst size makes the read raise, for 0.14.0) without citing it.
- **P6, item 5** reopens 2026-12-14 item 3 (`set_bound_list` refuses a slot holding several lists) without citing it.

On the new evidence: the record took on the dead end knowingly. The README says that "there is no way out through the contract, and it is put right on the device by other means". Counts of drivers that refuse today (for example `remove_static_route` on 15 of 20) show drivers following the current rule. They do not show a defect in it. The arguments that carry the reopenings are the Need sections' examples. Each reopening needs its own argument, cited against the decision it supersedes.

P1 and P5 are `decline` because they reopen decisions silently. In P2, P4 and P6 the reopened case is argued in the Need even though the decision is not cited, so citing it is a condition.

### 2. Vendor and tool neutrality
Each domain records its reviewed-family list in its design document (managed router, SD-WAN appliance, L2/L3 switch, CPE gateway), and the proposal reads against the reference families of those four archetypes. The reference corpus (commit 42bf80c) holds 32 reference families. The proposal read 20: all 8 router and all 5 appliance families, but 4 of the 14 switch families and 3 of the 5 CPE gateway families. P2 (`SwitchVlans`, `InterfaceDhcp`, `RoutedInterfaces`), P3 (`SwitchQos`, `InterfaceDhcp`), P5 (`PortLink`) and P6 (`AccessLists` on switches) all touch capabilities those unread families implement. "Release and migration" binds every reference driver to the rules before the `feat:` PR, so the answers of the 12 unread families could change counts and refusals. That is a condition (C3).

One claim was checked against published documentation. Junos configures one router identifier under `[edit routing-options]`, and "the router identifier is used by BGP and OSPF" (Junos CLI reference, `router-id` statement). P5's premise holds for that family.

### 3. Placement ladder walked
No lower rung fits: the docstring promise is the contract, so a driver cannot drop a refusal its member states. `extend` for rule and docstring changes follows the accepted own-state P1 precedent. No member, field or capability is added. Met. The changelog placement is in N1.

### 4. Correct home
`testprotocols` docstrings and the two README files. Met.

### 5. Overlap with capability protocols
P5 deliberately leaves two writers for one setting (the router ID in `Bgp` and `Ospf`, port administrative state in `PortLink` and `RoutedInterfaces`, outbound translation in `FirewallZones` and `NatRules`). Those are the overlaps the record closed. See question 1 and question 11.

### 6. Overlap with operations
Not met for P4. The document says "Overlap with operations: None", but `testoperations.segmentation.find_matching_deny` takes a read of `L3Rule`s "to confirm an applied blocking rule is present". Once P4 reports a deny rule that carries an unreported application or DSCP condition as a plain deny, the operation confirms a block that covers only part of the traffic (C6).

### 7. One consumer, and why now
Maintainer-originated, before 0.14.0 releases the sentences. No member is added, so the substitute is neutrality evidence across the reviewed lists plus the reference corpus. **Corpus impact:** every item changes existing members that the four corpus archetypes reach. The document requires every reference driver to follow the changed docstrings before the `feat:` PR merges, which is the right condition, but its evidence covers 20 of 32 families (C3).

### 8. Every write verifiable
Members judged: the removals of P2 (`remove_static_route`, `set_bgp_config(None)`, `set_ospf_config(None)`, `set_interface_dhcp(…, DISABLED)`, `set_shaping_rules([])`, `remove_group`, `remove_interface`, `remove_forwarding`, `delete_zone`, `delete_vlan`, `remove_probe`), the list writes of P3, the P5 writes, and `set_acl` / `set_bound_list` (P6). Each has its paired read, and the removals promise the acknowledgement. The multi-step failure outcome is the README's, unchanged.

One gap: "Undo" still states that `set(get())` "restores every found state". After a P2 removal or a P3 omission, writing the found object back does not restore settings no read reports. The document admits this under "Release and migration" but changes neither "Undo" nor the item-3 refusal grounds (C1).

### 9. Precise types
No type, model or enum changes. Met.

### 10. Proportionality
No typing or contract-shape change, and no runtime code in `testprotocols`. `yes` for every item.

### 11. Method grain
- **Orthogonal, P5:** two members write one concern (router ID; port administrative state; outbound translation). Question 11 asks for one writer per concern, and P1 item 10's own "no value in two pairs" says the same. P5 contradicts both, and it parks the fix as "collected for the review before 0.14.0", a trigger with no `GAPS.md` entry.
- **Orthogonal, P6 item 2:** where the family cannot give the binding a list of its own, writing the shared list changes what every other binding of that list filters. That is a write disturbing another concern instead of refusing (C8). The reason item 4 gives for keeping its refusal ("possibly the test's own connection") applies just as much when the shared list is bound to a `ManagementBinding`.
- **Atomic:** no new window. P6's copy-and-rebind is the existing second-list-and-swap form.
- **Orchestration:** none.

### 12. Unambiguous members
- **Values carry their meaning / Partial reads, P4 and P6 item 3:** a firewall rule reported without its application, DSCP or time-range condition reads as a rule that matches, or is active for, traffic it does not. A test written against the record cannot tell per entry, because the driver's docstring is not visible through the contract. The current "meaning-changing parameter" rule and question 12 *Partial reads* (which names "scheduled" and "a match the record cannot express") exist for this case. P4 item 3 keeps a raise only for a field that is "itself false", and does not count an omitted conjunct as making the rule false (C5).
- **Identity, P3:** families with a device-assigned identifier per entry do not keep the contract key unique. These are released members, and the key review is declared out of scope (N3).
- **Nothing picked, P3:** the refusal of a write that keeps a duplicated key is a selector refusal, but the item names no class (C4).
- **P1 item 2:** a per-driver deviation leaves to the driver what question 12 forbids leaving to it. Covered under P1's decline.

### Conditions
- C1 (P2): In the rule text, state how the refusal grounds of P1 item 3 apply to a removal. A removal is exact when the named object is gone, and its way back does not restore settings no read reports. Amend "Undo" ("`set(get())` restores every found state") to say so. Replace "an object referenced elsewhere is not removed" explicitly, since `delete_vlan` and `remove_probe` change it.
- C2 (P2): Cite the maintainer's decisions of 2026-12-14, items 4 and 8, the `GAPS.md` 2026-12-14 candidates entry, and README "there is no way out through the contract" as superseded, and update or close those `GAPS.md` entries in the `feat:` PR. Give the argument specific to the removal refusal: the dead end was known when it was decided, and the 15-of-20 count shows drivers following it.
- C3 (P2, P3, P5, P6): Extend the neutrality evidence to the 10 switch and 2 CPE gateway reference families not read, or state per item that those families are unaffected. The `feat:` condition binds every reference driver.
- C4 (P3): Name the error class for "a write whose list keeps the key is refused" (by "Nothing picked", `NotSupportedError`, nothing sent). Keep a rule for the subjects the dropped sentence still has: an entry the list read raises over (P4 item 3) that a whole-list write would drop by omission, and entries a mark assigns to the other function of one device list (P4 item 4).
- C5 (P4, P6): A rule held with a match condition or time range the record cannot state must be distinguishable by the caller per entry. Either keep the current meaning-changing rule, with *Partial reads* visibility, until the visibility review adds fields, or add a per-entry indication (a defaulted field, rung 3). A docstring sentence does not meet question 12.
- C6 (P4): Correct "Overlap with operations: None". `testoperations.segmentation.find_matching_deny` confirms a block from an `L3Rule` read. State how it treats a rule with an unreported match condition; C5's indication would let it skip such rules.
- C7 (P4): Cite the maintainer's decision of 2026-12-14, item 9 (burst size) and the 2026-12-15 `StaticRoute` decision (`GAPS.md`, 2026-12-15) as reopened, with the `GAPS.md` entries the `feat:` PR updates.
- C8 (P6): Item 2: where the family cannot give the binding a list of its own, keep the refusal that the current `set_acl` docstring states. Otherwise, name question 11 *Orthogonal* and question 12 *One device list* as reopened, with evidence. Item 5: cite the maintainer's decision of 2026-12-14, item 3, as reopened, with its reason (the removal by key removes every list the slot holds).
- C9 (P1, for resubmission): Drop items 2, 9 and 11, or name each as a reopened decision (the binding status of the driver-facing rules and the `conformance` grading; "The evidence bar", question 7 and own-state's "existing bar"; question 12 *One meaning*'s single-family clause), with its evidence. Amend question 11 *Orthogonal* and question 12 *One device list* in the same item, or keep "Shared-object scope" for writes that would change another member's read. Make item 10 and P5 agree. Relate item 12 ("Change at once") to "The no-period exception" in `docs/architecture/precise-types-design.md`.
- C10 (P5, for resubmission): Keep the one-writer refusals that accepted decisions set (own-state P16 and P3/P4; unambiguous-members P1; addendum P12; managed-router design, 2026-12-06), or name each one as reopened, with evidence and a correction of "reopens none of it". Record the "one function per setting" follow-up as a `GAPS.md` entry with a concrete trigger.

### Notes
- N1 (all): The README files `extend` under *Breaking for driver authors* with a migration line. The proposal lists the withdrawn refusals under *Changed*. The hygiene gate decides the format; the *Changed* placement does fit a change with no new member.
- N2 (P7): A fixed order of the error questions makes order contract. Replace the "Recommended order … not contract" paragraph in the same change. Name the error for "this family cannot do this read at all" (`NotSupportedError`, the member refused whole, nothing sent).
- N3 (P3): A contract key that families with device-assigned identifiers do not keep unique is a released-member question 12 *Identity* point, rung 5. It is already declared out of scope; the key review should record it.
- N4 (P4): "Change at once" rests on the old result being "silently incomplete", but the released docstrings stated the left-out entries ("Read and write reach"). The other limb (old and new cannot coexist with one meaning) may be the better argument.
- N5 (P1): "Every one of the 20 holds at least 19 places that depart from the rules above" measures distance from the proposed rules, not contradiction among the current ones. A count of cases where drivers of similar families answer differently under the current text would support the Need more directly.

## Review response (testprotocols review team, 2026-12-24)

Re-review of round 2 against the review of 437c7ac. The scope is the delta and the ten prior conditions. Every item's text changed, so every row is judged again; none is carried.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C9 met: items 2, 9 and 11 are narrowed or named, and Q11/Q12 are amended. But item 5's amendment leaves *Orthogonal*'s shared-filter-slot sentence undecided |
| P2 | accept | yes | C1 and C2 met. C3 met (P2's counts now cover all 32 families) |
| P3 | accept | yes | C4 met: `NotSupportedError`, nothing sent, and three sentences replace the dropped one |
| P4 | accept | yes | C5, C6 and C7 met. The defaulted `unreported_matches` is a rung-3 tag with one meaning for `()` |
| P5 | accept | yes | C10 met: each one-writer decision is named and argued, "reopens none" is corrected, and the `GAPS.md` follow-up has a trigger |
| P6 | accept | yes | C8 met: item 2's reopening is named, with the family that has one list per network. Item 5 cites its decision and is limited to `None` |
| P7 | accept | yes | Delta checked (error table row added, "Recommended order" scoped). No finding |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-24-driver-rules.md:82-85` (a removal's own exactness and way back), `:102-106` ("Undo" limited to what the record states), `:159-163` (replaces "an object referenced elsewhere is not removed" by name, with `delete_vlan`, `remove_interface`, `remove_probe`) |
| C2 | met | `docs/proposals/2026-12-24-driver-rules.md:148-152` (argument specific to the removal; the count is now a measure of reach, not of a defect), `:467-471` (reversible-writes P1; 2026-12-14 items 4, 5 and 8; 2026-12-15; README "there is no way out through the contract"; `GAPS.md` 2026-12-14 candidates, with what the `feat:` PR does) |
| C3 | met | `docs/proposals/2026-12-24-driver-rules.md:133-138`, `:180-190`, `:230-234`, `:301-305`, `:343-345`, `:381-384`. The 10 switch and 2 CPE gateway families are named, and each item gives counts and unaffected families. The family set matches the reference corpus (commit 42bf80c: 8 + 14 + 5 + 5 = 32). Spot check: under P5, of the 12 added families only one refuses a routed port's state over another function's write. The other hits for that member are change-of-kind or no-removal-form refusals, which P5 keeps. The count holds |
| C4 | met | `docs/proposals/2026-12-24-driver-rules.md:205-208` (`NotSupportedError`, per value, nothing sent, way out named), `:213-220` (entry the read raises over → P4 item 4; other function's entry → P4 item 5; entry left out by design) |
| C5 | met | `docs/proposals/2026-12-24-driver-rules.md:250-268` (per-entry `unreported_matches`, defaulted, on the twelve rule records), `:361-362` (time range named there for `AccessLists`, whose record is `SwitchAclRule`, in the list) |
| C6 | met | `docs/proposals/2026-12-24-driver-rules.md:270-271`, `:492-493` |
| C7 | met | `docs/proposals/2026-12-24-driver-rules.md:472-473` |
| C8 | met | `docs/proposals/2026-12-24-driver-rules.md:357-360` and `:476` (item 2 kept, reopening named, reason: one list per network); `:91-96` (Q11 *Orthogonal* and Q12 *One device list* amended); `:367-369` and `:475` (item 5 cites 2026-12-14 item 3, limited to `None`) |
| C9 | met | `docs/proposals/2026-12-24-driver-rules.md:68-73` and `:479` (item 2 narrowed: docstrings and the three statements bind; deviation named as reopened); `:108-111` (item 9 is a bar for proposing, "The evidence bar" unchanged); `:116-120` (item 11 leaves *One meaning* in place); `:94-96` (Q11/Q12 amended); `:114-115` (item 10 defers to P5); `:121-125` (item 12 related to "The no-period exception"). The new item-5 text raises a separate finding (C1 below) |
| C10 | met | `docs/proposals/2026-12-24-driver-rules.md:45-47` ("reopens one part of it"), `:477-478` (unambiguous-members P1, addendum P12, router design 2026-12-06, own-state P3/P4/P16, Q11/Q12), `:332-336` (`GAPS.md` entry; trigger: the contract review before 0.14.0, which must decide each row) |

### 0. Neutrality
Met. Vendor and product names appear only under Neutrality evidence, including the 12 family names added in round 2. The use-case id is `driver-rules`. No organisation, site, host, address, person or ticket identifiers appear. The PR still adds one file under `docs/proposals/`.

### 1. Recorded decisions
"Decisions reopened" (`:460-479`) now lists every decision the prior review found, and each row gives a reason. The prior review asked for an argument per reopening, cited against the decision it supersedes. The delta gives one where it counts:

- P2: the refusal protects nothing the caller could keep (`:148-152`).
- P5: two refusals over each other force a three-step order and still leave two writers (`:311-315`).
- P6: one list per network makes the filter unwritable under a refusal (`:358-360`).

P1 and P5 no longer reopen anything silently, so the prior `decline` no longer applies to either.

One gap remains in P1, item 5 (see question 11 and C1). The amendment covers a shared *value*, where "both reads report the new value". Question 11 *Orthogonal* also covers a shared *resource* that one concern displaces: "one filter slot shared by an access list and a QoS classifier, the write refuses with `NotSupportedError`" (`docs/proposals/README.md`, question 11). Item 5 neither keeps nor drops that sentence. Read with item 3 ("What happens outside the named object is never a ground"), it would be dropped. Read with item 5's "both reads report the new value", which cannot hold when the classifier is gone, it would stay.

### 2. Vendor and tool neutrality
The proposal now reads all 32 reference families of the four archetypes whose design documents record the reviewed-family lists. The counts are stated per item, and so are the families each item leaves unaffected (C3).

Factual crux for P6 item 2: Meraki MS holds one switch access list per network. The Meraki Dashboard API endpoint `GET /networks/{networkId}/switch/accessControlLists` is scoped to the network and returns one ordered `rules` array ("Return the access control lists for a MS network"). So no binding can have a list of its own on that family, as P6 says. The Junos router-ID check of the prior review still supports P5.

### 3. Placement ladder walked
P4 now adds one defaulted, keyword-only field to twelve existing records (rung 3). C5 offered that option.

Cheaper rungs:
- A docstring sentence (rung 1/2) does not let a caller tell per entry, which was the prior finding.
- No existing field carries the condition.

Rung 3 is the cheapest that fits, and the named Mechanism ("extend, with one defaulted field") matches it. The records exist in public `main`:
- `L3Rule`, `L7Rule`, `ShapingRule`, `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule`, `UplinkSelectionRule` in `models/sdwan_appliance.py`;
- `FirewallRule`, `NatRule` in `models/firewall.py`;
- `SwitchAclRule`, `QosRule` in `models/switch.py`;
- `OutboundNatRule` in `models/router.py`.

`PacketFilter` returns `FirewallRule`, so it is covered.

The other items remain rung 5 docstring changes. Met. No escalation: the field is the one C5 asked for, and no member, signature or placement changes beyond it.

### 4. Correct home
`testprotocols` records and docstrings, the two README files, and one `testoperations` operation that learns the field (`find_matching_deny`). Met.

### 5. Overlap with capability protocols
P5 keeps two writers for the settings it lists. It now says so, gives the reason, and adds a `GAPS.md` row per setting with the 0.14.0 contract review as the trigger (`:332-336`). No overlap goes unseen.

### 6. Overlap with operations
Met. `testoperations.segmentation.find_matching_deny` (public `main`, `segmentation.py:277`) matches on action, protocol and the two CIDRs. P4 has it skip a rule whose `unreported_matches` is not empty, so a partial block no longer confirms a block. The docstring wording is N2.

### 7. One consumer, and why now
Maintainer-originated, before 0.14.0 releases the sentences. Substitute: neutrality evidence across the four archetypes' reviewed lists plus the reference corpus.

**Corpus impact:** every item changes members the four corpus archetypes reach, and the field touches twelve records those archetypes return. The evidence now covers all 32 families. The `feat:` condition stands as written (`:451-453`, `:457-458`): every reference driver follows the changed docstrings, and fills `unreported_matches`, before the `feat:` PR merges. The companion drivers keep the plugin driver shape and acknowledge every call.

### 8. Every write verifiable
Members judged in the delta:
- the P2 removals, whose way back is now limited to what the record states (P1 item 7);
- the P3 list writes, including the per-value refusal of a list that keeps a doubled key;
- the P4 rule-list writes:
  - a rule equal to a held one keeps its conditions;
  - a rule naming a condition no held rule carries is refused per value;
  - a rule without the held conditions is written as given;
- `set_acl` clearing (P6 item 1, way back `set_bound_list` with the name read before);
- `set_bound_list(…, None)` (P6 item 5).

Each has its paired read that shows the fields it sets. The new field is part of the read, so a test sees whether the conditions were kept. The removals promise the acknowledgement. Met.

### 9. Precise types
`unreported_matches: tuple[str, ...] = ()`. It holds the device's own words for match conditions, an open vocabulary vendors extend, so `str` is right, and a tuple keeps the frozen record immutable. The absence meaning is stated: `()` means the reported fields are the whole match. Met.

### 10. Proportionality
The new field lets a type checker catch a driver that returns a condition as anything but a sequence of strings. It also gives callers a per-entry test that a docstring could not. Cost: one defaulted field on twelve records, with no period and no runtime code in `testprotocols` (C1, C5 of `precise-types-design.md`). The vocabulary is not enumerated (no `OTHER`). `yes` for P4. The other items make no typing change: `yes`.

### 11. Method grain
- **Orthogonal, P1 item 5:** the amendment replaces the refusal where two members share a value, and that has an argument. It does not say what happens where two concerns share a device resource and writing one *displaces* the other, which is *Orthogonal*'s own example (one filter slot for an access list and a QoS classifier). Under item 3's "outside the named object is never a ground", an access-list write would wipe the classifier, and the QoS read would no longer show it. That is a write that disturbs another concern. The record must say which rule holds (C1).
- **Orthogonal, P5:** the two-writer settings are now a named reopening with a trigger. No further finding.
- **Orthogonal, P6 item 2:** named as reopened. On the evidence family the list belongs to the network, so there is no other binding's list to disturb. Item 4 keeps the management-service refusal. See N3.
- **Atomic:** no new window. **Orchestration:** none.

### 12. Unambiguous members
- **`unreported_matches`, method (a):** the empty tuple has one meaning, "the reported fields are the whole match", on every family.
  - A driver not yet updated still leaves such rules out under today's rule, so it never reports a partial rule with `()`.
  - A driver that reports the rule fills the field (P4 item 2; `feat:` condition).
  - No second situation shares `()`. No finding.
- **(b):** not an enum; no cannot-tell member needed.
- **(c):** the default is a neutral convenience for constructing a record, not a caller's choice. No finding.
- **(d) Identity, P4 write rule:** a rule given without the held rule's conditions "is another rule". The pairing is still by key, and the conditions travel with the record, so nothing is picked. No finding.
- **(f) Omission, P3:** each of the three cases gets a stated outcome; no missing entry is given a meaning of its own. No finding.
- **(g) Partial reads / Visibility:** the reads that still leave entries out say so by rule. Those are a destination no role selects (`get_syslog_servers`), an entry left out by design, and an operational row that cannot be attributed. The visibility review is the stated follow-up. *Partial reads* was named as replaced in round 1. No new condition.
- **(h) One device list, P5 and P1 item 5:** a named reopening, except for the displacement case (C1).
- **Operation checks, `find_matching_deny`:** it skips a rule with a non-empty tuple, so it neither counts a partial block as the block nor chooses for the caller. The docstring is N2.

### Conditions
- C1 (P1, item 5): State in "Shared-object scope" and in the amended question 11 *Orthogonal* whether the shared-resource case keeps its refusal. In that case one concern's write displaces another's state: one filter slot shared by an access list and a QoS classifier, so the other member's read loses its entry rather than reporting a new shared value. If it keeps the refusal, name it as a second stated exception beside P6 item 4. If it is sent, name `docs/proposals/README.md` question 11's sentence as reopened in "Decisions reopened", with the families that hold such a slot and the argument. Either way, make item 3's "What happens outside the named object is never a ground" agree with the choice.

### Notes
- N1 (P1, item 2): Member docstrings cite driver-facing rules by name (`docs/archetypes/README.md`, "Driver-facing rules": "A member's docstring cites a rule by its name"). Say whether a rule a docstring cites binds as that docstring does. Otherwise the set of rules a driver may deviate from is unclear to the reviewer who grades a deviation.
- N2 (P4): The `feat:` PR's `find_matching_deny` docstring could name `unreported_matches` and say that a rule carrying a condition is skipped. A test for that path would sit beside the existing ones.
- N3 (P6, item 2): Item 4's reason (a list that ends in deny-all may cut off the test's own connection) would also apply on a family where the shared list that item 2 writes filters management traffic. A sentence saying item 2 does not reach a list a `ManagementBinding` uses, or that no reviewed family has such a list, would close this.

## Review response (testprotocols review team, 2026-12-24)

Status refresh after the approve-with-conditions review on 6348560; not a round.

This re-review covers the delta from 6348560 and the one prior condition. The delta changes P1 items 2, 3 and 5, P4 item 2 and P6 item 2. It also adds the "Round 3 — response to conditions" table and appends the prior review verbatim. It adds no member, signature, field or placement, so no item escalates.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1 met: the shared slot stays refused as a second stated exception, question 11's sentence stays for displacement, and item 3 agrees. Item 2 now says that a rule a docstring cites binds |
| P2 | accept | yes | carried from 6348560 |
| P3 | accept | yes | carried from 6348560 |
| P4 | accept | yes | Delta checked: the docstring and test for `find_matching_deny` are now part of item 2. No finding |
| P5 | accept | yes | carried from 6348560 |
| P6 | accept | yes | Delta checked: item 2 does not reach a list a `ManagementBinding` also uses; item 4's refusal applies there. See N2 |
| P7 | accept | yes | carried from 6348560 |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-24-driver-rules.md:95-101` (a slot that holds one object at a time: `NotSupportedError`, nothing sent, the message names the occupant, with a reason); `:102` (P6 item 4 as the second exception); `:104-107` (question 11's shared-filter-slot sentence stays, limited to displacement; a shared *value* is written); `:79-80` (item 3: "not a ground, except in the two cases item 5 names"); `:553` (round-3 response) |

### 0. Neutrality
Met. The delta adds no vendor or product names, and no organisation, site, host, address, person or ticket identifiers. The one symbol it names, `ManagementBinding`, is public (`models/switch.py`). The PR still adds one file under `docs/proposals/`.

### 1. Recorded decisions
The prior gap is closed. Two readings of question 11 *Orthogonal* in `docs/proposals/README.md` were possible. The proposal now keeps its shared-slot sentence ("Where a family cannot write a member's concern without disturbing another's (one filter slot shared by an access list and a QoS classifier), the write refuses with `NotSupportedError`"), limited to displacement. That sentence is kept, not reopened, so "Decisions reopened" needs no new row for it. The existing row for questions 11 and 12 (`:490`) is about one *setting* with two writers, and it still stands. Its wording is N1.

### 2. Vendor and tool neutrality
carried from 6348560. The delta adds no family claim.

### 3. Placement ladder walked
carried from 6348560. The delta adds no field and changes no rung.

### 4. Correct home
carried from 6348560.

### 5. Overlap with capability protocols
carried from 6348560.

### 6. Overlap with operations
`find_matching_deny`: P4 item 2 (`:281-283`) now commits the `feat:` PR to stating the skip in the docstring and to adding a test for it. No finding.

### 7. One consumer, and why now
carried from 6348560. The `feat:` condition on the reference drivers (`:470-471`) is unchanged.

### 8. Every write verifiable
The delta adds no write. The displacement exception (`:97-101`) refuses with nothing sent, so the state does not change and the other function's read still shows its object. P6 item 2's exclusion (`:372-373`) is also a refusal. Met.

### 9. Precise types
No typing change in the delta. Met.

### 10. Proportionality
No typing or contract change in the delta: `yes` for every item.

### 11. Method grain
- **Orthogonal, P1 item 5:** a write that would displace another concern's object refuses and does not disturb it. That is the behaviour question 11 asks for. A write to a shared *value* is sent, and both reads show the result. No finding.
- **Orthogonal, P6 item 2:** a shared list that a `ManagementBinding` also uses is excluded, and P6 item 4's refusal applies there. This closes the prior N3. See N2.
- **Atomic / Orchestration:** nothing new.

### 12. Unambiguous members
- **(h) One device list, P1 item 5:** displacement is refused per value, and the message names the occupant. A shared value is written, and the shared place is stated. Each case has one stated outcome. No finding.
- **P1 item 2:** a rule that a docstring cites by name binds as the docstring does. This removes the ambiguity about which rules a driver may deviate from. No finding.

### Conditions
None.

### Notes
- N1 (P1, "Decisions reopened"): The row at `:490` and reviewer question 11 at `:514` say that question 11 *Orthogonal* is reopened or amended, without saying that the shared-slot sentence stays. Adding "except its shared-slot sentence, which stays (P1, item 5)" would mean a reader of the table alone does not need item 5 to see this.
- N2 (P6, item 2): "item 4 applies there" sends a write to a shared list that a `ManagementBinding` also uses to item 4's refusal. Item 4's way out (`ManagementBinding()` with rules per service) is written for a list meant for one service. It is not written for a data-plane binding that shares the management list. On a family that holds one list per network and also filters management traffic with it, that filter is then not writable through `set_acl`. One sentence would close this: name the way out for that caller, or state that no reviewed family holds such a list.

## Design delta (2026-12-25)

New since acceptance, and accepted by the maintainer on 2026-12-26:

- P3, "Matched by key": what a cut-off write of the same function leaves, in exactly that form, is completed by the next write in favour of the entry asked for, instead of refused or raised over. It covers two held entries of one key, and one held object the record cannot state; the same form made by another hand is treated alike. "Which error" points to it.
- P3, "Matched by key" (placement): against the entries of another list of the contract in the same device list, a position that the meaning of the two lists fixes counts as determined, and the write is sent instead of refused. The maintainer accepted it with three statements added there: the order inside one requested list is never changed; between two lists a block goes first, whatever the order of the calls; an order of the caller's choice across two lists cannot be asked for, which `GAPS.md` (2026-12-26) records. Two rules of different lists that both block, one with `DENY` and one with `REJECT`, have no fixed order: the write is sent, the traffic is blocked either way, and whether the sender gets an answer is not promised (condition C1 of the proposal review of PR #141 at 268b641, 2026-12-26).

Clarified while the drivers were built; where a line differs from the text above, the line holds:

- P2, `InterfaceDhcp.set_interface_dhcp`: a family that cannot end one interface's service without ending another's cannot remove the object, and refuses `DISABLED`, naming those interfaces ("Undo": a removal takes no more than its key covers).
- P2, `remove_static_route`: the name form too is sent over an entry the read raises over.
- P2, evidence: one switch family counted as documenting no removal form for an interface and for a redundancy group does document one, and removes both (*Neutrality evidence* below).
- P4, `list_static_routes`: a second tag, and a tag with a type qualifier, also make the read raise (several values where the field holds one).
- P4, item 5, `NatRules` outbound rules: the driver's docstring names the function that reports the rules without the mark, or says that none does, until the proposal on filter and NAT rules decides how they are reported.
- P4, item 5, the same for other lists (2026-12-26): the reading of the 32 drivers found the case beyond the outbound NAT rules, in access lists, tunnel exclusions, port forwards, shaping rules, zones and the policy containers of one appliance family. `GAPS.md` (2026-12-26, rules without the driver's mark that no function reports) names each list with its number of families and what ends it; the interim holds for those lists and for no other. The maintainer accepted these lists on 2026-12-26 as named, temporary gaps; each is decided before 0.14.0.
- P5: an interface with no administrative setting of its own refuses `enabled=False` per value; earlier text refused any value that differed.
- P5, question 12, *One device list*: a shared setting fails the question only "without the driver stating the shared place".
- P6, item 2: a binding gets a list of its own also where a `ManagementBinding` uses the shared list, which stays as held. Only a write to that shared list is refused.
- P6, `set_acl`: writing back a held deny-all list, as `get_acl` returned it, sends nothing.
- P7: the no-acknowledgement error also applies in members the item does not name: `add_static_route`, `set_probe`, `RoutedInterfaces.set_interface` (an address row), `ApplianceVlans.set_vlan` (an id on two parent interfaces), `set_bound_list` (a name), the URL and firewall rule members, and `set_zone_firewall_enabled(True)` with several held profiles.
- P7, `InterfaceDhcp.set_interface_dhcp` and `ApplianceVlans.set_vlan`, a stated exception: where a held option differs from the field that states its code, the read raises (the maintainer's decision of 2026-12-08), and a server write sets the field and removes the option (accepted by the maintainer on 2026-12-26; the router and the appliance design record it in their 2026-12-25 deltas).
- P7, `InterfaceDhcp.set_interface_dhcp`, the same exception for the pool's own fields (accepted by the maintainer on 2026-12-26): a held range bound, mask, gateway or DNS server list the record cannot state makes the read raise, and a server write sets it. Three home-gateway families do this (*Neutrality evidence* below); on the LAN pool of one of them there is no other way out.
- P7, the same for four other writes that state the whole value (accepted by the maintainer on 2026-12-26, for the reference drivers that state it in their docstrings): `WanConnection.set_wan_connection`, `Firewall.set_dmz_host`, `HostFilter.block_host` and `FirewallZones.set_zone_defaults`, on 3 families (*Neutrality evidence* below). The write sets the one value the call states anew over a held one the read raises over; the driver keeps and loses nothing unseen.
- P4, objects a read leaves out (accepted by the maintainer on 2026-12-26): kinds of object that some families leave out of a read, although its docstring promised every one. The docstrings of the reads now say so, and `GAPS.md` (2026-12-26, objects that a read leaves out on some families) names each with its number of families and what ends it. Each is decided before 0.14.0. Where a device holds only an OSPF or BGP process that the read leaves out and its management interface shows it, the read raises, never returning `None`, and the removal fails. On 2 families the interface does not show a process of another virtual device: there neither `None` nor a removal that returns rules such a process out.
- P3 (placement), steering rules, tunnel exclusions and shaping rules in one policy list, on 1 appliance family: a rule that may share traffic with another list's entry is refused, as the docstrings ask. `GAPS.md` (2026-12-26, policy rules of several functions in one list) gives the states this leaves out of reach. The inbound `NatRules` lists of the same family are not covered by this: a rule that overlaps only a part of another list's rule is sent as it falls, a deviation the driver states, with an open device check.
- "Decisions reopened" gains three rows, each marked with its date.

- **Neutrality evidence** (added 2026-12-26), from the 32 reference drivers:
  - A cut-off form the next write completes (P3, first line above). Families whose write takes several steps and can leave one, by member: `TrafficShaping.set_shaping_rules` 4 (Comware, VRP, OneOS6, RouterOS), `set_uplink_bandwidth` 1 (RouterOS); `SiteToSiteVpn.set_vpn_exclusions` 4 (IOS XE, Comware, VRP, OneOS6), `set_vpn_config` 2 (FortiOS, OneOS6); `InterfaceDhcp.set_interface_dhcp` 7 (IOS XE, OneOS6, prplOS, RDK-B, 720XP, CX 6300, Catalyst 9300); `ApplianceVlans.set_vlan` 1 (Catalyst SD-WAN); `Bgp.set_bgp_config` 5 (Comware, OneOS6, RouterOS, 720XP, Catalyst SD-WAN); `Ospf.set_ospf_config` 1 (RouterOS); `ReachabilityProbe.set_probe` 3 (IOS XE, VRP, OneOS6); `FirewallZones.set_zone_defaults` 3 (Comware, FortiOS, OneOS6), `set_forwarding` 2 (Comware, OneOS6); `NatRules` list writes 2 (RouterOS, FortiGate); `L3Firewall` and `L7Firewall` list writes 1 (Prisma SD-WAN); `ContentFiltering` URL writes 1 (FortiGate); `AccessLists.set_acl` 1 (Comware); `SwitchAcl.set_acl` 2 (CX 6300, Omada SG3452P); `SwitchQos.set_rules` 5 (CX 6300, Catalyst 9200L, Catalyst 9300, FortiSwitch 400, Omada SG3452P); `AaaClient.update_server` 8 (IOS XE, Comware, VRP, OneOS6, 720D, 720XP, Catalyst 9200L, Catalyst 9300), `add_server` 2 (OneOS6, CX 6300); `OperatorLogin` 1 (OneOS6); `PortSecurity.set_access_policy` 5 (720D, 720XP, CX 6300, Catalyst 9200L, Catalyst 9300); `LinkAggregation.set_group` 4 (720D, 720XP, Catalyst 9200L, Catalyst 9300); `StormControl.set_config` 2 (Catalyst 9200L, Catalyst 9300); `StaticRoutes.add_static_route` 2 (720XP, CX 6300); `GatewayRedundancy.set_group` 2 (OneOS6, 720XP); `SyslogConfig.set_syslog_servers` 1 (RouterOS); `WanConnection.set_wan_connection` 3 (prplOS, RDK-B, RouterOS); `DnsForwarder` 1, `HostFilter.block_host` 1 and `WifiBss.create_bss` 1 (prplOS); `WifiBss.set_acl_mode` 1 (RouterOS). No other family states one: Junos, for example, commits a write whole.
  - Several rule lists of the contract in one first-match device list (P3, second line above): 2 of the 5 appliance families. VeloCloud holds address, application and host-name rules in one outbound list per segment (SD-WAN 6.0 Administration Guide, "Firewall Overview"; that the first match decides follows from the 7.0 guide, "Configure Firewall Rule", and is an open device check). Prisma SD-WAN holds address and application rules in one security policy set, in the set's stated rule order, with URL rules in a separate profile (Prisma SD-WAN API, Security Policy V2 Set and Rules; the place of a rule the order does not name is an open device check). Catalyst SD-WAN, FortiGate and Meraki MX hold them in separate lists. The end of the list (what the device does with traffic no rule matches) is in no read's result: Catalyst SD-WAN raises unless it is a drop, and the other drivers' docstrings do not all state it.
  - A write over a value of its own field the read raises over (P7): `InterfaceDhcp.set_interface_dhcp`, the pool's own fields, 3 (OpenWrt, prplOS, RDK-B); `WanConnection.set_wan_connection` 2 (prplOS, RDK-B); `Firewall.set_dmz_host` 1 (RDK-B); `HostFilter.block_host` 2 (prplOS, RDK-B); `FirewallZones.set_zone_defaults` 1 (FortiOS).
  - Removal forms (P2, evidence): CX 6300 documents both, an interface and a redundancy group (AOS-CX REST API, DELETE of the interface and of the VRRP group under it), and its driver removes both.

Carried by the same PR, and not from this proposal:

- The maintainer's rule consolidation of 2026-12-24 added sentences to "Own state" (a write of a state with nothing held, an object stored as several items, the default of a missing statement), "Kinds of state" (the operator switch) and "Acknowledged calls" (a read before the first write).
- Manifest row M117 of the managed-router design is reworded ("below the core threshold on the router set"), after a note of the review of PR #132 (code review, N3).

## Design delta (2026-12-27)

Decided by the maintainer in the contract review before 0.14.0, to which this proposal left both points:

- "A caller's own duplicate key" (*Out of scope*, 2): where the contract states the key of a list, one key twice in a request is a caller error (`ValueError`) on every family, before anything is sent. A list with no stated key keeps the per-value refusal.
- P5, the settings two functions reach: both functions stay in every row (`GAPS.md`, 2026-12-25, update of 2026-12-27, with the reason per row). Two rows were not one setting: a zone's *masquerade* and the outbound rules, and a server's accounting port and the login-accounting switch.
