# Proposal: show every probe, and every static route of an appliance

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `probes-and-routes-shown` — maintainer-originated: a test sees every ICMP-echo probe and every static route the device holds, whoever made it and whichever network it is in, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

Two list reads leave objects out today, and their docstrings say so "for now":

- `ReachabilityProbe.list_probes` leaves out a probe that somebody else made, on seven router families. The
  record has one name; the device names a probe by two parts, by a number, or not at all.
- `StaticRoutes.list_static_routes` leaves out a route of another service network, on two appliance families.

| Item | Subject | In 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | `ProbeConfig` gains `owner` and `probe_id`; the members select by them; a new read `list_probe_keys` | no | extend |
| P2 | `StaticRoute` gains `probe_owner` and `probe_id` | the record, not its `probe` | defaulted field |
| P3 | `list_static_routes` reports the routes of every service network | yes | driver-only, with a docstring change |

P2 needs P1. P3 stands alone.

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that both needs are solved before
0.14.0. That is a decision on the need. Every name, type and sentence below is proposed here and open to the
review.

**What it rests on.** `StaticRoute.vrf` comes from `docs/proposals/2026-12-17-static-route-base-fields.md`, the
selection by instance from `docs/proposals/2026-12-25-routing-processes.md`, `ProbeConfig.enabled` and
`schedule` from `docs/proposals/2026-12-18-own-state-per-object.md` and
`docs/proposals/2026-12-25-probe-schedule.md`. The general sentence on what `vrf` means is proposed in
`docs/proposals/2026-12-27-every-rule-shown.md`, which is not accepted yet; P3 uses it and does not repeat it.

## Items

### P1 — capability protocol `ReachabilityProbe` and model `ProbeConfig`: every probe, by the device's own key

- **Item**: P1, capability protocol `ReachabilityProbe`, model `ProbeConfig`, new model `ProbeKey`.
- **Need**: an operator has a probe `noc` / `wan-check` on the router. A test asks "which probes run here?",
  and the list is empty. The test then concludes that nothing watches the uplink, or that its own clean-up
  worked. Checked, and why each fails: a driver cannot show the probe, since the record has no place for the
  owner or for a probe without a name; `RoutingRead` shows only the route a probe acts on; `NetworkProbe` runs
  a test of its own and lists none.
