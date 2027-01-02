# Capability granularity split log

Per the architecture rule: capability protocols bundle by coherent telco domain;
splits and merges land on tracked evidence (consumer signal, design review).
This file records the evidence.

Format per entry:

```
## YYYY-MM-DD — <protocol-or-method-set> moved <from> → <to>

**Signal:** <consumer-or-reviewer-quote-or-summary>
**Decision:** move / keep / defer
**Rationale:** <why>
**Migration impact:** <which consumers / tests / drivers needed updates>
```

---

## 2026-05-02 — `netem: NetemController` removed from `SdwanRouterDevice`

**Signal:** During Phase 5 cutover (sdwan-digital-twin example) the must-fix
review noted that `LinuxSdwanRouter` does not provide a `netem` capability
namespace. Inspection of the testbed showed netem is applied via separate
`LinuxTrafficController` devices sitting between the SDWAN router and its
WAN peers, not on the router itself.

**Decision:** Remove `netem: NetemController` from the `SdwanRouterDevice`
archetype. NetemController stays on `TrafficControllerDevice` where it
actually lives.

**Rationale:**
- The predecessor templates pool's `linux_sdwan_router` registration (since superseded by testprotocols device types) listed
  `NetemController` as a template, but no driver implemented it on the
  router itself. The verbatim Task 8 conversion preserved the over-broad
  shape; the cutover surfaced that no consumer actually expected the
  router to shape its own traffic.
- Real-world testbeds put netem on intermediate traffic shapers (sitting
  between the device-under-test and its peers), not on the device itself.
  Asking an SDWAN router to also be its own traffic shaper conflates
  separate concerns.
- Tests requiring impaired WAN conditions still get them — via the
  `TrafficControllerDevice` archetype on `wan1_tc` / `wan2_tc` — which
  is exactly how the sdwan-digital-twin scenarios are written today.

**Methods affected:** none on the router itself (the netem attribute
was never wired up). Removing the requirement aligns the contract with
the de-facto driver shape.

**Migration impact at this point:**
- testprotocols `SdwanRouterDevice` shape narrowed from 7 attributes to 6.
- Per-archetype test in `test_device_types.py` updated.
- Plugin's `LinuxSdwanRouter` no longer needs to wrap or stub-out a
  netem capability that has no LinuxDevice methods to delegate to.
- Future tests that DO want a router with built-in impairment can
  define a plugin-local `<X>SdwanRouterDevice(SdwanRouterDevice,
  Protocol): netem: NetemController` extension and ship a driver that
  implements it.

---

## 2026-05-02 — MAC ACL methods moved `WifiStations` → `WifiBss`

**Signal:** During Task 9 (manual review and acceptance gate of the ABC →
Protocol migration), the reviewer flagged: *"Currently, set_acl_mode,
add_acl_entry, etc., live in WifiStations. While they do filter stations
(MACs), an ACL is fundamentally a configuration property of the BSS's
authorization scheme. It might conceptually belong in WifiBss alongside
set_security()."*

**Decision:** Move the 5 ACL methods from `WifiStations` to `WifiBss`.
Done as a separate commit on top of the Task 8 verbatim conversion.

**Rationale:**
- All 5 ACL methods were already keyed by BSS (`bss_name: str` was the first
  parameter on every one), not by station MAC. They configure the BSS's
  admission policy, not station state.
- Sit alongside `set_security` (WPA/WPA3/EAP authentication scheme) and
  `set_captive_portal` (post-association authorization) — same logical
  layer of "how does this BSS decide who gets in?".
- `WifiStations` retains only truly station-scoped operations:
  `list_associated_stations`, `get_station`, `disconnect_station`.
- Source ABCs in the predecessor templates pool (superseded by testprotocols device types) had this granularity wrong; preserved
  verbatim by Task 8's mechanical conversion. The migration is the
  natural place to correct it before consumers depend on the bad shape.

**Methods moved (5):**
- `set_acl_mode` — `WifiStations.set_acl_mode(bss_name, mode)` → `WifiBss.set_acl_mode(name, mode)`
- `add_acl_entry` — `WifiStations.add_acl_entry(bss_name, mac)` → `WifiBss.add_acl_entry(name, mac)`
- `remove_acl_entry` — `WifiStations.remove_acl_entry(bss_name, mac)` → `WifiBss.remove_acl_entry(name, mac)`
- `clear_acl` — `WifiStations.clear_acl(bss_name)` → `WifiBss.clear_acl(name)`
- `get_acl` — `WifiStations.get_acl(bss_name) -> WifiAcl` → `WifiBss.get_acl(name) -> WifiAcl`

**Parameter rename:** `bss_name` → `name` for consistency with the rest of
`WifiBss` (every other method uses `name: str` as the BSS identifier).
No semantic change.

**Import migration:** `WifiAcl` (from `testprotocols.models.wifi`) moved
its only consumer from `wifi_stations.py` to `wifi_bss.py`.

**Migration impact at this point in the migration:**
- No drivers or operations consume these methods yet (testprotocols is
  pre-1.0; consumers will be updated in Phase 4-5 when vitro-bdd
  examples flip to the new stack).
- Tests for `WifiStations` and `WifiBss` (Task 13's scope) will need to
  be split accordingly.

**Module docstrings updated** in both `wifi_stations.py` and `wifi_bss.py`
to reflect the new boundaries; the wifi_stations docstring includes a
forward reference: *"Per-BSS MAC ACL administration (set_acl_mode,
add_acl_entry, etc.) lives on the WifiBss template — see SPLITS.md
for the rationale."*

---

## 2026-05-11 — `PortForwarding` folded into a new `Firewall(PacketFilter, Protocol)` bundle

**Signal:** Architecture / code divergence review (vitro-bdd
`docs/architecture/architecture-overview.md` describes a single `Firewall`
protocol bundling packet rules, port forwards, and zones, with `Nat` /
`Conntrack` as separate siblings; the actual code inherited the verbatim
five-way split from the predecessor templates-pool ABCs — `PacketFilter`,
`PortForwarding`, `FirewallZones`, `Nat`, `Conntrack`). Design review
landed on a four-bundle / five-symbol shape: bundle packet rules + port
forwards by coherent telco domain, keep zones / NAT / conntrack split
on structural-shape grounds, and retain `PacketFilter` as the universal
narrow base for non-gateway archetypes.

**Decision:** Create `Firewall(PacketFilter, Protocol)` and
`FirewallWhiteBox(Firewall, Protocol)`. Delete the standalone
`PortForwarding` protocol. Migrate `CpeDevice` from `packet_filter` +
`port_forwarding` attributes to a single `firewall: Firewall` attribute.
Other archetypes (`ClientDevice`, `WanDevice`, `InfraDevice` variants,
`AcsDevice`, `ProvisionerDevice`, `LanClientDevice`, `WanServerDevice`)
keep their existing `packet_filter: PacketFilter` attribute — they are
not gateways and do not provide port forwarding.

**Rationale:**
- UCI's `firewall` config and TR-181's `Device.Firewall.*` subtree both
  treat packet rules and port forwards as one subsystem; an
  `iptables-save` dump captures both in one stream. Admins reason about
  them together. No realistic gateway driver implements one without the
  other.
- Zones, NAT, conntrack remain split because zone-aware vs flat-chain,
  gateway vs host, stateful vs stateless are real structural shape
  differences — the registration-gate `isinstance` check flags missing
  capability at startup rather than at first call.
- Non-gateway devices (clients, DHCP servers, ACS instances) have
  iptables rules but no port forwarding. Keeping `PacketFilter` as the
  narrow base preserves clean shape for endpoints; the gateway tier sits
  one Liskov step above as `Firewall(PacketFilter, Protocol)`.
- Protocol inheritance mirrors the existing
  `class FirewallWhiteBox(Firewall, Protocol)` pattern: tier
  relationships use Protocol inheritance, cross-domain mixins do not.

**Methods affected (7 moved):**
- `add_port_mapping` — `PortForwarding.add_port_mapping(mapping)` → `Firewall.add_port_mapping(mapping)`
- `remove_port_mapping` — `PortForwarding.remove_port_mapping(name)` → `Firewall.remove_port_mapping(name)`
- `list_port_mappings` — `PortForwarding.list_port_mappings()` → `Firewall.list_port_mappings()`
- `get_port_mapping` — `PortForwarding.get_port_mapping(name)` → `Firewall.get_port_mapping(name)`
- `set_port_mapping_enabled` — `PortForwarding.set_port_mapping_enabled(name, enabled)` → `Firewall.set_port_mapping_enabled(name, enabled)`
- `set_dmz_host` — `PortForwarding.set_dmz_host(host)` → `Firewall.set_dmz_host(host)`
- `get_dmz_host` — `PortForwarding.get_dmz_host()` → `Firewall.get_dmz_host()`

No signature changes. The `PortMapping` data model in
`models/firewall.py` is unchanged.

**Migration impact at this point:**
- `testprotocols`:
  - `port_forwarding.py` deleted.
  - `firewall.py` created.
  - `__init__.py` exports updated.
  - `devices/cpe.py` swapped `packet_filter` + `port_forwarding` for `firewall: Firewall`.
  - `tests/test_firewall_templates.py` swapped `PortForwarding` row for `Firewall` row + added inheritance assertions.
  - `tests/test_device_types.py` updated for new CpeDevice attribute set.
  - Sibling-module docstring cross-references refreshed.
