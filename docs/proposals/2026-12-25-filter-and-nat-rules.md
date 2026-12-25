# Proposal: filter, NAT, shaping and exclusion rules that read true

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `filter-and-nat-rules` — maintainer-originated: a test can rely on what a filter, NAT, shaping or exclusion rule says, and can write back the list it read, on every family, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

The accepted proposal `docs/proposals/2026-12-24-driver-rules.md` makes every read true and complete.
Below, "driver rules P4" means item P4 of that document. Its `feat:` PR lands first.

Twelve gaps remain, eleven in the rule lists and one in the probe that tests them. Three examples:

- On a family with one rule table for all interfaces, `get_acl` lists only the driver's own rules. A
  hand-made rule that blocks the interface is not shown, and the read says that there is no filter.
- `get_outbound_rules` lists only the rules that carry the driver's name mark. A test cannot learn whether
  an uplink translates.
- Two rules that differ only in the application they match have the same key. The caller reads both, and may
  not write them back.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `AccessLists` on a family with one rule table | extend, with one defaulted field |
| P2 | `AccessLists`: neighbour discovery, and the order of two address families | extend |
| P3 | `unreported_matches`: its words, its place in the keys, `PortMapping` | extend, with one defaulted field |
| P4 | VPN exclusions: unreported conditions and order | extend, with one defaulted field |
| P5 | Outbound NAT rules: every rule, every uplink, exemptions, a new key | extend |
| P6 | The `"any"` uplink is read, never derived | extend |
| P7 | Several addresses per side in `L3Rule` | deprecate |
| P8 | A DSCP match in `TrafficMatch` | extend |
| P9 | The scope of a shaping limit | defaulted field |
| P10 | An overlay role with no hub | extend |
| P11 | `accept` between two zones | extend |
| P12 | A probe of a host name that does not resolve | extend |

Line numbers and quoted sentences are those of `main` before the `feat:` PR of the driver rules. Where that
PR rewrites a quoted sentence first, the change here applies to its new text.

## Items

### P1 — capability protocol `AccessLists`: a family with one rule table

- **Item**: P1, capability protocol `AccessLists` (`set_acl`, `get_acl`), model `SwitchAclRule`.
- **Need**: two router families hold no list per interface. All rules sit in one table, and each rule names
  the interfaces it applies to, or none. Their drivers list only the rules they made.

  *Wrong result today*: someone adds a rule that drops all traffic entering an interface. `get_acl` for that
  interface returns `[]`. The docstring says "A binding with no filter reads back empty", so the test
  concludes that nothing is filtered.

  A rule that names no interface needs care. It filters this interface and every other one. If `set_acl`
  removed it, the other interfaces would lose a filter. If `set_acl` ignored it, the caller would not see
  what decides the traffic.
- **Proposed design**: one field on `SwitchAclRule`, last and keyword-only:

  ```python
  beyond_binding: bool = field(default=False, kw_only=True)  # the rule filters other bindings too
  ```

  *Which rules are in the list of an interface.*

  | The rule names | In the list of the interface | `beyond_binding` | `set_acl` |
  | --- | --- | --- | --- |
  | only this interface, on the side of *direction* | yes, whoever made it | `False` | replaces and removes it |
  | no interface | yes, in both directions | `True` | never changes it |
  | this interface together with others | yes | `True` | never changes it |
  | an interface on each side | no; it belongs to `FirewallZones` | – | leaves it as held |
  | only another interface | no; it belongs to that binding | – | leaves it as held |

  *Why a field and not a word in `unreported_matches`.* That tuple says that a rule is **narrower** than its
  fields. A rule for every interface is **wider** than the binding. One tuple for both would have two
  meanings, and `find_matching_deny` skips a rule with a non-empty tuple, so it would skip a rule that does
  block. One rule can also need both: a rule for every interface that matches one application.

  *The write.* Added to `set_acl`:

  > On a family that holds the rules of all interfaces in one table, the list of an ``InterfaceBinding`` is
  > the rules that name its interface and no other, whoever made them, and the rules that also filter other
  > bindings (``SwitchAclRule.beyond_binding``). This member replaces and removes the first kind. It never
  > changes, moves or removes the second kind: *rules* holds each of them, equal to the held rule, its state
  > included, and in the held order. A request that leaves one out, changes one or reorders them is refused
  > per value (``NotSupportedError``), naming the rule, and nothing is sent. A requested rule with
  > ``beyond_binding=True`` that equals no held one is refused per value: this member never creates one. The
  > other rules are written at the place the request gives them among these.
  >
  > An empty *rules* is refused in the same way while such a rule is held, since the read would not be
  > empty. To remove the binding's own filter, write the ``beyond_binding`` rules alone: every other rule of
  > the binding is removed, and no closing element is written.
  >
  > The closing element denies the traffic of this binding only. It stands behind the last rule of the
  > request.
  >
  > A rule that names an interface on each side is not part of the list (``FirewallZones``) and stays as
  > held. The binding's own rules and the closing element stand ahead of every such rule that applies to the
  > binding. Where such a rule stands ahead of a ``beyond_binding`` rule, it would decide before the rules the
  > request places behind that one. The closing element then stands ahead of it, provided that every rule of
  > the request from there on has ``RuleAction.DENY``: the same traffic is dropped. Otherwise the write is
  > refused per value, naming the rule that stands in the way.

  So no call loses such a rule, none widens it to more traffic, and none narrows it for another interface.

  *The read.* Added to `get_acl`:

  > On a family that holds the rules of all interfaces in one table, the read reports every rule that names
  > the binding's interface and no other, whoever made it, and every rule that names no interface, or names
  > this one together with others, with ``beyond_binding=True``. A rule that names an interface on each side
  > is not reported: it decides the traffic between those two, and ``FirewallZones`` reads it. A list that
  > holds ``beyond_binding`` rules only means that the binding has no filter of its own; no allow rule is
  > appended to it.
  >
  > Where the binding has rules of its own and no closing element, and rules between two interfaces can
  > decide the traffic none of them matches, the allow rule that is appended names those rules in
  > ``unreported_matches``. Written back unchanged, it leaves the open end as held.

  *The field.* Added to `SwitchAclRule`:

  > ``beyond_binding`` says how far the rule reaches. ``True`` means that the device holds the rule once, in
  > a table that all interfaces share, and that it filters other bindings too; ``AccessLists.set_acl`` keeps
  > such a rule and never changes it. ``False`` means that the rule belongs to the binding it was read
  > through, or to a list bound to it as a whole. A family that binds lists reads ``False`` for every rule and
  > refuses ``True`` per value. It says nothing about who made the rule.

  A list that several bindings name (driver rules P6, item 2) stays `False`: the binding holds the whole
  list, and the driver states who shares it.

  *Management services.* On these families `ManagementBinding()` is a list of its own, for the whole device.
  Every rule of that list is reported with `beyond_binding=False`. Where such a rule names an interface, the
  interface is a word in *unreported_matches*: there it does narrow the rule.

  *Errors* (driver rules P7): every refusal above is about a value this family cannot do, so
  `NotSupportedError`. A held rule whose action or addresses the record cannot state makes the read raise the
  no-acknowledgement error, and so does a non-empty write. An empty list is refused if that rule reaches
  other bindings, and removes it if it does not.

  *What it means for the text on marks.* Driver rules P6, item 1, unbinds a list and leaves it on the
  device. These two families have no list to unbind: a rule left out is deleted, also one made by hand. The
  way back is to write the list that was read. The sentence about "objects that carry the driver's name
  mark" (`access_lists.py:62`) gets the addition "On a family with one rule table the mark plays no part."

  *Example.* The device holds "deny telnet" for every interface, and one hand-made rule on this interface.

  ```python
  every_interface = SwitchAclRule(
      RuleAction.DENY, RuleProtocol.TCP, dst_port="23", dst_ports=(PortRange(23, 23),),
      beyond_binding=True,
  )
  by_hand = SwitchAclRule(RuleAction.DENY, src_cidr="192.0.2.0/24")
  held = [every_interface, by_hand]

  accepted = [every_interface]                 # removes by_hand; the binding has no filter of its own
  also_accepted = [by_hand, every_interface]   # moves by_hand ahead
  refused = [by_hand]                          # leaves the shared rule out: NotSupportedError
  refused_too: list[SwitchAclRule] = []        # the same
  ```
