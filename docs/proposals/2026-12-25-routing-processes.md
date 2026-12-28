# Proposal: name the OSPF or BGP process a call is about

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `routing-processes` — maintainer-originated: a test says which OSPF or BGP process it reads or writes, and sees which ones the device holds, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

## Summary

A device can run several OSPF or BGP processes: one per routing instance (VRF), and for OSPF one per version
as well. The contract speaks of "the" process, and no argument says which one. Three things follow:

- The same device state gets different answers. With an OSPFv2 and an OSPFv3 process held, seven reference
  drivers read OSPFv2, three raise, and one reads the version it wrote last.
- A test cannot see that another process exists. A driver that leaves one out can say so in its own docstring
  only.
- Some neighbour reads mix the neighbours of several processes, while the configuration read beside them
  shows one process.

0.14.0 is about to give `None` the meaning "the device holds no process". With a selection, `None` means "no
process of this instance and version". Released first without the selection, its meaning would change twice.

This proposal adds two keyword-only arguments, `vrf` and `version`, to the members concerned, and one listing
to each capability. It also gives the device-wide router ID, which two members write today, a writer of its own.

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `Ospf`: a listing, and `vrf` and `version` on the configuration pair; a configuration read that names no `version` is deprecated | extend |
| P2 | `Bgp`: a listing, and `vrf` on the configuration pair and the configured router ID pair | extend |
| P3 | Neighbours, running router ID, learned routes and `reset_session` take the same selection | extend |
| P4 | `Bgp` on a family with one process for all instances: what a VRF section is, and two refusals | extend |
| P5 | The device-wide router ID: one writer, `set_device_router_id`; the protocol members report their own ID only | extend |

P1 and P2 stand alone. P3 needs the vocabulary of P1 and P2. P4 needs P2. P5 needs
the vocabulary of P2 and is otherwise independent.

**Order of work.** The accepted proposal `docs/proposals/2026-12-24-driver-rules.md` rewrites some paragraphs
of the same docstrings. This proposal is implemented after it. The sentences quoted below are those on `main`
today. P1 to P4 quote none that proposal withdraws. P5 replaces the sentences on a shared router ID, whose refusals
that proposal already drops; the end state is the text given here.

**Terms.** *Instance* is a routing instance or VRF. The *main table* is the one that `vrf=None` names. A
*section* is the part of a shared BGP process that serves one instance (P4). The *no-acknowledgement error* is
the one `docs/archetypes/README.md` names.

## Items

### P1 — capability protocol `Ospf`: list the processes, and select one

- **Item**: P1, capability protocol `Ospf` (`ospf.py`), the new model `OspfProcess` and the new enum
  `OspfAddressFamily`.
- **Need**: a test on a device with IPv4 and IPv6 routing reads and writes both OSPF processes; a test of a
  VRF reads the process of that VRF. What was checked, and why it fails:
  - `OspfConfig.version` says which version a record describes. A read has no way to ask for one, and
    `set_ospf_config(None)` carries no record at all.
  - `RouteEntry.vrf`, `StaticRoute.vrf`, `ProbeConfig.vrf` and `NetworkProbe.icmp_can_reach(vrf=)` name an
    instance, but none reaches OSPF.
  - No member of any capability lists the processes held.
- **Proposed design**:

  ```python
  class OspfAddressFamily(StrEnum):       # models/switch_routing.py
      IPV4_UNICAST = "ipv4_unicast"
      IPV6_UNICAST = "ipv6_unicast"
      IPV4_MULTICAST = "ipv4_multicast"
      IPV6_MULTICAST = "ipv6_multicast"
      UNSTATED = "unstated"


  @dataclass(frozen=True, kw_only=True)
  class OspfProcess:                      # models/switch_routing.py
      vrf: str | None
      version: OspfVersion
      address_family: OspfAddressFamily
      device_id: str | None


  class Ospf(Protocol):
      def list_ospf_processes(self) -> list[OspfProcess]: ...

      @overload
      @deprecated("<the sentence of the docstring>", category=None)
      def get_ospf_config(
          self, *, vrf: str | None = None, version: None = None
      ) -> OspfConfig | None: ...
      @overload
      def get_ospf_config(
          self, *, vrf: str | None = None, version: OspfVersion
      ) -> OspfConfig | None: ...

      @overload
      def set_ospf_config(
          self,
          config: OspfConfig,
          *,
          vrf: str | None = None,
          version: OspfVersion | None = None,
      ) -> None: ...
      @overload
      def set_ospf_config(
          self, config: None, *, vrf: str | None = None, version: OspfVersion
      ) -> None: ...
  ```

  A driver needs no overloads: one signature with `version: OspfVersion | None = None` satisfies both pairs.

  **Why instance and version.** They are what a test means, and every reviewed family can answer in them. The
  device's own process number is not used as an argument: several families have none, and a test would carry
  one vendor's number.

  *Added to the class docstring of `Ospf`:*

  > A device can hold several OSPF processes. This contract names one by ``(vrf, version)``: the routing
  > instance it serves and its OSPF version. The device's own process ID or name is a label
  > (``OspfProcess.device_id``), never an argument.
  >
  > *vrf* is in the vocabulary of ``RouteEntry.vrf``; ``None`` is the main table. The family's own name or
  > number for the main table is refused per value (``NotSupportedError``), the message pointing to ``None``.
  > The empty string is malformed (``ValueError``). An instance the device does not hold raises ``KeyError``,
  > from the driver's own read before any write; no member creates one. A family that runs no OSPF process
  > per instance refuses every non-``None`` *vrf* per value, and so does a driver that does not reach one
  > yet, which its docstring states.
  >
  > *version* is named by the caller. ``get_ospf_config`` alone still takes a call without it, for a
  > deprecation period. A version the family does not read is refused per value.
  >
  > ``OspfVersion.V2`` selects the OSPFv2 process, and ``OspfVersion.V3`` the OSPFv3
  > instance that carries IPv6 unicast. OSPFv3 can carry other address families, each in an instance of its
  > own (RFC 5838), or in a block of its own inside one process. ``list_ospf_processes`` lists each of them,
  > with its ``OspfProcess.address_family``. No other member reads, writes or removes one, and none of its own
  > settings or neighbours appears in the answer for ``V3``.
  >
  > Where the device holds two processes that answer to one ``(vrf, version)``, ``list_ospf_processes`` lists
  > both, and every read of that key raises the no-acknowledgement error naming both by ``device_id``. An
  > OSPFv3 instance for another address family does not answer to the key.

  *`list_ospf_processes`, whole docstring:*

  > Return every OSPF process the device holds, switched off or not, in no particular order.
  >
  > One entry per ``(vrf, version, address_family)`` and process: two processes of one key are two entries.
  > Where one device process serves several instances or address families, each is an entry, with the same
  > ``device_id``. An OSPFv3 entry whose ``address_family`` is not ``IPV6_UNICAST`` is held, and no other
  > member reaches it. On a family whose OSPFv3 has no address family setting, every OSPFv3 entry is
  > ``IPV6_UNICAST``. The listing does not raise because a process holds something ``OspfConfig`` cannot
  > state. An empty list means the device holds no OSPF process.

  *`OspfProcess`, docstring:*

  > One OSPF process the device holds, or the part of one that serves one instance and address family.
  >
  > The members of ``Ospf`` select by ``(vrf, version)``. ``vrf`` is the routing instance it serves, ``None``
  > the main table. ``address_family`` says whose routes it carries: always ``IPV4_UNICAST`` for OSPFv2. It is
  > reported and is no argument (``Ospf``, class docstring). ``device_id`` is the ID or name the
  > device gives the process, as the device writes it: a label for messages and reports. ``None`` means that
  > the family gives its processes none.

  *`OspfAddressFamily`, docstring:* "The address family an OSPF process carries: the four for which RFC 5838
  assigns OSPFv3 instance IDs. ``UNSTATED``: the device does not say which one, for example because it tells the family by
  an instance ID that RFC 5838 leaves unassigned."

  *`get_ospf_config`: the first sentence is replaced by*

  > Return the configuration of one OSPF process, selected by *vrf* and *version*; ``None`` where the device
  > holds no such process. Processes of other instances, of the other version and of another OSPFv3 address
  > family do not change the answer; ``list_ospf_processes`` shows them.
  >
  > Without *version* the read takes the OSPFv2 process of the instance where one is held, and otherwise the
  > OSPFv3 one, on every family; ``OspfConfig.version`` says which. Where the only process held is one the
  > driver or this contract cannot read, that call raises the no-acknowledgement error naming it, never
  > ``None``.
  >
  > Deprecated: the call without *version*; pass *version*. At removal *version* becomes required. Removal
  > not before the first release 6 months after the release that deprecates it.

  *`set_ospf_config`: the summary line and the sentence "``set_ospf_config(None)`` removes the process; on a
  device that holds none it sends nothing." are replaced by*

  > Write *config* to the OSPF process of *vrf* and ``config.version``; ``None`` removes a process.
  >
  > Only that process is written. A held process of the other version, or of another instance, stays as it is:
  > writing an OSPFv3 configuration leaves a held OSPFv2 process alone, and ``get_ospf_config(version=
  > OspfVersion.V3)`` reads the written one back. *version* may be left out when *config* is given; one that
  > differs from ``config.version`` is a ``ValueError``.
  >
  > ``set_ospf_config(None, version=...)`` removes the process of *vrf* and *version*, and every one where two
  > answer to that key. *version* is required with ``None``: left out, the call is a ``ValueError`` and nothing
  > is sent, whatever the device holds. Where no such process is held it sends nothing, also when the device
  > holds processes of other instances. Where one device process serves several instances or address families,
  > only the part selected is removed. A configuration for a key two held processes answer to raises the
  > no-acknowledgement error, naming both, and nothing is sent.
  >
  > An OSPFv3 instance or block for another address family than IPv6 unicast, or for an unstated one, is not
  > written, created or removed. A write or a removal that the family could only send by removing one is refused per value
  > (``NotSupportedError``), naming it, and nothing is sent. Where one OSPFv3 process serves several address
  > families, a setting it holds once for all of them (the router ID or the switch, where the family holds it
  > there) is shared: a write for ``V3`` that changes it changes it for the others too, and the driver's
  > docstring names those settings.
  >
  > A new process gets the family's usual process number where that is free, and otherwise the lowest free
  > one; the driver's docstring states it. A held process is found by its instance and version, not by its
  > number.

  *Same function:* "Written on a device with no process, it creates the process switched off." becomes "Written
  where the instance holds no process of that version, it creates the process switched off."

  *`OspfConfig`:* "a device with no OSPF process reads ``None`` from ``Ospf.get_ospf_config``, and
  ``Ospf.set_ospf_config(None)`` removes it." becomes "``Ospf.get_ospf_config`` reads ``None`` where the
  device holds no process of the instance and version selected, and ``Ospf.set_ospf_config(None, version=...)``
  removes one. The instance is an argument of both, not a field." *router_id* is that process's own configured ID.
  Every other docstring sentence that names ``set_ospf_config(None)`` as the removal names it with *version*.

  *`models/switch_routing.py`, module docstring:* "Scope is the **default VRF** — multi-VRF is deferred
  (GAPS.md)." becomes "``RoutedInterface`` does not name a VRF (GAPS.md); an OSPF process is selected by one
  (``ospf.Ospf``)."

  **Errors** (driver rules, P7):

  | The case | The error |
  | --- | --- |
  | `vrf=""`; `version` differs from `config.version`; `set_ospf_config(None)` without `version` | `ValueError` |
  | The family's own name for the main table; an instance or version this family or driver cannot reach; a write that would remove an OSPFv3 part for another address family | `NotSupportedError` |
  | An instance the device does not hold | `KeyError` |
  | Two processes of the key, on a read or on a write of a configuration; a held process the read cannot state | the no-acknowledgement error |

  **The deprecated form.** In 0.13.0 `Ospf` has two members, `set_ospf_config(config)` and `get_ospf_config()`. The
  period is for what they already accept:

  | Member | In 0.13.0 | During the period | Afterwards |
  | --- | --- | --- | --- |
  | `get_ospf_config` | released | without `version`: OSPFv2 first, on every family; deprecated. The result carries its version | `version` required |
  | `set_ospf_config(config)` | released | `config.version` names the process; `version` optional | unchanged |
  | `set_ospf_config(None)` | not released: `None` is new in 0.14.0 | `version` required from the start | unchanged |
  | `get_ospf_router_id`, `get_ospf_neighbors` (P3) | not released | `version` required from the start | unchanged |

  So the one call that picks between two held processes is a released one, and its result shows the pick. A removal
  never picks. The deprecated overload carries the marker with `category=None`, as `SiteToSiteVpn.get_vpn_config` does,
  so a type checker reports each call without `version`. Nothing in `testprotocols` warns. A driver warns
  (`DeprecationWarning`, attributed to the caller's line), as for `GatewayRedundancy.get_group` without `interface`.

  The row in `packages/testprotocols/DEPRECATIONS.md`:

  | Deprecated | Replacement | Kind | Deprecated in | Earliest removal |
  | --- | --- | --- | --- | --- |
  | `testprotocols.ospf:Ospf.get_ospf_config` without `version` | `version`, an `OspfVersion`; at removal `version` becomes required | parameter | next release | next release + 6 months |

  **Why `version` is also accepted with a configuration.** A test puts the found state back with one call:
  `set_ospf_config(found, version=OspfVersion.V3)` restores the record, or removes the process where `found` is `None`.
  Were `version` accepted with `None` only, each such restore would need two branches.

  **Alternatives.** (a) Select by the device's process ID: seven of the reviewed families have no such name,
  and a section of a shared BGP process has none either. (b) A `vrf` field in the record with a list
  read, as `StaticRoute` has: one process the record cannot state would
  then make the whole list raise and hide the others, and the
  neighbour reads would need the arguments anyway.
- **Mechanism**: `extend`
  No lower rung fits. A driver cannot tell which process the caller means, and a defaulted field on
  `OspfConfig` does not reach a read, `None` or the neighbours. No new capability is needed: `Ospf` owns the
  concern. The call without `version` runs out through the rung-5 `deprecate` procedure.
- **Placement**: promote. `testprotocols`; the L3 switch and managed router archetypes compose the capability.
- **Affected**: `Ospf`, `OspfConfig`, `OspfVersion` (used as an argument), the new `OspfProcess` and `OspfAddressFamily`; `devices/switch.py` and
  `devices/router.py` compose `Ospf` and do not change. Every `Ospf` driver. No `testoperations` operation
  uses these members. The tests that pin these signatures are `test_reversible_writes.py` and
  `test_managed_router_scope.py`.
- **Neutrality evidence**: 15 reference drivers implement `Ospf`; one of them (UniFi Pro Max) refuses the whole
  capability. Of the other 14, 12 document a process per instance.

  | Family | How the device names a process | Per instance | OSPFv2 and OSPFv3 |
  | --- | --- | --- | --- |
  | IOS XE, Catalyst 9300 | process ID, unique per process; several allowed | `router ospf <id> vrf <name>` | v3 is `router ospfv3 [id]`; the instance is an address family inside it, so one process can serve several |
  | VRP | process ID; several allowed | fixed when the process is created | separate, `ospfv3 [id] [vpn-instance]` |
  | Comware | process ID; several allowed | fixed when created; none means the public network | separate commands and IDs |
  | Junos, EX4400 | none; one per routing instance and version | `[edit routing-instances <name> protocols]` | `ospf` and `ospf3`, separate |
  | OneOS6 | the instance is the key | one per instance and version | separate lists, each keyed by the instance |
  | SR OS | instance number, up to 32 per version | per router: Base or a VPRN | separate; v3 instances 64 to 95 carry IPv4 |
  | RouterOS | instance name | a field of the instance | one table, told apart by `version` |
  | Arista 720XP | process ID | `router ospf <id> vrf <name>` | separate; one v3 process per instance |
  | CX 6300 | an instance tag under a VRF | the VRF is in the resource path | v3 in collections of its own |
  | FortiSwitch 400 | none | a nested `config vrf` table with the same commands | the reference driver refuses v3 |
  | FortiOS | none; one of each version | none in the reviewed configuration pages | separate objects |
  | Meraki MS355 | none; one object per network | not on this model | v3 settings sit inside the same object |

  Sources: the vendors' OSPF command references and configuration guides (Catalyst 9300 IOS XE 17.12; VRP;
  Comware 7; Junos *Routing Protocols Overview*; SR OS MD-CLI Command Reference; FortiOS 7.2; FortiSwitch
  7.6.7; Arista EOS), the OneOS6 device's YANG model, the RouterOS Manual, the AOS-CX REST reference (10.15)
  and the Meraki Dashboard API description.

  *How each reference driver takes the arguments.* `vrf`: 11 of the 15 can take it (IOS XE, Catalyst 9300, VRP,
  Comware, Junos, EX4400, OneOS6, SR OS, Arista 720XP, CX 6300, FortiSwitch 400). That is 6 of the 8 managed
  routers, with all three trigger families, and 5 of the 7 switches. RouterOS refuses it for now: no reviewed
  page shows a read of the instances held, so `KeyError` could not be raised truthfully. FortiOS and Meraki
  MS355 refuse it, having no process per instance. `version`: CX 6300, FortiSwitch 400 and Meraki MS355 keep
  refusing OSPFv3.

  *Both versions held, today.* OSPFv2 is read on VRP, Junos, OneOS6, SR OS, Arista 720XP, Catalyst 9300 and
  EX4400. Comware, IOS XE and RouterOS raise. FortiOS reads the version the driver object wrote last.

  *OSPFv3 for another address family* is documented on five operating systems. RFC 5838, section 2.1, gives each family
  a range of instance IDs: 0 to 31 IPv6 unicast, 64 to 95 IPv4 unicast, and one range for each multicast family.
  - SR OS: `ospf3` instances of their own; 0 to 31 is "IPv6-unicast address-family", 64 to 95 "IPv4-unicast
    address-family". The driver reads `ospf3 0`.
  - AOS-CX: separate collections, one "for IPv4 Unicast Address Family" and one for IPv6.
  - IOS XE (router and Catalyst 9300): a block inside `router ospfv3`; on the interface, `ospfv3 process-id
    { ipv4 | ipv6 } area area-ID`. The drivers read the `ipv6` form.
  - Arista EOS: `address-family ipv4` under `router ospfv3`; the output prints it as instance 64.
  - Junos: `[edit protocols ospf3 realm (ipv4-unicast | ipv4-multicast | ipv6-multicast)]`. The page is of the
    operating system; it was not confirmed for EX4400.

  For the other families the reviewed pages show none. Comware takes an instance ID of 0 to 255 on the interface, and its
  page ties no address family to it. SR OS accepts only 0 to 31 and 64 to 95, so no reviewed family is known to hold an
  unassigned ID that decides the family.

  *Not established (device checks):* the form that removes the main table's process on OneOS6; how many
  instance tags CX 6300 accepts under one VRF; what EX4400 answers when only a routing instance holds OSPF; whether
  IOS XE and Arista remove the IPv6 part of an OSPFv3 process alone while an IPv4 part is held.

