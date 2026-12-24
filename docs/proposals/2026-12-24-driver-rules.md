# Proposal: one set of driver rules

| Field | Value |
| --- | --- |
| Date | 2026-12-24 |
| Use case | `driver-rules` — maintainer-originated: a test can rely on one consistent answer, on every family, to when a write is sent, when it is refused, what a read reports, and which error says so, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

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
| P4 | Reads report every object they can report truthfully | extend |
| P5 | No refusal over another object or another function | extend |
| P6 | Access lists: clearing, sharing, time ranges, one management service | extend |
| P7 | One test decides which error is raised | extend |

**No signature, model or enum changes.** Every item changes what a docstring promises. The mechanism is
`extend`, the rung that changes an existing protocol, because the promise is part of the contract.

**Released behaviour.** 0.13.0 stated almost none of this: most of the sentences changed here were
added after it and have never been released. "Release and migration" names what a released function
does differently.

**Relation to own state.** The accepted proposal `docs/proposals/2026-12-18-own-state-per-object.md`
is implemented first. This proposal builds on its "Own state" rule and reopens none of it.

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
  2. **Strong guidance.** The rules are strong guidance. A driver may deviate where following a rule on
     one family costs clearly more than it returns, or gives the caller a worse result. A deviation is
     stated with its reason in the function's docstring and listed in the pull request.
  3. **Refusal grounds** (new). A write is refused only where, on the named object, it cannot be
     *exact* (it would lose something the driver can neither read nor carry across), cannot *round
     trip* (the value would not read back), or has no *way back* (the result cannot be taken away
     through the contract). Two more grounds are not about a condition: no documented form exists, or
     the family has no such object. The refusal names the ground and the way out. What happens outside
     the named object is never a ground, nor is the fact that another function can do the same. A
     documented form whose effect is not documented is sent, and the open question is listed.
  4. **Exact, on a change of kind.** Where the device holds two kinds as separate objects (a DHCP pool
     and a relay, an OSPFv2 and an OSPFv3 process), changing the kind is a removal and a new object:
     it is sent, the old object goes whole, and the driver's docstring states the loss. Where one
     object only changes mode (a switch port), its other settings stay or the write is refused.
     *Why:* a refusal would protect nothing, since the caller loses the same settings in two calls.
  5. **Shared-object scope** (replaced). A setting several objects share is written, never refused for
     its reach. The driver changes the named object alone where the device allows it; otherwise it
     writes the shared place and states who else is affected. The one stated exception is P6, item 4.
  6. **No side effects** (extended). The driver prepares no ground: it sends its write and the device
     holds or rejects it. A family may need several steps to reach what others reach in one; the
     function then sends those steps. The one stated exception: switching a remote-login line to the
     password it holds stays refused where it holds none, since the device may then admit nobody and
     the contract cannot write such a password.
  7. **Undo** (replaced in part). Removals: P2. For an object that is always present, `None` means that
     the record's fields are at their documented never-configured values. The way back restores the
     named object, not what the device changed elsewhere in reaction to the write.
  8. **Read and write reach**, **Ambiguous object**, **Matched by key**: P3 and P4. **Which error**: P7.
  9. **Bars for changing a contract.** A new field or function: two reviewed families document it. A
     new enum value: one does. Removing an ambiguity: no bar.
  10. **Question 11, "Granularity"** (new). The object is the unit the device operates on. Several
      read/write pairs may share the values of one object, no value in two pairs, and its removal stays
      with one function.
  11. **Question 12, "Visibility"** (replaces "Partial reads"). The contract, not each single pair,
      gives visibility of every value the reviewed families hold on an object. A value two families
      hold is a field; a value one family holds goes to a product-specific function or is listed as not
      covered.
  12. **"Change at once"** (rung 5). A released function changes without a period only where the old
      and new behaviour cannot exist side by side with one meaning, or the old result was silently
      wrong. The proposal states the result of a consumer check.
- **Mechanism**: `extend`
  No lower rung fits: a driver cannot follow a rule its contract contradicts.
- **Placement**: promote; the rules bind every driver of a public capability.
- **Affected**: the two README files; the tests that pin rule text. No symbol.
- **Neutrality evidence**: the rules were checked against 20 reference drivers: 8 managed routers
  (IOS XE, Comware, VRP, Junos, SR OS, OneOS6, FortiOS, RouterOS), 5 SD-WAN appliances (Meraki MX,
  FortiGate, Prisma SD-WAN, Catalyst SD-WAN, VeloCloud), 4 switches (Catalyst 9300 and 9200L, EX4400,
  EX2300) and 3 CPE gateways (RouterOS, prplOS, OpenWrt). Every one of the 20 holds at least 19 places
  that depart from the rules above, so the inconsistency is common to all of them and not one family's.