- `vitro-bdd`:
  - Architecture doc edits per the design spec.
  - No driver in any example currently imported `PortForwarding` — zero-cost migration on the consumer side.
- `vitro-commons`, `vitro`, `pytest-vitro`, `boardfarm`, `boardfarm-bdd`,
  `vitro-linux-bases`: no references — out of scope.

**Design spec:**
vitro-bdd `docs/superpowers/specs/2026-05-11-firewall-protocol-bundling-design.md`.

---

## 2026-05-12 — `Tr069Gui` deleted; ACS-side inventory/state folded into `Tr069Server`

**Signal:** Usefulness review of `Tr069Gui` against `Tr069Server`. Of the 16
methods on `Tr069Gui`, six were pure `_via_gui` duplicates of existing CWMP
RPCs (`reboot_device_via_gui` ↔ `Reboot`, `get_device_parameter_via_gui` ↔
`GPV`, `set_device_parameter_via_gui` ↔ `SPV`, `trigger_firmware_upgrade_via_gui`
↔ `Download`, `factory_reset_via_gui` ↔ `FactoryReset`,
`verify_firmware_version_via_gui` ↔ `GPV` + compare). `verify_device_online`
was already covered by the operations-layer helper `is_cpe_online` in
`testoperations/tr069_server.py:13` (probe-by-GPV plus a poll). The remaining
methods (session control, ACS inventory, per-CPE connection state) were either
genuinely ACS-side server state — not GUI-specific — or driver-internal
concerns that no protocol consumer needs to type.

**Decision:**
1. Delete `Tr069Gui` entirely.
2. Fold the genuinely-new ACS-side methods into `Tr069Server` under
   capability-shaped names (no `_via_gui` suffix; no GUI vocabulary).
3. Treat "GUI" as a driver-internal route — like CWMP NBI or REST. Tests
   call `acs.tr069_server.list_cpes()`; the driver decides which transport
   fulfils it. Session lifecycle (login/logout) is therefore a
   driver-internal concern, not a protocol surface. `GuiSession` is *not*
   added to `testprotocols` — YAGNI until ≥2 consumers reinvent it
   independently.
4. Drop `tr069_gui: Tr069Gui` from `AcsDevice` without replacement.

**Rationale:**
- CWMP has no concept of an ACS-side device registry — `search_device`,
  `get_device_count`, `filter_devices`, `delete_device_via_gui` filled a
  genuine gap, but conflating that gap with "GUI" obscured what the
  methods actually do. They belong on the server protocol, named for
  the capability, not the transport.
- The BDD usage at `boardfarm-bdd/tests/step_defs/acs_gui_steps.py`
  confirmed that `get_device_status` is ACS-side connection state plus
  cached metadata (the offline scenario reads the same fields after the
  CPE drops off), not CPE-side parameters. The new `CpeConnectionStatus`
  dataclass models this with `online: bool`, `last_inform_time`, and
  cached `manufacturer` / `model` / `serial_number` / `hardware_version` /
  `software_version` — all `Optional` so an ACS that has never seen the
  CPE can still return a valid object.
- `last_inform_time` was originally a separate method on the GUI; folded
  into `CpeConnectionStatus` since it shares the same ACS-side bookkeeping
  bucket and the BDD details-page view always queries both pieces
  together.
- "CPE" follows TR-069 §2 (any CWMP-managed device). A one-line docstring
  clarification at the top of `tr069_server.py` records this for readers
  who might assume the term is narrower.

**Methods affected:**

Net-new on `Tr069Server` (3 additions):
- `list_cpes(criteria=None) -> list[str]` — replaces `search_device`,
  `get_device_count`, and `filter_devices` from `Tr069Gui` (count via
  `len(...)`, existence via `cpe_id in ...`).
- `delete_cpe_record(cpe_id) -> bool` — replaces `delete_device_via_gui`.
  Dropped the GUI-only `confirm=True` flag.
- `get_cpe_connection_status(cpe_id) -> CpeConnectionStatus` — replaces
  `get_device_status` and `get_last_inform_time` (folded into the model).

Deleted with no replacement (driver-internal or covered elsewhere):
- `login`, `logout`, `is_logged_in` — driver-internal session lifecycle.
- `reboot_device_via_gui`, `factory_reset_via_gui`,
  `get_device_parameter_via_gui`, `set_device_parameter_via_gui`,
  `trigger_firmware_upgrade_via_gui`, `verify_firmware_version_via_gui`
  — already covered by `Reboot`, `FactoryReset`, `GPV`, `SPV`, `Download`,
  `GPV` on `Tr069Server`. Use those via whichever route the driver chose.
- `verify_device_online` — covered by `testoperations/tr069_server.py:13`
  `is_cpe_online` plus a poll-loop at the operations layer.

**Migration impact at this point:**
- `testprotocols`:
  - `tr069_gui.py` deleted.
  - `models/tr069.py` created with `CpeConnectionStatus`.
  - `models/__init__.py` exports `CpeConnectionStatus`.
  - `tr069_server.py` gains 3 methods + a clarifying docstring on "CPE".
  - `__init__.py` exports updated (drop `Tr069Gui`).
  - `devices/infra.py` drops `tr069_gui: Tr069Gui` from `AcsDevice`.
  - `tests/test_cpe_templates.py` removes the `Tr069Gui` row, adds the
    three new methods to the `Tr069Server` expected-method set.
  - `tests/test_device_types.py` updates `AcsDevice` expected attrs.
- `boardfarm-bdd`:
  - Step definitions and feature scenarios under
    `tests/features/ACS GUI Device Management.feature` reference the
    removed protocol; out of scope for this commit, will be updated
    when those drivers are migrated. Tests that exercise login
    behaviour specifically (`UC-ACS-GUI-01-2a` Invalid Credentials) will
    need the driver to expose `login` as a concrete method — not via a
    typed `testprotocols` contract.
- Other consumers: no production driver yet implements `Tr069Gui`.

---

## 2026-06-11 — firewall-rule methods removed from `SdwanPolicyManager`

**Signal:** Designing the vendor-neutral managed-appliance archetype
(`SdwanApplianceDevice`) surfaced that `SdwanPolicyManager` bundled firewall-rule
administration (`apply_firewall_rule` / `remove_firewall_rule` /
`get_firewall_rules`) alongside SD-WAN path/SLA policy. Firewall is a separate
coherent domain — a managed appliance models it as L3 and L7 policy surfaces, not
as an attribute of its SD-WAN steering.

**Decision:** move — remove the three firewall methods from `SdwanPolicyManager`.
Firewall administration is owned by the new `l3_firewall.L3Firewall` (ordered L3
policy) and `l7_firewall.L7Firewall` (application-aware) capabilities.
`SdwanPolicyManager` retains generic policy, SLA policy, and application-flow
visibility.

**Rationale:**
- Coherent-domain bundling: path/SLA steering and packet/application firewalling
  are distinct subsystems a driver may implement independently.
- The new `SdwanApplianceDevice` composes `l3_firewall` / `l7_firewall` as
  first-class attributes; leaving firewall methods on `sdwan_policy` too would be
  redundant and ambiguous.

**Methods affected (3 removed):**
- `apply_firewall_rule(rule)` → `L3Firewall.set_outbound_rules` / `L7Firewall.set_rules`.
- `remove_firewall_rule(name)` → list-replace via the same setters.
- `get_firewall_rules()` → `L3Firewall.get_outbound_rules` / `L7Firewall.get_rules`.
The `FirewallRule` model import was dropped from `sdwan_policy_manager.py`.

**Migration impact:**
- `testprotocols`: `sdwan_policy_manager.py` slimmed; `tests/test_wan_edge_templates.py`
  expected-method set updated + an absence assertion added; docstring cross-refs
  in `packet_filter.py` and `models/firewall.py` repointed.
