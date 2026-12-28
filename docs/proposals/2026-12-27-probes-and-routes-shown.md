# Proposal: show every probe, and every static route of an appliance

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `probes-and-routes-shown` — maintainer-originated: a test sees every ICMP-echo probe and every static route the device holds, whoever made it and whichever network it is in, before 0.14.0 |
| Round | 2 |
| Status | `accepted with conditions` |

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
item's. `docs/proposals/2026-12-27-every-rule-shown.md` replaces, in `StaticRoute.vrf`, "A family that numbers its
instances reports instance 0 as ``None``" by "A family that numbers its instances reports instance 0 as ``None``,
unless ``None`` is another instance there; instance 0 then reads ``"0"``, and is written so."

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

  class EchoCount(Enum):                  # request and result; models/router.py; plain, like LocalAccounts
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

  *Docstring of `EchoCount`*, **new**:

  > The echoes per run of a probe that holds no number of its own (``ProbeConfig.echo_count``). ``UNSTATED``: the
  > probe holds no number, and the family's documentation states no default. In a request it is that same state, no
  > number of its own: the driver writes none and removes a held one. It never says that the caller cannot tell. A
  > plain ``Enum``, not a ``StrEnum``, as ``LocalAccounts`` is.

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
- **The driver's own tests.** `NetworkProbe.tcp_can_connect` and `udp_can_reach` create a device probe on several
  families and remove it in the same call. All are TCP or UDP tests, so an ICMP-echo list never holds them.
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
    > The exception covers rules 2 and 3 too: the object has no read and no removal of its own, and
    > `ReachabilityProbe.remove_probe` is its way back.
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
  > route refuses ``True`` per value. ``True`` says that the entry holds the family's form, whose protocols the
  > driver's docstring names. It reads so over an interface with another protocol too, where the entry gives no
  > gateway. A default route that a DHCP or PPP client installs by itself
  > is no static entry and is not listed.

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
first route of a probe without one (P2). A next hop learned by DHCP (P4; PPP was added to answer C6 of the first
review) and one in another part of the device (P5) are added now, as parts of the key, because a later addition would
change the key of a route.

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

## After round 2 — response to notes

The second review approves with conditions. Its one condition, C1 on the reference drivers, is bound to the `feat:` PR (Verification).

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | `EchoCount` is marked `# request and result`, as `DiscardNotice` is; its docstring says what `UNSTATED` is in a request | P1, `EchoCount` |
| N2 (P2) | The exception covers rule 2 as well; `remove_probe` is the way back | P2, "No side effects" |
| N3 (P4) | `True` stands for the protocols of the family's form alone | P4, `StaticRoute` |
| N4 (P4) | PPP is named, as the answer to C6 of the first review | Decisions of the maintainer |
| N5 (P3, P5) | The document that replaces the sentence is named | Summary, **Order** |

## Outcome

Decided by the maintainer on 2026-12-28, after the last review, which accepted every item with one condition, C1, on the reference drivers.
Each row names what binds the `feat:` PR. The document was merged on that day without this section; the `feat:` PR adds it.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P2 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P3 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P4 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |
| P5 | accepted with conditions | 2026-12-28 | every reference driver it reaches implemented before merge, in the shape C1 names (Verification) |

Its notes are folded in: N1 in `docs/architecture/precise-types-design.md`, N2 in P2, N3 in P4, N4 in the heading above.

## Design delta (2026-12-27)

What building the contract and the reference drivers changed or added to the items above. Where a line differs from an
item, the line is the later reading.

- **`ValueError` cases.** No record of the package checks itself (`docs/architecture/precise-types-design.md`, C1).
  Each `ValueError` is a rule in a docstring, and the driver raises it before anything is sent.
- **P2, `ReachabilityProbe.remove_probe`.** Added: "It also takes away a tracking object the driver created for that
  probe (``StaticRoutes.add_static_route``)."
- **P2, `remove_probe`, continued.** The tracking object stays where a route or another line names it, as both route
  texts say. The driver's docstring states how it recognises an object it created.
- **P2, `StaticRoutes.add_static_route`.** The docstring says what the design text says: a record equal to the held
  entry sends nothing, also where its probe is gone.
- **P1, `ProbeConfig.source_interface`.** Added: on a family that holds only one of the two, it takes the place of a
  held *source*.
- **P1, `ProbeConfig`.** The new fields are keyword-only by `field(..., kw_only=True)`, the form of the file, in place
  of `KW_ONLY`. The shape is the same.
- **P1, `set_probe`, `ProbeConfig`.** For a schedule that cannot be stated both point to `get_probe`, which holds that
  text now, in place of `list_probes`.

