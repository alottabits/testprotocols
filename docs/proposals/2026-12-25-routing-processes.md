# Proposal: name the OSPF or BGP process a call is about

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `routing-processes` — maintainer-originated: a test says which OSPF or BGP process it reads or writes, and sees which ones the device holds, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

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
| P1 | `Ospf`: a listing, and `vrf` and `version` on the configuration pair | extend |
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

- **Item**: P1, capability protocol `Ospf` (`ospf.py`), and the new model `OspfProcess`.
- **Need**: a test on a device with IPv4 and IPv6 routing reads and writes both OSPF processes; a test of a
  VRF reads the process of that VRF. What was checked, and why it fails:
  - `OspfConfig.version` says which version a record describes. A read has no way to ask for one, and
    `set_ospf_config(None)` carries no record at all.
  - `RouteEntry.vrf`, `StaticRoute.vrf`, `ProbeConfig.vrf` and `NetworkProbe.icmp_can_reach(vrf=)` name an
    instance, but none reaches OSPF.
  - No member of any capability lists the processes held.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class OspfProcess:                      # models/switch_routing.py
      vrf: str | None
      version: OspfVersion
      device_id: str | None


  class Ospf(Protocol):
      def list_ospf_processes(self) -> list[OspfProcess]: ...

      def get_ospf_config(
          self, *, vrf: str | None = None, version: OspfVersion | None = None
      ) -> OspfConfig | None: ...

      def set_ospf_config(
          self,
          config: OspfConfig | None,
          *,
          vrf: str | None = None,
          version: OspfVersion | None = None,
      ) -> None: ...
  ```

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
  > *version* ``None`` on a read means the OSPFv2 process of the instance where one is held, and otherwise
  > the OSPFv3 one, on every family. A version the family does not read is refused per value where the
  > caller names it. Where the caller names none and the only process held is one the driver cannot read, the
  > read raises the no-acknowledgement error naming it, never ``None``.
  >
  > Where the device holds two processes of one ``(vrf, version)``, ``list_ospf_processes`` lists both, and
  > every read of that key raises the no-acknowledgement error naming both by ``device_id``.

  *`list_ospf_processes`, whole docstring:*

  > Return every OSPF process the device holds, switched off or not, in no particular order.
  >
  > One entry per ``(vrf, version)`` and process: two processes of one key are two entries. Where one device
  > process serves several instances, each instance is an entry, with the same ``device_id``. The listing does
  > not raise because a process holds something ``OspfConfig`` cannot state. An empty list means the device
  > holds no OSPF process.

  *`OspfProcess`, docstring:*

  > One OSPF process the device holds, identified by ``(vrf, version)``.
  >
  > ``vrf`` is the routing instance it serves, ``None`` the main table. ``device_id`` is the ID or name the
  > device gives the process, as the device writes it: a label for messages and reports. ``None`` means that
  > the family gives its processes none.

  *`get_ospf_config`: the first sentence is replaced by*

  > Return the configuration of one OSPF process, selected by *vrf* and *version*; ``None`` where the device
  > holds no such process. Processes of other instances and of the other version do not change the answer;
  > ``list_ospf_processes`` shows them.

  *`set_ospf_config`: the summary line and the sentence "``set_ospf_config(None)`` removes the process; on a
  device that holds none it sends nothing." are replaced by*

  > Write *config* to the OSPF process of *vrf* and ``config.version``; ``None`` removes a process.
  >
  > Only that process is written. A held process of the other version, or of another instance, stays as it is:
  > writing an OSPFv3 configuration leaves a held OSPFv2 process alone, and ``get_ospf_config(version=
  > OspfVersion.V3)`` reads the written one back. *version* may be left out when *config* is given; one that
  > differs from ``config.version`` is a ``ValueError``.
  >
  > ``set_ospf_config(None)`` removes the process of *vrf* and *version*, and every one where two answer to
  > that key. Where none is held it sends nothing, also when the device holds processes of other instances.
  > Where one device process serves several instances, only this instance's part of it is removed.
  > With *version* left out it removes the version the instance holds; where it holds both, the call is
  > refused (``NotSupportedError``), naming *version*, and nothing is sent. A configuration for a key two
  > held processes answer to raises the no-acknowledgement error, naming both, and nothing is sent.
  >
  > A new process gets the family's usual process number where that is free, and otherwise the lowest free
  > one; the driver's docstring states it. A held process is found by its instance and version, not by its
  > number.

  *Same function:* "Written on a device with no process, it creates the process switched off." becomes "Written
  where the instance holds no process of that version, it creates the process switched off."

  *`OspfConfig`:* "a device with no OSPF process reads ``None`` from ``Ospf.get_ospf_config``, and
  ``Ospf.set_ospf_config(None)`` removes it." becomes "``Ospf.get_ospf_config`` reads ``None`` where the
  device holds no process of the instance and version selected, and ``Ospf.set_ospf_config(None)`` removes
  one. The instance is an argument of both, not a field." *router_id* is that process's own configured ID.

  *`models/switch_routing.py`, module docstring:* "Scope is the **default VRF** — multi-VRF is deferred
  (GAPS.md)." becomes "``RoutedInterface`` does not name a VRF (GAPS.md); an OSPF process is selected by one
  (``ospf.Ospf``)."

  **Errors** (driver rules, P7):

  | The case | The error |
  | --- | --- |
  | `vrf=""`; `version` differs from `config.version` | `ValueError` |
  | The family's own name for the main table; an instance or version this family or driver cannot reach; `None` over both versions with no `version` | `NotSupportedError` |
  | An instance the device does not hold | `KeyError` |
  | Two processes of the key, on a read or on a write of a configuration; a held process the read cannot state | the no-acknowledgement error |

  **Alternatives.** (a) Select by the device's process ID: seven of the reviewed families have no such name,
  and a section of a shared BGP process has none either. (b) A `vrf` field in the record with a list
  read, as `StaticRoute` has: one process the record cannot state would
  then make the whole list raise and hide the others, and the
  neighbour reads would need the arguments anyway.
- **Mechanism**: `extend`
  No lower rung fits. A driver cannot tell which process the caller means, and a defaulted field on
  `OspfConfig` does not reach a read, `None` or the neighbours. No new capability is needed: `Ospf` owns the
  concern.
- **Placement**: promote. `testprotocols`; the L3 switch and managed router archetypes compose the capability.
- **Affected**: `Ospf`, `OspfConfig`, `OspfVersion` (used as an argument); `devices/switch.py` and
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

  *The OSPFv3 address family* ("Out of scope") is documented on SR OS, IOS XE and AOS-CX.

  *Not established (device checks):* the form that removes the main table's process on OneOS6; how many
  instance tags CX 6300 accepts under one VRF; what EX4400 answers when only a routing instance holds OSPF.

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
  | | Meraki MX | a `vrf` on each neighbour |
  | | Prisma SD-WAN | a VRF context on each peer; router IDs per VRF |
  | No instance scope | FortiOS, FortiGate, FortiSwitch 400 | `config vrf` in FortiOS `router bgp` is a route-leaking table; none found on FortiSwitch |

  Sources: the vendors' BGP command references and API descriptions of the products named in P1, with the
  SR OS MD-CLI Command Reference, the Prisma SD-WAN API and the VeloCloud API Developer Guide. The Catalyst
  SD-WAN row rests on its API path and on the reference driver.

  *How each reference driver takes `vrf`.* 12 of the 18 can take it: IOS XE, Catalyst 9300, VRP, Comware, Junos,
  EX4400, OneOS6, SR OS, Arista 720XP, CX 6300, Meraki MX and Prisma SD-WAN. That is 6 of the 8 managed
  routers, with all three trigger families. RouterOS refuses it for now, as in P1. Catalyst SD-WAN and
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
          self, *, vrf: str | None = None, version: OspfVersion | None = None
      ) -> str | None: ...
      def get_ospf_neighbors(
          self, *, vrf: str | None = None, version: OspfVersion | None = None
      ) -> list[OspfNeighborStatus]: ...


  class Bgp(Protocol):
      def get_bgp_router_id(self, *, vrf: str | None = None) -> str | None: ...
      def get_bgp_neighbors(self, *, vrf: str | None = None) -> list[BgpPeerStatus]: ...
      def get_learned_routes(self, *, vrf: str | None = None) -> list[RouteEntry]: ...


  class BgpWhiteBox(Bgp, Protocol):
      def reset_session(self, peer: str, *, vrf: str | None = None) -> None: ...
  ```

  The selection and its errors are those of P1 and P2. A read never mixes two selections. A driver whose
  device command prints several processes keeps the rows of the one selected. Where it cannot attribute a row,
  it asks the device for that process alone, or refuses the member per value; it does not return the mix.

  *`get_ospf_router_id`:* "``None`` where no OSPF process runs." becomes "*vrf* and *version* select the
  process, as for ``get_ospf_config``; ``None`` where no such process runs."

  *`get_ospf_neighbors`:* the first sentence becomes

  > Return the state of every OSPF neighbour of one process (operational read).
  >
  > *vrf* and *version* select the process, as for ``get_ospf_config``; neighbours of other processes are
  > never in the list. An empty list means the device reports no neighbour for that selection.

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
  session, and `BgpPeerStatus.uptime_seconds` restarting confirms the reset where the family prints it.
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
  >   not on the section's.
  > - Where the device holds the instance on each neighbour, the section is the neighbours of that instance: it
  >   is held while there is one, and ``None`` removes them. A configuration with no neighbour would read back
  >   ``None``, so it is refused per value. A field the section has no setting for reads empty, and a value for
  >   it is refused per value.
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
  - *The instance is on the neighbour:* Meraki MX, "VRF ID for the eBGP neighbor. Use 0 for the default VRF.";
    Prisma SD-WAN, a VRF context ID on each peer.
  - *Never removed:* Prisma SD-WAN has no removal form for its BGP configuration, so `None` without `vrf` stays
    refused there on the ground it has today.
  - Not affected: the 8 families with a process per instance, and FortiOS, FortiGate and FortiSwitch 400.

  *Not established (device checks):* whether Arista accepts an AS number per VRF; whether a section has a switch
  of its own on each of the five command-line families.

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
  > (``get_configured_bgp_router_id`` ``None``, ``OspfConfig.router_id`` ``""``), so this member is where the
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
  field reads ``""`` and any other value is refused per value, naming ``Bgp.set_device_router_id``." The sentence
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
- **Another home for the device-wide router ID.** The pair sits on `Bgp`. The trigger in `GAPS.md` (2026-12-13) stays:
  a family that composes `Ospf` without `Bgp` and whose pages show the setting.