- `SdwanRouterDevice` (the digital twin's `linux_sdwan_router`) is unaffected at
  the **conformance** level — its `sdwan_policy` driver still *has* the methods, so
  removing them from the Protocol cannot break it. The sdwan-digital-twin example
  may need step-def migration only if it calls the removed methods *through the
  typed `sdwan_policy` attribute* (mypy-only; runtime unaffected) — separate repo,
  pre-1.0, out of scope here.

**Related:** new `SdwanApplianceDevice` archetype (`devices/sdwan.py`, registered
`sdwan_appliance`); the appliance capability family is logged in `GAPS.md`
(2026-06-11 entries) for the deferred follow-ons.

---

## 2026-06-12 — `bring_wan_down` / `bring_wan_up` moved `Router` → `WanLinkAdmin`

**Signal:** Granularity review of the appliance protocol work: *"API-managed
appliances like managed SD-WAN edges cannot administratively down their own
uplinks. Split Router into a pure read protocol and a separate link-admin
protocol implemented only by the Linux digital twin."* Corroborated by the
2026-06-12 capability validation: no reviewed managed-appliance API publishes
an admin-down operation for its own uplink, yet `Router` rides on **both**
WAN-edge archetypes, so the appliance archetype demanded two methods its
device class cannot implement.

**Decision:** move

**Rationale:** The read surface (interface status, path metrics, link health,
telemetry, routing table) is universal across WAN-edge archetypes; forced
link-down is a host-substrate lever (the twin shells `ip link set … down`).
Same boundary as the netem precedent: a capability that structurally belongs
to a different substrate does not ride on the shared protocol. `Router` is now
read-only; `WanLinkAdmin` (`wan_link_admin.py`) carries `bring_wan_down` /
`bring_wan_up` and is composed only by `SdwanRouterDevice` (`wan_admin:`).

**Migration impact:**
- `testprotocols`: `router.py` slimmed (read-only); new `wan_link_admin.py`;
  `SdwanRouterDevice` gains `wan_admin: WanLinkAdmin`; `SdwanApplianceDevice`
  unchanged (its archetype gate then asserted `wan_admin` absent; reversed 2026-12-22, below);
  `tests/test_wan_edge_templates.py` expected sets updated + absence assertion.
- `testoperations`: unaffected — `measure_failover_convergence` only reads
  `get_active_wan_interface` (impairment is injected via `NetemController`).
- The external digital-twin driver must add a `wan_admin` attribute exposing
  its existing `bring_wan_down`/`bring_wan_up` implementations before
  upgrading (pre-1.0 coordinated migration; methods themselves are unchanged).

**Update (2026-12-22, the own-state proposal, P17, round 2): reversed for the appliance
archetype.** The entry is reopened on new evidence: every reviewed appliance family now shows an
uplink's own setting in its published sources (5 of 5: on 4 the setting and its meaning are on
a page or the same operating system's page, on 1 the field is on the family's API document and
its meaning is inferred, a device check; `docs/proposals/2026-12-18-own-state-per-object.md`,
P17, Neutrality evidence). The signal's "no reviewed managed-appliance API publishes an
admin-down operation for its own uplink" no longer holds for the stored setting, so
`SdwanApplianceDevice` composes `wan_admin: WanLinkAdmin` (`extend`): `bring_wan_down` /
`bring_wan_up` switch the uplink's own setting off and on, read back as
`UplinkStatus.admin_enabled`. Link impairment stays the traffic controller's job, and the
move of the members off `Router` stands. *Breaking for driver authors*: every SD-WAN appliance
driver composes `wan_admin`, with both members implemented or both stubbed raising
`NotSupportedError`; the archetype gate (`tests/test_device_types.py`) asserts the attribute
where it asserted its absence. The appliance design's fifth-family review of 2026-06-12, that
one family publishes no operational link-down operation, stands; the stored interface setting
is what is mapped. The staging of 2026-12-20 (the members in a family's own plugin until a
second family's page) is withdrawn.

---

## 2026-06-14 — `Router` RIB read shared into a switch-scoped `RoutingRead` (implemented)

**Signal:** Managed-switch design round
(`docs/architecture/l3-switch-protocol-design.md`). A managed distribution switch routes
east-west between local SVIs; it needs the RIB **read** surface of `Router`
(`get_routing_table() -> list[RouteEntry]`) but **none** of `Router`'s
WAN-uplink methods. The RIB read is currently buried inside the WAN-edge
`Router`.

**Decision:** reshape — carve the RIB-read kernel into a switch-scoped
`RoutingRead` capability that shares the `RouteEntry` model with `Router`;
`Router` keeps its WAN-uplink methods (no carve *removal* from `Router`).

**Rationale:** Read surface is universal across routed archetypes; WAN-uplink
admin is WAN-edge-specific — the same structural-shape boundary as the
2026-06-12 `WanLinkAdmin` split. Modelling the switch against the full `Router`
shape would over-specify it with uplink methods it does not have.

**As-built (2026-06-14 — Plan 2, `feat/switch-archetypes`):**

- `RouteEntry` (`models/wan_edge.py`) gained `origin: RouteOrigin = RouteOrigin.UNKNOWN`
  (new `RouteOrigin` StrEnum: `UNKNOWN/STATIC/CONNECTED/OSPF/BGP/LOCAL` in
  `models/wan_edge.py`; re-exported from `models/switch_routing.py` for
  convenience). The field carries a **default** so both existing `RouteEntry`
  producers — `Router.get_routing_table()` (WAN edge) and
  `Bgp.get_learned_routes()` — stay source-compatible; no call-site changes
  required.
- `RoutingRead` is a **new sibling Protocol** (`routing_read.py`) with a single
  method: `get_routing_table() -> list[RouteEntry]`. `Router` is unchanged —
  it keeps all its WAN-uplink methods and its own `get_routing_table()`.
- `L3Switch` composes `routing_read: RoutingRead`; no `Router` attribute on the
  switch archetype.
- The dynamic-/learned-RIB facet is 3/6 across reviewed distribution families
  and is admitted as a per-method best-effort read (same discipline as
  `bgp.py`); the config-view read is 6/6.

**Migration impact:**
- `testprotocols`: `models/wan_edge.py` reshaped (`RouteOrigin` + `RouteEntry.origin`);
  new `routing_read.py`; `L3Switch` in `devices/switch.py`; exports in
  `__init__.py` + `models/__init__.py`. No consumer of `Router` or `Bgp` needs
  updating (default-backed field). Design record:
  `docs/architecture/l3-switch-protocol-design.md` (Status: Implemented).

---

## 2026-06-14 — `ApplianceVlans` SVI/DHCP fields shared into `RoutedInterfaces` / `InterfaceDhcp` (implemented)

**Signal:** Managed-switch design round
(`docs/architecture/l3-switch-protocol-design.md`). `appliance_vlans.VlanConfig` already
carries an SVI IP plus the `DhcpMode{SERVER,RELAY,DISABLED}` field and per-VLAN
DHCP config — almost exactly the L3-switch SVI + per-SVI DHCP shape — but it is
named and scoped for the WAN edge.

**Decision:** reshape — reuse the vocabulary, realize the switch-side shape as
sibling models. `DhcpMode` is reused, not re-declared.

**Rationale:** Same coherent concept (an L3 interface over a VLAN with optional
DHCP) on two device classes; one model, two accessors beats a greenfield
duplicate.

**As-built (2026-06-14 — Plan 2, `feat/switch-archetypes`):**

- The doc's proposed `appliance_ip → svi_ip` rename was **realized as a sibling
  model**, not a mutation of `VlanConfig`. `VlanConfig` (in
  `models/sdwan_appliance.py`) is **left untouched** — renaming its field would
  break the appliance archetype and put a switch-meaning name on an
  appliance-scoped field (zero appliance blast radius).
- `RoutedInterface` (`models/switch_routing.py`) is a **new switch-side
  dataclass** carrying `name`, `mode: InterfaceMode`, `ip_address` (neutral —
  works for SVI/routed-port/loopback), `subnet`, and optional `vlan_id`. The
  "rename" is realized by this neutral field naming rather than by mutating
  `VlanConfig.appliance_ip`.
- `InterfaceDhcpConfig` (`models/switch_routing.py`) is a **new per-interface
  DHCP record** reusing `DhcpMode`, `DhcpOption`, `DhcpReservation` from
  `models/sdwan_appliance.py` — keeping L3 addressing (`RoutedInterfaces`) and
  DHCP (`InterfaceDhcp`) as the two separate capabilities the spec defines.
- `L3Switch` composes `routed_interfaces: RoutedInterfaces` and
  `interface_dhcp: InterfaceDhcp`.

**Migration impact:**
- `testprotocols`: new `models/switch_routing.py` (sibling models); new
  `routed_interfaces.py` + `interface_dhcp.py` protocols; `L3Switch` in
  `devices/switch.py`; exports in `__init__.py` + `models/__init__.py`.
  `VlanConfig` and all appliance consumers are **unchanged**. Design record:
  `docs/architecture/l3-switch-protocol-design.md` (Status: Implemented).

---

## 2026-06-14 — unified `SwitchAcl` (one L2+L3 ACL surface, not two protocols)

**Signal:** Managed-switch design round
(`docs/architecture/l2-switch-protocol-design.md`, `docs/architecture/l3-switch-protocol-design.md`). The
reviewed switches enforce L2 (MAC/VLAN) and L3/L4 (5-tuple) ACLs through **one
engine** — on the design-target, literally the same endpoint — so modelling
separate L2 and L3 ACL protocols would not match any reviewed product.

**Decision:** implement as a net-new `SwitchAcl` capability. One surface
carrying both L2 and L3 match fields, bound by port/VLAN and
`AclDirection{INGRESS,EGRESS}` as an ordered whole-list-replace. Enum reuse of
`RuleAction{ALLOW,DENY}` / `RuleProtocol` (`models/sdwan_appliance.py`); new
`SwitchAclRule` record (optional `src_mac`/`dst_mac`/`vlan` + optional IP
5-tuple) in `models/switch.py`; the existing `L3Rule` (pure IP 5-tuple) is **not**
extended. Composed on `L2Switch` as `switch_acl: SwitchAcl`.

**Rationale:** Match the real device shape (one ACL engine); reuse the rule
vocabularies rather than duplicating them; keep host-chain shapes
(`packet_filter`) and the appliance LAN/WAN/VPN triad (`l3_firewall`) out — both
are gateway/host-shaped.

**Migration impact (implemented 2026-06-14):**
- `switch_acl.py` — new `SwitchAcl` protocol with `set_acl` / `get_acl`.
- `models/switch.py` — new `SwitchAclRule` record.
- `devices/switch.py` — `L2Switch.switch_acl: SwitchAcl`.
- `L3Rule` and its consumers unchanged.
- Plan 2 (`L3Switch`) composes the same `SwitchAcl` unchanged — the L2+L3
  unified surface already covers the L3 superset.
- Design record: `docs/architecture/l2-switch-protocol-design.md` (Status: Implemented).

---

## 2026-06-15 — `RadiusClient` kept separate from `PortSecurity` (shared backing object → merge, not clobber)

**Signal:** During the MD225 (Meraki MS-class) switch-driver implementation:
Meraki has **no standalone RADIUS registry** — RADIUS servers are inline in a
Switch Access Policy object, which is *also* what `PortSecurity.set_access_policy`
writes. Question raised: since both `RadiusClient` and `PortSecurity` would then
be two points of control over one backing object, would it be cleaner to **not**
support the `RadiusClient` methods on the Meraki driver?

**Decision:** keep. `RadiusClient` (the server registry) and `PortSecurity` (the
per-port access policy) stay **separate** capabilities, and RADIUS servers are
**not** folded into `AccessPolicy`. The shared-backing-object concern is resolved
by a **driver-coherence requirement** (read-modify-write), not by dropping a
capability.

**Rationale:**
- `AccessPolicy` (`models/switch.py`) carries **no RADIUS-server fields**, so
  dropping `RadiusClient` on a driver would leave **nowhere to configure the
  authenticator** — a `DOT1X` policy would point at nothing. The only alternative,
  folding servers into `AccessPolicy`, would inline Meraki's per-policy server
  shape into the vendor-neutral contract — exactly the impedance the design keeps
  driver-side.
- The cross-vendor review shows 6 of 7 families expose a standalone server
  registry or a named RADIUS profile (referenced by name); only Meraki inlines
  servers per access policy. You do not reshape the contract for the one outlier —
  you absorb it in its driver. `RadiusClient` is therefore the correct neutral
  shape (the `WifiBss` reference-by-name precedent).
- `radius: RadiusClient` is a **mandatory** `L2Switch` attribute, checked by the
  registration `isinstance` gate. The design convention is per-**method**
  unsupported-capability errors, never dropping a whole composed capability.

**Driver requirement (the real output of this entry):** where one vendor object
backs **both** capabilities (e.g. the Meraki access policy), the driver MUST
read-modify-write that object, never full-replace:
- `radius.add_server` / `update_server` / `remove_server` → read the policy, merge
  the change into its server array, write back.
- `port_security.set_access_policy` → read the existing server array, set only the
  policy-type / MAC fields, write back **preserving** the servers.
A naive full-object PUT from either surface clobbers the other's contribution.
Because Meraki replicates servers **per policy** (not per-switch), a single global
`RadiusClient` change fans out across **every** access policy that inlines those
servers — the driver is responsible for that propagation.

**Migration impact:** none in `testprotocols` — this records a *kept* granularity
decision plus a driver-coherence requirement; no protocol/model change. The
related field-level gap (explicit per-port server selection, since `AccessPolicy`
cannot today name which servers a port uses) is tracked separately in `GAPS.md`
(2026-06-15). The merge-not-clobber requirement belongs in the MD225 driver's own
module docstring (separate testbed-plugin repo, out of scope for this package).

**Cross-references:** `radius_client.py` (`RadiusClient`), `port_security.py`
(`PortSecurity`), `models/switch.py` (`AccessPolicy`), `models/radius.py`
(`RadiusServerConfig`), `docs/architecture/l2-switch-protocol-design.md` (§Reuse notes →
`radius: RadiusClient`), `GAPS.md` (2026-06-15 `AccessPolicy.radius_server_names`).

---

## 2026-06-15 — `pcap: PcapCapture` added to `TrafficControllerDevice`

**Signal:** Building a consumer's `linux_traffic_controller` driver surfaced that
the inline impairment bridge is also the natural packet-capture point: the
acceptance plan verifies DSCP-marking and path-steering cases "via TC capture", and
the host/appliance/switch archetypes already exclude `pcap` on the explicit
grounds that capture "is the `TrafficControllerDevice`'s job" (this file + the
switch design docs). The capability was thus implied to live here but had not
been composed onto the archetype.

**Decision:** move (compose) — add `pcap: PcapCapture` to
`TrafficControllerDevice`.

**Rationale:**
- `PcapCapture` already exists; this is archetype *composition* (placing an
  existing capability where it structurally belongs), not a net-new capability —
  so no cross-vendor `K/6` evidence is required, only a consumer signal, which
  the ≥3 acceptance test cases supply.
- An inline traffic shaper is the one device that sees every frame crossing the
  path under test; making capture first-class lets steps typed against
  `TrafficControllerDevice` use `device.pcap` without a `cast`.

**Migration impact:** `TrafficControllerDevice` consumers must now provide
`pcap`. A consumer's `LinuxTrafficController` already does. The sdwan-digital-twin
example TC (netem + ip_interface only) was updated to compose its existing
`LinuxPcapCaptureImpl`. `tests/test_device_types.py` expected-attrs updated.

---

## 2026-08-10 — overlay path metrics landed on `SiteToSiteVpn`, kept separate from `Router.get_wan_path_metrics`

**Signal:** SD-WAN uplink-steering tests need the path quality the product's
own overlay steering evaluates — per-uplink latency/jitter/loss measured
**inside the overlay tunnels**. `Router.get_wan_path_metrics` already returns
per-uplink `PathMetrics`, and a driver was observed implementing it off the
management plane's **underlay probe** surface (uplink loss/latency probes to
external targets). Reusing the same member for the tunnel quantity would have
left one signature with two meanings, chosen silently per driver.