## Review response (testprotocols review team, 2026-12-27)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | the design is sound and closes the probe half of the 2026-12-26 GAPS entry. Open: `echo_count` `None` has two meanings (C2), a probe's number can change under a route that names it (C3), and the reference drivers must implement it (C7) |
| P2 | accept with conditions | yes | the key the route uses to name its probe is complete. The tracking object the driver creates conflicts with "No side effects" (4) and needs a stated exception (C4). A tracking object that uses another criterion is left to the driver (C5). Also C3 and C7 |
| P3 | accept with conditions | yes | driver-only, ending an interim the record announced. But the meaning of `vrf` rests on a proposal that is not merged, and it conflicts with the released "instance 0 as `None`" sentence (C1). Also C7 |
| P4 | accept with conditions | yes | a key part, evidenced on 6 families. FortiOS's form also covers a gateway learned over PPP, so the field has two meanings there (C6). Also C7 |
| P5 | accept with conditions | yes | a key part, evidenced on 6 families, following the plain-`Enum` precedent. It shares the `vrf` dependency and the instance-0 conflict of P3 (C1). Also C7 |

### 0. Neutrality

Met. Every vendor, product and tool name appears inside a Neutrality evidence block (P1 table and bullets, P2, P3, P4 table and bullets, P5 table and bullets). The probe names `noc` / `wan-check` in the Need are generic examples. `address@table` is syntax, not an address. The document holds no organisation, site, host, address, person or ticket identifier. The use-case id is a traceability key. The diff adds one file under `docs/proposals/`, as `KIND=proposal` expects.

### 1. Recorded decisions

- **P1**: consistent with the 2026-12-26 GAPS entry ("objects that a read leaves out on some families"). The entry says reporting these probes "changes a record or its key", which needs a proposal. This is that proposal. The new listing of keys follows `Bgp.list_bgp_processes`, whose docstring has the same "does not raise because … cannot state" sentence. Refusing a label two probes hold follows "Nothing picked". The cut-off-write recovery the two drivers drop is optional under "Matched by key", so dropping it reopens nothing.
- **P2**: the module docstring of `reachability_probe` puts "the general track object" out of scope. Under P2 the driver creates such an object as part of a route write, and it outlives the route. That runs against "No side effects" (4: "creates nothing its write refers to") and "Undo". The maintainer's decision is recorded in the document, so this is not a silent reopening. But neither rule text nor the module docstring is amended (C4).
- **P3**: "Read and write reach" keeps the interim for the objects the 2026-12-26 entry names "until a proposal decides". This proposal decides. P3 and P5 take the meaning of `vrf` from `docs/proposals/2026-12-27-every-rule-shown.md`, P1, which is not on `main` and is not part of this PR. The released `StaticRoute.vrf` text says "A family that numbers its instances reports instance 0 as `None`". On the family with numbered VPNs, P3 makes a service VPN `None` through an inventory entry, and P5 writes the transport VPN as `"0"`. Both contradict that sentence, and nothing on `main` replaces it (C1).
- **P4, P5**: they lift two of the cases `list_static_routes` names as still raising ("a next hop learned from DHCP, a next hop in another routing instance"), and the 2026-12-09 / 2026-12-13 GAPS entries. They extend the released key `(vrf, destination_cidr, gateway, interface)`. Every entry that reads today has `gateway_from_dhcp=False` and `gateway_vrf=SAME_AS_ROUTE`, so its key maps one to one. No recorded decision is reopened.

### 2. Vendor and tool neutrality

- **P1, P2**: the eight router families of the managed-router design record. Each P1 row cites a section-level source. P2 names the form, or the refusal, for all eight.
- **P3**: the five appliance families of `static-routes-protocol-design.md` ("5/5"). Routers and switches are covered by the statement that they already report every instance.
- **P4, P5**: the twenty families of the capability across the three archetypes that compose it. Six document each form, and the other fourteen are said to hold none. The 2+ families the evidence bar needs for a new field are met many times over. The open questions are marked as device checks.
- **Crux checked**:
  - FortiOS CLI Reference, `config router static`: `dynamic-gateway` reads "Enable use of dynamic gateway retrieved from a DHCP or PPP server". This confirms the P4 aside and decides C6.
  - Junos CLI Reference, `probe-count`: "1 through 15 for RPM", with no default stated. This confirms the P1 row and decides C2.

### 3. Placement ladder walked