- **Mechanism**: `extend`
  The promise of two members changes. The new field is a defaulted one (rung 3). A driver-only change does
  not fit: the caller must know which rules it has to send back.
- **Placement**: promote.
- **Affected**: `AccessLists` is new in 0.14.0, so no released behaviour changes. `SwitchAclRule` is released;
  the field has a default. `SwitchAcl` drivers fill `False` by the default. Drivers of the two one-table
  families change. *Migration line for driver authors*: "a family with one rule table lists every rule that
  applies to the interface, marks a rule that reaches other bindings with `beyond_binding=True`, and refuses
  a write that leaves one out."
- **Neutrality evidence**:

  | Family | What it holds | Source |
  | --- | --- | --- |
  | FortiOS | One policy table. A policy names lists of incoming and outgoing interfaces (`set srcintf <name1>, <name2>, ...`, `set dstintf …`) | FortiOS 7.2 CLI Reference, `config firewall policy` |
  | RouterOS | One filter table. `in-interface`, `out-interface` and their list forms are optional matchers | RouterOS manual, IP firewall filter |
  | IOS XE, Comware, VRP, Junos, SR OS, OneOS6 | Lists or filters bound to an interface: `beyond_binding` is always `False` | driver rules P6, evidence |

  Device checks: on FortiOS, that a policy can name `any` on one side and what it then matches; on both, that
  a rule can be placed between two held rules without rewriting either.

### P2 — capability protocol `AccessLists`: neighbour discovery, and the order of two address families

- **Item**: P2, capability protocol `AccessLists` (`set_acl`, `get_acl`), text only.
- **Need**: two questions have no answer in the text.

  *Neighbour discovery.* A non-empty list is "closed in each address family the binding filters by the
  driver's own deny-all closing element" (`access_lists.py:59-60`). IPv6 finds its neighbours with ICMPv6. At
  least one operating system lets that traffic through at the end of its own lists, and an explicit deny
  comes before that. *Wrong result today*: a test binds one IPv6 rule, the closing deny stops neighbour
  discovery, and all IPv6 on the interface fails. The test blames the rule. Another driver could let this
  traffic through in silence, and then the same test passes.

  *Order.* The request is one list. Some devices hold an IPv4 list and an IPv6 list, with no order between
  them. A request that puts an IPv6 rule before an IPv4 rule does not read back in that order.
- **Proposed design**: added to `set_acl`, after the sentence on the closing element:

  > The closing element denies IPv6 neighbour discovery as well. A caller whose list filters IPv6 and needs
  > neighbours lists a rule that allows it (``RuleProtocol.ICMP6``). A driver adds no such rule of its own.
  >
  > Where the device holds one list per address family, only the order inside each family is held. The order
  > between the two decides no packet, so any order is accepted, and ``get_acl`` returns the IPv4 rules first.

  A test that needs neighbours writes:

  ```python
  rules = [
      SwitchAclRule(RuleAction.ALLOW, RuleProtocol.ICMP6),
      SwitchAclRule(RuleAction.ALLOW, src_cidr="2001:db8:1::/64"),
  ]
  ```

  A held implicit permit behind an explicit deny-all matches nothing, so leaving it out of the read is true.
  Where a hand-made IPv6 list has no deny-all of its own, the implicit permit does match. That part of the
  list is then open, and driver rules P6, item 6, applies: the appended allow rule names it, with
  `RuleProtocol.ICMP6` and the ICMPv6 types as words in *unreported_matches*.
- **Mechanism**: `extend`
  The text of the contract decides what a list lets through, so a driver docstring is not enough.
- **Placement**: promote.
- **Affected**: `AccessLists` only, new in 0.14.0. *Migration line*: "the closing deny covers neighbour
  discovery; a driver that let it through stops doing so."
- **Neutrality evidence**:

  | Family | Neighbour discovery at the end of an IPv6 list | Source |
  | --- | --- | --- |
  | IOS XE | Every IPv6 list has `permit icmp any any nd-na`, `permit icmp any any nd-ns` and `deny ipv6 any any` "as its last match conditions" | Cisco IOS Security Command Reference, Commands M to R |
  | Junos | Dropped at the end of a filter | reference driver only |
  | Comware, VRP, SR OS, OneOS6, FortiOS, RouterOS | Not established | device check |

  One list per address family, with no order between the two: OneOS6, observed on a device.

  Device checks: on every family, that a list with the closing deny and no ICMPv6 rule stops neighbour
  discovery on the interface.

### P3 — the field `unreported_matches`: its words, its place in the keys, `PortMapping`

- **Item**: P3, the field *unreported_matches* of driver rules P4, item 2, on every record that has it; the
  key sentences of `ShapingRule`, `QosRule`, `UplinkSelectionRule`, `PortForwardRule`, `OneToOneNatRule` and
  `OneToManyNatRule`; model `PortMapping`.
- **Need**: four gaps in a field that has not been released.

  1. *Keys.* Driver rules P4 says that a rule given without the held rule's conditions "is another rule". The
     keys do not say so: "Its key is its match" (`models/sdwan_appliance.py:581`). *Wrong result*: a device
     holds one rule for application A and one for application B, both from any to any. Both are read, both
     have one key, and writing back what was read is refused.
  2. *Words.* The field holds "the device's own words". If a word names the condition only
     (`application`), the two rules above are still equal.
  3. *Protocols.* `RuleProtocol` has no member for GRE, ESP, OSPF and others. Reporting `ANY` alone is false.
     Raising makes the whole list unreadable, on interfaces where such rules are normal.
  4. *Later fields.* Driver rules P4 says of a condition that gets its own field: "each one added there leaves
     the tuple". A consumer that tests `unreported_matches == ()` would then take a narrow rule for a full
     one, without an error, after an upgrade.

  `PortMapping` has no such field. A mapping that applies to one source port, or at certain hours, reads as
  open to all.
- **Proposed design**: the text of the field, the same on every record that has it:

  > *unreported_matches* names each match condition that no field of the record states, in the device's own
  > words, with its value (``dscp=46``, not ``dscp``). The words are sorted, so two reads of one rule are
  > equal. The empty tuple means that the reported fields are the whole match. A protocol that
  > ``RuleProtocol`` has no member for reads ``RuleProtocol.ANY``, with the protocol in this field. When a
  > later release gives a condition a field of its own, its word also stays here for the deprecation period, 6
  > months, beside the new field.

  The last sentence replaces "each one added there leaves the tuple" in driver rules P4. During that period a
  writer may give the field, the word, or both; where they disagree, the call is a `ValueError`.

  *The protocol where a record is nested.* `FlowMatch` has no such field; the word stands on the
  `VpnExclusion` or `UplinkSelectionRule` around it. `NatInboundAllow` has none and no single rule to put it
  on, so the read raises. `PortMappingProtocol` has no `ANY`, so a mapping of another protocol raises too.

  *The keys*, each sentence replaced:

  | Record | Key today | Key proposed |
  | --- | --- | --- |
  | `ShapingRule` | its match | its match and *unreported_matches* |
  | `QosRule` | its selection | its selection and *unreported_matches* |
  | `UplinkSelectionRule` | `(scope, match)` | `(scope, match, unreported_matches)` |
  | `PortForwardRule` | `(protocol, public ports, uplink)` | `(protocol, public ports, uplink, unreported_matches)` |
  | a forward of `OneToManyNatRule` | the parent's key and `(protocol, public ports)` | the parent's key and `(protocol, public ports, unreported_matches)` |
  | `OneToOneNatRule`, `OneToManyNatRule` | `(public_ip, uplink)` | `(public_ip, uplink, unreported_matches)` |

  The same replacement is made in the members that repeat the key: `NatRules.set_one_to_one_rules`,
  `set_one_to_many_rules`, `set_port_forwarding_rules`, `TrafficShaping.set_shaping_rules` and
  `SdwanPolicyManager.set_uplink_selection`. The tuples are compared as sets of words. Two rules that are
  still equal are two entries of one key, and driver rules P3 applies.

  *`PortMapping`* gets the field, last:

  ```python
  unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)
  ```

  Its key stays *name*. `Firewall.add_port_mapping` refuses a mapping with a non-empty tuple per value
  (`NotSupportedError`): it creates a new mapping, and the words do not say how to build the condition.
