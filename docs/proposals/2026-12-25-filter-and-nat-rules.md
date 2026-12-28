# Proposal: filter, NAT, shaping and exclusion rules that read true

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `filter-and-nat-rules` — maintainer-originated: a test can rely on what a filter, NAT, shaping or exclusion rule says, and can write back the list it read, on every family, before 0.14.0 |
| Round | 3 |
| Status | `accepted` |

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
  > refuses ``True`` per value. Which bindings share a bound list is read with ``get_bound_list``. The field
  > says nothing about who made the rule.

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
  | FortiSwitch 400, Omada SG3452P | Entries that name their ports. They implement the deprecated `SwitchAcl` today; this item applies when they adopt `AccessLists` | driver rules P6, evidence |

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
  > Where the device holds one list per address family, a rule belongs to the family that its addresses or its
  > protocol (``RuleProtocol.ICMP``, ``RuleProtocol.ICMP6``) name. The order between an IPv4 rule and an IPv6
  > rule decides no packet, so any is accepted. A rule that names neither family is written into both lists, at
  > its place among the rules of each.
  >
  > ``get_acl`` reports a rule that both lists hold once, where these shared rules stand in the same order in
  > both. Between two of them it returns the IPv4 rules first. Any other held rule that names neither family,
  > by its addresses or its protocol, is reported for its own list, with ``0.0.0.0/0`` or ``::/0`` as source.
  >
  > On every device, a protocol of one family with an address of the other is a caller error (``ValueError``),
  > and ``0.0.0.0/0`` and ``::/0`` only name the address family. Where the protocol or the other address names
  > it already, that side reads as any address (``"any"`` during the deprecation period). Where nothing else
  > names it, one such prefix is reported, as source: a rule written with it on both sides, or as destination
  > only, reads back with it as source and any address as destination. The spellings are one rule.

  Every request fits: one list always gives two lists in which the shared rules have the same order. So no
  valid request is refused here, and the request reads back, apart from the order that decides no packet.

  A rule that names its family by its protocol only reads the same from one list and from two:

  | Written | Held in one list | Held in the IPv6 list of two | Read, both |
  | --- | --- | --- | --- |
  | `ICMP6`, source `"any"` | ICMPv6, any source | ICMPv6, any source | `ICMP6`, source `"any"` |
  | `ICMP6`, source `"::/0"` | ICMPv6, any IPv6 source | ICMPv6, any source | `ICMP6`, source `"any"` |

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
  > months, beside the new field. Where the member says so, a rule also names here another rule, of this
  > list or another, that decides part of its traffic.

  The sentence on later fields replaces "each one added there leaves the tuple" in driver rules P4. During that period a
  writer may give the field, the word, or both; where they disagree, the call is a `ValueError`.

  *The protocol where a record is nested.* `FlowMatch` has no such field; the word stands on the
  `VpnExclusion` or `UplinkSelectionRule` around it. `NatInboundAllow` has none and no single rule to put it
  on, so the read raises. `PortMappingProtocol` has no `ANY`, so a mapping of another protocol raises too. Both
  cases get a `GAPS.md` entry.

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
  `set_vpn_exclusions`. The word by which two overlapping exclusions name each other (below) is not part of
  the key, and that paragraph says so.

  Added to `get_vpn_exclusions`:

  > The list is in evaluation order; the first match decides. A condition the match does not state is reported
  > in ``VpnExclusion.unreported_matches``. ``form="legacy"`` has no place for it and raises the
  > no-acknowledgement error, naming the exclusion.
  >
  > The LAN interfaces a write binds an exclusion to are the device's form of it and no condition. Only an
  > exclusion that does not apply on all of them names, as words, the interfaces it does apply on.
  >
  > On a family that does not evaluate its exclusions in list order, two held exclusions with different exits
  > and overlapping matches each name the other in ``unreported_matches``, by its match in the device's own
  > words: the list cannot say which of them decides. This word is not part of the key, so a request that gives
  > the pair back is paired by the matches and the other words.

  In `set_vpn_exclusions`:

  - "Replace the overlay-exclusion rule set with *rules*." becomes "Replace the ordered list of overlay
    exclusions with *rules*." "As-found overlay-exclusion rule set" becomes "as-found list of overlay
    exclusions".
  - Added: "The position is not part of the key. A request that holds the same exclusions in another order is
    sent."
  - Added:

    > A family that binds its exclusions to interfaces binds each new one to every LAN interface of the
    > overlay: those whose network the overlay advertises (``get_vpn_config``). An exclusion written with the
    > empty tuple therefore reads back with the empty tuple.
    >
    > A family that does not evaluate its exclusions in list order refuses per value a request in which two
    > exclusions with different exits overlap in their match, naming both, unless both are held and given back
    > as read. Where no such pair exists, the order decides no packet.

  - Removed, since the read now reports these rules: "A successful write leaves vendor rule kinds outside
    this contract (e.g. application-based exclusions) unchanged." and ", the vendor rule kinds outside this
    contract included".

  A `FlowMatch` entry in a write states no conditions. It is the exclusion with that match and the empty
  tuple.

  An interface that joins the LAN side later is not bound by itself. The exclusion then covers less than a
  write would, and the read says so.

  *What a released caller notices.* `set_vpn_exclusions([])` now also removes an application-based exclusion,
  because the read reports it. This is the change driver rules P4 makes to every list.
- **Mechanism**: `extend`
  The order and the reach of a list are promises; the field is a defaulted one (rung 3).
- **Placement**: promote.
- **Affected**: `VpnExclusion` is new in 0.14.0. The two members are released. *Migration lines*: for tests,
  "0.13.0 left application-based exclusions alone; read the list with `form="current"` first, and write back
  what must stay"; "`get_vpn_exclusions()` raises where an exclusion holds a condition `FlowMatch` cannot
  state; pass `form="current"`". For driver authors, "send a reorder, or refuse the overlap where the family
  has no list order; report conditions in `unreported_matches`, and a LAN interface only where others are left
  out".