- **P1**: `extend` is acceptable. A field (rung 3) cannot reach the three members that select by name, as the item says. `ReachabilityProbe` and `ProbeConfig` are in `[Unreleased]` only (not in 0.13.0), so retyping `list_probes` and `get_probe` needs no period. The Mechanism line should say that (N1).
- **P2**: `defaulted field`, the cheapest rung that fits. `StaticRoute.probe` is unreleased too.
- **P3**: `driver-only`. The docstring change ends an interim the contract announced. It makes a released read newly raise on two families, which counts as change at once. The consumer check is stated (no `testoperations` caller). The ground should be named (N2).
- **P4, P5**: a defaulted field reaches the record but not `remove_static_route`, which takes the key. Adding a defaulted keyword parameter to a released protocol method breaks the structural match of existing implementers and no caller, which is the cost of `extend`. No cheaper rung fits.

### 4. Correct home

All five are contract changes in `testprotocols`: records, signatures and docstrings, with no logic of their own. No `testoperations` function builds a `StaticRoute` or uses a probe.

### 5. Overlap with capability protocols

- No other protocol carries the probe key. `RoutingRead` shows installed routes and the address in use, not the configuration. `NetworkProbe` holds no probe. The item checks all three, correctly.
- `ProbeKey` repeats three fields of `ProbeConfig` on purpose, as the key-only listing of `Bgp.list_bgp_processes` does.
- No finding.

### 6. Overlap with operations

None. No operation in the index reads `list_probes` or `list_static_routes`, or rebuilds a `StaticRoute`.

### 7. One consumer, and why now

- **Substitute accepted**: neutrality evidence across the reviewed-family list, for changes to existing capabilities. Each new field meets the "two reviewed families" bar:
  - `owner`: 4 families
  - `probe_id`: 3
  - `source_interface`: 3
  - `echo_count`: 4 with a setting
  - `probe_owner`: 3
  - `StaticRoute.probe_id`: 2
  - `gateway_from_dhcp`: 6
  - `gateway_vrf`: 6
- **Why now**: P4 and P5 change the key, and the case for adding them before 0.14.0 is argued.
- **Corpus impact** (reference corpus, commit 541d692):
  - `ReachabilityProbe`: every member is implemented by 8 of the 8 reference families of the managed-router archetype.
  - `StaticRoutes`: implemented by 8 of 8 managed-router families, 6 of 7 in one switch tier, 5 of 5 in the routed switch tier, and 5 of 5 SD-WAN appliance families.
  - Every item changes members at or above the core threshold, so C7 applies.

### 8. Every write verifiable

- **`set_probe`**: `get_probe` and `list_probes` show `owner`, `probe_id`, `source_interface` and `echo_count`. Met.
- **`remove_probe`**: `list_probes`, and `get_probe` raising `KeyError`. Met.
- **`add_static_route`** (P2, P4, P5 fields): `list_static_routes` reports `probe_owner`, `probe_id`, `gateway_from_dhcp` and `gateway_vrf`. Met for the route.
- **The tracking object P2 creates**: no read reports it. It survives `remove_static_route`, and only `remove_probe` takes it away. By the item's own words ("something else may have come to use it"), other things can depend on it. Under the one test of "No side effects", that makes it a thing of its own, not a piece of the route. Creating it is preparing the ground (rule 4) unless an exception is stated (C4).
- **`remove_static_route`** (new key parts): `list_static_routes`. Met.
- **Failure outcomes**: the multi-step cases (two entries one device replaces, removals the device cannot tell apart) are refused per value with the held entry named, which is correct under "Shared-object scope".
- **Promises**: no member text promises the resulting state or asks for a read-back.

### 9. Precise types

- **Added or changed fields**:
  - `owner`, `probe_id`, `source_interface`: `str | None`. Open values; `probe_id` is a number on two families and a string identifier on one.
  - `echo_count`: `int | None`.
  - `ProbeKey`: a frozen keyword-only dataclass.
  - `probe_owner`, `probe_id` (route): `str | None`.
  - `gateway_from_dhcp`: `bool`.
  - `gateway_vrf`: `str | GatewayVrf | None`.
- **Assessment**: no `Any` or `object`, and no closed set held as `str`. Each `None` is stated (but see C2). No finding.

### 10. Proportionality

- **Typing changes**: `ProbeKey` is a plain frozen dataclass with no `__post_init__` (C5). `GatewayVrf` is a one-member plain `Enum` used as a sentinel beside an open name. It follows the recorded precedent of `LocalAccounts` and `ExclusionExit`, whose docstrings give the same reason. It is not an `OTHER` and enumerates no vendor vocabulary (C4 does not apply: the name stays `str`).
- **No runtime code**: the caller errors are raised by drivers before any request, as the released records do. Nothing runs in `testprotocols` (C1).
- **What a type checker gains**:
  - a driver whose `list_probes` returns configurations instead of keys is caught;
  - a removal missing the new keyword is caught on the implementer side;
  - a `GatewayVrf` passed where an instance name is meant is caught.