- **Mechanism**: `extend`
  The text of a field and of six keys changes; `PortMapping` gets a defaulted field (rung 3).
- **Placement**: promote.
- **Affected**: the field and the key sentences are new in 0.14.0. For 0.13.0 users: `PortMapping` reads a
  condition it used to hide. *Migration line for driver authors*: "pair rules by the key including
  `unreported_matches`; name the value in each word; sort the words."
- **Neutrality evidence**:

  | Case | Families with a page |
  | --- | --- |
  | Rules that differ only in an unreported condition | Prisma SD-WAN (`app_def_ids`), VeloCloud (`appid`, `classid`), FortiOS shaping policy (`application`, `users`, `groups`) |
  | A protocol outside `RuleProtocol` | IOS XE ("`eigrp`, `gre`, … or an integer in the range from 0 to 255"), Comware (`protocol`), VRP (`protocol-number`), SR OS (range 0 to 255), RouterOS (`protocol`) |
  | Further conditions on a port forward | OpenWrt (`src_mac`, `src_port`, `start_time`, `weekdays` of a redirect), RouterOS (`src-port`, `src-mac-address`, `time` of a NAT rule) |

  Not established by page: other protocols on Junos, OneOS6 and FortiOS. A family without the case fills the
  empty tuple and sees no change.

### P4 — model `VpnExclusion` and `SiteToSiteVpn`: unreported conditions and order

- **Item**: P4, model `VpnExclusion`; capability protocol `SiteToSiteVpn` (`get_vpn_exclusions`,
  `set_vpn_exclusions`).
- **Need**: driver rules P4 gives *unreported_matches* to twelve records and misses this one.

  *Wrong results today*: a device sends the traffic of one LAN port outside the overlay. One driver reports
  the exclusion as if it applied to every port. Others return `[]`, although the docstring says "Empty list
  when every flow is eligible for overlay routing" (`site_to_site_vpn.py:258-259`).

  The text also calls the list a "rule set" and gives no order. Since each exclusion has its own exit, order
  matters: `198.51.100.0/24` by one uplink and `198.51.100.0/28` by another overlap. The first match decides,
  and a driver that ignores the order sends traffic out of the wrong uplink.
- **Proposed design**: the field, last on `VpnExclusion`, with the text of P3:

  ```python
  unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)
  ```

  The key becomes `(match, unreported_matches)`, in the record and in the paragraph "*The key*" of
  `set_vpn_exclusions`.

  Added to `get_vpn_exclusions`:

  > The list is in evaluation order; the first match decides. A family that gives its exclusions no order
  > says so in its docstring. An exclusion with a condition the match does not state, the LAN interface it
  > applies to included, is reported with that condition in ``VpnExclusion.unreported_matches``.
  > ``form="legacy"`` has no place for it and raises the no-acknowledgement error, naming the exclusion.

  In `set_vpn_exclusions`:

  - "Replace the overlay-exclusion rule set with *rules*." becomes "Replace the ordered list of overlay
    exclusions with *rules*." "As-found overlay-exclusion rule set" becomes "as-found list of overlay
    exclusions".
  - Added: "The position is not part of the key. A request that holds the same exclusions in another order is
    sent."
  - Removed, since the read now reports these rules: "A successful write leaves vendor rule kinds outside
    this contract (e.g. application-based exclusions) unchanged." and ", the vendor rule kinds outside this
    contract included".

  A `FlowMatch` entry in a write states no conditions. It is the exclusion with that match and the empty
  tuple.

  *What a released caller notices.* `set_vpn_exclusions([])` now also removes an application-based exclusion,
  because the read reports it. This is the change driver rules P4 makes to every list.
- **Mechanism**: `extend`
  The order and the reach of a list are promises; the field is a defaulted one (rung 3).
- **Placement**: promote.
- **Affected**: `VpnExclusion` is new in 0.14.0. The two members are released. *Migration lines*: for tests,
  "0.13.0 left application-based exclusions alone; read the list with `form="current"` first, and write back
  what must stay"; "`get_vpn_exclusions()` raises where an exclusion holds a condition `FlowMatch` cannot
  state; pass `form="current"`". For driver authors, "send a reorder; report conditions in
  `unreported_matches`".
- **Neutrality evidence**:

  | Family | Conditions the match does not state | Order |
  | --- | --- | --- |
  | FortiOS policy routes (FortiGate) | `input-device`, `input-device-negate`, `tos`, `tos-mask` (CLI Reference, `config router policy`) | evaluated in order (reference driver) |
  | Prisma SD-WAN | `app_def_ids`, `user_or_group`, `service_context` (API, network policy rule) | `order_number` (same page) |
  | VeloCloud | `appid`, `dscp`, `hostname`, `svlan`, `sInterface` (API, match object) | not established |
  | Meraki MX | source `vlanId`, and a host name as destination (API, VPN exclusions) | not established |
  | IOS XE, Comware, VRP, Junos, OneOS6, FortiOS router | the LAN interface the rule is bound to (reference drivers) | first match (reference drivers) |

  A negated condition (`input-device-negate`) makes the read raise only where a reported field would be false.
  Here it is a word like any other.

  Device checks: whether VeloCloud and Meraki MX evaluate exclusions in list order.

### P5 — capability protocol `NatRules`: every outbound rule

- **Item**: P5, capability protocol `NatRules` (`set_outbound_rules`, `get_outbound_rules`), model
  `OutboundNatRule`.
- **Need**: "A rule without the mark is neither listed nor changed, whoever created it" (`nat_rules.py:201-202`
  and `:224-225`), and "The empty list means this member holds no rule, not that nothing is translated."

  *Wrong result today*: an uplink translates by a rule made during installation. `get_outbound_rules` returns
  `[]`. A test that wants to know whether traffic leaves translated gets no answer. A test that writes its own
  rule adds a second one beside the first, and which of them decides is unknown.

  Once every rule is listed, the record cannot state three ordinary ones:

  - two source networks on one uplink, since the key is the uplink alone;
  - a rule that names no uplink and so applies whatever interface the traffic leaves by;
  - a rule that leaves traffic untranslated. The usual case is traffic into a tunnel, which would not reach the
    other site with a translated source.

  The last two would make the read raise, and one such rule would block the whole list.