### P2 — capability protocol `Bgp`: list the processes, and select one

- **Item**: P2, capability protocol `Bgp` (`bgp.py`), and the new model `BgpProcess`.
- **Need**: as P1. A test of a VRF cannot reach that VRF's neighbours, and `get_bgp_config()` does not say that
  other instances run BGP. `BgpConfig` and `BgpNeighbor` name no instance. The configured router ID pair is
  new in 0.14.0 and has the same gap.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class BgpProcess:                       # models/sdwan_appliance.py
      vrf: str | None
      device_id: str | None


  class Bgp(Protocol):
      def list_bgp_processes(self) -> list[BgpProcess]: ...
      def get_bgp_config(self, *, vrf: str | None = None) -> BgpConfig | None: ...
      def set_bgp_config(self, config: BgpConfig | None, *, vrf: str | None = None) -> None: ...
      def get_configured_bgp_router_id(self, *, vrf: str | None = None) -> str | None: ...
      def set_configured_bgp_router_id(
          self, router_id: str | None, *, vrf: str | None = None
      ) -> None: ...
  ```

  *Added to the class docstring of `Bgp`:*

  > A device can hold a BGP process for each routing instance. This contract names one by *vrf*, in the
  > vocabulary of ``RouteEntry.vrf``; ``None`` is the main table. The family's own name or number for the main
  > table is refused per value (``NotSupportedError``), the message pointing to ``None``. The empty string is
  > malformed (``ValueError``). An instance the device does not hold raises ``KeyError``, from the driver's
  > own read before any write; no member creates one. A family that runs no BGP process per instance refuses
  > every non-``None`` *vrf* per value, and so does a driver that does not reach one yet, which its docstring
  > states.
  >
  > Where the device holds two processes of one instance, ``list_bgp_processes`` lists both, and every read
  > of that instance raises the no-acknowledgement error naming both by ``device_id``.

  *`list_bgp_processes`, whole docstring:*

  > Return every BGP process the device holds, switched off or not, in no particular order.
  >
  > One entry per process: two processes of one instance are two entries. On a family with one process for
  > all instances, the main table's entry is the process itself, and each instance it holds a section for is
  > an entry of its own. The listing does not raise because a process holds something ``BgpConfig`` cannot
  > state. An empty list means the device holds no BGP process.

  *`BgpProcess`, docstring:*

  > One BGP process the device holds, or one instance's section of a shared one, identified by ``vrf``
  > (``None`` the main table).
  >
  > ``device_id`` is the ID or name the device tells its processes apart by, as the device writes it: a label
  > for messages and reports, the AS number where the device uses that. A section carries the shared process's.
  > ``None`` means that the family gives its processes none.

  *`get_bgp_config`:* "``None`` where the device holds no BGP process." becomes

  > ``None`` where the device holds no BGP process of *vrf*. Processes of other instances do not change the
  > answer; ``list_bgp_processes`` shows them.
  >
  > The record holds the neighbours and advertised networks of *vrf* alone, on every family. On a family with one
  > process for all instances, the main table's record therefore reports none that a section holds. Its
  > ``as_number`` and ``enabled`` are the process's (``set_bgp_config``, *One process for all instances*).

  *`set_bgp_config`: the summary line and the sentence "``set_bgp_config(None)`` removes the process; on a
  device that holds none it sends nothing." are replaced by*

  > Write *config* to the BGP process of *vrf* (idempotent); ``None`` removes that process.
  >
  > Only that process is written. ``set_bgp_config(None)`` removes the process of *vrf*, and every one where
  > two answer to it. Where none is held it sends nothing, also when the device holds processes of other
  > instances. A configuration for an instance two held processes answer to raises the no-acknowledgement
  > error, naming both, and nothing is sent.

  *Same function:* "Written on a device with no process, it creates the process switched off." becomes "Written
  where the instance holds no process, it creates the process switched off."

  *`BgpConfig`:* "a device with no BGP process reads ``None`` from ``Bgp.get_bgp_config``, and
  ``Bgp.set_bgp_config(None)`` removes it." becomes "``Bgp.get_bgp_config`` reads ``None`` where the device
  holds no process of the instance selected, and ``Bgp.set_bgp_config(None)`` removes one. The instance is an
  argument of both, not a field."

  *The configured router ID pair:* "a device with no BGP process reads ``None``" becomes "an instance with no
  BGP process reads ``None``", and "no BGP process is held" becomes "the instance holds no BGP process". Added
  to both:

  > *vrf* selects the process, as for ``get_bgp_config``. A family that holds no router ID for BGP in that
  > instance reads ``None`` and refuses a value per value.

  The configured pair is about BGP's own router ID. One configured for an instance outside any protocol is read and
  written by the device-wide pair with that *vrf* (P5).

  **Errors**: as P1, without the version rows.
- **Mechanism**: `extend`
  As P1. The instance cannot be a defaulted field: a read has no record to carry it.
- **Placement**: promote. `testprotocols`.
- **Affected**: `Bgp`, `BgpWhiteBox` (inherits), `BgpConfig`; `devices/switch.py`, `devices/router.py` and
  `devices/sdwan.py` compose `Bgp` and do not change. Every `Bgp` driver. No `testoperations` operation.
- **Neutrality evidence**: 18 reference drivers implement `Bgp`; 15 document an instance scope, in two shapes.

  | Shape | Families | How the instance appears |
  | --- | --- | --- |
  | A process per instance | Junos, EX4400 | one per routing instance |
  | | OneOS6 | the key is the AS number and the instance, at most one per instance |
  | | SR OS | one per router; a VPRN has its own `bgp` |
  | | RouterOS | a field of a named instance |
  | | CX 6300 | a collection under each VRF, keyed by AS number |
  | | Catalyst SD-WAN | a parcel associated with a service VPN |
  | | VeloCloud | one section per segment |
  | One process for all instances | IOS XE, Catalyst 9300 | `address-family ipv4 vrf <name>` |
  | | VRP | `ipv4-family vpn-instance <name>`; one AS per device |
  | | Comware | a VPN-instance view inside a BGP instance; several BGP instances allowed, a VPN instance in one only |
  | | Arista 720XP | `vrf <name>`; "The switch supports one BGP instance" |
  | | Meraki MX | a `vrf` on each neighbour, in the replies only |
  | | Prisma SD-WAN | a VRF context on each peer; router IDs per VRF |
  | No instance scope | FortiOS, FortiGate, FortiSwitch 400 | `config vrf` in FortiOS `router bgp` is a route-leaking table; none found on FortiSwitch |

  Sources: the vendors' BGP command references and API descriptions of the products named in P1, with the
  SR OS MD-CLI Command Reference, the Prisma SD-WAN API and the VeloCloud API Developer Guide. The Catalyst
  SD-WAN row rests on its API path and on the reference driver.

  *How each reference driver takes `vrf`.* 11 of the 18 can take it: IOS XE, Catalyst 9300, VRP, Comware, Junos,
  EX4400, OneOS6, SR OS, Arista 720XP, CX 6300 and Prisma SD-WAN. That is 6 of the 8 managed
  routers, with all three trigger families. Prisma SD-WAN lists its instances with "Get VRF segments" (`GET
  /sdwan/v2.0/api/vrfcontexts`), so `KeyError` can be raised truthfully. RouterOS refuses `vrf` for now, as in P1, and so
  does Meraki MX: its API description (Dashboard API 1.77.0) shows an instance on a VLAN, a route or a neighbour, and no
  list of those held. Its listing shows each instance that has a neighbour, so it names instances that the read
  refuses, and the driver's docstring says so. Catalyst SD-WAN and
  VeloCloud refuse it for now: the drivers are bound to one service VPN and to the Global Segment. FortiOS,
  FortiGate and FortiSwitch 400 refuse it by design.

  *Not established (device checks):* a page that says IOS XE runs one BGP process only; how many BGP routers
  CX 6300 accepts under one VRF; what EX4400 answers when only a routing instance holds BGP.

### P3 — capability protocols `Ospf`, `Bgp`, `BgpWhiteBox`: operational reads and reset take the selection

- **Item**: P3, capability protocols `Ospf` and `Bgp`, and WhiteBox extension `BgpWhiteBox`; the docstring of
  `RouteEntry`.
- **Need**: an operational read must be about the same process as the configuration read beside it. Today some
  are not:
  - A neighbour read can return the neighbours of every process, while the configuration read raises, or
    leaves the others out. `OspfNeighborStatus` and `BgpPeerStatus` carry no instance, so the caller cannot
    separate them.
  - One peer address can be configured in two instances. `reset_session(peer)` cannot say which.
  - `RouteEntry` promises "every table's entries" for any read that returns it.
    `Bgp.get_learned_routes` reads one table on most families.
- **Proposed design**:

  ```python
  class Ospf(Protocol):
      def get_ospf_router_id(
          self, *, vrf: str | None = None, version: OspfVersion
      ) -> str | None: ...
      def get_ospf_neighbors(
          self, *, vrf: str | None = None, version: OspfVersion
      ) -> list[OspfNeighborStatus]: ...


  class Bgp(Protocol):
      def get_bgp_router_id(self, *, vrf: str | None = None) -> str | None: ...
      def get_bgp_neighbors(self, *, vrf: str | None = None) -> list[BgpPeerStatus]: ...
      def get_learned_routes(self, *, vrf: str | None = None) -> list[RouteEntry]: ...


  class BgpWhiteBox(Bgp, Protocol):
      def reset_session(self, peer: str, *, vrf: str | None = None) -> None: ...
  ```

  The selection and its errors are those of P1 and P2. The two OSPF reads require `version`: neither is in 0.13.0, so no
  released call breaks. Their results carry no version, so a pick between two held processes could not be seen.

  A read never mixes two selections. A driver whose
  device command prints several processes keeps the rows of the one selected. Where it cannot attribute a row,
  it asks the device for that process alone, or refuses the member per value; it does not return the mix.

  *`get_ospf_router_id`:* "``None`` where no OSPF process runs." becomes "*vrf* and *version* select the
  process, as for ``get_ospf_config``; ``None`` where no such process runs."

  *`get_ospf_neighbors`:* the first sentence becomes

  > Return the state of every OSPF neighbour of one process (operational read).
  >
  > *vrf* and *version* select the process, as for ``get_ospf_config``; neighbours of other processes, and
  > of an OSPFv3 instance for another address family, are never in the list. An empty list means the device reports no neighbour for that selection.

  *`get_bgp_router_id`:* "``None`` where no BGP process runs." becomes "*vrf* selects the process, as for
  ``get_bgp_config``; ``None`` where no such process runs." Both running-ID reads report the ID in use, also where the
  process fell back to the device-wide one (P5).

  *`get_bgp_neighbors`:* the first two sentences become

  > Return the operational status of every configured neighbour of one process.
  >
  > *vrf* selects the process, as for ``get_bgp_config``. Every neighbour configured in it is listed, whatever
  > its own state or the process's; neighbours of other instances are never in the list. An empty list means
  > that no neighbour is configured in that instance.

  *`get_learned_routes`:* the first sentence becomes

  > Return the prefixes BGP learned in one instance (operational read; same convention).
  >
  > *vrf* selects the instance, as for ``get_bgp_config``; every entry's ``vrf`` is the one asked for.

  *`reset_session`:* "Raises KeyError if *peer* is not a configured neighbour." becomes

  > *vrf* selects the process, as for ``get_bgp_config``. Raises ``KeyError`` if *peer* is not a neighbour
  > configured in it. A session to the same address in another instance is not reset; where the family's
  > command would reset it too, the call is refused per value and nothing is sent.

  *`RouteEntry`:* "A driver whose device keeps several tables returns every table's entries, each tagged."
  becomes "``RoutingRead.get_routing_table`` returns every table's entries, each tagged, where the device keeps
  several; ``Bgp.get_learned_routes`` returns the entries of the instance the caller names."

  **The lever.** `reset_session` has no state to read back. `get_bgp_neighbors` with the same `vrf` shows the
  session, and `BgpPeerStatus.uptime_seconds` restarting confirms the reset where the family prints it. Where it
  prints none, the test polls that read and sees `state` leave `BgpSessionState.ESTABLISHED` and return. A session that
  is back before the next poll cannot be observed there. The docstring says so.
- **Mechanism**: `extend`
  A defaulted `vrf` field on the two status records would tag the rows and leave the running router ID and the
  reset without a selection. It would also need the version beside it for OSPF.
- **Placement**: promote. `testprotocols`.
- **Affected**: the six members, and the docstring of `RouteEntry`. `RoutingRead` and `Router` do not change.
  The `GAPS.md` entry of 2026-09-04 on budgeted BGP waits gets a note: such an operation passes `vrf` through
  and does not choose it.
- **Neutrality evidence**: reads that return more than the configuration read beside them, today:
  - Comware: without a process ID, `display ospf peer` displays the neighbours "for all OSPF processes"
    (Comware 7 OSPF command reference), and the driver sends none.
  - RouterOS: the OSPF neighbours of every instance.
  - FortiOS: the OSPF neighbours of every VRF block the output prints.
  - Catalyst SD-WAN: the BGP monitor rows carry a VPN number that the driver does not filter on.
  - Prisma SD-WAN: the peers of every VRF context, in the configuration read as well.
  - Meraki MX publishes no BGP state and keeps refusing these reads. Its configuration read reports the
    neighbours of every VRF as those of one process.

  All 8 managed routers implement `reset_session`.

  *Not established (device checks):* whether the plain neighbour command covers one process or all of them on
  VRP, IOS XE and Catalyst 9300, and for BGP on Junos and EX4400; what FortiOS prints for a neighbour on an
  interface outside VRF 0. Which sessions a reset without an instance word reaches was not checked per family.

### P4 — capability protocol `Bgp`: one process shared by all instances

- **Item**: P4, capability protocol `Bgp`: what a section is, and the two edges where section and process meet.
- **Need**: on seven of the 18 families, one BGP process holds a section, or the neighbours, of each instance.
  `vrf="X"` then names a part of an object, and two calls have no answer in P2. Removing the process also
  deletes sections the caller did not name. Writing a section where no process is held would also create the
  process of the main table.
- **Proposed design**: added to `set_bgp_config`:

  > **One process for all instances.** On a family that holds one BGP process for every instance, the main
  > table's process is the process itself, held whenever a section is, and *vrf* names
  > that instance's section of it.
  >
  > - The main table's record holds the main table's own neighbours and advertised networks, never a section's.
  >   Its ``as_number`` and ``enabled`` are the process's. A write of it leaves the neighbours and networks of
  >   every section as they are.
  > - ``set_bgp_config(None)`` for the main table is refused (``NotSupportedError``) while a section is held,
  >   naming the instances, and nothing is sent: the device would delete sections the caller did not name.
  >   ``set_bgp_config(None, vrf=…)`` for each is the way out. The same holds for a new ``as_number`` that
  >   the family can only write by removing the process.
  > - A configuration for a section is refused (``NotSupportedError``) while no process is held, naming
  >   ``set_bgp_config`` without *vrf*, and nothing is sent: it would also create the main table's process.
  > - ``set_bgp_config(None, vrf=…)`` removes the section alone.
  > - ``as_number`` in a section's record is the shared process's. A write with another number is refused per
  >   value, naming ``set_bgp_config`` without *vrf*.
  > - ``enabled`` in a section's record is the section's own switch. A family whose section has none reads
  >   ``True`` and refuses ``False`` per value. A stop of the whole process is read on the main table's record,
  >   not on the section's. ``enabled=False`` written there stops every section with it.
  > - Where the device holds the instance on each neighbour, the section is the neighbours of that instance: it
  >   is held while there is one, and ``None`` removes them. A configuration with no neighbour would read back
  >   ``None``, so it is refused per value. A field the section has no setting for reads empty, and a value for
  >   it is refused per value.
  > - Where such a family's write replaces the whole neighbour list and cannot name an instance, a write whose list
  >   would have to hold a neighbour of a section is refused per value, naming the instances. Nothing is sent: the
  >   driver could not keep those neighbours in theirs.
  >
  > On a family with a process of its own for each instance, none of this applies: each is written and removed
  > alone.

  The configured router ID needs no new rule. `set_configured_bgp_router_id` already refuses a value where the
  BGP process that would hold it is absent; with `vrf`, that is the section.

  **Why these refusals fit the accepted rules.** The driver rules say that what happens outside the named object
  is no ground to refuse. They keep a refusal where the driver's own command would destroy an object the caller
  did not name: a slot that holds one object (P1, item 5), and a zone pair whose removal takes a second
  reported object (P2, `remove_forwarding`). Removing a shared process is that case. A write that needs a
  process that does not exist is refused there too (P5, *Kept*). The AS number of a section is a narrower
  exception, listed under "Decisions reopened".
- **Mechanism**: `extend`
  The rules bind the caller as well as the driver, so they belong in the member's docstring.
- **Placement**: promote. `testprotocols`.
- **Affected**: `Bgp.set_bgp_config`. The drivers of the seven families below. No signature beyond P2.
- **Neutrality evidence**: the seven families are IOS XE, Catalyst 9300, VRP, Comware, Arista 720XP, Meraki MX
  and Prisma SD-WAN.
  - *Removal takes every section:* VRP, `undo bgp` "will delete all BGP configurations on a device". The IOS XE
    and Arista reference drivers already refuse the removal while an instance's address family is held.
  - *A section is removed alone:* Comware, "Use `undo ip vpn-instance` to remove a BGP-VPN instance and all its
    configurations".
  - *One AS number:* VRP, "each device can be specified with only one local AS number". On Meraki MX the number
    applies to the whole overlay, and the driver never writes it. The VRP driver changes the number by removing
    and rebuilding the process.
  - *The instance is on the neighbour:* Prisma SD-WAN, a VRF context ID on each peer, read and written. The bullet rests
    on this family.
  - *On the neighbour, and read only:* Meraki MX. The replies of the BGP read and the BGP update hold a `vrf` on each
    neighbour ("VRF ID for the eBGP neighbor. Use 0 for the default VRF."). The request body of the update has none
    (Dashboard API 1.77.0), and its `neighbors` "replaces the existing set of neighbors. When absent, this field is not
    updated." So the driver:
    - refuses every section write per value, as it refuses `vrf` (P2), and names the missing write form;
    - refuses a main-table write that changes the neighbours while another instance has one. A write that leaves them as
      they are sends no list, and is sent;
    - refuses `set_bgp_config(None)` while another instance has a neighbour, with no way out through the contract.

    Today it sends each held neighbour back as read, `vrf` included, which the request body does not document.
  - *Never removed:* Prisma SD-WAN has no removal form for its BGP configuration, so `None` without `vrf` stays
    refused there on the ground it has today.
  - Not affected: the 8 families with a process per instance, and FortiOS, FortiGate and FortiSwitch 400.

  *Not established (device checks):* whether Arista accepts an AS number per VRF; whether a section has a switch
  of its own on each of the five command-line families; whether the Meraki MX update keeps the instance of a neighbour
  its list holds.

### P5 — capability protocol `Bgp`: the device-wide router ID has one writer

- **Item**: P5, capability protocol `Bgp`: the new member `set_device_router_id`, and `vrf` on
  `get_device_router_id`; the text of `Ospf`, `OspfConfig` and `BgpConfig` that speaks of a shared router ID.
- **Need**: a router ID can be set for the device, outside any protocol, and protocols without one of their own
  use it. The contract reads that setting and has no plain way to write it:
  - Where a protocol can also hold its own ID, no member writes the device-wide one.
  - Where the device has only the shared one, `set_ospf_config` and `set_configured_bgp_router_id` both write
    it. Each changes what the other's read reports. `OspfConfig.router_id` then means "OSPF's own ID" on most
    families and "the device's ID" on these.
- **Proposed design**:

  ```python
  class Bgp(Protocol):
      def get_device_router_id(self, *, vrf: str | None = None) -> str | None: ...
      def set_device_router_id(
          self, router_id: str | None, *, vrf: str | None = None
      ) -> None: ...
  ```

  *`get_device_router_id`, whole docstring:*

  > Return the router ID configured for *vrf* outside any one protocol; ``None`` where none is configured.
  >
  > The ID as configured, never one the device chose. *vrf* is in the vocabulary the class docstring states;
  > ``None`` is the main table, whose setting is the device-wide one. It is refused per value where the family
  > holds one such setting for the whole device, or where no cited page shows one per instance.
  >
  > A protocol that holds no router ID of its own can fall back to this one. Its own members then read none
  > (``get_configured_bgp_router_id`` ``None``, ``OspfConfig.router_id`` ``""`` until its announced retype to
  > ``None``), so this member is where the
  > fallback is read. Which ID a process runs with is read by ``get_bgp_router_id`` and
  > ``Ospf.get_ospf_router_id``.
  >
  > The member is implemented on every family whose cited pages show the setting, and refused
  > (``NotSupportedError``) where they show none, until a page shows one.

  *`set_device_router_id`, whole docstring:*

  > Write the router ID configured for *vrf* outside any one protocol; ``None`` removes the configured one.
  >
  > The only member of this contract that writes this setting. After ``None`` none is configured, and what the
  > device then chooses is its own. Where none is configured, ``None`` sends nothing. The write needs no BGP or
  > OSPF process. *vrf* is as for ``get_device_router_id``. An address that is not an IPv4 dotted quad is
  > malformed (``ValueError``).
  >
  > Protocols without a router ID of their own may use the new one. When a running process takes it over is the
  > device's; the driver's docstring states what its pages say, and the driver resets nothing. A family that
  > refuses ``get_device_router_id`` refuses this member too; so does one whose cited pages do not show how the
  > setting is written, which its docstring states.
  >
  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then the
  > as-found router ID where the family commits atomically, otherwise the steps applied before the rejection.

  *`ospf.py`, `set_ospf_config`.* Two passages change:
  - "Where the family holds the router ID outside the process (the shared router ID, see ``router_id`` below),
    ``set_ospf_config(None)`` does not remove it, and the shared ID stays for the other protocol." becomes "A
    router ID configured outside the process (``Bgp.get_device_router_id``) stays."
  - Removed: "On a family whose BGP and OSPF read one device setting, a write that would change what
    ``Bgp.get_configured_bgp_router_id`` reports is refused per value while the other protocol's process is held,
    naming ``set_configured_bgp_router_id``. With the other process absent, the write is sent, and the driver's
    docstring states that the setting is shared." In its place: "On a family whose OSPF holds no router ID of its
    own, any other value is refused per value, naming ``Bgp.set_device_router_id``."

  *`OspfConfig`.* "On a family that holds the router ID in neither protocol's context, the field reports the
  device-wide setting, the only one there is." becomes "On a family whose OSPF holds no router ID of its own, the
  field reads none configured (``""`` until the announced retype) and any other value is refused per value, naming ``Bgp.set_device_router_id``." The sentence
  before it stays: the field reports the instance's own setting only, and the device-wide one is read through
  ``get_device_router_id``.

  *`BgpConfig`.* After "it is read and written by ``Bgp.get_configured_bgp_router_id`` and
  ``Bgp.set_configured_bgp_router_id``." is added: "The router ID configured outside any protocol is read and
  written by ``Bgp.get_device_router_id`` and ``Bgp.set_device_router_id``."

  *`bgp.py`, `set_bgp_config`.* "where the family holds the router ID outside the process (the shared router ID,
  see ``set_configured_bgp_router_id``), neither ``set_bgp_config(None)`` nor ``set_ospf_config(None)`` removes it,
  and the shared ID stays for the other protocol." becomes "a router ID configured outside the process
  (``get_device_router_id``) stays."

  *`bgp.py`, `get_configured_bgp_router_id`.* "On a family whose BGP and OSPF read one device setting,
  ``OspfConfig.router_id`` and ``get_configured_bgp_router_id()`` both report it, and the read reports the held ID
  with or without a BGP process." becomes "On a family whose BGP holds no router ID of its own, the read is
  ``None``."

  *`bgp.py`, `set_configured_bgp_router_id`.* Two passages are removed:
  - "On a family that holds the router ID outside the process, the write is sent with no BGP process held, and
    ``None`` removes it there too."
  - The paragraph that starts "On a family whose BGP and OSPF read one device setting" and ends "neither holds one
    of its own." In its place: "On a family whose BGP holds no router ID of its own, a value is refused per value,
    naming ``set_device_router_id``, and ``None`` sends nothing."

  **An archetype this leaves without a route.** `L3Switch` composes `Ospf` and not `Bgp`; `Bgp` is on
  `L3SwitchRouted`. One reviewed switch family holds the router ID outside both protocols only. A test typed to
  `L3Switch` can set the ID that OSPF runs with there through `OspfConfig.router_id` today. After this item it
  cannot: it needs a device typed to `L3SwitchRouted`, which the reference driver of that family is. The running ID stays
  readable through `Ospf.get_ospf_router_id`, where the family prints it. Nothing moves in this proposal. The
  `feat:` PR adds a `GAPS.md` pointer, and restates the home trigger of 2026-12-13 for an archetype ("Records the
  `feat:` PR updates").

  **How a fallback is read.** The order is the family's and stands in the driver's docstring. A test asks the
  protocol's own member first, then the device-wide one, and reads the ID in use from the running-ID member:

  | Own ID | Device-wide ID | What it says |
  | --- | --- | --- |
  | a value | any | the protocol has its own ID |
  | none | a value | the protocol can fall back to the device-wide one |
  | none | `None` | nothing is configured; the device chooses |

  A section of a shared BGP process (P4) without an ID of its own reads `None`, also where it inherits the
  process's.

  **Errors** (driver rules, P7): a malformed address or `vrf=""`, `ValueError`; an instance the device does not
  hold, `KeyError`; an instance the family has no such setting for, or a protocol ID on a family without one,
  `NotSupportedError`; a family without the setting, `NotSupportedError` for both members, nothing sent; a held
  value the read cannot state, the no-acknowledgement error.
- **Mechanism**: `extend`
  No lower rung fits. The setting belongs to neither protocol's record, so a defaulted field would again give it
  two writers.
- **Placement**: promote. `testprotocols`. It stays on `Bgp`, beside its read.
- **Affected**: `Bgp`, `BgpConfig`, `Ospf.set_ospf_config`, `OspfConfig.router_id`. Every `Bgp` driver has one more
  member. The two drivers with a shared ID only stop reporting it in the protocol members. No `testoperations`
  operation. `test_reversible_writes.py` pins the signature of the read and parts of the text.
- **Neutrality evidence**: 6 of the 18 `Bgp` drivers are of a family with such a setting: 5 managed routers and 1
  switch.

  | Family | The setting | Do the protocols have an ID of their own | One per instance |
  | --- | --- | --- | --- |
  | Junos | `routing-options router-id` | no; both read this one | yes: `router-id` is listed under `[edit routing-instances <name> routing-options]` |
  | EX4400 | the same | no | on the same Junos OS page; not confirmed for this model |
  | SR OS | `configure router "Base" router-id`; the ID "is used by both OSPF and BGP routing protocols" | yes, both | yes: `configure service vprn <name> router-id` |
  | VRP | `router id` in the system view; "If no router ID is specified when these protocols are started on a device, the router ID in RM is used by default" | yes, both | not established; the command has no instance word, and each VPN instance selects an ID from its own interfaces |
  | Comware | `router id` in the system view, "used by routing protocols that have no router ID configured" | yes, both | not established; the command has no instance word |
  | RouterOS | the `main` entry of `/routing/id`, argument `id`: "Router ID to set explicitly" | yes, both; either can name an entry instead | not established; the device adds a dynamic entry for each VRF, and no page shows one with a configured `id` |

  Sources: Junos OS, *[edit routing-instances] hierarchy*, and the `router-id` statement; SR OS 24.10.R1, *MD-CLI
  Command Reference Guide* and *Router Configuration Guide*; the VRP command reference, "router id"; the Comware 7
  OSPF and BGP command references, "router id"; the RouterOS Manual 7.26, `routing/id`.

  *How each reference driver takes it.* `vrf` is taken on Junos, SR OS and, with a device check, EX4400. VRP,
  Comware and RouterOS refuse it per value. The write: Junos, EX4400, SR OS, VRP and Comware. RouterOS refuses the
  write for now: the documented print shows `main` as a dynamic entry, and no page shows `id` set on it. The other
  12 refuse both members, since no reviewed page shows such a setting: IOS XE, OneOS6, FortiOS, Catalyst 9300,
  Arista 720XP, CX 6300, FortiSwitch 400, Meraki MX, FortiGate, Prisma SD-WAN, Catalyst SD-WAN and VeloCloud.

  *Fallback of a section.* On VRP a VPN instance of BGP without an ID uses the BGP router ID. On Comware it uses
  the BGP instance's, and then the global one.

  *When a new ID takes effect.* VRP: "manually run the reset command for each routing protocol to make the new
  router ID take effect". Comware: a BGP instance that uses the global ID does not take a changed one, even after
  its sessions are reset.

  *Not established (device checks):* whether RouterOS accepts `id` on the `main` entry, and whether its protocols
  then use it (its OSPF page says that `main` stands for the entry's *dynamic* ID); the per-instance setting on
  EX4400; what a VPRN on SR OS falls back to when it holds no ID; how the setting is printed in the configuration
  of Comware.

## Out of scope

- **A process chosen by its device number.** Two processes of one instance and version are listed, and cannot be
  read one by one. A selector can be added later without breaking a caller.
- **Another home for the device-wide router ID.** The pair sits on `Bgp`. The gap this leaves on `L3Switch` is stated
  in P5 and recorded in `GAPS.md`, with the trigger that reviews the home.
- **A router ID chosen by a rule.** Some families can pick one automatically or by a named entry. No member writes that.
- **The VRF of an interface.** `RoutedInterface` does not say which instance an interface is in, so a test
  knows this from its own design. The `GAPS.md` entry stays open for it.
- **`RoutingRead`, `StaticRoutes`, `GatewayRedundancy`.** The first two already tag or take the instance. A
  redundancy group's key names an interface.
- **Creating an instance.** No member does.
- **The address family as a third part of the key.** `OspfVersion.V3` selects IPv6 unicast (P1). An OSPFv3 instance for
  another family is listed, and no member reads or writes it. No known test needs one. An argument can be added
  later without breaking a caller.
- **Logical systems and virtual domains.** They are another device context, not a routing instance.
- **OSPFv3 where a driver refuses it today.** It stays refused.

## Release and migration

**When.** All in 0.14.0, after the driver rules. 0.14.0 already gives `None` its meaning and adds mandatory
members to both protocols, so driver authors adapt once.

**Tests written for 0.13.0: signatures.** Nothing breaks. Every argument added to a released member is keyword-only and
has a default. `version` has none where the call is new in 0.14.0: the running router ID, the neighbours, and the
removal by `None`.

**Deprecated.** `get_ospf_config()` without `version`. It works for the whole period, and a type checker reports it. The
*Deprecated* changelog entry carries the migration:

```python
# during the period: OSPFv2 where held, otherwise OSPFv3
found = device.ospf.get_ospf_config()

