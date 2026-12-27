# Proposal: show every probe, and every static route of an appliance

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `probes-and-routes-shown` — maintainer-originated: a test sees every ICMP-echo probe and every static route the device holds, whoever made it and whichever network it is in, before 0.14.0 |
| Round | 2 |
| Status | `under review` |

## Summary

Two list reads leave objects out today, and their docstrings say so "for now":

- `ReachabilityProbe.list_probes` leaves out a probe that somebody else made, on seven router families. The record has
  one name; the device names a probe by two parts, by a number, or not at all.
- `StaticRoutes.list_static_routes` leaves out a route of another service network, on two appliance families. On a
  third, one such route makes the whole list raise. So does a next hop learned by DHCP or PPP, on nine families, and a
  next hop in another part of the device, on seven.

| Item | Subject | In 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | `list_probes` returns the key of every probe; the members select by it; `ProbeConfig` gains `owner`, `probe_id`, `source_interface`, `echo_count` | no | extend |
| P2 | `StaticRoute` gains `probe_owner` and `probe_id`; what a tracking object is to a route | the record, not its `probe` | defaulted field |
| P3 | `list_static_routes` reports the routes of every service network | yes | driver-only, with a docstring change |
| P4 | `StaticRoute` gains `gateway_learned`, a part of its key; `remove_static_route` takes it | yes, without the field | extend |
| P5 | `StaticRoute` gains `gateway_vrf`, a part of its key; `remove_static_route` takes it | yes, without the field | extend |

**What is decided.** The maintainer decided on 2026-12-27 that these needs are solved before 0.14.0, and answered every
choice of this proposal; the answers are listed at the end. The texts, names and forms below are proposed. P2 needs
P1; P5 completes the key that P4 extends; P3 stands alone.

**What it rests on.** `docs/proposals/2026-12-17-static-route-base-fields.md` (`StaticRoute.vrf`),
`docs/proposals/2026-12-18-own-state-per-object.md` and `docs/proposals/2026-12-25-probe-schedule.md` (`enabled`,
`schedule`). The README paragraph "One meaning of `vrf`" of `docs/proposals/2026-12-27-every-rule-shown.md`, P1, holds
the text on `vrf`, on `None`, and on an instance that is unknown, has no name or shares its name.

**Order.** P3 and P5 are accepted only together with that P1 of `every-rule-shown`, and their `feat:` PR follows that
item's. It replaces, in `StaticRoute.vrf`, "A family that numbers its instances reports instance 0 as ``None``" by "A
family that numbers its instances reports instance 0 as ``None``, unless ``None`` is another instance there; instance 0
then reads ``"0"``, and is written so."

## Items

### P1 — capability protocol `ReachabilityProbe` and model `ProbeConfig`: every probe, by the device's own key

- **Item**: P1, capability protocol `ReachabilityProbe`, model `ProbeConfig`, new model `ProbeKey`, new enum `EchoCount`.
- **Need**: an operator has a probe `noc` / `wan-check` on the router. A test asks "which probes run here?", and the
  list is empty. The test then concludes that nothing watches the uplink, or that its own clean-up worked. Checked,
  and why each fails: a driver cannot show the probe, since the record has no place for the owner or for a probe
  without a name; `RoutingRead` shows only the route a probe acts on; `NetworkProbe` runs a test of its own and lists
  none.
