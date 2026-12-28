# Proposal: records that state what routers and switches hold

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `router-and-switch-records` — maintainer-originated: a test reads ports, pools, routes, login and flow export on a router or switch and is never told something untrue, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

## Summary

A review of the records for routers and switches found values that cannot say what the device holds. The read
then reports something false, or raises over a common configuration. Some texts also leave a meaning open, and
drivers answer it differently. This proposal corrects them one subject at a time.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | Access policy: MAC authentication, either method, and a blocked port | extend |
| P2 | Trunk port: every VLAN, and no VLAN | defaulted field |
| P3 | Link aggregation: PAgP | extend |
| P4 | QoS: the rules that apply to one port, and which list `set_rules` manages | extend |
| P5 | Port link: several advertised speeds | extend |
| P6 | DHCP pool: several gateways, or none, and what open bounds mean | extend |
| P7 | DHCP reservation and option: their own switch | defaulted field |
| P8 | Static route: a route that discards traffic, and whether the sender is told | defaulted field |
| P9 | Login and authorization sources: a whole protocol, and no check | extend |
| P10 | Accounting: sessions and commands apart | extend |
| P11 | Remote-login lines: an order of their own | extend |
| P12 | AAA server: a separate accounting secret, and the port in effect | extend |
| P13 | Flow export: defaults, and an export no interface feeds | extend |
| P14 | Gateway redundancy: IPv4 groups only, for now | extend |
| P15 | Keys, list order, removal steps, and unsaved changes at a reset | extend |

Each item can be judged alone, except that P10 uses the `AaaProtocol` change of P9.

**What is new and what is released.** `PortLink`, `FlowExport`, `OperatorLogin`, `SnmpAgent`, `AaaProtocol`, the
pool's `network` and `gateway`, and today's form of `StaticRoute` are not in 0.13.0. P5, P6, P8, P9, P10, P11 and
P13 change them freely now. After 0.14.0 the same changes would each need a deprecation period. The released
records and enums (P1, P2, P3, P7, P12) only gain values or defaulted fields.

**Order of work.** The accepted proposal `docs/proposals/2026-12-24-driver-rules.md` ("the driver rules" below)
rewrites some paragraphs of the same docstrings. This proposal is implemented after it. Sentences quoted as
replaced are those on `main` today.

**Errors.** Every item uses the error test of the driver rules, P7. In short: wrong on every family is a
`ValueError`; a value this family cannot hold is refused per value (`NotSupportedError`); a name the device does
not hold is a `KeyError`; a held object the record cannot state makes the read raise the *no-acknowledgement
error*, the one `docs/archetypes/README.md` names. "Refused" below always means per value, before anything is sent.

## Items

### P1 — model `AccessPolicyType`: MAC authentication, either method, and a blocked port

- **Item**: P1, model `AccessPolicyType` (`models/switch.py`) and capability protocol `PortSecurity`.
- **Need**: a test reads which admission control a port has. The enum has `OPEN`, `MAC_ALLOW_LIST`,
  `STICKY_MAC` and `DOT1X`. Wrong results today:
  - A port that authenticates by MAC address only reads `OPEN` on two reference drivers. The test concludes that
    anyone is admitted.
  - A port that accepts 802.1X or MAC authentication reads `DOT1X` on two others. The test concludes that a
    client without 802.1X is refused, and it is not.
  - A port set to admit nobody makes the read raise.
- **Proposed design**:

  ```python
  class AccessPolicyType(StrEnum):        # models/switch.py
      OPEN = "open"
      MAC_ALLOW_LIST = "mac_allow_list"
      STICKY_MAC = "sticky_mac"
      DOT1X = "dot1x"
      MAC_AUTH = "mac_auth"
      DOT1X_OR_MAC_AUTH = "dot1x_or_mac_auth"
      BLOCKED = "blocked"
  ```

  *`AccessPolicyType`, docstring: the sentence "Port-level admission-control policy (open, MAC-based, or
  802.1X)." is replaced by*

  > Port-level admission-control policy.
  >
  > ``OPEN``: no admission control by address or by authentication. ``MAC_ALLOW_LIST`` and ``STICKY_MAC``: the
  > port admits listed or learned MAC addresses, and no server is asked. ``DOT1X``: 802.1X only. ``MAC_AUTH``: an
  > AAA server decides on the client's MAC address, and 802.1X is not used. ``DOT1X_OR_MAC_AUTH``: either method
  > admits the client; which is tried first is not stated. ``BLOCKED``: the policy admits nobody, while the port
  > itself stays switched on (``SwitchPort.enabled`` is another setting).

  *Added to `PortSecurity.set_access_policy`:*

  > Writing a type takes away every form of access control the type does not name, so the port reads back as
  > written: ``DOT1X`` switches MAC authentication off, and ``OPEN`` removes 802.1X, MAC authentication, the
  > allow list and address learning. *max_macs* is a field of its own and is written as given.
  >
  > Writing ``DOT1X_OR_MAC_AUTH`` keeps the order the port holds between the two methods. For a port that holds
  > none, the driver's docstring states the order it writes, with its source.
  >
  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then the
  > as-found policy where the family commits atomically, otherwise the steps applied before the rejection.

  *Added to `PortSecurity.get_access_policy`:*

  > A combination no member of ``AccessPolicyType`` names (both methods required, say) raises the
  > no-acknowledgement error naming the port and the settings; it never reads as the nearest member.

  | Situation | Error |
  | --- | --- |
  | A type the family cannot set | refused |
  | The port holds a combination no member names, on a read | no-acknowledgement error |
  | The same, on a write | none: the write replaces it |

  *Alternatives.* An ordered pair of methods was considered. The order is documented on some families only, and
  no reviewed need asks for it.
- **Mechanism**: `extend`
  New values of an existing enum. The states cannot be told by any existing value, so
  neither a driver change nor `reuse` is enough. No signature changes.
- **Placement**: promote to `testprotocols`.
- **Affected**: seven switch drivers map the new values. Users of 0.13.0: see "Release and migration".
- **Neutrality evidence**: the two recorded switch lists, in `docs/architecture/l2-switch-protocol-design.md`
  and `docs/architecture/l3-switch-protocol-design.md` ("the switch lists" below).

  | Family | MAC authentication, alone or beside 802.1X | A port that admits nobody |
  | --- | --- | --- |
  | Cisco Catalyst (IOS XE) | command reference: `mab` "Enables MAC authentication bypass on a port" | `authentication port-control force-unauthorized` "Deny all access" |
  | Cisco Meraki MS | Dashboard API `accessPolicyType`: 802.1x, MAC authentication bypass, Hybrid authentication | not established |
  | FortiSwitchOS 7.6 | `auth-order {MAB \| MAB-dot1x \| dot1x-MAB}`, `mac-auth-bypass` | not established |
  | Aruba AOS-CX | REST 10.15 `aaa_auth_precedence`: `dot1x`, `mac-auth` | not established |
  | Juniper Junos (EX) | `mac-radius` under the authenticator interface | not established |
  | TP-Link Omada | Open API, switch 802.1X port information `authType`: 0 none, 1 802.1X, 2 MAC authentication, 3 both | `dot1x` "0: Force unauthorized" |
  | Arista EOS | not established | held by the driver's own reading; page not opened |
  | UniFi | not established; the application has an 802.1X control | not established |
  | Aruba Instant On 1960 | not established; the guide shows 802.1X per port | not established |

  The last two publish no interface for a port's policy. Their drivers refuse both members whole, so the new
  values change nothing there.

  *Device checks:* whether "both" on Omada and Junos means either method admits. Until then those two raise for
  it rather than read `DOT1X_OR_MAC_AUTH`.

### P2 — model `SwitchPort`: a trunk that carries every VLAN, and one that carries none

- **Item**: P2, model `SwitchPort` (`models/switch.py`).
- **Need**: `allowed_vlans=[]` has no stated meaning. Drivers read and write it as "every VLAN". A trunk held
  with an empty list, which carries nothing, reads `[]` as well on one reference driver: the test concludes the
  opposite of the truth. Two others raise.
- **Proposed design**:

  ```python
  @dataclass
  class SwitchPort:                       # models/switch.py; other fields unchanged
      name: str
      mode: PortMode
      allowed_vlans: list[int] = field(default_factory=list[int])
      allows_no_vlan: bool = field(default=False, kw_only=True)
  ```

  *Added to the docstring of `SwitchPort`:*

  > On a trunk, ``allowed_vlans`` is the set of VLANs the port carries, and ``[]`` means every VLAN.
  > ``allows_no_vlan=True`` means that the trunk's list is held empty and the port carries no VLAN of the list;
  > ``allowed_vlans`` is then ``[]``. ``allows_no_vlan=True`` with a non-empty ``allowed_vlans``, or on a port
  > whose mode is not ``PortMode.TRUNK``, is malformed (``ValueError``). A port that is no trunk reads ``False``.
  > A family that cannot hold a trunk with an empty list refuses ``True`` per value.

  Whether an untagged native VLAN still passes on such a trunk is the family's behaviour, which the driver
  states. The flag speaks of the list.

  | Situation | Error |
  | --- | --- |
  | `True` with a VLAN in the list, or on a port that is no trunk | `ValueError` |
  | `True` on a family without the form | refused |

  *Alternatives.* `list[int] | None` was rejected: the released default `[]` would change its meaning, or two
  values would mean "every VLAN".
- **Mechanism**: `defaulted field`
  A driver cannot say it alone: no value of `allowed_vlans` is free.
- **Placement**: promote to `testprotocols`.
- **Affected**: the drivers of the three families below. The others keep `False`.
- **Neutrality evidence**: the switch lists.

  | Family | Every VLAN | No VLAN |
  | --- | --- | --- |
  | Arista EOS | the default | `none`: "VLAN list is empty (no VLANs)" |
  | TP-Link Omada | `networkTagsSetting` "0: Allow All" | "1: Block All" |
  | Cisco Catalyst (IOS XE) | the default | `none`, by the driver's own reading; page not opened |
  | FortiSwitchOS | no trunk switch: a port with an open list and no VLAN tagged reads as an access port | not established |
  | Meraki MS, AOS-CX, Junos (EX) | as their drivers read it | not established |
  | UniFi | "Allow All", by the driver's citation | "Block All", by the driver's citation |
  | Aruba Instant On 1960 | not established | not established |

  The last two publish no interface for port settings: their drivers refuse the members of `SwitchPorts` whole.

  *Device checks:* whether the native VLAN passes on an Arista, Omada and Catalyst trunk with an empty list.
  The outcome is recorded in the two switch designs.

### P3 — model `AggregationMode`: PAgP

- **Item**: P3, model `AggregationMode` (`models/switch.py`).
- **Need**: the enum has `LACP` and `STATIC`. A group negotiated with PAgP reads `STATIC` on one reference driver.
  A static group does not negotiate, so the read is untrue: a test that expects no negotiation on the wire fails
  for a reason it cannot see.
- **Proposed design**:

  ```python
  class AggregationMode(StrEnum):         # models/switch.py
      LACP = "lacp"
      STATIC = "static"
      PAGP = "pagp"
  ```

  *The docstring "Link-aggregation negotiation mode (LACP or static)." is replaced by*

  > Link-aggregation negotiation mode.
  >
  > ``STATIC``: the group does not negotiate. ``LACP`` and ``PAGP``: it negotiates with that protocol, whether
  > this side starts the negotiation or only answers. A write of ``PAGP`` keeps the side the group holds; for a
  > group that holds none, the driver's docstring states which side it writes. A family without the protocol
  > refuses the value.
- **Mechanism**: `extend`
  One new enum value. No existing value is true for the state.
- **Placement**: promote to `testprotocols`.
- **Affected**: one driver reads and writes it; the other switch drivers refuse it on a write.
- **Neutrality evidence**: one reviewed family that documents the word is enough for a new enum value (driver
  rules, P1).

  | Family | Form |
  | --- | --- |
  | Cisco Catalyst (IOS XE) | `channel-group … mode {auto \| desirable}`; `desirable`: "Unconditionally enable PAgP" |
  | Other switch families | their drivers know LACP and static groups only: refused |

### P4 — capability protocol `SwitchQos`: the rules that apply to one port

- **Item**: P4, capability protocol `SwitchQos` (`switch_qos.py`).
- **Need**: the text promises that "The switch holds one rule list and one port set". Most switches hold several
  lists, each on ports of its own. Six of the seven reference drivers that read QoS rules read one list and
  leave the others out. So a test asks which rules the lists on a port hold, reads an empty list, and the port
  marks traffic all the same. A write can also displace a list someone else put on the port.
- **Proposed design**:

  ```python
  @dataclass(frozen=True)
  class PortQosRule:                      # models/switch.py
      rule: QosRule
      managed: bool

  @runtime_checkable
  class SwitchQos(Protocol):              # switch_qos.py; other members unchanged
      def get_port_rules(self, port: str) -> list[PortQosRule]: ...
  ```

  *`PortQosRule`, docstring:*

  > A QoS rule as it applies to one port. ``managed`` is ``True`` where the rule is an entry of the list
  > ``SwitchQos.set_rules`` manages, and ``False`` where it is in another list. The record is read only; no member
  > takes it.

  *`get_port_rules`, whole docstring:*

  > Return the rules of every list bound to *port*, or to the whole switch, that act on the port, whoever made
  > them, in the order in which the device evaluates them.
  >
  > The rules come from any list the device applies to the port: its own, one several ports share, or one for the
  > whole switch. A rule held switched off is returned in its place, with ``enabled=False``. Where a list on the
  > port takes the place of a switch-wide one, only the list that acts is returned. ``[]`` means
  > that no such rule applies. Rules bound to a VLAN or a routed interface can also mark the port's traffic. They are
  > not the port's and are not returned, and no member reads them (``GAPS.md``); the driver's docstring says where
  > the family has them.
  >
  > The read raises the no-acknowledgement error, naming the port and the rule or lists, where a rule that
  > applies cannot be stated by ``QosRule``, or where two lists apply and the family's documentation does not
  > say in which order. Another port's read is not affected. Raises ``KeyError`` for a port the switch does not
  > have.

  *`get_rules`: the sentence "Return the QoS classification rules." is replaced by*

  > Return the one rule list ``set_rules`` manages. Other lists the switch holds are not in it; the driver's
  > docstring says how it knows the managed list. ``get_port_rules`` reports the rules of every list on a port.

  *`get_rule_ports`: the sentence "Return the scope the classification rules take effect on, as ``set_rules``
  sets it." is replaced by*

  > Return the scope the list ``set_rules`` manages takes effect on, as ``set_rules`` sets it.

  *`set_rules`: the sentence "The switch holds one rule list and one port set; the write replaces the list and
  the scope together." is replaced by*

  > This member manages one rule list and one port set; the write replaces the list and the scope together. A
  > list the switch holds beside it is left as held. Where a port of the requested scope holds another list, and
  > the managed one could take effect there only by replacing it, the write is refused per value
  > (``NotSupportedError``), naming the port and that list, and nothing is sent; there is no way out through the
  > contract. ``PortScope.ALL`` covers every port, so one such port is enough.

  **How the three reads relate.** On a port in `get_rule_ports()`, `get_port_rules(port)` contains the rules of
  `get_rules()`, marked `managed=True`, unless a list of the port's own takes their place. It holds more where
  another list applies too, marked `managed=False`. A rule can therefore be seen in two reads. The
  driver rules (P4, item 5) say that every rule is visible in exactly one place, so this is a stated exception:
  the two members answer different questions, `managed` says which entries are the same, and `get_port_rules` has no write.

  | Situation | Error |
  | --- | --- |
  | A port the switch does not have | `KeyError` |
  | A rule that applies cannot be stated, or two lists apply in no documented order | no-acknowledgement error, that port only |
  | `set_rules` would displace another list on a port | refused |
  | The family has no read of what applies to a port | the member is refused whole (`NotSupportedError`) |

  A per-port write is not included. No test asks for it yet.
- **Mechanism**: `extend`
  The managed list cannot say what applies to a port, and widening `get_rules` would
  break its pairing with `set_rules`.
- **Placement**: promote to `testprotocols`.
- **Affected**: every `SwitchQos` driver gains a member. `set_rules` newly refuses a displacement. An entry in
  `GAPS.md` records the rules bound to a VLAN or a routed interface, which no member reads.