- **Neutrality evidence**: the twelve families that implement `set_vpn_exclusions`.

  | Family | Conditions the match does not state | Order |
  | --- | --- | --- |
  | FortiOS policy routes (router and FortiGate) | `input-device`, `input-device-negate`, `tos`, `tos-mask` (CLI Reference, `config router policy`) | evaluated in order (reference driver) |
  | Prisma SD-WAN | `app_def_ids`, `user_or_group`, `service_context` (API, network policy rule) | `order_number` (same page) |
  | VeloCloud | `appid`, `dscp`, `hostname`, `svlan`, `sInterface` (API, match object) | not established |
  | Meraki MX | source `vlanId`, and a host name as destination (API, VPN exclusions) | not established |
  | IOS XE, Comware, VRP, Junos, OneOS6 | bound to a LAN interface: a word only where a LAN interface is left out (reference drivers) | first match (reference drivers) |
  | RouterOS (router) | none: an IPsec policy matches on `src-address`, `src-port`, `dst-address`, `dst-port` and `protocol` | "Policy order is important": "executed from top to bottom" (CLI Reference, `ip/ipsec/policy`) |
  | Catalyst SD-WAN | `appList` and `dscp` of a traffic-policy sequence (reference driver) | not established: by sequence number or by place in the list |

  A negated condition (`input-device-negate`) makes the read raise only where a reported field would be false.
  Here it is a word like any other.

  Device checks: whether VeloCloud, Meraki MX and Catalyst SD-WAN evaluate exclusions in list order.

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
      translated_address: str | None = None  # None = the uplink's own, if translated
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

  *The place among the rules of other lists.* Added to both members:

  > Where the device holds the rules of several members in one table, the first match decides there too. This
  > member writes its rules behind the source side of the 1:1 and 1:many mappings and ahead of every zone's
  > masquerade rule. A mapping ahead decides first for its own host, and a translating rule does not say so. In
  > every other case, a rule of this list that takes only what an earlier rule of another list leaves names
  > that rule in ``unreported_matches``. A request with ``leaves_untranslated=True`` is refused per value where
  > a mapping that stands ahead would translate traffic it exempts, naming the mapping.

  So the empty tuple means one thing on every family: nothing decides earlier, the mappings apart. A held
  exemption behind a masquerade rule reads with that rule's name. A test sees that it is not in full effect.
  The same exemption written without the word is a new rule, and stands ahead.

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
  holds some of them narrows it to those. A request that gives them places which one device rule cannot hold
  splits it into one device rule for each uplink, each with the settings of the held one.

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

  Writing several such lines takes several steps. Until the last one, some rules still translate the traffic,
  and the read cannot show it. Added to `set_outbound_rules`:

  > An exemption that the device holds as a line in several lists is written in one commit where the family has
  > one. Elsewhere the driver's docstring states the moment between the steps as a loss (``lossy:``), with its
  > source.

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
  several overload rules; on the families without one shared table, whether a 1:1 mapping decides before an
  exemption.

  One table for this list, the 1:1 mappings and the zones' masquerade: RouterOS (reference driver, which keeps
  the mappings first). IOS XE, Comware and VRP change the line of a rule in steps, not in one commit (reference
  drivers).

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
  the one it has in `OutboundNatRule` from the start (P5). These lists have no order, so an entry on several
  uplinks never has to be split.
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
  > any address), and ``src_cidr`` and ``dst_cidr``, the released texts (``"any"``, one prefix, or several
  > joined by commas). A driver fills both. ``None`` in a text reads as any address, as announced, so a side
  > that holds prefixes never has it. Read the addresses with ``testoperations.pairs.l3_rule_src_cidrs`` and
  > ``l3_rule_dst_cidrs``; a rule built for a write member fills both forms. The order of the prefixes has no
  > meaning: two sides are equal where they hold the same prefixes, compared by value. A family that holds one
  > address per side refuses several per value. A side that names something other than an address (a domain
  > name) reads ``()``, with that condition in ``unreported_matches``.
  >
  > Deprecated: *src_cidr* and *dst_cidr*; use *src_cidrs* and *dst_cidrs*, which default to ``()`` at
  > removal. Removal not before the first release 6 months after the release that deprecates it.

  *One announcement ends.* 0.13.0 announced that the two fields become `str | None`, "with ``None`` meaning
  unconstrained" (`models/sdwan_appliance.py:110-113`; `DEPRECATIONS.md`, the row `L3Rule.src_cidr`,
  `dst_cidr`). The fields now go instead of narrowing, so that paragraph is replaced. `None` keeps the
  announced meaning until then.

  *Why the text is filled.* A consumer or a driver that knows only the text must never take a rule for two
  networks for a rule for any address. With `None` it would: an allow rule for two networks would be written as
  an allow for everything. A comma list is no single prefix, so such a reader meets a value it has to handle or
  reject. The released port texts hold comma lists in the same way.

  *A request.* Where the tuple is filled it counts, whatever the text says, as for the ports.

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

  The comma split reads the text of a driver or a caller that does not fill the tuple yet.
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
  `find_matching_deny`. *What 0.13.0 users notice*: `rule.src_cidr` can be a comma list, only on a rule with
  several addresses, where the read raised or passed the device's text through. *Migration lines*: for tests,
  "read `testoperations.pairs.l3_rule_src_cidrs(rule)` in place of `rule.src_cidr`"; for driver authors, "fill
  `src_cidrs` and `dst_cidrs`; refuse several per value where the device holds one". `DEPRECATIONS.md`: the
  two fields leave the row they share with `UplinkStatus` and `NetworkAttachment`, which stays for those, and
  get a row of their own that names the new fields, with a new period.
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
      """Traffic that arrives with one of these DSCP values, each 0 to 63; at least one."""

      dscp: frozenset[int]


  TrafficMatch = ApplicationMatch | CategoryMatch | HostMatch | PortMatch | IpRangeMatch | DscpMatch
  """What an L7 or shaping rule selects: one of the six match kinds."""
  ```

  It is a plain frozen dataclass: the range stands in its docstring, and the record checks nothing itself. The
  write member raises the `ValueError` for an empty set or a value outside 0 to 63, before anything is sent.

  It holds a set because four families match several values in one class. With one value per record, such a
  class could be neither stated nor written, and widening a released record later would need a deprecation. A
  family that matches one value per rule refuses several per value, and one that matches by a value and a mask
  refuses a set the mask cannot express.

  The released pair *match_type* / *value* has no spelling for this
  kind: both are `None`. `L7MatchType` gets no member, since it goes at the end of its period. A family that
  cannot classify on DSCP refuses the kind per value. No page read shows an L7 firewall rule on DSCP, so every
  `L7Firewall` driver refuses it until one does.

  Added to `ShapingRule`:

  > ``DscpMatch`` states a rule whose only condition is the DSCP value. A rule that also matches one address
  > family only names that condition in ``unreported_matches``. A rule with several conditions that a match
  > kind could each state has *match* ``None`` and names every one of them there: no driver picks one. On a read, *match* and the released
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
  for driver authors*: "map a class on DSCP values to `DscpMatch`, or refuse the kind per value."
- **Neutrality evidence**:

  | Family | A class on DSCP | Source |
  | --- | --- | --- |
  | Comware | `dscp dscp-value&<1-8>` | QoS Command Reference, `if-match` |
  | VRP | `if-match [ ipv6 ] dscp dscp-value &<1-8>` | Command Reference, 22.1.18 |
  | IOS XE | `match ip dscp`: "Identifies one or more DSCP, AF, and CS value as a match criterion" | QoS Command Reference |
  | OneOS6 | `match ip dscp <value1> [<value2>]…[<value8>]`, both address families | OneOS6 Data Book, 10.1.2.1.5 |
  | VeloCloud | `dscp` in the match object | API |
  | Prisma SD-WAN | `dscp` in the policy rule | API |
  | FortiGate | `set tos`, `set tos-mask`: "zero bit positions are ignored", so a mask gives a set of values | FortiOS 7.2 CLI Reference, `config firewall shaping-policy` |
  | Junos, SR OS, RouterOS, FortiOS router, Meraki MX, Catalyst SD-WAN | Not established | to look up, else refused per value |

  Seven of the thirteen shaping families hold it by page; Comware, VRP, OneOS6 and IOS XE take several values.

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

  The `GAPS.md` entry of 2026-12-04 loses its part on the `ShapingRule` limit. A rule that holds a limit of
  each scope gets an entry of its own.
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

- **Item**: P11, capability protocol `FirewallZones` (`set_forwarding`, `list_forwarding`), model
  `ZonePolicy`; the value `ACCEPT` in `add_zone` and `set_zone_defaults`.
- **Need**: "*action* is one of ``"accept"``, ``"drop"``, ``"reject"``." (`firewall_zones.py:216`). The text
  does not say for which protocols. *Wrong result today*: a test accepts traffic between two zones and sends a
  tunnel through. On most families GRE and ESP pass. On one the driver accepts TCP, UDP and ICMP only, and the
  rest is dropped. `list_forwarding` says `ACCEPT` on both.
- **Proposed design**: added to `set_forwarding`, after the sentence on *action*:

  > ``ACCEPT`` lets the traffic from *src_zone* to *dst_zone* pass whatever its protocol, never a selection of
  > protocols. A family that cannot accept every protocol refuses ``ACCEPT`` per value (``NotSupportedError``),
  > naming the protocols it can accept, before anything is sent. It promises the traffic from *src_zone* to
  > *dst_zone* only. Replies are promised only where the pair from *dst_zone* to *src_zone* accepts too.

  A test that needs replies writes both pairs, and that works on every family. Some families let replies pass
  without the second pair; a test must not rely on it.

  `add_zone` and `set_zone_defaults` take the same value and get:

  > ``DefaultAction.ACCEPT`` covers every protocol, as in ``set_forwarding``. A family that cannot accept every
  > protocol there refuses it per value.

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
  test a selection, use the rule members; for replies, accept the opposite pair too"; for driver authors,
  "write a form that accepts every protocol, or refuse `ACCEPT` per value". The change comes at once: one
  value cannot mean both, and the old meaning was never stated.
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
- **A required *uplink* on the inbound NAT records.** Their released default `"any"` is refused where every
  entry names an uplink (P6). When `"any"` becomes `None`, *uplink* can become required, as in P5.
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
  2026-12-05 on two source-NAT modes stays (P5). Three entries are added for cases that still make a whole list
  unreadable: a 1:1 rule that allows a protocol outside `RuleProtocol` (P3), a port mapping of another protocol
  (P3), and a shaping rule with a limit of each scope (P9).
- **`DEPRECATIONS.md`**: one row is split, and its `L3Rule` part is replaced (P7). No other row changes.
- **Reference drivers** follow every item before the `feat:` PR merges, in the shape of
  `docs/archetypes/README.md`: each changed write checks the device's immediate response, raises on a
  rejection, requires the acknowledgement the device publishes, and reads nothing back.

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| "Public docstrings that define a mark today keep it." | driver rules P4, item 5 | P1, P5 | Two unreleased reads would be the only ones that hide a rule because of who made it |
| On the two one-table families the driver "removes its own marked rules only" | driver rules P6, evidence | P1 | The list now holds every rule of the interface, and a list write replaces what its read reports |
| "each one added there leaves the tuple" | driver rules P4, *Mechanism* | P3 | An old consumer would take a narrow rule for a full one |
| One outbound rule per uplink, and always a named one | `docs/proposals/2026-12-04-managed-router-scope.md`, P1, and its delta | P5 | A device holds several, and one that names no uplink; all of them are now listed |
| `L3Rule.src_cidr` and `dst_cidr` narrow to `str \| None` (announced) | `DEPRECATIONS.md`, the 0.13.0 row | P7 | The fields go, in favour of the tuples; `None` keeps its announced meaning until then |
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
8. **Every write verifiable.** Each write named here has its paired read. P1, P4, P5, P6 and P10 refuse what
   would not read back. The failure outcome of each list write stays as stated today.
9. **Precise types.** Two flags, one enum with two closed values, one record for DSCP with a set of numbers.
   The tuples hold open values of one kind.
10. **Proportionality.** Eight fields, one enum, one record. No runtime code in `testprotocols`.
11. **Method grain.** No member gets a second concern. The window of a list replace is the same as
    before; the steps of an exemption held in several lists are stated (P5).
12. **Unambiguous members.** `beyond_binding` and *unreported_matches* are apart because one says "wider" and
    the other "narrower". `"any"`, a limit, an empty list, `accept` and `False` each get one meaning.

## Settled points

1. An outbound NAT rule may name no uplink: `None` is every uplink (P5).
2. An outbound NAT rule that exempts traffic from translation has a flag of its own, read and written (P5).
3. `find_matching_deny` and the ports: a separate `fix:` PR before 0.14.0 (P7).
4. `accept` between two zones means every protocol; a family that cannot do that refuses it (P11).
5. `icmp_can_reach` raises for a name that does not resolve (P12).

## Open points for the maintainer

Accepted as recommended by the maintainer on 2026-12-26, all nine.

| | Question | Written here as | Recommendation |
| --- | --- | --- | --- |
| 1 | P1: a rule that names this interface together with others | as a rule for every interface: kept, never changed | keep; `set_acl` would otherwise change another interface |
| 2 | P1: rules between two interfaces that decide what the binding's own rules leave open | the appended allow rule names them in *unreported_matches* | keep; a plain allow rule would be false |
| 3 | P1: such a rule stands ahead of a rule for every interface | refused, unless only denies follow | keep; the write would otherwise leave traffic open in silence |
| 4 | P6: a write of `"any"` where every entry names an uplink | refused per value | refuse; to accept it and read back one rule per uplink breaks "Reads back" |
| 5 | P5: the outbound list has an order | evaluation order | keep; an exemption has no meaning without it |
| 6 | P5: a destination on an outbound rule | a field, *destination_cidrs*, in the key | keep; without it the usual exemption cannot be written, and a later field would change the key |
| 7 | P7: a domain name as destination | `()` and a word in *unreported_matches* | keep; it follows driver rules P4, item 2 |
| 8 | P8: a shaping rule with several conditions, each of which `TrafficMatch` could state | not decided at the review; written into P8 with the acceptance | *match* `None` and every condition a word, so that no driver picks |
| 9 | P12: the same sentence for `tcp_can_connect` and `udp_can_reach` | included | keep; the wrong answer is the same |

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P2) | Written into both lists and reported once where the shared rules have the same order; otherwise reported per list, with the address family named. No refusal is needed: one request always gives two lists that agree. "Any order is accepted" is limited to rules of different families. | P2 |
| C2 (P4) | The LAN interfaces a write binds to are stated, and are no condition. Only an exclusion that leaves one of them out has words. | P4 |
| C3 (P4) | Both families are in the table. The router family by page; the appliance family's conditions by reference driver, its order as a device check. One router family moves to the policy-route row: its driver binds no exclusion to an interface. | P4 Neutrality evidence |
| C4 (P4) | One meaning. A family without list order refuses two overlapping exclusions with different exits; held ones name each other. | P4 |
| C5 (P5) | The place is fixed: behind the mappings, ahead of a zone's masquerade. Any other place is readable in *unreported_matches*. An exemption a mapping would defeat is refused, naming it. | P5; P3 |
| C6 (P5) | One commit where the family has one, else a `lossy:` line with its source. | P5 |
| C7 (P7) | The text holds the prefixes joined by commas. `None` keeps the announced meaning, any address. The sentence "is not broken" is gone. | P7; "Decisions reopened" |
| C8 (P8) | A plain frozen dataclass; the write member raises. | P8 |
| C9 (P11) | Both parts. Replies are promised only where the opposite pair accepts too. `add_zone` and `set_zone_defaults` get the sentence on every protocol. Two open points are closed by this. | P11 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Both switch families are in the table. | P1 Neutrality evidence |
| N2 | A sentence points to `get_bound_list`. | P1 |
| N3 | The field comment is limited to a translating rule. | P5 |
| N4 | Split into one device rule for each uplink. The lists of P6 have no order. | P5; P6 |
| N5 | Recorded for the release that narrows `"any"`. | Out of scope |
| N6 | Three `GAPS.md` entries. | P3; P9; Release and migration |
| N7 | `DscpMatch.dscp` is a `frozenset[int]`. `L7Firewall` drivers refuse the kind: no page read shows it. | P8 |
| N8 | The row is split. With C7, `None` means any address in every record. | P7 |
| N9 | The driver shape is part of the sentence. | Release and migration |

## Round 3 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P2) | The prefix is limited to rules that name neither family. A second gap in the same text is closed: `::/0` beside `ICMP6` is the same rule as `"any"`, and reads `"any"` on a device with one list and on one with two. | P2 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | The sentence covers a rule of this list or another. | P3 |
| N2 | The word is the other exclusion's match. It is not part of the key. | P4 |
| N3 | A set the mask cannot express is refused per value. | P8 |

## Outcome

Decided by the maintainer on 2026-12-26, after the review of 8109fed, which accepted every item without a
condition.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-26 | the item as written |
| P2 | accepted | 2026-12-26 | notes N1, N2 and N3 of the review of 8109fed folded in: one `/0` prefix is reported, as source, where nothing else names the family; "any address" instead of the spelling; the caller error holds on every device |
| P3 | accepted | 2026-12-26 | note N4 folded in: the replaced sentence is named |
| P4 | accepted | 2026-12-26 | note N4 folded in: the word of an overlapping pair is not part of the key, said beside the key too |
| P5 | accepted | 2026-12-26 | the item as written |
| P6 | accepted | 2026-12-26 | the item as written |
| P7 | accepted | 2026-12-26 | the item as written |
| P8 | accepted | 2026-12-26 | open point 8 written into the text of `ShapingRule`: several conditions, *match* `None`, every condition a word |
| P9 | accepted | 2026-12-26 | the item as written |
| P10 | accepted | 2026-12-26 | the item as written |
| P11 | accepted | 2026-12-26 | the item as written |
| P12 | accepted | 2026-12-26 | the item as written |

The device checks in the evidence tables stay open checks of the reference drivers. The nine open points are
accepted as recommended.

## Design delta (2026-12-26)

New since acceptance, found while the contract was written; where a line differs from the text above, the line holds:

- P1, where the placement text stands: the places of the lines below are one named rule, "One rule table", in `docs/archetypes/README.md`. `set_acl`, `set_forwarding`, `add_zone` and `set_zone_defaults` cite it by name; `set_acl` also keeps the refusal and the ways out. What the maintainer decided on 2026-12-27 is in the next section, and holds over the accepted text.
- P1, the rules between two interfaces: "The binding's own rules and the closing element stand ahead of every such rule" would put an allow rule of the access list ahead of a rule between two zones that blocks. The driver-facing rule "Matched by key" (its placement part, accepted 2026-12-26) says that a block of either list goes ahead of an allow of the other. So the binding's own rules and the closing element stand ahead of each such rule that lets the binding's traffic through, and its allow rules stand behind each such rule that blocks it.
  - A list equal to what the read gives sends nothing, and its rules keep their places. Any other list is placed as a whole: every own rule in the request, one the binding already held included, follows the placement. So after a write that was sent, a block of either list goes ahead of an allow of the other.
  - The exception for the closing element (open point 3) stands. Any other order that cannot give the placement is refused per value, naming the rules in the way. Held pairs are not moved ("stays as held"), also where they share no traffic. The way out is `remove_forwarding` and then `set_forwarding`; for a zone's default it is `set_zone_defaults`. A rule the contract can neither remove nor set again is put right on the device.
  - A pair written by `FirewallZones.set_forwarding` follows the same placement: a pair that blocks goes ahead of every access-list rule and of every pair that accepts; a pair that accepts goes behind every access-list rule, the closing elements included, and behind every pair that blocks. So the way out above holds for each pair.
- P1, a zone's default: both one-table families can hold it as a rule that names one side only, which the item's table would put into the list of the interface. A rule `FirewallZones` reads as a zone's default belongs to no access list, that of a `ManagementBinding` included, and stays as held. The binding's own rules and the closing element stand ahead of it, and it does not count as a rule that blocks. `add_zone` and `set_zone_defaults` write it behind every access-list rule and every pair, whatever its action. Where it decides what an open binding leaves open, the appended allow rule names it, as open point 2 has it for the rules between two interfaces.
- P5, a request with two rules of one key: the item states the key and no class. "Matched by key" makes it a caller error (`ValueError`), and `set_outbound_rules` says so.
- P3, `PortMapping`: the common text says that another protocol reads `ANY`. The record adds that `PortMappingProtocol` has none, so the read raises.
- P1, the open end on a device that discards what no rule of its table matches: the appended allow rule would be false there where no accepting rule of `FirewallZones` can decide the traffic, and writing it would send nothing. `get_acl` appends none in that case, as its first paragraph has it for a list per binding.
- P1, a closing element beside `beyond_binding` rules alone: it is returned as the deny-all rule. The first paragraph ("no other rule") would leave it out, and the read would then be the one of a binding without a filter of its own.
- P2, a list open for one address family only: `get_acl` returns the allow rule for the open part last, and the IPv4 rules before the IPv6 rules. Written back, that rule belongs to its family's list and is read there. "Writing that read back gives the same read" in `set_acl` now excepts the order between an IPv4 rule and an IPv6 rule, which decides no packet.
- P8, a rule on a port: a rule that also matches one address family only names that condition, and a `PortMatch` on most router families is held for IPv4 only. Naming it would make a released request read back differently. The record now says that such a match reads without a word and that the driver states the loss; `GAPS.md` has the entry (2026-12-27).
- P5, the evidence table: the row that says of an exemption "not established; the driver raises on a `deny` line" is answered by a page of that family's own documentation: a bypass list that is always performed ahead of translation. The driver reads and writes exemptions there.

## Design delta (2026-12-27)

Decided by the maintainer on 2026-12-27, before the `feat:` PR was published. The principle: a write is sent and the device decides, and nothing the device holds that decides the traffic is hidden from the test author. These lines hold over the accepted text of P1. They reverse open point 1 ("kept, never changed") and the write text of P1 on rules with `beyond_binding=True`. Open points 2 and 3 stand.

- P1, the write: `set_acl` replaces the whole list `get_acl` reports, the rules that several bindings share included. A request may leave one out (it is then removed for every binding), change it, reorder it or add one; an empty list removes them too, also one the read raises over. The refusals of the accepted text for these four cases are gone, and in its example `refused` and `refused_too` are now accepted. The caller reads first and sends the shared rules back to keep them. This is step 2 of "Shared-object scope": the write is sent and its reach is stated, in the docstring in general words and by each driver in a `lossy:` line. No exception to that rule is added.
  - A held rule that names this interface together with others is shared as well. A requested shared rule that equals a held one keeps it, interfaces included; one that equals none is created without an interface.
  - A held shared rule keeps its place where the request's order allows it, and is moved only where that order needs it, never only to put a block ahead of an allow. The one exception is an allow rule with `replies_only=True`, below. So the refusal of open point 3 occurs less often.
- P1, the lists of two bindings that the same traffic can match (ingress of one interface, egress of another) in one table: the accepted item does not name the case. It is never refused. A block of either list goes ahead of an allow of the other where an order gives it without moving a held shared rule; where none does, the written rules stand behind those of the other binding, and the first match decides. "Matched by key" names the departure.
- P1, a new read: `AccessLists.get_rule_table(binding, direction) -> list[TableRule]` returns every rule that can decide a binding's traffic, in the order the device evaluates them, the rules that are off and the closing elements included. `TableRule` holds the rule, its `RuleSource` and the names it holds on each side. The accepted text left some rules between two interfaces to no function; this read returns them. The 6 families that bind a list to each interface judge their filters in separate stages and refuse the member, a documented per-method unsupported case (2 of 8 router families implement it; `GAPS.md`, 2026-12-13; manifest row M121). With this read, a word in `unreported_matches` of an access-list rule names another rule only on the appended allow rule of open point 2.
- P1, a new field, `SwitchAclRule.replies_only` (`bool = False`, keyword-only, last): the rule matches only packets of a connection the device already let in, and of connections related to it, by the device's own connection tracking. The accepted item does not say what happens to replies on a table that judges every packet: a list that blocks also blocks them, unless a rule ahead of the block lets them pass. The caller writes that rule, and the driver adds none for any write. A family without such a match, or one that needs no rule for it, refuses `True` per value. P11 stands beside it: `set_forwarding` promises replies between two zones only where the opposite pair accepts too.
  - An allow rule with `replies_only=True` stands ahead of a rule between two interfaces that blocks, and `set_forwarding` writes a blocking pair behind such a rule. It also stands ahead of a block in the list of another binding, whichever list is written. The reason: it lets in nothing new, and without it "let replies pass, then block one direction" cannot be written. It departs from the lines of 2026-12-26 above, where a blocking pair goes ahead of every access-list rule: it goes ahead of every other one that allows. Otherwise a block goes ahead of an allow. "Matched by key" names the departure.
- P1, the place of a zone pair, added after the review of the drivers and accepted by the maintainer on 2026-12-27: a rule that is off, or that cannot match the pair's traffic, does not count when a pair is placed. Without this line a blocking pair between two zones is refused over a rule that decides nothing for it, such as an allow rule that is off ahead of the rule for replies.
- P1, the closing element in the read, added after the review of the drivers and accepted by the maintainer on 2026-12-27: on a one-table family `get_acl` also returns it, in its place, where an allow rule of the list that is on stands behind it. Left out there, the list would read as if that allow rule applied.
- P1, an action the record has no word for: a held rule whose action lets traffic pass in a way `RuleAction` has no member for (a faster path) reads `ALLOW`, with that action as a word in `unreported_matches`. It is never left out: it decides traffic. Sent back equal it is kept, and left out of the request it is removed. Where its match is exactly that of replies, it reads `replies_only=True` too.

## Design delta (2026-12-27, first review of PR #145)

These lines hold over the two sections above.

- P1, `TableRule.ingress` and `egress`: `tuple[RuleInterface, ...]`, not `tuple[str, ...]`. `RuleInterface(name, kind)` is a frozen record, and `RuleInterfaceKind` is `INTERFACE`, `INTERFACE_LIST`, `ZONE` or `UNSTATED`. *Why:* the names of interfaces and of interface lists are separate on one of the two one-table families, so one name can stand for two objects there. The record is new, and after the release this change would break it. The form is that of `BridgeMember`. The kind is that of the device's object: a family that holds its zones as interface lists reads `INTERFACE_LIST`. Where a rule gives the name only, the driver looks it up among the device's interfaces, interface lists and zones. A name found as more than one of these, or as none, reads `UNSTATED`: the rule stays visible, and no kind is guessed. The order is by name and then by the kind's value, and the empty tuple keeps its meaning.
- P3, `PortMapping`: the record no longer carries the common sentence that another protocol reads `RuleProtocol.ANY`, since it has no `RuleProtocol` field. The read raises, as the line of 2026-12-26 says.

The maintainer accepted these two points on 2026-12-27:

- P8, a `PortMatch` that a family holds for IPv4 packets only (the line of 2026-12-26): the rule reads without a word for the address family, as a stated exception to accepted P8 and to "Read and write reach" (*Match conditions*). That rule lists the exception, and `ShapingRule` and `TrafficShaping.get_shaping_rules` say what the read does not show. *Why:* on such a family the limit holds for every rule on a port alike, so it is a fact of the family and not of one rule. A word would make a released request read back differently.
- P1, what `AccessLists.get_rule_table` promises: it is complete for the device's one rule table, which replaces "every rule that can decide a binding's traffic" above. The driver's docstring names each stage outside that table that can decide the traffic first, and for which binding. *Why:* such a stage (a filter ahead of the table, a block-list of an interface) has rules of another form, and for some no page read gives its place in the order.

## Design delta (2026-12-28, second review of PR #145)

- P1, `TableRule.ingress` and `egress` with several entries (condition C1 of that review, its first option). Several entries on one side are alternatives: the rule can match traffic on any of them. The two one-table families combine names in opposite ways. On one, a policy that names several interfaces or zones matches traffic on any of them. On the other, a rule that names an interface and an interface list on one side matches a packet only where both match. Such a rule reads with the interface in the field, and with the interface list, in the device's own words, in `rule.unreported_matches`. *Why:* one tuple has one meaning on every family, and nothing the rule holds is hidden. A negated interface does not count here: beside it the interface list is the entry, and the negated interface is a word.
- P1, two clarifications of the line on `RuleInterface` in the section above. A name that a rule gives without its kind is looked up among the interface lists too, and one found as more than one of the three, or as none, reads `UNSTATED`. "By kind" in the order means by the kind's value.
  *Added 2026-12-28 (PR #155):* the three are the interfaces, the interface lists and the zones, as `RuleInterfaceKind` says.

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | One defaulted flag that keeps "wider than the binding" apart from "narrower than its fields"; the write never changes a rule another binding reads; remaining points are notes |
| P2 | accept with conditions | yes | On a device with one list per address family, a rule that names no address family sits in both lists; neither its write nor its read is stated, so "any order is accepted" does not hold for it |
| P3 | accept | yes | The words carry their values, the keys include them, and a later field no longer empties the tuple silently |
| P4 | accept with conditions | yes | On the six router families the LAN interface is always a word, so a written exclusion does not read back under its key; two of the twelve families are missing from the evidence; an unordered family is left to a docstring |
| P5 | accept with conditions | yes | Evaluation order is promised, but where this list's rules stand relative to zone-masquerade and 1:1 rules in one device table is not stated; the exemption written as deny lines leaves an unstated window |
| P6 | accept | yes | "any" is read only from the device's own entry; the Meraki MX page was checked |
| P7 | accept with conditions | yes | A text `None` already reads "any address" (rule C3 and the 0.13.0 announcement); P7 gives it a second meaning, "several prefixes" |
| P8 | accept with conditions | yes | Who raises the 0–63 `ValueError` is not said; rule C5 rules out a `__post_init__` |
| P9 | accept | yes | The default restates the released meaning, and a family that cannot hold it refuses it |
| P10 | accept | yes | Refuses what would not read back |
| P11 | accept with conditions | yes | Whether replies pass is left to each driver's docstring, and `DefaultAction.ACCEPT` in the zone defaults stays undefined while the record gives it a meaning |
| P12 | accept | yes | One error where `False` had two meanings; the `testoperations` callers already let it through |

### 0. Neutrality
Met. Product names appear only in the Neutrality evidence tables, and in the device checks that sit under them. Addresses are documentation ranges (RFC 5737, RFC 3849) inside examples. No organisation, site, host, person or ticket identifier appears. The use case is `filter-and-nat-rules`. The PR adds one file, `docs/proposals/2026-12-25-filter-and-nat-rules.md`, which matches `proposal:`.

### 1. Recorded decisions
"Decisions reopened" names seven decisions, each with a reason, and I found no silent reopening:

- the mark (driver rules P4 item 5; P6 evidence);
- "each one added there leaves the tuple";
- one outbound rule per named uplink (managed-router scope P1);
- the announced `None` in `L3Rule.src_cidr`/`dst_cidr`;
- `False` for an unresolved name;
- vendor exclusion kinds left unchanged.

The proposal depends on the `feat:` PR of `docs/proposals/2026-12-24-driver-rules.md`. That PR has not landed: `public-main` holds no `unreported_matches` yet. The proposal says so and quotes `main` before it. That is acceptable for a proposal.

Two claims were checked against the record:

- `AccessLists` and `VpnExclusion` are both under *Unreleased* in `CHANGELOG.md`, so "new in 0.14.0" holds for P1, P2 and P4.
- The P7 withdrawal is argued. However, the claim that "a caller who already adopted the announced form is not broken" holds for writes only (question 12, C7).

### 2. Vendor and tool neutrality
I used each domain's recorded family list:

- the managed-router eight (P1, P2, P5, P10, P11, P12);
- the SD-WAN appliance five (P4, P5, P7, P8, P9);
- for P11, the CPE gateway's OpenWrt (the one gateway family that writes a zone pair).

The items' tables cover those lists, except in two places:

- **P4.** `set_vpn_exclusions` is implemented by 12 reference families: 7 routers and 5 appliances. The table names 10. RouterOS (router) and Catalyst SD-WAN are missing. P4 makes two promises that depend on each family: evaluation order, and which conditions the match does not state. Either family's answer could change what P4 must say (C3).
- **P1.** The evidence covers routers only. `SwitchAclRule` is shared with the switch archetypes, and the driver-rules evidence records FortiSwitch 400 and Omada SG3452P as holding entries that name their ports. When those families adopt `AccessLists`, that is the one-table form P1 describes. Their answer would apply P1 to them. It would not change P1, so this is a note (N1).

One factual crux was checked: the Meraki MX 1:1 NAT `uplink` field (P6). The Dashboard API v1 page "Update Network Appliance Firewall One To One Nat Rules" gives `uplink` as "The physical WAN interface on which the traffic will arrive, formatted as 'internetN'". The field is optional, since the rule item requires only `lanIp`, and the page does not say what a missing value does. That matches P6's table. Raising on the read, and refusing `"any"` until the device check is answered, follows from it.

### 3. Placement ladder walked
- Every item changes a promise of an existing protocol (rung 5, `extend`), adds a defaulted field (rung 3), or both.
- No new member and no new capability.
- A driver-only answer fails for the reasons each item states: the caller must know which rules to send back (P1), which form counts (P7), or which scope a number has (P9).
- P7 is a retype of a released field: `deprecate`, with a typed twin, readers in `testoperations.pairs`, and the `find_matching_deny` and `build_deny_rule` callers named. I searched `testoperations` for other readers of `src_cidr`/`dst_cidr` and found only those in `segmentation.py`.
- P8 widens an unreleased union, which is correct before release.
- P9 is labelled `defaulted field` and also changes released behaviour at once on one family. That is argued under "Change at once".

Met.

### 4. Correct home
Records and docstrings sit in `testprotocols`. The two readers and `find_matching_deny` sit in `testoperations` (C6 of the precise-types design). Met.

### 5. Overlap with capability protocols
- P1 sends rules between two interfaces to `FirewallZones`.
- P5 sends zone masquerade to `FirewallZones` and 1:1/1:many/port-forward rules to their own lists. No second read is added.
- The overlap that remains is *position* in one device table, not ownership (question 12, C5).

### 6. Overlap with operations
`find_matching_deny` and the pair readers are extended, not repeated. The comparison by value in `_covers` replaces today's text equality (`segmentation.py:305-306`). The ports fault is rightly left to a separate `fix:`. Met.

### 7. One consumer, and why now
This proposal is maintainer-originated, and most of its text is unreleased until 0.14.0. The substitute I accepted is neutrality evidence across the recorded family lists.

**Corpus impact** (reference corpus, commit 82152e3):

| Item | Member | Families in the corpus |
| --- | --- | --- |
| P1, P2 | `AccessLists` | the 8 router families; no other corpus archetype reaches it |
| P5 | `NatRules.set_outbound_rules` | 9: 7 routers and 2 appliances |
| P6 | the port-forward and 1:1 lists | 12 |
| P4, P10 | `SiteToSiteVpn` | 12 |
| P7 | `L3Firewall` | the 5 appliances |
| P8, P9 | `TrafficShaping` | 13 |
| P11 | `FirewallZones.set_forwarding` | 8: 7 routers and OpenWrt |
| P12 | `NetworkProbe` | 8 |

Each item's counts match the proposal's.

Every new value is optional by per-value refusal, and the default is what every family can report. So no item needs the core threshold. A family that lacks a value refuses it. "Release and migration" already binds every reference driver before the `feat:` PR merges (N9).

### 8. Every write verifiable
Members judged, each against its paired read:

- `set_acl` → `get_acl` (P1, P2)
- `set_vpn_exclusions` → `get_vpn_exclusions(form="current")` (P4)
- `set_outbound_rules` → `get_outbound_rules` (P5)
- the three NAT list writes → their reads (P3, P6)
- `L3Firewall.set_*_rules` → `get_*_rules` (P7)
- `set_shaping_rules` → `get_shaping_rules` (P8, P9)
- `set_vpn_config` → `get_vpn_config` (P10)
- `set_forwarding` → `list_forwarding` (P11)
- `Firewall.add_port_mapping` → `get_port_mapping` (P3)

The probes (P12) change no state.

Each write promises its acknowledgement and refuses what would not read back. The multi-step failure outcome stays as stated in each member. Three writes do not read back as the item states them:

- **P2:** a rule that names no address family, on a device with one list per family (C1).
- **P4:** on the router families, an exclusion written with the empty tuple reads back with the interface word (C2).
- **P5:** a device rule read as one entry per named uplink, when a request moves only some of those entries in the order. This is not stated (N4).

### 9. Precise types
| Item | Type | Finding |
| --- | --- | --- |
| P1 | `beyond_binding: bool` | precise |
| P3, P4 | `unreported_matches: tuple[str, ...]` | open vocabulary (the device's own words): `str` is right |
| P5 | `uplink: str \| None` | `None` has one stated meaning |
| P5 | `destination_cidrs: tuple[str, ...]` | follows `source_cidrs` |
| P5 | `leaves_untranslated: bool` | precise |
| P7 | `src_cidrs`/`dst_cidrs: tuple[str, ...] \| None` | typed twin by C3 |
| P8 | `DscpMatch.dscp: int` | precise |
| P9 | `LimitScope` | a closed `StrEnum` of two values, no `OTHER` |

No `Any`, `object` or `dict`. Met.

### 10. Proportionality
Each change adds a static check: a driver must fill a scope, a flag, a tuple or a match kind that a type checker sees. No enum enumerates an open vocabulary. P7's readers put the transition in `testoperations` (C6).

P8 states "a value outside 0 to 63 is a `ValueError`" without saying who raises it. Read as a check in the record, that would be a `__post_init__`, which C1 and C5 forbid (C8). Every other change is proportionate as proposed. N7 suggests a tuple of values for `DscpMatch` before it is released.

### 11. Method grain
- **P1.** `set_acl` never changes a `beyond_binding` rule. It refuses, per value, a write that would place a deny-all ahead of a rule between interfaces where allows follow, and that refusal is stated. So the write does not disturb `FirewallZones`' concern. No finding.
- **P5, exemption on deny-line families.** On a family that expresses the exemption as a `deny` line in the list of every later rule (IOS XE, Comware, VRP), the write takes one line per later rule's list. Between those steps, traffic the exemption names is untranslated by some rules and still translated by others. The paired read cannot show that state. Where a family's mechanism avoids the window (one commit), the driver uses it; elsewhere the item needs a `lossy:` line with its source (C6).
- **P11.** On IOS XE, `set_forwarding` now writes a class for the inspected protocols and a pass class for the rest. Both belong to one zone pair's policy, which no other member writes. One concern. No finding.

No member gains a second concern, and no call order is prescribed.

### 12. Unambiguous members
(a) Values that can stand for "nothing":

- `beyond_binding=False` names two situations: a rule of this binding, and a rule of a list several bindings share. P1 states both, and `get_bound_list` shows the sharing. Note only (N2).
- `unreported_matches=()` has one meaning: the fields are the whole match.
- `OutboundNatRule.translated_address=None` reads "uplink's own address", and also "no meaning" under `leaves_untranslated=True`. The flag is the tag for the second situation, and a request that gives both is refused. Note (N3).
- **`L3Rule.src_cidr=None` already reads as the released default "any"** under C3 ("a producer may pass `None`, which reads as that default"), and as "unconstrained" under the 0.13.0 announcement (`DEPRECATIONS.md`, row `L3Rule.src_cidr`). P7 makes a driver write `None` for "several prefixes".
  - A consumer that adopted the announcement reads a multi-prefix rule as any address.
  - A driver not yet updated that follows C3 writes a caller's multi-prefix allow rule as an allow for any address.

  The proposal's reasoning ("a driver that reads only the text then fails") assumes behaviour that C3 contradicts (C7).
- `LimitScope.CLASS` without a limit: one meaning, because the limit's `None` says there is none.

(b) Driver-filled enums: `LimitScope` is set by which device field holds the limit, not by a device word. Its lack of a cannot-tell member is argued, and holds.

(c) Defaults:

- `limit_scope=CLASS` restates the released "caps the class", and a client-only family refuses it. It is not a silent choice. No finding.
- `OutboundNatRule.uplink` stays required. Good.
- The released `PortForwardRule.uplink="any"` default becomes a refusal on the families that always name an uplink. That is a released default the item does not change. Note, rung 5 (N5).

(d) Keys:

- The new keys include `unreported_matches`, compared as sets. P5 includes the destinations and `None` as its own uplink value. Full.
- **P4 router families.** The interface the policy is bound to is always a word, so every exclusion on the six router families carries a non-empty tuple. A `FlowMatch` or `VpnExclusion` written "with the empty tuple" then reads back under another key (C2).

(e) Two forms:

- **P4, order.** Some families evaluate exclusions in list order. P4 lets a family that does not "say so in its docstring". The same list then means "first match decides" on one family and nothing on another. That is one member stretched over two forms with the difference left to a docstring (C4).
- **P11, replies.** Whether replies to accepted traffic pass without the opposite pair is left to each driver's docstring (open point 9). On IOS XE it differs by protocol even within one pair: inspected flows let replies through, pass-class traffic needs a policy in each direction. A test that sends a tunnel and expects replies passes on one family and fails on another (C9).
- **P11, zone defaults.** `ZonePolicy` is to say that `DefaultAction.ACCEPT` covers every protocol. `set_zone_defaults` and `add_zone` take the same value with no statement (open point 10, "not stated"). The PR body says the text follows each open point's recommendation, but here the text does not (C9).

(f) Omission:

- P1 lists every `beyond_binding` rule in every request and refuses an omission per value.
- P4 and P5 replace the whole list, and the omission of a held rule removes it, which is stated.

No finding.

(g) Partial reads:

- `unreported_matches` now reaches `VpnExclusion` and `PortMapping`.
- `NatInboundAllow` and `PortMappingProtocol` still raise over an unlisted protocol, which the item states (N6).

(h) One device list:

- P1 states where the binding's rules stand relative to `FirewallZones`' rules in a one-table family, and refuses where that cannot be kept.
- **P5 has no such statement.** It promises evaluation order and an exemption that "works only ahead of the rule it exempts from". On a family whose outbound rules, zone masquerade rules and 1:1 source rules sit in one table (RouterOS), a zone's masquerade rule held ahead of an exemption decides first. Nothing reads where this list's rules stand relative to those other members' rules (C5).
- **P2.** The one-list-per-family case is the same question within one member (C1).

### Conditions
- C1 (P2): On a device that holds one list per address family, state how `set_acl` writes and `get_acl` reports a rule that names no address family, for example a protocol or port match with no prefix. That rule sits in both lists, so its place relative to the IPv4 rules and to the IPv6 rules both decide packets. Two options:
  - written into both lists and reported once, where its two places agree;
  - refused per value where a request puts it at places the two lists cannot both hold.

  Restrict "any order is accepted" to rules that name one address family.
- C2 (P4): On the router families, a policy bound to an interface is the device's form for an exclusion, so the binding a write produces is not a condition. Define "the LAN interface it applies to" as a word in `unreported_matches` only where the exclusion applies to less than the write would. State what the write binds to, so an exclusion written with the empty tuple reads back with the empty tuple. Otherwise no exclusion written through the contract reads back on IOS XE, Comware, VRP, Junos, OneOS6 or FortiOS (router).
- C3 (P4): Add RouterOS (router) and Catalyst SD-WAN to the evidence, with the conditions their exclusions hold beyond `FlowMatch` and whether they evaluate in list order. Each answer needs a cited page, or a device check named as one.
- C4 (P4): Replace "A family that gives its exclusions no order says so in its docstring" with one meaning, for example: a family that does not evaluate in list order refuses per value a request in which two exclusions with different exits overlap in their match, naming them. Then the order of a list that reads back always decides as stated.
- C5 (P5): State where this list's rules stand relative to the rules of other members that share one device table: the zone masquerade rules `FirewallZones` reads, and the 1:1 and 1:many source rules. That position must be readable, not left to the driver. Where a rule of another member stands ahead of a `leaves_untranslated=True` rule and would translate the traffic the rule exempts, the write is refused per value, naming that rule, as P1 does for rules between two interfaces.
- C6 (P5): For a family that writes an exemption as a `deny` line in the list of every later rule, the write is several device steps, with an intermediate state the read cannot show. State the family's mechanism that avoids it (one commit), or require the driver's `lossy:` line with its source.
- C7 (P7): Do not give `src_cidr`/`dst_cidr` `None` a second meaning. Under C3 and the 0.13.0 announcement, `None` already reads as any address. Two options:
  - fill the text with the comma-joined prefixes where a side holds several (the proposed `_cidrs_of` already splits a comma list, and released drivers pass such text through);
  - another form under which a text-only consumer or a not-yet-updated driver cannot take a multi-prefix side for any address.

  Correct the sentence that a caller who adopted the announced form "is not broken", so it covers reads too.
- C8 (P8): State that `DscpMatch` is a plain frozen dataclass with the 0–63 range in its docstring (C5), and that the `ValueError` is raised by the write member, before anything is sent. No `__post_init__`.
- C9 (P11):
  1. Give the replies one meaning in the contract instead of each driver's docstring. For example: `ACCEPT` promises the traffic from *src_zone* to *dst_zone* only, and replies are promised only where the opposite pair also accepts. A test that needs replies then writes both pairs, and that works on every family.
  2. Add the "every protocol" sentence to `set_zone_defaults` and `add_zone` for `DefaultAction.ACCEPT`, as open point 10 recommends, so that the value has one meaning wherever the record uses it.

### Notes
- N1 (P1): The `AccessLists` adoption evidence of driver rules P6 records FortiSwitch 400 and Omada SG3452P as holding entries that name their ports: the one-table form. Name them in P1's evidence, so the `feat:` PR's switch work knows that `beyond_binding` reaches them.
- N2 (P1): `beyond_binding=False` also covers a rule of a list several bindings share, which filters other bindings too. The name reads as the opposite. The docstring defines it, so nothing is wrong. A sentence pointing to `get_bound_list` for sharing would help.
- N3 (P5): In the `OutboundNatRule` field comment, say that `translated_address=None` means the uplink's own address only where `leaves_untranslated` is `False`.
- N4 (P5, P6): A device rule on several named uplinks reads as one entry per uplink. Say what a request does that keeps all of them but moves only some in the order: refused per value, or split.
- N5 (P6): The released `"any"` default of `PortForwardRule.uplink` and `OneToOneNatRule.uplink` now meets a refusal on the families that always name an uplink. When the announced narrowing to `None` lands, consider making *uplink* required, so that no caller asks for every uplink by leaving it out, as P5 does for `OutboundNatRule` (rung 5).
- N6 (P3, P9): Three cases still make a whole list unreadable:
  - a 1:1 rule whose `NatInboundAllow` names a protocol outside `RuleProtocol`;
  - a port mapping of another protocol;
  - a FortiGate shaping rule with both a class and a per-IP limit.

  The item states each case. These are the same class of gap the proposal sets out to close, so each could get a `GAPS.md` pointer.
- N7 (P8): Comware, VRP and OneOS6 match up to eight DSCP values in one class, and IOS XE several. `DscpMatch(dscp: int)` sends them all to `unreported_matches`. A `frozenset[int]` before release would avoid a retype of a released union member later. The L7 side has no evidence: say that every `L7Firewall` family refuses the kind, or cite one that holds it.
- N8 (P7): The `DEPRECATIONS.md` row for `L3Rule.src_cidr`/`dst_cidr` also carries `UplinkStatus` and `NetworkAttachment` fields. "The row … is replaced" should split it, not drop those. `SwitchAclRule` and `FlowMatch` keep "`None` any address" in their own row, so the same field name will mean two things across records until they follow.
- N9 (all): The reference-driver binding in "Release and migration" should also carry the driver shape: each changed write checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads nothing back (`docs/archetypes/README.md`, "The reference corpus").

## Review response (testprotocols review team, 2026-12-25)

Not a status refresh: the text that answers the prior C1 (P2) raises a new condition (C1 below), so this review counts as a round. It is an incremental review of the delta from e7c1d0f to 10b326c, and of the nine prior conditions.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | The delta adds the two switch families and the `get_bound_list` sentence; nothing else changes (rest carried from e7c1d0f) |
| P2 | accept with conditions | yes | Prior C1 is met. The new read rule gives a one-family rule that names no address a family prefix as source, so `SwitchAclRule(ALLOW, ICMP6)`, the item's own example, does not read back |
| P3 | accept | yes | The added sentence on another list's rule and the two `GAPS.md` entries are sound; a wording point is a note |
| P4 | accept | yes | Prior C2, C3 and C4 are met: the bound interfaces are stated and are no condition, the twelve families are in the table, and an unordered family refuses the overlap |
| P5 | accept | yes | Prior C5 and C6 are met: the place among other members' rules is fixed and readable, and the exemption's steps are one commit or a `lossy:` line |
| P6 | accept | yes | The delta adds one sentence (no split, since these lists have no order); carried from e7c1d0f |
| P7 | accept | yes | Prior C7 is met: the text holds comma-joined prefixes, and `None` keeps its announced meaning, any address |
| P8 | accept | yes | Prior C8 is met: a plain frozen dataclass, and the write member raises; `frozenset[int]` is precise |
| P9 | accept | yes | The delta adds only a `GAPS.md` entry; carried from e7c1d0f |
| P10 | accept | yes | Refuses what would not read back; carried from e7c1d0f |
| P11 | accept | yes | Prior C9 is met: replies are promised only where the opposite pair accepts, and `DefaultAction.ACCEPT` has one meaning in all three members |
| P12 | accept | yes | One error where `False` had two meanings; carried from e7c1d0f |

### 0. Neutrality
Met. The delta adds vendor names only to Neutrality evidence tables and to the device checks under them (P1, P4, P5, P8). It adds no organisation, site, host, address, person or ticket identifier. The PR still adds one file under `docs/proposals/`, which matches `proposal:`.

### 1. Recorded decisions
In "Decisions reopened", the P7 row now reads "narrow to `str | None` (announced) … `None` keeps its announced meaning until then" (`docs/proposals/2026-12-25-filter-and-nat-rules.md:1085`). That matches the item text at `:675-678`. The `DEPRECATIONS.md` row is now split, not replaced (`:754-756`), so the `UplinkStatus` and `NetworkAttachment` parts stay. There is no silent reopening.

### 2. Vendor and tool neutrality
- **P4** now covers the twelve families that implement `set_vpn_exclusions` (`:395-405`). FortiOS (router) moves to the policy-route row, because its exclusion is a policy route that binds to no interface. RouterOS (router) is cited by page. For Catalyst SD-WAN, the conditions come from the reference driver, as the other router rows do, and the order is named as a device check (`:410`).
- I tried to check the RouterOS quote ("Policy order is important", `ip/ipsec/policy`) with `WebFetch`. The manual site redirected to a shell page with no content, so the quote is not verified here. It decides nothing: under the new refusal (C4 of e7c1d0f), a family without list order is covered either way.
- **P1** adds FortiSwitch 400 and Omada SG3452P (`:175`).

### 3–6.
The delta adds no member, signature or placement beyond what the prior conditions asked. `DscpMatch.dscp` widening from `int` to `frozenset[int]` (prior N7) changes an unreleased union member, so no deprecation applies. No escalation.

### 7. One consumer, and why now
Unchanged from e7c1d0f: neutrality evidence across the recorded family lists is the substitute. The corpus counts (reference corpus, commit 82152e3) are unchanged. "Release and migration" now binds every reference driver, in the driver shape of `docs/archetypes/README.md`, before the `feat:` PR merges (`:1074-1076`).

### 8. Every write verifiable
- `set_vpn_exclusions` → `get_vpn_exclusions(form="current")`. An exclusion written with the empty tuple now reads back with the empty tuple (`:366-368`). An unordered family refuses the overlapping pair, so the order of a list that reads back decides as stated (`:370-372`). Met.
- `set_outbound_rules` → `get_outbound_rules`. A request that moves only some of the per-uplink entries splits the device rule (`:491-492`), and each part reads back as its own entry. The failure outcome of the list write stays as stated. Met.
- `set_acl` → `get_acl` (P2). A rule that names neither family is written into both lists and reported once (`:201-205`). But the last sentence of the new text, "Any other held rule that names no address is reported for its own list, with ``0.0.0.0/0`` or ``::/0`` as source" (`:205-206`), also catches a rule that names its family by protocol alone. `SwitchAclRule(RuleAction.ALLOW, RuleProtocol.ICMP6)` (`:215`) names IPv6 by its protocol, so it goes into the IPv6 list only (`:199-200`). It is then not a shared rule and names no address, so it reads back with `src_cidr="::/0"`, where it was written with the released default `"any"` (`models/switch.py:428`). The claim "the request reads back" (`:208-209`) then fails for the item's own example (C1).

### 9. Precise types
`DscpMatch.dscp: frozenset[int]`: precise, fits a frozen record, and is compared by value in the `ShapingRule` key. Met.

### 10. Proportionality
`DscpMatch` checks nothing in the record (rules C1 and C5). The write member raises for an empty set or a value outside 0–63 (`:792-793`). The P7 transition stays in `testoperations` (rule C6). Every change is proportionate.

### 11. Method grain
- **P5, exemption lines.** Written in one commit where the family has one; elsewhere the driver states the moment between the steps as a `lossy:` line with its source (`:515-517`). The evidence names IOS XE, Comware and VRP as the families that change the lines in steps (`:592-594`). Met.
- **P5, split of a device rule over several uplinks** (`:491-492`): one list write of one member, with its stated failure outcome. No finding.

### 12. Unambiguous members
- (a) `L3Rule.src_cidr=None` now has one meaning, any address. A side that holds prefixes always fills the text (`:664-666`). No finding.
- (a) `OutboundNatRule.translated_address=None` is now limited to a translating rule (`:439`). No finding.
- (e) **P4, order.** One meaning: an unordered family refuses the overlap on a write, and the read names each pair (`:353-355`, `:370-372`). No finding. N2 asks which word names an exclusion.
- (e) **P11, replies.** One meaning across families (`:931-935`). No finding.
- (h) **P5, one device table.** The place is fixed (behind the 1:1 and 1:many source side, ahead of every zone's masquerade), and any other place reads as a word (`:463-468`). An exemption that a mapping ahead would defeat is refused per value, naming the mapping. No finding.
- (g) The three cases that still make a list unreadable get `GAPS.md` entries (`:278-279`, `:1068-1070`). No finding.
- (a) **P2.** `0.0.0.0/0` and `::/0` stand for "this family only" on a rule held in one list. On a rule whose protocol already names the family, they add a value the request did not have (C1).

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:199-209`; a new defect in the same text is C1 below |
| C2 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:350-351`, `:366-368`, `:381-382` |
| C3 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:395-405`, `:410` |
| C4 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:353-355`, `:370-372` |
| C5 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:461-472` |
| C6 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:512-517`, `:592-594` |
| C7 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:663-685`, `:1085` |
| C8 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:781-797` |
| C9 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:928-940` |