- **Proposed design**:

  ```python
  @dataclass(frozen=True)
  class ProbeConfig:                      # models/router.py; the other fields are unchanged
      name: str | None                    # was: str
      # ...
      _: KW_ONLY
      owner: str | None = None
      probe_id: str | None = None
      source_interface: str | None = None
      echo_count: int | EchoCount | None = None  # ICMP echoes per run, 1 or more

  class EchoCount(Enum):                  # models/router.py; plain, like LocalAccounts
      UNSTATED = "unstated"               # the probe holds none and the documentation states no default

  @dataclass(frozen=True, kw_only=True)
  class ProbeKey:                         # models/router.py
      name: str | None
      owner: str | None
      probe_id: str | None

  class ReachabilityProbe(Protocol):      # set_probe is unchanged
      def list_probes(self) -> list[ProbeKey]: ...                  # was: list[ProbeConfig]
      def get_probe(
          self, name: str | None = None, *, owner: str | None = None, probe_id: str | None = None
      ) -> ProbeConfig: ...
      # remove_probe (-> None) and get_probe_state (-> ProbeState) take the same three arguments
  ```

  *Docstring of `ProbeConfig`*, **replacing** "*name* is the key." and the sentence that neither field is part of the
  key:

  > On a family that names its probes the key is ``(owner, name)``. On a family that numbers them the key is
  > ``probe_id``, and ``name`` is a label. ``name`` is ``None`` where the device holds no name for the probe.
  > ``owner`` is the first part of a two-part name. ``None``: no owner other than the driver's is part of the key. It
  > does not say who made the probe. The driver's docstring names its own owner; that name as a value is refused per
  > value, the message pointing to ``None``. A family without such a part refuses every other value than ``None``. A
  > free text that the device calls "owner" is not this field, and the driver's docstring says that it is not
  > reported. ``probe_id`` is the identifier the device keeps the probe under, where that is not its name; ``None``
  > where the name is the key. A family without one refuses any other value. ``source_interface`` is the interface
  > whose address the probe sends from. ``None``: the probe names none, on a read and on a write. It is not the egress
  > interface that ``set_probe`` derives from the route to the target; that one is not read here. A family whose probe
  > holds either ``source`` or ``source_interface``, but not both at once, refuses both together. ``echo_count`` is
  > the number of echoes in one run. A read gives the number held, or the default the family's documentation states;
  > ``EchoCount.UNSTATED`` where the probe holds none and the documentation states no default; ``None`` only where the
  > family, or the probe's type, has no such setting. ``None`` on a write makes no statement: a held probe keeps its
  > number, and a new one gets the number the driver's docstring names. ``UNSTATED`` on a write leaves the probe
  > without a number of its own, a held one included; a family whose read never gives it refuses it per value. A
  > family without the setting refuses both. An *owner*, *probe_id* or *source_interface* that is empty, blank or
  > contains a line break, an *owner* without a *name*, and an *echo_count* below 1 are caller errors
  > (``ValueError``).

  *Docstring of `ProbeKey`*, **new**:

  > The key of one probe, in the fields of ``ProbeConfig``. ``probe_id`` is ``None``, never a copy of the name, where
  > the name is the key: select by ``probe_id`` where it is given, else by ``name`` and ``owner``.

  *Module docstring*, **added** in the place of "keyed by name":

  > *Which probe ``get_probe``, ``remove_probe`` and ``get_probe_state`` are about.* Exactly one of ``name`` and
  > ``probe_id`` is given, and ``owner`` only with ``name`` (``ValueError`` otherwise). No probe answers:
  > ``KeyError``. Two or more probes hold the name as a label: refused per value, naming their identifiers, and
  > nothing is changed.

  *Docstring of `list_probes`*, **replacing** the whole text; the paragraph on schedules moves to `get_probe`:

  > Return the key of every ICMP-echo probe the device holds, whoever made it, with or without a name, running or not;
  > ``[]`` = none. The listing does not raise because a probe holds something ``ProbeConfig`` cannot state:
  > ``get_probe`` of that probe raises, naming it. It raises only where a probe's key cannot be stated, or where the
  > driver cannot tell whether an entry is an ICMP-echo probe.

  *Docstring of `set_probe`*, **replacing** the sentence on families that number their probes:

  > With a ``name``, the probe of that name (and ``owner``) is changed, or created where there is none. A family that
  > numbers its probes keeps the name in the probe's label, and the device or the driver gives the number. A family
  > that can only replace a probe may give it another number: ``probe_id`` is good until the next write of that probe.
  > Where a route or a tracking object names the held probe by its number, the write keeps the number, or is refused
  > per value, naming what refers to the probe: no write leaves a route bound to a number that no probe holds. So
  > ``probe_id`` beside a ``name`` makes no statement, unless two or more probes hold the label. It then says which
  > one; where it is ``None`` or names none of them, the call is refused per value, naming their identifiers. With
  > ``name=None``, ``probe_id`` is required (``ValueError``) and names a held probe without a label, which stays
  > without one and keeps its number. No such probe: ``KeyError``. The probe has a label: refused per value. A probe
  > without a label is never created, so a removed one can be written back only with a name. No other probe is changed
  > or removed, not even one that looks like the rest of a write that was cut off. Such a rest is listed, and
  > ``remove_probe`` takes it away. Writing back exactly what is held sends nothing, also where no tracking object
  > follows the probe.

- **A write that was cut off.** Two drivers look for an operation without a label whose lines are the first of the
  ones they are about to write, and remove it or take it over. An operator's probe can look the same, so both stop.
  The rest stays and is listed: with `name=None` where the label was not written yet, else as a second probe of the
  label. In that second case the next `set_probe` is refused, naming both, until the test removes one by `probe_id`.