- **A router ID chosen by a rule.** Some families can pick one automatically or by a named entry. No member writes that.
- **The VRF of an interface.** `RoutedInterface` does not say which instance an interface is in, so a test
  knows this from its own design. The `GAPS.md` entry stays open for it.
- **`RoutingRead`, `StaticRoutes`, `GatewayRedundancy`.** The first two already tag or take the instance. A
  redundancy group's key names an interface.
- **Creating an instance.** No member does.
- **The OSPFv3 address family** (IPv4 or IPv6) as a third part of the key. Three operating systems
  document it; no known test needs it.
- **Logical systems and virtual domains.** They are another device context, not a routing instance.
- **OSPFv3 where a driver refuses it today.** It stays refused.

## Release and migration

**When.** All in 0.14.0, after the driver rules. 0.14.0 already gives `None` its meaning and adds mandatory
members to both protocols, so driver authors adapt once.

**Tests written for 0.13.0: signatures.** Nothing breaks. Every new argument is keyword-only and has a default.

**Tests written for 0.13.0: results that change**, at once and without a period. The old and the new behaviour
cannot both stand behind one call, or the old result was silently wrong ("Change at once", driver rules P1).

| What changes | Migration |
| --- | --- |
| Writing an OSPFv3 configuration leaves a held OSPFv2 process alone. 0.13.0 said "Replace the OSPF configuration." | A test that relied on the replacement removes the other version itself: `set_ospf_config(None, version=OspfVersion.V2)` |
| With both versions held, a plain read returns OSPFv2 on every family | A test that wants OSPFv3 asks: `get_ospf_config(version=OspfVersion.V3)` |
| On a family whose OSPF has no router ID of its own, `OspfConfig.router_id` reads `""` and a value is refused. A driver could only report and write the device's ID there | Read and write it with `get_device_router_id()` and `set_device_router_id()` |
| Neighbours, learned routes and BGP configuration no longer include another instance's | Ask for that instance: `get_bgp_neighbors(vrf="blue")` |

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
assert device.ospf.get_ospf_config().router_id == ""                 # OSPF holds none of its own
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