### P2 — capability protocols with a removal: a removal is sent

- **Item**: P2, capability protocols `StaticRoutes`, `Bgp`, `Ospf`, `RoutedInterfaces`,
  `GatewayRedundancy`, `InterfaceDhcp`, `FirewallZones`, `TrafficShaping`, `SiteToSiteVpn`,
  `SwitchVlans`, `ApplianceVlans`, `ReachabilityProbe`.
- **Need**: their docstrings refuse a removal while the object holds a setting no read reports, or
  state the read cannot state, and add that "there is no way out through the contract". The caller asked
  for the object to be gone. The refusal leaves a test with an object it can neither remove nor repair.
- **Proposed design**: the refusal is dropped from each docstring and replaced by one sentence:

  > The removal takes the object whole, settings no read reports included. It is refused only where the
  > family cannot remove the object, or where the result would not read back.

  - Every object that answers to the key is removed.
  - Something elsewhere that only names the object does not block its removal. `delete_vlan` no longer
    refuses while a port or a routed interface names the VLAN, and `remove_probe` no longer refuses
    while a static route follows the probe. What the device then does is its reaction; a rejection is
    reported as one.
  - Removing the last LAN VLAN is sent. `ApplianceVlans.delete_vlan` says today that a plane that
    cannot remove it raises unsupported-capability; no reviewed document states such a limit, so the
    device decides, and its rejection is reported as one.
  - `remove_forwarding` keeps its refusal on a family that holds a pair as one object for both
    directions, since the removal would take a reported object the caller did not name.
  - Clearing an interface address removes the address with its own settings. Where a redundancy group is
    nested in it, the clear is refused, naming `GatewayRedundancy.remove_group`.
- **Mechanism**: `extend`
  The refusal is written in the contract, so a driver cannot drop it alone.
- **Placement**: promote.
- **Affected**: the removal and `None` paragraphs of the twelve protocols; the BGP, OSPF, static-route
  and router design documents that repeat them. Drivers: a removal that was refused is sent.
- **Neutrality evidence**: a family whose documents show no removal form keeps its refusal on that
  ground (OneOS6, a redundancy group). Drivers read that refuse today where the rule sends:
  `remove_static_route` on 15 of the 20, `set_bgp_config` and `set_interface_dhcp` on 13,
  `set_shaping_rules` on 12, `remove_group` on 11, `set_ospf_config` on 10, `remove_interface` on 9,
  `remove_forwarding` and `delete_zone` on 6, `delete_vlan` and `remove_probe` on 5.

### P3 — list writes: a whole-list write, and two held entries of one key

- **Item**: P3, capability protocols `NatRules`, `InterfaceDhcp`, `ApplianceVlans`, `SiteToSiteVpn`,
  `TrafficShaping`, `SwitchQos`, `SdwanPolicyManager`, `ContentFiltering`; and, for the second sentence
  below, `L3Firewall`, `L7Firewall`, `NtpConfig` and `SyslogConfig`.
- **Need**: two sentences recur.
  - "Every write of the list is refused" while the device holds two entries of one key. The read shows
    the caller the problem, and no write can repair it.
  - "An unreported entry is left alone, and a write that would have to remove it is refused." Once P4
    applies, no entry is unreported, and the sentence describes nothing.
- **Proposed design**: the first sentence becomes:

  > Where the device holds two entries of one key, the read reports both. A write whose list leaves
  > that key out is sent and removes both, the empty list included. A write whose list keeps the key is
  > refused, naming the entries, since the driver cannot tell which of the two to keep; writing the list
  > without that key first is the way out.

  It follows that writing back exactly what was read stays refused while a duplicate is held. The second
  sentence is dropped.
- **Mechanism**: `extend`
- **Placement**: promote.
- **Affected**: the list paragraphs of the twelve protocols. Drivers: a clear or a repair is sent.
- **Neutrality evidence**: a list with a device-assigned identifier per entry can hold two entries of
  one key. All 5 SD-WAN appliance families, VRP among the routers and the Catalyst switches show the case
  in a list of this item. A family that keys the entry as the contract does cannot hold two, and nothing
  changes there.