- **What `get_probe` still raises over**: a host name as target; a delayed or random start; an interval that is not in
  whole seconds; no stated interval; several targets in one probe (one family); a timeout not below the interval (one
  family); a continuous probe with several echoes, on the family that states the time between echoes and not between
  runs. None of these hides a probe from the list.
- **The other form**: a list of full records. It raises over one probe that cannot be stated, and P1 brings in just
  the probes that nobody shaped for this record. `Bgp.list_bgp_processes` lists keys for the same reason.
- **Mechanism**: `extend`
  A field alone (rung 3) does not reach the three members that take a name. The retyped `list_probes` and `get_probe`
  need no period: the capability is unreleased.
- **Placement**: contract, `packages/testprotocols`. `list_probes` has no caller in `testoperations`, and no function
  there uses a probe.
- **Affected**: no published caller: the capability and `ProbeConfig` are not in 0.13.0. The managed router composes
  it, and eight reference drivers implement it; all change. The two drivers above drop their clean-up. Two drivers
  that remove every probe of one label now refuse where there are two. Changing the entry of the default type on one
  family keeps its type. **Consumer action**, for a caller that follows `main`: `list_probes()` returns keys, so a
  test that reads settings from it calls `get_probe`; a clean-up over the whole list now meets the operator's probes
  and should remove only the names it wrote. `GAPS.md` loses its probe bullet and gains one: the free text "owner" of
  two families is not reported.
- **Neutrality evidence**: the eight reviewed router families. "Echoes" is the default number per run.

  | Family | The device's key | Left out today | Echoes | Source |
  | --- | --- | --- | --- | --- |
  | Cisco IOS XE | operation number; `tag` and `owner` are free texts | no tag, or no printed frequency | no setting | *IOS IP SLAs Command Reference*, `ip sla`, `icmp-echo` |
  | Ekinops OneOS6 | session number; `tag` and `owner` are free texts | no tag | no setting | *OneOS6 Data Book*, "Response Time Reporter"; YANG module `oneos-rtr` |
  | MikroTik RouterOS | the router's identifier; the name is optional | no name, or the default type `simple` | 10; `simple`: none | *RouterOS CLI Reference*, `tool/netwatch` |
  | H3C Comware 7 | administrator and operation tag | another administrator's | 1 | *NQA commands*, `nqa entry`, `probe count` |
  | Huawei VRP | administrator and test name | another administrator's | 3 | *NetEngine AR600 Command Reference*, `nqa`, `probe-count` |
  | Juniper Junos | owner and test | another owner's | 1 to 15, no default stated | *Junos CLI Reference*, `probe`, `test`, `probe-count` |
  | Nokia SR OS | owner and test | another owner's | 5 | *MD-CLI Command Reference*, `configure saa owner test` |
  | Fortinet FortiOS | name | nothing | no setting | *FortiOS CLI Reference*, `config system link-monitor` |

  - Source interface: held by Cisco IOS XE, H3C Comware 7 and Huawei VRP, and each driver raises over it today. The
    `srcintf` of Fortinet FortiOS is another setting ("Interface that receives the traffic to be monitored").
  - Echoes: the Nokia SR OS driver raises over any number but 1, so over nearly every foreign test. The other four
    leave the number out.
  - Unverified, Cisco IOS XE: whether an operation at the default frequency prints it (create one without the line and
    read it back); whether a track object survives when its operation is made again under the same number, which a
    change of a probe without a label needs (do so and read the track object).
  - Unverified, MikroTik RouterOS: whether the identifier survives a reboot (read it before and after).
  - Unverified, Juniper Junos: the type of a test without `probe-type`; the reference names no default (commit one and
    read its results). Until then the list raises. `probe-count` states a range and no default, so a test without one
    reads `EchoCount.UNSTATED`.

### P2 — model `StaticRoute`: name the followed probe with the same key

- **Item**: P2, model `StaticRoute`.
- **Need**: a route follows the operator's probe `noc` / `wan-check`, or probe 10, which has no label.
  `StaticRoute.probe` holds one name. The read must raise, and the whole route list is lost for that one route.