def get_bgp_config(self, *, vrf: str | None = None) -> BgpConfig | None:
    if vrf is not None:
        raise NotSupportedError(f"BGP process of vrf {vrf!r}")
    ...
```

**Reference drivers.** Before the `feat:` PR merges, every reference driver has the signatures, the listing, the
version rule of P1, reads that keep to one selection (P3), and the router ID members of P5. A driver may
refuse a non-`None` `vrf` per value for now, and its docstring says so; the pull request lists those
drivers. Lifting such a refusal later breaks nobody. The estimate is that all 20 drivers that implement `Ospf` or `Bgp` are touched. Most
work falls to the families on which one OSPFv3 process and one BGP process each serve several instances.

**Records the `feat:` PR updates.** `GAPS.md` 2026-06-14 (`Vrf`): closed for `Ospf` and `Bgp`, and for
`RoutingRead`, whose entries are tagged; it stays open for `RoutedInterfaces`. The BGP, L3 switch and managed
router design documents, where they state the default-VRF scope and where they describe the shared router ID and the
read without a write (M105). `GAPS.md` 2026-12-13: the device-wide read gains its write. In the entry the driver rules
add on settings two functions reach, the router ID is closed.

## Decisions reopened

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| Multi-VRF waits for a VRF-capable driver and a test that asserts segmentation | `GAPS.md`, 2026-06-14; `docs/architecture/l3-switch-protocol-design.md`, "Scope — default VRF only"; `docs/architecture/managed-router-protocol-design.md`, "The per-VRF read and the pre-designed VRF shape" and M42; left standing by `docs/proposals/2026-12-02-harmonisation.md` | P1, P2 | The first half of the trigger is met. The test has not come. The ground is new: 0.14.0 fixes what `None` means, and drivers answer one state differently |
| The pre-designed shape: a `vrf` field on the `Ospf` model, and a selector on the reads | `GAPS.md`, 2026-06-14, *Design notes* | P1 | `None` and the operational reads carry no record, so a field cannot select for them. One argument serves all |
| `None` means that the device holds no OSPF or BGP process | `docs/proposals/2026-12-11-reversible-writes.md`, P7 (unreleased) | P1, P2 | With several processes the sentence is false for a device that runs one elsewhere. The listing answers the wider question |
| An OSPFv2 and an OSPFv3 process are an example of a change of kind: the write removes the old one | `docs/proposals/2026-12-24-driver-rules.md`, P1, item 4 | P1 | They are two processes, and a dual-stack device runs both. The rule stays; the example goes, and the DHCP pool and relay remain |
| What happens outside the named object is no ground to refuse, and a shared setting is written | the same, P1, items 3 and 5 | P4 | Two named exceptions. Removing a shared process destroys sections. The AS number of a section belongs to the process, which has its own write; a section's write would renumber every instance |
| What the caller can choose is a required parameter with no default, and nothing is picked | `docs/proposals/README.md`, question 12, *Ask or tag* and *Identity* | P1, P3 | Released calls name no version, and a required one would break each of them. The default is one fixed rule on every family, `OspfConfig.version` shows the result, and the listing shows whether there was a choice. A removal is not defaulted: with both held it is refused |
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
   and 12 can take `vrf`. 6 of 18 can read the device-wide router ID, and 5 can write it.
8. **Every write verifiable.** Each write is read back with the same `vrf` and `version`; `set_device_router_id` by
   `get_device_router_id`. The listing shows a
   removal. `reset_session` is a lever, confirmed by the neighbour read (P3). The outcome of a rejected step is
   unchanged and is about the selected process.
9. **Precise types.** `OspfVersion` is the released enum. `vrf` and `device_id` are open names. "None" is never an
   empty string.
10. **Proportionality.** Two small records, two listings, one writer, and one or two arguments per member. No
    runtime code in `testprotocols`.
11. **Method grain.** Each write now touches one process, where an OSPFv3 write could mean two. P4 keeps the
    shared process and its sections apart. P5 leaves one writer for the router ID (*Orthogonal*).
12. **Unambiguous members.** *Identity:* the key is the instance, and for OSPF the version. It is not unique on
    every family, so two held processes of one key are both listed, and nothing is picked. *Partial reads:* the
    listing shows what a read leaves out. *Values:* `None` means no such process.
    *One meaning:* a protocol's router ID is its own on every family (P5).

## Open points

Each has a recommendation, which the text above follows.

1. **`None` with both OSPF versions held and no `version`.** A read takes OSPFv2. Should the removal do the same?
   *Recommendation:* no, refuse it. A plain read would report OSPFv3 afterwards, so the removal would not read
   back, and a removal is the wrong place for a default.
2. **Neighbours when two processes share one key.** The configuration read raises. The neighbour reads could
   return both processes' neighbours. *Recommendation:* raise as well, so that one selection has one answer.
3. **The AS number of a section.** Refuse another number, or write the shared one, as the driver rules do for a
   shared setting? *Recommendation:* refuse. It would renumber every instance through a call that names one.
4. **A new AS number for the main table while sections are held**, on a family that must rebuild the process.
   *Recommendation:* refuse, naming the instances, on the ground of the removal.
5. **Families that hold the instance on the neighbour** (P4). Is a section without a
   neighbour a section? *Recommendation:* no, as P4 states. A device check confirms what is held after the last
   neighbour of an instance is removed.
6. **`device_id` for BGP where the device tells processes apart by AS number.** *Recommendation:* the number as
   text. Otherwise the error for two processes of one VRF could not name them.
7. **Listing an OSPFv3 process on a family whose driver refuses OSPFv3.** Three drivers do (P1,
   evidence). *Recommendation:* list it where a page shows how it is held, which is so on two. On the third it
   is not established; until then the driver's docstring states what the listing leaves out.
8. **Drivers bound to one instance that is not the main table.** Two appliance drivers are (P2,
   evidence). *Recommendation:* the bound one stays `vrf=None`, stated in the docstring, and the
   listing names the others where the plane shows them. Whether it does was not checked.
9. **How much `vrf` support the release needs.** *Recommendation:* the meanings and the listing on every
   reference driver, and `vrf` on as many as time allows. A refusal is visible the first time a test runs, and
   lifting it breaks nobody.
10. **A protocol router ID that equals the shared one**, written on a family whose protocols have none of their own.
    A record saved earlier can hold it. *Recommendation:* refuse it like any other value. Accepting it would keep the
    old meaning alive in one case.
11. **The device-wide write on the family where the setting is an entry the device itself created** (P5, evidence).
    *Recommendation:* refuse the write until a page or a device check shows it, and keep the read.
12. **`vrf` on the switch that shares its operating system with a router family** (P5, evidence). *Recommendation:*
    accept the page of the same operating system, with a device check.

## Settled with the maintainer (2026-12-25)

1. Writing an OSPFv3 configuration leaves a held OSPFv2 process alone.
2. With processes only in other instances, a read without `vrf` returns `None`, and writing `None` sends nothing.
3. With both versions held and none named, OSPFv2 is read, on every family.
4. On a family with one BGP process for all instances, removing the main table's process is refused while sections
   are held, and a section is refused while no process is held.
5. Two processes of one instance and version are both listed, and the configuration read raises naming both.
6. The device-wide router ID has one writer, `set_device_router_id`.
7. Where the device holds only that ID, the protocol members read none of their own and refuse a value, naming the new
   member.
8. Both members of the device-wide pair take `vrf`.
