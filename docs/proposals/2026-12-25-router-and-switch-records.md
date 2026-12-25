# Proposal: records that state what routers and switches hold

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `router-and-switch-records` — maintainer-originated: a test reads ports, pools, routes, login and flow export on a router or switch and is never told something untrue, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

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
| P6 | DHCP pool: several gateways, and what open bounds mean | extend |
| P7 | DHCP reservation and option: their own switch | defaulted field |
| P8 | Static route: a route that discards traffic | defaulted field |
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
- **Neutrality evidence**: the ratified switch list.

  | Family | MAC authentication, alone or beside 802.1X | A port that admits nobody |
  | --- | --- | --- |
  | Cisco Catalyst (IOS XE) | command reference: `mab` "Enables MAC authentication bypass on a port" | `authentication port-control force-unauthorized` "Deny all access" |
  | Cisco Meraki MS | Dashboard API `accessPolicyType`: 802.1x, MAC authentication bypass, Hybrid authentication | not established |
  | FortiSwitchOS 7.6 | `auth-order {MAB \| MAB-dot1x \| dot1x-MAB}`, `mac-auth-bypass` | not established |
  | Aruba AOS-CX | REST 10.15 `aaa_auth_precedence`: `dot1x`, `mac-auth` | not established |
  | Juniper Junos (EX) | `mac-radius` under the authenticator interface | not established |
  | TP-Link Omada | Open API, switch 802.1X port information `authType`: 0 none, 1 802.1X, 2 MAC authentication, 3 both | `dot1x` "0: Force unauthorized" |
  | Arista EOS | not established | held by the driver's own reading; page not opened |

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
- **Neutrality evidence**: the ratified switch list.

  | Family | Every VLAN | No VLAN |
  | --- | --- | --- |
  | Arista EOS | the default | `none`: "VLAN list is empty (no VLANs)" |
  | TP-Link Omada | `networkTagsSetting` "0: Allow All" | "1: Block All" |
  | Cisco Catalyst (IOS XE) | the default | `none`, by the driver's own reading; page not opened |
  | FortiSwitchOS | no trunk switch: a port with an open list and no VLAN tagged reads as an access port | not established |
  | Meraki MS, AOS-CX, Junos (EX) | as their drivers read it | not established |

  *Device checks:* whether the native VLAN passes on an Arista, Omada and Catalyst trunk with an empty list.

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
  lists, each on ports of its own. Six of seven reference drivers read one list and leave the others out. So a
  test asks which QoS rules act on a port, reads an empty list, and the port marks traffic all the same. A write
  can also displace a list someone else put on the port.