- **Proposed design**:

  ```python
  @dataclass(frozen=True)
  class ProbeConfig:                      # models/router.py; the other fields are unchanged
      name: str | None                    # was: str
      # ...
      _: KW_ONLY
      owner: str | None = None
      probe_id: str | None = None

  @dataclass(frozen=True, kw_only=True)
  class ProbeKey:                         # models/router.py
      name: str | None
      owner: str | None
      probe_id: str | None

  class ReachabilityProbe(Protocol):
      def set_probe(self, probe: ProbeConfig) -> None: ...          # unchanged
      def list_probes(self) -> list[ProbeConfig]: ...               # unchanged
      def list_probe_keys(self) -> list[ProbeKey]: ...              # new
      def get_probe(
          self, name: str | None = None, *, owner: str | None = None, probe_id: str | None = None
      ) -> ProbeConfig: ...
      # remove_probe (-> None) and get_probe_state (-> ProbeState) take the same three arguments
  ```

  *Docstring of `ProbeConfig`*, **replacing** "*name* is the key." and the sentence that neither field is part
  of the key:

  > A probe is identified as the device identifies it. On a family that names its probes the key is
  > ``(owner, name)``. On a family that numbers them the key is ``probe_id``, and ``name`` is a label.
  > ``name`` is ``None`` where the device holds no name for the probe.
  > ``owner`` is the first part of a two-part name. ``None`` is the owner the driver writes under, which its
  > docstring names; a read reports that owner as ``None``, and a call that gives it by name is refused per
  > value, the message pointing to ``None``. On a family whose probes have a one-part name or a number,
  > ``owner`` reads ``None`` and any other value is refused per value. A free text that the device calls
  > "owner" and that is no part of its key is not this field.
  > ``probe_id`` is the number or identifier the device keeps the probe under, in the device's own words. A
  > read fills it on every probe of a family that has one. On a family without one it reads ``None``, and any
  > other value is refused per value.

  *Docstring of `ReachabilityProbe`*, **added** to the module text in the place of "keyed by name":

  > *Which probe a call is about.* ``name`` with ``owner`` selects the probe of that name. ``probe_id`` selects
  > the probe of that identifier. Given together, both must fit the same probe. At least one of ``name`` and
  > ``probe_id`` is given (``ValueError``). No probe fits: ``KeyError``. Two or more fit, which happens where
  > the name is a label only: the call is refused per value, naming their identifiers, and nothing is changed.

  *Docstring of `list_probes`*, the paragraph that starts "On a family that ``GAPS.md`` (2026-12-26" is
  **replaced** by:

  > Every ICMP-echo probe is reported, whoever made it, with or without a name, running or not. Two probes
  > with one label are two records, told apart by ``probe_id``. The driver leaves out no ICMP-echo probe
  > because it made it itself: a probe that another member holds for the length of one call is listed while the
  > device holds it. One probe that the record cannot state makes this read raise, naming it;
  > ``list_probe_keys`` still names every probe, and ``get_probe`` reads each of the others.

  *Docstring of `list_probe_keys`*, **new**:

  > Return the key of every ICMP-echo probe the device holds; ``[]`` = none. It reads no other setting, so a
  > probe whose settings ``ProbeConfig`` cannot state is named here like any other. The three fields are those
  > of ``ProbeConfig`` and fit the arguments of the same names.

  *Docstring of `set_probe`*, **replacing** the sentence on families that number their probes:

  > With a ``name``, the probe of that name (and ``owner``) is changed, or created where there is none. A
  > family that numbers its probes keeps the name in the probe's label, and the device or the driver gives the
  > number. ``probe_id`` then only tells apart two held probes of that label; otherwise it makes no statement,
  > so a record read earlier can be written back after the probe was removed.
  > With ``name=None``, ``probe_id`` is required (``ValueError``) and names a held probe without a label, which
  > keeps its number and stays without one. No such probe: ``KeyError``. The probe has a label: refused per
  > value. A probe without a label is never created: after its removal it can be written back only with a name.

- **For a test author**: `list_probes()` shows the operator's probe with `owner="noc"`, or with its `probe_id`.
  `set_probe(ProbeConfig("wan-check", "192.0.2.1", owner="noc"))` changes that probe and makes no second one.
  `remove_probe(probe_id="10")` removes probe 10, whoever made it. `get_probe("wan")` works as today.
- **One probe that cannot be read.** The more probes a list shows, the more often one of them holds something
  the record cannot state: a source interface, a host name as target, several packets per run. The rule stays
  as it is: `list_probes` raises and names the probe. A test that must go on asks for the keys first:

  ```python
  for key in router.probes.list_probe_keys():
      try:
          seen.append(router.probes.get_probe(key.name, owner=key.owner, probe_id=key.probe_id))
      except NoAcknowledgement:  # the error of the driver package
          unreadable.append(key)
  ```
- **The driver's own tests.** `NetworkProbe.tcp_can_connect` and `udp_can_reach` create a device probe on
  several families and remove it in the same call. All of these are TCP or UDP tests, so an ICMP-echo list
  never contains them. No rule that hides them by name is needed, and the text above promises that there is none.
- **The other form**: one text that holds both parts (`"noc/wan-check"`, `"#10"`). It would give `name` three
  meanings, and the separator is legal inside a name on some families.
- **Mechanism**: `extend`. A field alone (rung 3) does not reach the three members that take a name. The new
  read is a method because it answers where `list_probes` has to raise.