### P4 — reads: every object that can be reported truthfully is reported

- **Item**: P4, capability protocols `StaticRoutes`, `TrafficShaping`, `ContentFiltering`,
  `SdwanPolicyManager`, `L3Firewall`, `L7Firewall`, `NatRules`, `SyslogConfig`; model `StaticRoute`.
- **Need**: a read today leaves an object out, or raises for the whole list, over a setting the record
  has no field for. The first hides device state. The second makes one unusual rule block the reading, and
  so the writing, of all the others.
- **Proposed design**: one rule for every read.

  1. **An unreported setting is no obstacle.** The object is reported with the fields the record has.
     The driver's docstring states which settings it knows it does not report. A write that keeps the
     object keeps those settings.
  2. **The same holds for a match condition with no field**, such as an application or a DSCP value on a
     firewall rule. The rule is reported, and the docstring names the condition.
  3. **A read raises in two cases only**: a reported field would itself be false (a negated match, several
     values where the field holds one, `probe=None` on a route that follows a health check the record
     cannot name), or two objects differ only in something unreported.
  4. **Who created an object plays no part.** A mark the driver writes decides only which of two functions
     a rule of one device list belongs to, where its content does not show it. The driver's docstring names
     the one function that reports the unmarked rules, so every rule is visible in exactly one place.
     Public docstrings that define a mark today keep it.
  5. **A read-only operational list** leaves out a row it cannot attribute and says so.

  Applied to the docstrings: `list_static_routes` keeps its raise for a second ranking and a bound
  health check and drops the blanket raise over any other setting; a burst size no longer makes a rate
  limit unreadable; `get_url_patterns` raises, naming the entry, where it refused the whole read.
  `get_blocked_categories` states that it reads only the categories `ContentCategory` has a word for,
  and raises where only part of one word's categories is blocked.
- **Mechanism**: `extend`
  No field is added here: which missing values deserve one is the subject of
  the visibility review that precedes 0.14.0, and match conditions come first in it.