- **Proposed design**: the record gets a wider *uplink* and two new fields. With *unreported_matches* of the
  driver rules it reads:

  ```python
  @dataclass(frozen=True)
  class OutboundNatRule:
      uplink: str | None  # the WAN interface traffic leaves through; None = every uplink
      source_cidrs: tuple[str, ...] = ()  # inside sources matched; () = every inside source
      translated_address: str | None = None  # None = the uplink's own address; else one address
      enabled: bool = field(default=True, kw_only=True)
      destination_cidrs: tuple[str, ...] = field(default=(), kw_only=True)  # () = every destination
      leaves_untranslated: bool = field(default=False, kw_only=True)  # exempt from translation
      unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)
  ```

  *The list.* The paragraph that starts "For a device whose outbound source translation is a table of rules."
  loses its sentences on the mark, in both members. In their place:

  > The list is every outbound source-NAT rule the device holds, whoever made it, in evaluation order; the
  > first match decides. A rule with ``uplink`` ``None`` takes part in the order of every uplink. Where the
  > device holds its rules per interface, only the order among the rules of one uplink is held; the order
  > between two uplinks decides no packet, and any is accepted. The empty list means that no rule translates
  > outbound traffic. The rules of the other lists are not part of it and stay as held: those
  > ``FirewallZones`` reads as a zone's masquerade, and those ``get_one_to_one_rules``,
  > ``get_one_to_many_rules`` and ``get_port_forwarding_rules`` report.

  Added to `set_outbound_rules`:

  > *rules* replaces the whole list. A held rule that *rules* leaves out is removed, also one made by hand.

  *Every uplink.* Added to `OutboundNatRule`:

  > *uplink* is ``None`` where the device's own rule names no interface that the traffic leaves through, so it
  > applies to every uplink. It is never derived from the uplinks a rule happens to cover. A family whose rules
  > always name an interface refuses ``None`` per value (``NotSupportedError``). ``""`` and ``"any"`` are a
  > caller error (``ValueError``).

  *uplink* stays required, so no caller asks for every uplink by leaving it out. In `set_outbound_rules`, "The
  rule's inside is every routed interface other than ``uplink``" gets the addition "; with ``None`` the rule is
  not limited by an interface".

  This is the form the other NAT records are moving to. Their `"any"` is released and becomes `None` at the end
  of its period (P6). This record is unreleased, so it starts with `None` and never knows `"any"`.

  *One device rule on several named uplinks* still reads as one `OutboundNatRule` for each uplink, whether the
  device names them one by one or through a list of interfaces. Reading it as `None` would be false: an uplink
  added later is not covered. A request that holds all of these rules keeps the device rule. A request that
  holds some of them narrows it to those.

  *Untranslated traffic.* Added to `OutboundNatRule`:

  > ``leaves_untranslated=True`` means that traffic the rule matches leaves with its own source address, and no
  > later rule translates it. *translated_address* has no meaning there: it reads ``None``, and a request that
  > gives both is a caller error (``ValueError``). Such a rule works only ahead of the rule it exempts from, so
  > a request lists it first. A family that has no such rule refuses ``True`` per value.

  The name uses the words of `UplinkTranslationState.UNTRANSLATED` ("it leaves untranslated"). A flag is
  enough: a rule translates or it does not. A special value in *translated_address* would mix a decision with
  an address.

  On some devices the exemption is not a rule of its own but a "deny" line in the access list of a translation
  rule. It then reads as a rule of its own, ahead of the rule it stands in. Such a line takes traffic out of
  one rule only, so a write puts it in the list of every later rule of that uplink, and these lines read back
  as one exemption. An exemption with no later rule has no list to stand in, and that family refuses it per
  value. Where a later rule could still translate the traffic, `leaves_untranslated=True` would be false: the
  read raises the no-acknowledgement error, naming the list.

  *Destination.* An exemption nearly always depends on the destination: "from this site to that site". Without
  a field, the destination would be a word in *unreported_matches*, which a write can keep and cannot create.
  The flag alone could then only exempt a whole source network. So the destination is a field too:

  > *destination_cidrs* limits the destinations the rule matches, the empty tuple meaning every destination. A
  > family that cannot match on a destination refuses a non-empty tuple per value.

  It applies to a translating rule as well. It belongs in 0.14.0 because it is part of the key: added later, it
  would change which rule a write replaces.

  *What can be written*: an exemption or a translation by source prefixes, destination prefixes and uplink.
  *What can only be read and kept*: one that also depends on a protocol, a port or the interface the traffic
  came in by. Those conditions are words in *unreported_matches*.

  *The key.* "One rule per uplink, keyed by ``uplink``; there is no ``"any"`` uplink." (`nat_rules.py:177-178`)
  becomes:

  > A rule is identified by ``(uplink, source_cidrs, destination_cidrs, unreported_matches)``, the prefixes
  > compared as sets and by value. ``None`` is an uplink value of its own: a rule for every uplink and a rule
  > that names one are two rules. Several rules may share an uplink.

  "One rule per uplink, keyed by *uplink*" in `OutboundNatRule`, ", one per uplink, in no particular order" in
  `get_outbound_rules`, and "reports the rules in no particular order" (`:197`) go the same way.

  *translated_address* and *leaves_untranslated* are what the rule does, not what it matches, so they are not
  part of the key. A device that holds two rules with one key and two outcomes holds two entries of one key
  (driver rules P3); the second never decides.

  *Example.* Traffic to the other site stays untranslated, one network has an address of its own, and the rest
  shares the uplink's address:

  ```python
  outbound = [
      OutboundNatRule("wan1", destination_cidrs=("198.51.100.0/24",), leaves_untranslated=True),
      OutboundNatRule("wan1", ("192.0.2.128/25",), "203.0.113.9"),
      OutboundNatRule("wan1"),
  ]
  every_uplink = [OutboundNatRule(None)]
  ```

  *One place per rule.* A device rule may fit both a zone's masquerade and this list. Driver rules P4, item 5,
  applies: the driver's docstring names the one member that reports it. Where only a mark tells the two
  apart, the unmarked rule is in this list.
- **Mechanism**: `extend`
  Both members and the record are unreleased, so the text and the type change without a period. No second read
  is added: a list of "all rules" beside a list of "my rules" would be two members with one concern.
- **Placement**: promote.
- **Affected**: `NatRules` outbound members and `OutboundNatRule`, new in 0.14.0; no 0.13.0 user is affected.
  The `GAPS.md` entry of 2026-12-05 on the family with two source-NAT modes stays open: in the per-policy
  mode both members are still refused. *Migration line for driver authors*: "list every outbound rule; the
  name mark no longer limits the list; pair by uplink, sources, destinations and `unreported_matches`; read a
  rule without an uplink as `None` and an exemption as `leaves_untranslated=True`, or refuse them per value."
- **Neutrality evidence**:

  | Family | A rule that names no uplink | An exemption | A destination in the rule |
  | --- | --- | --- | --- |
  | RouterOS (manual, IP firewall NAT) | yes: `out-interface` and `out-interface-list` are optional | action `accept`: "A packet is not passed to the next firewall rule" | `dst-address` |
  | FortiOS, router and FortiGate (7.2 CLI Reference, `config firewall central-snat-map`) | not established | `set nat disable`: "Disable source NAT" | `dst-addr` |
  | VRP (Configuration Guide VPN, IPSec; Command Reference, `nat outbound`) | no: set on an interface | the ACL rule "referenced by NAT needs to be set to deny" for the IPSec destination | in the ACL (2000 to 3999) |
  | IOS XE (IP Addressing Configuration Guide, NAT) | not established | a `deny` line in the list "Removes the traffic of the device from NAT"; also a bypass pool | in the list; not shown on the page read |
  | Comware (NAT Command Reference, `nat outbound`) | no: set on an interface | a deny line; its effect is not stated on the page read | in the ACL (2000 to 3999) |
  | Junos (security NAT pages) | not established | not found in the pages read | `match destination-address` |
  | OneOS6 | no: set on an interface (reference driver) | not established; the driver raises on a `deny` line | not established |
  | Prisma SD-WAN | not established; the driver selects its rules by a tag | not established | not established |
  | SR OS | refuses both members (reference driver) | – | – |

  Four families document an exemption and four a destination by page.

  Device checks: whether `dstintf` accepts `any` on FortiOS; on VRP, IOS XE and Comware, whether traffic that
  one rule's list denies is still offered to the next rule on the interface; on IOS XE, the evaluation order of
  several overload rules.

### P6 — models `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule`: the `"any"` uplink