- **Placement**: contract, `packages/testprotocols`. No `testoperations` function uses a probe or its name.
- **Affected**: no published caller: `ReachabilityProbe` and `ProbeConfig` are not in 0.13.0. The managed
  router archetype composes the capability, and eight reference drivers implement it; all eight change. Each
  driver test pins a probe of another owner or without a label, and two probes of one label where the device
  allows them. **Consumer action**, for a caller that follows `main`: `name` can now be `None`; a clean-up
  that removes everything `list_probes` returns now also removes the operator's probes, so it should remove
  only the names it wrote.
- **Neutrality evidence**: the eight reviewed router families.

  | Family | The device's key | Left out today | `owner` | `probe_id` |
  | --- | --- | --- | --- | --- |
  | Cisco IOS XE | operation number | an operation without a tag, or without a printed frequency | refused | the number |
  | Ekinops OneOS6 | session number | a session without a tag | refused | the number |
  | MikroTik RouterOS | identifier the router gives; the name is optional | an entry without a name, or of type `simple` | refused | the identifier |
  | H3C Comware 7 | administrator and operation tag | another administrator's | filled | refused |
  | Huawei VRP | administrator and test name | another administrator's | filled | refused |
  | Juniper Junos | owner and test | another owner's | filled | refused |
  | Nokia SR OS | owner and test | another owner's | filled | refused |
  | Fortinet FortiOS | name | nothing | refused | refused |

  Sources:
  - Cisco, *IOS IP SLAs Command Reference*, `ip sla`, `icmp-echo`, `ip sla schedule`: the operation is a number.
    *IP Addressing Configuration Guide, IOS XE 17*, "Configuring IP SLAs ICMP Echo Operations": `tag` and `owner`
    are optional settings. A scheduled operation cannot be edited, so the driver removes it and
    makes it again; for a probe without a label it would do so under the same number.
  - Ekinops, *OneOS6 Data Book*, "Response Time Reporter": session number; `owner` and `tag` are free texts.
    The device's YANG module `oneos-rtr` gives the session number as the only list key.
  - MikroTik, *RouterOS CLI Reference*, `tool/netwatch`: "unnamed probes log their type and host instead";
    type `simple` is the default and is a "simplified ICMP probe".
  - H3C, *NQA commands*, `nqa entry`: administrator name and operation tag.
  - Huawei, *NetEngine AR600, AR6100, AR6200 and AR6300 Command Reference*, `nqa`: administrator and test name.
  - Juniper, *Junos CLI Reference*, `probe`: "The owner name combined with the test name represent a single
    RPM configuration instance".
  - Nokia, *MD-CLI Command Reference*, `configure saa owner test`: both parts are list keys. The packet count
    defaults to 5, and the record states one packet per run. Most tests of another owner will therefore make
    `list_probes` raise there; this is the strongest case for `list_probe_keys`.
  - Fortinet, *FortiOS CLI Reference*, `config system link-monitor`: one name.

  Unverified, each with its device check:
  - Cisco IOS XE: whether an operation at the default frequency prints it. Check: create one without the
    line and read the running configuration.
  - Cisco IOS XE: whether a track object survives when its operation is removed and made again under the same
    number. Check: do so and read the track object.
  - MikroTik RouterOS: whether the identifier stays the same over a reboot. Check: read it before and after.
  - Juniper Junos: which type a test without a stated probe type has. Check: commit one and read its results.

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

  > ``probe``, ``probe_owner`` and ``probe_id`` are the ``name``, ``owner`` and ``probe_id`` of the
  > ``ProbeConfig`` the route follows, with the same meaning of ``None`` in each. A read fills all that the
  > family has. The route follows no probe where ``probe`` and ``probe_id`` are both ``None``.
  > ``probe_owner`` without ``probe`` is a caller error (``ValueError``). On a write, ``probe_id`` beside a
  > ``probe`` only tells apart two held probes of that label; otherwise it makes no statement.
  > ``probe_id`` alone names a probe without a label, and one that has a label is refused per value. The number
  > of a tracking object that stands between the route and the probe is neither field.

  A write that names a probe the device does not hold stays a `KeyError`. Writing both as `None` over a held
  route releases it from its probe, as `probe=None` does today. A route bound to something other than an
  ICMP-echo probe still makes the read raise.