# the replacement, valid from 0.14.0
found = device.ospf.get_ospf_config(version=OspfVersion.V2)
```

**Tests written for 0.13.0: results that change**, at once and without a period. The old and the new behaviour
cannot both stand behind one call, or the old result was silently wrong ("Change at once", driver rules P1).

| What changes | Migration |
| --- | --- |
| Writing an OSPFv3 configuration leaves a held OSPFv2 process alone. 0.13.0 said "Replace the OSPF configuration." | A test that relied on the replacement removes the other version itself: `set_ospf_config(None, version=OspfVersion.V2)` |
| With both versions held, the deprecated read without `version` returns OSPFv2 on every family; some drivers raised | A test that wants OSPFv3 asks: `get_ospf_config(version=OspfVersion.V3)` |
| On a family whose OSPF has no router ID of its own, `OspfConfig.router_id` reads none configured (`""` until the announced retype) and a value is refused. A driver could only report and write the device's ID there | Read and write it with `get_device_router_id()` and `set_device_router_id()` |
| Neighbours, learned routes and BGP configuration no longer include another instance's | Ask for that instance: `get_bgp_neighbors(vrf="blue")` |

**Consumer check.** The known consumer repositories were searched for every member of P1 to P5. Three call them.
- One consumer and one set of examples depend on released versions older than 0.13.0. They call the BGP configuration,
  neighbour and learned-route members, and the OSPF configuration pair. No test of theirs writes OSPFv3 and expects
  OSPFv2 to go, holds both versions, or names an instance. Their one OSPF driver reads `router_id` as `""` already. No row
  of the table changes a result they rely on.
- One consumer develops against `main`. Its tests call every existing member of this proposal, none with a selection.
  Its two OSPF drivers raise where both versions are held, or where only another instance holds a process. Those drivers
  and their tests change with the release. It has no driver of a family whose protocols share one router ID, and its
  drivers refuse `get_device_router_id`.
- Every call of `get_ospf_config` found lacks `version`: it keeps working and is reported. The removals by `None` are in
  the driver tests of the consumer on `main`, which add `version` with the release.

```python
# 0.13.0
device.ospf.set_ospf_config(v3_config)
found = device.ospf.get_ospf_config()