- **Item**: P6, the field *uplink* of the three records.
- **Need**: some devices hold one entry per interface. Their drivers report `"any"` when an entry exists on
  every interface that translates at that moment.

  *Wrong result today*: a router has one uplink. A test writes a port forward for `wan1` and reads it back as
  `"any"`, which is another key. Later a second uplink is set up, and the same, untouched entry reads as
  `wan1`.
- **Proposed design**: added to *uplink* in the three records, after "``"any"`` in *uplink* is every uplink":

  > A read reports ``"any"`` only where the device's own entry names no uplink and so applies to every one. It
  > is never derived from the uplinks an entry happens to cover. An entry that names several uplinks reads as
  > one rule for each of them; a request that holds all of these keeps the entry, and one that holds some of
  > them narrows it to those.

  The existing sentence on a write stays and now covers these families: "a family that binds it to exactly one
  uplink refuses ``"any"`` per value". "Reads back" asks for the same: written `"any"` would read back as
  several named rules. Open point 4 gives the alternative.

  The announced change of `"any"` to `None` (`DEPRECATIONS.md`) is untouched. `None` will have this meaning,
  the one it has in `OutboundNatRule` from the start (P5).
- **Mechanism**: `extend`
  The value stays; when a read may give it is a promise of the contract.
- **Placement**: promote.
- **Affected**: released records. *What 0.13.0 users notice*: a rule that read `uplink="any"` reads as one rule
  per named uplink. On a family whose entries always name an uplink, a write with the default `"any"` is
  refused. *Migration lines*: for tests, "name the uplink in the rule, one rule per uplink; do not count
  entries by `uplink == "any"`"; for driver authors, "report the uplink the entry names".

  This is a change at once, by the first ground of "Change at once" in the driver rules: one read cannot give
  both values under one name, and the derived one is false as soon as an uplink is added.
- **Neutrality evidence**:

  | Family | What its driver does today | What the page says |
  | --- | --- | --- |
  | IOS XE, Comware | `"any"` where the entry is on every translating interface (driver code) | – |
  | VRP, OneOS6 | the same (driver docstrings) | – |
  | Meraki MX, 1:1 rules | `"any"` where the entry has no `uplink` | "The physical WAN interface on which the traffic will arrive"; what a missing value does is not stated |
  | the other families of the NAT lists | report what the entry names | – |

  Device check: on Meraki MX, on which uplinks a 1:1 rule without `uplink` works. Until it is answered,
  `"any"` is not shown to be true there: the read raises over such an entry, and a 1:1 rule with `"any"` is
  refused per value.

### P7 — model `L3Rule`: several addresses per side

- **Item**: P7, model `L3Rule`; operations `testoperations.pairs` (two readers) and
  `testoperations.segmentation.find_matching_deny`.
- **Need**: *src_cidr* and *dst_cidr* hold one address each. Several appliance families hold a list per side.
  By driver rules P4, item 4, "several values where the field holds one" makes the read raise.

  *Wrong result*: a firewall has twenty rules, and one of them names two source networks. The whole list can be
  neither read nor written.
- **Proposed design**: two fields beside the released ones, as the ports already have:

  ```python
  src_cidr: str | None = "any"  # deprecated: use src_cidrs
  dst_cidr: str | None = "any"  # deprecated: use dst_cidrs
  src_cidrs: tuple[str, ...] | None = field(default=None, kw_only=True)
  dst_cidrs: tuple[str, ...] | None = field(default=None, kw_only=True)
  ```

  The two released fields keep their position. In the docstring, "The CIDR fields take ``"any"`` when
  unconstrained." is replaced by:

  > The addresses have two forms each: ``src_cidrs`` and ``dst_cidrs``, tuples of prefixes (the empty tuple is
  > any address), and ``src_cidr`` and ``dst_cidr``, the released texts (``"any"`` or one prefix). A driver
  > fills the tuple, and the text too where it can state the same: a text is ``None`` where the side holds
  > several prefixes. Read the addresses with ``testoperations.pairs.l3_rule_src_cidrs`` and
  > ``l3_rule_dst_cidrs``; a rule built for a write member fills the tuple, and the text where it fits. The
  > order of the prefixes has no meaning: two sides are equal where they hold the same prefixes, compared by
  > value. A family that holds one address per side refuses several per value. A side that names something
  > other than an address (a domain name) reads ``()``, with that condition in ``unreported_matches``.
  >
  > Deprecated: *src_cidr* and *dst_cidr*; use *src_cidrs* and *dst_cidrs*, which default to ``()`` at
  > removal. Removal not before the first release 6 months after the release that deprecates it.

  *One announcement is withdrawn.* 0.13.0 announced that the two fields become `str | None`, "with ``None``
  meaning unconstrained" (`models/sdwan_appliance.py:110-113`; `DEPRECATIONS.md`, the row `L3Rule.src_cidr`,
  `dst_cidr`). That paragraph goes, since the fields themselves go. `None` now says that the text form is not
  filled. A rule with neither form filled still reads as any address, so a caller who already adopted the
  announced form is not broken.

  *A request.* Where the tuple is filled it counts, whatever the text says, as for the ports. A caller with
  several prefixes sets the text to `None`: a driver that reads only the text then fails, and does not write
  a rule for any address.

  *The readers*, in `testoperations.pairs`:

  ```python
  def _cidrs_of(typed: tuple[str, ...] | None, text: str | None) -> tuple[str, ...]:
      if typed is not None:
          return typed
      if text is None or text == "any":
          return ()
      return tuple(part.strip() for part in text.split(","))


  def l3_rule_src_cidrs(rule: L3Rule) -> tuple[str, ...]:
      """*rule*'s source prefixes (``()`` is any address): ``src_cidrs`` when filled, else
      ``src_cidr``."""
      return _cidrs_of(rule.src_cidrs, rule.src_cidr)


  def l3_rule_dst_cidrs(rule: L3Rule) -> tuple[str, ...]:
      """*rule*'s destination prefixes (``()`` is any address): ``dst_cidrs`` when filled, else
      ``dst_cidr``."""
      return _cidrs_of(rule.dst_cidrs, rule.dst_cidr)
  ```

  The comma split covers a released driver that passed the text of its device through.
  Both readers join `__all__`, and the test that lists the public readers.

  *`find_matching_deny`* keeps its signature. It compares the addresses like this:

  ```python
  def _by_value(cidr: str) -> IPv4Network | IPv6Network | str:
      try:
          return ip_network(cidr)
      except ValueError:
          return cidr


  def _covers(cidrs: tuple[str, ...], asked: str) -> bool:
      """Whether a side that holds *cidrs* names *asked*; ``"any"`` asks for the unrestricted side."""
      if asked == "any":
          return cidrs == ()
      return _by_value(asked) in {_by_value(cidr) for cidr in cidrs}
  ```

  Added to its docstring:

  > A rule with several addresses on a side matches where *src_cidr* and *dst_cidr* are each among them: it
  > blocks that pair as well. A rule whose ``unreported_matches`` is not empty is skipped, since it blocks a
  > part of the traffic only.

  | The rule | Asked for `192.0.2.0/25` as source | Result |
  | --- | --- | --- |
  | `src_cidrs=("192.0.2.0/25", "198.51.100.0/24")` | among them | found |
  | `src_cidrs=("192.0.2.0/24",)` | not named, only contained | not found, as today |
  | `src_cidrs=()` | not named | not found, as today |
  | the first, with `unreported_matches=("application=voip",)` | narrower | skipped |
  | the first, with `enabled=False` | held off | skipped, as today |

  The `feat:` PR adds a test for each row, and one for the released text form. That the operation ignores the
  ports of a rule is corrected in a `fix:` PR of its own.
- **Mechanism**: `deprecate`
  The released field holds one address, and a tuple cannot be put in it. Rung 3 alone would leave two fields
  with no statement of which one counts.