- **The other form**: one field of type `ProbeKey`. It would change the type of `probe`, which tests write as a name.
- **Mechanism**: `defaulted field`.
- **Placement**: contract, `packages/testprotocols`.
- **Affected**: none for a 0.13.0 caller: the record had no probe then, and both fields have a default. All
  drivers of `StaticRoutes` accept the fields. Five router drivers fill one of them; the others refuse a value,
  as they refuse `probe` today.
- **Neutrality evidence**:

  | Family | How a route names the probe | Field filled |
  | --- | --- | --- |
  | Huawei VRP | the route line: `track nqa` with administrator and test name | `probe_owner` |
  | Juniper Junos | `rpm-tracking`: `rpm-probe` with the owner, `rpm-test` with the test | `probe_owner` |
  | H3C Comware 7 | a track entry that names administrator and operation tag | `probe_owner` |
  | Cisco IOS XE | a track object that names the operation number | `probe_id` |
  | Ekinops OneOS6 | a track object that names the session number | `probe_id` |
  | Nokia SR OS, MikroTik RouterOS, Fortinet FortiOS | no binding to such a probe | refused, as `probe` is |

  Sources: Huawei, the command reference of P1, `ip route-static`; Juniper, *Junos CLI Reference*,
  `rpm-tracking`; H3C, *Track commands*, `track nqa`, and *Static routing commands*, `ip route-static`; Cisco,
  *IOS IP Application Services Command Reference*, `track ip sla`; Ekinops, *OneOS6 Data Book*, the chapter on
  event tracking. The appliance and switch drivers refuse `probe` today and refuse the two fields with it.

### P3 — capability protocol `StaticRoutes`: the routes of every service network

- **Item**: P3, `StaticRoutes.list_static_routes`, with the reach of `add_static_route` and
  `remove_static_route`.
- **Need**: an appliance has a network for staff and one for guests, each with its own routes. A wrong route in
  the guest network sends its traffic to the staff gateway. A test lists the static routes, sees those of the
  staff network only, and passes. Checked, and why it fails: the record already has `vrf`, but two drivers
  report only the network their inventory names, and the docstring allows it. `RoutingRead` shows routes in
  use, not those configured.
- **Proposed design**: no signature and no field changes.

  *Docstring of `list_static_routes`*, the paragraph that starts "On a family that ``GAPS.md`` (2026-12-26" is
  **replaced** by:

  > The routes of every part of the device with its own routes are reported, each with its ``vrf``, whichever
  > one the driver's inventory names. On one router family that ``GAPS.md`` (2026-12-26, "objects that a read
  > leaves out on some families") counts for this member, a route of another logical device on the same router
  > is left out, for now; the driver's docstring says so.

  *Docstring of `StaticRoute`*, **added** to the paragraph on ``vrf``:

  > On an appliance that divides its networks into numbered or named parts, ``vrf`` is that part's number as
  > text, or its name, as the family identifies it. ``None`` is the part the driver works in by default: the
  > device's default one, or the one the driver's inventory names where the family has no default. The driver's
  > docstring says which. A call that gives that part by its own number or name is refused per value, the
  > message pointing to ``None``.

  *The same paragraph*, **replacing** "A family that numbers its instances reports instance 0 as ``None``":

  > A family that numbers its instances reports instance 0 as ``None``, unless ``None`` is another part by the
  > sentence above; instance 0 then reads ``"0"``.

- **What a write and a removal do.** Both already take `vrf` as part of the key. The two drivers refuse every
  value but `None` today; they now write into, and remove from, the part named. One the device does not hold is
  a `KeyError`; the call never creates it. A route is never moved: the same destination in two parts is two routes.
- **One route that cannot be read.** A route bound to a health check, in any part, now makes the whole list
  raise. Adding and removing another route by its key goes on working.
- **The other form**: an argument `list_static_routes(vrf=...)`. A route in a part the test does not expect
  would stay unseen.