### Conditions
- C1 (P2): In the `get_acl` text, limit the family prefix to rules that name neither family. For example: "Any other held rule that names neither family, by its addresses or its protocol, is reported for its own list, with ``0.0.0.0/0`` or ``::/0`` as source." A rule whose protocol names its family (`RuleProtocol.ICMP`, `RuleProtocol.ICMP6`) is then reported as written, and `SwitchAclRule(RuleAction.ALLOW, RuleProtocol.ICMP6)` reads back with `src_cidr` `"any"`. Without this, the neighbour-discovery rule the item tells callers to write never reads back on a device with one list per family, and the claim at `:208-209` is false.

### Notes
- N1 (P3, P4): P3's new sentence covers "a rule of another list" (`:270-271`). P4 has two exclusions of the same list name each other (`:353-355`). Widen P3's sentence to "another rule, of this list or another, where the member says so", so the field text covers both uses.
- N2 (P4): An exclusion has no name; its key is `(match, unreported_matches)`. Say which word names the other exclusion of an overlapping pair, for example its match in the device's words. Because each word is part of the other's key, also say that the pair is paired by its matches when a request gives it back as read.
- N3 (P8): FortiGate matches a set through `tos`/`tos-mask` (`:838`), so it can hold only the sets that one value and mask express. Say that such a family refuses per value a set its mask cannot express, beside the sentence on one-value families (`:797`).

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 10b326c; not a round. This review covers only the changes from 10b326c to 8109fed and the one prior condition. Those changes answer C1 and the three notes. The new P2 paragraph states a read normalisation inside the text that C1 named. It adds no member, signature, placement or new condition.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | Not touched by the changes; carried from 10b326c |
| P2 | accept | yes | Prior C1 is met: the family prefix covers only rules that name neither family, and `ICMP6` reads back with source `"any"` from one list and from two. The wording points are notes |
| P3 | accept | yes | The field text now covers a rule of this list or another (prior N1); a cross-reference is a note |
| P4 | accept | yes | The pair word is the other exclusion's match and is not part of the key (prior N2); repeating it in the key paragraph is a note |
| P5 | accept | yes | Not touched by the changes; carried from 10b326c |
| P6 | accept | yes | Not touched by the changes; carried from 10b326c |
| P7 | accept | yes | Not touched by the changes; carried from 10b326c |
| P8 | accept | yes | A value-and-mask family refuses, per value, a set its mask cannot express (prior N3). No finding |
| P9 | accept | yes | Not touched by the changes; carried from 10b326c |
| P10 | accept | yes | Not touched by the changes; carried from 10b326c |
| P11 | accept | yes | Not touched by the changes; carried from 10b326c |
| P12 | accept | yes | Not touched by the changes; carried from 10b326c |