- **Placement**: promote.
- **Affected**: `L3Firewall` (inbound, outbound and VPN rules), `build_deny_rule` (fills both forms),
  `find_matching_deny`. *What 0.13.0 users notice*: `rule.src_cidr` can be `None`, only on a rule with several
  addresses. *Migration lines*: for tests, "read `testoperations.pairs.l3_rule_src_cidrs(rule)` in place of
  `rule.src_cidr`"; for driver authors, "fill `src_cidrs` and `dst_cidrs`; refuse several per value where the
  device holds one". `DEPRECATIONS.md`: the row on the two fields is replaced by one that names the new
  fields, with a new period.
- **Neutrality evidence**:

  | Family | Addresses per side | Source |
  | --- | --- | --- |
  | Meraki MX | `srcCidr`: "Comma-separated list of source IP address(es)"; `destCidr` also takes domain names | API, L3 firewall rules |
  | FortiGate | `set srcaddr <name1>, <name2>, ...`, and `dstaddr` | FortiOS 7.2 CLI Reference, `config firewall policy` |
  | Prisma SD-WAN | several prefix objects per side | reference driver |
  | Catalyst SD-WAN | the driver raises on several networks | reference driver |
  | VeloCloud | address groups; several plain prefixes not established | API, match object |

  Three of the five appliance families can fill the tuple with more than one address. The others fill it with
  one, and refuse more.

### P8 — `TrafficMatch`: a DSCP match

- **Item**: P8, the union `TrafficMatch`, model `ShapingRule`, operation
  `testoperations.pairs.shaping_rule_match`.
- **Need**: routers often classify traffic for shaping by its DSCP value. `TrafficMatch` has five kinds, and
  DSCP is not one of them. *Wrong result today*: such a rule is left out or makes the read raise, and a test
  of marking and priority cannot write one. After the driver rules it is reported with no match at all. The
  text does not say that this is allowed, and `shaping_rule_match` raises `ValueError` on it.
- **Proposed design**: a sixth kind:

  ```python
  @dataclass(frozen=True)
  class DscpMatch:
      """Traffic that carries one DSCP value, 0 to 63, on arrival."""

      dscp: int


  TrafficMatch = ApplicationMatch | CategoryMatch | HostMatch | PortMatch | IpRangeMatch | DscpMatch
  """What an L7 or shaping rule selects: one of the six match kinds."""
  ```

  A value outside 0 to 63 is a `ValueError`. The released pair *match_type* / *value* has no spelling for this
  kind: both are `None`. `L7MatchType` gets no member, since it goes at the end of its period. A family that
  cannot classify on DSCP refuses the kind per value, in `L7Firewall` as in `TrafficShaping`.

  Added to `ShapingRule`:

  > ``DscpMatch`` states a rule whose only condition is one DSCP value. A rule that matches several values, or
  > one address family only, names the condition in ``unreported_matches``. On a read, *match* and the released
  > pair are all ``None`` where the rule's only conditions are in ``unreported_matches``. In a write, a rule
  > with no match and no such word is a caller error (``ValueError``).

  The reader returns `None` for that case, and only for that case:

  ```python
  def shaping_rule_match(rule: ShapingRule) -> TrafficMatch | None:
      """What *rule* selects; ``None`` where all its conditions are in ``unreported_matches``."""
      if rule.unreported_matches and rule.match is None and rule.match_type is None:
          return None
      return _match_of("ShapingRule", rule.match, rule.match_type, rule.value)
  ```

  `l7_rule_match` and the text of `L7Rule` change in the same way.
- **Mechanism**: `extend`
  A union gets a member. A defaulted field `dscp` beside *match* would allow a rule with two matches.
- **Placement**: promote.
- **Affected**: `TrafficMatch` and the two readers are new in 0.14.0, so nothing released changes. After the
  release a new kind would break every caller that handles each kind, so it belongs before it. *Migration line
  for driver authors*: "map a class on one DSCP value to `DscpMatch`, or refuse the kind per value."
- **Neutrality evidence**:

  | Family | A class on DSCP | Source |
  | --- | --- | --- |
  | Comware | `dscp dscp-value&<1-8>` | QoS Command Reference, `if-match` |
  | VRP | `if-match [ ipv6 ] dscp dscp-value &<1-8>` | Command Reference, 22.1.18 |
  | IOS XE | `match ip dscp` | QoS Command Reference |
  | OneOS6 | `match ip dscp <value1> [<value2>]…[<value8>]`, both address families | OneOS6 Data Book, 10.1.2.1.5 |
  | VeloCloud | `dscp` in the match object | API |
  | Prisma SD-WAN | `dscp` in the policy rule | API |
  | FortiGate | `set tos`, `set tos-mask`: one DSCP value only where the mask covers the six DSCP bits | FortiOS 7.2 CLI Reference, `config firewall shaping-policy` |
  | Junos, SR OS, RouterOS, FortiOS router, Meraki MX, Catalyst SD-WAN | Not established | to look up, else refused per value |

  Seven of the thirteen shaping families hold it by page.

### P9 — model `ShapingRule`: the scope of a limit

- **Item**: P9, model `ShapingRule`.
- **Need**: "``bandwidth_limit_kbps`` caps the class" (`models/sdwan_appliance.py:540`). On one family the
  limit applies to each client. *Wrong result today*: a test writes 10 000 kbps and expects the class to stay
  under it. Ten clients together use 100 000 kbps. The device is correct, and the test fails. Another family
  holds both kinds, and its driver reports only one. `GAPS.md` records the question since 2026-12-04.
- **Proposed design**:

  ```python
  class LimitScope(StrEnum):
      """What one ``ShapingRule.bandwidth_limit_kbps`` is shared by."""

      CLASS = "class"  # all traffic the rule matches, together
      CLIENT = "client"  # each client on its own
  ```

  ```python
  limit_scope: LimitScope = field(default=LimitScope.CLASS, kw_only=True)
  ```

  "``bandwidth_limit_kbps`` caps the class (``None`` = uncapped)" becomes:

  > ``bandwidth_limit_kbps`` caps the traffic the rule matches (``None`` = uncapped), and *limit_scope* says
  > whether all of it shares the limit (``LimitScope.CLASS``) or each client has the limit for itself
  > (``LimitScope.CLIENT``). A family refuses per value a limit with a scope it does not hold. Without a limit
  > the scope reads ``CLASS``, and ``CLIENT`` in a request is a caller error (``ValueError``). A held rule with
  > a limit of each scope makes the read raise.

  The enum has no cannot-tell member: a driver that does not know the scope of its limit cannot state the
  limit either.
- **Mechanism**: `defaulted field`
  A driver-only sentence does not fit: the same number would keep two meanings.
- **Placement**: promote.
- **Affected**: a released record. *What 0.13.0 users notice*: on the family with a limit per client only, a
  rule with a limit and no scope is refused, since the default means the class. *Migration lines*: for tests,
  "on a family that limits each client, write `limit_scope=LimitScope.CLIENT`"; for driver authors, "fill
  `limit_scope`; refuse the scope the device does not hold". The refusal comes at once, without a period: the
  released text already said "caps the class", and the device does not do that.

  The `GAPS.md` entry of 2026-12-04 loses its part on the `ShapingRule` limit.
- **Neutrality evidence**:

  | Family | Scope | Source |
  | --- | --- | --- |
  | Meraki MX | `CLIENT` only: `perClientBandwidthLimits` | API, traffic-shaping rules |
  | FortiGate | both: `traffic-shaper`, and `per-ip-shaper` ("Per-IP traffic shaper to apply with this policy") | FortiOS 7.2 CLI Reference, `config firewall shaping-policy` |
  | the other 11 shaping families | `CLASS`, or no limit | reference drivers |

  Device check: on FortiGate, whether the per-IP shaper counts the source address only.

### P10 — capability protocol `SiteToSiteVpn`: a role with no hub

- **Item**: P10, capability protocol `SiteToSiteVpn` (`set_vpn_config`), text only.
- **Need**: "An empty hub list is accepted under every role." (`site_to_site_vpn.py:145-146`). On one family
  the role is not stored on its own: the read finds it from the hub entries. *Wrong result today*: a test
  writes a spoke with no hub, the call succeeds, and the read cannot say "spoke". This breaks "Reads back".
