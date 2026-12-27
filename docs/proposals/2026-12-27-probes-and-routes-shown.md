# Proposal: show every probe, and every static route of an appliance

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `probes-and-routes-shown` — maintainer-originated: a test sees every ICMP-echo probe and every static route the device holds, whoever made it and whichever network it is in, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

Two list reads leave objects out today, and their docstrings say so "for now":

- `ReachabilityProbe.list_probes` leaves out a probe that somebody else made, on seven router families. The record has
  one name; the device names a probe by two parts, by a number, or not at all.
- `StaticRoutes.list_static_routes` leaves out a route of another service network, on two appliance families.

| Item | Subject | In 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | `ProbeConfig` gains `owner` and `probe_id`; the members select by them; a new read `list_probe_keys` | no | extend |
| P2 | `StaticRoute` gains `probe_owner` and `probe_id` | the record, not its `probe` | defaulted field |
| P3 | `list_static_routes` reports the routes of every service network | yes | driver-only, with a docstring change |

P2 needs P1. P3 stands alone.

**What is decided, and what is not.** The maintainer decided on 2026-12-27 that both needs are solved before 0.14.0.
That is a decision on the need. Every name, type and sentence below is proposed here and open to the review.

**What it rests on.** `docs/proposals/2026-12-17-static-route-base-fields.md` (`StaticRoute.vrf`),
`docs/proposals/2026-12-18-own-state-per-object.md` and `docs/proposals/2026-12-25-probe-schedule.md` (`enabled`,
`schedule`). The general sentence on what `vrf` means is proposed in `docs/proposals/2026-12-27-every-rule-shown.md`,
which is not accepted yet; P3 uses it.

## Items

### P1 — capability protocol `ReachabilityProbe` and model `ProbeConfig`: every probe, by the device's own key