# 0.14.0
device.ospf.set_ospf_config(v3_config)                              # a held OSPFv2 process stays
found = device.ospf.get_ospf_config(version=OspfVersion.V3)
others = device.ospf.list_ospf_processes()                          # what else the device holds
```

The router ID, on a family whose protocols share the device's:

```python
# 0.13.0
device.ospf.set_ospf_config(OspfConfig(enabled=True, router_id="192.0.2.1", areas=["0.0.0.0"]))
assert device.ospf.get_ospf_config().router_id == "192.0.2.1"

# 0.14.0
device.bgp.set_device_router_id("192.0.2.1")
device.ospf.set_ospf_config(OspfConfig(enabled=True, router_id="", areas=["0.0.0.0"]))
assert device.bgp.get_device_router_id() == "192.0.2.1"
found = device.ospf.get_ospf_config(version=OspfVersion.V2)
assert found.router_id == ""                                         # OSPF holds none of its own
```

0.13.0 gave `OspfConfig.router_id` no stated meaning. One field cannot report the device's ID and OSPF's own under one
meaning, so there is no period. On every other family this item does not change the field. The BGP members are new in 0.14.0
and are edited in place.

**Driver authors** (*Breaking for driver authors*). Three new mandatory members, and wider signatures on thirteen
existing ones, counting `reset_session`. A run-time `isinstance` check looks at member names
only: a driver without the new members fails it, and a driver without the arguments passes it until a test names
one. A type checker reports both.

```python
def list_ospf_processes(self) -> list[OspfProcess]:
    raise NotSupportedError("OSPF process list")

def list_bgp_processes(self) -> list[BgpProcess]:
    raise NotSupportedError("BGP process list")

def set_device_router_id(self, router_id: str | None, *, vrf: str | None = None) -> None:
    raise NotSupportedError("device router ID")

def get_ospf_config(
    self, *, vrf: str | None = None, version: OspfVersion | None = None
) -> OspfConfig | None:
    if vrf is not None:
        raise NotSupportedError(f"OSPF process of vrf {vrf!r}")
    ...

def get_bgp_config(self, *, vrf: str | None = None) -> BgpConfig | None:
    if vrf is not None:
        raise NotSupportedError(f"BGP process of vrf {vrf!r}")
    ...