- **Proposed design**: the sentence is replaced by:

  > An empty hub list is accepted under every role that then reads back; otherwise it is refused per value
  > (``NotSupportedError``), naming the role.
- **Mechanism**: `extend`
- **Placement**: promote.
- **Affected**: the sentence was added after 0.13.0. A driver that finds the role from the hub entries refuses
  the combination. *Migration line for driver authors*: "refuse an empty hub list under a role that needs a
  hub entry to read back."
- **Neutrality evidence**:

  | Family | The role with no hub entry | Source |
  | --- | --- | --- |
  | IOS XE | `SPOKE` is read from the hub entries | reference driver |
  | the others | not established | each driver states it |

  Device check: on IOS XE, that no other line of the tunnel says that it is a spoke.

### P11 — capability protocol `FirewallZones`: `accept` means every protocol

- **Item**: P11, capability protocol `FirewallZones` (`set_forwarding`, `list_forwarding`), model `ZonePolicy`.
- **Need**: "*action* is one of ``"accept"``, ``"drop"``, ``"reject"``." (`firewall_zones.py:216`). The text
  does not say for which protocols. *Wrong result today*: a test accepts traffic between two zones and sends a
  tunnel through. On most families GRE and ESP pass. On one the driver accepts TCP, UDP and ICMP only, and the
  rest is dropped. `list_forwarding` says `ACCEPT` on both.
- **Proposed design**: added to `set_forwarding`, after the sentence on *action*:

  > ``ACCEPT`` lets the traffic from *src_zone* to *dst_zone* pass whatever its protocol, never a selection of
  > protocols. A family that cannot accept every protocol refuses ``ACCEPT`` per value (``NotSupportedError``),
  > naming the protocols it can accept, before anything is sent. The driver's docstring states whether the
  > replies to accepted traffic pass without a policy for the opposite direction.

  `list_forwarding` gets:

  > ``ACCEPT`` is reported only for a pair that accepts every protocol. A pair that accepts some and drops the
  > rest is neither ``ACCEPT`` nor ``DROP``: the read raises the no-acknowledgement error, naming the pair.

  `ZonePolicy` gets: "``DefaultAction.ACCEPT`` covers every protocol (``FirewallZones.set_forwarding``)."

  *The family that takes three protocols today.*

  - *Write.* Its pages offer a form for the rest: a last class for everything no other class matches, with a
    pass action. The driver writes that form beside the three inspected protocols. If a device check shows that
    it does not cover every protocol, the driver refuses `ACCEPT`.
  - *Read of a held pair* that accepts the three protocols only, one an earlier driver wrote included: the read
    raises, as above.
  - *Write over that pair*: `set_forwarding` raises the same error and sends nothing (driver rules P7). The way
    out is `remove_forwarding` for the pair, then `set_forwarding`.
- **Mechanism**: `extend`
  The meaning of a released value is stated; no signature changes.
- **Placement**: promote.
- **Affected**: released members. *What 0.13.0 users notice*: on the family with three protocols, `accept`
  passes more traffic than before, and a pair written earlier has to be removed once and written again. Other
  families do not change. *Migration lines*: for tests, "`accept` between two zones passes every protocol; to
  test a selection, use the rule members"; for driver authors, "write a form that accepts every protocol, or
  refuse `ACCEPT` per value". The change comes at once: one value cannot mean both, and the old meaning was
  never stated.
- **Neutrality evidence**: eight of the thirteen reference drivers write a zone pair.

  | Family | `accept` between two zones | Source |
  | --- | --- | --- |
  | IOS XE | Driver: TCP, UDP and ICMP inspected, the rest dropped. Page: class-default is for packets that match no "user-defined classes", and "you can configure only drop action or pass action" | reference driver; Zone-Based Policy Firewall guide |
  | FortiOS | A policy with service `ALL` | reference driver |
  | Junos | A policy with `application any` | reference driver |
  | Comware | A permit-everything list for IPv4 and one for IPv6 | reference driver |
  | VRP | The default of the interzone, `packet-filter default permit` | Command Reference, Security Commands |
  | OneOS6 | A rule without a filter: "If no filter has been configured, all traffic matches." | OneOS6 Data Book |
  | RouterOS (router) | A forward rule on the two interface lists, with no protocol | reference driver |
  | OpenWrt | A `forwarding` section, which has no protocol | reference driver |
  | SR OS, prplOS, RDK-B, FRITZ!OS, RouterOS (gateway) | Refuse the member | reference drivers |

  Replies on IOS XE: an inspected flow lets its replies through; for the pass action "a policy must exist for
  packets in each direction" (same guide).

  Device check: on IOS XE, that GRE and ESP pass with class-default set to pass.

### P12 — capability protocol `NetworkProbe`: a host name that does not resolve

- **Item**: P12, capability protocol `NetworkProbe` (`icmp_can_reach`, `tcp_can_connect`, `udp_can_reach`),
  text only. It stands in this proposal because it decides whether a test of a blocked path can be trusted.
- **Need**: "``False`` otherwise (no route, filtered, timed out)" (`network_probe.py:43-44`). *Wrong result
  today*: a test blocks a server and expects `False`. The server's name has a typing error, or the device's
  resolver is down. No echo is sent, a driver answers `False`, and the test passes without testing anything.
- **Proposed design**: added to `icmp_can_reach`:

  > *host* is an address or a host name. A name the device cannot resolve is not an unreachable host, since no
  > echo was sent: the call raises the rejection error, naming *host*, and never returns ``False``. A driver
  > tells the two apart by what the device reports, never by the absence of replies. A family whose output
  > does not show the difference refuses a host name per value and takes addresses only.

  *Which error* (driver rules P7). The call is well-formed and the family can do it, so it is no `ValueError`
  and no `NotSupportedError`. A name in the DNS is no object the device holds, so it is no `KeyError`. The
  device was asked and declined: a rejection. Output that is neither a result nor a message the driver knows
  stays the no-acknowledgement error. Both are errors, so neither can pass for a blocked path.

  *How a driver tells.* A ping that ran prints its statistics, or returns its rows, also when nothing answered.
  A name that did not resolve gives a message in their place. A driver that looks only at success or failure
  has to look at that message too.

  *The other two members* have the same defect. `tcp_can_connect` says "``False`` otherwise (connection
  refused, no route, filtered, timed out)", and `udp_can_reach` that a missing reply is `False`. Both get:

  > A host name the device cannot resolve raises, as ``icmp_can_reach`` states.

  *`testoperations`* needs no change. `probe_reachable` passes the error on. `await_reachability` says that
  "probe exceptions propagate (terminal, not retried)", and `wait_for_reachability` behaves the same, so a
  wait for a block no longer succeeds on a wrong name.
- **Mechanism**: `extend`
- **Placement**: promote.
- **Affected**: the three members are released in 0.13.0, where `False` covers this case. *What 0.13.0 users
  notice*: a probe with a name that does not resolve raises. A test that used `False` to show that a name does
  not resolve needs a resolver check instead. *Migration lines*: for tests, "expect an error, not `False`, for
  a name that does not resolve"; for driver authors, "raise the rejection error on the device's message; do
  not map every failed probe to `False`". The change comes at once: `False` cannot mean both, and the old
  answer let a test pass wrongly.