- **Proposed design**: two keyword-only fields. Neither is part of the route's key.

  ```python
  probe: str | None = None        # as today
  probe_owner: str | None = None
  probe_id: str | None = None
  ```

  *Docstring of `StaticRoute`*, **replacing** "``None`` binds none" in the paragraph on ``probe``:

  > ``probe``, ``probe_owner`` and ``probe_id`` are the ``name``, ``owner`` and ``probe_id`` of the ``ProbeConfig``
  > the route follows, and a read fills all that the family has. The route follows no probe where ``probe`` and
  > ``probe_id`` are both ``None``. Where the probe is gone and the configuration still holds its number, the read
  > gives ``probe_id`` with ``probe`` ``None``. ``probe_owner`` without ``probe`` is a caller error (``ValueError``).
  > On a write the two identify the probe as in ``ReachabilityProbe.set_probe``. Where a tracking object stands
  > between the route and the probe, ``probe`` names the probe, never the object. The read follows the object the
  > route names, whoever made it. An object that combines several others, inverts one, or follows the probe by another
  > criterion than its reachability is no such object: a route that names it is one the read cannot state, so the read
  > raises naming the route, and never fills ``probe``. A write that names the probe the route already follows keeps
  > that object. A new binding uses the one object that follows the probe; where there are several it is refused per
  > value, naming them; where there is none the driver creates one ("No side effects", 4, the stated exception). A
  > family that would have to change the probe itself for that refuses per value. No write moves a route to another
  > object without the caller naming another probe.

  In the existing sentence on a binding whose name is lost, "the name" becomes "neither the name nor the identifier". A
  probe the device does not hold stays a `KeyError`, except in a record written back unchanged, which sends nothing.
- **The tracking object the driver creates.** Three texts say so, on the maintainer's decision of 2026-12-27:
  - `docs/archetypes/README.md`, "No side effects", **added** to 4:
    > One stated exception: a route bound to a probe that no tracking object follows (`StaticRoutes.add_static_route`).
    > The driver creates the object: no function of the contract does, and a refusal would leave the probe unusable.
  - `add_static_route` and `remove_static_route`, **added**:
    > A tracking object the driver created for a route stays when the route goes, since something else may have come to
    > use it. ``ReachabilityProbe.remove_probe`` takes it away with its probe, unless a route or another line names it.
  - The module docstring of `reachability_probe`: "the general track object, by which a feature other than a static
    route follows a probe" stays out of scope, "but for the object a route's binding needs (``StaticRoute.probe``)".
- **An object of another hand.** The driver uses an object it finds and never changes it. A driver that removes one
  under a route today stops doing so, since the route could then no longer be read.
- **The other form**: one field of type `ProbeKey`. It would change the type of `probe`, which tests write as a name.
- **Mechanism**: `defaulted field`
- **Placement**: contract, `packages/testprotocols`.
- **Affected**: none for a 0.13.0 caller: the record had no probe then, and both fields have a default. Five router
  drivers fill one of them; all others refuse a value, as they refuse `probe` today. The three drivers with tracking
  objects read every form that follows one probe's reachability. *Driver work on one family*: its driver refuses a tag
  and an IPv6 destination on a route that follows a probe; the reference documents both, so both are written and read.
- **Neutrality evidence**: how a route names the probe.
  - Directly, `probe_owner` filled: Huawei VRP (`ip route-static … track nqa` with administrator and test name) and
    Juniper Junos (*Junos CLI Reference*, `rpm-tracking`: `rpm-probe` and `rpm-test`, one pair per next hop, and each
    next hop is one record; the destination "Must be a IPv4 or IPv6 destination prefix", and `tag` is a setting of the
    route).
  - Through a tracking object: H3C Comware 7 (*Track commands*, `track nqa`; fills `probe_owner`), Cisco IOS XE (*IOS
    IP Application Services Command Reference*, `track ip sla`; fills `probe_id`) and Ekinops OneOS6 (*OneOS6 Data
    Book*, event tracking; fills `probe_id`). Cisco IOS XE has two forms, `reachability` and `state`; a route on the
    second makes the read raise. H3C Comware 7 needs a reaction entry in the operation itself, so a probe without one
    is the case that is refused.
  - The other three router families, and the appliance and switch drivers, refuse both fields.

### P3 — capability protocol `StaticRoutes`: the routes of every service network

- **Item**: P3, `StaticRoutes.list_static_routes`, with the reach of `add_static_route` and `remove_static_route`.
- **Need**: an appliance has a network for staff and one for guests, each with its own routes. A wrong route in the
  guest network sends its traffic to the staff gateway. A test lists the static routes, sees those of the staff
  network only, and passes. Checked, and why it fails: the record already has `vrf`, but two drivers report only the
  network their inventory names, as the docstring allows, and a third raises. `RoutingRead` shows routes in use, not
  those configured.
- **Proposed design**: no signature and no field changes.

  *Docstring of `list_static_routes`*, the paragraph that starts "On a family that ``GAPS.md`` (2026-12-26" is
  **replaced** by:

  > The routes of every part of the device with its own routes are reported, each with its ``vrf``, whichever one the
  > driver's inventory names. On one router family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on
  > some families") counts for this member, a route of another logical device on the same router is left out, for now;
  > the driver's docstring says so.