### 0. Neutrality
Met. The changes add no vendor name outside Neutrality evidence: the new P2 table, the P4 and P8 sentences and the "Round 3 — response to conditions" tables name no vendor. They add no organisation, site, host, address, person or ticket identifier. The only addresses are documentation prefixes and `0.0.0.0/0` / `::/0`. The PR still adds one file under `docs/proposals/`, which matches `proposal:`. The prior review appended at `:1420` is the review team's text.

### 1. Recorded decisions
No recorded decision is touched. The new P2 read text keeps `"any"` as the spelling of any address in `SwitchAclRule.src_cidr` and `dst_cidr`. `"any"` stays valid until the narrowing announced in `models/switch.py:403-406` (see N2).

### 7. One consumer, and why now
Unchanged from 10b326c.

### 8. Every write verifiable
- `set_acl` → `get_acl` (P2). A rule that names its family only by its protocol now leaves the prefix rule (`docs/proposals/2026-12-25-filter-and-nat-rules.md:206-207`). `SwitchAclRule(RuleAction.ALLOW, RuleProtocol.ICMP6)` (`:227`) reads back with source `"any"` on a device with one list per family. The claim at `:213-214` holds for the item's own example. The new paragraph (`:209-211`) states what the device does to a written `::/0` beside `ICMP6`: the read gives `"any"`. That is a normalisation stated in the member text, as question 8 asks, and the table at `:218-221` shows it for one list and for two. Met.
- `set_vpn_exclusions` → `get_vpn_exclusions(form="current")` (P4). The pair word is out of the key (`:366-368`), so the overlap refusal's exception for a pair "held and given back as read" (`:383-385`) pairs by match. Met.