```

**Reference drivers.** Before the `feat:` PR merges, every reference driver has the signatures, the listing, the
version and address family rules of P1, reads that keep to one selection (P3), and the router ID members of P5; or the
refusal per value or per member that the item states. Its docstring states each refusal, and the pull request lists
them. A driver may refuse a non-`None` `vrf` per value for now on the same terms. Each driver keeps the plugin driver
shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a
published positive acknowledgement, and reads no state back after a write. The lookup of the instance, which raises
`KeyError`, comes before the write and is never a read-back. Lifting such a refusal later breaks nobody. The estimate is that all 20 drivers that implement `Ospf` or `Bgp` are touched. Most
work falls to the families on which one OSPFv3 process and one BGP process each serve several instances.

**Records the `feat:` PR updates.**
- `GAPS.md` 2026-06-14 (`Vrf`): closed for `Ospf` and `Bgp`, and for `RoutingRead`, whose entries are tagged; it stays
  open for `RoutedInterfaces`.
- `GAPS.md` 2026-12-13: the device-wide read gains its write. The home trigger becomes: "an archetype that composes
  `Ospf` without `Bgp`, with a reviewed family whose OSPF falls back to the device-wide setting and a test that needs to
  write it there, brings the home of the pair back for review".
- `GAPS.md`, a new pointer: the archetype `L3Switch`; the one switch family whose protocols hold no router ID of their
  own; the missing state, "OSPF runs with router ID X"; the source, this proposal, P5.
- `GAPS.md`, the entry the driver rules add on settings two functions reach: the router ID is closed.
- `SPLITS.md`, two entries: the instance selection on `Ospf` and `Bgp`, which the 2026-06-14 design notes call
  "`SPLITS.md`-worthy"; and the write of the device-wide router ID, moved from `Ospf.set_ospf_config` and
  `Bgp.set_configured_bgp_router_id` to `Bgp.set_device_router_id`.
- `DEPRECATIONS.md`: the row of P1.
- The BGP, L3 switch and managed router design documents, where they state the default-VRF scope and where they describe
  the shared router ID and the read without a write (M105).

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| Multi-VRF waits for a VRF-capable driver and a test that asserts segmentation | `GAPS.md`, 2026-06-14; `docs/architecture/l3-switch-protocol-design.md`, "Scope — default VRF only"; `docs/architecture/managed-router-protocol-design.md`, "The per-VRF read and the pre-designed VRF shape" and M42; left standing by `docs/proposals/2026-12-02-harmonisation.md` | P1, P2 | The first half of the trigger is met. The test has not come. The ground is new: 0.14.0 fixes what `None` means, and drivers answer one state differently |
| The pre-designed shape: a `vrf` field on the `Ospf` model, and a selector on the reads | `GAPS.md`, 2026-06-14, *Design notes* | P1 | `None` and the operational reads carry no record, so a field cannot select for them. One argument serves all |
| `None` means that the device holds no OSPF or BGP process | `docs/proposals/2026-12-11-reversible-writes.md`, P7 (unreleased) | P1, P2 | With several processes the sentence is false for a device that runs one elsewhere. The listing answers the wider question |
| An OSPFv2 and an OSPFv3 process are an example of a change of kind: the write removes the old one | `docs/proposals/2026-12-24-driver-rules.md`, P1, item 4 | P1 | They are two processes, and a dual-stack device runs both. The rule stays; the example goes, and the DHCP pool and relay remain |
| What happens outside the named object is no ground to refuse, and a shared setting is written | the same, P1, items 3 and 5 | P4 | Two named exceptions. Removing a shared process destroys sections. The AS number of a section belongs to the process, which has its own write; a section's write would renumber every instance |
| Two functions write one router ID, and both reads report it, for the time being | `docs/proposals/2026-12-24-driver-rules.md`, P5 | P5 | That item asks the contract review before 0.14.0 to decide each such pair. One writer ends this one, while the BGP members are still unreleased |
| On a family with one router ID for both protocols, `OspfConfig.router_id` and the configured BGP router ID report it | `docs/proposals/2026-12-11-reversible-writes.md`, P7 | P5 | The field then meant the protocol's ID on one family and the device's on another. The device's has members of its own |
| The device-wide router ID gets no write | the same, P7; managed-router design, M105 | P5 | The reason was that no write of the contract depends on it. A test of the fallback does, and the shared families need the writer |
| `RouteEntry`: a driver returns every table's entries | `RouteEntry` docstring; design M21 | P3 | It holds for the routing table. The BGP read is about one process, like the neighbours beside it |

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor and tool neutrality.** Instance and version are read off every reviewed family. A family without a
   process per instance refuses the value; the members keep their released use there.
3. **Placement ladder.** Rung 5. No field reaches a read or a removal, and no new capability is added.
4. **Correct home.** `testprotocols`. Nothing here combines calls.
5. **Overlap with capability protocols.** P5 ends one, the router ID in `Ospf` and `Bgp`. `RoutingRead` keeps every
   table; `StaticRoutes` keeps its key.
6. **Overlap with operations.** None uses these members.
7. **One consumer, and why now.** Maintainer-originated. In place of a second consumer stands the evidence across
   the reviewed lists: 12 of 14 families document an OSPF process per instance, and 15 of 18 a BGP scope. The
   arguments make existing members unambiguous and add no concern (question 12, *One meaning*). Before 0.14.0,
   because `None` gets its meaning there.
   P5 adds a write beside a read the contract has. 5 of 8 managed routers, with one of three trigger families, show
   the setting. That is below the core threshold, so the write is a documented per-method unsupported case, as the
   read is.
   *Corpus impact:* 14 of 15 `Ospf` drivers and all 18 `Bgp` drivers are expected to implement the listing; 11
   of each can take `vrf`. 6 of 18 can read the device-wide router ID, and 5 can write it.
8. **Every write verifiable.** Each write is read back with the same `vrf` and `version`; `set_device_router_id` by
   `get_device_router_id`. The listing shows a
   removal. `reset_session` is a lever, confirmed by the neighbour read (P3). The outcome of a rejected step is
   unchanged and is about the selected process.
9. **Precise types.** `OspfVersion` is the released enum. `OspfAddressFamily` is a closed set, fixed by RFC 5838, with the
   cannot-tell member of a tag (`docs/architecture/precise-types-design.md`, "The cannot-tell member"). `vrf` and `device_id` are open names. "None" is never an
   empty string.
10. **Proportionality.** Two small records and one enum, two listings, one writer, and one or two arguments per member. No
    runtime code in `testprotocols`.
11. **Method grain.** Each write now touches one process, where an OSPFv3 write could mean two. P4 keeps the
    shared process and its sections apart. P5 leaves one writer for the router ID (*Orthogonal*).
12. **Unambiguous members.** *Identity:* the key is the instance, and for OSPF the version. It is not unique on
    every family, so two held processes of one key are both listed, and nothing is picked. *Ask or tag:* the caller
    names the version. The one released call that does not is deprecated, and its result shows the version read.
    *Partial reads:* the
    listing shows what a read leaves out. *Values:* `None` means no such process.
    *One meaning:* a protocol's router ID is its own on every family (P5).

## Open points

Accepted as recommended by the maintainer on 2026-12-26. Each has a recommendation, which the text above
follows.

1. **Neighbours when two processes share one key.** The configuration read raises. The neighbour reads could
   return both processes' neighbours. *Recommendation:* raise as well, so that one selection has one answer.
2. **The AS number of a section.** Refuse another number, or write the shared one, as the driver rules do for a
   shared setting? *Recommendation:* refuse. It would renumber every instance through a call that names one.
3. **A new AS number for the main table while sections are held**, on a family that must rebuild the process.
   *Recommendation:* refuse, naming the instances, on the ground of the removal.
4. **Families that hold the instance on the neighbour** (P4). Is a section without a
   neighbour a section? *Recommendation:* no, as P4 states. A device check confirms what is held after the last
   neighbour of an instance is removed. On the family whose update has no instance on a neighbour (P4, evidence), a second
   one asks whether the update keeps it. If it does, the refusals of whole-list writes there are lifted.
5. **`device_id` for BGP where the device tells processes apart by AS number.** *Recommendation:* the number as
   text. Otherwise the error for two processes of one VRF could not name them.
6. **Listing an OSPFv3 process on a family whose driver refuses OSPFv3.** Three drivers do (P1,
   evidence). *Recommendation:* list it where a page shows how it is held, which is so on two. On the third it
   is not established; until then the driver's docstring states what the listing leaves out.
7. **Drivers bound to one instance that is not the main table.** Two appliance drivers are (P2,
   evidence). *Recommendation:* the bound one stays `vrf=None`, stated in the docstring, and the
   listing names the others where the plane shows them. Whether it does was not checked.
8. **How much `vrf` support the release needs.** *Recommendation:* the meanings and the listing on every
   reference driver, and `vrf` on as many as time allows. A refusal is visible the first time a test runs, and
   lifting it breaks nobody.
9. **A protocol router ID that equals the shared one**, written on a family whose protocols have none of their own.
    A record saved earlier can hold it. *Recommendation:* refuse it like any other value. Accepting it would keep the
    old meaning alive in one case.
10. **The device-wide write on the family where the setting is an entry the device itself created** (P5, evidence).
    *Recommendation:* refuse the write until a page or a device check shows it, and keep the read.
11. **`vrf` on the switch that shares its operating system with a router family** (P5, evidence). *Recommendation:*
    accept the page of the same operating system, with a device check.

## Settled with the maintainer (2026-12-25)

1. Writing an OSPFv3 configuration leaves a held OSPFv2 process alone.
2. With processes only in other instances, a read without `vrf` returns `None`, and writing `None` sends nothing.
3. With both versions held and none named, OSPFv2 is read, on every family. *Round 2:* this holds for the released read
   `get_ospf_config`, as a deprecated form. After the period `version` is required there. The calls new in 0.14.0
   (the removal, the running router ID and the neighbours) require it from the start.
4. On a family with one BGP process for all instances, removing the main table's process is refused while sections
   are held, and a section is refused while no process is held.
5. Two processes of one instance and version are both listed, and the configuration read raises naming both.
6. The device-wide router ID has one writer, `set_device_router_id`.
7. Where the device holds only that ID, the protocol members read none of their own and refuse a value, naming the new
   member.
8. Both members of the device-wide pair take `vrf`.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1, P3) | Applied, with one correction. Only `get_ospf_config` is a released member. `get_ospf_router_id`, `get_ospf_neighbors` and the `None` of `set_ospf_config` are not in 0.13.0 (`ospf.py` at that tag has two members, and `config` there is `OspfConfig`). So they need no period: `version` is required on them from the start. The released read keeps OSPFv2 first, is deprecated, and requires `version` afterwards; its result carries the version, so the pick shows. The row on question 12 is removed from "Decisions reopened". The maintainer confirmed both. | P1, *The deprecated form*; P3; Release and migration; "Settled with the maintainer", point 3 |
| C2 (P1, P3) | `V3` selects the IPv6 unicast instance only. An instance or block for another address family is listed with its family, does not answer to the key, is never merged, and is refused where a write would remove it. The evidence is wider than the condition says: five operating systems document it, not three. | P1 (class docstring, listing, `OspfAddressFamily`, evidence); P3; Out of scope |
| C3 (P2, P4) | Applied: the main table's record holds its own neighbours and networks, and the process's `as_number` and `enabled`. | P2, `get_bgp_config`; P4, first bullet |
| C4 (P5) | The gap is stated, a `GAPS.md` pointer is added, and the trigger is restated for an archetype. Nothing moves. | P5, *An archetype this leaves without a route*; Records the `feat:` PR updates |
| C5 (P1, P3, P5) | The check was done and its result is stated. | Release and migration, *Consumer check* |
| C6 (P1, P2, P5) | Both `SPLITS.md` entries are listed. | Records the `feat:` PR updates |
| C7 (all) | Applied. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken: the session leaving `ESTABLISHED`, and what cannot be observed. | P3, *The lever* |
| N2 | Taken. | P4, the `enabled` bullet |
| N3 | Not taken. With `version` accepted beside a configuration, one call puts the found state back, whether it was a record or `None`. | P1, *Why `version` is also accepted with a configuration* |

## Status refresh after round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (all) | Carried whole. It binds the `feat:` PR. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken. | Release and migration, the router ID example |
| N2 | Both taken. | P1, class docstring and *Affected* |
| N3 | Replaced in round 3 by a tag. The listing raised, naming the process. Leaving the entry out would hide it. No reviewed family is known to reach the case. | P1, `list_ospf_processes`, *Errors* and evidence |
| N4 | Taken, for a setting the process holds once for all its address families. | P1, `set_ospf_config` |

## Round 3 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (all) | Carried; it binds the `feat:` PR. | Release and migration, *Reference drivers* |
| C2 (P2, P4) | Applied, and confirmed in the published API description. One case needs no refusal: a write that leaves the neighbours as they are omits the list. The count goes further than the condition: the family refuses `vrf` on the read as well (N3). | P2 and P4, evidence; P4, last bullet; Open point 4; question 7 |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken, as `UNSTATED` and not `UNKNOWN`: the field is a tag, and "The cannot-tell member" gives `UNKNOWN` to a state or status. "Ambiguous object" asks for the tag where nothing in the key is unknown, and the address family is no part of the key. | P1, `OspfAddressFamily`, `list_ospf_processes` |
| N2 | Taken. | P5; Release and migration |
| N3 | Checked. Prisma SD-WAN has the read, and it is named. No page of the Meraki MX description lists the instances held, so by the same bar the family refuses `vrf` for now, as RouterOS does. | P2, evidence |

## Outcome

Decided by the maintainer on 2026-12-26, after the third review (at be08aeb), which accepted all five items with one
condition on the `feat:` PR. Each item is accepted with the condition its row binds.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-26 | condition C1 of the third review (every reference driver it reaches implements the item, or the refusal it states, before merge; Release and migration, *Reference drivers*), `OspfAddressFamily.UNSTATED` included; the third review's note N1, folded in this revision |
| P2 | accepted with conditions | 2026-12-26 | condition C1 of the third review (every reference driver it reaches implements the item, or the refusal it states, before merge; Release and migration, *Reference drivers*); the third review's note N2, folded in this revision |
| P3 | accepted with conditions | 2026-12-26 | condition C1 of the third review (every reference driver it reaches implements the item, or the refusal it states, before merge; Release and migration, *Reference drivers*) |
| P4 | accepted with conditions | 2026-12-26 | condition C1 of the third review (every reference driver it reaches implements the item, or the refusal it states, before merge; Release and migration, *Reference drivers*), the refusals on the family that reads the instance of a neighbour and cannot write it included |
| P5 | accepted with conditions | 2026-12-26 | condition C1 of the third review (every reference driver it reaches implements the item, or the refusal it states, before merge; Release and migration, *Reference drivers*) |

The open points are accepted as recommended.

The last response below, on the closing edit, raised condition C2 on one sentence of the P4 row. The sentence is
deleted, so the refusal stands as P4 states it.

The review responses follow in order. They were given on the commits f452dac, f58222c (two, the second for the
records), 2af235e, be08aeb and 81a4e0e.

---

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound selection by `(vrf, version)`; the omitted `version` picks between two held processes (C1), and the OSPFv3 address family leaves the key incomplete on three families (C2) |
| P2 | accept with conditions | yes | Sound; on a shared process, what the main table's record holds is not stated (C3) |
| P3 | accept with conditions | yes | Sound; the OSPF reads inherit C1 and C2, and the neighbour rows carry no version tag to show which process was picked |
| P4 | accept with conditions | yes | The two refusals and the AS-number exception are argued against the accepted driver rules; the main-table record needs C3 |
| P5 | accept with conditions | yes | One writer is the right end state; L3Switch loses its route to OSPF's router ID on one family (C4), and the change at once lacks its consumer check (C5) |

The diff adds one file, `docs/proposals/2026-12-25-routing-processes.md`. That matches `KIND=proposal`.

### 0. Neutrality

Met. Product names appear only inside the five Neutrality evidence blocks (P1 to P5). The examples use the RFC 5737 documentation range and the placeholder VRF `"blue"`. The document names no organisation, site, host, person or ticket.

### 1. Recorded decisions

"Decisions reopened" names every decision I found, each with its argument:
- the `Vrf` trigger in `GAPS.md` (2026-06-14) and its design notes, l3-switch "Scope — default VRF only", and managed-router M21, M42 and M105;
- reversible-writes P7;
- driver-rules P1 items 3, 4 and 5, and P5.

P5 ends the arrangement that driver-rules P5 left "for the time being". That item made the contract review before 0.14.0 its trigger, so P5 is taking that decision, not reopening it silently.

One reopening is not earned: question 12, *Ask or tag* and *Identity*, for the omitted `version` (C1). The argument given is that a required argument would break released calls. That is the case rung 5 `deprecate` exists for ("an opt-in selector for outputs"; both forms alive for one MINOR and six months). It is not a ground to drop the rule permanently.

The proposal admits the second half of the `Vrf` trigger (a test that asserts segmentation) has not arrived. It argues new ground: 0.14.0 fixes what `None` means, and drivers answer one state differently. The maintainer settled it on 2026-12-25. I accept it as argued.

### 2. Vendor and tool neutrality

Each domain records its own family list: the managed-router design (8 families, 3 trigger families), the L3-switch design, and the SD-WAN appliance design. The evidence covers the union of their reference families. Every family that implements `Ospf` (15) or `Bgp` (18) has a row or is named as refusing. I checked these counts against the reference corpus (commit 82152e3), and they hold.

The P2 shape table accounts for all 18 `Bgp` families: 8 with a process per instance, 7 with one shared process, and 3 with no instance scope.

### 3. Placement ladder walked

Each item is rung 5 `extend`, and correctly so:
- A defaulted field (rung 3) cannot reach a read with no record, `None`, the neighbour reads, or `reset_session`. The proposal argues this, and I agree.
- No new capability is proposed. `Ospf` and `Bgp` own the concern.
- `set_device_router_id` is an `extend` of `Bgp`, next to its released read (M105).

One step is missing. The omitted-`version` default on released members needs the `deprecate` procedure, not a permanent default (C1).

### 4. Correct home

All items belong in `testprotocols`. None adds logic that combines calls.

### 5. Overlap with capability protocols

`RoutingRead` already tags each entry, and `StaticRoutes` already takes the instance in its key. Neither is touched, which is correct.

P5 removes a real overlap: two writers for one router ID setting.

`OspfProcess` and `BgpProcess` duplicate nothing. No member listed processes before.

### 6. Overlap with operations

No `testoperations` operation calls these members. I searched the index.

The budgeted BGP waits in `GAPS.md` (2026-09-04) get a pass-through note, which is correct ("the caller's choice").

### 7. One consumer, and why now

The item is maintainer-originated. For a capability protocol, the accepted substitute is neutrality evidence across the reviewed families, and the proposal provides it:
- OSPF: 12 of the 14 families that do not refuse the capability document a process per instance.
- BGP: 15 of 18 document an instance scope.

The arguments make existing members unambiguous (question 12, *One meaning*), so question 7 does not bar them.

Corpus impact:
- Managed router: `vrf` can be taken on 6 of 8 families, every trigger family among them, for both `Ospf` and `Bgp`. That is at the core threshold.
- `set_device_router_id`: 5 of 8 families, 1 of 3 trigger families. That is below the threshold, so it is a documented per-method unsupported case, like M105.
- Managed switch and SD-WAN appliance: the listings reach every family that does not refuse the capability.

C7 binds the companion implementations.

### 8. Every write verifiable

Members judged:
- `set_ospf_config`: read back by `get_ospf_config` with the same `vrf` and `version`.
- `set_bgp_config`: read back by `get_bgp_config(vrf=)`.
- `set_configured_bgp_router_id`: read back by `get_configured_bgp_router_id(vrf=)`.
- `set_device_router_id`: read back by `get_device_router_id(vrf=)`.
- Removals: shown by the listing as well.
- `reset_session`: a lever, confirmed by `get_bgp_neighbors(vrf=)` (N1).

Every member promises its acknowledgement, and none asks for a read-back. `set_device_router_id` states its multi-step failure outcome. When a running process takes up the new ID is left to the device and stated per driver, which is correct: the member makes no promise about it.

### 9. Precise types

`OspfProcess` and `BgpProcess` are frozen, keyword-only dataclasses with no checks. `vrf` and `device_id` are `str | None`, and the docstrings state what `None` means. `version` is the released `OspfVersion` enum. There is no `Any`, no `object`, and no empty-string sentinel in anything added. The released `""` in `OspfConfig.router_id` is already on its deprecation path.

### 10. Proportionality

Yes for every item. The proposal adds two small records, two listings, one write and keyword arguments, and no runtime code in `testprotocols` (C1, C5). A type checker can now catch:
- a driver that lacks the selection or the listing;
- a caller that passes a version outside `OspfVersion`.

### 11. Method grain

Two overlaps are removed, and the proposal states both: an OSPFv3 write no longer removes OSPFv2 (driver-rules P1 item 4, the example withdrawn), and the router ID now has one writer (P5).

P4 keeps the section and the shared process apart:
- Removing the main-table process is refused while sections are held. The family's own command would destroy objects the caller did not name, which is the displacement case of driver-rules P1 item 5.
- A change of AS number that the family can only make by rebuilding the process is refused on the same ground, so the window it would open is not opened.

P5 is *Covered*. On a family whose OSPF holds no router ID of its own, the end state "OSPF runs with ID X" is now reachable only through `Bgp`. L3Switch composes `Ospf` without `Bgp`, so through that archetype the family is left with no route (C4).

### 12. Unambiguous members

- **(a) Values that can mean "nothing".** `None` from a configuration read now means "no process of this selection". The listing answers the wider question. One meaning each. `device_id` `None` means the family gives no ID. `get_device_router_id` `None` means none is configured. No finding.
- **(c) Defaults.** `vrf=None` names one fixed object, the main table, following the accepted precedent of `remove_static_route(name, vrf=None)` and `icmp_can_reach(vrf=)`: no finding. `version=None` is different. When both processes are held, two objects answer to the selection, and the member picks OSPFv2. The neighbour rows carry no version, so a caller of `get_ospf_neighbors()` cannot tell which process answered (C1).
- **(d) Keys.** `(vrf, version)` is not the device's full key on three reviewed families. OSPFv3 runs one instance per address family (RFC 5838 §2.1: instance IDs 0–31 are IPv6 unicast and 64–95 IPv4 unicast, "each Instance ID implies a separate OSPFv3 instance"). On SR OS, a dual-stack router running OSPFv3 for both families holds two instances of one key, so every V3 read raises. On IOS XE, one `router ospfv3` process holds both address families, so the record would merge two families' areas and interfaces. The proposal leaves the address family out of scope and does not say what a V3 selection reads in either case (C2). Two processes of one key with different process IDs are listed and refused, never picked. That meets *Identity*. The optional selector the proposal defers is a valid later addition.
- **(e) One meaning.** On a family with one shared BGP process, "the main table's process is the process itself". The text does not say whether `get_bgp_config()` there reports the main table's neighbours only, or every section's too. Families with a process per instance report the main table only (C3).
- **(f) Omission.** No finding.
- **(g) Partial reads.** The listing shows what the selection leaves out. No finding.
- **(h) One device list.** P5 removes the shared router ID. No finding.

### Conditions

- C1 (P1, P3): Put the omitted `version` on the `deprecate` path, and remove the permanent reopening of question 12 (*Ask or tag*, *Identity*) from "Decisions reopened". The affected members are `get_ospf_config`, `get_ospf_router_id`, `get_ospf_neighbors`, and `set_ospf_config(None)`. During the period, calls without `version` keep today's result, marked deprecated (precise-types C2). Afterwards `version` is required. Alternatively, while both processes are held, a call that names no version is refused naming `version`, as the removal already is. Whichever form is chosen, a read must never pick between two held processes when the result carries no tag that shows the pick.
- C2 (P1, P3): Define what a `(vrf, OspfVersion.V3)` selection reads and writes where OSPFv3 carries more than one address family, as on SR OS, IOS XE and AOS-CX in the proposal's own evidence. Either make the address family part of the key, as an argument plus an `OspfProcess` field, or state that V3 selects the IPv6 unicast instance only. In the second case, also state how an IPv4-family OSPFv3 instance or address-family block is listed and refused. Either way, `get_ospf_config` must not merge two address families into one record, and a standard dual-stack OSPFv3 setup must not make every V3 read raise.
- C3 (P2, P4): In `set_bgp_config` and `get_bgp_config`, state that on a family with one shared process, the main table's record reports only the main table's own neighbours and advertised networks, never a section's. Also state that its `as_number` and `enabled` are the process's. Then the record of `vrf=None` means the same thing on both shapes.
- C4 (P5): The L3Switch archetype composes `Ospf` without `Bgp`, and BGP is on the L3SwitchRouted tier. On a family whose OSPF holds no router ID of its own, a test pinned to L3Switch can set OSPF's router ID through `OspfConfig.router_id` today, and after P5 it has no member that can. State this in P5, and either place the device-wide pair where L3Switch reaches it, or add a `GAPS.md` pointer (the archetype, the family, the missing state, the source). Restate the 2026-12-13 home trigger at archetype level ("an archetype that composes `Ospf` without `Bgp`"), not only for a family.
- C5 (P1, P3, P5): "Release and migration" invokes "Change at once" (driver-rules P1 item 12) for each row of "results that change", including the new meaning of `OspfConfig.router_id`. That rule requires the proposal to state the result of a consumer check. Add it, as the driver-rules proposal did ("Consumer check").
- C6 (P1, P2, P5): Add `SPLITS.md` entries to "Records the `feat:` PR updates":
  - the VRF reshape of `Ospf` and `Bgp`, which the `GAPS.md` 2026-06-14 design notes call "`SPLITS.md`-worthy";
  - the move of the device-wide router ID's write from `Ospf.set_ospf_config` and `Bgp.set_configured_bgp_router_id` to `Bgp.set_device_router_id`.
- C7 (all): Before the `feat:` PR merges, every reference driver implements the signatures, the listings, P1's version rule, single-selection reads (P3) and the P5 members, or the refusal per value or per member that the item states, each stated in its docstring and listed in the PR. Each driver keeps the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The instance lookup that raises `KeyError` happens before the write, never as a read-back.

### Notes

- N1 (P3): `reset_session` is confirmed by `BgpPeerStatus.uptime_seconds` restarting "where the family prints it". Name the confirming observation on families that print no up time, for example the session leaving `ESTABLISHED`, or say that the reset cannot be observed there.
- N2 (P4): On a shared process, `enabled=False` on the main table's record stops every section. Driver-rules item 3 allows that, but saying so in the docstring would help the test designer.
- N3 (P1): When `config` is given, `version` duplicates `config.version` and adds a `ValueError` case. Accepting `version` only with `config=None` would be lighter. This is not blocking.

---

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on f452dac; not a round.

The delta changes one file, `docs/proposals/2026-12-25-routing-processes.md`. It answers C1 to C6, writes C7 into the text, and takes N1 and N2. It adds design in three places:
- the `OspfAddressFamily` enum and the `OspfProcess.address_family` field;
- the overloads with the deprecation marker on `get_ospf_config`;
- `version` required on `set_ospf_config(None)`, `get_ospf_router_id` and `get_ospf_neighbors`.

All three are forms that C1 and C2 offered. C2 asked how an OSPFv3 instance for another address family "is listed and refused", and C1 asked for the `deprecate` path or a required `version`. So nothing goes beyond the fold-back, and nothing escalates.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C1 and C2 met. `version` is deprecated where it may be omitted and required elsewhere; V3 selects IPv6 unicast, and other address families are listed. Only the `feat:` condition C1 [was C7] remains |
| P2 | accept with conditions | yes | C3 met. Only C1 [was C7] remains |
| P3 | accept with conditions | yes | The OSPF reads require `version`, and the lever's confirmation is named. Only C1 [was C7] remains |
| P4 | accept with conditions | yes | C3 met in the shared-process bullet. Only C1 [was C7] remains |
| P5 | accept with conditions | yes | C4 and C5 met. Only C1 [was C7] remains |

### 0. Neutrality

Met. The new product names (SR OS, AOS-CX, IOS XE, Arista EOS, Junos) sit inside P1's Neutrality evidence. The new P5 paragraph and the Round 2 table name no vendor. No organisation, site, host, person or ticket appears.

### 1. Recorded decisions

The question-12 row is gone from "Decisions reopened" (`pr-head/docs/proposals/2026-12-25-routing-processes.md:912-924`). Point 3 of "Settled with the maintainer" now limits the OSPFv2-first rule to the released read, as a deprecated form (`:999`). No new reopening.

The correction to C1 holds. `get_ospf_router_id`, `get_ospf_neighbors` and the `None` of `set_ospf_config` are listed under `[Unreleased]` in the public `CHANGELOG.md`, not under 0.13.0. So they need no period, and requiring `version` on them from the start breaks no released call.

### 3. Placement ladder walked

The call without `version` now runs out through rung 5 `deprecate`, as an opt-in selector for the output:
- **Marker:** `@deprecated(..., category=None)` on the overload, which matches `SiteToSiteVpn.get_vpn_config` (`public-main/packages/testprotocols/src/testprotocols/site_to_site_vpn.py:167-174`).
- **Driver warning:** as for `GatewayRedundancy.get_group` (`gateway_redundancy.py:53-59`).
- **Records:** a `DEPRECATIONS.md` row, and the migration under *Deprecated*.

No `testoperations` operation calls `Ospf`, so no fallback is needed. The new enum and field are the cheapest way to list what V3 leaves out.

### 8. Every write verifiable

- `set_ospf_config(None, version=…)`: shown by `get_ospf_config` with the same `vrf` and `version`, and by the listing.
- A write that would remove an OSPFv3 part for another address family is refused, and nothing is sent (`:192-194`).
- `reset_session`: the confirming observation on families that print no up time is now named, and so is its limit (`:522-524`).

No member promises the resulting state.

### 9. Precise types

- `OspfAddressFamily` is a closed `StrEnum`. Its four members are the four address families that RFC 5838 §2.1 assigns instance-ID ranges to; I checked the RFC, and 128–255 are "Unassigned".
- `address_family` is a plain field on the frozen record.
- The proposal says a driver needs no overloads: one signature with `version: OspfVersion | None = None` satisfies both. That is correct, because a single callable that accepts the union is assignable to each overload.

### 10. Proportionality

Yes. The proposal adds one closed enum with no `OTHER`, one field and two overloads, and no runtime code in `testprotocols` (precise-types C1). The deprecation uses the C2 marker only, and the warning sits in the driver.

What a type checker catches afterwards:
- every call of `get_ospf_config` without `version` (reported);
- a removal, running-ID read or neighbour read that names no version (rejected).

### 11. Method grain

A write to the IPv6 part no longer touches an OSPFv3 part for another address family. A family that cannot avoid it refuses per value. That is the displacement rule, and it is correctly applied. See N4 for settings that a shared `router ospfv3` process holds above its address-family blocks.

### 12. Unambiguous members

- **(a) Values that mean "nothing".** No finding. `address_family` is always set, and is `IPV4_UNICAST` for OSPFv2.
- **(b) Driver-filled enums.** No finding. `OspfAddressFamily` is a classification that the device states, by keyword or by instance-ID range. It is not a state enum, and the cannot-tell rule only says such an enum "may carry" the member (`precise-types-design.md`, "The cannot-tell member"). See N3 for the unassigned range.
- **(c) Defaults.** No finding. The only call that may omit `version` is the released, deprecated read, and its result shows the pick in `OspfConfig.version`. A removal and the two operational reads require `version`. Prior C1's bar ("never pick … when the result carries no tag that shows the pick") is met.
- **(d) Keys.** No finding. `(vrf, V3)` names the IPv6 unicast instance. A dual-stack OSPFv3 setup no longer makes V3 reads raise, and two address families are never merged into one record (`:128-136`, `:142-146`).
- **(e) One meaning.** No finding. The main table's BGP record now means one thing on both shapes (`:372-374`, `:561-563`).
- **(g) Partial reads.** No finding. The listing shows each address-family part that no other member reaches.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-25-routing-processes.md:125-126`, `:222-243` (the deprecated form, the table, the register row), `:456-462`, `:476-477`; the question-12 row removed from `:912-924`; `:999` |
| C2 | met | `:128-136`, `:142-146`, `:150-155`, `:192-194`, `:294-306`, `:782-784` |
| C3 | met | `:372-374` (`get_bgp_config`), `:561-563` (P4) |
| C4 | met | `:705-711`; GAPS pointer and archetype-level trigger at `:899-904` |
| C5 | met | `:818-828` |
| C6 | met | `:905-907` |
| C7 | deferred | `:887-894`: the text adopts it whole, and only the `feat:` PR can discharge it |