- **Neutrality evidence**: the switch lists.

  | Family | Lists held, and what the driver reads today |
  | --- | --- |
  | Cisco Catalyst (IOS XE), Arista EOS | a policy per interface; only the policy of the driver's name is read |
  | Aruba AOS-CX | a policy per port, and one for the switch, which acts on every port without a policy of its own (by the driver's reading); the driver reads its own and the switch-wide one |
  | FortiSwitchOS | an ACL policy names `ingress-interface` ports, or `ingress-interface-all`; the driver reads the policies it marked |
  | Juniper Junos (EX) | a filter per interface; the driver reads its own |
  | TP-Link Omada | rules bound to ports or aggregates; the driver leaves these out |
  | Cisco Meraki MS | one rule list for the network, with no port field: it applies to every port |
  | UniFi | rules per port or port profile, by the driver's citation; no published interface, so every member is refused whole |
  | Aruba Instant On 1960 | an ACL bound to an interface assigns a queue; a rule that marks is not established; no published interface, so every member is refused whole |

  Expected to implement the read: six of seven families on the routing-switch list, and five of seven on the
  access-switch list. That is a majority of both. *Device checks:* the order in which FortiSwitch evaluates two
  policies that name one port, and in which Omada evaluates port rules beside its general ones.

### P5 — model `PortLinkConfig`: several advertised speeds

- **Item**: P5, model `PortLinkConfig` (`models/router.py`) and capability protocol `PortLink`.
- **Need**: `speed_mbps` holds one speed. A negotiating port can be limited to several. Two reference drivers read
  such a port as "not restricted", which is untrue: a test that expects 1000 Mbit/s blames the link partner. Two
  others raise, so the port cannot be read at all.
- **Proposed design**:

  ```python
  @dataclass(frozen=True)
  class PortLinkConfig:                   # models/router.py
      auto_negotiate: bool
      speeds_mbps: frozenset[int] = frozenset()
      duplex: Duplex | None = None
  ```

  `speeds_mbps` takes the place of `speed_mbps`, which goes. The record is new in 0.14.0.

  *`PortLinkConfig`: the sentences from "With ``auto_negotiate=True``" to "both are then required
  (``ValueError``)." are replaced by*

  > *speeds_mbps* are speeds in Mbit/s, a set without an order. With ``auto_negotiate=True`` they are the
  > speeds the port advertises, an empty set meaning no restriction, and *duplex* is the only duplex mode
  > advertised, ``None`` meaning no restriction. With ``auto_negotiate=False`` the port is forced: exactly one speed and a *duplex* are required (``ValueError`` otherwise).

  *`PortLink.set_port_link`: the sentences from "With ``auto_negotiate=True``" to "both are then required
  (``ValueError``)." are replaced by*

  > ``PortLinkConfig`` states what its values mean with negotiation on and off. A family that can restrict
  > negotiation to one speed only refuses several per value.

  *`PortLink.get_port_link`: "with both values ``None``" becomes*

  > with an empty ``speeds_mbps`` and ``duplex=None``

  | `auto_negotiate` | `speeds_mbps` | `duplex` | Meaning |
  | --- | --- | --- | --- |
  | `True` | empty | `None` | negotiates freely |
  | `True` | `{1000}` | `None` | advertises 1000 only |
  | `True` | `{100, 1000}` | `None` | advertises both |
  | `False` | `{1000}` | `FULL` | forced |
  | `False` | empty or several, or `duplex=None` | any | `ValueError` |

  A list that names every speed the port supports is a restriction as held. Whether a family stores it so, or
  stores nothing, is a normalisation the driver states.
- **Mechanism**: `extend`
  A field of an unreleased record is replaced. A second field beside `speed_mbps` would
  give one setting two places.
- **Placement**: promote to `testprotocols`.
- **Affected**: every `PortLink` driver, mostly mechanical.
- **Neutrality evidence**: the ratified managed-router list, with one switch line.

  | Family | Form | Today's read of several |
  | --- | --- | --- |
  | H3C Comware 7 | `speed auto { 10 \| 100 \| 1000 } *` | not restricted (untrue) |
  | Ekinops OneOS6 | `speed auto 10 100` | not restricted (untrue) |
  | Huawei VRP | `auto speed { 10 \| 100 \| 1000 } *` | raises |
  | MikroTik RouterOS | `advertise`, a list of link modes | raises |
  | Cisco IOS XE (Catalyst) | `speed auto [10 \| 100 \| …]` | no `PortLink` driver |
  | Cisco IOS XE (router) | `speed auto`; a restriction is not documented | none |
  | Nokia SR OS | `autonegotiate limited` advertises the one configured speed | none: one only |
  | Juniper Junos, FortiOS | no restriction the driver writes | none |

  The first four hold several. The others refuse more than one, and where they do so today they refuse any.

### P6 — model `InterfaceDhcpConfig`: several gateways or none, and what open bounds mean

- **Item**: P6, model `InterfaceDhcpConfig` (`models/switch_routing.py`) and capability protocol `InterfaceDhcp`.
- **Need**: three points of the same record, and one sentence of its write.
  - A pool can hand out several gateways. `gateway` holds one, so the read raises over an ordinary pool.
  - A pool can hand out no gateway, as for a network that is meant to stay isolated. The record takes a network
    and a gateway or neither, so the read raises, and with it every write of that interface but a removal.
  - `pool_start=None` and `pool_end=None` mean the whole pool subnet minus the reserved ranges. Drivers read
    that in three ways: with the gateway's own address, without it, or from the address after it. A test that
    counts leases gets different answers. One device refuses the strict reading.
  - The text fixes the order in which a removal takes its steps. The driver rules (P1) leave that to the driver.
- **Proposed design**:

  ```python
  @dataclass
  class InterfaceDhcpConfig:              # models/switch_routing.py; other fields unchanged
      interface: str
      pool_start: str | None = None
      pool_end: str | None = None
      network: str | None = None
      gateways: list[str] = field(default_factory=list[str])
  ```

  `gateways` takes the place of `gateway`, which goes. The field is new in 0.14.0; 0.13.0 has none.

  *`InterfaceDhcpConfig`: "In server mode *network* (a CIDR) is the pool's subnet and *gateway* the default
  gateway the server hands out; they are ``None`` in the other modes." is replaced by*

  > In server mode *network* (a CIDR) is the pool's subnet and *gateways* the default gateways the server hands
  > out, in order, the first preferred; ``[]`` beside a *network* means that it hands out none. In the other
  > modes *network* is ``None`` and *gateways* is ``[]``. A family whose pool holds fewer gateways than given
  > refuses the list per value.
  >
  > On a family whose server hands out an address of its own where its pool names no gateway, the read reports
  > that address. ``[]`` is written there in the form that turns this off, and refused per value where the family
  > has no such form.

  *"When they are absent the driver derives the pool from the interface's address." is replaced by*

  > Without a *network* the driver derives the pool from the interface's address: the interface's subnet, and
  > the interface's own address as the gateway. ``gateways=[]`` does not mean "none" there.

  *The rule "Both or neither: one given without the other is invalid input" is replaced by*

  > Gateways without a *network* are invalid input, ``ValueError`` before any I/O.

  *`set_interface_dhcp`: the sentences on the pool, from "the pool is the config's *network* and *gateway* when
  both are given" to "One of the two given without the other is invalid input", are replaced by*

  > In server mode with a *network*, the pool is that *network* with *gateways*, written as given; ``[]`` makes
  > it a pool that hands out no gateway. Without a *network* (the deprecated form, ``InterfaceDhcpConfig``), the
  > pool is the interface's subnet and hands out the interface's own address as the gateway. Gateways without a *network* are invalid input: ``ValueError``
  > before any device I/O.

  In the other sentences of the record, of `set_interface_dhcp` and of `get_interface_dhcp`, "*gateway*" becomes
  "*gateways*". The deprecated form, in the record and in its row of `DEPRECATIONS.md`, is a server-mode config
  without a *network*; *gateways* never becomes required, since ``[]`` has a meaning of its own.

  *`InterfaceDhcpConfig`: "``None`` means the whole pool subnet (*network* when given, otherwise the interface's)
  minus the reserved ranges." is replaced by*

  > ``None`` means the widest range the device's own form holds in the pool subnet (*network* when given,
  > otherwise the interface's), minus the reserved ranges. Whether that range includes the gateways' own
  > addresses is the family's, and the driver's docstring states it. A test that needs exact bounds gives them.

  *`set_interface_dhcp`: "``DISABLED`` takes several steps: the interface's server or relay lines, the pool, then
  each global excluded range inside the pool's subnet; a step rejected raises naming it." is replaced by*

  > ``DISABLED`` takes several steps; a step rejected raises naming it.

  | Situation | Error |
  | --- | --- |
  | `gateways` without a `network` | `ValueError` |
  | `network` with `gateways=[]`, on a family that then hands out an address of its own and cannot turn it off | refused, naming that address |
  | More gateways than the family's pool holds | refused |
- **Mechanism**: `extend`
  A field of an unreleased form is replaced. Keeping `gateway` beside a list would give
  one setting two places.
- **Placement**: promote to `testprotocols`.
- **Affected**: every `InterfaceDhcp` driver, mechanical in most; one stated line each on the bounds, and one on
  what the server hands out where its pool names no gateway.
  `VlanConfig` is unchanged: its gateway is the appliance's own address.
- **Neutrality evidence**: the reviewed families of `InterfaceDhcp`.

  | Family | Gateways a pool holds | `None` bounds today |
  | --- | --- | --- |
  | Cisco IOS XE | `default-router`, up to 8 | with the gateway's address |
  | Huawei VRP | `gateway-list`, up to 8 | with |
  | H3C Comware 7 | `gateway-list`, a list | with |
  | Nokia SR OS | "Up to four IP addresses" | without |
  | Cisco Meraki MS | `dhcpDefaultRouterIps`, example with two | not recorded here |
  | AVM FRITZ!OS | TR-064 `NewIPRouters` | with (device check) |
  | Juniper Junos | a list, by the driver's reading | without |
  | Ekinops OneOS6, Arista EOS, OpenWrt, prplOS | one, by their drivers | with (prplOS: device check) |
  | FortiOS, RouterOS | one, by their drivers | without |
  | RDK-B | one | from the address after the gateway: the device refuses a start at or below it |

  *A pool that names no gateway.* Where the gateway is a setting of its own, the pool can be held without it: on
  Cisco IOS XE `default-router` is an "(Optional)" step of the pool's configuration (IP Addressing Configuration
  Guide, Cisco IOS XE 17.x, "Configuring the Cisco IOS XE DHCP Server", "Configuring a DHCP Address Pool", step 14). What the server then hands out is not
  established for every family.

  *Before the merge of the `feat:` PR:* for each family, a page of its documentation, or a device, shows what a
  pool without a gateway hands out. Until then the family's read raises over such a pool, and ``[]`` is refused
  per value. A driver never reports ``[]`` on an assumption.

### P7 — models `DhcpReservation` and `DhcpOption`: their own switch

- **Item**: P7, models `DhcpReservation` and `DhcpOption` (`models/sdwan_appliance.py`).
- **Need**: several families hold a reservation or an option switched off. The records have no field for it, so
  the read of the whole interface raises over one such entry.
- **Proposed design**: the shape of `docs/proposals/2026-12-18-own-state-per-object.md`.

  ```python
  @dataclass
  class DhcpOption:                       # models/sdwan_appliance.py
      code: int
      type: DhcpOptionType
      value: str
      enabled: bool = field(default=True, kw_only=True)

  @dataclass
  class DhcpReservation:                  # models/sdwan_appliance.py
      mac: str
      ip: str
      name: str = ""
      enabled: bool = field(default=True, kw_only=True)
  ```

  *Added to `DhcpReservation`, and to `DhcpOption` with "option" for "reservation":*

  > ``enabled`` is the reservation's own switch as configured: ``False`` means the device holds the reservation
  > switched off by its own setting; ``True`` otherwise, also on a family whose reservations have no such
  > setting. A family without the switch refuses ``False`` per value. It is not part of the key.

  The fields also reach `VlanConfig.reservations` and `VlanConfig.dhcp_options`. The state of the server stays
  `InterfaceDhcpConfig.enabled`; a server switched off does not switch its entries off.
- **Mechanism**: `defaulted field`
- **Placement**: promote to `testprotocols`.
- **Affected**: five drivers fill and write it; the others read `True` and refuse `False`.
- **Neutrality evidence**: a new field needs two reviewed families; both records have them.

  | Family | Reservation | Option |
  | --- | --- | --- |
  | prplOS | `StaticAddress` `Enable`, default false | `Option` `Enable`, default false |
  | RDK-B | `StaticAddress` `Enable`, writable | by the driver's reading |
  | OpenWrt | host section `enable`, default 1 | not established |
  | MikroTik RouterOS | `disabled`, the general flag of an entry | by the driver's reading |
  | Other families | no switch found in their drivers | the same |

  On prplOS an entry created without a statement is off, so its driver sends `Enable` with every new entry.

### P8 — model `StaticRoute`: a route that discards traffic

- **Item**: P8, model `StaticRoute` (`models/sdwan_appliance.py`) and capability protocol `StaticRoutes`.
- **Need**: a route that drops its traffic is ordinary beside summaries and BGP. The record cannot state it, so
  `list_static_routes` raises, and one such route hides every other. A test cannot create one either. Devices
  differ in one more point: some tell the sender with an ICMP unreachable message, some stay silent, and several
  can do both. A test that removes such a route must be able to put the same one back.
- **Proposed design**:

  ```python
  class DiscardNotice(StrEnum):           # models/sdwan_appliance.py
      SENT = "sent"
      SILENT = "silent"
      UNSTATED = "unstated"

  @dataclass(kw_only=True)
  class StaticRoute:                      # models/sdwan_appliance.py; other fields unchanged
      destination_cidr: str
      gateway: str | None
      interface: str | None
      vrf: str | None = None
      discard: bool = False
      discard_notice: DiscardNotice | None = None
  ```

  *`DiscardNotice`, docstring:*

  > Whether the device tells the sender that a discard route dropped its packet. ``SENT``: it is set to send an
  > ICMP unreachable message; it may limit their rate. ``SILENT``: it sends none. ``UNSTATED``: the record does not
  > say which.

  *`StaticRoute`: "At least one of the two is given: both ``None`` is malformed (``ValueError``) in every
  family." is replaced by*

  > ``discard=True`` is a route with no next hop: the device drops the traffic. ``gateway`` and ``interface`` are
  > then both ``None``; one given with ``discard=True``, or both ``None`` with ``discard=False``, is malformed
  > (``ValueError``) in every family. A family that writes the route as a next hop through a null interface reads
  > it as ``discard=True`` and refuses that interface's name in ``interface`` per value, naming ``discard``. A
  > family that has no such route refuses ``True`` per value.
  >
  > ``discard_notice`` says whether the sender is told. It is given exactly when ``discard`` is ``True``: ``None``
  > means that the entry is no discard route, and any other combination is malformed (``ValueError``) in every
  > family. It is not part of the key.
  >
  > A read gives ``UNSTATED`` only where neither the held configuration nor the family's documentation shows
  > which applies; the driver's docstring says so and names the open question. In a request ``UNSTATED`` has the
  > same meaning: the caller makes no statement. The driver writes the route and touches no setting that decides
  > the notice. A family takes exactly the values its read can give for such a route and refuses the others
  > per value, so every entry a read returned can be written again and reads the same.

  *Added to the paragraph on identity:*

  > The discard route of a destination is the entry whose ``gateway`` and ``interface`` are both ``None``; no other
  > entry has that key, so ``discard`` adds no argument to a removal.

  *`add_static_route`: "An entry whose ``gateway`` and ``interface`` are both ``None`` is malformed
  (``ValueError``)." is replaced by*

  > An entry whose ``gateway`` and ``interface`` are both ``None`` is malformed (``ValueError``) unless
  > ``discard`` is ``True``.
  >
  > ``discard_notice`` is a non-key field: where the destination already holds a discard route, writing the other
  > value changes that route and adds no second one. On a family where one setting decides the notice for every
  > discard route (a setting of the null interface, say), a value other than the one in effect is written there,
  > and every other discard route reads the new value too; the driver states that reach in a ``lossy:`` line
  > ("Shared-object scope"), which also names the order of the two steps. A value equal to the one in effect
  > leaves the setting alone.
  >
  > Writing that setting is one of the steps the failure outcome covers. After a rejection the setting and the
  > entry are as found where the family commits atomically; otherwise the steps applied before the rejection stay,
  > the setting included where it was written first.

  *Added to `remove_static_route`, key form:*

  > ``gateway=None`` with ``interface=None`` names the discard route of the destination, whatever its
  > ``discard_notice``. A setting that decides the notice for every discard route stays as held.

  *`list_static_routes`: "a discard or blackhole entry," is deleted from the entries that raise.*

  **The key.** The flag belongs to the identity: a discard route and a routed entry for one destination are two
  entries. It needs no place in the tuple, because the two `None` values already say it. So changing a route
  between the two is a removal and an add, as for any next hop. A family that holds one entry per destination
  cannot hold both; there the add is refused while the other is held, naming it (driver rules, P1). The notice is
  no part of the key: it is a property of the route, or of the device. Should a device hold two discard entries
  for one destination, they are two entries of one key, and the present rule for those applies.

  `distance`, `tag`, `name`, `enabled` and `probe` apply as on any entry, and are refused where the family's
  discard route cannot hold them.

  | Situation | Error |
  | --- | --- |
  | `discard=True` with a next hop; `False` without one | `ValueError` |
  | `discard=True` without `discard_notice`; `discard_notice` with `discard=False` | `ValueError` |
  | A `discard_notice` the family's read cannot give | refused, naming the values it takes |
  | The null interface's own name in `interface` | refused, naming `discard` |
  | A removal with both `None` and no discard route held | `KeyError` |

  **Why `UNSTATED` in a request.** The rule on the cannot-tell member says "An enum a caller passes has no
  cannot-tell member" (`docs/architecture/precise-types-design.md`). This item asks for an exception to it (open
  point 7). The reason is the one recorded for `SecretForm`: one record is read and written, and a read must be
  able to be written back unchanged. The difference: `SecretForm.UNREADABLE` is rejected on a write, while
  `UNSTATED` is taken and means that the driver touches no setting that decides the notice. A family takes it only
  where its read can give nothing else. The `feat:` PR records the exception in that section, beside `SecretForm`.

  *Alternatives.* A flag that does not speak of the notice was rejected: the read would hide what the device does,
  and a removed route could come back as the other kind. A `bool | None` was rejected: `None` would mean both "no
  discard route" and "cannot tell". A refusal of `UNSTATED` was rejected: on the families that read it, no discard
  route could be put back. Two enums, one for requests with an `AS_HELD` and one for results, were rejected: one
  record serves the read and the write, so every test would have to translate a route before putting it back.