- **Neutrality evidence**: the eight router families have a reference driver for this capability.

  | Family | A host name in a ping | When it does not resolve |
  | --- | --- | --- |
  | IOS XE | accepted | By page: the device "returns an "%Unrecognized host or address, or protocol not running" message" (IPv6 Command Reference, `ping ipv6`) |
  | SR OS | "Destination IP address or DNS name" (MD-CLI Command Reference, `ping`) | message not established |
  | OneOS6 | `ping6 <hostname>`; the IPv4 form has "the target host" (Data Book) | message not established |
  | VRP, Junos, FortiOS, RouterOS | accepted (reference drivers) | message not established |
  | Comware | refused per value (reference driver) | cannot occur |

  Today the eight ping drivers raise the no-acknowledgement error where the output has no statistics or no
  rows. What the TCP and UDP forms report for an unknown name is not established. For TCP and UDP, Comware,
  VRP and OneOS6 refuse a host name per value; SR OS, FortiOS and RouterOS refuse the UDP probe, and FortiOS
  the TCP probe too.

  Device checks: the message for an unknown name on SR OS, OneOS6, VRP, Junos, FortiOS and RouterOS; that no
  family prints statistics with zero replies for such a name.

## Out of scope

- **Fields for more conditions** (a protocol or port on an outbound NAT rule; DSCP, TCP flags, ICMP type, a
  schedule, an interface on a filter rule). *unreported_matches* names them truthfully, and P3 makes a later
  field safe.
- **More members in `RuleProtocol`.** The sentence in P3 is needed in any case, for a protocol number.
- **Several addresses in `SwitchAclRule` and `FlowMatch`.** No case was found that makes a read raise there.
- **A limit per direction on a shaping rule.** Two families hold one. The field can come later; until then the
  read raises where the two differ, or the driver names the second one.
- **The ports in `find_matching_deny`.** A separate `fix:` PR before 0.14.0.
- **Extra policies on a zone pair.** `list_forwarding` raises and names the pair.
- **A key for `L3Rule`.** It has none and stays "keyed by the entry itself" ("Matched by key"), its two-form
  fields compared as the readers give them.

## Release and migration

- **All in 0.14.0**, after the `feat:` PR of the driver rules. The migration lines stand in each item.
- **New fields** are keyword-only with a default: `beyond_binding`, `unreported_matches` on two more records,
  `src_cidrs`, `dst_cidrs`, `limit_scope`, `destination_cidrs`, `leaves_untranslated`. A record built today
  still compiles.
- **Released results that change at once**: `"any"` as a derived uplink (P6), a limit without a scope on a
  family that limits each client (P9), exclusions with further conditions (P4), `accept` between two zones on
  one family (P11), a probe of a name that does not resolve (P12). They go in the changelog under *Changed*,
  each with its consumer action.
- **`GAPS.md`**: the entry of 2026-12-04 loses its part on the `ShapingRule` limit (P9). The entry of
  2026-12-05 on two source-NAT modes stays (P5).
- **`DEPRECATIONS.md`**: one row is replaced (P7). No other row changes.
- **Reference drivers** follow every item before the `feat:` PR merges.

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| "Public docstrings that define a mark today keep it." | driver rules P4, item 5 | P1, P5 | Two unreleased reads would be the only ones that hide a rule because of who made it |
| On the two one-table families the driver "removes its own marked rules only" | driver rules P6, evidence | P1 | The list now holds every rule of the interface, and a list write replaces what its read reports |
| "each one added there leaves the tuple" | driver rules P4, *Mechanism* | P3 | An old consumer would take a narrow rule for a full one |
| One outbound rule per uplink, and always a named one | `docs/proposals/2026-12-04-managed-router-scope.md`, P1, and its delta | P5 | A device holds several, and one that names no uplink; all of them are now listed |
| `None` means unconstrained in `L3Rule.src_cidr` and `dst_cidr` (announced) | `DEPRECATIONS.md`, the 0.13.0 row | P7 | The fields go, in favour of the tuples |
| `False` also covers a name that does not resolve | `NetworkProbe`, released | P12 | A test of a blocked path passes on a typing error |
| Vendor rule kinds outside the contract stay unchanged | `SiteToSiteVpn.set_vpn_exclusions` | P4 | The read reports them, so the list write covers them |

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor neutrality.** Each item has its table. A source that is a reference driver is named as such: it is
   a claim, not a page.
3. **Placement ladder.** Rung 3 where a field is enough (P9). Rung 5 where a promise, a key or a released field
   changes. No new member and no new capability.
4. **Correct home.** `testprotocols` for the records and texts, `testoperations` for the readers and
   `find_matching_deny`.
5. **Overlap with capability protocols.** Rules between two interfaces stay with `FirewallZones` (P1), and so
   does a zone's masquerade (P5). Each device rule is read in one place.
6. **Overlap with operations.** `find_matching_deny` and the pair readers are extended, not repeated.
7. **One consumer, and why now.** Maintainer-originated. Most of the text is unreleased and can still change
   without a period. *Corpus impact*: P1 to P3 and P5 reach the eight router families, P7 the five appliance
   families, P8 and P9 the thirteen shaping families, P11 the eight families that write a zone pair, P12 the
   eight router families. Every family can fill every new field, by a value or by its default, and refuses per
   value what it lacks. A value other than the default is held by 2 of 8 for `beyond_binding`, by 2 of 13 for
   `LimitScope.CLIENT`, by 7 of 13 for `DscpMatch`, by 3 of 5 for several addresses, and by 4 of 9 for an
   exemption, by page. A rule for every uplink is shown by page on one family only.
8. **Every write verifiable.** Each write named here has its paired read. P1, P5, P6 and P10 refuse what
   would not read back. The failure outcome of each list write stays as stated today.
9. **Precise types.** Two flags, one enum with two closed values, one record for DSCP. The tuples hold open
   values of one kind.
10. **Proportionality.** Eight fields, one enum, one record. No runtime code in `testprotocols`.
11. **Method grain.** No member gets a second concern. The window of a list replace is the same as before.
12. **Unambiguous members.** `beyond_binding` and *unreported_matches* are apart because one says "wider" and
    the other "narrower". `"any"`, a limit, an empty list, `accept` and `False` each get one meaning.

## Settled points

1. An outbound NAT rule may name no uplink: `None` is every uplink (P5).
2. An outbound NAT rule that exempts traffic from translation has a flag of its own, read and written (P5).
3. `find_matching_deny` and the ports: a separate `fix:` PR before 0.14.0 (P7).
4. `accept` between two zones means every protocol; a family that cannot do that refuses it (P11).
5. `icmp_can_reach` raises for a name that does not resolve (P12).

## Open points for the maintainer

| | Question | Written here as | Recommendation |
| --- | --- | --- | --- |
| 1 | P1: a rule that names this interface together with others | as a rule for every interface: kept, never changed | keep; `set_acl` would otherwise change another interface |
| 2 | P1: rules between two interfaces that decide what the binding's own rules leave open | the appended allow rule names them in *unreported_matches* | keep; a plain allow rule would be false |
| 3 | P1: such a rule stands ahead of a rule for every interface | refused, unless only denies follow | keep; the write would otherwise leave traffic open in silence |
| 4 | P6: a write of `"any"` where every entry names an uplink | refused per value | refuse; to accept it and read back one rule per uplink breaks "Reads back" |
| 5 | P5: the outbound list has an order | evaluation order | keep; an exemption has no meaning without it |
| 6 | P5: a destination on an outbound rule | a field, *destination_cidrs*, in the key | keep; without it the usual exemption cannot be written, and a later field would change the key |
| 7 | P7: a domain name as destination | `()` and a word in *unreported_matches* | keep; it follows driver rules P4, item 2 |
| 8 | P8: a shaping rule with several conditions, each of which `TrafficMatch` could state | not decided; only DSCP is settled | *match* `None` and every condition a word, so that no driver picks |
| 9 | P11: do the replies to accepted traffic pass without a policy for the opposite direction? | each driver states it | keep for 0.14.0; one meaning later, once more families are checked |
| 10 | P11: does `ACCEPT` as a zone's own default (`set_zone_defaults`, `add_zone`) also mean every protocol? | not stated | yes, with the same sentence |
| 11 | P12: the same sentence for `tcp_can_connect` and `udp_can_reach` | included | keep; the wrong answer is the same |