### Conditions

- C1 [was C7] (all): Before the `feat:` PR merges, every reference driver implements the signatures, the listings, P1's version and address-family rules, single-selection reads (P3) and the P5 members. Where the item states a refusal per value or per member, the driver may refuse instead. Each refusal is stated in the driver's docstring and listed in the PR. Each driver keeps the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The instance lookup that raises `KeyError` happens before the write, never as a read-back.

### Notes

- N1 (P5): The 0.14.0 example under "Release and migration" still calls the deprecated `get_ospf_config()` without `version` (`:852`). Write `get_ospf_config(version=OspfVersion.V2)` there, so that the migration does not show the form it deprecates.
- N2 (P1): "``OspfVersion.V2`` selects the process that carries IPv4 unicast" (`:128`) could be read as selecting an OSPFv3 IPv4-unicast instance on a device with no OSPFv2. The sentence at `:135-136` settles it, but "the OSPFv2 process" would say it at once. "Affected" (`:257`) could also name `OspfProcess` and `OspfAddressFamily`, as the Item line does.
- N3 (P1): RFC 5838 leaves instance IDs 128–255 unassigned. Where a family accepts one, say in the listing docstring what the driver reports for it, or that it leaves the entry out and its docstring says so.
- N4 (P1): Where one `router ospfv3` process holds both address-family blocks (IOS XE, Arista EOS in the evidence), some settings sit at process level above the blocks, such as the router ID and the process shutdown. A V3 write of `router_id` or `enabled=False` then also affects the IPv4 part. The driver rules allow writing a shared setting, but a docstring sentence would help the test designer, as N2 of the prior round did for BGP sections.

---

## Review response (testprotocols review team, 2026-12-25)