- **Mechanism**: `defaulted field`
  Two fields. No existing value is free: both `None` is an error today.
- **Placement**: promote to `testprotocols`.
- **Affected**: fifteen drivers stop raising and gain the write. Code that builds or compares other routes is
  unaffected: both fields have a default and read it there. The entries of 2026-12-09 and 2026-12-15 in `GAPS.md`
  lose this case.
- **Neutrality evidence**: the reviewed families of `StaticRoutes`.

  | Family | Form of the route | What decides the notice | Reads and takes |
  | --- | --- | --- | --- |
  | Cisco IOS XE (router, Catalyst) | `ip route … Null0` | the null interface, one for the device (IP Routing Configuration Guide, Cisco IOS XE 17.x, "Configuring Virtual Interfaces", section "Null Interfaces"): "By default, a packet sent to the null interface causes the router to respond by sending an Internet Control Message Protocol (ICMP) unreachable message"; `no ip unreachables` stops it | IPv4: `SENT`, `SILENT`; a change reaches every null route. IPv6: `UNSTATED`, until the check below |
  | Juniper Junos (router, EX) | `discard` or `reject`, one per route | the statement: `discard` "do not send ICMP (or ICMPv6) unreachable messages", `reject` "send ICMP (or ICMPv6) unreachable messages" | `SENT`, `SILENT`, per route |
  | Nokia SR OS | a `blackhole` entry | its own `generate-icmp`: "Send ICMP unreachable messages when received packets match a static route with black-hole next-hop", default false | `SENT`, `SILENT`, per route |
  | Aruba AOS-CX | next hop `type` `nullroute` or `reject` | the type: `reject` "discarded and corresponding ICMP unreachable messages sent to the sender", `nullroute` "silently discarded" | `SENT`, `SILENT`, per route |
  | Cisco Catalyst SD-WAN | the choice "Null 0" | fixed: "All packets sent to this interface are dropped without sending any ICMP messages" | `SILENT`; the others refused |
  | Ekinops OneOS6 | `null 0` as the next hop | not established. `ip unreachables` is an interface setting, on by default; no page says that it holds for the null interface | `UNSTATED`; the others refused |
  | Huawei VRP | `ip route-static … NULL 0` | not established. `icmp blackhole unreachable send`, off by default, is documented "when a tracert packet matches an IPv4 blackhole route" only | `UNSTATED`; the others refused |
  | Arista EOS | route table prints "directly connected, Null0" | not established: "drops all inbound packets" | `UNSTATED`; the others refused |
  | FortiOS (router, appliance), FortiSwitchOS | `set blackhole [enable \| disable]` | not established: "dropping all packets that match this route" (FortiSwitchOS) | `UNSTATED`; the others refused |
  | H3C Comware 7, MikroTik RouterOS | a null interface; a `blackhole` flag, by their drivers' reading | not established | `UNSTATED`; the others refused |

  Four operating systems document both kinds. On none of their pages does one destination hold both at once. The
  remaining families of `StaticRoutes` show no discard route and refuse `discard=True`.

  *Device checks:* whether a packet to a discard route is answered on OneOS6, VRP, Arista, FortiOS, FortiSwitchOS,
  Comware and RouterOS, and which setting decides it; whether Catalyst SD-WAN stays silent as its guide says; and
  whether IOS XE follows the same setting for IPv6, whose null routes read `UNSTATED` until then. A check that
  settles a family replaces its `UNSTATED` by the value or the setting found.

### P9 — capability protocol `OperatorLogin`: a whole protocol, and no check, as a source

- **Item**: P9, capability protocol `OperatorLogin` (`operator_login.py`) and model `AaaProtocol`
  (`models/radius.py`).
- **Need**: a source is a server name or `LOCAL_ACCOUNTS`. Two common entries fit neither:
  - "every server of this protocol". A driver that expands it to names loses the point: a server registered later
    is used too. Another raises.
  - "no check": the operator is let in, or the command runs, once the earlier sources cannot be reached. This is
    the entry a security test looks for, and the read raises over it.
- **Proposed design**:

  ```python
  class AaaProtocol(Enum):                # models/radius.py; was a StrEnum
      RADIUS = "radius"
      TACACS_PLUS = "tacacs+"

      @property
      def default_port(self) -> int:
          return 1812 if self is AaaProtocol.RADIUS else 49

  class NoCheck(Enum):                    # operator_login.py
      NO_CHECK = "no_check"

  NO_CHECK: Final = NoCheck.NO_CHECK

  LoginSource = str | LocalAccounts | AaaProtocol | NoCheck
  ```

  The signatures of the two order pairs keep `LoginSource` and so take the new values.

  **Never equal to a server name.** A server can be named `radius`. `AaaProtocol` is a `StrEnum` today, so
  `AaaProtocol.RADIUS == "radius"` holds and an order could not tell the two apart. It therefore becomes a plain
  `Enum`, as `LocalAccounts` is, and so is `NoCheck`. `AaaProtocol` is new in 0.14.0. What goes is its use as
  text: code that needs the word takes `.value`.

  *Added to the docstring of `AaaProtocol`:*

  > Deliberately a plain ``Enum``, not a ``StrEnum``: as a login source it never compares equal to a server name.

  *`NoCheck`, docstring:*

  > The entry of a login or authorization order that admits without a check. A plain ``Enum``: it never compares
  > equal to a server name.

  *Added to the class docstring of `OperatorLogin`:*

  > An ``AaaProtocol`` in an order means every server of that protocol the device holds switched on, in the order
  > the device tries them, a server registered later included. It is read and accepted with no server registered.
  > ``AaaClient.set_server_order`` sets which of them is asked first. ``NO_CHECK`` means
  > that an operator, or a command, that reaches this entry is admitted without a check; nothing after it is
  > tried. It is not ``None`` (nothing configured), and it is not ``RemoteLoginAuth.NONE``, the mode of one line.
  > A family whose form takes it as the last entry only refuses another place per value.
  >
  > One held order has one reading: each entry is reported in the form the device stores. A protocol the device
  > stores reads as its ``AaaProtocol``, never as the names of the servers behind it. On a family whose order names
  > protocols and never servers, a server name is refused per value (``NotSupportedError``), registered or not,
  > and the message names the ``AaaProtocol`` to write. On a family whose order names servers, or a scheme,
  > template or group that stands for one registered server, the read reports the server's name, and an
  > ``AaaProtocol`` is refused per value, the message asking for server names. A family that stores both forms
  > takes both. This holds for each order by itself: the login order, command authorization and accounting of one
  > family can differ in form.

  **Which families this reaches.** Two of the eight store protocols only in the login order. Their drivers turn
  the protocol into server names today, and read the names back as if the device held them. They now report the
  protocol. Four others name a server, or an object that stands for one, and keep names. Two store both forms.
  The evidence lists them for each order. `OperatorLogin` is not in 0.13.0, so no released caller migrates; users
  of `main` find a line under "Release and migration".

  **Which server is asked first.** On the two families the caller writes `[AaaProtocol.RADIUS, LOCAL_ACCOUNTS]`
  and sets the order inside the protocol with `AaaClient.set_server_order(AaaProtocol.RADIUS, ["r2", "r1"])`;
  `get_server_order` reads it. The order cannot take some servers of a protocol and leave others out. A test that
  needs that registers only the servers it wants, or switches the others off.

  *`get_login_order`: the sentence that begins "Where the family holds one order for the servers of a protocol"
  is replaced by*

  > Where the order names servers and the family tries them in its one order for the protocol
  > (``AaaClient.get_server_order(protocol)`` returns a list), it reports them in that order, so the two members
  > read one device list. An ``AaaProtocol`` entry says nothing of the order among its servers.

  *`set_login_order`: the paragraph on that same order, in the wording the driver rules (P5) give it, begins*

  > Where the login order names servers and the family holds one order for the servers of a protocol

  *Module docstring of `operator_login.py`: "each expressed as an ordered list of server names registered on the
  device's ``AaaClient`` registry" becomes*

  > each expressed as an ordered list of sources: server names registered on the device's ``AaaClient`` registry,
  > or a whole protocol

  *`set_login_order`: "Each entry is a server name registered on ``AaaClient`` or ``LOCAL_ACCOUNTS``;" becomes*

  > Each entry is a ``LoginSource``: a server name registered on ``AaaClient``, ``LOCAL_ACCOUNTS``, an
  > ``AaaProtocol`` or ``NO_CHECK``;

  *`set_command_authorization`: "(server names or ``LOCAL_ACCOUNTS``)" becomes*

  > (``LoginSource`` entries)

  | Situation | Error |
  | --- | --- |
  | `[]` | `ValueError`, as today |
  | A server name, on a family whose order names protocols only | refused, the message naming the `AaaProtocol` |
  | An `AaaProtocol`, on a family whose order names servers only | refused, the message asking for server names |
  | A server name that is not registered, on any other family | `KeyError` |
  | Another source the family's order cannot hold; `NO_CHECK` where the form does not exist, or in a place the form does not take | refused |
  | A held entry that is none of the four (a line password as a source, say), on a read | no-acknowledgement error |

  A password held outside the accounts, as an entry of an order, stays such a held entry: this proposal does
  not add a source for it.

  *Alternatives.* Reading server names on the families that store the protocol only was rejected. The test would
  see a list the device does not hold, a server registered later would join it unannounced, and an order over a
  protocol with no server could not be read. A member `EVERY_RADIUS_SERVER` in an enum of its own would leave
  `AaaProtocol` alone, but would name each protocol twice.
- **Mechanism**: `extend`
  The closed set of sources grows. A driver cannot state either entry with a name.
- **Placement**: promote to `testprotocols`.
- **Affected**: eight router drivers; every use of `AaaProtocol` as text.
- **Neutrality evidence**: the ratified managed-router list.

  | Family | Login order | Reads as | No check |
  | --- | --- | --- | --- |
  | Juniper Junos | `authentication-order [method1 method2...]`: `radius`, `tacplus`, `password` | the protocol only | not established |
  | Nokia SR OS | `authentication-order`: "The default order is [radius tacplus ldap local]" | the protocol only | not established |
  | Cisco IOS XE | `group radius`, `group tacacs+`, or a named group | both forms | `none` as the final method |
  | Ekinops OneOS6 | "If the radius keyword is added, all the RADIUS servers are used in the order they are configured", or a named group | both forms | not established |
  | Huawei VRP | the method `radius` or `hwtacacs`, with the one server template the domain binds for it | the server's name: the template stands for it | `authentication-mode … none`; `authorization-cmd … [none]` |
  | H3C Comware 7 | `radius-scheme` or `hwtacacs-scheme` with the scheme's name | the server's name: the scheme stands for it | `authentication login … [ none ]` |
  | FortiOS | a user group whose members are the servers | server names | not established |
  | MikroTik RouterOS | a switch for RADIUS logins, and the service `login` on each server entry that takes part | server names: the entries are chosen one by one | not established |

  VRP and Comware hold several real servers in one template or scheme. A registered server of this contract is the
  whole template or scheme there, so its name is what the device stores in the order. RouterOS has a protocol-wide
  switch, but it reaches only the entries marked for logins, so "every RADIUS server" would be untrue.

  Command authorization, by the drivers' reading except where the forms above are quoted:

  | Family | Command authorization | Reads as |
  | --- | --- | --- |
  | Juniper Junos | the profile of the TACACS+ servers, switched on for all of them | the protocol only |
  | Nokia SR OS | a switch per protocol: "Enable RADIUS authorization" | the protocol only |
  | Cisco IOS XE, Ekinops OneOS6 | a method list per level, as for the login; OneOS6 with TACACS+ only | both forms |
  | Huawei VRP, H3C Comware 7 | HWTACACS, through the bound template or the named scheme | the server's name |
  | FortiOS | a switch on each TACACS+ server entry | server names |
  | MikroTik RouterOS | follows the login order | server names |

  Each value has two families, and an enum value needs one (driver rules, P1).
  *Device check:* whether IOS XE takes a method after `none`; its reference names it as the final one.

### P10 — capability protocol `OperatorLogin`: accounting of sessions and of commands

- **Item**: P10, capability protocol `OperatorLogin` (`operator_login.py`).
- **Need**: `get_accounting` answers for "operator sessions and commands" together. Most families hold two
  settings. A device that accounts logins to a server and commands to none has no true answer: some drivers read
  one, some the other. A test for "is every command recorded?" can pass on a device that records logins only.
- **Proposed design**:

  ```python
  class AccountingScope(StrEnum):         # operator_login.py
      SESSIONS = "sessions"
      COMMANDS = "commands"

  AccountingServer = str | AaaProtocol

  @runtime_checkable
  class OperatorLogin(Protocol):          # other members unchanged
      def get_accounting(
          self, *, scope: AccountingScope, level: int | None
      ) -> list[AccountingServer]: ...

      def set_accounting(
          self, servers: list[AccountingServer], *, scope: AccountingScope, level: int | None
      ) -> None: ...
  ```

  *`AccountingScope`, docstring:*

  > What an accounting record reports: ``SESSIONS``, that an operator logged in or out; ``COMMANDS``, each command
  > an operator ran.

  *`get_accounting`: the sentence "Return the servers operator sessions and commands are accounted to; ``[]`` =
  none." is replaced by*

  > Return the servers *scope* is accounted to. ``[]`` means that it is accounted to no server, whether nothing
  > is configured or accounting is explicitly off. Each entry is reported in the form the device stores, as in the
  > login order (class docstring): a whole protocol reads as its ``AaaProtocol``, which is not ``[]``, also while
  > no server of the protocol is registered.
  >
  > *level* belongs to ``COMMANDS``. With ``SESSIONS`` it is ``None``, a session having no level; a number is a
  > caller error (``ValueError``). It stays required in both.

  *`set_accounting`: "Replace the accounting servers (registered server names), for *level*." and "The servers
  account the commands of every privilege level the family accounts separately; ``level=None`` writes every such
  level. ``[]`` means "no accounting" and is the way to take the servers away; it stays valid." are replaced by*

  > Replace the servers *scope* is accounted to: registered server names, or a whole protocol. A family that
  > stores one form only refuses the other per value, naming the form it takes. With ``COMMANDS``,
  > ``level=None`` writes every privilege level the family accounts separately. ``[]`` ends the accounting of
  > *scope* and leaves the other scope as held. ``LOCAL_ACCOUNTS`` and ``NO_CHECK`` are no accounting servers and
  > are malformed (``ValueError``). Which of several servers get a record, the first that answers or each, is the
  > family's, and the driver's docstring states it.
  >
  > A family that does not account *scope* refuses a non-empty list per value; its read gives ``[]``. On a family
  > that holds one server list for both scopes, a write of one scope's servers changes the other's as well: the
  > write is sent and the driver states it in a ``lossy:`` line ("Shared-object scope"). ``[]`` there switches off
  > the scope alone, and the list goes with the last one.

  Other texts that name `set_accounting([], level=…)`, those the driver rules leave in place, gain `scope=`.

  | Member | Empty means |
  | --- | --- |
  | login order, command authorization | `[]` is a `ValueError`; "nothing configured" is `None`; "admit unchecked" is `[NO_CHECK]` |
  | accounting | `[]`: this scope is accounted to no server; there is no `None` |

  Accounting has no `None` because "nothing configured" and "off" have one effect: no record is sent.

  | Situation | Error |
  | --- | --- |
  | A number as `level` with `SESSIONS`; `LOCAL_ACCOUNTS` or `NO_CHECK` | `ValueError` |
  | A server name where the family accounts per protocol; an `AaaProtocol` where it names servers | refused, naming the other form |
  | A server name that is not registered, on any other family | `KeyError` |
  | A scope or a level the family does not account | refused |
  | Levels that hold different servers, read with `level=None` | no-acknowledgement error, as today |
  | The pages do not show whether the family accounts the scope | refused (`NotSupportedError`), read and write, saying so |

  *Alternatives.* Two pairs of members (`get_session_accounting`, …) would drop the `level` rule but add two
  members. A default for `level` with `SESSIONS` would let a caller of `COMMANDS` forget it.
- **Mechanism**: `extend`
  A required argument on two unreleased members. No existing argument separates the two.
- **Placement**: promote to `testprotocols`.
- **Affected**: eight router drivers; `AaaServerConfig`, whose text names `OperatorLogin.set_accounting`.
- **Neutrality evidence**: the ratified managed-router list.

  | Family | Sessions | Commands |
  | --- | --- | --- |
  | Cisco IOS XE | `aaa accounting exec` | `aaa accounting commands level`; `none` "Disables accounting" |
  | Ekinops OneOS6 | `aaa accounting exec default start-stop` | `aaa accounting command <level> default stop-only` |
  | Huawei VRP | `accounting-scheme` | `cmd recording-scheme` with `recording-mode hwtacacs`; no driver writes it yet |
  | H3C Comware 7 | `accounting login` | `accounting command hwtacacs-scheme`, TACACS+ only |
  | Juniper Junos | an event of `system accounting` | another event; one destination list for both. A destination that names no server is the whole protocol |
  | Nokia SR OS | TACACS+: "a user logs in to request access to the network"; RADIUS: not established | RADIUS: "Each command issued on the router generates a record sent to the RADIUS server"; TACACS+ too |
  | FortiOS | RADIUS `accounting-server`; TACACS+ filter `login-audit`, by the driver's reading | TACACS+ filter `cli-cmd-audit`, by the driver's reading |
  | MikroTik RouterOS | the user service's `accounting` switch, by the driver's reading | none: refused |

  Seven of eight hold both scopes. The form of an entry is not always that of the login order:

  | Family | Accounting names | Reads as |
  | --- | --- | --- |
  | Nokia SR OS | a protocol: "Enable RADIUS command accounting", and a switch for TACACS+ | the protocol only |
  | Juniper Junos | a destination per protocol, with or without a list of servers | both forms, unlike its login order |
  | Cisco IOS XE, Ekinops OneOS6 | a named group, or every server of the protocol | both forms |
  | Huawei VRP, H3C Comware 7 | the bound template or the named scheme | the server's name |
  | FortiOS | server entries, by the driver's reading | server names |
  | MikroTik RouterOS | one switch, for the entries marked for logins | server names, all of them or none |

  *Device check:* what an SR OS router with TACACS+ accounting sends at a login.