- **Cost**: one model, one enum member and three parameters.
- All five proportionate: `yes`.

### 11. Method grain

- **P1 `set_probe`, `remove_probe`**:
  - Orthogonal: no other member writes a probe.
  - Atomic: the released replace-window `lossy:` line still applies.
  - No finding beyond C3, the number that changes on a replace (an Identity matter, below).
- **P2 `add_static_route` with a probe**:
  - Orthogonal: the tracking object is written by no member of any composing archetype. It is therefore not an overlap, but a side effect (C4).
  - Atomic: the object is created before the route that names it, so no window.
  - The family that would have to change the probe itself refuses per value, as it should.
- **P5 two entries one device replaces** (2 families) and **P4/P5 removals the device cannot tell apart** (2 families): refused, naming the held entry. Correct under "The only exceptions, which stay refused". No finding.
- **P3**: no new member. No finding.
- No combined outcome or call order is asked for.

### 12. Unambiguous members

- **P1 `ProbeConfig.owner`**: `None` has one stated meaning: no owner part other than the driver's. The driver's own owner name is refused per value, so every probe has one spelling of its key. No finding.
- **P1 `ProbeKey`, selectors**:
  - The key is per family: `(owner, name)` where the family names its probes, `probe_id` where it numbers them. Selection by a label is allowed only while exactly one probe holds it, and is refused, naming the probes, otherwise. No finding.
  - But `set_probe` allows "a family that can only replace a probe may give it another number". On the two families whose routes name the probe by number (`StaticRoute.probe_id` through a tracking object), the driver's own write would then leave a route naming a number with no probe behind it. That destroys a binding the caller did not name (C3).