No file this reviewer reviews changed since f58222c55b199d7054d1ed474440dd9993013b46; the previous verdict (`approve-with-conditions`) stands, and its conditions (and any notes) are as stated in [that review](https://github.com/alottabits/testprotocols/pull/133#pullrequestreview-6507901353).

---

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Selection by `(vrf, version)` with the deprecated read and the IPv6-unicast rule for V3 is sound; only the `feat:` condition C1 binds it |
| P2 | accept with conditions | yes | Sound; the evidence counts Meraki MX as writing an instance, which its published write cannot carry (C2) |
| P3 | accept with conditions | yes | One selection per read, `version` required on the new OSPF reads, lever confirmation named; C1 |
| P4 | accept with conditions | yes | The two refusals and the AS-number exception are argued against the accepted driver rules; on Meraki MX the main-table write cannot keep the sections as the text promises (C2) |
| P5 | accept with conditions | yes | One writer for the device-wide router ID, the L3Switch gap recorded, consumer check stated; C1 |

The diff adds one file, `docs/proposals/2026-12-25-routing-processes.md`. That matches `KIND=proposal`. This is a full review of the document. It holds the round-2 revision, the status refresh on it, and the contributor's answer to that refresh. That answer takes refresh notes N1 to N4: `pr-head/docs/proposals/2026-12-25-routing-processes.md:860`, `:128`, `:263`, `:146-149` and `:197-200`. The answer adds no member, signature or placement.

### 0. Neutrality

Met. Product names appear only inside the five Neutrality evidence blocks and in the reviewer-facing references to them ("Open points" names no product). The examples use RFC 5737 addresses and the placeholder VRF `"blue"`. The document names no organisation, site, host, person or ticket.

### 1. Recorded decisions

"Decisions reopened" (`:921-933`) names each recorded decision the items replace, each with its ground:
- the `Vrf` trigger and design notes in `GAPS.md` (2026-06-14);
- l3-switch "Scope — default VRF only", and managed-router M21, M42 and M105;
- reversible-writes P7;
- driver-rules P1 items 3, 4 and 5, and P5.

P5 takes the decision that driver-rules P5 left for "the contract review before the 0.14.0 release, which must decide each row, since a pair can only be merged without a period while it is unreleased". The BGP router-ID members are under `[Unreleased]` in the public `CHANGELOG.md`, so that condition holds.

I checked the claim that only `get_ospf_config` among the OSPF members concerned is released. `get_ospf_neighbors`, `get_ospf_router_id`, the `None` of `set_ospf_config` and `BgpWhiteBox.reset_session` are all listed under `[Unreleased]`. So requiring `version` on the new OSPF members from the start breaks no released call, and the count "wider signatures on thirteen existing ones" (`:868`) is right: 4 on `Ospf`, 8 on `Bgp`, plus `reset_session`.

The P4 exception for a section's AS number is named as an exception and argued (`:929`). No silent reopening.

### 2. Vendor and tool neutrality

Each domain records its own list: the managed-router design (8 families, 3 trigger families), the L3-switch design, and the SD-WAN appliance design. The evidence covers the union of their reference families. At the reference corpus (commit 82152e3), 15 drivers implement `Ospf` and 18 implement `Bgp`, 20 in all, as the proposal states. The tables account for each:
- P1: 12 of the 14 non-refusing `Ospf` families document a process per instance.
- P2: 8 families hold a process per instance, 7 one shared process, and 3 have no instance scope.

One family is misstated: Meraki MX, in P2 and P4. Cisco's published API reference for `PUT /networks/{networkId}/appliance/vpn/bgp` ("Update Network Appliance Vpn Bgp", Meraki Dashboard API v1) lists 18 properties for a neighbour in the request body: the addresses, the remote AS, timers, the source interface, filters and attributes. There is no `vrf` among them.

The neighbour's `vrf` object ("VRF ID for the eBGP neighbor. Use 0 for the default VRF.", the sentence P4 quotes at `:614`) appears only in the response schemas of that PUT and of `GET /networks/{networkId}/appliance/vpn/bgp`. So the documented plane reads a neighbour's instance and does not write it.

That decides three things the document asserts for this family:
- It is counted among the 12 that "can take" `vrf` on the configuration pair (`:441-443`).
- It is one of the two families on which a section "is the neighbours of that instance" and `None` removes them (`:584-587`).
- On a shared process, the main table's write "leaves the neighbours and networks of every section as they are" (`:571`). With a neighbour list written whole and no `vrf` in the request, the published write cannot restate other instances' neighbours.

This is C2. The other half of that shape, Prisma SD-WAN's VRF context on each peer, is not affected.

### 3. Placement ladder walked

Each item is rung 5 `extend`, correctly:
- A defaulted field (rung 3) reaches neither a read with no record, nor `None`, nor the neighbour reads, nor `reset_session` (`:258-261`, `:533-535`). The rejected alternative of a `vrf` field with a list read is argued (`:253-257`).
- No new capability is proposed; `Ospf` and `Bgp` own the concern.
- `set_device_router_id` extends `Bgp` beside its released-in-0.14.0 read.

The call without `version` runs out through rung 5 `deprecate` as an opt-in selector: the marker with `category=None` on the overload (precedent `SiteToSiteVpn.get_vpn_config`), the warning in the driver (precedent `GatewayRedundancy.get_group`), a `DEPRECATIONS.md` row and a migration line (`:228-247`, `:805-814`). No `testoperations` operation calls `Ospf` or `Bgp` (index searched), so no fallback is needed.

### 4. Correct home

`testprotocols`, for every item. No item adds logic that combines calls.

### 5. Overlap with capability protocols

- `RoutingRead` already tags each entry, and `StaticRoutes` already takes the instance in its key. Neither is touched, which is correct.
- P5 removes a real overlap: two writers for one router-ID setting.
- `OspfProcess` and `BgpProcess` duplicate nothing; no member listed processes before.

### 6. Overlap with operations

None. The budgeted BGP waits in `GAPS.md` (2026-09-04) get a pass-through note (`:538-539`), which matches "The caller's choice".

### 7. One consumer, and why now

The item is maintainer-originated. For a capability protocol, the accepted substitute is neutrality evidence across the reviewed families:
- OSPF: 12 of 14 families document a process per instance.
- BGP: 15 of 18 document an instance scope.

The arguments make existing members unambiguous (question 12, *One meaning*), so question 7 does not bar them. Why now: 0.14.0 fixes what `None` means.

Corpus impact:
- **Managed router.** 8 families, 3 trigger families.
  - `vrf` can be taken on 6 of 8 for both `Ospf` and `Bgp`, every trigger family among them. That is at the core threshold.
  - The listings reach all 8.
  - `set_device_router_id` reaches 5 of 8 with 1 of 3 trigger families. That is below the threshold, so it is a documented per-method unsupported case, as the read already is.
- **Managed switch.**
  - `vrf` on `Ospf`: 5 of 7.
  - The listings reach every family that does not refuse the capability (6 of 7 for `Ospf`, 5 of 5 for `Bgp`).
- **SD-WAN appliance.** `vrf` on the BGP read: 2 of 5 (Meraki MX and Prisma SD-WAN). The section write reaches 1 of 5, Prisma SD-WAN alone, once C2 corrects Meraki MX. That is a tier figure, and the refusal per value the item already allows covers it.

C1 binds the companion implementations, with the plugin driver shape and the acknowledgement rules.

### 8. Every write verifiable

Members judged:
- `set_ospf_config(config, vrf=, version=)`: read back by `get_ospf_config` with the same `vrf` and `version`. The listing shows a removal.
- `set_ospf_config(None, version=)`: shown by the same read returning `None`, and by the listing.
- `set_bgp_config(config | None, vrf=)`: read back by `get_bgp_config(vrf=)`, and by the listing.
- `set_configured_bgp_router_id(…, vrf=)`: read back by `get_configured_bgp_router_id(vrf=)`.
- `set_device_router_id(…, vrf=)`: read back by `get_device_router_id(vrf=)`.
- `reset_session(peer, vrf=)`: a lever. It is confirmed by `get_bgp_neighbors(vrf=)`, through `uptime_seconds` restarting or `state` leaving `ESTABLISHED`, and the limit for a session that comes back before the next poll is stated (`:529-532`).

Every member promises its acknowledgement; none asks for a read-back.
- **Normalisations stated:** the process number a new process gets (`:202-204`), and a V3 write changing a setting shared across address families (`:197-200`).
- **Multi-step failure outcome:** stated for `set_device_router_id` (`:673-674`). The existing outcomes of the configuration pairs stand and now concern the selected process.
- **When a running process takes up a new ID:** left to the device and stated per driver, with no promise in the member, which is correct.

### 9. Precise types

- `OspfProcess` and `BgpProcess` are frozen, keyword-only dataclasses with no checks.
- `vrf` and `device_id` are `str | None`, with `None` stated: the main table, and "the family gives none".
- `version` is the released `OspfVersion`. `OspfAddressFamily` is a closed `StrEnum` of the four families RFC 5838 §2.1 assigns ranges to.
- No `Any`, no `object`, and no new empty-string sentinel.

The `""` in `OspfConfig.router_id` is the released form, already on its announced retype to `str | None` (`DEPRECATIONS.md`); see N2.

### 10. Proportionality

Yes, for every item. The proposal adds two small records, one closed enum with no `OTHER`, two listings, one write, keyword arguments, and two overloads. There is no runtime code in `testprotocols` (precise-types C1, C5). The deprecation uses the C2 marker only, and the warning sits in the driver (C6).

What a type checker catches afterwards that it did not catch before:
- a driver without a listing or the selection arguments;
- a call of `get_ospf_config` without `version` (reported);
- a removal, running-ID read or neighbour read without `version` (rejected);
- a version outside `OspfVersion`.

The cost is one deprecation period and three mandatory members, stated with stubs (`:868-894`).

### 11. Method grain

- **Orthogonal.**
  - An OSPFv3 write no longer removes OSPFv2. The driver-rules P1 item 4 example is withdrawn, and the withdrawal is recorded.
  - The router ID has one writer (P5).
  - An OSPFv3 part for another address family is never written or removed; a family that could only remove one refuses per value (`:195-197`). That is the displacement rule, correctly applied.
- **Atomic.** P4's two refusals keep a section write from creating the main process, and a removal or renumbering from destroying sections the caller did not name. That is the displacement case of driver-rules P1 item 5.
- **Covered.** On a family whose OSPF holds no router ID of its own, the end state "OSPF runs with ID X" is reachable through `Bgp` only. For L3Switch that leaves the family without a route. This is stated, with a `GAPS.md` pointer and an archetype-level trigger (`:713-719`, `:908-912`).

No orchestration is kept whole. Beyond C2's Meraki MX case, no member was found to overlap another member without a split.

### 12. Unambiguous members

- **(a) Values that mean "nothing".** No finding.
  - `None` from a configuration read means "no process of this selection".
  - The empty listing means "no process at all".
  - `device_id` `None` means "the family names none".
  - `get_device_router_id` `None` means "none configured".
  - An empty neighbour list means "no neighbour in that selection".
- **(b) Driver-filled enums.** No finding. `OspfAddressFamily` is a classification the device states by keyword or by instance-ID range, and a family without the setting reports a fixed `IPV6_UNICAST`. The listing raises on an unassigned instance ID instead of carrying a cannot-tell member; see N1.
- **(c) Defaults.** No finding.
  - `vrf=None` names one object, the main table, as in `StaticRoute.vrf` and `RouteEntry.vrf`.
  - The only call that may omit `version` is the released, deprecated read, and its result shows the pick in `OspfConfig.version`.
- **(d) Keys.** No finding. `(vrf, version)` for OSPF and `vrf` for BGP are the device's instance, in the vocabulary of `RouteEntry.vrf` (`None` the main table, which has no name in this contract). Two held processes of one key are listed and refused, never picked. A removal takes every one, as driver-rules P2 says. A write of a configuration raises the no-acknowledgement error, as driver-rules P7 says.
- **(e) One meaning.** On a shared process, the main table's record holds only its own neighbours and networks, with the process's `as_number` and `enabled` (`:380-382`, `:569-571`). That gives one meaning across both shapes, except where Meraki MX cannot keep it (C2).
- **(f) Omission.** No finding.
- **(g) Partial reads.** No finding. The listing shows every process and address-family part that a selection leaves out.
- **(h) One device list.** No finding. P5 ends the shared router ID's two writers. On a neighbour-scoped shared process, the section is part of one neighbour list, and P4 states it.

### Conditions

- C1 [carried from the refresh, was C7 of round 1] (all): Before the `feat:` PR merges, every reference driver implements the following, or the refusal per value or per member that the item states:
  - the signatures and the listings;
  - P1's version and address-family rules;
  - single-selection reads (P3);
  - the P5 members.

  Each refusal is stated in the driver's docstring and listed in the PR. Each driver keeps the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. The instance lookup that raises `KeyError` happens before the write, never as a read-back.
- C2 (P2, P4): Correct the Meraki MX evidence. The published `PUT /networks/{networkId}/appliance/vpn/bgp` request body carries no `vrf` on a neighbour; the neighbour's `vrf` is in the response schemas only. Make these changes:
  - **P2's count (`:441-443`):** count Meraki MX as reading `vrf` and refusing a section write per value.
  - **P4's neighbour-scoped bullet and evidence (`:584-587`, `:614-615`):** say that the bullet rests on Prisma SD-WAN. On Meraki MX, state what the driver does:
    - a configuration for a non-`None` `vrf` is refused per value, naming the missing write form;
    - a main-table write while another instance's neighbours are held is refused per value, because the whole-list write cannot restate their instance and "leaves the neighbours and networks of every section as they are" cannot be kept;
    - the same holds for `set_bgp_config(None, vrf=…)` unless a page shows the remaining neighbours keep their instance.
  - **Device checks:** add whether the PUT keeps the instance of neighbours it lists to "Not established", and to Open point 4.

  Without this, the record states a write the family's published plane does not have, and C1's "refusal … that the item states" does not exist for this family.

### Notes

- N1 (P1): `list_ospf_processes` raises the no-acknowledgement error on an OSPFv3 instance ID that RFC 5838 leaves unassigned (`:146-149`). That hides every other process, which is the ground on which the document rejects a `vrf` field with a list read (`:253-257`). An `UNKNOWN` member on `OspfAddressFamily` would let the entry be listed truthfully ("Unrecognised word"; `precise-types-design.md`, "The cannot-tell member"), and no other member reaches such an entry anyway. Not blocking: no reviewed family is known to reach the case.
- N2 (P5): The new sentences on `OspfConfig`, `get_device_router_id` and the migration table say `OspfConfig.router_id` "reads `""`" (`:651-652`, `:687-688`, `:823`). `DEPRECATIONS.md` announces the retype to `str | None`, with `None` meaning none configured. Writing "reads none configured (`""` until the announced retype)" saves a second edit of these sentences at the retype.
- N3 (P2): RouterOS refuses `vrf` because "no reviewed page shows a read of the instances held, so `KeyError` could not be raised truthfully" (`:293`). Name the page that gives Meraki MX and Prisma SD-WAN that read, so the same bar is visibly met for them. The Dashboard API lists a `vrfs` tag; Prisma SD-WAN has VRF contexts.

---

## Review response (testprotocols review team, 2026-12-25)

Not a status refresh. The delta adds `OspfAddressFamily.UNSTATED`, a new enum member. It comes from note N1 of the approve-with-conditions review on 2af235e, so it is design beyond the fold-back of C2. This review therefore counts as a round: round 3, as the document's header now says (`pr-head/docs/proposals/2026-12-25-routing-processes.md:7`).

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | `UNSTATED` is a correct cannot-tell member of a result tag and replaces a listing that raised; only the `feat:` condition C1 binds it |
| P2 | accept with conditions | yes | Meraki MX now reads instances but neither writes nor selects them. Prisma SD-WAN's instance list is named and checked (prior C2 met). C1 |
| P3 | accept with conditions | yes | One selection per read, `version` required on the new OSPF reads, lever confirmation named; C1 (carried from 2af235e) |
| P4 | accept with conditions | yes | A generic refusal for whole-list writes that cannot carry an instance; the Meraki MX refusals are stated and match the published API (prior C2 met). C1 |
| P5 | accept with conditions | yes | One writer for the device-wide router ID, the L3Switch gap recorded, consumer check stated; C1 (carried from 2af235e) |

Scope: the delta from 2af235e touches one file, the proposal. It contains these changes:
- the C2 fold-back in P2, P4, Open point 4 and question 7;
- `UNSTATED` replacing the listing's error on an unassigned OSPFv3 instance ID (prior N1);
- the router-ID wording (prior N2);
- the Prisma SD-WAN instance-list citation (prior N3);
- the "Round 3 — response to conditions" table.

The delta adds no protocol member, signature or placement, so no item escalates to a full review. The new enum member is reviewed under questions 9, 10 and 12 for P1.

### 0. Neutrality

Met. The new product names (Meraki MX, Prisma SD-WAN) and the API paths sit inside P2's and P4's Neutrality evidence blocks. The response table refers to them only by condition and note number. Open point 4 says "the family whose update has no instance on a neighbour", with no product name.

### 2. Vendor and tool neutrality

I checked the two published claims the delta rests on.

- **Meraki MX** (`:433`, `:444-446`, `:622-631`). Cisco's reference for "Update Network Appliance Vpn Bgp" (Dashboard API v1) says the following:
  - The request body's `neighbors` is a "List of BGP neighbors. This list replaces the existing set of neighbors. When absent, this field is not updated." That matches the quote at `:624-625` word for word.
  - The neighbour properties in the request carry no `vrf`.
  - The 200 response gives each neighbour a `vrf` object.

  The P4 exception, "a write that leaves them as they are sends no list, and is sent" (`:627-628`), therefore rests on a published sentence.
- **Prisma SD-WAN** (`:443-444`). The Prisma SD-WAN API reference lists "Get VRF segments (v2.0)" in its Routing section, beside "Get VRF segment", "Query VRF Contexts" and the create, update and delete forms. That is the read of the instances held that the RouterOS bar asks for (`:293`).

P2's table and count now agree with that plane (`:441-448`). 11 of 18 drivers take `vrf`, and the managed-router figure of 6 of 8 with all three trigger families is unchanged, because Meraki MX belongs to the SD-WAN appliance list.

### 7. One consumer, and why now

The substitute (neutrality evidence across the reviewed lists) is unchanged. Corpus impact moves for one archetype only:
- **SD-WAN appliance:** `vrf` on the BGP pair now reaches 1 of 5 families (Prisma SD-WAN), down from 2 for the read and unchanged for the write. That is a tier figure, covered by the refusal per value that P2's class docstring already allows (`:350-352`).
- **Managed router and managed switch:** counts unchanged (`:971-972`).

C1 still binds the companion implementations, with the plugin driver shape and the acknowledgement rules (`:914-920`).

### 8. Every write verifiable

There is no new write member. The P4 bullet added at `:591-593` is a refusal: a whole-list write that would have to carry another section's neighbour is refused per value and nothing is sent. The refusal needs no read. The main-table write that omits the list is still confirmed by `get_bgp_config()` like any other write. The member promises only the acknowledgement. The text describes today's driver behaviour (`:631`) and leaves the companion driver to the refusals above it, which C1 checks.

### 9. Precise types

`OspfAddressFamily` gains `UNSTATED` (`:69`), with its meaning in the docstring (`:160-162`). It is the cannot-tell member of an enum that tags a result: the device lists the process and does not say the property the tag names. That is the `UNSTATED` case of `precise-types-design.md`, "The cannot-tell member", and not `UNKNOWN`, the member for a state word the driver does not recognise. The contributor's reasoning (`:1079`) holds. The two rules are kept:
- **Rule 1.** The member stands for no address family a device reports. The four RFC 5838 families remain members of their own.
- **Rule 2.** The enum is a result only. `OspfProcess.address_family` "is reported and is no argument" (`:155-156`), and no member takes an `OspfAddressFamily`.

### 10. Proportionality

Yes. One enum member with no runtime code, and it is not the `OTHER` that question 10 rejects. The change removes a row from the error table (`:226`). It also removes the one case in which the listing raised and hid every other process. A type checker now sees the member a driver reports for that case, where before it saw nothing.

### 12. Unambiguous members

- **(b) Driver-filled enums.** No finding. `OspfAddressFamily` now has its cannot-tell member, and the docstring names when a driver reports it (`:161-162`).
- **(g) Partial reads.** Improved. The listing no longer raises on an unassigned instance ID (`:147-148`), so no process is hidden.
- **(d) Keys and (h) One device list (P4, Meraki MX).** No finding. The family reads the instance on each neighbour and cannot write it. So the driver acts as follows:
  - It refuses `vrf` per value.
  - It refuses a main-table write that would have to restate another instance's neighbours.
  - It refuses the removal while another instance has a neighbour (`:626-629`).

  No write changes what another selection reads. A refusal is never a finding under this question.
- **(a) Values.** No finding. The new wording "reads none configured (`""` until the announced retype)" (`:669-670`, `:706`, `:841`) gives `OspfConfig.router_id` one meaning.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | It binds the `feat:` PR, as the response says (`:1074`). The text is at `pr-head/docs/proposals/2026-12-25-routing-processes.md:914-920` |
| C2 | met | P2 count and table: `:433`, `:441-448`. P4 generic bullet: `:591-593`. P4 evidence, with the bullet resting on Prisma SD-WAN and the three Meraki MX refusals: `:620-631`. Device check: `:637-638`. Open point 4: `:1003-1004`. Question 7: `:971-972` |

On C2: the condition asked for Meraki MX to be counted as *reading* `vrf`. The document instead refuses `vrf` on the read as well (`:444-446`), on the same ground as RouterOS. A refusal is a stricter statement than the condition required, and the record now claims no write the published plane lacks, which was the point of C2. See N2.

### Conditions

- C1 [was C1] (all): Before the `feat:` PR merges, every reference driver implements the following, or the refusal per value or per member that the item states:
  - the signatures and the listings;
  - P1's version and address-family rules, `OspfAddressFamily.UNSTATED` included;
  - single-selection reads (P3);
  - the P5 members;
  - the Meraki MX refusals of P4.

  Each refusal is stated in the driver's docstring and listed in the PR. Each driver keeps the plugin driver shape and acknowledges every call:
  - it checks the device's immediate response and raises on a rejection;
  - it requires a published positive acknowledgement;
  - it reads no state back after a write.

  The instance lookup that raises `KeyError` happens before the write, never as a read-back.

### Notes

- N1 (P1): The read side already covers an `UNSTATED` OSPFv3 entry: no member other than the listing reaches an entry that is not `IPV6_UNICAST` (`:145-146`). The write rule speaks only of "another address family than IPv6 unicast" (`:195-197`), and an unstated one may or may not be that. Writing "for another address family than IPv6 unicast, or an unstated one" there would tell the driver that a V3 write or removal that would remove such a part is refused per value. No reviewed family is known to reach the case.
- N2 (P2): P4 defines a neighbour-scoped section as "the neighbours of that instance", held while there is one (`:587-588`). The Meraki MX listing already uses the BGP read's neighbours as the list of sections held (`:446`). By that definition the family does have a read of its held sections, and `get_bgp_config(vrf=…)` could raise `KeyError` truthfully. The refusal is allowed and safe. If a later delta lifts the read refusal, this is the ground for it. Until then, the listing names instances that the read refuses, which the driver's docstring should say.

---

## Review response (testprotocols review team, 2026-12-26)

Not a status refresh: the Outcome gives P4 a rule that P4's own text does not contain, and this review raises a condition on it (C2). Under the runner's rule this review would count as a round, and the proposal has already had three, the README's cap. C2 asks for no member, signature or placement: it is met by deleting one sentence or moving it into P4. The maintainer decides whether the answer is handled as the status refresh after the final round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | The N1 fold-back at `:195-196` extends a refusal that already exists to `UNSTATED`. It adds no design. C1 carried from be08aeb |
| P2 | accept with conditions | yes | The N2 fold-back at `:446-447` states in the docstring what the Meraki MX listing names and the read refuses. It adds no design. C1 carried from be08aeb |
| P3 | accept with conditions | yes | Untouched by the delta; C1 (carried from be08aeb) |
| P4 | accept with conditions | yes | The Outcome lifts the refusal of a section's other AS number, but P4's text, its decisions row and Open point 2 still say "refuse" and "the shared process's" (C2). C1 |
| P5 | accept with conditions | yes | Untouched by the delta; C1 (carried from be08aeb) |

Scope: the delta from be08aeb touches one file, the proposal. It contains these changes:
- the Status set to `accepted with conditions` (`pr-head/docs/proposals/2026-12-25-routing-processes.md:9`), one of the README's statuses;
- the fold-back of the third review's two notes, at `:195-196` and `:446-447`;
- "Accepted as recommended by the maintainer on 2026-12-26" added to Open points (`:994`);
- a new **Outcome** section (`:1085-1098`);
- a records-only response pointing to the review at f58222c, appended to the review history (`:1339-1343`);
- the third review appended verbatim (`:1527` onward).

The delta adds no protocol member, signature or placement, so no item escalates to a full review. The final-round checks:
- **Each final-round condition is answered.** C1 is carried to the `feat:` PR (`:1076`, and every Outcome row).
- **The Outcome gives each item a decision and a date.** P1 to P5 are each `accepted with conditions`, dated 2026-12-26 (`:1092-1096`). That matches the third review's table, and no item is raised above its review decision.
- **The revisions add no new design.** This holds except for the last sentence of the P4 row (`:1095`). See questions 1 and 12.

### 0. Neutrality

Met. The changed hunks name products only inside P2's Neutrality evidence (`:446-447`). The Outcome rows say "the family that reads the instance of a neighbour and cannot write it" (`:1095`), with no product name.

### 1. Recorded decisions

P4, Outcome (`:1095`): "The refusal of another AS number for a section is lifted on a family where a page or a device check shows a number per instance." The rest of the document still states the refusal with no such exception:
- the `set_bgp_config` docstring text: "``as_number`` in a section's record is the shared process's. A write with another number is refused per value" (`:583-584`);
- the "Decisions reopened" row, which justifies this exception to the driver rules by "a section's write would renumber every instance" (`:948`);
- Open point 2, whose accepted recommendation is "refuse" (`:999-1000`);
- the device check "whether Arista accepts an AS number per VRF" (`:637`), which says nothing about what follows if Arista does.

The lifting itself is reasonable. Where each instance holds its own number, the ground in `:948` no longer applies, and the accepted driver rules (write the named object) take over. But this is new, unreviewed text in the Outcome, and it contradicts the item text that the `feat:` PR copies into the docstring. Open point 4 is the precedent for doing this properly: its conditional lifting sits in the body (`:1005-1006`), where it was reviewed. See C2.

### 7. One consumer, and why now

Unchanged from be08aeb. The substitute accepted is the neutrality evidence across the reviewed lists. The corpus counts are unchanged because the delta moves no family. C1 still binds the companion implementations: the plugin driver shape and the acknowledgement rules (`:915-921`).

### 8. Every write verifiable

There is no new write member.
- **P1 (`:195-197`).** The N1 fold-back adds a refusal: a V3 write or removal that could only be sent by removing an OSPFv3 part whose address family is unstated is refused per value, and nothing is sent. A refusal needs no paired read.
- **P4 (`:1095`).** Lifting the AS-number refusal would make `set_bgp_config(…, vrf=…)` write a section's `as_number`. `get_bgp_config(vrf=…)` would show it, but only once P4 says what that field holds on such a family (question 12, C2).

### 9. Precise types

No type changes in the delta.

### 10. Proportionality

No typing or contract change in the delta, so every row is `yes`.

### 11. Method grain

No member added or changed. The P4 sentence, once moved into the item (C2), would turn a refusal into a write of the section's own number. On a family whose sections each hold their own number, that write touches no shared concern, so nothing needs splitting.

### 12. Unambiguous members

- **(a) Values, P4 `as_number` in a section's record.** Finding. The item text says this field "is the shared process's" (`:583`). The Outcome expects a family where each instance has its own number (`:1095`). On that family the field would hold the instance's number while the docstring says it holds the process's, and the driver would have to decide which. The fix is to state both meanings in P4: the shared process's number where the device has one number, the instance's own where a page or a device check shows one per instance, with a write of another number refused only in the first case. Alternatively, delete the sentence from the Outcome. See C2.
- **(g) Partial reads, P2 Meraki MX (`:446-447`).** Improved. The driver's docstring now says that the listing names instances the read refuses, so a caller can see the difference.
- **P1 `UNSTATED` write rule (`:195`).** No finding. A part with an unstated family no longer has to be guessed to be IPv6 unicast or not: any write that would remove it is refused.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | It binds the `feat:` PR, as the response says (`pr-head/docs/proposals/2026-12-25-routing-processes.md:1076`) and as every Outcome row repeats (`:1092-1096`). The text is at `:915-921` |

### Conditions

- C1 [was C1] (all): Before the `feat:` PR merges, every reference driver implements the following, or the refusal per value or per member that the item states:
  - the signatures and the listings;
  - P1's version and address-family rules, `OspfAddressFamily.UNSTATED` included, with the refusal at `:195-197`;
  - single-selection reads (P3);
  - the P5 members;
  - the Meraki MX refusals of P4.

  Each refusal is stated in the driver's docstring and listed in the PR. Each driver keeps the plugin driver shape and acknowledges every call:
  - it checks the device's immediate response and raises on a rejection;
  - it requires a published positive acknowledgement;
  - it reads no state back after a write.

  The instance lookup that raises `KeyError` happens before the write, never as a read-back.
- C2 (P4): Make the Outcome and P4's text agree on a section's AS number. Do one of the following:
  - **Delete** the last sentence of the P4 Outcome row (`:1095`). The refusal can be lifted later, in a delta, once the device check at `:637` is answered.
  - **Move** it into P4 and state it there:
    - in the `as_number` bullet (`:583-584`): the field is the shared process's number where the device holds one number, and the instance's own where a page or a device check shows one per instance; another number is refused only in the first case;
    - in the device check at `:637`: what the answer lifts, as Open point 4 does (`:1005-1006`);
    - in the "Decisions reopened" row (`:948`) and Open point 2 (`:999-1000`): that the exception applies only where the device holds one number.

### Notes

- N1 (records): The response added at `:1339-1343` points to the review at f58222c. It sits between two responses dated 2026-12-25 without saying which commit each reviewed, so the order of the history is hard to follow. A commit hash in each response heading, or a one-line index above the first response, would make it clear. Records only.

---

## Design delta (2026-12-26)

Where the implementation states something the accepted text does not, or states otherwise. The driver rules
(`docs/proposals/2026-12-24-driver-rules.md`) landed after the items were written; each line gives the reading they
lead to.

- P1, P2, the two listings: the whole docstrings gain one paragraph. A process of another virtual device or logical
  system, which no `vrf` names, is left out ("Out of scope", the last bullets), and so is one whose holding is not
  established (Open points 6 and 7). Where the list would be empty and the management interface shows a process left
  out, the listing raises the no-acknowledgement error naming it. The accepted text says "An empty list means the
  device holds no OSPF process", which would be false there. Where the interface does not show the process, an empty
  list does not rule one out, and the docstring says so.
- P1, P2, the configuration reads: a held process of the selected key in a form the driver cannot read makes the read
  raise, never return `None`, and `None` on the write removes it or fails naming it. The accepted text has the read's
  half in its table of errors only.
- P5, `Ospf.set_ospf_config`: the sentence quoted for removal had already been replaced by the driver rules (the
  write was sent whether or not the other protocol's process was held). The text that replaces it is the accepted one.
- P4 (and P1), `docs/archetypes/README.md`: "Shared-object scope" named "the only two exceptions", which the
  accepted refusals contradict. It gains one, for a routing process that serves several instances or address
  families. It names both members and every case: the removal of a shared BGP process or a new AS number by
  rebuilding it, a whole neighbour list, a section without a process, a section's AS number, and an OSPFv3 part for
  another address family. The rule no longer states how many exceptions there are. The same document's "A change of
  kind" loses its example of an OSPFv2 and an OSPFv3 process, as "Decisions reopened" has it.
- P1, `get_ospf_config` without `version`: "Where the only process held is one the driver or this contract cannot
  read" could mean held by the device. It now says "held for that instance", as "Settled with the maintainer",
  point 2, has it: with processes only in other instances the read returns `None`.
- P1, P2, the configuration reads and writes: one sentence states their reach, which the text accepted with the
  driver rules (PR #141) said of the reads. They answer for the selected instance of the virtual device the driver
  manages. A process of another virtual device or logical system is neither reported nor removed, and where the
  management interface does not show it, neither `None` nor a removal that returns rules one out. `GAPS.md` and the
  changelog say the same.
- P2, P4, `Bgp.set_bgp_config`: on a family that can hold several shared processes, a configuration for an instance
  that none of two held processes has a section for raises the no-acknowledgement error naming both. The accepted
  text has no case for it.
- P2, `Bgp.get_configured_bgp_router_id`: that a section reads `None` where it inherits the process's ID stood in
  the prose of P5 only, and is now in the docstring.
- Release and migration, "results that change": three more results of released calls follow from the items and are
  in no row. Two held processes of one key raise, on the configuration, neighbour and route calls. A new AS number
  or a changed neighbour list is refused where it could only be sent over the section of an instance. An OSPFv3
  write is refused where it could only be sent by removing the part for another address family. The changelog names
  them, with the way out.
- P1, "Affected": `devices/switch.py` does change, by one docstring sentence of `L3Switch`. "Scope is the default
  VRF" was no longer true of `Ospf`.

## Design delta (2026-12-27)

Changes that follow from the first two reviews of the `feat:` PR (PR #143). The maintainer accepted the first three on
2026-12-27; the fourth corrects counts, and the others follow from the second review. The last
point states an acceptance of its own.

- P2, `Bgp.set_bgp_config`, a family with a process of its own for each instance (code review C1, proposal review C1):
  removing the main table's process, and a new AS number, are sent also while another instance holds a process, as the
  accepted text has it ("each is written and removed alone"). One family's documentation says of the command-line form
  that it removes every BGP configuration, and does not say what the management interface the driver uses does. That
  is a documented form with an open effect, which "Refusal grounds" sends: the driver uses the form that names the
  main table's process alone, states what the page says, and lists the device check. An earlier state of the pull
  request refused both. The docstring adds one refusal, of a number and not of a reach: where a device takes one AS
  number for all its processes, another number than the others' would not read back.
- P1, `OspfAddressFamily` (proposal review C2): the enum gains `NONE`, "the process holds no address family". The
  accepted text has no case for an OSPFv3 process held without one, and an earlier state of the pull request listed it
  as `UNSTATED`. `UNSTATED` keeps its one meaning, that the device does not say which. Whether a device keeps such a
  process is a device check.
- P1, `Ospf.set_ospf_config` (code review N2): an OSPFv3 process with no address family answers to no key, and a
  removal leaves it. A configuration for `V3`, where no process answers to the key and the instance holds one such
  process, fills it: it adds the IPv6 unicast address family. That takes nothing from anyone, and what a device does
  with such a process is an open effect, which "Refusal grounds" sends with a device check. Two that could take it
  raise the no-acknowledgement error naming both ("Ambiguous object"). Of the 4 families whose driver can list one,
  2 fill it; on 1 the driver's form for IPv6 does not enter it, so the write creates a process beside it and the
  device's answer is the outcome; 1 refuses `V3` whole. The changelog names the case.
- P1 to P5, "How each reference driver takes the arguments": the driver of one router family counted as refusing a
  `vrf` takes it, since a page that lists the instances held was found. So 12 of the 15 `Ospf` drivers and 12 of the 18
  `Bgp` drivers take a `vrf`, 7 of the 8 router families among them. The design documents carry the new counts.
- P1, `Ospf.list_ospf_processes` (second code review, C1): the accepted text says that no other member reaches an
  OSPFv3 entry whose `address_family` is not `IPV6_UNICAST`. That is no longer true of `NONE`, which a configuration
  for `V3` fills. The docstring names both values, and `set_ospf_config` says that `None` then removes the filled
  process whole.
- P2, `Bgp.set_bgp_config` (second proposal review, C1): the refusal of another AS number, in the first point above,
  now names its way out: write the number the others hold, or remove their processes first. The changelog and the
  BGP design document name the case.
- P1, P2, what the listings leave out (second proposal review, N1): `GAPS.md` no longer counts a BGP process of an
  instance the driver is not bound to, since the two drivers it stood for list every process, and
  `list_bgp_processes` drops the clause. The entry gains two cases, dated 2026-12-27: a process of a logical system
  on 1 switch family, and the OSPF settings of another instance on 1 other switch family. The maintainer accepted both
  on 2026-12-27, on the terms of the cases accepted on 2026-12-26.
- P4, `Bgp.set_bgp_config`, a family that holds the instance on each neighbour (found by the review of the reference
  drivers): on 1 such family a redistribution names its instance too, so the section is the neighbours and the
  redistributions of that instance. It is held while there is one of either, and `None` removes both. A configuration
  without a neighbour is refused only while no redistribution of the instance is held.