### 9. Precise types
The changes add or change no type.

### 10. Proportionality
No typing or contract change in the changes. The new `ValueError` in P2 (`:202-203`) and the P8 refusal (`:810-811`) are member text, not record checks (rules C1 and C5). Proportionate.

### 11. Method grain
The changes add no member and no device step. No finding.

### 12. Unambiguous members
- (a) **P2, `0.0.0.0/0` / `::/0`.** One meaning on every device: the prefix only names the family (`:209-211`). A side that something else already names reads `"any"`. No finding. N1 asks for the case where both sides hold a `/0` prefix.
- (d) **P4, key.** The pair word is excluded from the key, so a pair given back as read is paired by its match and its condition words. The exclusion of one exclusion's word is decided by the other exclusion's match, which the driver holds. No finding. N4 asks for the key paragraph to say so too.
- (e) **P8.** A family that matches by value and mask refuses, per value, a set the mask cannot express (`:810-811`). That is a refusal, not a second meaning. No finding.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-25-filter-and-nat-rules.md:205-211`, `:216-221` |

### Conditions
None.

### Notes
- N1 (P2): `:209-211` says that a `/0` prefix reads `"any"` "where … the other address names it already". If a rule has `::/0` on both sides, each side is named by the other, and a literal reading gives `"any"` to both and loses the family. Say that one prefix stays as source in that case. For example: "Where nothing else names it, one prefix is reported, as source." The same sentence also moves a lone destination `::/0` to the source. Say so, because the rule then reads back with its prefix on the other side.
- N2 (P2): The read gives `"any"`, the spelling that `SwitchAclRule` deprecates in favour of `None` (`models/switch.py:403-406`). Write "reads as any address (``"any"`` during the deprecation period)", so the text stays true after the narrowing.
- N3 (P2): The `ValueError` sentence (`:202-203`) sits in the paragraph for devices with one list per family. A protocol of one family with an address of the other is a caller error on every device. Move it to the "On every device" paragraph (`:209`), so that a one-list family does not accept a rule the other families reject. `:213`, "nothing is refused here", can then say "no valid request is refused".
- N4 (P3, P4): `:285`, "The last sentence replaces 'each one added there leaves the tuple'", points at the deprecation-period sentence (`:280-282`), which is no longer the last one. Name it as "the sentence on later fields". In P4, repeat "the pair word is not part of the key" in the key sentence at `:353-354`, where a reader of `set_vpn_exclusions` looks for the key.