### P11 — model `RemoteLoginAuthKind`: a line with an order of its own

- **Item**: P11, model `RemoteLoginAuthKind` (`models/router.py`) and capability protocol `OperatorLogin`.
- **Need**: `UNKNOWN` is "a mode word the driver does not recognise". Two reference drivers also return it for a
  line that uses a login order of its own, which they recognise well. The test cannot tell a gap in the driver
  from a line that ignores the device's login order.
- **Proposed design**:

  ```python
  class RemoteLoginAuthKind(StrEnum):     # models/router.py
      LOGIN_ORDER = "login_order"
      PASSWORD = "password"
      LOCAL_ACCOUNTS = "local_accounts"
      NONE = "none"
      OWN_ORDER = "own_order"
      UNKNOWN = "unknown"
  ```

  *Added to the docstring of `RemoteLoginAuthKind`:*

  > ``OWN_ORDER``: the line uses a login order of its own, which ``get_login_order`` does not report. The request
  > enum has no such member, since the contract does not write that order.

  *`set_remote_login_auth`: "and ``UNKNOWN`` to ``AS_HELD``" becomes*

  > and ``OWN_ORDER`` and ``UNKNOWN`` to ``AS_HELD``

  A line whose own order has the same entries as the device's still reads `OWN_ORDER`: a later change of the
  device's order does not reach it.
- **Mechanism**: `extend`
  One value of an unreleased enum. Neither `UNKNOWN` nor `LOGIN_ORDER` is true for it.
- **Placement**: promote to `testprotocols`.
- **Affected**: two drivers.
- **Neutrality evidence**: the ratified managed-router list.

  | Family | Form |
  | --- | --- |
  | Cisco IOS XE | `aaa authentication login { default \| list-name }`, and on the line `login authentication {default \| list-name}` |
  | Ekinops OneOS6 | `aaa authentication login { default \| console \| network }` |
  | Juniper Junos | an `authentication-order` per login service; meaning not established (device check) |
  | Others | no order per line found in their drivers |

### P12 — model `AaaServerConfig`: a separate accounting secret, and the port in effect

- **Item**: P12, model `AaaServerConfig` (`models/radius.py`) and capability protocol `AaaClient`.
- **Need**: some devices hold one secret for authentication and another for accounting. The record has one
  `secret`. A driver writes both alike and reads one, so a test that removes a server and puts it back changes
  the accounting secret unseen. Separately, the text of `port` covers a server this contract wrote, not one held
  without a port, where the device may use another default.
- **Proposed design**:

  ```python
  @dataclass
  class AaaServerConfig:                  # models/radius.py
      name: str
      address: str
      port: int
      acct_port: int | None
      protocol: AaaProtocol = AaaProtocol.RADIUS
      secret: Secret = field(default=Secret(SecretForm.UNREADABLE), repr=False, kw_only=True)
      acct_secret: Secret | None = field(default=None, repr=False, kw_only=True)
      enabled: bool = field(default=True, kw_only=True)

  @runtime_checkable
  class AaaClient(Protocol):              # aaa_client.py; other members unchanged
      def add_server(
          self,
          name: str,
          address: str,
          secret: str | Secret,
          port: int | None = None,
          acct_port: int | None = None,
          protocol: AaaProtocol = AaaProtocol.RADIUS,
          *,
          acct_secret: str | Secret | None = None,
          enabled: bool = True,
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
          acct_secret: str | Secret | None = None,
          enabled: bool | None = None,
      ) -> None: ...
  ```

  *Added to `AaaServerConfig`:*

  > *acct_secret* is the secret the server's accounting uses where it is another one than *secret*. ``None`` means
  > that *secret* serves both: the family holds one, or it holds two that are equal in the form it gives. Where it
  > holds two and the forms cannot be compared, the accounting secret is reported in its form. *acct_secret* is
  > left out of ``repr``.

  *`AaaServerConfig`: the sentence "``port`` is always the resolved authentication port: a server added with
  ``port=None`` reads back with its protocol's default." is followed by*

  > For a server held without a port, it is the port the device uses, by its documentation, which can differ from
  > the protocol's default.

  *Added to `add_server`:*

  > *acct_secret* is as *secret*, for accounting; ``None`` writes *secret* for both. A family that holds one secret
  > per server refuses another value per value. A server is put back with ``acct_secret=found.acct_secret``. With
  > ``port=None`` the protocol's default is sent as a number, so the device's own default never applies.

  *Added to `update_server`:*

  > *acct_secret* ``None`` changes nothing of its own: a new *secret* also becomes the accounting secret where the
  > entry's ``acct_secret`` reads ``None``, and leaves a separate one as held.

  | Situation | Error |
  | --- | --- |
  | `UNREADABLE` as `acct_secret` | `ValueError`, as for `secret` |
  | A value on a family that holds one secret | refused |
  | A held default port no document prints, on a read | no-acknowledgement error |
- **Mechanism**: `extend`
  A defaulted field, and one keyword on two members. The field alone would be a value no
  write can restore.
- **Placement**: promote to `testprotocols`.
- **Affected**: `AaaClient` drivers take the keyword; four fill the field. `RadiusServerConfig` is an alias and
  follows.
- **Neutrality evidence**: the reviewed families of `AaaClient`; a new field needs two.

  | Family | Accounting secret |
  | --- | --- |
  | H3C Comware 7 | `key { accounting \| authentication }`, per scheme |
  | FortiOS | `accounting-server` entries with a `secret` of their own |
  | FortiSwitchOS | `acct-server` with a `secret`, by the driver's reading |
  | TP-Link Omada | `radiusPwd` and `accountingServerPwd` |
  | Other families | one secret in their drivers: `None` is read, a value refused |

  An accounting entry of FortiOS also has an address of its own. The driver fills `acct_secret` only where that
  address is the registered server's; another address raises, as today.

  Comware's TACACS+ scheme has a third key, for authorization. One family shows it, so it gets no field; the
  driver names it in a `lossy:` line. *Port:* Cisco IOS XE uses 1645 and 1646 where a RADIUS server line names no
  port, not 1812 and 1813.

### P13 — capability protocol `FlowExport`: defaults, and an export no interface feeds

- **Item**: P13, capability protocol `FlowExport` (`flow_export.py`) and model `FlowExportConfig`
  (`models/router.py`).
- **Need**: two values have no single meaning.
  - `None` in `sampling_rate` or `source` leaves a held value on some drivers and sets the default on others. On a
    read, `None` is "every packet" on three drivers, while another device's default is one packet in 100. A test
    that counts flows is wrong by that factor.
  - A collector can be held with no interface feeding it. The empty tuple is a `ValueError`, so the read has no
    record a write would take.
- **Proposed design**: the fields and their types stay; the text decides.

  ```python
  @dataclass(frozen=True)
  class FlowExportConfig:                 # models/router.py; unchanged fields, new meaning
      collector_address: str
      collector_port: int
      protocol: FlowExportProtocol
      interfaces: tuple[str, ...]
      source: str | None = None
      sampling_rate: int | None = None
      enabled: bool = field(default=True, kw_only=True)
  ```

  *In `FlowExportConfig` and in `set_flow_export`, the sentence that begins "An empty *interfaces* is a caller
  error" is replaced by*

  > ``interfaces=()`` means that the export is held and no interface feeds it, never "every interface". A family
  > that cannot hold such an export refuses it per value. Removal is ``set_flow_export(None)``.

  *`set_flow_export`: "A field left ``None`` on a write reads back as the value the device holds, which may be the
  family's default." is replaced by*

  > *source* or *sampling_rate* ``None`` writes the device's default: a value held from before is taken away. The
  > driver's docstring states the default rate.

  *Added to `get_flow_export`:*

  > ``sampling_rate`` is the rate in effect, the device's default included, and ``1`` where every packet is
  > counted. It is ``None`` only where the family holds the rate on the interface and no interface feeds the
  > export. Interfaces with different rates raise the no-acknowledgement error naming them. ``source`` is ``None``
  > where no source address is set and the device chooses one. A source held in another form (an interface, say)
  > raises, naming it.

  A write of `None` thus reads back as the default's number. That normalisation is stated, and writing the
  record that was read changes nothing.

  | Situation | Error |
  | --- | --- |
  | `interfaces=()` on a family that cannot hold it | refused |
  | An interface name the device does not hold | `KeyError`, as today |
  | Different rates, or a source that is no address, on a read | no-acknowledgement error |
- **Mechanism**: `extend`
  The meaning of values of an unreleased record. No field is added.
- **Placement**: promote to `testprotocols`.
- **Affected**: seven router drivers: reads of `None` become `1` or the default, writes of `None` clear.
- **Neutrality evidence**: the ratified managed-router list. Junos has no driver for this member.

  | Family | Rate with nothing written | Collector without an interface |
  | --- | --- | --- |
  | Huawei VRP | "The default packet sampling ratio is 100" | the host is a system setting, collection an interface setting |
  | H3C Comware 7 | every packet, by the driver's reading | `ip netstream export host` in system view, `ip netstream inbound` in interface view |
  | Cisco IOS XE | every packet: no sampler on the monitor | exporter and monitor are objects of their own |
  | Ekinops OneOS6 | every flow is tracked | exporter and monitor are objects of their own |
  | FortiOS | "samplers, that sample every packet" | the collector is a system setting, the sampler an interface setting |
  | Nokia SR OS | a sample profile's rate; default not established | a collector list apart from the interfaces |
  | MikroTik RouterOS | sampling off: every packet | `interfaces` defaults to `all`; an empty value is not established: refused |

  *Device checks:* the SR OS rate when an interface names no profile. Until it is known, the SR OS read raises for
  such an export and a write of `None` is refused; the driver never assumes "every packet".

### P14 — capability protocol `GatewayRedundancy`: IPv4 groups only, for now

- **Item**: P14, capability protocol `GatewayRedundancy` (`gateway_redundancy.py`).
- **Need**: `list_groups` says "Return every redundancy group." Nearly every driver leaves IPv6 groups out. One
  reads both kinds and raises where an IPv4 and an IPv6 group of one interface share a number, which is legal. The
  key `(interface, group_id)` cannot tell them apart.
- **Proposed design**: text only.

  *Added to the class docstring:*

  > The capability covers the IPv4 groups. An IPv6 group is not listed, no member selects it, and every write
  > leaves it as held: the key names no address family, and an IPv6 group may carry the number of an IPv4 group on
  > the same interface.

  *`list_groups`: the first sentence is replaced by*

  > Return every IPv4 redundancy group.

  *Added to `RedundancyGroup`:*

  > An IPv6 address in *virtual_ip* or *secondary_virtual_ips* is malformed (``ValueError``) in every family.

  **Why this is an exception to the driver rules, P4.** That item says a read leaves nothing out. Here the
  reported record would be false: its key would name two groups, and `get_group` and `remove_group` could act on
  the wrong one. Raising instead would take the IPv4 groups away from every dual-stack network. The scope is
  stated in the contract, so the reader is not misled. It ends when the key gains an address family, after 0.14.0.
- **Mechanism**: `extend`
  Docstring only. The rung `driver-only` does not fit, because the promise to correct is
  the contract's.
- **Placement**: promote to `testprotocols`.
- **Affected**: two drivers stop reading IPv6 addresses (evidence). An entry in `GAPS.md` records the IPv6 groups.
- **Neutrality evidence**: the reviewed families of `GatewayRedundancy`.

  | Family | IPv6 group |
  | --- | --- |
  | H3C Comware 7 | `vrrp ipv6 vrid`, an object of its own |
  | Huawei VRP | `vrrp6 vrid` |
  | Cisco IOS XE | `vrrp 1 address-family ipv6` |
  | Aruba AOS-CX | REST collection `virtual_ip6_routers` |
  | Nokia SR OS | `vrrp` under the interface's `ipv6` |
  | FortiOS | `config vrrp6` |
  | Juniper Junos | `vrrp-inet6-group`; the EX driver reads both and raises on a shared number |
  | MikroTik RouterOS | `v3-protocol=ipv6` |
  | Ekinops OneOS6 | a section of its own, "IPv6 VRRP" |
  | Arista EOS | `ipv6 virtual-router address`: its driver reads it into the group of the VLAN |

### P15 — rule text: keys, list order, removal steps, and unsaved changes at a reset

- **Item**: P15, docstrings of `BgpNeighbor`, `BgpConfig`, `OspfInterfaceSettings`, `OspfConfig`,
  `InterfaceDhcpConfig`, `VlanConfig`, `SnmpCommunity`, `Ospf` and `DeviceLifecycle`.
- **Need**: the driver rules pair list entries by a key and treat a repeated key as a caller error "where the
  contract states the key". Several records do not state one, and some lists do not say whether order counts. A
  driver then has to guess, and a test cannot know whether a reordered list is a difference. Two more texts say
  too much or nothing: a fixed order of removal steps, and what a reset does to unsaved changes.
- **Proposed design**: one sentence or two in each place.

  *`BgpNeighbor`:*

  > A neighbour is identified by *peer_ip* within the configuration, compared by value. The same address twice in
  > one request is a caller error (``ValueError``).

  *`OspfInterfaceSettings`:*

  > A statement is identified by *interface* and *area* within the configuration, the area compared by value. The
  > same pair twice in one request is a caller error (``ValueError``). One interface in two areas is two
  > statements; a family that holds an interface in one area only refuses the second per value.

  *`OspfConfig`, on *areas* and *disabled_areas*, and `OspfInterfaceSettings.area`:*

  > Area IDs are compared by value: ``0`` and ``0.0.0.0`` are one area, and a read gives the dotted form. *areas*
  > is a set.

  In `Ospf.set_ospf_config`, "a device that renders area IDs dotted reports ``0`` as ``0.0.0.0``;" becomes "area
  IDs read in the dotted form;".

  *`InterfaceDhcpConfig` and `VlanConfig`:*

  > *dns_servers* is ordered, the first preferred. *relay_targets* and *reserved_ranges* are sets: their order has
  > no meaning.

  *`BgpConfig`:*

  > *advertised_networks* is a set, compared by value.

  *`SnmpCommunity`:*

  > A community is identified by its string. The same string twice in one request is a caller error
  > (``ValueError``). Two ``DEVICE_STORED`` forms of one string may differ, and the driver's docstring says whether
  > it can tell; where it cannot, the device decides.

  *`Ospf.set_ospf_config`: "There the removal takes two steps, the process and then each interface's OSPF lines; a
  step rejected raises naming it," is replaced by*

  > There the removal takes several steps; a step rejected raises naming it,

  *Added to `DeviceLifecycle.reset`:*

  > On a family that boots from a saved configuration, what was written and not saved is lost; the driver never
  > saves as part of a reset.
- **Mechanism**: `extend`
  Docstrings only. No lower rung reaches a contract's own text.
- **Placement**: promote to `testprotocols`.
- **Affected**: drivers that print an area ID as typed. `BgpNeighbor` and `BgpConfig` in a consumer's comparison:
  compare the networks as sets.
- **Neutrality evidence**:

  | Point | Evidence |
  | --- | --- |
  | An interface in two areas | Juniper Junos: the drivers of both its families meet the case and raise today. With the area in the key they report both statements |
  | Area spelling | H3C Comware 7 and Juniper Junos print the dotted form |
  | Community keyed by its string | H3C Comware 7 removes one by its name alone, `undo snmp-agent community … community-name`; all eight router drivers pair by the string, though FortiOS numbers its entries |
  | Unsaved changes at a reset | Comware 7: "Current configuration will be lost after the reboot"; SR OS: "Changes are lost unless the configuration is saved"; OneOS6 asks "Do you want to save current configuration ? (Y/N)"; VRP and IOS XE, by their drivers |

## Out of scope

- The router ID and its writers, and the choice of an OSPF or BGP process: the proposal `routing-processes`.
- Syslog, reachability probes and their records: proposals of their own.
- A member that saves the running configuration, and a read of whether unsaved changes exist, after 0.14.0. The
  `feat:` PR records both in `GAPS.md`. P15 states what happens without them.
- IPv6 redundancy groups (P14); a QoS write per port, and QoS rules bound to a VLAN or a routed
  interface (P4).
- A line password as a login source (P9), and the authorization key of a TACACS+ scheme (P12).
- Reserved ranges that cross a pool bound, and an infinite lease: known limits of the DHCP record, unchanged.
- A port held with negotiation off and no speed or duplex: its read is unchanged (P5).

## Release and migration

All items ship in 0.14.0, before the unreleased members get users. No item deprecates anything. The one
deprecation row that names `gateway` is reworded (P6); it is itself unreleased.

**Reference drivers.** Every reference driver of the two switch archetypes implements `get_port_rules`, or refuses
it whole with a `source:` line where the family has no such read, before the `feat:` PR merges. The refusal in
`set_rules` is decided before anything is sent. A write that is sent follows the rules for every write: the driver
checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and
reads no state back.

**For tests written against 0.13.0.** The changelog lists the rows for P1, P3, P4 and P14 under *Changed*, and the
new values and fields also under *Added*:

| Item | What changes | Migration |
| --- | --- | --- |
| P1 | `DOT1X` now means 802.1X only. 0.13.0 did not say, and some drivers returned it for a port that also accepts MAC authentication; others returned `OPEN` for MAC authentication alone | expect `DOT1X_OR_MAC_AUTH` or `MAC_AUTH` on such a port |
| P1 | writing `DOT1X` or `OPEN` switches MAC authentication off | write `DOT1X_OR_MAC_AUTH` to keep it |
| P1, P3 | new enum values | give a `match` over the enum a branch for them |
| P2 | a trunk that carries no VLAN no longer reads as `[]` alone | test `allows_no_vlan` before `allowed_vlans` |
| P3 | a PAgP group reads `PAGP`, not `STATIC` | expect `PAGP` |
| P4 | `set_rules` refuses to replace another list on a port; `get_rules` is stated to be the managed list | read `get_port_rules(port)` for the lists on a port |
| P7 | a switched-off reservation or option is listed instead of raising | filter on `enabled` |
| P8 | a discard route is listed instead of raising | filter on `discard` before using `gateway`; write such a route back as it was read, `discard_notice` included |
| P12 | a new field and keyword, both defaulted | pass `acct_secret=found.acct_secret` when putting a server back |
| P14 | IPv6 groups are not listed on two families that did | none until the key names the family |

```python
# 0.13.0: also passed on a port that accepts MAC authentication
assert switch.port_security.get_access_policy(port).policy_type is AccessPolicyType.DOT1X

# 0.14.0: say which one is meant
assert (
    switch.port_security.get_access_policy(port).policy_type
    is AccessPolicyType.DOT1X_OR_MAC_AUTH
)
```

**For driver authors** (changelog, *Breaking for driver authors*):

| Item | Change | Migration |
| --- | --- | --- |
| P4 | new member `SwitchQos.get_port_rules`, new record `PortQosRule` | the stub below |
| P12 | `add_server` and `update_server` take `acct_secret` | accept it; refuse any value but `None` where one secret is held |
| P1, P2, P3, P7, P8 | new values | refuse on a write what the family cannot hold |
| P8 | `StaticRoute.discard` and `discard_notice` | fill both on a read, `UNSTATED` where the notice cannot be established; take on a write the values the read can give |

```python
def get_port_rules(self, port: str) -> list[PortQosRule]:
    raise NotSupportedError("SwitchQos.get_port_rules")
```

**For users of the unreleased `main`**, no period applies:

| Before | After |
| --- | --- |
| `PortLinkConfig(True, speed_mbps=1000)` | `PortLinkConfig(True, speeds_mbps=frozenset({1000}))` |
| `InterfaceDhcpConfig(..., gateway="192.0.2.1")` | `InterfaceDhcpConfig(..., gateways=["192.0.2.1"])` |
| a *network* without a *gateway* raises `ValueError` | `gateways=[]` beside a *network*: the pool hands out none. A test that forgot the gateway is no longer told |
| `get_accounting(level=None)` | `get_accounting(scope=AccountingScope.COMMANDS, level=None)` |
| `AaaProtocol.RADIUS` used as text | `AaaProtocol.RADIUS.value` |
| `set_login_order(["r1", "r2", LOCAL_ACCOUNTS])`, on a family whose order names protocols only (P9) | `set_server_order(AaaProtocol.RADIUS, ["r1", "r2"])`, then `set_login_order([AaaProtocol.RADIUS, LOCAL_ACCOUNTS])` |
| `sampling_rate is None` read as "every packet" | `sampling_rate == 1` |

Tests of this repository that build these records or name the members change with them. The design documents of
the managed router and the two switches, `GAPS.md` and `SPLITS.md` repeat some of the replaced text and are
updated in the same `feat:` change.

## Decisions reopened

| Decision | Where recorded | Why |
| --- | --- | --- |
| "The switch holds one rule list and one port set." | `docs/proposals/2026-12-05-unambiguous-members.md` | six of the seven drivers that read rules leave lists out; the sentence was the reason nobody saw it (P4) |
| Every rule is visible in exactly one place | driver rules, P4, item 5 | kept, with one stated exception for a read that has no write (P4) |
| An empty *interfaces* is a caller error | the record and the write on `main` | devices hold the state, so the read needs a value a write takes (P13) |
| One pool gateway | the record on `main` | six families document several (P6) |
| A pool's network and gateway: both or neither | the record on `main`; `docs/architecture/managed-router-protocol-design.md`, `InterfaceDhcp` [L1] and M69 (accepted on 2026-10-18), whose "both are required" becomes "*network* is required" | a device can hold a pool that hands out no gateway (P6) |
| A read leaves no object out | driver rules, P4 | kept, with one stated exception: the key cannot name an IPv6 group (P14) |
| "An enum a caller passes has no cannot-tell member" | `docs/architecture/precise-types-design.md`, "The cannot-tell member", rule 2 | kept, with one more exception beside `SecretForm`: `DiscardNotice.UNSTATED`, so that a route read can be written back unchanged. Unlike `SecretForm.UNREADABLE` it is taken on a write. The maintainer decided on 2026-12-25 that a second field says yes, no or not known; the exception is this proposal's (P8, open point 7) |
| `AaaProtocol` is a `StrEnum` | `docs/architecture/managed-router-protocol-design.md` | it now stands beside server names in one list (P9) |

## Reviewer questions

0. **Neutrality.** Product names appear in Neutrality evidence only.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor and tool neutrality.** Each item has a table over the reviewed families. Values that rest on a driver's
   reading, and not on a page, are marked so. No new family list is proposed.
3. **Placement ladder.** Rungs 3 and 5. No new capability. P13, P14 and P15 change text only.
4. **Correct home.** `testprotocols`. Nothing combines calls.
5. **Overlap with capability protocols.** `get_port_rules` overlaps `get_rules` in part, and P4 says why.
   `BLOCKED` is not `SwitchPort.enabled` (P1).
6. **Overlap with operations.** No `testoperations` operation uses the changed members or takes a `StaticRoute`.
7. **One consumer, and why now.** Maintainer-originated. The evidence tables stand in for a second consumer. Each
   item makes an existing member unambiguous (question 12, *One meaning*). Seven items are free now and would need
   a deprecation period after 0.14.0; the rest end untrue reads.
   *Corpus impact:* P4 6 of 7 families on the routing-switch list and 5 of 7 on the
   access-switch list; P10 8 of 8 routers, 7 of them for both scopes; P9 6 of 8 take at least
   one new source; P13 7 of 8; P8 15 drivers, of which 8 read `UNSTATED` only; P12 4 fill the field. Every other driver refuses the value or reads
   the default.
8. **Every write verifiable.** Each changed write has its paired read. A port's rules can be seen but not written
   per port, and `get_port_rules` is a read only. `reset` stays a lever.
   Failure outcomes of writes in several steps are unchanged; two texts lose a fixed order of steps, not the
   promise to name the step (P6, P15).
9. **Precise types.** Closed sets are enums. The source types are unions of a name and plain enums that never equal
   a name. No tuple with a meaning by position: `speeds_mbps` is a `frozenset`.
10. **Proportionality.** Three small enums, one small record, eight fields (two of them replacements), one
    member, two arguments. No runtime code in `testprotocols`.
11. **Method grain.** Accounting is written per scope, so one write no longer moves two settings (*Orthogonal*). On
    the family that shares the destination list, the driver states it.
12. **Unambiguous members.** *Values:* `[]`, `None` and `()` each get one meaning per field (P2, P5, P10, P13).
    `DiscardNotice.UNSTATED` is the cannot-tell member, with one meaning in a read and in a request (P8).
    `gateways=[]` beside a *network* is no gateway; without one no pool is stated, and the driver derives it
    (P6). *Identity:* P8 and P15. *Partial reads:* P4 shows what the managed list leaves out and marks its
    entries; P14 states its scope.
    *Ask or tag:* `scope` is required and has no default.

## Open points

Accepted by the maintainer on 2026-12-26: 1 to 4 and 6 to 8 as recommended, 5 the other way.

Each has a recommendation, which the text above follows, except in point 5.

1. **`AaaProtocol` as a plain `Enum`** (P9). *Recommendation:* yes. A separate enum for "every server of" would name
   each protocol twice.
2. **`level` with `SESSIONS`** (P10). Required and `None`, or left out? *Recommendation:* required. One signature
   for both scopes, and no default a caller of `COMMANDS` could forget.
3. **Which side a new PAgP group takes** (P3). *Recommendation:* the driver states it, as for LACP today.
4. **Rules bound to a VLAN or a routed interface** (P4). They can mark a port's traffic. *Recommendation:* leave
   them out, say so, and record them in `GAPS.md`. They are not the port's, and which apply depends on the packet.
5. **A pool that hands out no gateway** (P6). `network` with `gateways=[]` could state it. *Recommendation:* keep the
   error for 0.14.0, and the read raises as today. Allowing it later breaks nobody.
   *Decided on 2026-12-26:* covered in 0.14.0. Every driver changes for the list of gateways anyway, and a later
   change would touch each of them again.
6. **Going back from a separate accounting secret to a shared one** (P12). `update_server` has no value for it.
   *Recommendation:* remove and add the server, or write the same secret twice. No marker value.
7. **`UNSTATED` in a request** (P8). It needs an exception to the rule that an enum a caller passes has no
   cannot-tell member. *Recommendation:* make the exception, for this enum only. The alternative is a request enum
   and a result enum, with a translation between them.
8. **`UNSTATED` on a family whose read always knows** (P8). Refuse it, or write the family's default kind?
   *Recommendation:* refuse. The route would read back as another value than written, and the caller can name one.

## Settled with the maintainer (2026-12-25)

1. A family whose login order names protocols only reports the protocol, as the device stores it. A server name is
   refused there, with a message that names the protocol form (P9). Command authorization and accounting follow the
   same rule, each by the form the device stores for it (P9, P10).
2. A discard route says in a second field whether the device tells the sender: yes, no, or not known. This was
   chosen over a flag that leaves the point open: a read hides nothing, and a removed route can be put back as it
   was (P8).

## Outcome

Decided by the maintainer on 2026-12-26, after the review of 9464889, which accepted every item without a
condition. The change of P6 for open point 5 was made with this decision, after that review; the review of
0b93e71 accepted it with condition C1, met in this revision.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-26 | the item as written |
| P2 | accepted | 2026-12-26 | the item as written |
| P3 | accepted | 2026-12-26 | the item as written |
| P4 | accepted | 2026-12-26 | every reference driver of the two switch archetypes implements `get_port_rules` or refuses it whole before merge (Release and migration, *Reference drivers*) |
| P5 | accepted | 2026-12-26 | the item as written |
| P6 | accepted with conditions | 2026-12-26 | condition C1 of the review of 0b93e71: the docstrings of the record and of `set_interface_dhcp` carry the replacement texts; the check marked "Before the merge"; open point 5 decided the other way, a pool that hands out no gateway is covered (2026-12-26) |
| P7 | accepted | 2026-12-26 | the item as written |
| P8 | accepted | 2026-12-26 | open point 7 accepted on 2026-12-26: `UNSTATED` may be written, and `precise-types-design.md` records the exception beside `SecretForm`; note N2 of the review of 9464889 folded in: the `lossy:` line names the order of the two steps |
| P9 | accepted | 2026-12-26 | the item as written |
| P10 | accepted | 2026-12-26 | the item as written |
| P11 | accepted | 2026-12-26 | the item as written |
| P12 | accepted | 2026-12-26 | the item as written |
| P13 | accepted | 2026-12-26 | the item as written |
| P14 | accepted | 2026-12-26 | the item as written |
| P15 | accepted | 2026-12-26 | the item as written |

The open points are accepted as recommended, except point 5.