- **P1 `echo_count`**:
  - On a read, `None` comes from two situations: the family has no such setting (the three families with no setting, and MikroTik's `simple` type), or the family has the setting but holds no value and documents no default (Junos, confirmed above). That is two meanings behind one value (C2).
  - On a write, `None` "makes no statement". That is a different direction and is fine.
- **P1 `source_interface`**: one meaning, and the other form (`source`) has its own field. The wording of the "holds only one of" sentence is unclear (N4).
- **P2 `probe` / `probe_id` on a route**: `probe=None` with `probe_id` set covers both "a probe without a label" and "a probe deleted, its number still held". `get_probe(probe_id=…)` tells the two apart, and the field states one thing (the route holds no name). No finding.
- **P2, tracking criterion**: the text says what a combined or inverted object reads. IOS XE has a second form, `state`, which follows the probe by its return code rather than its reachability. The item says only that "the driver reads the first only". If such a route were reported with `probe` filled, it would mean "withdrawn while unreachable", which is false for that object. The contract text must say what such a route reads (C5).
- **P4 `gateway_from_dhcp`**:
  - On FortiOS the form covers "a DHCP or PPP server" (verified). On an interface whose address comes over PPP, `True` would mean something the docstring does not say, and the driver would have to decide whether to report it (C6).
  - On the other five families the form is DHCP only. No finding there.
- **P4 discard key**: the restated discard-route sentence keeps one key per discard route. No finding.
- **P5 `gateway_vrf`**:
  - The value equal to `vrf` is malformed, so one route has one key. `SAME_AS_ROUTE` is a request-and-result value with one meaning. "Alone" (destination looked up) and "with a next hop" (next hop looked up) are told apart by `gateway` / `interface`, not left to the driver. No finding.
  - The meaning of `None` and of a name depends on C1.
- **P3**: no new value. The newly raising cases name the entry. No finding beyond C1.

### Conditions

- C1 (P3, P5): the meaning of `vrf` that P3 and P5 use is not on `main`. Before merge, do one of two things. (a) Wait until `docs/proposals/2026-12-27-every-rule-shown.md` P1 is merged with the "One meaning of `vrf`" paragraph. (b) State in this document that P3 and P5 are accepted only together with that item, and that their `feat:` PR follows it. In either case, name the text that replaces the released `StaticRoute.vrf` sentence "A family that numbers its instances reports instance 0 as `None`". On the family with numbered VPNs, P3 makes a service VPN `None` and P5 writes the transport VPN as `"0"`, and both contradict that sentence as it stands.
- C2 (P1): give `echo_count` `None` one meaning on a read. Today it stands both for "the family has no such setting" and for "the family has the setting, holds no value, and its reference states no default" (Junos: range 1 to 15, no default). One way: `None` means only "no such setting", and a family with the setting but no documented default raises over a probe that holds no value until the default is established, as `list_static_routes` does for an undocumented entry state. The other way: a tag for the second case.
- C3 (P1, P2): in the `set_probe` text, limit "a family that can only replace a probe may give it another number". Where a route or a tracking object names the held probe by its number, the write keeps the number or is refused per value, naming what refers to the probe. The driver's own write must never leave a route bound to a number that no probe holds.
- C4 (P2): record the creation of a tracking object as a stated exception to "No side effects" (4) in `docs/archetypes/README.md`, beside the `OperatorLogin` exception, with its argument: the maintainer's decision of 2026-12-27. Name the leftover in the `add_static_route` / `remove_static_route` texts: it outlives the route, and `remove_probe` takes it away. Amend the `reachability_probe` module docstring, which puts the general track object out of scope.
- C5 (P2): in the `StaticRoute` text, say what a route reads when it follows a tracking object that follows the probe by another criterion than its reachability (the IOS XE `state` form). Such a route is one the read cannot state, so it raises, naming it, like a combined or inverted object. Its `probe` is never filled.
- C6 (P4): resolve the PPP case on FortiOS, whose form takes the gateway "from a DHCP or PPP server". Either widen the field before release to a gateway the interface's address protocol gives, with a name to match, or keep it DHCP-only. If DHCP-only, the FortiOS driver reports such an entry only where the interface takes its address by DHCP, raises naming the entry otherwise, and refuses a write that would bind it to a PPP interface.
- C7 (P1–P5): every reference driver of the archetypes that compose `ReachabilityProbe` and `StaticRoutes` implements the changed members before the `feat:` PR merges: 8 router families; 7 switch families, one of which refuses the capability whole today; 5 appliance families. Each implementation keeps the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write.

### Notes

- N1 (P1): the Mechanism line says `extend`, but P1 also retypes `list_probes` and `get_probe`. Say that this needs no period because the capability is unreleased.
- N2 (P3): name the "Change at once" ground for the two families whose released read now raises where it returned routes: the old result left objects out. The consumer check is already stated.
- N3 (P4, P5): the `remove_static_route` sentences "At removal the member is `remove_static_route(*, destination_cidr, gateway, interface, vrf)`" and "pass the key (…)", and the key named in `add_static_route`, should list `gateway_from_dhcp` and `gateway_vrf` too.
- N4 (P1): "A family that holds only one of `source` and `source_interface` refuses both together" reads two ways (a family with one of the settings, or one that holds either but not both). Also say how `source_interface` relates to the egress interface the released `set_probe` text lets a family derive from its route.
- N5 (P4): the field comment calls `interface` "the exit interface". Say in the DHCP paragraph that the interface whose lease gives the gateway is also the exit.

## Review response (testprotocols review team, 2026-12-27)

Status refresh after the approve-with-conditions review on 54f727d; not a round.

The delta answers C1 to C6 of that review. It binds C7 to the `feat:` PR. The two new forms, `EchoCount.UNSTATED` and the rename to `gateway_learned`, are the options that C2 ("a tag for the second case") and C6 ("widen the field … with a name to match") offered. No item escalates: the delta adds no member, signature or placement beyond what a prior condition asked for.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C2 (`EchoCount.UNSTATED`) and C3 (a number something refers to is kept or the write refused) are met. Only the reference drivers remain, which the `feat:` PR must discharge (C1) |
| P2 | accept with conditions | yes | C4 (the stated exception, the leftover in both route texts, the module docstring) and C5 (another criterion raises) are met, and so is C3. The drivers remain (C1) |
| P3 | accept with conditions | yes | C1 of the prior review is met: the item is accepted only together with `every-rule-shown` P1, and the instance-0 sentence is replaced. The drivers remain (C1) |
| P4 | accept with conditions | yes | C6 is met: the field is widened to DHCP or PPP and renamed `gateway_learned`. The drivers remain (C1) |
| P5 | accept with conditions | yes | C1 of the prior review is met, as for P3. The drivers remain (C1) |

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `docs/proposals/2026-12-27-probes-and-routes-shown.md:37-40`: option (b). P3 and P5 are accepted only together with `every-rule-shown` P1, and their `feat:` PR follows it. The replacement for the released "instance 0 as `None`" sentence is quoted. It reconciles both cases: a service VPN of `None` (P3), and the transport VPN read and written as `"0"` (P5, `:451`) |
| C2 | met | `:63-66`, `:96-101`, `:185-187`: on a read, `None` now means only "no such setting". `EchoCount.UNSTATED` is the probe that holds no number on a family whose documentation states no default (Junos `probe-count`) |
| C3 | met | `:128-130`: where a route or a tracking object names the probe by its number, the write keeps the number or is refused per value, naming what refers to it |
| C4 | met | `:220-228`, `:214`: the exception is added to "No side effects" 4 with its argument and the maintainer's decision. The leftover is named in `add_static_route` / `remove_static_route` (it outlives the route, and `remove_probe` takes it away). The `reachability_probe` module docstring is amended |
| C5 | met | `:210-212`, `:245-246`: an object that follows the probe by another criterion than its reachability is treated like a combined or inverted one. The read raises naming the route and never fills `probe`, and the IOS XE `state` form is named |
| C6 | met | `:323`, `:334-341`, `:362-364`, `:390-391`: the field is widened to "the gateway that the address protocol of an interface of this device gives, DHCP or PPP" and renamed `gateway_learned`. The driver's docstring names the protocols its form covers |
| C7 | deferred | `:465-470`: the Verification section binds every reference driver, in the plugin driver shape with every call acknowledged and nothing read back, to the `feat:` PR: 8 routers, 7 switches (one refusing `StaticRoutes` whole) and 5 appliances. Only that PR can discharge it |

### 0. Neutrality

Met, as before. The new text names Fortinet FortiOS and FortiGate, Cisco IOS XE, H3C Comware 7 and Juniper Junos. Each name sits inside the Neutrality evidence blocks (`:185-187`, `:245-247`, `:390-391`), or in the P2 evidence that the C4 answer quotes. The delta adds no identifier of an organisation, site, host, address, person or ticket. It changes only the one proposal file.

### 1. Recorded decisions

- **P2**: the creation of a tracking object is no longer a silent conflict with "No side effects" 4. It is a stated exception, in the same "One stated exception:" form that rule 5 uses for `OperatorLogin.set_remote_login_auth`, with its argument and the decision it rests on.
- **P3, P5**: these items now depend explicitly on `every-rule-shown` P1, which is not on `main`. The **Order** paragraph makes acceptance conditional on that item, so this document reopens nothing by itself.
- **P1, P4**: not touched beyond the condition answers. The prior answer is carried from 54f727d.

### 2. Vendor and tool neutrality

The P4 evidence now names the protocols per family: DHCP or PPP on FortiOS and FortiGate, DHCP alone on the other seven. That matches the FortiOS `dynamic-gateway` text the prior review checked ("retrieved from a DHCP or PPP server"). The Junos `probe-count` range with no default, which the prior review also checked, is what `EchoCount.UNSTATED` answers. No new crux. The rest is carried from 54f727d.

### 3. Placement ladder walked

- **P1**: the Mechanism line now says that the retyped `list_probes` and `get_probe` need no period because the capability is unreleased. `EchoCount` widens a field type that is still unreleased, so it needs no period either.
- **P3**: the Mechanism line now names the "Change at once" ground (the old result left routes out).
- **P4**: the rename `gateway_from_dhcp` → `gateway_learned` happens before release, so it needs no period.
- P2 and P5 are carried from 54f727d.

### 4.–6. Home and overlap

Not touched by the delta; carried from 54f727d.

### 7. One consumer, and why now

- **Substitute**: unchanged from 54f727d, neutrality evidence across the reviewed-family list.
- **`EchoCount.UNSTATED`**: removes an ambiguity, so it needs no family count (question 12, One meaning). Junos still shows it.
- **`gateway_learned`**: keeps the six families of the old field.
- **Corpus impact**: unchanged, carried from 54f727d, so the reference-driver condition stands (C1).

### 8. Every write verifiable

- **`set_probe` with `EchoCount.UNSTATED`**: `get_probe` reads it back on the families that can give it. Every other family refuses it per value. Met.
- **`add_static_route` with `gateway_learned`**: `list_static_routes` reports the field. Met.
- **The tracking object P2 creates**: it now stands as a stated exception, and its leftover is named in both route texts. `remove_probe` takes it away. Met.
- **Promises**: no new text promises the resulting state or asks for a read-back.

### 9. Precise types

- **`echo_count: int | EchoCount | None`**: a one-member plain `Enum` beside an open count, the same shape as `GatewayVrf`. No finding.
- **`gateway_learned: bool`**: no finding.

### 10. Proportionality

`EchoCount` costs one enum with one member. It has no `OTHER`, no runtime code (precise-types C1, C5) and no vendor vocabulary. A type checker now catches a string or a float passed for the count where the tag is meant. `yes` for all five items.

### 11. Method grain

- **P1, renumbering**: the C3 text removes the case where the driver's own replace left a route bound to a number with no probe. No other change to the grain.
- P2 to P5 are carried from 54f727d.

### 12. Unambiguous members

- **`echo_count`**: on a read, each value has one meaning:
  - a number: the number held, or the documented default;
  - `UNSTATED`: none held, and no documented default;
  - `None`: no such setting.

  On a write:
  - `None` makes no statement;
  - `UNSTATED` leaves the probe with no number of its own. This is the state the read reports, and it is refused wherever the read never gives it, so a record that was read can be written back and reads the same.

  No finding; see N1 on the request-and-result form.
- **`gateway_learned`**: on FortiOS and FortiGate, `True` now means what their form means. On the seven DHCP-only families it means the DHCP gateway, and the driver's docstring names the protocols (`:340`). No finding; see N3.
- **P2, tracking criterion**: closed by C5's answer.
- **`vrf` instance 0**: closed by C1's answer.

### Conditions

- C1 [was C7] (P1–P5): before the `feat:` PR merges, every reference driver of the archetypes that compose `ReachabilityProbe` and `StaticRoutes` implements the changed members: 8 router families; 7 switch families, one of which refuses the capability whole; 5 appliance families. Each implementation keeps the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. Deferred: the Verification section (`:465-470`) binds it to that PR.

### Notes

- N1 (P1): rule 2 of "The cannot-tell member" (`precise-types-design.md`) keeps `UNSTATED` to result enums. `EchoCount` is written through `set_probe`. Its released precedent is `DiscardNotice`, which `StaticRoute` marks `# request and result` and whose docstring says what `UNSTATED` means in a request. Mark `EchoCount` the same way. Say in its docstring that, on a write, `UNSTATED` is the state "no number of its own" that the read reports, not a cannot-tell value the caller passes.
- N2 (P2): the exception quoted for "No side effects" 4 covers the creation of the object. The object also has no read and no removal of its own, which rule 2 of the same rule asks of a thing a write depends on. Say that the exception covers that too, and that `remove_probe` is its way back.
- N3 (P4): on the seven families whose form names DHCP alone, an entry written over a PPP interface is sent (`:363-364`), and it reads `gateway_learned=True` although that family takes no gateway from PPP. The field text already points to the driver's docstring for the protocols. It could also say that `True` covers only those protocols on that family.
- N4 (P4): "Decisions of the maintainer" (`:477`) still says "A next hop learned by DHCP (P4)". Add PPP, or say that the widening answers C6 of the first review.
- N5 (P3, P5): in **Order** (`:38`), "It replaces" can refer to this proposal, the `feat:` PR or `every-rule-shown` P1. Name the document whose text replaces the `StaticRoute.vrf` sentence.

<!-- reviewer: reviewing-change-proposals sha: dc6ec048132ad29dfed931e1cae1ae8dae80253d kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on 806776a; not a round.

The delta answers the five notes of that review (N1 to N5) and adds a table that lists the answers. It does not touch the one condition, which is deferred to the `feat:` PR. No item escalates. The delta adds no member, no signature, no field, no placement and no recorded decision. It only changes docstring text, a comment on `EchoCount` and two sentences of the record. It raises no new condition.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | `EchoCount` is marked request and result, and its docstring says what `UNSTATED` means on a write. No new finding beyond N1. The reference drivers remain (C1) |
| P2 | accept with conditions | yes | The "No side effects" 4 exception now covers rule 2 and names `remove_probe` as the way back. See N2. The drivers remain (C1) |
| P3 | accept with conditions | yes | **Order** names `every-rule-shown` as the document that replaces the `StaticRoute.vrf` sentence. Checked against PR #146. The drivers remain (C1) |
| P4 | accept with conditions | yes | The `gateway_learned` text now states that the field records what the entry holds: a setting, not a finding. Decisions now name PPP. See N3. The drivers remain (C1) |
| P5 | accept with conditions | yes | As P3 |

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | `docs/proposals/2026-12-27-probes-and-routes-shown.md:476-481`: the Verification section still binds every reference driver to the `feat:` PR (8 routers, 7 switches with one refusing `StaticRoutes` whole, 5 appliances), in the plugin driver shape, with every call acknowledged and nothing read back. `:508` restates this. Only that PR can discharge it |

### 0. Neutrality

Met. The delta changes only the one proposal file. Its new text names contract symbols (`EchoCount`, `DiscardNotice`, `LocalAccounts`, `ReachabilityProbe.remove_probe`) and no vendor. It adds no identifier of an organisation, site, host, address, person or ticket.

### 1. Recorded decisions

- **P3, P5** (`:37-40`): the replacement of the `StaticRoute.vrf` sentence is now attributed to `docs/proposals/2026-12-27-every-rule-shown.md`. That document is not on `main` and not in this PR. I read it at the head of PR #146: its P1, under "Replaced", replaces the same sentence with the same text. The attribution is true. Acceptance still depends on that item, so this document reopens nothing by itself.
- **Decisions of the maintainer** (`:488-489`): the P4 line now says PPP was added to answer C6 of the first review. This records how the decision came about and does not reopen it.
- **P2** (`:231-232`): the stated exception to "No side effects" 4 is widened to rule 2. It keeps the "One stated exception" form, with its argument, on the maintainer's decision of 2026-12-27. See N2 on rule 3.

### 2. Vendor and tool neutrality

Not touched; carried from 806776a.

### 3. Placement ladder walked

Not touched; carried from 806776a. The new docstring of `EchoCount` and the marking `# request and result` change no rung.

### 4.–6. Home and overlap

Not touched; carried from 806776a.

### 7. One consumer, and why now

Not touched; carried from 806776a. The corpus impact is unchanged, so C1 stands.

### 8. Every write verifiable

- **`set_probe` with `EchoCount.UNSTATED`** (`:107-109`): in a request it now means "no number of its own": the driver writes none and removes a held one. That is the state `get_probe` reports (`:96-100`). The refusal per value on families whose read never gives it stays in the `ProbeConfig` text. Met.
- **The tracking object of P2** (`:228-235`): rule 2 of "No side effects" asks for a read, a write and a removal of a thing a write depends on. The exception now says the object has none of its own and that `remove_probe` is its way back. `remove_probe` takes the object only when no route or other line names it, so the way back is: remove the routes, then the probe. That follows from the two texts together. Met; see N2.
- **Promises**: no new text promises the resulting state or asks for a read-back.

### 9. Precise types

No type changes. `EchoCount` stays a plain one-member `Enum`, and `gateway_learned` stays `bool`. No finding.

### 10. Proportionality

No contract change in the delta. `yes` for all five items, carried from 806776a.

### 11. Method grain

Not touched; carried from 806776a.

### 12. Unambiguous members

- **`EchoCount.UNSTATED`** (`:65`, `:107-110`): on a read it means none held and no documented default. On a write it means "no number of its own", and a family refuses it where its read never gives it. The read and the write name the same state, so a record that was read writes back unchanged. No finding on meaning. N1 covers the record of the rule-2 exception.
- **`gateway_learned`** (`:349-351`): the new sentences make the field a setting. `True` says the entry holds the family's form, also over an interface with a protocol that form does not cover. It does not say that a gateway was learned. That passes "Kinds of state", and a read says what the device holds. No finding; see N3 on the wording.

### Conditions

- C1 [was C1] (P1–P5): before the `feat:` PR merges, every reference driver of the archetypes that compose `ReachabilityProbe` and `StaticRoutes` implements the changed members: 8 router families; 7 switch families, one of which refuses the capability whole; 5 appliance families. Each implementation keeps the plugin driver shape and acknowledges every call. It checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. Deferred: the Verification section (`:476-481`) binds it to that PR.

### Notes

- N1 (P1): `precise-types-design.md`, "The cannot-tell member", records `DiscardNotice` as the second exception to rule 2 and says "The exception holds for this enum only." `EchoCount` is now marked `# request and result` and carries `UNSTATED`, so it would be a third exception. The `feat:` PR should do one of two things:
  - add `EchoCount` to that paragraph, with the decision it rests on;
  - spell the member as the state it names. The docstring already says it "never says that the caller cannot tell", so the member would then be no cannot-tell member at all.

  Also, the first sentence of the docstring describes the member, not the enum, which tags the count field.
- N2 (P2): the exception (`:231-232`) names rule 2. Creating the object is also what rule 3 excludes ("The driver never sets that setting itself"). Say "rules 2 and 3", or "rules 2 to 4", so the exception covers everything the creation touches.
- N3 (P4): at `:349-351`, "on that family ``True`` covers those alone" and then "An entry over an interface with another protocol reads ``True`` too" can read as a contradiction. One sentence would carry both, for example: "``True`` states that the entry holds the family's form, whose protocols the driver's docstring names. It reads so also over an interface with another protocol, where the entry gives no gateway."
- N4: the heading "After round 2 — response to conditions" (`:506`) is above a table of notes. Its first sentence says the second review "approves", but that verdict was approve-with-conditions. Retitle it "response to notes" and give the verdict as recorded.