- **Proposed design**:

  ```python
  @runtime_checkable
  class SwitchQos(Protocol):              # switch_qos.py; other members unchanged
      def get_port_rules(self, port: str) -> list[QosRule]: ...
  ```

  *`get_port_rules`, whole docstring:*

  > Return every QoS rule that applies to traffic received on *port*, whoever made it, in the order in which the
  > device evaluates them.
  >
  > The rules come from any list the device applies to the port: its own, one several ports share, or one for the
  > whole switch. A rule held switched off is returned in its place, with ``enabled=False``. Where a list on the
  > port takes the place of a switch-wide one, only the list that acts is returned. ``[]`` means
  > that no rule applies. Rules bound to a VLAN or a routed interface are not the port's and are not returned; the
  > driver's docstring says where the family has such rules.
  >
  > The read raises the no-acknowledgement error, naming the port and the rule or lists, where a rule that
  > applies cannot be stated by ``QosRule``, or where two lists apply and the family's documentation does not
  > say in which order. Another port's read is not affected. Raises ``KeyError`` for a port the switch does not
  > have.

  *`get_rules`: the sentence "Return the QoS classification rules." is replaced by*

  > Return the one rule list ``set_rules`` manages. Other lists the switch holds are not in it; the driver's
  > docstring says how it knows the managed list. ``get_port_rules`` reports every rule that applies to a port.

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
  `get_rules()`, unless a list of the port's own takes their place. It holds more where another list applies
  too. A rule can therefore be seen in two reads. The driver rules (P4, item 5) say that every rule is visible
  in exactly one place, so this is a stated exception: the two members answer different questions, and
  `get_port_rules` has no write.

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
- **Affected**: every `SwitchQos` driver gains a member. `set_rules` newly refuses a displacement.
- **Neutrality evidence**: the ratified switch list.

  | Family | Lists held, and what the driver reads today |
  | --- | --- |
  | Cisco Catalyst (IOS XE), Arista EOS | a policy per interface; only the policy of the driver's name is read |
  | Aruba AOS-CX | a policy per port, and one for the switch, which acts on every port without a policy of its own (by the driver's reading); the driver reads its own and the switch-wide one |
  | FortiSwitchOS | an ACL policy names `ingress-interface` ports, or `ingress-interface-all`; the driver reads the policies it marked |
  | Juniper Junos (EX) | a filter per interface; the driver reads its own |
  | TP-Link Omada | rules bound to ports or aggregates; the driver leaves these out |
  | Cisco Meraki MS | one rule list for the network, with no port field: it applies to every port |

  All seven are expected to implement the read. *Device checks:* the order in which FortiSwitch evaluates two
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
      speeds_mbps: tuple[int, ...] = ()
      duplex: Duplex | None = None
  ```

  `speeds_mbps` takes the place of `speed_mbps`, which goes. The record is new in 0.14.0.

  *`PortLinkConfig`: the sentences from "With ``auto_negotiate=True``" to "both are then required
  (``ValueError``)." are replaced by*

  > *speeds_mbps* are speeds in Mbit/s, compared as a set; the same speed twice is malformed (``ValueError``).
  > With ``auto_negotiate=True`` they are the speeds the port advertises, ``()`` meaning no restriction, and
  > *duplex* is the only duplex mode advertised, ``None`` meaning no restriction. With ``auto_negotiate=False``
  > the port is forced: exactly one speed and a *duplex* are required (``ValueError`` otherwise).

  *`PortLink.set_port_link`: the sentences from "With ``auto_negotiate=True``" to "both are then required
  (``ValueError``)." are replaced by*

  > ``PortLinkConfig`` states what its values mean with negotiation on and off. A family that can restrict
  > negotiation to one speed only refuses several per value.

  *`PortLink.get_port_link`: "with both values ``None``" becomes*

  > with ``speeds_mbps=()`` and ``duplex=None``

  | `auto_negotiate` | `speeds_mbps` | `duplex` | Meaning |
  | --- | --- | --- | --- |
  | `True` | `()` | `None` | negotiates freely |
  | `True` | `(1000,)` | `None` | advertises 1000 only |
  | `True` | `(100, 1000)` | `None` | advertises both |
  | `False` | `(1000,)` | `FULL` | forced |
  | `False` | `()` or several, or `duplex=None` | any | `ValueError` |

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

### P6 — model `InterfaceDhcpConfig`: several gateways, and what open bounds mean

- **Item**: P6, model `InterfaceDhcpConfig` (`models/switch_routing.py`) and capability protocol `InterfaceDhcp`.
- **Need**: two points of the same record, and one sentence of its write.
  - A pool can hand out several gateways. `gateway` holds one, so the read raises over an ordinary pool.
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
  > out, in order, the first preferred; in the other modes *network* is ``None`` and *gateways* is ``[]``. A
  > family whose pool holds fewer gateways than given refuses the list per value.

  *The rule "Both or neither" stays, and reads:*

  > Both or neither: a *network* with ``gateways=[]``, or gateways without a *network*, is invalid input,
  > ``ValueError`` before any I/O.

  In the other sentences of the record, of `set_interface_dhcp` and of `get_interface_dhcp`, and in the row of
  `DEPRECATIONS.md` for a server-mode config without them, "*gateway*" becomes "*gateways*".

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
  | One of `network` and `gateways` without the other | `ValueError` |
  | More gateways than the family's pool holds | refused |
- **Mechanism**: `extend`
  A field of an unreleased form is replaced. Keeping `gateway` beside a list would give
  one setting two places.
- **Placement**: promote to `testprotocols`.
- **Affected**: every `InterfaceDhcp` driver, mechanical in most; one stated line each on the bounds.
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
  `list_static_routes` raises, and one such route hides every other. A test cannot create one either.
- **Proposed design**:

  ```python
  @dataclass(kw_only=True)
  class StaticRoute:                      # models/sdwan_appliance.py; other fields unchanged
      destination_cidr: str
      gateway: str | None
      interface: str | None
      vrf: str | None = None
      discard: bool = False
  ```

  *`StaticRoute`: "At least one of the two is given: both ``None`` is malformed (``ValueError``) in every
  family." is replaced by*

  > ``discard=True`` is a route with no next hop: the device drops the traffic and sends no answer. ``gateway``
  > and ``interface`` are then both ``None``; one given with ``discard=True``, or both ``None`` with
  > ``discard=False``, is malformed (``ValueError``) in every family. A family that writes the route as a next hop
  > through a null interface reads it as ``discard=True`` and refuses that interface's name in ``interface`` per
  > value, naming ``discard``. A family that has no such route refuses ``True`` per value. A route that drops the
  > traffic and answers the sender is another form, which the record does not state.

  *Added to the paragraph on identity:*

  > The discard route of a destination is the entry whose ``gateway`` and ``interface`` are both ``None``; no other
  > entry has that key, so ``discard`` adds no argument to a removal.

  *`add_static_route`: "An entry whose ``gateway`` and ``interface`` are both ``None`` is malformed
  (``ValueError``)." is replaced by*

  > An entry whose ``gateway`` and ``interface`` are both ``None`` is malformed (``ValueError``) unless
  > ``discard`` is ``True``.

  *Added to `remove_static_route`, key form:*

  > ``gateway=None`` with ``interface=None`` names the discard route of the destination.

  *`list_static_routes`: "a discard or blackhole entry" becomes*

  > an entry that drops the traffic and answers the sender

  **The key.** The flag belongs to the identity: a discard route and a routed entry for one destination are two
  entries. It needs no place in the tuple, because the two `None` values already say it. So changing a route
  between the two is a removal and an add, as for any next hop. A family that holds one entry per destination
  cannot hold both; there the add is refused while the other is held, naming it (driver rules, P1).

  `distance`, `tag`, `name`, `enabled` and `probe` apply as on any entry, and are refused where the family's
  discard route cannot hold them.

  | Situation | Error |
  | --- | --- |
  | `discard=True` with a next hop; `False` without one | `ValueError` |
  | The null interface's own name in `interface` | refused, naming `discard` |
  | A route that drops and answers, on a read | no-acknowledgement error, as today |
  | A removal with both `None` and no discard route held | `KeyError` |

  *Alternatives.* A `RouteAction` enum was considered for the answering form too. That form's kinds differ per
  family and no test asks for them. A later field can add them.
- **Mechanism**: `defaulted field`
  No existing value is free: both `None` is an error today.
- **Placement**: promote to `testprotocols`.
- **Affected**: thirteen drivers stop raising and gain the write. The entries of 2026-12-09 and 2026-12-15 in
  `GAPS.md` lose this case.
- **Neutrality evidence**: the reviewed families of `StaticRoutes`.

  | Family | Form |
  | --- | --- |
  | Cisco IOS XE | `ip route … Null0` |
  | Ekinops OneOS6 | `null 0` as the next hop |
  | Huawei VRP | `ip route-static … NULL 0` |
  | FortiOS, FortiSwitchOS | `set blackhole [enable \| disable]` |
  | Juniper Junos | `discard`: drops without an ICMP message; `reject` answers |
  | Arista EOS | route table prints "directly connected, Null0" |
  | Nokia SR OS, H3C Comware 7, MikroTik RouterOS, Cisco Catalyst SD-WAN | by their drivers' reading |

  *Device checks:* whether a packet to the null interface is dropped without an ICMP message on IOS XE, OneOS6 and
  VRP by default. Some devices answer unless told not to. If one does, that is a setting of the interface, and the
  driver states it.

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

  *Device checks:* the SR OS rate when an interface names no profile.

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

  > An IPv6 address in *virtual_ip* or *secondary_virtual_ips* is refused per value.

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

  > A statement is identified by *interface* within the configuration. The same interface twice in one request is a
  > caller error (``ValueError``).

  An interface a device holds in two areas has two entries of one key. The read reports both, and a write that
  keeps the key is refused (driver rules, P3).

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

  For a string a device holds twice, `SnmpAgent.set_communities` takes the sentence of the driver rules, P3: the
  read reports both, and a list without the string removes both.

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
  | An interface in two areas | Juniper Junos: the drivers of both its families meet the case |
  | Area spelling | H3C Comware 7 and Juniper Junos print the dotted form |
  | Community keyed by its string | H3C Comware 7 removes one by its name alone, `undo snmp-agent community … community-name`; all eight router drivers pair by the string, though FortiOS numbers its entries |
  | Unsaved changes at a reset | Comware 7: "Current configuration will be lost after the reboot"; SR OS: "Changes are lost unless the configuration is saved"; OneOS6 asks "Do you want to save current configuration ? (Y/N)"; VRP and IOS XE, by their drivers |

## Out of scope

- The router ID and its writers, and the choice of an OSPF or BGP process: the proposal `routing-processes`.
- Syslog, reachability probes and their records: proposals of their own.
- A member that saves the running configuration, after 0.14.0. P15 states what happens without it.
- IPv6 redundancy groups (P14); a QoS write per port (P4); a route that drops and answers (P8).
- A line password as a login source (P9), and the authorization key of a TACACS+ scheme (P12).
- Reserved ranges that cross a pool bound, and an infinite lease: known limits of the DHCP record, unchanged.
- A port held with negotiation off and no speed or duplex: its read is unchanged (P5).

## Release and migration

All items ship in 0.14.0, before the unreleased members get users. No item deprecates anything. The one
deprecation row that names `gateway` is reworded (P6); it is itself unreleased.

**For tests written against 0.13.0** (changelog, *Changed* and *Added*):

| Item | What changes | Migration |
| --- | --- | --- |
| P1 | `DOT1X` now means 802.1X only. 0.13.0 did not say, and some drivers returned it for a port that also accepts MAC authentication; others returned `OPEN` for MAC authentication alone | expect `DOT1X_OR_MAC_AUTH` or `MAC_AUTH` on such a port |
| P1 | writing `DOT1X` or `OPEN` switches MAC authentication off | write `DOT1X_OR_MAC_AUTH` to keep it |
| P1, P3 | new enum values | give a `match` over the enum a branch for them |
| P2 | a trunk that carries no VLAN no longer reads as `[]` alone | test `allows_no_vlan` before `allowed_vlans` |
| P3 | a PAgP group reads `PAGP`, not `STATIC` | expect `PAGP` |
| P4 | `set_rules` refuses to replace another list on a port; `get_rules` is stated to be the managed list | read `get_port_rules(port)` for what applies |
| P7 | a switched-off reservation or option is listed instead of raising | filter on `enabled` |
| P8 | a discard route is listed instead of raising | filter on `discard` before using `gateway` |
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
| P4 | new member `SwitchQos.get_port_rules` | the stub below |
| P12 | `add_server` and `update_server` take `acct_secret` | accept it; refuse any value but `None` where one secret is held |
| P1, P2, P3, P7, P8 | new values | refuse on a write what the family cannot hold |

```python
def get_port_rules(self, port: str) -> list[QosRule]:
    raise NotSupportedError("SwitchQos.get_port_rules")
```

**For users of the unreleased `main`**, no period applies:

| Before | After |
| --- | --- |
| `PortLinkConfig(True, speed_mbps=1000)` | `PortLinkConfig(True, speeds_mbps=(1000,))` |
| `InterfaceDhcpConfig(..., gateway="192.0.2.1")` | `InterfaceDhcpConfig(..., gateways=["192.0.2.1"])` |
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
| "The switch holds one rule list and one port set." | `docs/proposals/2026-12-05-unambiguous-members.md` | six of seven drivers leave lists out; the sentence was the reason nobody saw it (P4) |
| Every rule is visible in exactly one place | driver rules, P4, item 5 | kept, with one stated exception for a read that has no write (P4) |
| An empty *interfaces* is a caller error | the record and the write on `main` | devices hold the state, so the read needs a value a write takes (P13) |
| One pool gateway | the record on `main` | six families document several (P6) |
| A read leaves no object out | driver rules, P4 | kept, with one stated exception: the key cannot name an IPv6 group (P14) |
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
6. **Overlap with operations.** No `testoperations` operation uses the changed members.
7. **One consumer, and why now.** Maintainer-originated. The evidence tables stand in for a second consumer. Each
   item makes an existing member unambiguous (question 12, *One meaning*). Seven items are free now and would need
   a deprecation period after 0.14.0; the rest end untrue reads.
   *Corpus impact:* P4 7 of 7 switch families; P10 8 of 8 routers, 7 of them for both scopes; P9 6 of 8 take at least
   one new source; P13 7 of 8; P8 13 drivers; P12 4 fill the field. Every other driver refuses the value or reads
   the default.
8. **Every write verifiable.** Each changed write has its paired read. A port's rules can be seen but not written
   per port, and `get_port_rules` is a read only. `reset` stays a lever.
   Failure outcomes of writes in several steps are unchanged; two texts lose a fixed order of steps, not the
   promise to name the step (P6, P15).
9. **Precise types.** Closed sets are enums. The source types are unions of a name and plain enums that never equal
   a name. No bare tuple with a meaning by position: `speeds_mbps` is a set of like values.
10. **Proportionality.** Two small enums, seven fields (two of them replacements), one member, two arguments. No
    runtime code in `testprotocols`.
11. **Method grain.** Accounting is written per scope, so one write no longer moves two settings (*Orthogonal*). On
    the family that shares the destination list, the driver states it.
12. **Unambiguous members.** *Values:* `[]`, `None` and `()` each get one meaning per field (P2, P5, P10, P13).
    *Identity:* P8 and P15. *Partial reads:* P4 shows what the managed list leaves out; P14 states its scope.
    *Ask or tag:* `scope` is required and has no default.

## Open points

Each has a recommendation, which the text above follows.

1. **`AaaProtocol` as a plain `Enum`** (P9). *Recommendation:* yes. A separate enum for "every server of" would name
   each protocol twice.
2. **`level` with `SESSIONS`** (P10). Required and `None`, or left out? *Recommendation:* required. One signature
   for both scopes, and no default a caller of `COMMANDS` could forget.
3. **Which side a new PAgP group takes** (P3). *Recommendation:* the driver states it, as for LACP today.
4. **Rules bound to a VLAN or a routed interface** (P4). They can act on a port's traffic. *Recommendation:* leave
   them out and say so. They are not the port's, and which apply depends on the packet.
5. **A pool that hands out no gateway** (P6). `network` with `gateways=[]` could state it. *Recommendation:* keep the
   error for 0.14.0, and the read raises as today. Allowing it later breaks nobody.
6. **Going back from a separate accounting secret to a shared one** (P12). `update_server` has no value for it.
   *Recommendation:* remove and add the server, or write the same secret twice. No marker value.
7. **A community string held twice** (P15). Report both, or raise? *Recommendation:* report both, the general rule
   for a repeated key.
8. **Answering at the null interface** (P8). *Recommendation:* read the null route as `discard` on every family that
   writes it so, and let the device checks decide what the drivers state.

## Settled with the maintainer (2026-12-25)

1. A family whose login order names protocols only reports the protocol, as the device stores it. A server name is
   refused there, with a message that names the protocol form (P9). Command authorization and accounting follow the
   same rule, each by the form the device stores for it (P9, P10).