---

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | the two new values are sound; the method order a `DOT1X_OR_MAC_AUTH` write leaves is left to the driver, the now multi-step write has no failure outcome, and two reviewed switch families are missing (C1, C2, C3) |
| P2 | accept with conditions | yes | a defaulted flag beside a released field is the cheapest truthful form; the switch evidence is missing two reviewed families (C3) |
| P3 | accept | yes | one enum value, one documenting family, which is enough under the driver rules (P1, item 9) |
| P4 | accept with conditions | yes | the read is earned and placed correctly; its first sentence promises more than it returns, its entries do not say which list they come from, and the evidence and corpus conditions apply (C3, C4, C5, C6) |
| P5 | accept | yes | an unreleased field replaced before release; one meaning per value |
| P6 | accept | yes | unreleased field replaced; the bounds text is honest about what the families do |
| P7 | accept | yes | the own-state shape of `2026-12-18-own-state-per-object.md`; two families per record |
| P8 | accept with conditions | yes | `discard=True` promises "sends no answer", but the null-interface families are read as discard before that is established (C7) |
| P9 | accept | yes | the plain-`Enum` change keeps sources distinct; `AaaProtocol` is unreleased (changelog *Unreleased*, PR #66) |
| P10 | accept with conditions | yes | the scope split is right; on the family with one destination list, a write of one scope changes the other scope's read and must be refused (C8) |
| P11 | accept | yes | one closed result value; the request enum rightly has none |
| P12 | accept | yes | defaulted field plus keyword, with the restore path stated |
| P13 | accept | yes | each `None` and `()` gets one meaning; the write-`None` normalisation is stated |
| P14 | accept | yes | the scope is stated in the contract, not hidden in a driver; the end condition is named |
| P15 | accept with conditions | yes | `OspfInterfaceSettings` gets a key the proposal itself shows is not unique on Junos (C9) |

### 0. Neutrality

No organisation, customer, site, host, address, person or ticket identifiers. The only addresses are documentation ones (`192.0.2.1`) in the migration table. Vendor and product names appear in the Neutrality evidence tables. They also appear in a few explanatory sentences directly under those tables (the P9 note on VRP, Comware and RouterOS; the P12 note on Comware and IOS XE ports; the device checks), which read as part of the evidence. The diff adds one file under `docs/proposals/` and nothing else, which matches `KIND=proposal`. No violation.

### 1. Recorded decisions

The "Decisions reopened" table names each reopening and argues it with evidence:
- the one-list sentence of `SwitchQos.set_rules` (from `2026-12-05-unambiguous-members.md`);
- the empty-`interfaces` error of `FlowExportConfig`;
- the single pool gateway;
- `AaaProtocol` as a `StrEnum` (managed-router design, the `AaaProtocol` block);
- two stated exceptions to driver rules P4: item 5, and the "a read leaves nothing out" rule.

I checked that every "unreleased" claim the free changes rest on holds against the public changelog. `AaaProtocol` and `AaaServerConfig`, `OperatorLogin`, `RemoteLoginAuth`/`RemoteLoginAuthKind`, `FlowExport`/`FlowExportConfig`, `PortLink`/`PortLinkConfig`, `InterfaceDhcpConfig.pool_start`/`pool_end` and the reshaped `StaticRoute` all sit under *[Unreleased]*, above `## [0.13.0]`. `AccessPolicyType`, `SwitchPort.allowed_vlans`, `AggregationMode` and `DhcpReservation`/`DhcpOption` are released and only gain values or defaulted fields, as the proposal says. No silent reopening.

### 2. Vendor and tool neutrality

The managed-router items (P5, P6, P8–P13, P15) use the managed-router design's list, ratified at eight families, and every item has a row for each of them. That is correct.

The switch items (P1, P2, P4) cite "the ratified switch list", but no single such list exists. `PortSecurity`, `SwitchPorts` and `SwitchQos` are composed by `L2Switch` and `L3Switch`, and each design records its own reviewed families:
- `l2-switch-protocol-design.md`: Meraki MS225, Aruba Instant On 1960, UniFi Pro 48, Catalyst 9200L, Juniper EX2300, Omada SG3452P, Arista 720D.
- `l3-switch-protocol-design.md`: Meraki MS355, Aruba CX 6300, Juniper EX4400, Catalyst 9300, UniFi Pro Max, FortiSwitch 400, Arista 720XP.

The proposal's seven columns are the union of these minus UniFi and Aruba Instant On. Both are on a ratified list, and both could change P4's count, which places the member in the core or a tier (C3).

### 3. Placement ladder walked

- **Rung 3, defaulted field:** P2, P7, P8. P8 sits correctly on rung 3: both-`None` is an error today, so no existing value is free.
- **Rung 5, extend, released members:** P1, P3, P4, P12.
- **Unreleased reshapes:** P5, P6, P9, P10, P11, P13. They are named `extend`. Strictly they are amendments of unreleased *Added* rows, as the changelog's own wording for `OperatorLogin` has it, which costs nothing and needs no deprecation. The naming misleads no one.
- **Docstring-only rung-5 corrections:** P14, P15.

For each item I looked for a cheaper rung:
- P4 cannot be met by widening `get_rules`, because that would break its pairing with `set_rules`, as the proposal says.
- P9 cannot be met driver-side: expanding a protocol into server names is the false read the item removes.
- P12 needs the keyword as well as the field, otherwise a read value could not be written back.

No new capability is proposed, and no rename or retype of a released member is hidden. The `AaaProtocol` retype from `StrEnum` to `Enum` is unreleased, and the migration table gives `main` users the `.value` line. No `testoperations` operation in the index calls the changed members (`OperatorLogin`, `AaaClient`, `PortLink`, `FlowExport`, `SwitchQos`, `PortSecurity`, `GatewayRedundancy`), so no fallback is owed.

### 4. Correct home

All items are contract text and models in `testprotocols`. No logic is added, and no operation is needed.

### 5. Overlap with capability protocols

- `get_port_rules` overlaps `get_rules` in part. The proposal sees this and states it as an exception to driver rules P4, item 5 (C5 makes the overlap readable).
- `BLOCKED` is kept distinct from `SwitchPort.enabled`.
- `NO_CHECK` is kept distinct from `RemoteLoginAuth.NONE`.
- `OWN_ORDER` is kept distinct from `UNKNOWN`.
- No unseen overlap.

### 6. Overlap with operations

None. No operation reads the changed members or rebuilds these records field by field.

### 7. One consumer, and why now

The item is maintainer-originated. The accepted substitute is the neutrality evidence across the reviewed-family lists, plus the *One meaning* clause of question 12: most items make an existing member unambiguous and add no concern. P4 is the one new member, so it meets question 7 in full.

**Corpus impact** (reference corpus, commit 82152e3):
- **Managed router:**
  - `OperatorLogin` (P9, P10), `PortLink` (P5), `StaticRoutes` (P8), `AaaClient` (P12), `GatewayRedundancy` (P14) and `InterfaceDhcp` (P6): 8 of 8 families.
  - `FlowExport` (P13): 7 of 8. The proposal's "Junos has no driver for this member" matches.
  - `get_remote_login_auth` (P11): 5 of 8.
- **Switch:**
  - `SwitchQos` and `PortSecurity`: 7 switch families. The Aruba Instant On and UniFi families have no reference driver for these capabilities.
  - `StaticRoutes` and `GatewayRedundancy` on the L3 archetypes: 6 of 7 L3-switch families, and every family of the routed-switch tier.

P4 adds a member to a capability in the switch matrix. On the L3 list it reaches 6 of 7 families; on the L2 list it reaches 5 of 7, with the design target (Meraki) among them. Both are majorities, so it may be core with the corpus condition (C6), once C3 settles the two missing families. The other items change values of members every corpus driver already implements. Each driver either maps the new value or refuses it per value.

### 8. Every write verifiable

Each write and the read that shows it:
- `PortSecurity.set_access_policy`: shown by `get_access_policy`.
- `SwitchPorts.set_port` (`allows_no_vlan`): `get_port`.
- `LinkAggregation.set_group` (`PAGP`): `list_groups`.
- `SwitchQos.set_rules`: `get_rules` and `get_rule_ports`, and now also `get_port_rules`.
- `PortLink.set_port_link`: `get_port_link`.
- `InterfaceDhcp.set_interface_dhcp` (`gateways`, `enabled` of entries): `get_interface_dhcp`.
- `StaticRoutes.add_static_route` / `remove_static_route` (`discard`): `list_static_routes`.
- `OperatorLogin.set_login_order` / `set_command_authorization`: their gets.
- `OperatorLogin.set_accounting`: `get_accounting` per scope.
- `OperatorLogin.set_remote_login_auth`: `get_remote_login_auth`.
- `AaaClient.add_server` / `update_server` (`acct_secret`): `get_server` and `list_servers`.
- `FlowExport.set_flow_export`: `get_flow_export`.
- `GatewayRedundancy.set_group`: `list_groups` and `get_group`.
- `Ospf.set_ospf_config`: `get_ospf_config`.
- `SnmpAgent.set_communities`: `get_communities`.

`DeviceLifecycle.reset` is a lever. The observation that confirms it is the paired reads after `wait_for_boot`, which the P15 sentence makes predictable on save-based families (N8).

The normalisations are stated:
- `None` sampling reads back as the default's number (P13).
- `PAGP` keeps the side the group holds (P3).
- A list of every speed is a restriction as held (P5).

**Finding.** P1 makes `set_access_policy` take away every form of access control the type does not name. On most families that is several device steps: MAB off, 802.1X off, allow list and learning cleared. The released docstring states no failure outcome, and the item adds none (C2). Writes that P6 and P15 already describe in several steps keep the "raises naming the step" promise. They lose only the fixed order of steps, which is correct.

### 9. Precise types

- **Closed sets are enums:** `AccessPolicyType`, `AggregationMode`, `AccountingScope`, `RemoteLoginAuthKind`, `NoCheck`.
- **Source unions** (`LoginSource`, `AccountingServer`) are a name plus plain enums that never equal a name. This is the precedent of `LocalAccounts`.
- **No `Any`, `object`, bare `dict` or positional tuple.** `speeds_mbps` is a homogeneous tuple (N3).
- **Absence is stated** wherever it appears: `acct_secret: Secret | None`, `sampling_rate: int | None`, `source: str | None`.

No imprecise member is added or changed.

A note on a released member (not blocking): `AccessPolicyType` is both the request and the result enum of `PortSecurity`, and it has no cannot-tell member. The proposal handles an unnamed combination by raising, which is consistent with the driver rules (N1).

### 10. Proportionality

C1–C6 of `precise-types-design.md`, "The contract model":
- No runtime code enters `testprotocols`. The `ValueError`s of P2, P5, P6, P8 and P10 are driver-raised, docstring-stated checks (C1, C5).
- The new records are plain dataclasses with no `__post_init__` (C5).
- New closed sets are enums from the start (C4).
- No enum has an open-vocabulary `OTHER` (no finding).

What a type checker catches afterwards:
- A driver returning a server name where the device stores a protocol (P9): no; that is a runtime refusal. But a caller passing `"radius"` can no longer be mistaken for `AaaProtocol.RADIUS`, which was undetectable before.
- A caller of `get_accounting` that omits `scope` (P10).
- A driver without `get_port_rules` (P4).
- A `PortLinkConfig` built with the removed `speed_mbps` (P5).

The cost is two small enums, one member, one keyword, and fields on unreleased records. Proportionate throughout.

### 11. Method grain

- **P10.** Orthogonal, found. Per-scope accounting is the right split. But the text keeps a write on the one-destination-list family (Junos) that changes the other scope's held servers, "sent and stated in a `lossy:` line". The rule is that a family which cannot write one concern without displacing another refuses per value; it never disturbs the other concern (C8).
- **P4.** Orthogonal, no finding. The new `set_rules` refusal, where the managed list would displace another list on a port, applies that rule correctly.
- **P1.** Atomic, no finding. The window would sit between the steps of the new take-away-the-rest behaviour, and C2 covers its failure outcome. A family whose port-access configuration commits in one step should use that, under the existing "Reads back" rule.
- **Orchestration.** None in any item.

### 12. Unambiguous members

**(a) Nothing-values.**
- P2: `allowed_vlans=[]` with `allows_no_vlan` is one meaning each.
- P5: `()` is one meaning, `None` duplex one meaning.
- P6: `gateways=[]` only outside server mode.
- P7: `enabled=True` also on families without the switch, the own-state shape.
- P10: `[]` per scope. The proposal argues that "nothing configured" and "off" have one effect (no record is sent), which is a stated single meaning. No finding.
- P12: `acct_secret=None` means "*secret* serves both". Two family situations produce it with one effect, so no finding.
- P13: `None` rate only where no interface feeds an interface-held rate; `None` source only where the device chooses.

**(b) Driver-filled enums.**
- `RemoteLoginAuthKind` keeps `UNKNOWN`, and `OWN_ORDER` is not an `OTHER`.
- `AccessPolicyType` and `AggregationMode` are shared request/result enums without a cannot-tell member. They are released; N1.

**(c) Defaulted choices.**
- `scope` has no default.
- `level` stays required.
- `acct_secret=None` on `add_server` is a convenience with a stated meaning.

**(d) Keys.**
- P8's discard key, both `None`, is sound.
- `BgpNeighbor` by `peer_ip` and `SnmpCommunity` by string are sound (N8 on the duplicate-string evidence).
- `OspfInterfaceSettings` by `interface` alone is a key the proposal's own evidence shows is not unique on Junos (C9).

**(e) One meaning.**
- **P1.** `DOT1X_OR_MAC_AUTH` folds MAB-first and 802.1X-first, which FortiSwitchOS and AOS-CX hold as distinct settings. Folding them on the read is acceptable because no reviewed need asks for the order. On the write, though, the order is left for the driver to choose, and `set(get())` could change a port's order unseen (C1).
- **P8.** `discard=True` is defined as "drops and sends no answer". Yet Open point 8 reads every null-interface route as discard before the device checks establish that the null interface stays silent. If one family answers, the value means one thing on Junos and another there (C7).

**(g) Partial reads.**
- P4's `get_port_rules` opens with "every QoS rule that applies to traffic received on *port*" and then leaves out rules bound to a VLAN or a routed interface, which also apply to that traffic. A test that asks "what marks this port's traffic" can read `[]` and still see marking, the very defect the item fixes (C4).
- P14 states its IPv4 scope in the contract itself, so the read does not look complete while being partial. No finding.

**(h) One device list.**
- P4's `get_rules` and `get_port_rules` report overlapping entries. The position of the managed list's entries inside `get_port_rules` cannot be read, because an entry does not say which list it comes from, and equal rules in two lists cannot be told apart (C5).
- P10's shared destination list: C8.

### Conditions
- C1 (P1): state the write of `DOT1X_OR_MAC_AUTH` as P3 states `PAGP`. On a family that holds an order between the two methods, the write keeps the order the port holds. For a port that holds none, the driver's docstring states the order it writes, with its source. Then `set(get())` never changes the order.
- C2 (P1): add the failure outcome to `PortSecurity.set_access_policy`, now that a write takes away the forms the type does not name: "A write rejected at any step raises naming the step; the driver puts nothing back. The state is then the as-found policy where the family commits atomically, otherwise the steps applied before the rejection."
- C3 (P1, P2, P4): replace "the ratified switch list" with the two recorded lists (`l2-switch-protocol-design.md`, `l3-switch-protocol-design.md`). Add rows for UniFi and Aruba Instant On 1960 to the P1, P2 and P4 evidence tables, with their form, or "not established" and the consequence (refused per value, or the member refused whole). Restate P4's "All seven" count against those lists.
- C4 (P4): make the first sentence of `get_port_rules` say what it returns: the rules of every list bound to *port*, or to the whole switch, that act on the port. Drop "every QoS rule that applies to traffic received on *port*". Keep the sentence that leaves out rules bound to a VLAN or a routed interface. Add that a test needing those reads them through the capability that binds them, or that they are a GAPS pointer if no member reads them.
- C5 (P4): make the managed list's place in `get_port_rules` readable. Each returned entry says whether it is from the list `set_rules` manages, for example a small result record with the `QosRule` and a `managed: bool`, or the device's list name, in place of a bare `list[QosRule]`. The stated exception to driver rules P4, item 5 then holds without guesswork.
- C6 (P4): every reference driver of the composing switch archetypes implements `get_port_rules`, or refuses it whole with a `source:` line where the family has no such read, before the `feat:` PR merges. The `set_rules` displacement refusal follows the reference-corpus rules: check the device's immediate response, raise on a rejection, require a published positive acknowledgement, and read no state back after a write.
- C7 (P8): make `discard=True` mean the same on every family before any family reads it. Either the drivers of the null-interface families (IOS XE, OneOS6, VRP, and the families read "by their drivers' reading") read a null route as `discard=True` only where the null interface's answer setting shows it stays silent, and raise the no-acknowledgement error otherwise, as for the drop-and-answer form; or, until the device checks settle it, those families refuse `discard=True` per value and their read raises. Revise Open point 8 to match. (I could not confirm the IOS XE null-interface default from Cisco's published pages in this review; the device check stays the deciding evidence.)
- C8 (P10): on a family that holds one server list for both scopes, `set_accounting` for one scope with a list other than the one the other scope holds is refused per value (`NotSupportedError`), naming the other scope. It is never sent with a `lossy:` line. A request equal to the held shared list, and `[]` for one scope (which the text says switches that scope off alone), stay accepted.
- C9 (P15): key `OspfInterfaceSettings` by (*interface*, *area*), not *interface* alone. The P15 evidence shows Junos holding one interface in two areas, so a key of *interface* alone is unique only on some families. The same pair twice in one request is the `ValueError`, and a family that holds an interface in one area only refuses a second area for it per value.

### Notes
- N1 (P1): `DOT1X` narrows a released value's meaning, and `OPEN`/`DOT1X` writes now switch MAB off. The migration table covers both, but put them under *Changed* in the changelog, not only *Added*. `AccessPolicyType` is a shared request/result enum with no cannot-tell member: a released defect, and a future rung-5 split, not this item's.
- N2 (P2): once the device checks on native-VLAN behaviour with an empty trunk list are done, record their outcome in the switch design. A test that reads `allows_no_vlan=True` as "carries nothing" is otherwise one docstring away from a wrong conclusion.
- N3 (P5): `speeds_mbps` is "compared as a set", but dataclass `==` compares tuples in order. State that the read returns ascending order, or use `frozenset[int]`, so that `read == written` holds.
- N4 (P6): the RDK-B row suggests the device always holds explicit bounds. Say that a driver reports the bounds the device holds, and `None` only where it holds none, so `None` is never a driver's rendering of a held range.
- N5 (P12): FortiOS `accounting-server` entries carry an address of their own. State that the driver maps an entry to `acct_secret` only where its address is the registered server's, and raises otherwise.
- N6 (P13): for SR OS, whose default rate is not established, say that the read raises (or the member is refused) until the device check settles it. The driver never assumes "every packet".
- N7 (P14): an IPv6 address in `virtual_ip` is wrong on every family under the stated scope. By the driver rules' error test (P7) that is a `ValueError`, not a per-value refusal.
- N8 (P15): no member reads whether unsaved changes exist, so a reset's outcome differs between save-based and commit-based families in a way a test cannot see beforehand. Point to the out-of-scope save member in `GAPS.md`. For `SnmpCommunity`, the evidence names no family that holds one string twice; add one, or drop the sentence.
- N9: question 3 lists P5, P6, P9, P10, P11 and P13 as `extend`. "Amends an unreleased *Added* row" would be more exact, and matches the changelog's own wording for `OperatorLogin`.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | Applied: the write keeps the order held; for none, the driver states what it writes, with its source. | P1, `set_access_policy` |
| C2 (P1) | Applied with the sentence given. | P1, `set_access_policy` |
| C3 (P1, P2, P4) | Applied: both design documents are named, and the two families have rows. They publish no interface for these settings, so their members are refused whole. The count of P4 is stated per list. | Neutrality evidence of P1, P2, P4; question 7 |
| C4 (P4) | Applied. No member reads rules bound to a VLAN or a routed interface, so `GAPS.md` gets an entry. | P4; open point 4 |
| C5 (P4) | Applied: the read returns `PortQosRule`, the rule and `managed`. | P4; Release and migration |
| C6 (P4) | Applied. | Release and migration, *Reference drivers* |
| C7 (P8) | Resolved by a second field, as the maintainer decided. `discard` means on every family that the device drops the traffic; `discard_notice` says whether the sender is told: `SENT`, `SILENT` or `UNSTATED`. No family reads as silent before that is established, and an ordinary null route does not make the whole list raise. The default the review could not confirm is documented: the null interface answers. | P8; "Settled with the maintainer", 2; open points 7 and 8 |
| C8 (P10) | Not applied: it contradicts the driver rules, P1, item 5. "A setting several objects share is written, never refused for its reach." and "Where two functions share a *value*, the write is sent, both reads report the new value, and the driver states the shared place. It is no longer refused." One server list for two scopes is such a value: the other scope's read reports the new list, and no object is displaced. | P10, unchanged |
| C9 (P15) | Applied: the key is (*interface*, *area*), the area compared by value. | P15 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken: the rows go under *Changed*. A cannot-tell value is not part of this item, as the note says. | Release and migration |
| N2 | Taken. | P2, device checks |
| N3 | Taken: `frozenset[int]`, so that equal sets compare equal without a rule on order. | P5 |
| N4 | Declined. `None` is defined as the widest range the device's own form holds. On a family that always stores a range, a held range equal to it is that state, and a written `None` would otherwise not read back. | P6, unchanged |
| N5 | Taken. | P12, Neutrality evidence |
| N6 | Taken: the read raises, and a write of `None` is refused, until the check. | P13, device checks |
| N7 | Taken: `ValueError`. | P14 |
| N8 | Taken: `GAPS.md` gets an entry for the save member and the read of unsaved changes. The sentence on a community held twice is dropped, with its open point; the general rule for a repeated key applies. | P15; Out of scope |
| N9 | Declined: the mechanism names are those of the ladder. "What is new and what is released" says which items change unreleased text. | Summary |

## Review response (testprotocols review team, 2026-12-25)