- **What a write and a removal do.** Both already take `vrf` as part of the key. The three drivers refuse every value
  but `None` today; they now write into, and remove from, the part named. The call never creates one; for a part the
  device does not hold, or that the driver cannot find, the README paragraph states the error. A route is never moved:
  the same destination in two parts is two routes.
- **One route that cannot be read.** Added to the docstring of `list_static_routes`:

  > A route the record cannot state, in any part, makes the whole list raise, naming it.

  On the family with numbered VPNs, 0.13.0 reads one service VPN. The new reach is the transport and the management
  VPN, whose default route can have an address held as a device variable. The driver therefore reports the value that
  the manager holds for this device; the management interface has a read for it. What still raises there: a variable
  without a value, and a next hop that is no address. On the family with segments, a route in another segment that is
  bound to a health check, or marked as not preferred, now raises. Accepted on 2026-12-27.
- **The inventory entry** that names the service VPN of `None` on one family is the one of
  `docs/proposals/2026-12-27-every-rule-shown.md`, P1. This proposal adds none.
- **Mechanism**: `driver-only`
  With the docstring change that ends the interim. The released read changes at once ("Change at once"): the old result
  was silently wrong, since it left routes out.
- **Placement**: contract docstring; the work is in three reference drivers.
- **Affected**: no signature. The managed router, the switch tier with routing, the SD-WAN appliance and the WAN edge
  compose the capability; no `testoperations` function calls the list. **Consumer action** for a 0.13.0 caller: on the
  three families the list can be longer, and on the first two it can raise where it returned routes in 0.13.0 (the
  cases above). A test that compares the whole list filters on `vrf is None`. A clean-up that removes every listed
  route now reaches the other parts, so it should remove only the routes it added. `GAPS.md` loses the appliance half
  of its route bullet; the raise of the third family stands in no entry.