**Decision:** two members, one model. The **underlay probe** quantity stays
on `Router.get_wan_path_metrics`; the **overlay tunnel** quantity lands as
`SiteToSiteVpn.get_vpn_path_metrics(timespan_s, peer=None)`. Both return
per-uplink `PathMetrics` — the split is by *what is measured*, not by shape.

**Rationale:**
- The two quantities disagree exactly when it matters: an impairment applied
  on the WAN wire moves tunnel metrics while external probes may ride another
  route (and vice versa). A test asserting steering behaviour against the
  probe quantity can pass for the wrong reason.
- Overlay membership and peer status already live on `SiteToSiteVpn`; the
  tunnel metrics are facts *about that overlay*, so the capability owning the
  overlay owns its observed path quality.
- `timespan_s` is explicit on the overlay read because products report it as
  a windowed aggregate — the freshness trade belongs to the caller, and a
  hidden default would bake one test's window into the contract.

**Update 2026-12-07:** the overlay tunnel quantity is now carried per session by
`SiteToSiteVpn.get_vpn_session_metrics(timespan_s)`, one `VpnSessionMetrics` record per
session on the key of the peer record (`name`, `uplink`, `remote_device`,
`remote_transport`), each figure the device's own over the window and its span tagged
(`figures_span`); `get_vpn_path_metrics` is deprecated, and during the period it is
implemented only where the device itself publishes a figure per local uplink. Why: the
per-uplink key is incomplete on the families whose sessions run per remote transport or
per remote device, and the reference drivers of 8 of the 13 families that carried the read
(5 SD-WAN appliance and 8 managed-router families) combined per-session or per-peer figures
into the per-uplink one, which "Nothing derived" (`docs/archetypes/README.md`) forbids; "products report it as a windowed aggregate" holds
only for the families that publish a per-uplink figure. The split from
`Router.get_wan_path_metrics` stands, and `timespan_s` keeps its meaning
(`docs/proposals/2026-12-05-unambiguous-members.md`, P11). *Update, addendum P1 and P2:*
the key is `(kind, name, uplink, remote_device, remote_transport)` and the read reports at
one grain per family, a part the figures are not attributed to being `None`.

**Update 2027-01-02** (`docs/proposals/2027-01-02-router-settings.md`, P5): the
key of the peer record has a sixth part, `(kind, name, uplink, remote_device,
remote_transport, tunnel_address)`. The metrics record keeps the five parts
above: no metrics record resolves the tunnel address, which plays no part in the
join of the two reads (`GAPS.md`, 2027-01-02, `VpnSessionMetrics`).

---

## 2026-08-17 — scan/fetch kept on `NmapScanner` / `HttpClient` (not folded into `PacketInjector`)

**Signal:** Landing the `PacketInjector` substrate capability (packet emission /
replay) raised whether the adjacent offensive-host verbs — port/host scan and
attacker-originated HTTP fetch — should be bundled into the same capability for the
threat-source role.

**Decision:** keep. Scan stays on `NmapScanner`, fetch on `HttpClient`;
`PacketInjector` carries only `emit_signature` / `replay_pcap`.