- **Item**: P1, capability protocol `ReachabilityProbe`, model `ProbeConfig`, new model `ProbeKey`.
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

  @dataclass(frozen=True, kw_only=True)
  class ProbeKey:                         # models/router.py
      name: str | None
      owner: str | None
      probe_id: str | None

  class ReachabilityProbe(Protocol):      # set_probe and list_probes are unchanged
      def list_probe_keys(self) -> list[ProbeKey]: ...              # new
      def get_probe(
          self, name: str | None = None, *, owner: str | None = None, probe_id: str | None = None
      ) -> ProbeConfig: ...
      # remove_probe (-> None) and get_probe_state (-> ProbeState) take the same three arguments
  ```

  *Docstring of `ProbeConfig`*, **replacing** "*name* is the key." and the sentence that neither field is part of the
  key:

  > A probe is identified as the device identifies it. On a family that names its probes the key is ``(owner, name)``.
  > On a family that numbers them the key is ``probe_id``, and ``name`` is a label. ``name`` is ``None`` where the
  > device holds no name for the probe. ``owner`` is the first part of a two-part name. ``None`` is the owner the
  > driver writes under, which its docstring names; a read reports that owner as ``None``, and a call that gives it by
  > name is refused per value, the message pointing to ``None``. On a family whose probes have a one-part name or a
  > number, ``owner`` reads ``None`` and any other value is refused per value. A free text that the device calls
  > "owner" and that is no part of its key is not this field. ``probe_id`` is the number or identifier the device
  > keeps the probe under, in the device's own words. A read fills it on every probe of a family that has one. On a
  > family without one it reads ``None``, and any other value is refused per value.

  *Docstring of `ReachabilityProbe`*, **added** to the module text in the place of "keyed by name":

  > *Which probe a call is about.* ``name`` with ``owner`` selects the probe of that name. ``probe_id`` selects the
  > probe of that identifier. Given together, both must fit the same probe. At least one of ``name`` and ``probe_id``
  > is given (``ValueError``). No probe fits: ``KeyError``. Two or more fit, which happens where the name is a label
  > only: the call is refused per value, naming their identifiers, and nothing is changed.

  *Docstring of `list_probes`*, the paragraph that starts "On a family that ``GAPS.md`` (2026-12-26" is **replaced**
  by:

  > Every ICMP-echo probe is reported, whoever made it, with or without a name, running or not. Two probes with one
  > label are two records, told apart by ``probe_id``. The driver leaves out no ICMP-echo probe because it made it
  > itself: a probe that another member holds for the length of one call is listed while the device holds it. One
  > probe that the record cannot state makes this read raise, naming it; ``list_probe_keys`` still names every probe,
  > and ``get_probe`` reads each of the others.

  *Docstring of `list_probe_keys`*, **new**:

  > Return the key of every ICMP-echo probe the device holds; ``[]`` = none. It reads no other setting, so a probe
  > whose settings ``ProbeConfig`` cannot state is named here like any other. The three fields are those of
  > ``ProbeConfig`` and fit the arguments of the same names.

  *Docstring of `set_probe`*, **replacing** the sentence on families that number their probes:

  > With a ``name``, the probe of that name (and ``owner``) is changed, or created where there is none. A family that
  > numbers its probes keeps the name in the probe's label, and the device or the driver gives the number.
  > ``probe_id`` then only tells apart two held probes of that label; otherwise it makes no statement, so a record
  > read earlier can be written back after the probe was removed. With ``name=None``, ``probe_id`` is required
  > (``ValueError``) and names a held probe without a label, which keeps its number and stays without one. No such
  > probe: ``KeyError``. The probe has a label: refused per value. A probe without a label is never created: after its
  > removal it can be written back only with a name.

- **For a test author**: `list_probes()` shows the operator's probe with `owner="noc"`, or with its `probe_id`.
  `set_probe(ProbeConfig("wan-check", "192.0.2.1", owner="noc"))` changes that probe and makes no second one.
  `remove_probe(probe_id="10")` removes probe 10, whoever made it. `get_probe("wan")` works as today.
- **One probe that cannot be read.** The rule stays: `list_probes` raises and names the probe. Open choice 2 makes
  this rarer. A test that must go on loops over `list_probe_keys()`, calls `get_probe(key.name, owner=key.owner,
  probe_id=key.probe_id)`, and handles the no-acknowledgement error of that one probe.
- **The driver's own tests.** `NetworkProbe.tcp_can_connect` and `udp_can_reach` create a device probe on several
  families and remove it in the same call. All are TCP or UDP tests, so an ICMP-echo list never holds them.
- **The other form**: one text that holds both parts (`"noc/wan-check"`, `"#10"`). It would give `name` three
  meanings, and the separator is legal inside a name on some families.
- **Mechanism**: `extend`. A field alone (rung 3) does not reach the three members that take a name. The new read is a
  method because it answers where `list_probes` has to raise.
- **Placement**: contract, `packages/testprotocols`. No `testoperations` function uses a probe or its name.
- **Affected**: no published caller: `ReachabilityProbe` and `ProbeConfig` are not in 0.13.0. The managed router
  archetype composes the capability, and eight reference drivers implement it; all eight change. Each driver test pins
  a probe of another owner or without a label, and two probes of one label where the device allows them. **Consumer
  action**, for a caller that follows `main`: `name` can now be `None`; a clean-up that removes everything
  `list_probes` returns now also removes the operator's probes, so it should remove only the names it wrote.
- **Neutrality evidence**: the eight reviewed router families. "Packets" is the number per run with its default, for
  open choice 2.

  | Family | The device's key | Left out today | Field filled | Packets | Source |
  | --- | --- | --- | --- | --- | --- |
  | Cisco IOS XE | operation number; `tag`, `owner` are free texts | no tag, or no printed frequency | `probe_id` | no setting | *IOS IP SLAs Command Reference*, `ip sla`, `icmp-echo` |
  | Ekinops OneOS6 | session number; `tag`, `owner` are free texts | no tag | `probe_id` | no setting for an echo | *OneOS6 Data Book*, "Response Time Reporter"; YANG module `oneos-rtr` |
  | MikroTik RouterOS | the router's identifier; the name is optional | no name, or the default type `simple` | `probe_id` | 10; none for `simple` | *RouterOS CLI Reference*, `tool/netwatch` |
  | H3C Comware 7 | administrator and operation tag | another administrator's | `owner` | 1 | *NQA commands*, `nqa entry`, `probe count` |
  | Huawei VRP | administrator and test name | another administrator's | `owner` | 3 | *NetEngine AR600 Command Reference*, `nqa`, `probe-count` |
  | Juniper Junos | owner and test | another owner's | `owner` | `probe-count`; default on no page read | *Junos CLI Reference*, `probe`, `test` |
  | Nokia SR OS | owner and test | another owner's | `owner` | 5 | *MD-CLI Command Reference*, `configure saa owner test` |
  | Fortinet FortiOS | name | nothing | none | no setting; its `probe-count` is a window for the figures | *FortiOS CLI Reference*, `config system link-monitor` |

  - Source interface: Cisco IOS XE (`icmp-echo … source-interface`), H3C Comware 7 (`source interface`) and Huawei VRP
    (`source-interface`) hold one, and each driver raises over it. The `srcintf` of Fortinet FortiOS is another
    setting: "Interface that receives the traffic to be monitored".
  - Packets: only the Nokia SR OS driver raises over a count other than 1, so nearly every foreign test there raises.
    The drivers of H3C Comware 7, Huawei VRP and MikroTik RouterOS leave the count out and say so.
  - Unverified, Nokia SR OS: a continuous test states the time between two echoes, not between two runs. Check: run
    one with 5 echoes at an interval of 10 seconds, and measure from run to run.
  - Unverified, Cisco IOS XE: whether an operation at the default frequency prints it (create one without the line and
    read it back), and whether a track object survives when its operation is made again under the same number, which a
    change of a probe without a label needs (do so and read the track object).
  - Unverified, MikroTik RouterOS: whether the identifier survives a reboot (read it before and after).
  - Unverified, Juniper Junos: the type of a test without `probe-type`; the reference lists the types and no default
    (commit one and read its results). Until then such a test makes the read raise and is not dropped.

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
  > the route follows, with the same meaning of ``None`` in each. A read fills all that the family has. The route
  > follows no probe where ``probe`` and ``probe_id`` are both ``None``. ``probe_owner`` without ``probe`` is a caller
  > error (``ValueError``). On a write, ``probe_id`` beside a ``probe`` only tells apart two held probes of that
  > label; otherwise it makes no statement. ``probe_id`` alone names a probe without a label, and one that has a label
  > is refused per value. The number of a tracking object that stands between the route and the probe is neither
  > field.

  A write that names a probe the device does not hold stays a `KeyError`. Writing both as `None` over a held route
  releases it from its probe, as `probe=None` does today. A route bound to something other than an ICMP-echo probe
  still makes the read raise.
- **The other form**: one field of type `ProbeKey`. It would change the type of `probe`, which tests write as a name.
- **Mechanism**: `defaulted field`.
- **Placement**: contract, `packages/testprotocols`.
- **Affected**: none for a 0.13.0 caller: the record had no probe then, and both fields have a default. All drivers of
  `StaticRoutes` accept the fields. Five router drivers fill one of them; the others refuse a value, as they refuse
  `probe` today.
- **Neutrality evidence**: how a route names the probe.
  - `probe_owner` is filled by Huawei VRP (`ip route-static … track nqa`: administrator and test name), H3C Comware 7
    (*Track commands*, `track nqa`: administrator and operation tag) and Juniper Junos (`rpm-tracking`: `rpm-probe`,
    "a valid RPM probe owner", and `rpm-test`; one pair per next hop, up to 16 next hops, and each next hop is one
    record).
  - `probe_id` is filled by Cisco IOS XE (*IOS IP Application Services Command Reference*, `track ip sla`: the
    operation number) and Ekinops OneOS6 (*OneOS6 Data Book*, event tracking: the session number).
  - The other three router families, and the appliance and switch drivers, refuse both, as they refuse `probe` today.

### P3 — capability protocol `StaticRoutes`: the routes of every service network

- **Item**: P3, `StaticRoutes.list_static_routes`, with the reach of `add_static_route` and `remove_static_route`.
- **Need**: an appliance has a network for staff and one for guests, each with its own routes. A wrong route in the
  guest network sends its traffic to the staff gateway. A test lists the static routes, sees those of the staff
  network only, and passes. Checked, and why it fails: the record already has `vrf`, but two drivers report only the
  network their inventory names, and the docstring allows it. `RoutingRead` shows routes in use, not those configured.
- **Proposed design**: no signature and no field changes.

  *Docstring of `list_static_routes`*, the paragraph that starts "On a family that ``GAPS.md`` (2026-12-26" is
  **replaced** by:

  > The routes of every part of the device with its own routes are reported, each with its ``vrf``, whichever one the
  > driver's inventory names. On one router family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on
  > some families") counts for this member, a route of another logical device on the same router is left out, for now;
  > the driver's docstring says so.

  *Docstring of `StaticRoute`*, **added** to the paragraph on ``vrf``:

  > On an appliance ``vrf`` is the number, as text, or the name of a service network. ``None`` is the one the driver
  > works in by default, which its docstring names. That one's own number or name is refused per value, the message
  > pointing to ``None``.

  *The same paragraph*, **replacing** "A family that numbers its instances reports instance 0 as ``None``":

  > A family that numbers its instances reports instance 0 as ``None``, unless ``None`` is another one there; instance
  > 0 then reads ``"0"``.

- **What a write and a removal do.** Both already take `vrf` as part of the key. The two drivers refuse every value
  but `None` today; they now write into, and remove from, the part named. One the device does not hold is a
  `KeyError`; the call never creates it. A route is never moved: the same destination in two parts is two routes.
- **One route that cannot be read.** A route bound to a health check, in any part, now makes the whole list raise.
  Adding and removing another route by its key goes on working.
- **The other form**: an argument `list_static_routes(vrf=...)`. A route in a part the test does not expect would stay
  unseen.
- **Mechanism**: `driver-only`, with the docstring change that ends the interim.
- **Placement**: contract docstring; the work is in two reference drivers.
- **Affected**: no signature. The managed router, the switch tier with routing, the SD-WAN appliance and the WAN edge
  compose the capability. **Consumer action** for a 0.13.0 caller: on the two families the list can be longer; a test
  that compares the whole list filters on `vrf is None`; a clean-up that removes every listed route now also reaches
  the other parts, so it should remove only the routes it added. One inventory entry is new on one family (below). The
  `GAPS.md` entry loses its probe bullet and the appliance half of its route bullet.
- **Neutrality evidence**: the five reviewed appliance families. Routers and switches report every routing instance
  already, but for the logical device named above.
  - Cisco Catalyst SD-WAN: service VPNs by number, the transport VPN 0 and the management VPN 512, each with its own
    `ipv4Route` and `ipv6Route` lists (*Configuration Groups Reference Guide*, "Service VPN"; Cisco's public Terraform
    provider for Catalyst SD-WAN, definitions "Service LAN VPN", "Transport WAN VPN" and "Transport Management VPN").
    Today the driver reads one service VPN and raises where there are two, since it cannot tell which one `None`
    means. Its inventory gains that number. The other VPNs read by number, `"0"` and `"512"` included, as
    `Bgp.list_bgp_processes` already does for `"0"`. A VPN number can be a device variable (Cisco's public
    `catalystwan` SDK, the service VPN model); such a VPN has no number to report, so the list raises, naming it.
  - VeloCloud SD-WAN: segments by name, each with IPv4 and IPv6 routes (*SD-WAN Orchestrator Portal API Guide*,
    `device_settings_segment`). Today the driver reads the Global Segment's IPv4 routes only. `None` stays the Global
    Segment. Unverified: whether two segments can carry one name (try to create the second); if so, the read raises,
    naming both.
  - Fortinet FortiGate (VRFs by number) and Palo Alto Networks Prisma SD-WAN (VRF contexts): every one is reported
    already. Cisco Meraki MX has one route table and refuses another `vrf`. Unchanged.

## Open choices for the maintainer

1. **`list_probe_keys` (P1).** Recommended: add it. Even with choice 2, one probe that cannot be read hides the names
   of all others. The alternative is no new member: the error text names the probe, and a test reads the probes it
   knows by name.
2. **Two more settings of a probe, so that most probes of other owners can be read.** Without them P1 often turns a
   missing probe into a read that raises. Recommended: add both to `ProbeConfig`, keyword-only, with P1.

   ```python
   source_interface: str | None = None
   echo_count: int | None = None  # ICMP echoes per run, 1 or more
   ```

   - `source_interface`: the interface whose address the probe sends from; three families hold it. `None` means that
     the probe names none, on a read and on a write, as for `source`. A family that holds only one of the two refuses
     both together per value.
   - `echo_count`: named after `ProbeSpan.LATEST_ECHO`. Five families hold it, with documented defaults of 1, 3, 5 and
     10, and one not found. A read gives the number held or the documented default, and `None` where neither states
     one. `None` on a write makes no statement: a held probe keeps its number, and a new one gets the number the
     driver's docstring names. A family without the setting refuses a number per value; one below 1 is a `ValueError`.
   - *What still raises after that*: a host name as target; a delayed or random start; an interval that is not in
     whole seconds; no stated interval (up to two families); several targets in one probe (one family); a timeout not
     below the interval (one family).
   - *One case stays open.* On the family with the default of 5, a probe that runs once becomes readable. One that
     runs continuously states the time between echoes, not between runs, so `interval_s` cannot be stated and the read
     still raises. If the device check in P1 shows that a run takes the count times that interval, the driver reports
     the product, and these probes are readable too.
3. **What `vrf=None` means on the family with numbered service VPNs (P3).** Recommended: the service VPN the inventory
   names, with the transport VPN as `"0"`, as `Bgp` does. The alternative is `None` for VPN 0, as `SyslogServer.vrf`
   does on that family. It would refuse or redirect every route that tests write there today.