Not a status refresh: the delta adds design to P8 beyond what C7 asked for (a new enum `DiscardNotice` and a new field `StaticRoute.discard_notice`), and this review raises a new condition on it. This review counts as a round (round 2).

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1, C2 and C3 met: the write keeps the held method order, the failure outcome is stated, and both switch lists are cited |
| P2 | accept | yes | C3 met: UniFi and Aruba Instant On 1960 have rows and a consequence |
| P3 | accept | yes | carried from 7e248ad |
| P4 | accept | yes | C3 to C6 met: the first sentence says what the read returns, `PortQosRule.managed` makes the managed list readable, a `GAPS.md` entry is planned, and the reference-driver condition is in Release and migration |
| P5 | accept | yes | N3 taken: `frozenset[int]` gives `read == written` with no rule on order |
| P6 | accept | yes | carried from 7e248ad |
| P7 | accept | yes | carried from 7e248ad |
| P8 | accept with conditions | yes (N2) | C7 is met by a redesign. Escalated: `DiscardNotice.UNSTATED` is a cannot-tell member on an enum the caller passes, an exception to a recorded rule that the proposal does not name (C1) |
| P9 | accept | yes | carried from 7e248ad |
| P10 | accept | yes | prior C8 withdrawn: it contradicted the accepted driver rules, P1 item 5, which the text follows |
| P11 | accept | yes | carried from 7e248ad |
| P12 | accept | yes | N5 taken; no new finding |
| P13 | accept | yes | N6 taken: the SR OS read raises and a `None` write is refused until the device check |
| P14 | accept | yes | N7 taken: an IPv6 address is a `ValueError` |
| P15 | accept | yes | C9 met: the key is (*interface*, *area*); the sentence on a community held twice is dropped |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:92-93` |
| C2 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:95-96` |
| C3 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:116-117`, `:128-132`, `:185-188`, `:321-326` (the count per list: 6 of 7 routing-switch families, 5 of 7 access-switch families), and in reviewer question 7 |
| C4 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:259-266`, `:309-310`, `:1242-1243`, `:1368-1369` |
| C5 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:238-252`, `:291-295`, `:1289`, `:1295` |
| C6 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:1253-1256` (N1 on the wording) |
| C7 | met, by a redesign (escalated, see P8 below) | `docs/proposals/2026-12-25-router-and-switch-records.md:550-564`, `:624-643` |
| C8 | withdrawn (the condition contradicted an accepted rule) | `docs/proposals/2026-12-24-driver-rules.md:93-107` on `main`; P10 at `docs/proposals/2026-12-25-router-and-switch-records.md:852-855` |
| C9 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:1186-1188`, `:1231` |

**C8, withdrawn.** The contributor is right. The driver rules proposal (`docs/proposals/2026-12-24-driver-rules.md`, status `accepted`, Outcome of 2026-12-24) replaces "Shared-object scope" in P1, item 5. A setting several objects share is now written, "never refused for its reach". Where two functions share a *value*, "the write is sent, both reads report the new value, and the driver states the shared place" (`:93-107`). The same item amends question 12 *One device list*, which the prior condition relied on. Only two exceptions keep a refusal:
- a slot that holds one object at a time, where one write would displace the other;
- one management service on a shared list.

Junos's single destination list for both accounting scopes is neither of these. After a write, the other scope's read reports the new list; nothing is displaced. P10 sends the write and states the reach in a `lossy:` line, which is what the accepted rule asks. P10 therefore keeps no condition.

### 0. Neutrality

The delta adds vendor and product names only inside the evidence tables and the device-check lines under them (P1, P2, P4, P8, P12, P13). These are quoted documentation phrases about Cisco, Juniper, Nokia, Aruba, Ekinops, Huawei, Arista, Fortinet, H3C and MikroTik. The delta adds no organisation, site, host, address, person or ticket identifier. The PR still changes only the one proposal file. No violation.

### 1. Recorded decisions

- P10 now agrees with the accepted driver rules, P1 item 5 (see C8 above).
- P8 calls on "Shared-object scope" for the IOS XE null-interface setting (`:577-581`). As amended, the rule allows that: a shared value is written and its reach stated.
- P8's `UNSTATED` in a request departs from rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md:328-331`): "An enum a caller passes has no cannot-tell member". The item argues the choice ("Why `UNSTATED` in a request", `:608-610`), and "Settled with the maintainer", 2, records the three-valued field. But "Decisions reopened" (`:1314-1323`) does not name the rule, and the argument does not cite it. The only recorded exception to date is `SecretForm`, by the maintainer's decision of 2026-12-11 (`precise-types-design.md:380-386`). Because the item argues its choice, this is a condition, not a decline (C1).

### 2. Vendor and tool neutrality

- The switch items now cite both recorded lists, and every family has a row (C3).
- P8's table covers the reviewed families of `StaticRoutes` across the managed router, the switches and the SD-WAN appliance. Each row names what decides the notice and which values the family reads and takes.

I could not open Cisco's null-interface page to confirm the quoted IOS XE default ("By default, a packet sent to the null interface causes the router to respond by sending … an ICMP unreachable message"). Two URLs for the IOS XE interface configuration guide returned 404. The quote matches the wording of Cisco's IOS interface guide as I know it, and the IOS XE IPv4 read depends on it (N3).

### 3. Placement ladder walked

- **P8: rung 3, two defaulted fields.** No cheaper rung fits. A driver cannot state the notice without a field, and "a flag that does not speak of the notice" was rejected for a stated reason: a removed route could come back as the other kind.
- **P4:** `PortQosRule` is a new read-only record beside the new member. It is part of the rung-5 `extend` already accepted, and no existing record carries `managed`.
- **P5:** `frozenset[int]` changes an unreleased field, so no period applies.

The delta adds no other contract change.

### 4. Correct home

Unchanged: `testprotocols`. `PortQosRule` and `DiscardNotice` are records and enums with no logic.

### 5. Overlap with capability protocols

- `PortQosRule.managed` makes the overlap between `get_rules` and `get_port_rules` readable, which was the aim of C5.
- No other member writes a null interface's ICMP setting: I searched `testprotocols` on public `main` for an unreachable-message setting and found none.
- No new overlap.

### 6. Overlap with operations

None. No `testoperations` operation takes a `StaticRoute` or reads `SwitchQos` (`:1335`, checked against the index).

### 7. One consumer, and why now

The substitute is unchanged: the neutrality evidence across the reviewed-family lists, plus question 12's *One meaning* clause.

Corpus impact, reference corpus (commit 82152e3):
- **P8:** `StaticRoutes` reaches 8 of 8 managed-router families, 6 of 7 switch families and the SD-WAN appliance. That is consistent with the proposal's fifteen drivers, eight of which read `UNSTATED` only. Every driver either fills the field or refuses a value, as the driver-author table says (`:1292`).
- **P4:** the count per list stands: 6 of 7 on the routing-switch list, 5 of 7 on the access-switch list. Both are majorities, so the member is core, with the reference-driver condition now in the text (`:1253-1256`).

### 8. Every write verifiable

- **`add_static_route` with `discard_notice`:** shown by `list_static_routes`. Every value a family takes is one its read gives (`:563-564`), so a write reads back as written.
- **Multi-step write.** On IOS XE IPv4, a notice other than the one in effect is two device steps: the route, then the null interface's setting. The released failure outcome of `add_static_route` (`static_routes.py:84-86`) already covers a write rejected at any step. Its text speaks of "the as-found entry of `route`'s key", though, while the shared setting lies outside the entry (N4).
- **`remove_static_route`:** leaves the shared setting as held (`:585-586`). That is stated.

### 9. Precise types

- `DiscardNotice` is an `Enum` over a closed set. Its `StrEnum` base matches `AccountingScope` and the other new enums in this proposal.
- `discard_notice: DiscardNotice | None` gives `None` one stated meaning: "no discard route".
- `PortQosRule` is a frozen dataclass with two typed fields.
- `speeds_mbps: frozenset[int]` is precise.

No imprecise member is added.

### 10. Proportionality

- No runtime code enters `testprotocols`. The new `ValueError` combinations in P8 are docstring-stated checks for the driver (C1, C5 of "The contract model").
- `PortQosRule` is a plain record (C5).
- `DiscardNotice` is a closed set the contract defines. It is not an open vocabulary, and `UNSTATED` is a cannot-tell member, not an `OTHER`.
- **What a type checker catches afterwards:** a driver that returns a bare `QosRule` from `get_port_rules`, and a `PortLinkConfig` built with a positional tuple.
- **Heavier than needed (note).** `discard` and `discard_notice` encode one bit twice: `discard` is `True` exactly when `discard_notice` is not `None`, and the mismatch needs a `ValueError` row of its own (N2).

### 11. Method grain

- **P8, Orthogonal.** The IOS XE null-interface setting is shared by every null route. Under the accepted driver rules (P1, item 5) it is written, and its reach is stated in a `lossy:` line. That is a shared value, not a displacement. No other member writes the setting. No finding.
- **P8, Atomic.** On IOS XE the route and the interface setting are two commands with no candidate commit. The short window between them is the family's own sequence, and the setting's reach is stated. See N4 on the failure text.
- **P4.** No change in grain. `get_port_rules` is still a read only.
- **Orchestration.** None.

### 12. Unambiguous members

**(a) Nothing-values.**
- `discard_notice=None`: one meaning, no discard route.
- `PortQosRule.managed=False`: one meaning, an entry of another list.
- `speeds_mbps` empty: no restriction.

**(b) Driver-filled enums.**
- `DiscardNotice` has its cannot-tell member, `UNSTATED`, defined narrowly (`:560-561`).
- It is also the enum the caller passes in `StaticRoute` to `add_static_route`. In a request, `UNSTATED` means "the driver touches no setting that decides the notice" (`:561-563`). That is the keep-as-held meaning the recorded design gives to an explicit request member (`AS_HELD`, `precise-types-design.md:189`, `:388-389`), next to the cannot-tell meaning on a read.
- The proposal argues that the two meanings are one ("the record makes no statement"), and its round-trip rule keeps a read written back exact. Within one family, a family takes `UNSTATED` only where its read gives nothing else. Even so, this is the case rule 2 excludes, and the record must either name the exception or split the enum (C1).

**(d) Keys.**
- `discard_notice` is a non-key field, and an update in place follows the released `add_static_route` upsert of non-key fields (`static_routes.py:38-45`). No finding.
- `OspfInterfaceSettings` by (*interface*, *area*): C9 met.

**(e) One meaning.**
- `discard=True` now means "drops the traffic" on every family. Whether the sender is told is a field of its own, filled from held configuration or documentation, or else `UNSTATED`. This closes prior C7.
- `DOT1X_OR_MAC_AUTH` on a write keeps the held order: C1 met.

**(g) Partial reads.** `get_port_rules` now names what it leaves out and points to `GAPS.md`. No finding.

**(h) One device list.**
- `managed` gives the position of the managed list's entries in `get_port_rules`. No finding.
- P10: the shared destination list is a shared value under the accepted driver rules. No finding.

### Conditions
- C1 (P8): Settle `UNSTATED` in a request against rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md:328-331`) in one of two ways:
  - **(a) Keep one enum.** Add a row to "Decisions reopened" naming that rule and the maintainer's decision of 2026-12-25. Give the reason, which is the `SecretForm` reason: a read written back unchanged. State how it differs from `SecretForm`: `UNREADABLE` is rejected on a write, but `UNSTATED` is taken, and means the driver touches no setting that decides the notice. Say that the `feat:` PR records the exception in that section beside `SecretForm`.
  - **(b) Split the enum.** Use a request enum (`SENT`, `SILENT`, and an explicit `AS_HELD`) and a result enum (`SENT`, `SILENT`, `UNSTATED`). The read-to-write mapping is then a `testoperations` transition (rule C6), as for `RemoteLoginAuth` and `RemoteLoginAuthKind`.

### Notes
- N1 (P4): The *Reference drivers* paragraph (`:1253-1256`) lists three of the four reference-corpus rules for a write that is sent. Add "requires a published positive acknowledgement", so the paragraph matches prior C6 and `docs/archetypes/README.md`, "The reference corpus".
- N2 (P8): `discard` is `discard_notice is not None`. A single `discard_notice: DiscardNotice | None` would carry the same fact without the extra `ValueError` combination. Keeping both is heavier than needed, not wrong.
- N3 (P8): The IOS XE row quotes Cisco's null-interface default without a document title or section. Cite the guide and the section, since the IOS XE IPv4 read of `SENT` for a Null0 with no `no ip unreachables` rests on it. This review could not open the page.
- N4 (P8): On a family where one setting decides the notice, say that the released failure outcome of `add_static_route` covers the shared setting as one of the steps. After a rejection the state is the steps applied, the setting included where it was written first, or the as-found state where the family commits atomically.
- N5: The round-1 review response sits after the round-2 response to conditions (`:1386`, `:1412`). Moving it before the response keeps the rounds in order for a reader.

## Round 3 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P8) | Applied, way (a): one enum, with the exception named as reopened. The maintainer decided on the second field and its three answers; the exception is this proposal's and is put to the maintainer. | P8, *Why `UNSTATED` in a request*; "Decisions reopened"; open point 7 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken. | Release and migration, *Reference drivers* |
| N2 | Declined, both fields stay. The maintainer decided on a second field beside the flag, and `discard` alone answers the common question, whether the route drops traffic. | P8, unchanged |
| N3 | Taken: the guide, its chapter and section are cited. | P8, Neutrality evidence |
| N4 | Taken: the shared setting is one of the steps of the failure outcome. | P8, `add_static_route` |
| N5 | Taken: each review stands before the response to it. | the rounds below "Settled with the maintainer" |

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on cbf6500; not a round. The delta answers the one condition and takes up four notes. It adds no member, field, signature or placement.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | carried from cbf6500 |
| P2 | accept | yes | carried from cbf6500 |
| P3 | accept | yes | carried from cbf6500 |
| P4 | accept | yes | carried from cbf6500; the *Reference drivers* paragraph now names all four reference-corpus rules |
| P5 | accept | yes | carried from cbf6500 |
| P6 | accept | yes | carried from cbf6500 |
| P7 | accept | yes | carried from cbf6500 |
| P8 | accept | yes | C1 met by way (a): the exception to rule 2 is named in "Decisions reopened", argued from the `SecretForm` precedent and put to the maintainer as open point 7. The failure outcome covers the shared setting, and the Cisco citation is now verified |
| P9 | accept | yes | carried from cbf6500 |
| P10 | accept | yes | carried from cbf6500 |
| P11 | accept | yes | carried from cbf6500 |
| P12 | accept | yes | carried from cbf6500 |
| P13 | accept | yes | carried from cbf6500 |
| P14 | accept | yes | carried from cbf6500 |
| P15 | accept | yes | carried from cbf6500 |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-25-router-and-switch-records.md:612-617`, `:622-623`, `:1332`, `:1384-1386` |

**C1.** Way (a) asked for five things. All five are now in the document:
- **The rule is named.** "Decisions reopened" has a row for "An enum a caller passes has no cannot-tell member", citing `docs/architecture/precise-types-design.md`, "The cannot-tell member", rule 2 (`:1332`). The rule is quoted the same way on `main` (`precise-types-design.md:328-331`).
- **The reason.** It is the `SecretForm` reason: a route that was read can be written back unchanged (`:614-615`, `:1332`). That matches the recorded exception (`precise-types-design.md:380-386`).
- **The difference from `SecretForm`.** `UNREADABLE` is rejected on a write, while `UNSTATED` is taken there and means the driver touches no setting that decides the notice (`:615-616`, `:1332`).
- **The `feat:` PR records the exception** beside `SecretForm` (`:617`).
- **The maintainer's decision of 2026-12-25 is named** (`:1332`). The contributor also separates two things. The maintainer settled the second field and its three answers ("Settled with the maintainer", 2). The exception itself is this proposal's and goes to the maintainer as open point 7, with a recommendation (`:1384-1386`). That is the accurate way to record it, and the row no longer reopens the rule silently.

The rejected alternative (way (b)) is also argued now (`:622-623`).

### 0. Neutrality

The delta adds one vendor citation, the Cisco guide title and section, inside P8's Neutrality evidence table (`:634`). It adds no organisation, site, host, address, person or ticket identifier. The rest of the delta is text the contributor wrote or moved, and a new "Round 3 — response to conditions" table. The PR still changes only the one proposal file. No violation.

### 1. Recorded decisions

- **P8.** The departure from rule 2 of "The cannot-tell member" is now named in "Decisions reopened" and argued in the item (C1 above), so it is not a silent reopening. Accepting the item makes the exception, as open point 7 recommends. The Outcome should say so (N1).
- The other rows of "Decisions reopened" are unchanged.

### 2. Vendor and tool neutrality

**The factual crux, verified.** The previous review could not open Cisco's page. This time I fetched the chapter the IOS XE row now cites: IP Routing Configuration Guide, Cisco IOS XE 17.x, "Configuring Virtual Interfaces" (`/c/en/us/td/docs/routers/ios/config/17-x/ip-routing/b-ip-routing/m_ir-cfg-vir-if-xe.html`, in the guide's "Tunneling" group). Its "Null Interfaces" section has the quoted sentence: "By default, a packet sent to the null interface causes the router to respond by sending an Internet Control Message …".
- Its configuration task says: "The only interface configuration command that you can specify for the null interface is the no ip unreachables command."
- The page has an "ICMP Unreachable Messages from Null Interfaces" subsection.
- The page says nothing about IPv6 for the null interface. That supports the row's IPv6 `UNSTATED` until the device check (`:648-651`).

The IOS XE IPv4 read of `SENT` and `SILENT` therefore rests on a published page. The other rows are unchanged.

### 3. Placement ladder walked

No change. P8 stays on rung 3: two defaulted fields. The delta adds no contract change.

### 4. Correct home

Unchanged: `testprotocols`.

### 5. Overlap with capability protocols

No change. No new overlap.

### 6. Overlap with operations

No change. Way (a) keeps one enum, so no read-to-write transition is needed in `testoperations`.

### 7. One consumer, and why now

Unchanged. The substitute is the neutrality evidence across the reviewed-family lists. The P4 condition on reference drivers is now worded to match `docs/archetypes/README.md`, "The reference corpus" (`:1261-1265`). It names all four rules:
- check the device's immediate response;
- raise on a rejection;
- require a published positive acknowledgement;
- read no state back.

### 8. Every write verifiable

**`add_static_route` (P8).** On a family where one setting decides the notice for every discard route, the failure outcome now counts writing that setting as one of the steps (`:583-585`):
- Where the family commits atomically, the setting and the entry are as found after a rejection.
- Otherwise the steps applied before the rejection stay, the setting included where it was written first.

This is the form question 8 asks for: as-found only where the family's own mechanism gives it, never a promise on every family, and the driver puts nothing back. Which step comes first on IOS XE is a per-family fact (N2).