**Rationale:**
- Both already exist and are composed on `LanClientDevice`; folding them in would
  duplicate live surfaces — the same redundancy the `PortForwarding`→`Firewall` and
  `SdwanPolicyManager` firewall-method removals corrected.
- A threat-source archetype composes the existing capabilities alongside
  `PacketInjector` rather than re-homing them.
- Emission (craft/send, pcap replay) is the one offensive verb-set with no home; that
  is exactly what `PacketInjector` adds.

**Migration impact:** none — pure addition. `NmapScanner` / `HttpClient` unchanged; no
consumer changes.

**Cross-references:** `packet_injector.py`,
`docs/architecture/packet-injection-substrate-design.md`; `nmap_scanner.py`,
`http_client.py`.

---

## 2026-08-26 — `http_client: HttpClient` added to `QoeMeasurementClientDevice`

**Signal:** A consumer's security-detection suite judges a malware-download
disposition at the **initiating LAN client** — the client fetches a harmless
malware test file and the step must distinguish "received the test-file
content" from "the appliance blocked the download / returned a non-malicious
result", which requires a **body-carrying** fetch. The consumer's LAN-side
clients are inventoried `linux_qoe_measurement_client`, whose archetype
composed no `http_client` — while `LanClientDevice` and `WlanClientDevice`
already carry the same capability, and the consumer's plugin-local splash
probe returns status + redirect only (no body), so it cannot carry the
disposition.

**Decision:** move (compose) — add `http_client: HttpClient` to
`QoeMeasurementClientDevice`.

**Rationale:**
- Archetype **composition** of an existing capability, per the 2026-06-15
  `pcap`-on-`TrafficControllerDevice` precedent (this file): placing an
  already-admitted capability where it structurally belongs needs a consumer
  signal, not cross-vendor K/6 evidence. The driving test above is the signal.
- The 2026-08-17 entry (this file) already keeps host-originated fetch on
  `HttpClient`; this composes that same capability on another host archetype
  rather than growing a parallel fetch surface.
- The alternative — retyping the client to `LanClientDevice` — was reviewed
  and rejected: it misdeclares the inventory (the hosts *are* QoE measurement
  VMs) and `LanClientDevice` mandates a much wider capability set
  (`http_server`, `dns_client`, `upnp_client`, `multicast_client`,
  `nmap_scanner`, `packet_filter`, `arp_client`, `vlan_client`, …) the QoE VM
  driver does not implement — a far broader `isinstance`-gate failure than
  one additive member.
- Note on fidelity: `HTTPResult` carries a text-parsed body — sufficient for
  text-payload disposition judgments (the driving case uses the standard
  ASCII anti-malware test file), **not** binary-safe. A future consumer
  needing byte-exact binary bodies is a new signal, not covered here.

**Migration impact:** a new mandatory member is **boot-breaking** for any
driver registered as `linux_qoe_measurement_client` (the registration
`isinstance` gate rejects it until the driver wires an `HttpClient` impl).
One driver is known; it wires its existing Linux `HttpClient` impl in step
with its pin bump — the release note for the next testprotocols release must
state this coordinated migration. `tests/test_device_types.py`
expected-attrs updated; the strict-superset invariant vs `QoeClientDevice`
is unaffected (addition only). Review record: consumer interface-proposal
review, 2026-08-26 (accept-with-conditions; this entry is its recorded
condition on the composition).

---

## 2026-09-03 — `reserved_ranges` reshaped from address pairs to `ReservedRange` records (both `VlanConfig` and `InterfaceDhcpConfig`)

**Signal:** A consumer's first live init-time DHCP reservation write on a
Meraki MX was rejected: `400 — A comment is required for each reserved IP
range.` The platform returns a per-range `comment` on every read and refuses
a write without one (the `updateNetworkApplianceVlan` reference lists
`start`, `end`, `comment` as required), but `VlanConfig.reserved_ranges` was
typed `list[tuple[str, str]]`, so the read side dropped the label and every
write of an *existing* range sent it back empty. The switch-side
`InterfaceDhcpConfig.reserved_ranges` shared the shape (the
`updateDeviceSwitchRoutingInterfaceDhcp` reference lists the comment as
optional there). The model was lossy, not the driver.

**Decision:** reshape — a neutral `ReservedRange(start, end, comment="")`
record in `models/sdwan_appliance.py` next to `DhcpReservation`, imported by
`models/switch_routing.py` like the other DHCP sub-models, exported from
`testprotocols.models`; both `reserved_ranges` fields retyped on it.

**Rationale:** The data-model rule (`sdwan-appliance-protocol-design.md`): a
needed vendor datum with no normalized field becomes a normalized field on
evidence, never a native bucket. A free-text `comment` defaulting to empty is
house vocabulary on the rule records (`L3Rule`, `L7Rule`, `SwitchAclRule`),
so the shape imports nothing vendor-specific. Cross-vendor check against the
reviewed appliance and switch families: the excluded-range concept is
already in the contract; a label on the range exists on Meraki MX (required),
Meraki MS (optional) and Junos (the range's identifier), and is absent on
Catalyst SD-WAN, FortiGate (`exclude-range`), Prisma SD-WAN and VeloCloud —
an optional string with an empty default imposes nothing on the families
that lack it, the footing `DhcpReservation.name` already stands on. A driver
whose plane requires a label supplies or enforces one at its boundary; the
model does not prescribe raising.

**Migration impact:**
- `testprotocols`: `ReservedRange` added; `VlanConfig.reserved_ranges` and
  `InterfaceDhcpConfig.reserved_ranges` retyped `list[tuple[str, str]] →
  list[ReservedRange]`. **Source-breaking** for every driver that constructs
  or reads either field: call sites of the shape
  `[(r["start"], r["end"]) for r in ...]` become
  `[ReservedRange(r["start"], r["end"], r.get("comment", "")) for r in ...]`,
  and writers of the shape `{"start": s, "end": e, "comment": ""} for s, e in
  ranges` become `{"start": r.start, "end": r.end, "comment": r.comment} for
  r in ranges`, defaulting the label where their plane requires one.
  `testoperations`: unaffected (the homing operation passes `VlanConfig`
  through whole and reads only id, subnet and appliance IP).
- Released as 0.12.0 (lockstep); the release commit body carries this
  migration line for external driver authors.
- **Deferred candidate (method, not protocol):** a ranges-only write on
  `ApplianceVlans` (replace just a VLAN's reserved ranges). Kept driver-local
  for now — a partial PUT is a property of one management plane; whole-blob
  planes would implement it as the same read-modify-write `set_vlan` already
  is, and there is one consumer. Promote on a second consumer.


---

## 2026-09-04 — `test_interface` added to `NetworkAttachment` (the name of the test leg)

**Signal:** Two consumer archetypes' step layers reconstruct the test-leg
interface name outside the contract: one helper reads a driver-root
attribute structurally (`getattr(device, "test_iface", "")` behind a
precondition fallback), another declares a local structural slice carrying
`test_iface` "because the archetype doesn't declare it yet", and a third
helper reads the same attribute for a namespace-level probe. Three drivers
in that consumer resolve the fact from their injected config. The
consumer-reconstructs-the-model smell, on a second archetype. The driving
case that surfaced it: a test instrument (a routing peer) whose test-leg
address is *applied by the scenario* through `IpInterface`, which is keyed
on an interface name the capability-only archetype could not expose.

**Decision:** add — a read-only `test_interface` property on
`NetworkAttachment`: the name of the endpoint's leg on the test segment as
the endpoint's own `IpInterface` keys it (an endpoint whose leg sits in a
namespace publishes its in-namespace name); empty when it has no test leg.

**Rationale:**
- The boundary-fact rule (`capability-only-archetypes.md`): a fact the driver
  resolves from its config is published as a read-only property on the
  boundary view whose domain it belongs to — never a scalar on the archetype.
  The interface `test_ip` lives on is homing metadata, exactly this view's
  docstring scope.
- Not a new capability: an intent-named "test leg" capability
  (`assign` / `clear` / `address`) was reviewed and rejected — it adds no
  behaviour beyond `IpInterface` plus the name; the missing thing is a fact.
- Not plugin-local: a local view would fragment homing facts across two
  views and leave the structural reads in place.

**Migration impact:**
- `testprotocols`: a new mandatory member on `NetworkAttachment`.
  **Source-breaking** for every implementer (the `@runtime_checkable`
  `isinstance` gate rejects a view without it): drivers add the property,
  resolved from their config slice, `""` when the endpoint has no test leg.
  Consumers replace structural reads of a driver attribute with
  `device.attachment.test_interface`. `testoperations`: unaffected.
- Released as 0.12.0 (lockstep, beside the 2026-09-03 `ReservedRange`
  entry); the release commit body carries this migration line for external
  driver authors: *implement `test_interface` on every `NetworkAttachment`
  view before bumping the pin.*

---

## 2026-09-28 — `RoutedInterface.enabled` added — interface admin on the configured object

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M3.
**Decision:** add a defaulted field; `WanLinkAdmin` stays off the router.
**Rationale:**
- One encoding of the "interface down / up and read" lever, on the object that carries the interface's identity (design §6 Interface admin).
- Dynamic-addressing convention: a driver never writes an address it was not given when it flips `enabled`.
- Per interface nature (amended at the method-grain review, design M67): `set_interface` writes `enabled` where the interface carries its own administrative leaf (every router interface; an SVI on a CLI-managed switch). Where the interface's administrative state is its port's (a routed port on an L3 switch) or absent (an SVI on an API-managed switch, whose routing-interface object has no administrative field), `set_interface` refuses per value an `enabled` that differs from what the device holds, and `SwitchPorts.set_port` is the lever, so the two writers never meet on one leaf. Overturned by a switch family whose routed port carries an administrative leaf separate from the port's.
**Migration impact:** none (defaulted field).
**Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P5):** the per-value refusal over the port's state is withdrawn. Where the administrative state is a routed port's, `set_interface`, `SwitchPorts.set_port` and `PortLink.set_port_enabled` are all sent, every read reports the new value, and the driver states the shared place; an interface with no administrative setting still refuses `False` per value. Which function the setting should have is a row of the `GAPS.md` entry of 2026-12-25.