- **Neutrality evidence**: the five reviewed appliance families. Routers and switches report every routing instance
  already, but for the logical device named above; so do Fortinet FortiGate and Palo Alto Networks Prisma SD-WAN.
  - Cisco Catalyst SD-WAN: service VPNs by number, the transport VPN 0 and the management VPN 512, each with IPv4 and
    IPv6 routes (*Configuration Groups Reference Guide*, "Service VPN"; Cisco's public Terraform provider, definitions
    "Service LAN VPN", "Transport WAN VPN" and "Transport Management VPN"). The last two hold a route in another form
    than the first, a `gateway` word with the next hops beside it, so the driver needs a second reader. Today it
    raises where there are two service VPNs. A VPN number can be a device variable too (Cisco's public `catalystwan`
    SDK) and is read in the same way.
  - Unverified, Cisco Catalyst SD-WAN: the reply of the read of device variables (Manager API,
    `config-group/{configGroupId}/device/variables`), whose form the reference does not print. Check: give one route a
    variable as its next hop and read it. Until then such a route raises.
  - VeloCloud SD-WAN: segments by name, each with IPv4 and IPv6 routes (*SD-WAN Orchestrator Portal API Guide*,
    `device_settings_segment`). Today the driver reads the Global Segment's IPv4 routes only. `None` stays the Global
    Segment. Unverified: whether two segments can carry one name (try to create the second).
  - Cisco Meraki MX: a route carries `vrf` with an id and a name (Dashboard API v1, "List the static routes for an MX
    or teleworker network"); the writes take the id, `"0"` for the default VRF. Today the read raises over a route
    outside the default VRF. It is reported with the VRF's name. No page lists the VRFs, so a write or a removal takes
    a name whose id a held object prints, and refuses another one per value.

### P4 — model `StaticRoute` and capability protocol `StaticRoutes`: a next hop learned by DHCP or PPP

- **Item**: P4, model `StaticRoute`, `StaticRoutes.list_static_routes`, `add_static_route`, `remove_static_route`.
- **Need**: a router has a tunnel as its default route, and one static route that sends the tunnel's own traffic to
  the provider, whose gateway comes by DHCP or PPPoE. The record has no word for that, so the whole list raises.
  Without a word of its own the route would look like a discard route where it names no interface, and like an
  interface route where it does. `RoutingRead` shows the address in use, not that the route was configured this way.
- **Proposed design**: one keyword-only field, a part of the key, and the same argument on the removal.

  ```python
  class StaticRoute:                      # models/sdwan_appliance.py; the other fields are unchanged
      gateway_learned: bool = False       # True = the gateway that DHCP or PPP gives the device

  class StaticRoutes(Protocol):           # static_routes.py
      def remove_static_route(
          self, name: str | None = None, vrf: str | None = None, *, destination_cidr: str | None = None,
          gateway: str | None = ..., interface: str | None = ..., gateway_learned: bool = False,
      ) -> None: ...
  ```

  *Docstring of `StaticRoute`*, **added** after the paragraph on the next hop:

  > ``gateway_learned=True`` is a configured route whose next hop is the gateway that the address protocol of an
  > interface of this device gives, DHCP or PPP. ``gateway`` is then ``None``: the address in use is no part of the
  > configuration and is read through ``RoutingRead``. ``interface`` is the interface whose protocol gives the
  > gateway, which is also the exit interface, or ``None`` where the entry names none. ``gateway`` or ``discard=True``
  > beside it is malformed (``ValueError``) in every family. A family whose entry must name the interface refuses
  > ``None`` per value, and one whose entry cannot name it refuses an interface per value. A family without such a
  > route refuses ``True`` per value. The driver's docstring names the protocols its form covers. A default route that
  > a DHCP or PPP client installs by itself is no static entry and is not listed.

  `gateway` and `interface` both `None` is then no longer malformed, here and in `add_static_route`. The field joins the
  key (P5 has the whole key), and the sentence on the discard route is **replaced** by:

  > The discard route of a destination is the entry whose ``gateway`` and ``interface`` are both ``None`` and whose
  > ``gateway_learned`` is ``False``; no other entry has that key, so ``discard`` adds no argument to a removal.

  *Docstring of `remove_static_route`*, the sentence on the discard route is **replaced** by:

  > ``gateway=None`` with ``interface=None`` names the discard route of the destination, whatever its
  > ``discard_notice``, and with ``gateway_learned=True`` the route whose next hop is learned on no named interface.
  > ``gateway_learned=True`` belongs to the key form: with an address in ``gateway``, or with ``name``, it is a caller
  > error (``ValueError``).

  In `list_static_routes`, "a next hop learned from DHCP" leaves the list of what still raises.
- **Two records of one destination.** A learned next hop and one by an address, by the same interface or to nothing are
  separate records with different keys: a write or a removal of one leaves the other.
- **Read, write and remove.** Nine drivers recognise the form today and raise; they now read it, write it and remove
  it by its key. The other eleven refuse `True`. A family whose form holds no distance refuses one. An entry that
  holds the DHCP word and an address together still raises.
- **DHCP and PPP in one field.** One family has one setting for both; with a field for DHCP alone, a route over PPPoE
  would lose the whole list. Where the form names DHCP alone, the write is sent whatever protocol the interface has: no
  page read says that the device refuses. **The other form**, a reserved text in `gateway`, puts a word in an address.
- **Mechanism**: `extend`
  The field alone does not reach the removal.
- **Placement**: contract, `packages/testprotocols`; no `testoperations` function builds or removes a `StaticRoute`.
- **Affected**: the four archetypes named in P3. A 0.13.0 caller keeps working: the field and the argument have a
  default. **Consumer action**: a test that takes "no `gateway` and no `interface`" for a discard route reads
  `discard` instead; a caller that removes a listed route passes `gateway_learned` along. `GAPS.md` (2026-12-09, and
  its restatement of 2026-12-13) loses the learned next hop.
- **Neutrality evidence**: all twenty reviewed families of the capability.

  | Family | The form | `interface` beside it | Source |
  | --- | --- | --- | --- |
  | Cisco IOS XE, Catalyst 9300 | `ip route … dhcp` | given or `None` | *IP Addressing Configuration Guide, Cisco IOS XE 17.x*, "Configuring a Static Route with the Next-Hop Dynamically Obtained Through DHCP" |
  | Huawei VRP | `ip route-static …` and `ipv6 route-static … interface dhcp` | required | *NetEngine AR600 Command Reference*, `ip route-static`, `ipv6 route-static` |
  | H3C Comware 7 | `ip route-static … interface dhcp` | required | *Static routing commands*, `ip route-static` |
  | Ekinops OneOS6 | `ip route … dhcp` | none possible | *OneOS6 Data Book*, "Configuring Static IPv4 Routes" |
  | Fortinet FortiOS, FortiGate, FortiSwitch | `dynamic-gateway enable` | `device`; required on FortiSwitch | *FortiOS CLI Reference* and *FortiSwitchOS CLI Reference*, `config router static` |
  | Cisco Catalyst SD-WAN | service VPN, IPv4 route option "DHCP"; it holds no distance | none possible | *Configuration Groups Reference Guide*, "Service VPN", table "Route" |

  - The other eleven: no form on the pages read. Arista EOS prints `next-hop auto` in the syntax of `ip route` without
    explaining it. Unverified: what `auto` does (configure one and read the route).
  - Unverified, Cisco IOS XE and Catalyst 9300: the *IP Routing: Protocol-Independent Command Reference* prints `dhcp`
    in the syntax and says that release 12.4(1)T removed it. The later guide in the table still configures it, so the
    write is sent. Check: configure one with and one without an interface and read both back.
  - Unverified, Huawei VRP and H3C Comware 7: whether the removal of the interface route also takes the DHCP route of
    the same interface (configure both, remove one). Until then the driver refuses that removal where both are held.
  - Protocols: DHCP or PPP on Fortinet FortiOS and FortiGate ("dynamic gateway retrieved from a DHCP or PPP server");
    DHCP alone on the other seven. H3C Comware 7 asks for a broadcast interface, and names no refusal of another.
  - Unverified, Fortinet FortiOS and FortiGate: whether an entry may leave out `device` (until then `None` is
    refused), and what `gateway` prints beside it (read one with a lease).

### P5 — model `StaticRoute` and capability protocol `StaticRoutes`: a next hop in another part of the device

- **Item**: P5, model `StaticRoute`, new enum `GatewayVrf`, `StaticRoutes`: the same three functions as P4.
- **Need**: the default route of a guest network says "ask the main table for the gateway". A test must see that: it is
  where guest traffic leaves its own network. The record has no word for it, so the list raises on seven families. On
  an eighth, the driver puts `address@table` in `gateway`, and gives two different routes one record: there, an address
  without a table is looked up in the main table, also for a route of another instance. `RoutingRead` shows the route
  in use, not where its next hop was configured to be looked up.
- **Proposed design**: one keyword-only field, a part of the key, and the same argument on the removal.

  ```python
  class GatewayVrf(Enum):                 # models/sdwan_appliance.py
      SAME_AS_ROUTE = "same_as_route"     # the next hop is looked up in the route's own instance

  class StaticRoute:
      gateway_vrf: str | GatewayVrf | None = GatewayVrf.SAME_AS_ROUTE  # the same on remove_static_route
  ```

  *Docstring of `StaticRoute`*, **added** after the paragraph of P4:

  > ``gateway_vrf`` is the instance the next hop is looked up in, in the vocabulary of ``vrf``: a name, or ``None`` for
  > the instance ``vrf=None`` stands for. ``GatewayVrf.SAME_AS_ROUTE``, the default, is the route's own instance, and a
  > read gives it wherever the device looks there. The value of ``vrf`` itself is malformed here (``ValueError``, the
  > message naming ``SAME_AS_ROUTE``), so one route has one key. The instance must exist when the route is written
  > (``KeyError``). With another instance, ``gateway`` and ``interface`` may both be ``None``: the entry names the
  > instance alone, and the destination is looked up there. Another instance beside ``discard=True`` is malformed
  > (``ValueError``). A family refuses per value every combination that its entry cannot hold.

  *The key*, **replaced** here and in `static_routes.py`:
  ``(vrf, destination_cidr, gateway, interface, gateway_learned, gateway_vrf)``. In the two sentences of P4 on the
  discard route, ``gateway_vrf`` is ``GatewayVrf.SAME_AS_ROUTE`` too. On the removal, another value beside `name` is a
  `ValueError`. In `list_static_routes`, "a next hop in another routing instance" leaves the list of what still raises.
  The key as `add_static_route` names it, the form "At removal the member is" and "pass the key" list both new parts.
- **Why an enum member.** `...` would print as `Ellipsis` in every ordinary route, and `None` is the default instance. A
  plain `Enum` never equals the name of an instance; `LocalAccounts` and `ExclusionExit` have this form for that reason.
- **Beside a learned next hop**: allowed, since one family's syntax prints both words; the others refuse it per value.
- **Two entries that differ in `gateway_vrf` only** are two records. Where the device would replace an entry of another
  key by the new one, or its removal cannot tell two apart, the call is refused per value, naming the held entry: the
  driver's own command would destroy a route the caller did not name ("The only exceptions, which stay refused").
- **Mechanism**: `extend`
  The field alone does not reach the removal.
- **Placement**: contract, `packages/testprotocols`.
- **Affected**: the archetypes named in P3. Eight drivers read, write and remove the form; the other twelve refuse every
  value but the default. The eighth family's driver now also writes routes into an instance, as its reference documents.
  **Consumer action**: a caller that removes a listed route passes `gateway_vrf` along. On the eighth family `gateway`
  no longer holds `address@table`: a test that splits that text reads `gateway_vrf`, and a route of an instance that
  names no table reads `gateway_vrf=None`. `GAPS.md` (2026-12-09 and 2026-12-13) loses this form.
- **Neutrality evidence**: the entries that name another instance. "Alone" is an entry with no address and no interface.

  | Family | The form | Which instance | Beside it | Source |
  | --- | --- | --- | --- | --- |
  | Cisco IOS XE, Catalyst 9300 | `ip route vrf … global`; `ipv6 route vrf … nexthop-vrf` | IPv4: the main table only; IPv6: a named table | address, or interface and address | *IP Routing: Protocol-Independent Command Reference*, `ip route`; *IOS IP Application Services Command Reference*, `ipv6 route vrf` |
  | Huawei VRP | `vpn-instance <name>`, `public` | any | address, or alone | *NetEngine AR600 Command Reference*, `ip route-static vpn-instance`, `ipv6 route-static vpn-instance` |
  | H3C Comware 7 | `vpn-instance <name>`, `public` | any; alone: a named one | address, or alone | *Static routing commands*, `ip route-static vpn-instance` |
  | Juniper Junos, EX4400 | `next-table <name>.inet.0` | any | alone | *Junos CLI Reference*, `static`; *NAT User Guide*, `next-table inet.0` |
  | MikroTik RouterOS | `address@<vrf>`, `interface@<vrf>`, `<vrf>@<vrf>` | any | address, interface, or alone | *RouterOS Manual*, "VRF", "Add routes to a VRF" |
  | Cisco Catalyst SD-WAN | IPv4 route option "VPN" of a service VPN | the transport VPN, `"0"` | alone | *Configuration Groups Reference Guide*, "Service VPN", table "Route" |

  - The other twelve hold none. Cisco Meraki's `leakRouteToDefaultVrf` is for switches with IOS XE 17.18 or later, and
    the reviewed switch runs other firmware. `leak-destination` of Nokia SR OS copies the route, not its next hop.
  - One entry replaces another on two families, so the second write is refused: Huawei VRP (an instance alone, and an
    address or interface, to one destination: "the latest configuration overwrites the previous one") and Juniper Junos
    (a route holds next hops or a `next-table`).
  - Unverified, Cisco IOS XE and Catalyst 9300: `dhcp` and `global` in one line (configure it and read it back); how
    `nexthop-vrf` names the main table (configure one; until then `None` is refused on an IPv6 route).
  - Unverified, the removal: the `undo` of Huawei VRP with an address has no word for the other instance, and that of
    H3C Comware 7 has no form for an instance alone (hold two entries, remove one). Until then the first is refused
    where two such entries are held, and the second form is read and not written.
  - Unverified, MikroTik RouterOS: whether the REST reply prints `@main` (write and read it). With or without: `None`.

## Verification

`get_probe` and `list_probes` show what `set_probe` and `remove_probe` wrote; `list_static_routes` shows every field of
P2 to P5. Every reference driver of the archetypes that compose the two capabilities implements the items before the
`feat:` PR merges, in the plugin driver shape, with every call acknowledged and no state read back after a write: 8
routers, 7 switches (one refuses `StaticRoutes` whole) and 5 appliances.

## Decisions of the maintainer

All of 2026-12-27; no choice is open. `vrf` names the part of the device with its own routes, whatever the family
calls it. A route in another part may make the released list raise; it is stated, device variables are resolved, and
no argument narrows the list for now (P3). `echo_count` stays (P1). The driver creates the tracking object with the
first route of a probe without one (P2). A next hop learned by DHCP (P4) and one in another part of the device (P5)
are added now, as parts of the key, because a later addition would change the key of a route.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P3, P5) | (b): accepted only together with that item, whose text for instance 0 is quoted | Summary, **Order** |
| C2 (P1) | The second way: `EchoCount.UNSTATED`; `None` means "no such setting" only | P1, `ProbeConfig` |
| C3 (P1, P2) | The write keeps a number that something refers to, or is refused | P1, `set_probe` |
| C4 (P2) | The stated exception, the leftover in both route texts, the module docstring | P2, "The tracking object the driver creates" |
| C5 (P2) | Another criterion makes the read raise, like a combined or inverted object | P2, `StaticRoute` |
| C6 (P4) | Widened to DHCP or PPP and renamed `gateway_learned` | P4 |
| C7 (all) | Bound to the `feat:` PR | Verification |

Notes: N1 and N2 are in the Mechanism lines of P1 and P3, N3 in P5 with the key, N4 in `ProbeConfig`, N5 in P4.