`remove_static_route` and `list_static_routes` are unchanged.

### 9. Precise types

No change. `DiscardNotice` is unchanged, and one enum is kept by way (a).

### 10. Proportionality

No change. Keeping one enum avoids a second enum and a transition in `testoperations`, which is the lighter form. The contributor declined the prior note on `discard` and `discard_notice` holding one bit twice, and gave a reason (Round 3 response). As a note, it binds nothing.

### 11. Method grain

No change to P8's grain. The shared IOS XE setting is still written and its reach stated, under the accepted driver rules, P1, item 5. The failure text now covers it (question 8). No finding.

### 12. Unambiguous members

**(b) Driver-filled enums.** `DiscardNotice.UNSTATED` is still both a cannot-tell member on a read and a value the caller passes. Rule 2 forbids that unless an exception is recorded, and the exception is now named, argued and put to the maintainer (C1 above). On meaning:
- In a request, `UNSTATED` means the driver touches no setting that decides the notice (`:561-563`).
- A family takes it only where its read can give nothing else (`:563-564`, `:616-617`).
- Open point 8 still refuses `UNSTATED` on a family whose read always knows (`:1387-1388`).

So a test that writes back what it read gets the same entry on every family. No finding.

The other checks are unchanged from cbf6500.

### Conditions
None.

### Notes
- N1 (P8): the "Decisions reopened" row (`:1332`) leaves the exception to rule 2 to the maintainer through open point 7. The Outcome that closes this proposal should record the maintainer's answer to open point 7 with its date. The `feat:` PR's entry in `precise-types-design.md` can then cite a decision, as the `SecretForm` entry cites the one of 2026-12-11.
- N2 (P8): on IOS XE IPv4, the route and the null interface's setting are two device steps. Which one is written first decides the state after a rejection (`:583-585`). Name that order in the same `lossy:` line that states the setting's reach, so a test knows which step may remain.

## Review response (testprotocols review team, 2026-12-26)

Not a status refresh: besides folding back N1 and N2 of the approve review on 9464889, the delta changes P6. Open point 5 was decided the other way, so `gateways=[]` beside a *network* now means "hands out no gateway", and the recorded "both or neither" rule goes. P6 is escalated to a full review below, and it raises one condition. The review counts as a round under the runner's rule. Round 3 was the last the README allows, so the maintainer decides whether C1 is answered in this PR or carried to the `feat:` PR.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | carried from 9464889 |
| P2 | accept | yes | carried from 9464889 |
| P3 | accept | yes | carried from 9464889 |
| P4 | accept | yes | carried from 9464889 |
| P5 | accept | yes | carried from 9464889 |
| P6 | accept with conditions | yes | escalated: a pool with no gateway is sound and argued, but the write's docstring keeps the dropped "one without the other" rule, and the derived form no longer says that it derives the gateway (C1) |
| P7 | accept | yes | carried from 9464889 |
| P8 | accept | yes | carried from 9464889. N1 is folded into the Outcome (open point 7 accepted, 2026-12-26) and N2 into the `lossy:` line (`:600`) |
| P9 | accept | yes | carried from 9464889 |
| P10 | accept | yes | carried from 9464889 |
| P11 | accept | yes | carried from 9464889 |
| P12 | accept | yes | carried from 9464889 |
| P13 | accept | yes | carried from 9464889 |
| P14 | accept | yes | carried from 9464889 |
| P15 | accept | yes | carried from 9464889 |

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| — | the review of 9464889 had no conditions | — |

**The Outcome, checked as a final-round status refresh.**
- Every item has a decision and a date (`:1426-1442`).
- No item is raised above its review decision: 9464889 accepted all fifteen.
- The answer to open point 7 is recorded with its date (`:1389`, `:1435`).
- The header now reads `accepted` (`:8`).

The one revision that adds design is P6, reviewed below. Its decision here becomes `accept` once C1 is met.

### 0. Neutrality

The delta adds one vendor citation, Cisco IOS XE's DHCP configuration guide, inside P6's Neutrality evidence (`:480-483`). It adds no organisation, site, host, address, person or ticket identifier. The PR still changes only the one proposal file. No violation.

### 1. Recorded decisions

**P6 (escalated).** "Both or neither" is recorded in two places:
- `InterfaceDhcpConfig` (`models/switch_routing.py:163-164`) and `set_interface_dhcp` (`interface_dhcp.py:28-29`) on `main`;
- `docs/architecture/managed-router-protocol-design.md`, `InterfaceDhcp` [L1] (`:1861-1872`) and M69 (`:5440`). M69 says "at removal both are required in server mode" and was accepted by the maintainer on 2026-10-18.

The proposal names the reopening in "Decisions reopened" (`:1347`). It gives new evidence: a pool can name no gateway, as for a network meant to stay isolated, and IOS XE documents `default-router` as optional. It records the maintainer's decision on open point 5 (`:1402-1403`), and it rewords the deprecated form so that only *network* becomes required (`:438-439`). That is an argued reopening, not a silent one.

The row cites only "the record on `main`", not the design document and M69 (N1). The general sentence that the managed-router design document is "updated in the same `feat:` change" (`:1335-1337`) covers rewriting [L1] and M69.

### 2. Vendor and tool neutrality

**The factual crux, verified.** I opened IP Addressing Configuration Guide, Cisco IOS XE 17.x, chapter "Configuring the Cisco IOS XE DHCP Server", task "Configuring a DHCP Address Pool". Step 14 reads "(Optional) Specifies the IP address of the default device for a DHCP client." The page does not say what the server sends without it. That matches the proposal's "not established for every family" (`:482-483`). The proposal cites the chapter as "Configuring the Cisco IOS DHCP Server" (N2).

The clause for a server that "hands out an address of its own" (`:425-427`) describes real behaviour. The dnsmasq manual says the default router option is "set to the address of the machine running dnsmasq", and that defining the option with no data (`--dhcp-option=option:router`) means "no router option being sent". So on families built on dnsmasq the read reports that address, and `[]` has the form that turns it off.

The other families have no published evidence yet. They are covered by the pre-merge check (`:485-487`): until a page or a device shows what such a pool hands out, the read raises and `[]` is refused per value, and "a driver never reports `[]` on an assumption". Under question 12 that refusal is not a finding. The design holds against the `InterfaceDhcp` reviewed families.

### 3. Placement ladder walked

P6 stays on `extend` of an unreleased field (`:458-460`). The change adds no field or member. It gives `[]` beside a *network* a meaning and replaces a `ValueError` with a per-family refusal (`:453-457`). No cheaper rung fits: no existing value can state "hands out none".

### 4. Correct home

Unchanged: `testprotocols`.

### 5. Overlap with capability protocols

No new overlap. `VlanConfig`'s gateway is still the appliance's own address (`:464`).

### 6. Overlap with operations

No change. The derivation operation recorded in [L1] (the address read, then the write) produces a *network* and a gateway. It never needs the new `[]` value.

### 7. One consumer, and why now

Unchanged. The substitute is the neutrality evidence over the `InterfaceDhcp` reviewed families. P6 adds no member, so the corpus impact recorded for this proposal is unchanged.

### 8. Every write verifiable

**`set_interface_dhcp` (P6).** `get_interface_dhcp` reports *network* and *gateways* of the pool the device holds (`interface_dhcp.py:76-78`), so `[]` written beside a *network* has its paired read. On a family whose server hands out its own address, `[]` is written as the form that turns this off, and the read then shows `[]`. Where no such form exists, `[]` is refused (`:425-427`, `:456`). Nothing is normalised without being stated.

The failure outcome is unchanged. `get_interface_dhcp` is still the paired read.

### 9. Precise types

No change. `gateways: list[str]` is already part of P6.

### 10. Proportionality

No typing change in the delta. It adds no runtime code to `testprotocols`: the `ValueError` for gateways without a *network* is stated in the docstring, as before. `yes`.

### 11. Method grain

No change to P6's grain. Turning off the own-address router option is part of the same pool write and the same concern. No finding.

### 12. Unambiguous members

**(a) Values for "nothing", P6.** The record is clear:
- In server mode with a *network*, `[]` means the pool hands out no gateway (`:421`).
- In the other modes `[]` is not applicable, and *network* is `None` (`:422`).
- In server mode without a *network*, `[]` is the deprecated derived form (`:431`, `:438`).

The read always gives a *network* in server mode, so a read value has one meaning.

Two texts the item leaves to the mechanical "*gateway* becomes *gateways*" substitution (`:437`) do not follow:
- **The write keeps the dropped rule.** `set_interface_dhcp` says, on `main`, "the pool is the config's *network* and *gateway* when both are given … One of the two given without the other is invalid input: `ValueError` before any device I/O" (`interface_dhcp.py:26-29`). After the substitution, the write's docstring still makes a *network* with `gateways=[]` a caller error, while the record now gives it a meaning. One member gives two rules for one value, and a driver has to pick between them.
- **The derived form no longer says what it hands out.** Today the derived form takes "the pool's network and router from the interface's address" ([L1], `:1862`). The record said "when *they* are absent", meaning both fields. The new sentence says only "Without a *network* the driver derives the pool from the interface's address" (`:431`), and `gateways` defaults to `[]`. A driver could read it either way: it derives the interface's address as the gateway, as 0.13.0 did, or it hands out none. A 0.13.0 test that writes a server config without a *network* would then lose its default router on some families and keep it on others.

Both are conditions under question 12 (C1).

**(d) Keys.** Unchanged.

**(f) Omission.** `gateways` is a complete list. An empty list is stated to mean "none" beside a *network*, the same as `dns_servers`. It is not "leave as is". No finding.

### Conditions
- C1 (P6): give replacement text, in P6, for the pool sentences of `set_interface_dhcp` (`interface_dhcp.py:26-29` on `main`) instead of the mechanical rename. The text should match the record: *network* with *gateways* (`[]` included) is written as given; gateways without a *network* is `ValueError` before any I/O. In the record sentence that replaces "When they are absent …" (`:429-431`), also state what the deprecated derived form hands out. It derives the network and the gateway, the interface's own address, as on `main` today. `gateways=[]` without a *network* does not mean "none". The `feat:` PR's docstrings carry both texts.

### Notes
- N1 (P6): the "Decisions reopened" row for "both or neither" (`:1347`) could name where the decision is recorded: `docs/architecture/managed-router-protocol-design.md`, `InterfaceDhcp` [L1] and M69 (accepted by the maintainer, 2026-10-18). Then the `feat:` PR knows that M69's "at removal both are required" becomes "*network* is required".
- N2 (P6): the Cisco chapter is now titled "Configuring the Cisco IOS XE DHCP Server" (IP Addressing Configuration Guide, Cisco IOS XE 17.x). The step is 14 of "Configuring a DHCP Address Pool". The citation at `:481-482` could use that title and step.
- N3 (P6): the migration row for users of `main` (`:1329`) could add that a *network* given without gateways, which used to raise `ValueError`, now writes a pool that hands out no gateway. A test that forgot the gateway is no longer told.

## Design delta (2026-12-26)

Written with the `feat:` PR. The items stand as accepted; the implementation states these points differently.

- **P14, `GatewayRedundancy.list_groups`.** The first sentence reads "Return every IPv4 redundancy group but those
  named below." The driver rules (P4, their Design delta) had added those last words for two cases. The IPv6 groups leave the
  paragraph below it, as P14 decides; a group of a protocol the driver does not write stays in it, since no
  item covers that case.
- **P4, `SwitchQos.get_rules`.** The interim paragraph of the driver rules on policies of another name goes, with
  its line in `GAPS.md`: those lists are now outside the member by its own text, and `get_port_rules` reports them.
- **P4 and P14, `docs/archetypes/README.md`, "Read and write reach".** The rule names the two stated exceptions, so
  that it and the docstrings agree.
- **P6, two sentences outside the replaced spans.** In the record, "When both are given the driver writes them" becomes
  "With a *network* the driver writes it and *gateways*", since `gateways=[]` is a value of its own. In
  `get_interface_dhcp`, `None` bounds are "the widest range" of the record, no longer "the whole subnet".
- **P8, two sentences outside the replaced spans.** In `StaticRoute`, a family whose entry always names an exit
  interface refuses `interface=None` for an entry with a next hop only; a discard route has none. In
  `add_static_route`, the list of non-key fields names `discard_notice`.
- **P15, `OspfInterfaceSettings`.** It takes the sentence on area IDs without "*areas* is a set", which is a field of
  `OspfConfig`.

After an independent review of the implementation:

- **P4, `SwitchQos.set_rules`, an empty list.** The refusal begins "With a non-empty rule list". The accepted text also covered
  `set_rules([], PortScope.ALL)`, which the same docstring accepts with any scope; an empty list displaces nothing.
- **P4, `SwitchQos.set_rules`, the held scope.** Added: a scope the managed list already holds is sent again. Otherwise
  writing back what was read is refused where a port later got a list of its own beside a switch-wide one.
- **P8, `StaticRoutes.add_static_route`.** Added: a family that cannot hold a discard route beside a next hop for one
  destination (one route object, or one entry, per destination) refuses the add of either while the other is held.
  "The key" above decides it, but no docstring text carried it; the sentence goes by the result, since "one entry per
  destination" could be read as leaving out a route object with a list of next hops.
- **P8, the fields of a discard route.** `add_static_route` now says that a field the family's discard route cannot hold is
  refused per value; the item says so, but no docstring text carried it.
- **P10, `OperatorLogin.set_accounting`.** Added: both members are refused where the pages do not show whether the family accounts
  the scope. The error table above decides it; without the sentence the read could give `[]`, "accounted to no server".
- **P1, `PortSecurity.set_access_policy`.** Added, as the maintainer decided on 2026-12-27: an allow list, a *max_macs* or
  a *sticky* the family cannot hold beside the type is refused per value, with nothing sent. The accepted text did not say
  what a request such as `DOT1X` with an allow list does; left out silently, the caller would take the list to be in force.
- **Smaller additions.** P2: the driver's docstring states whether the native VLAN still passes. P9, `set_login_order`:
  `KeyError` for a name that is not registered holds where the order names servers. P12, `update_server`: a rewrite that cannot
  carry a separate *acct_secret* across is refused as for *secret*. P8, `StaticRoute`: one next hop, "or none, for a
  discard route".

After the first review of the `feat:` PR (2026-12-27):

- **P4, `SwitchQos.set_rules`, the way out.** The refusal stands as accepted. The words "there is no way out through the
  contract" are replaced, because they are not true: a port list that leaves the port out is taken. Only where the other
  list is bound to the whole switch does no port list avoid it. `docs/archetypes/README.md`, "Shared-object scope", lists the
  refusal among its exceptions, since no function of `SwitchQos` removes the other list.
- **P6, the check "Before the merge of the `feat:` PR".** It is met in part. The maintainer accepted on 2026-12-27 that the PR
  merges so. Every reference family that implements `InterfaceDhcp` is counted, RouterOS once for its two drivers:
  - *Shown, 7 families*: Huawei VRP, Nokia SR OS, Juniper Junos (router), Juniper Junos (EX), Cisco Meraki MS, OpenWrt and
    RDK-B (from its published source). The evidence of the two Junos families is partial: the page speaks of a client that sends no parameter request
    list (DHCP option 55). What a client that asks for a router gets, and whether a pool without one commits, are device checks.
    Until they report, `[]` on those two rests on that page alone.
  - *Open, 11 families*: Cisco IOS XE (router), Cisco Catalyst (IOS XE), H3C Comware 7, Ekinops OneOS6, FortiOS, FortiSwitchOS,
    Arista EOS, Aruba AOS-CX, MikroTik RouterOS, AVM FRITZ!OS and prplOS. Their read raises over a pool without a gateway, and
    `[]` beside a *network* is refused per value. Each has a device check.
  - *Trigger*: a page or a device that shows it for a family ends the interim for that family.
- **P12, `AaaServerConfig`.** The record states the last row of the error table: a held default port no document prints makes
  the read raise.

Answered while the reference drivers were built (2026-12-27); no docstring changes:

- **P1, the evidence table.** Juniper Junos (EX): `mac-radius` under the authenticator interface is documented, beside 802.1X and
  alone (`restrict`). Neither it nor TP-Link Omada raises for both methods: the pages of each show 802.1X first and the MAC
  address after it. One device check stays open, on Omada. Arista EOS: no page found shows a port that admits nobody, so the
  driver refuses `BLOCKED`.
- **P2, the evidence table.** Cisco Catalyst (IOS XE): the command reference documents `switchport trunk allowed vlan none`, "none
  specifies an empty list".
- **P6, the number of gateways.** The table gives OneOS6, OpenWrt, prplOS and RouterOS one. The pages of each show a list, so the
  drivers read and write several, in order.
- **P7, RDK-B.** The data model lists a writable `Enable` for an option as for a reservation, so it no longer rests on the
  driver's reading.
- **P10, Nokia SR OS.** The guide lists the login among the accounted events, and says that start and stop messages are sent for
  commands only. Both members refuse `SESSIONS` there, so 6 of 8 families account both scopes, not 7.
- **P7, RouterOS.** The option menu lists every argument and flag, and `disabled` is not among them: the reference drivers
  refuse a DHCP option with `enabled=False` there.
- **P12, the evidence table.** The Dashboard API of Cisco Meraki MS takes a `secret` in every accounting entry, so it is a family with
  two. The driver writes *acct_secret* and reads it `UNREADABLE`.
- **P13, Nokia SR OS.** The default sampling rate is documented as 1 in 1000. The device check is closed, and the driver reports
  that rate where the interface names no profile.