---

## 2026-09-28 — four de-brandings: `SwitchAcl` → `AccessLists`, `ApplianceNat` → `NatRules`, `ApplianceUplinks` → `WanUplinks`, `PcapCapture` methods → `start_capture` / `stop_capture` / `read_capture`

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M7.
**Decision:** rename, with the old names kept for the deprecation period.
**Rationale:**
- Rename when an archetype composes the capability as its own surface; keep the name when it only derives a view (`ApplianceVlans` keeps its name).
- A renamed capability or model keeps its old name for the deprecation period as a plain alias of the new class (`Old = New`), so a released annotation naming it stays valid; the deprecation is stated in the alias's docstring, the register (kind `alias`) and the changelog; nothing warns at run time. A protocol method rename declares both names and is breaking on its own (`docs/proposals/README.md`, "How rung 5 is done").
- `SwitchAcl` is not an alias of `AccessLists`: `AccessLists` binds a typed `AclBinding`, so `SwitchAcl` stays a separate deprecated protocol with its released `str` binding for the deprecation period; `testoperations.pairs.parse_acl_binding` reads that text.
**Migration impact:** class aliases need no driver change; `PcapCapture` implementers add the three new names, each delegating (CHANGELOG, Breaking).

---

## 2026-09-28 — observations recorded without a change (managed-router design)

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M8.
**Decision:** keep.
**Rationale:**
- Two rule records on one archetype: `SwitchAclRule` (core, via `AccessLists`) and `L3Rule` (the WAN-edge tier's `L3Firewall`, derived as interface ACLs).
- Composition read-back is a driver-contract note (design §8), not a protocol shape.
- `TrafficShaping` is a de-brand candidate.
- `ApplianceVlans` reshape candidate onto `RoutedInterfaces` + `InterfaceDhcp`: the end state, not now, never as an addition beside the folded record; trigger and prerequisites in design §6 LAN side.
**Migration impact:** none.

---

## 2026-09-28 — `AccessLists` named away from the `PacketFilter` family; one AAA registry kept

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M48.
**Decision:** keep `AccessLists` and `PacketFilter` distinct; keep one AAA-server registry.
**Rationale:**
- `PacketFilter` is per-chain host rule administration over `FirewallRule`; `AccessLists` is an ordered rule list bound to a port, VLAN, interface or the device's `management` services.
- The 2026-06-15 one-registry decision applied again: `AaaClient` (formerly `RadiusClient`) holds the servers, RADIUS and TACACS+; `OperatorLogin` references them by name and holds none.
**Migration impact:** none.

---

## 2026-10-18 — `FirewallZones.create_zone` split into `add_zone` + `add_zone_interface` + `add_zone_network`

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` §6 "Method grain (design question 11)", M53–M55.
**Decision:** split; `create_zone` deprecated for the period (rung 5).
**Rationale:**
- Question 11's Orthogonal check: `create_zone(Zone)` writes the zone's existence, its default actions, its interfaces and its networks, and the interfaces and networks also have their own writers (`add_zone_interface` / `remove_zone_interface`, `add_zone_network` / `remove_zone_network`). After the split each concern has one writer pair.
- `add_zone(name, *, default_input, default_forward, default_output)` keeps the three default actions in creation by the Covered check: a zone's fixed initial default needs another member's object on most families, and a zone created without its defaults holds on one family of eight and on no trigger family. The keyword names are `Zone`'s field names, typed `DefaultAction`.
- Masquerade and MSS clamping are not `add_zone`'s: their off state needs no object on any zone family, so they stay `set_zone_defaults`'.
- `add_zone` is core: it holds on seven of the eight reference families, every trigger family among them; the eighth has no zones.
- No coarser one-call member is added beside the split members until a consumer names the need.
- Overturned if a trigger family, or enough families to leave fewer than five, cannot hold a zone with its defaults and no members (the core threshold).
**Migration impact:** `FirewallZones` implementers add `add_zone` (CHANGELOG, Breaking) and keep `create_zone` for the deprecation period, delegating: `add_zone` with the zone's default actions, `add_zone_interface` per interface, `add_zone_network` per network, then `set_zone_defaults` for masquerade and MSS clamping where the zone sets them.

---

## 2026-10-18 — `InterfaceDhcpConfig` gains the pool's `network` and `gateway`; the derived pool deprecated

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` §6 "Method grain (design question 11)", M62, M69.
**Decision:** widen now, narrow after the period (rung 5 on the released switch model).
**Rationale:**
- Question 11's Orchestration check: on seven reference families `set_interface_dhcp` took the pool's network and router from the interface's address, an input derived from another capability's object (`RoutedInterfaces`). A derived input is the caller's, so the pool becomes explicit input.
- `network` (a CIDR) and `gateway`, `None` by default; with both given the driver writes them as the pool and does not check them against the interface's address (a write promises its acknowledgement); a family that serves only the interface's own subnet refuses another network per value; one given without the other is `ValueError` before any I/O. `get_interface_dhcp` returns the held network and gateway.
- While they are absent the driver keeps deriving the pool from the interface's address, the deprecated form; after the period both are required in server mode. The derivation becomes a `testoperations` operation (a read of the interface's address, then the write).
- Overturned if the interface's address becomes `InterfaceDhcp`'s own concern, so that the pool is no longer an input derived from another capability.
**Migration impact:** a caller in server mode passes `network` and `gateway`; a driver writes them when given and derives while they are absent (CHANGELOG, Added and Deprecated).
**Update 2026-12-26** (`docs/proposals/2026-12-25-router-and-switch-records.md`, P6): before its first release `gateway` became `gateways`, a list, first preferred. `[]` beside a `network` is a pool that hands out no gateway, so only gateways without a `network` are `ValueError`, and after the period `network` alone is required in server mode.

---

## 2026-10-18 — the overlay tunnel's administrative state belongs to `SiteToSiteVpn`

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` §6 "Method grain (design question 11)", `SiteToSiteVpn`; M58, M68.
**Decision:** keep both capabilities; give the shared leaf one owner.
**Rationale:**
- On five reference families the overlay's tunnel is also a routed interface, and its administrative leaf is written by both `SiteToSiteVpn.set_vpn_config` (the overlay state) and `RoutedInterfaces.set_interface` (`enabled`). Two released capabilities on two archetypes (`SiteToSiteVpn` on `sdwan`, `RoutedInterfaces` on `switch`) share the leaf.
- The overlay owns it: `set_interface` refuses per value an `enabled` that differs from the overlay's state on that interface. The other three families have no shared leaf.
- Overturned if this design gives the tunnel's administrative state to `RoutedInterfaces`.
**Migration impact:** none for a caller that sets the overlay state through `set_vpn_config`; a driver on a sharing family adds the per-value refusal.
**Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P5):** the owner no longer refuses the other function. `set_interface` of `enabled` on the overlay's tunnel interface is sent, as `set_vpn_config` is; both reads report the new state and the driver states the shared place. Which function the setting should have is a row of the `GAPS.md` entry of 2026-12-25.

---

## 2026-10-18 — `AaaClient.register_server` split recorded below the threshold, not built

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` §6 "Method grain (design question 11)", `AaaClient`.
**Decision:** defer (keep local); `add_server` stays whole.
**Rationale:**
- Question 11 found a finer member, a server entry without its parameters (`register_server(name, address)`), with `update_server` setting them. It holds on five of the eight reference families; a trigger family requires the secret with the entry, so it is below the core threshold.
- `add_server` stays as the coarser member the split members define, released, and the only route to the end state on the families that require the secret.
- Trigger: a second consumer that needs a server entry without its parameters; the member is then proposed as a tier member with that trigger.
**Migration impact:** none.

---

## 2026-10-20 — `DeviceHealth` split off `DeviceManagement` (read-only health base)

**Signal:** The CPE gateway design (`docs/architecture/cpe-gateway-protocol-design.md`,
§6 "Health") composes the health reads a closed product publishes about itself —
online, uptime, processor load, memory, processes, event log — without the
host-shaped members of `DeviceManagement` (`get_file_content`, `get_board_logs`,
`get_boottime_log`, the deprecated pairs), which a closed gateway cannot satisfy.
`GAPS.md` 2026-06-11 had already recorded that the host-shaped protocol is not to be
reused on a closed product.