- **Placement**: promote.
- **Affected**: the read paragraphs named above. **Released reads whose result changes**: rule, route and
  NAT lists now hold entries they left out. Consumers that count such a list are affected ("Release and
  migration").
- **Neutrality evidence**: every one of the 5 SD-WAN appliance families holds a match condition the
  records do not state (VeloCloud and Prisma SD-WAN: application, DSCP; Meraki MX: VLAN; FortiGate:
  internet service, user, referrer host; Catalyst SD-WAN: further match keys), as do FortiOS and
  RouterOS among the routers. Reads that depart from the rule today: `list_static_routes` on 15 of the 20
  drivers read, `get_shaping_rules` on 10. Reading only the driver's own marks: RouterOS, FortiGate,
  Prisma SD-WAN and VeloCloud.

### P5 — writes: no refusal over another object or another function

- **Item**: P5, capability protocols `StaticRoutes`, `Bgp`, `Ospf`, `SiteToSiteVpn`, `RoutedInterfaces`,
  `PortLink`, `OperatorLogin`, `AaaClient`, `FirewallZones`, `NatRules`.
- **Need**: these docstrings keep "one writer per setting" by refusing. Where two functions reach one
  device setting, each refuses while the other's read would change. Two of them refuse over each other, so
  the caller must know a three-step order to change either.
- **Proposed design**: both functions are sent, both reads agree afterwards, and each driver states the
  shared place. Dropped are the refusals of:
  - a router ID shared by BGP and OSPF, in both protocols;
  - an overlay advertisement flag that shares its list with `BgpConfig.advertised_networks`;
  - the login order and the server order over each other;
  - an accounting port on a server while login accounting is one switch for all servers;
  - a port's administrative state where `RoutedInterfaces` reaches it too, and an overlay tunnel's;
  - outbound translation, written through the zone defaults or through the NAT rules;
  - a route field the device keeps per route: writing it on one next hop changes its siblings, and the
    read shows that.

  **Kept**, because the ground is the named object itself: a flag that would not read back because another
  entry decides it; a rate limit where one packet mark must serve two limits; a router ID on a family that
  holds it inside a process that does not exist.
- **Mechanism**: `extend`
  Giving each such setting one function would be the better design where most
  families hold it once. That is a contract change of its own, collected for the review before 0.14.0.
- **Placement**: promote.
- **Affected**: the paragraphs named; design documents of the router and of site-to-site VPN that record
  "one writer".
- **Neutrality evidence**: one device-wide router ID that both protocols read: Junos and EX4400. An overlay
  flag refused because its list is, or may be, the one BGP advertises from: IOS XE, Comware, OneOS6.
  Login and server order refused over each other: 6 of the 8 managed routers (Junos, SR OS, VRP, OneOS6,
  FortiOS, RouterOS). Route-level description and state shared by next hops: Junos and EX4400. On a
  family that holds these settings apart nothing changes.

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
     cannot, it writes the shared list and states who else uses it.
  3. **A time range** is reported as any unreported setting is: the rule is returned, the docstring says
     that a time range is not shown, and a write that keeps the rule keeps its time range.
  4. **One management service on a shared list stays refused**, as a stated exception to "Shared-object
     scope". Every list ends by denying everything else, so a list meant for one service would cut off
     the others, possibly the test's own connection. The refusal names `ManagementBinding()` with rules
     that select the service by protocol and port.
  5. **`set_bound_list(…, None)`** unbinds a slot also where it holds several lists or a line the read
     cannot state.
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
  FortiOS. One list for all management services: Junos, SR OS, RouterOS, FortiOS; one place for some of
  them: IOS XE, VRP.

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
  | This family cannot do this read at all | the function is refused |
  | The device rejects what was sent | a rejection error |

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
  under it needs the key stated per list, and belongs to the same review.
- **Content and application categories** built on the device's own names: after 0.14.0.
- **How a driver carries out a write.** The contract states the outcome only.

## Release and migration

- **All in 0.14.0**, after the own-state change.
- **Unreleased text edited in place**, no migration: `AccessLists`, `NatRules`, `PortLink`, `AaaClient`,
  `OperatorLogin` and `ReachabilityProbe` are new in 0.14.0. The refusals of P2, P3 and P5 in released
  protocols were added after 0.13.0.
- **Released reads whose result changes**, at once: the lists of P4 now report entries they left out. The
  old result was silently incomplete ("Change at once"). *Consumer action*: a test that counts entries, or
  treats an empty list as "nothing configured", reads the list again.
- **Released writes whose effect changes**, at once: a whole-list write also replaces entries another hand
  created, now that the read reports them. *Consumer action*: read the list first, and write back the
  entries to keep. Settings no read reports are lost on an entry that was removed and written again.
- **Consumer check.** The known consumers were searched. The consumer on the released version calls the
  functions of P2 to P5, and handles no refusal this proposal withdraws outside its driver tests. A consumer
  that develops against `main` has drivers and driver tests that implement the refusals; it adopts the
  rules with the release.
- **Breaking for driver authors**: none at the level of signatures. The changelog lists the withdrawn
  refusals under *Changed*, by capability.
- **Reference drivers.** Every reference driver follows the rules before the `feat:` PR merges, for each
  docstring this proposal changes. Departures that touch no public promise may follow later.

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** The proposal reopens: the refusal of a removal over unreported settings
   (`docs/proposals/2026-12-11-reversible-writes.md`, P1); "one writer per setting" in the router design;
   the blanket raise of the static-route base-fields change; "Partial reads" of question 12. The evidence is
   new: the reading of 20 drivers against one set of rules, which found the same situation answered in two or
   three ways.
2. **Vendor neutrality.** Each item names the families that show the case. A family that does not is not
   affected.
3. **Placement ladder.** Rung 5 throughout, because the promise in the docstring changes. No new function,
   field or capability.
4. **Correct home.** `testprotocols`; no operation changes.
5. **Overlap with capability protocols.** P5 names the settings two functions share and keeps both
   functions.
6. **Overlap with operations.** None.
7. **One consumer, and why now.** Maintainer-originated. The sentences are cheapest to correct before
   0.14.0 releases them.
8. **Every write verifiable.** Each write that is now sent has its paired read. "Round trip" stays a ground
   for refusal.
9. **Precise types.** No type changes.
10. **Proportionality.** The change removes conditions from docstrings and drivers. It adds one rule and
    replaces parts of seven.
11. **Method grain.** "Granularity" is added; no function changes its concern.
12. **Unambiguous members.** A read raises only where a value would be false, and an error class has one
    meaning.

## Open points for the maintainer

1. **How much of the driver work precedes the release.** Taken here: all of it that follows from a changed
   docstring. The alternative is every departure the reading found.
2. **A caller's own duplicate key** (Out of scope): the same sentences are edited twice if the review
   follows later. Folding it in here needs the key stated for each list first.