- **Mechanism**: `driver-only`, with the docstring change that ends the interim.
- **Placement**: contract docstring; the work is in two reference drivers.
- **Affected**: no signature. The managed router, the switch tier with routing, the SD-WAN appliance and the WAN
  edge compose the capability. **Consumer action** for a 0.13.0 caller: on the two families the list can be
  longer; a test that compares the whole list filters on `vrf is None`; a clean-up that removes every listed
  route now also reaches the other parts, so it should remove only the routes it added. One inventory entry is
  new on one family (below). The `GAPS.md` entry loses its probe bullet and the appliance half of its route
  bullet.
- **Neutrality evidence**: the five reviewed appliance families.

  | Family | The parts | Today | With P3 |
  | --- | --- | --- | --- |
  | Cisco Catalyst SD-WAN | service VPNs, by number; transport VPN 0; management VPN 512 | one service VPN; with several, every call raises | every service VPN; `None` is the one the inventory names |
  | VeloCloud SD-WAN | segments, by name | Global Segment, IPv4 only | every segment, IPv4 and IPv6; `None` is the Global Segment |
  | Fortinet FortiGate | VRFs, by number | every VRF, IPv4 only; the docstring says so | unchanged |
  | Palo Alto Networks Prisma SD-WAN | VRF contexts | every one | unchanged |
  | Cisco Meraki MX | one route table | all; another `vrf` refused | unchanged |

  Sources and limits:
  - Cisco, *Catalyst SD-WAN Configuration Groups Reference Guide*, "Service VPN", tables "Basic Configuration"
    and "Route": each service VPN has a number and its own static routes. The Manager API lists the VPN
    parcels of a service profile. The driver does not hide the others in silence: with two service VPNs it
    cannot tell which one `None` means, and raises. Its inventory therefore gains the number of that VPN.
    `Bgp.list_bgp_processes` already reports the transport VPN as `"0"`, and a route there reads the same.
  - VMware, *SD-WAN Orchestrator Portal API Guide*, `device_settings_segment`: each segment holds its own IPv4
    and IPv6 route lists. *SD-WAN Administration Guide*, "Configure Static Route Settings": the page is set per
    segment, the Global Segment by default. `Bgp.list_bgp_processes` already reports a segment by its name.
    The driver reads no IPv6 route today and its docstring does not say so; P3 includes them.
  - Routers and switches report every routing instance already; the logical device named above is the one
    exception.

  Unverified, each with its check:
  - Cisco Catalyst SD-WAN: the field names of static routes in the transport and management VPN parcels.
    Check: read both parcels of a device that has a static route in each. Until then the driver says in its
    docstring that it reads neither.
  - Cisco Catalyst SD-WAN: whether a VPN number can be held as a device variable. Such a VPN has no number to
    report, so the list raises. Check: create one from a variable and read the parcel.
  - VeloCloud SD-WAN: whether two segments can carry one name. Check: try to create the second. If they can,
    the read raises naming both.

## Open choices for the maintainer

1. **`list_probe_keys` (P1).** Recommended: add it. Without it, one unreadable probe of another owner hides the
   names of all others, and on one family that will be the usual case. The alternative is no new member: the
   error text names the probe, and a test reads the probes it knows by name.
2. **The source interface of a probe.** Three of the eight router families let a probe name an interface as its
   source, and a fourth binds the probe to an interface. It is the most common setting that makes `list_probes`
   raise. Recommended: add `source_interface: str | None = None` to `ProbeConfig` with this change, `None`
   meaning that the probe names none. It is not part of P1 above, since it goes beyond the need decided.
3. **What `vrf=None` means on the family with numbered service VPNs (P3).** Recommended: the service VPN the
   inventory names, with the transport VPN as `"0"`, as `Bgp` does. The alternative is `None` for VPN 0, as
   `SyslogServer.vrf` does on that family. It would refuse or redirect every route that tests write there today.

## Verification

- With the implementation: the managed router conformance tests for the changed signatures; for each driver,
  the cases named under *Affected*, and `set_probe(get_probe(...))` sends nothing on a probe with a named owner
  and on one without a label.