**Decision:** split — a new read-only protocol `device_health.DeviceHealth`
(`is_online`, `get_seconds_uptime`, `read_cpu_load`, `read_memory_utilization`,
`read_running_processes`, `read_log_entries`); `DeviceManagement` inherits it and
keeps its host-shaped members and `get_load_avg` unchanged. `read_cpu_load ->
CpuLoad(percent, load_average_1m)` is added on the base, so it reaches
`DeviceManagement` as one new member.

**Update 2026-12-05:** before its first release the member became `read_cpu_load(scope:
CpuScope) -> CpuLoad`, and `CpuLoad` gained `percent_scope` and `percent_window_s`
(maintainer decision 2026-12-05; `docs/architecture/cpe-gateway-protocol-design.md`, delta
2026-12-05); later that day `CpuLoad` became the percentage only and the kernel's load average
became a read of its own, `read_load_average() -> LoadAverage`. On 2026-12-06 that read left the
base for the optional capability `load_average.LoadAverageRead`, which `DeviceManagement`
composes, and `DeviceManagement.get_load_avg` was deprecated in its favour (`DEPRECATIONS.md`);
`CpuLoad.percent_scope` became a `CpuCoverage`, the result-side enum beside the request-side
`CpuScope`.

**Update 2026-12-06:** the same day, before any release, the capability form was withdrawn
(PR #115 review round 2, C1): the load-average read is the white-box extension
`device_health.DeviceHealthWhiteBox(DeviceHealth, Protocol)` (`LEVELS.md` 2026-12-06), the
placement ladder's rung 4, which fits a read only some families publish. `DeviceManagement`
extends it (a host that hides the figure refuses the member, `LEVELS.md` 2026-12-06); the
deprecation of `get_load_avg` is unchanged.

The 2026-10-20 split itself is unchanged by both updates.

**Rationale:**
- `GAPS.md` 2026-06-11: a closed product gets a small health protocol, not the
  host-shaped one; the gateway design is that product's first trigger.
- The `RoutingRead` precedent: a read-only protocol split off `Router` so the read
  surface is shared and the levers ride on the substrate that has them.
- Inheritance rather than a sibling, so `testoperations.device_management.
  wait_for_reboot_completion` is widened to the base without a second code path.

**Migration impact:**
- `testprotocols`: implementers of `DeviceManagement` gain one mandatory member,
  `read_cpu_load` (**source-breaking** under the `isinstance` gate; raise
  `NotSupportedError` where the host publishes no load figure). Every other member
  keeps its name, signature and meaning. Manifest rows M14–M17 of the design.
- `testoperations`: `wait_for_reboot_completion(device_mgmt: DeviceHealth, …)` —
  the annotation widened, the parameter name and behaviour unchanged (M38).

---

## 2026-10-20 — `InterfaceDhcpConfig` gains the pool bounds; two port-forward shapes for two device classes

**Signal:** The CPE gateway design (`docs/architecture/cpe-gateway-protocol-design.md`, §6 "DHCP server", "Port forwards"). Every
reviewed gateway family publishes its DHCP pool as a first and last address, which the
appliance's and the switches' `InterfaceDhcpConfig` could not carry; and the gateway's port
forwards are per-mapping objects (`Firewall.add_port_mapping` and siblings) where the
appliance's are a list replace (`ApplianceNat.set_port_forwarding_rules`).

**Decision:** add — two defaulted fields `pool_start: str | None = None` and
`pool_end: str | None = None` on `InterfaceDhcpConfig` (manifest row M25); keep — the two
port-forward shapes stay as they are, recorded here as two shapes for two device classes
(M26).

**Rationale:**
- `None` bounds keep the appliance meaning (the whole interface subnet minus the reserved
  ranges), so no consumer's configuration changes meaning; a gateway driver fills both. Every
  reserved range must lie inside the bounds, a rule the driver checks before any write; with
  `None` bounds nothing is outside.
- A gateway administrator adds and removes one mapping at a time and the families publish them
  so; an appliance's API replaces the table. Forcing one shape on both would make one class's
  drivers emulate the other's grain.

**Migration impact:**
- `testprotocols`: two defaulted fields, appended after `relay_targets`; no positional caller
  changes. `testoperations`: unaffected.

---

## 2026-10-20 — `WanLinkAdmin` composed by a closed product (the CPE gateway)

**Signal:** The CPE gateway design's matrix (`docs/architecture/cpe-gateway-protocol-design.md`, §2 row R9): four of the five reviewed
gateway families publish an administrative WAN enable through their management plane. The
2026-06-12 entry above said the lever is "implemented only by the Linux digital twin".

**Decision:** keep — `WanLinkAdmin` unchanged in its members; composed by `CpeGatewayDevice`
as `wan_admin`, with the connection's name as the label and `WanConnection.get_wan_state` as
its paired read on that class (manifest rows M28, M29).

**Rationale:** the 2026-06-12 boundary was about API-managed appliances, whose management
planes publish no such operation; it was stated more narrowly than the evidence. The rationale
now reads: the lever is published by substrates that carry an administrative WAN enable — the
Linux twin and closed gateways — and not by API-managed appliances.

**Migration impact:**
- `testprotocols`: the module docstring of `wan_link_admin.py` generalised; no member change.
  The appliance archetype still omits `wan_admin` (reversed for the appliance 2026-12-22; see the
  2026-06-12 entry's note). `testoperations`: unaffected.

---

## 2026-12-01 — `DeviceLifecycle` gains the staged image members and the import's `replace` keyword

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M26, M28; the CPE gateway design's overturn clause for `upgrade_firmware` (`docs/architecture/cpe-gateway-protocol-design.md`, §6: "a column whose firmware upgrade needs an explicit staged state that a test must read").
**Decision:** extend the protocol rather than add a capability; `upgrade_firmware` stays.
**Rationale:**
- Every reviewed router family holds more than one image and publishes the list, the staging, the next-boot choice and the roll-back as separate operations with a read (`list_images`), which is the dual-image evidence the gateway design named as the trigger for a further extend.
- `stage_image` takes the `ImageSource` `upgrade_firmware` takes, so the image's address and its optional checksum have one home.
- `upgrade_firmware` stays the one-action member: a router driver realises it as `stage_image`, `activate_image` and `reset`, each step named in a rejection; a family that upgrades in one action raises `NotSupportedError` for the four staged members.
- `import_configuration(archive, replace=True)`: the router families take a configuration either as the whole configuration or merged into the held one; the gateway families restore an archive whole. One member with a defaulted keyword, refused per value (`replace=False`) where the family only replaces, rather than a second member every implementer answers.
- The archive stays `bytes`, opaque to the contract; a family whose configuration is text hands that text encoded.
**Migration impact:** `DeviceLifecycle` implementers add `list_images`, `stage_image`, `activate_image`, `rollback_image` (raising `NotSupportedError` where the family has no staged image) and accept the `replace` keyword (CHANGELOG, Breaking).
**Update 2027-01-01** (`docs/proposals/2027-01-01-router-state-as-found.md`, P11): a fifth staged member, `commit_image`, and the keyword `restart` of `activate_image` and `rollback_image`. On a family whose only activation restarts the device, `upgrade_firmware` is `stage_image` and `activate_image` with *restart*, and the member never commits. `finalize_boot` stays the question whether the device is ready; a commit in it would keep an image because a test asked.
**Same date as the entry, docstrings only — how the two `InterfaceDhcpConfig` pairs relate:** the bounds (`pool_start`, `pool_end`, 2026-10-20) lie inside the pool's subnet, which is `network` when given and otherwise the interface's (`network` and `gateway`, 2026-10-18); a bound outside it is `ValueError` before any write (with `network` given, before any I/O), and `None` bounds are that whole subnet. No field or signature changes. **Update 2026-12-26** (`docs/proposals/2026-12-25-router-and-switch-records.md`, P6): `gateway` is `gateways`, and `None` bounds are the widest range the device's own form holds in that subnet; whether it includes the gateways' own addresses is the family's, which the driver states.

---

## 2026-12-03 — `SyslogServer` and `SyslogRole` moved `testprotocols.models.sdwan_appliance` → `testprotocols.models.syslog`

**Signal:** proposal `docs/proposals/2026-12-02-harmonisation.md` P9. `SyslogServer` is the record `SyslogConfig` takes and returns, and archetype classes of all four sets compose `SyslogConfig`, yet the record and its role enum were defined in the SD-WAN appliance model module, which tied a cross-set contract to one archetype's models.
**Decision:** move — both are defined in the new module `testprotocols.models.syslog` and re-exported, unchanged, from `testprotocols.models.sdwan_appliance` and `testprotocols.models`.
**Rationale:**
- `SyslogServer.roles` is a `list[SyslogRole]`, so the two move together and the new module does not depend on the appliance module.
- The re-exports are the same objects, so every released import, annotation and driver keeps working; no field changes.
- The port refusal stays on the record; the destination-count refusal stays on `SyslogConfig.set_syslog_servers`.
**Migration impact:** none. `syslog_config.py` imports the record from the new module; a consumer may keep either import (CHANGELOG, Changed).

---

## 2026-12-04 — `get_wan_state`, `reset_session` moved `WanConnection` → `WanSession` (base)

**Signal:** proposal `docs/proposals/2026-12-04-managed-router-scope.md` P20. A router that dials PPP or PPPoE upstream has a session state to read and a session to reset; the managed-router design planned a new `PppSession` for them, while the CPE gateway's unreleased `WanConnection` already carries exactly that read and that lever.
**Decision:** move — the two members go to the new base `wan_session.WanSession` with their signatures and the `WanConnectionState` and `WanStatus` records unchanged (both stay in `testprotocols.models.cpe_gateway`); `WanConnection` inherits the base and keeps `set_wan_connection`, `get_wan_connection` and `list_wan_connections`. The docstrings of the two members and of `WanConnectionState` are reworded to serve both archetypes.
**Rationale:**
- One session read and one session reset for both archetypes: a separate `PppSession` would be a second `reset_session` and a second status vocabulary in one release.
- Composing `WanConnection` whole on a router would encode its `DHCP` and `STATIC` modes a second time beside `RoutedInterfaces` and `DhcpClient`; the router composes the base alone, with no session configuration.
- Inheritance rather than a sibling, so the gateway archetype and its drivers change nothing (the `DeviceHealth` precedent, 2026-10-20).
**Migration impact:** none: `WanConnection` inherits both members, and neither protocol is in a released version (CHANGELOG, Added).
**Update 2026-12-05:** `WanStatus` gained `UNKNOWN` (a printed status word the driver does not recognise) and `reset_session` became a documented session reset only (proposal Design delta (2026-12-05), P20); the move itself is unchanged.

---

## 2026-12-07 — `TrafficShaping` uplink bandwidth: one member's two meanings become a limit pair and a declared-capacity pair

**Signal:** proposal `docs/proposals/2026-12-05-unambiguous-members.md` P1. `set_uplink_bandwidth` wrote a limit the device enforces on some reviewed families and the link's declared capacity, a figure the device schedules or steers against and which caps nothing, on others; one family took the uplink direction as a limit and the downlink as a reference figure. The read inherited the fold: a link whose capacity the device measures itself read as `BandwidthLimit(0, 0)`, "unlimited" (the 2026-12-04 cross-family meaning entry in `GAPS.md`).
**Decision:** extend — `set_uplink_bandwidth` / `get_uplink_limits` keep one meaning, a limit the device enforces, and a new pair carries the declaration: `set_uplink_declared_capacity(uplink, capacity)` / `get_uplink_declared_capacities()`, over the new record `UplinkCapacity(down_kbps, up_kbps)`, `None` in a direction meaning the operator declared nothing for it. One device setting has one writer.
**Rationale:**
- A defaulted field on `BandwidthLimit` would give that record the two meanings the split separates, and a flag parameter on `set_uplink_bandwidth` would keep one member with two effects.
- No new capability: `TrafficShaping` owns uplink bandwidth, and the SD-WAN appliance has families on both sides.
- No managed-router family has a declared form the pair can write, so the pair is a documented per-method unsupported case on all eight families there (`docs/architecture/managed-router-protocol-design.md`, 2026-12-07), below that archetype's core threshold without a capability of its own; a rung-6 capability for one archetype's concern would split `TrafficShaping`.
**Migration impact:** a driver whose setting is a declared capacity implements `set_uplink_declared_capacity` / `get_uplink_declared_capacities` on it and raises `NotSupportedError` from the limit pair; every other driver adds the stub (`raise NotSupportedError("declared uplink capacity")`). A test that used the limit pair for a declaring family moves to the capacity pair. The signatures of the released pair are unchanged, so the narrowing is effective at once (CHANGELOG, *Breaking for driver authors*).
**Update 2026-12-07:** before its first release the declared read returns `DeclaredCapacity(capacity, enforcement)`, the enforcement a `CapacityEnforcement` tag (`INFORMATIONAL`, `ENFORCED`, `UNSTATED`) fixed by the device per uplink (proposal `docs/proposals/2026-12-07-unambiguous-members-addendum.md` P12). One reviewed family's declared figure also caps traffic, on the circuits whose QoS setting is on. The sentence "a family whose declaration is shown to cap traffic implements the limit pair on that setting" is replaced: a setting that is a declaration stays on the declared pair whether or not the device also enforces it, the limit pair keeps the settings that are only limits, and one device setting keeps one writer. `UplinkCapacity` no longer says it limits no traffic; the write keeps `UplinkCapacity`.

---

## 2026-12-26 — the instance selection on `Ospf` and `Bgp`

**Signal:** proposal `docs/proposals/2026-12-25-routing-processes.md` P1 to P4; `GAPS.md` 2026-06-14 (`Vrf`), whose design notes call the selection `SPLITS.md`-worthy. A device holds an OSPF process per routing instance and version and a BGP process, or a section of one, per instance. The members named none, so one device state was answered in different ways by different drivers, and `None` could not say which process it was about.
**Decision:** extend — a keyword `vrf` on every member of both protocols (`None` the main table, in the vocabulary of `RouteEntry.vrf`), a keyword `version` on the OSPF members, and a listing on each protocol (`list_ospf_processes`, `list_bgp_processes`) over the records `OspfProcess` and `BgpProcess`. `BgpWhiteBox.reset_session` takes `vrf` too.
**Rationale:**
- An argument and not a field on the record, as the entry had pre-designed: a removal (`None`), the neighbour reads and the router ID reads carry no record.
- Instance and version, never the device's process number: several families have none. The number or name is a label (`device_id`).
- No new capability: `Ospf` and `Bgp` own the concern, and the listing says what a selected read leaves aside.
**Migration impact:** no released signature breaks; every argument on a released member is keyword-only with a default. The results of some released calls change at once: an OSPFv3 write no longer replaces a held OSPFv2 process, two held processes of one key raise, and a write that could only be sent over the section of another instance is refused. The CHANGELOG lists them in the *behaviour* entry "one process per call", with the ways out under *Consumer action*. `get_ospf_config` without `version` is deprecated (`DEPRECATIONS.md`). Driver authors add the two listings and the arguments; a driver that does not reach another instance refuses a non-`None` `vrf` per value (CHANGELOG, *Breaking for driver authors*).

---

## 2026-12-26 — the write of the device-wide router ID moved `Ospf.set_ospf_config`, `Bgp.set_configured_bgp_router_id` → `Bgp.set_device_router_id`

**Signal:** the same proposal, P5; `GAPS.md` 2026-12-25 (settings two functions reach). On a family whose protocols hold no router ID of their own, `OspfConfig.router_id` and the configured BGP router ID both wrote the device's one setting, and each changed what the other read. On a family whose protocols hold their own, no member wrote the device-wide one, which they fall back to.
**Decision:** extend — `Bgp.set_device_router_id(router_id, *, vrf=None)`, beside its read `get_device_router_id`, is the one writer. The protocol members state the protocol's own ID on every family: where there is none they read none and refuse a value, naming the new member.
**Rationale:** one device setting has one writer, and one field one meaning. The setting belongs to neither protocol's record.
**Migration impact:** a test that set the shared ID through `OspfConfig.router_id` on such a family writes it with `set_device_router_id`; `OspfConfig.router_id` reads `""` there. The BGP members were unreleased. `L3Switch` composes `Ospf` without `Bgp` and so has no route to the setting (`GAPS.md`, 2026-12-26).

---

## 2026-12-27 — the instance on the rule lists and the LAN networks, and the wider keys of gateway groups, probes and static routes

**Signal:** proposals `docs/proposals/2026-12-27-every-rule-shown.md` P1, `docs/proposals/2026-12-27-lan-and-routing-records.md` P1 to P3, `docs/proposals/2026-12-27-probes-and-routes-shown.md` P1, P4 and P5 and `docs/proposals/2026-12-27-servers-channels-bindings.md` P1, P2 and P4; `GAPS.md` 2026-12-26 (objects that a read leaves out on some families). A read left an object out, or two objects read alike, because the key had no part for what tells them apart.
**Decision:** extend — the missing part joins the key of the member that owns the object: a keyword `vrf` on the rule lists, on `ApplianceVlans` and on the syslog switch pair, and *vrf* on `VlanConfig`, `NtpServer`, `SyslogServer`, `AaaServerConfig` and `DhcpLease`; `kind` and `family` on `GatewayRedundancy`; `owner` and `probe_id` on `ReachabilityProbe`; `gateway_learned` and `gateway_vrf` on `StaticRoutes`; `server_id` on `AaaClient`. `StaticRoutes.list_vrfs` lists the instances.
**Rationale:**
- An argument and not a field on each rule: with a field, a released `set_outbound_rules([])` would clear the rules of every instance.
- The list of instances sits on `StaticRoutes`, since an instance is the part of the device with its own routes, and every archetype with one of these lists composes it.
- No new capability: each concern keeps its owner.
**Migration impact:** the arguments on released members are keyword-only with a default, and `get_vlan` and `delete_vlan` keep their first position. `RedundancyGroup.kind` is required, so a construction without it raises `TypeError`; `get_group` without `kind` is deprecated (`DEPRECATIONS.md`). Some released calls now reach the default instance only, or reach more: the CHANGELOG lists them under *Consumer action*.
