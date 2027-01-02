# Missing-capability log

Tracks capability protocols that should exist but don't yet — adjacent to
`SPLITS.md` (granularity changes within existing protocols) and `LEVELS.md`
(white-box extension signals on existing protocols), this file logs whole
*new* protocol shapes that have been signalled but deferred.

The architecture rule is the same as elsewhere: protocols land on tracked
evidence. For a brand-new capability, the bar is **a test that needs it** —
ideally two consumers agreeing on the shape before the design freezes.

Format per entry:

```
## YYYY-MM-DD — <CapabilityName> [priority: high / medium / low]

**Signal:** <reviewer-or-consumer-quote-or-summary>
**Trigger to act:** <what concrete event makes this stop being deferred>
**Out of scope right now because:** <why we're not building it during the migration>
**Design notes (when picked up):** <bulleted hints — not a binding spec>
**Cross-references:** <related capabilities, models, or architecture sections>
```

---

## 2026-05-02 — `L2Bridge` [priority: HIGH]

**Signal:** During Task 9 review: *"I see vlan_client.py and ip_routing.py,
but no protocol for configuring L2 bridges, assigning physical Ethernet
ports to bridges, or managing STP/RSTP. This is a common requirement for
CPEs."*

**Trigger to act:** First commit on the planned CPE example (`examples/cpe-gateway/`,
Domain #1 in vitro-bdd README). A CPE without a bridge protocol is anomalous —
LAN-side topology testing, port-isolation tests, and STP / loop-prevention
validation all assume one. The CPE example's first BDD scenario that touches
LAN-side bridging should drive the API shape.

**Out of scope right now because:** Neither sip-telephony nor sdwan-digital-twin
needs L2 bridging. The architecture rule "splits and merges happen on tracked
evidence" applies in reverse for net-new capabilities — speculative shapes
without a real consumer tend to need rework on first use.

**Design notes (when picked up):**
- Per-bridge: create / delete / list, set STP/RSTP/MSTP mode, set ageing time,
  set forward-delay, set hello-time, set max-age.
- Per-port-membership: add port to bridge, remove port from bridge, set port
  priority, set port path-cost, set port edge / BPDU-guard / root-guard flags.
- Read-side: `list_bridge_ports`, `get_stp_state` (root MAC, root port, blocked
  ports, designated ports), `get_bridge_table` (FDB entries: MAC, port, vlan,
  ageing time).
- Implementation substrates differ widely: brctl (legacy), iproute2 / `ip link`
  (modern Linux), `nft / table bridge` (nftables-based), vendor-CLI bridges,
  TR-181 `Device.Bridging.*`. Drivers must abstract; design Protocol around
  *intent* (port-in-bridge with this priority and these flags) not vendor command.
- Coordinates with `vlan_client.py` for tagged ports; with `firewall_zones.py`
  for zone membership; with `ip_interface.py` for the bridge-as-L3-interface
  lifecycle (`br-lan` is both a bridge and an interface).
- WhiteBox extension at design time: raw `bridge fdb show` / `bridge link show`
  output for kernel-level FDB pinning.

**Cross-references:** `vlan_client.py`, `ip_interface.py`, `ip_routing.py`,
`firewall_zones.py`. CPE archetype protocol (`testprotocols/devices/cpe.py`)
will need an `l2_bridge: L2Bridge` attribute once seeded.

**Update 2026-06-14 (managed-switch design round) — realize-as-switch-native
decision:** The managed-switch design docs
(`docs/architecture/l2-switch-protocol-design.md`, `docs/architecture/l3-switch-protocol-design.md`)
deliberately do **not** realize this `L2Bridge` entry. A managed switch's
first-class object is the *switchport* — modeled by switch-native capabilities
(`SwitchPorts`, `SpanningTree`, `LinkAggregation`, `PortPoe`, `MacTable`) — not
"add port to bridge"; and link aggregation and PoE have no home in the
Linux-bridge shape at all. Reusing this substrate-shaped contract on a
hardware-switch device class would be the same mistake the SD-WAN appliance
archetype rejected for its host levers. `L2Bridge` therefore stays scoped to
its original **CPE / Linux-bridge** trigger. To stop the two from diverging,
the STP/FDB *vocabulary* genuinely shared between a Linux bridge and a hardware
switch — `StpMode`, `StpGuard`, `StpPortState`, and the `MacTableEntry` record
— is authored by the switch work in a neutral commons module
`models/l2_common.py`; when this `L2Bridge` entry is picked up it must
**import that shared vocabulary** rather than re-inventing divergent enums.
Cross-reference both switch design docs.

**Update 2026-10-20 (CPE gateway design, M9):** the membership half is realised by
`testprotocols.l2_bridge:L2Bridge` (create / delete / list / get a bridge; add / remove /
read members of kind port or wireless network), composed by `CpeGatewayDevice` as
`l2_bridge`; `BridgeConfig` imports the shared `StpMode` and `BridgeMemberState` the shared
`StpPortState`, as the 2026-06-14 update asks. The STP timers, port priority, path cost,
guard flags and the forwarding-table read stay open under this entry; the table read is the
`L2BridgeWhiteBox` candidate (`LEVELS.md`, 2026-10-20). Design `docs/architecture/cpe-gateway-protocol-design.md` §6.

---

## 2026-05-02 — `WifiMlo` (or `WifiBss` / `WifiStations` extension for MLO) [priority: low]

**Signal:** During Task 9 review: *"The WifiStation data model has a
capability_flags field that might include 'MLO'. However, there are no
protocol methods to manage or observe Multi-Link operations (e.g.,
querying which links/bands an MLO-capable station is actively using, or
setting primary/secondary links)."*

**Trigger to act:** First Wi-Fi 7 testbed in vitro-bdd, OR a customer
asking for MLO-related test coverage. Wi-Fi 7 stacks are still hardening
across vendors as of 2026 H1; designing speculatively risks landing the
wrong abstractions.

**Out of scope right now because:** No current testbed runs Wi-Fi 7. The
`capability_flags` field on `WifiStation` already lets observation code
*notice* MLO presence without a Protocol; that's enough for the current
black-box tests. Protocol methods become valuable once tests want to
*assert* MLO behaviour (link selection, EMLSR/EMLMR/STR mode, primary-
link failover).

**Design notes (when picked up):**
- Decision: separate `WifiMlo` Protocol vs. extension on `WifiBss` /
  `WifiStations`. Most operations are observation-side (which links is
  this STA using, what mode, what TID-to-link map), so a sibling Protocol
  to `WifiStations` may be cleaner — leave `WifiBss` for AP-side config
  not specific to MLO.
- Observation: `get_mlo_status(mac) -> MloStationStatus` with fields
  `(active_links: list[LinkInfo], mode: "EMLSR"|"EMLMR"|"STR", primary_link:
  str, tid_to_link_map: dict[int, str], ...)`. `LinkInfo` has band, channel,
  bandwidth, RSSI per link.
- Configuration: AP-side enable/disable per band (`enable_mlo(bands: list[str])`),
  client-side primary-link hint (vendor-specific; may not be portable).
- `WifiStation.capability_flags` already carries MLO presence — keep that;
  add MLO observation as separate Protocol so non-MLO drivers don't need
  to satisfy the new interface.
- WhiteBox extension at design time: raw 802.11be capability frames,
  per-link beacon dumps.

**Cross-references:** `wifi_stations.py`, `wifi_bss.py`, `wifi_radio.py`
(per-radio MLO mode setting), `models/wifi.py::WifiStation.capability_flags`.

---

## 2026-05-02 — `WifiQos` (WMM / Access Categories) [priority: low]

**Signal:** During Task 9 review: *"There is currently no representation
of Wi-Fi Multimedia (WMM) Access Categories (Voice, Video, Best Effort,
Background). You may want to add methods to WifiBss to configure DSCP-to-AC
mappings, and add per-AC packet statistics to WifiStation or WifiRadioStats."*

**Trigger to act:** First vitro-bdd test that asserts QoS behaviour — voice-
quality tests under contended Wi-Fi load, video-streaming AC prioritisation,
or DSCP-marking-survives-bridge tests. The voice-telephony domain (Domain #3
in README) is likely first: voice scenarios under contention need WMM
prioritisation working correctly to pass.

**Out of scope right now because:** sip-telephony's current scenarios run on
an unloaded Kamailio testbed without contention; sdwan-digital-twin's QoE
metrics measure end-to-end performance through netem, not Wi-Fi WMM. No
current scenario fails for lack of QoS observation.

**Design notes (when picked up):**
- Naming: `WifiQos` is the obvious name; possibly `WifiWmm` to be specific
  to 802.11e. `WifiQos` reads better and leaves room for non-WMM extensions
  (Wi-Fi 7 multi-link QoS, vendor-specific schedulers).
- Configuration on `WifiBss` (or new sibling `WifiQos` Protocol):
  `set_wmm_enabled(name, enabled)`, `set_dscp_to_ac_map(name, map: dict[int, str])`
  where AC is one of `"VO" | "VI" | "BE" | "BK"`.
- Per-AC EDCA parameters (`set_edca_params(name, ac, cwmin, cwmax, aifsn,
  txop_limit_us)`) typically vendor-divergent — start without these, add
  on tracked evidence.
- Per-AC stats on `WifiStation` (extend the dataclass) or on a new
  `WifiRadioQosStats` model with fields `(ac, tx_packets, tx_bytes,
  tx_retries, tx_dropped, rx_packets, rx_bytes)` per AC.
- DSCP markings cross with firewall (`firewall_zones.py` has `set_zone_defaults`
  but not DSCP rewrite); coordinate.
- WhiteBox extension: raw hostapd `wmm_param_set` output, vendor EDCA tables.

**Cross-references:** `wifi_bss.py`, `wifi_stations.py`, `models/wifi.py`,
`firewall_zones.py` (DSCP marking is partially a firewall concern).

---

## 2026-05-02 — `WifiSpectrum` [priority: low — already deferred upstream]

**Signal:** During Task 9 review: *"The WifiRf template explicitly defers
FFT/CleanAir spectral scanning to a future WifiSpectrum template. This is
a good decision given vendor divergence, but ensures you don't forget it
if deep RF testing is a requirement."*

**Trigger to act:** First vitro-bdd scenario that needs spectral analysis —
typically interference-investigation tests, hidden-network discovery tests,
or radar-detection-correctness verification beyond the synthetic injection
already covered by `WifiRadioWhiteBox.inject_radar_event`.

**Out of scope right now because:** The deferral is already documented in
`wifi_rf.py`'s module docstring as an upstream design decision inherited from the predecessor templates pool (superseded by testprotocols device types).
This entry exists only to ensure visibility once tests require it.

**Design notes (when picked up):**
- Heavy vendor divergence: Atheros / ath10k / ath11k spectral_scan, Intel
  CleanAir, Broadcom-specific tooling, mac80211_hwsim simulated spectra.
- Likely pure WhiteBox from day one — there's almost no portable contract
  available across substrates.
- Possible methods: `start_spectral_scan(band, duration_s)`, `read_spectral_scan_buffer()`,
  `get_channel_utilization(band) -> dict`. Latter may merit graduating from
  WhiteBox to base if all substrates can produce *some* channel-busy estimate.
- Coordinate with `wifi_radio.py` (per-band radio control) and `wifi_rf.py`
  (the existing template that points to this gap).

**Cross-references:** `wifi_radio.py`, `wifi_rf.py` (module-docstring deferral
comment).

---

## 2026-05-02 — `StreamingServerDevice` [priority: low — currently plugin-local]

**Signal:** During Phase 5 cutover (sdwan-digital-twin example), the must-fix
review noted that `StreamingServer` exists as a capability protocol but no
`StreamingServerDevice` archetype was defined. Per the architecture's
three-tier scope rule, plugin-local until a second consumer materialises.

**Trigger to act:** Second consumer (a different example or testbed) needing
a streaming server. At that point lift the plugin-local definition from the
sdwan-digital-twin example plugin (in the `vitro-bdd` repo) into
`testprotocols/devices/infra.py` (or a new `streaming.py`) and align
both consumers on the same shape.

**Out of scope as a commons archetype because:** sdwan-digital-twin is the
only consumer today. Plugin-local definition lets the example move forward
without forcing a speculative shape into commons.

**Current plugin-local shape (minimal):** `streaming_server: StreamingServer`
— that's it. No `ip_interface` / `pcap` / `file_transfer` requirement at
this tier. A second consumer may push for those; design when the evidence
arrives.

**Cross-references:** plugin-local definition in the sdwan-digital-twin
example plugin (in the `vitro-bdd` repo); `testprotocols/streaming_server.py`
(the underlying capability protocol).

---

## 2026-06-11 — `Application` (individual-application registry) [priority: low]

**Signal:** The managed-appliance L7 firewall (`l7_firewall.L7Firewall`) matches by
`ApplicationCategory` (a seeded normalized taxonomy) but not by *individual
application*. `ApplicationMatch.name` (an `L7Rule.match`) is a vendor-mapped string
meanwhile.

**Trigger to act:** First test that must allow/deny/steer a *named* application
rather than a category.

**Out of scope right now because:** No consumer needs individual-app granularity yet;
categories cover the evidenced cases. An individual-application catalog is large and
more vendor-divergent than categories — seed on real evidence to avoid churn.

**Design notes (when picked up):** a normalized `Application` StrEnum (commons owns the
keys; plugins map to vendor app-ids), grown on evidence; `ApplicationMatch` then
carries an `Application` member.

**Cross-references:** `models/sdwan_appliance.py` (`ApplicationCategory`, `L7MatchType`,
`L7Rule`, `TrafficMatch`), `l7_firewall.py`.

---

## 2026-06-11 — migrate legacy bare-`str` value fields to typed vocabularies [priority: low]

> **Status (precise-types work): done for the fields below.** The firewall, NAT and
> conntrack vocabularies, `LinkStatus.state` / `LinkHealthReport.state` (now
> `UplinkState`, the shared vocabulary, not a separate `LinkState`), the Wi-Fi
> vocabularies (`WifiBand`, `WifiSecurityMode`, `MfpMode`, `WifiAclMode`,
> `WifiPhyMode`, `MeshRole`), `TrafficSpec.protocol` and
> `MeasurementSpec.completion` are enums; `Connection.state` and
> `RadiusAccountingRecord.record_type` stay `str`; `VPNPeerStatus` /
> `TrafficShapingRule` are deprecated with no successor. Each retype is a deprecation
> (widen, then narrow); see `docs/architecture/precise-types-design.md`. The notes below
> are the original 2026-06-11 assessment, left as written: where they name `LinkState` or
> `TrafficShapingRule.priority`, or defer `WifiBssConfig.security_mode` (now
> `WifiSecurityMode`) or `MeasurementSpec.completion` (now `QoeCompletion |
> PageCompletion`) until a test needs them, they are superseded; those two deferrals are
> lifted. Their "leave as `str`" for `Connection.state` is upheld, not superseded, and so
> is their deferral of `QoEResult.protocol`: it stays `str | None`, the HTTP version as the
> device reports it. The
> gating (A)-vs-(B) decision is settled as (A): annotation and checker only, with no
> `__post_init__` coercion or validation in a record (`precise-types-design.md`, "The
> contract model", C1, C4 and C5). The `ALERT`-vs-`LOG` reconciliation went to `ALERT`:
> `FirewallRuleAction` carries an `ALERT` member for the undocumented `"alert"` action,
> and no implementer has to change to `LOG`. The gaps the retype left open are in the next entry.
>
> **Update (2026-10-05, the precise-types change):** the fields of this entry that remain
> bare `str` afterwards: `FirewallRule.application_category` (`str | None`, whose common
> values are those of `ApplicationCategory`); and `TrafficShapingRule.priority` / `match`,
> which go with the deprecated class at its removal and are not retyped. The trigger above
> still applies to the first (shape 3, `ApplicationCategory | str`). The design note "one
> capability per change" was departed from once, for the precise-types change, because each
> of its family items is separable and separately mechanised.
>
> **Update (managed-router precise types):** `Zone.default_input`, `default_forward`,
> `default_output` and `ZonePolicy.action` are now `DefaultAction | str` (shape 3), and
> `FlowMatch.src_port` / `dst_port` have the typed `src_ports` / `dst_ports` beside them
> (shape 4(ii)); `FirewallRule.application_category` stays `str | None`.

**Signal:** The SD-WAN appliance models (`models/sdwan_appliance.py`) express their
normalized value vocabularies as `StrEnum`s (static + runtime checking). The
pre-existing models — e.g. `models/wan_edge.py`'s `LinkStatus.state`,
`TrafficShapingRule.priority` / `match`, and similar bare-`str`-with-comment fields
across the older capabilities — are *under-typed*, a verbatim artifact of the
ABC→Protocol migration. A typed vocabulary catches an invalid / unmapped vendor value
statically; bare `str` does not.

**Trigger to act:** Touching a given legacy capability for other reasons, or a consumer
hitting a vendor-value mismatch the type system would have caught.

**Out of scope right now because:** Broad and cross-cutting; best done incrementally
per-capability on evidence, not as one sweep. Pre-1.0, so migratable without external
breakage.

**Design notes (when picked up):** introduce `StrEnum`s for the value sets, keep them
string-valued (serialization-clean), update consumers/tests; one capability per change
with its own SPLITS/LEVELS note as needed.

**Review findings (2026-06-11 — blast-radius assessment, no action taken yet):**

*Why this is low-risk at runtime:* `StrEnum` **is** `str` (subclass), so members
compare / hash / format / `isinstance`-check as their string value. The sole current
consumer (`vitro-bdd`) keeps working unchanged for `==` comparisons, str-keyed dict
lookups (vendor-mapping tables), `.upper()`, `in (...)` membership, `isinstance(x, str)`,
and `json.dumps`. The SD-WAN appliance testbed consumer only touches the
appliance surface (already `StrEnum`) → **zero impact** there.

*Where it actually breaks — static typing + vocabulary mismatches, not runtime:*
- A dataclass does **not** coerce: a field typed `FooEnum` that receives a bare runtime
  `str` is flagged by `mypy --strict` (vitro-bdd runs mypy). Breakage is at **constructor
  call sites** and **reverse-mapping reads** (`dict.get(...) -> str`), each needing the
  producer to wrap the value as `FooEnum(raw)` — which *adds* validation but introduces a
  new `ValueError`-on-unmapped-value failure mode.
- **Gating design decision:** (A) match the appliance pattern (annotation + mypy only;
  validation only holds where producers build enums) **vs** (B) add `__post_init__`
  coercion (`self.x = FooEnum(self.x)`) — guarantees validation at every construction and
  makes the vitro migration nearly free (it can keep passing strings), at the cost of a
  few lines per dataclass and divergence from `models/sdwan_appliance.py`. **Decide this
  before writing code — it gates everything.**

*Vocabulary reconciliations to settle (the real work):*
- `FirewallRule.action` doc says `allow/deny/reject/log`, but vitro `frr_router.py` emits
  an **undocumented `"alert"`** (mapped to LOG). A strict enum must include `ALERT` or
  vitro must change to `LOG`.
- **Do not unify the action vocabularies:** `FirewallRule.action`
  (`allow/deny/reject/log`), `Zone`/`ZonePolicy.action` (`accept/drop/reject`), and
  appliance `RuleAction` (`allow/deny`) are three distinct sets — keep separate enums.
- **Protocol vocabularies also differ:** `FirewallRule` (`tcp/udp/icmp/any`), `PortMapping`
  (`tcp/udp/tcp-udp`), appliance `RuleProtocol` (`+icmp6`), `TrafficSpec` (`tcp/udp`) — no
  single shared enum fits all (`tcp-udp`, `icmp6` are the odd ones).
- `Connection.state` is **explicitly open-ended** ("…or driver-specific values") — **not
  enum-safe**; leave as `str`. Same for vendor-divergent / undocumented fields
  (`WifiBssConfig.security_mode`, `VPNPeerStatus.reachability`, `QoEResult.protocol`,
  `MeasurementSpec.completion`) — defer until a test needs them.

*Candidate inventory (tiered):*
- **Firewall domain — do first (highest vitro usage):** `FirewallRule.action`
  (`FirewallAction`), `FirewallRule.protocol`, `NatRule.mode` (`NatMode`),
  `NatRule.protocol`, `PortMapping.protocol`, `Zone`/`ZonePolicy.action` (`ZoneAction`).
- **`WifiBand` — best value/effort:** one enum (`2.4GHz/5GHz/6GHz`) reused across 6+ wifi
  models (`WifiBssConfig.band`, `WifiStation.band`, `WifiNeighbor.band`,
  `WifiChannelUtilization.band`, `WifiRadioStats.band`, `WifiMeshLink.band`); no consumer
  impact.
- **Then:** `LinkStatus.state` / `LinkHealthReport.state` (`LinkState`, ≠ appliance
  `UplinkState`), `TrafficShapingRule.priority` (reuse `ShapingPriority`),
  `TrafficSpec.protocol`, `WifiBssConfig.mfp`, `WifiAcl.mode`, `WifiMesh*.role`,
  `RadiusAccountingRecord.record_type`.
- **Leave alone:** `Connection.state`; `MulticastGroupRecordType` (already an int `Enum` —
  correctly not a `StrEnum`).

*Suggested sequencing:* settle (A)-vs-(B) → firewall domain (migrate `testprotocols` +
the ~6 vitro files in one branch, mypy-strict green on both) → `WifiBand` → the rest,
incrementally, on evidence.

**Cross-references:** `models/wan_edge.py`, `models/firewall.py`, `models/wifi.py`,
`models/traffic.py`, `models/radius.py`, `models/sdwan_appliance.py` (the pattern to
follow), `packet_filter.py` (`chain` / `policy` strings). Consumer blast-radius:
`vitro-bdd` examples `cpe-gateway` + `sdwan-digital-twin` (firewall steps, uci /
linux_firewall / frr_router impls, unit tests).

---

## 2026-10-05 — precise types: gaps left open [priority: low]

**Signal:** The precise-types retype (`docs/architecture/precise-types-design.md`) typed
every field and parameter that evidence supported and left the following open on
purpose, rather than guess a vocabulary. Each needs evidence (a second implementer, a
specification table or a maintainer decision), not more code.

- **Tool option strings without a typed successor.** `dns_lookup(opts)`, an `nmap(opts)`
  other than `-F` (which `fast` replaces) and a non-default
  `get_running_processes(ps_options)` are deprecated, and the typed
  readers (`resolve`, `scan_ports`, `read_running_processes`) take no option. A caller
  that forwards options to `dig` (for example `+short` or `@server`) or to `ps` has no
  typed form. Needed before removal: typed `dns_lookup` options derived from callers, or
  a decision to drop them. `ping` and `traceroute` `options` are in the same position
  (no caller evidence for typed numeric parameters).
- **`WifiClient.wifi_client_connect(security_mode)` stays `str | None`.** The
  implementer passes a client key-management word (`NONE`, `WPA-PSK`, `WPA-EAP`), not an
  access-point `WifiSecurityMode`. A key-management vocabulary (probably its own enum,
  open) needs a second implementer or a supplicant specification table.
  `WifiClient.iwlist_supported_channels(wifi_band)` and `WifiRadio.get_mode` (replaced by
  `get_modes`, a set of `WifiPhyMode`) are deprecated; `WifiNeighbor.security_mode` stays text.
  `WifiMeshWhiteBox.get_raw_easymesh_tlvs(message_type)` waits for the EasyMesh message
  names from a specification.
- **`QosRule.match` text that does not parse stays untyped.** The released contract
  defined no grammar. The `testoperations` reader gives no classifier (`None`) for text
  it cannot parse, and `match` keeps the text as given; a classifier holds at most one
  source and one destination port range. Widening needs a producer that writes more.
- **"Packet storm" meaning.** The released implementers apply a loss burst; the name could
  also mean packet duplication. `PacketStorm` keeps the released meaning (`duplicate_percent`
  is optional, `None` means not requested). The contract's meaning awaits a maintainer decision.
- **Compatibility exemptions.** `flash_via_bootloader` keeps `Any` because implementers
  declare framework types the contract cannot accept (parameter contravariance);
  `start_tcpdump` is deprecated, the whole member, in favour of `start_capture`, and its
  `filters` parameter keeps its `Any` in class (a) until the member's removal; `HwConsole.get_console` and
  `get_interactive_consoles` keep their released `Any` returns, their narrowing to
  `Console` announced. The open values `DhcpServer.provision_cpe` options and the DHCP
  trace packets keep `object`, counted by the typing ratchet. Closing them needs a
  maintainer to decide whether implementers change their declarations, or a typed shape
  with a second implementer's evidence.
- **`Console` has no `expect` / `expect_exact`.** A console that satisfies the protocol
  statically cannot carry pexpect's own pattern type without the package depending on
  pexpect. Callers that match patterns keep the concrete console type.

**Not a gap here:** DHCP integer option width per code. `DhcpOption.value` is text, and its
docstring states the rule: the option code fixes an `INTEGER` value's width, and a driver
refuses a value its device cannot carry.

**Trigger to act:** The trigger each bullet names: a second implementer, a specification
table or a maintainer decision for that gap; for a deprecated option string, the release
that would remove it (a typed successor or a decision to drop it is due before then).

**Out of scope right now because:** Each gap needs evidence the precise-types change did
not have, and a vocabulary guessed now would be a contract change to undo later; the
change typed only what evidence supported.

**Design notes (when picked up):** follow the deprecation shapes of
`docs/architecture/precise-types-design.md` (a typed successor beside the released form,
then a period); take a specification's vocabulary first where one exists; close a
compatibility exemption only with the typing ratchet's count lowered in the same change.

**Cross-references:** `docs/architecture/precise-types-design.md` ("Retypes"),
`packages/testprotocols/DEPRECATIONS.md`, `models/wifi.py`, `models/switch.py`.
`docs/proposals/2026-10-05-precise-types.md`; PR #73.

---

## 2026-10-05 — Wi-Fi: concepts the reviewed families have and the contract cannot express [priority: low]

**Signal:** Comparing the Wi-Fi contract with its reviewed families
(`docs/architecture/precise-types-families.md`, "Wi-Fi"; the reference is Wi-Fi Data
Elements v3.0, Wi-Fi EasyMesh v6.1 and TR-181 Device:2.21) found concepts that a family
reports or configures and no member or vocabulary value holds. A driver raises
`NotSupportedError` for a write, or keeps the plain `str` form of a read while the field
accepts it.

- **A radio per 5 GHz sub-band.** `WifiRadio` holds one radio per band; a dual-5 GHz
  device (Data Elements reports the UNII sub-bands) has no form.
- **Channel widths.** 80+80 MHz reads back as 160; the two 320 MHz channelisations
  (TR-181 `320MHz-1` / `320MHz-2`) collapse into one; an automatic width (TR-181 `Auto`,
  a cloud-managed family's `auto`) can be neither set nor read, like automatic channel.
- **Security modes with no member.** The WPA2/WPA3-Enterprise transition on a driver that
  speaks only TR-181 (which has no such value), per-client PSKs, DPP key management
  (`dpp`, `dpp+sae`), TR-181 `WPA3-Personal-Compatibility`, legacy WPA and WEP.
- **Wired mesh backhaul.** An EasyMesh backhaul may be Ethernet, MoCA or G.hn (Data
  Elements `LinkType`); `WifiMeshLink` holds a Wi-Fi link only, and `backhaul_link=None`
  reads as "no uplink".
- **The mesh root on a cloud- or virtually-managed family.** Its root node (a gateway, a
  mesh portal) has no `MeshRole` member; hop count 0 still identifies it.
- **The Wi-Fi share of channel utilisation.** A family that reports only total and
  non-Wi-Fi shares fills `busy_pct` and `interference_pct`; the Wi-Fi share has no field.
- **MAC ACL mode.** `DENY` has no standard TR-181 form, and on a cloud-managed family with
  no per-SSID MAC list `ALLOW` is unsupported and `DENY` is network-wide.

**Trigger to act:** A test that needs one of these concepts on a family that has it.

**Out of scope right now because:** Each needs a member or a vocabulary value that no test
asks for yet; the precise-types change typed what the released contract already carried.

**Design notes (when picked up):** take the standard data model's form first (Data
Elements, TR-181), as the precise-types Wi-Fi vocabularies did; a value a family lacks
stays a `NotSupportedError` cell.

**Cross-references:** `docs/architecture/precise-types-families.md` ("Wi-Fi"),
`docs/architecture/precise-types-design.md` ("Wi-Fi vocabularies"), `wifi_radio.py`,
`wifi_bss.py`, `wifi_mesh.py`, `models/wifi.py`.

---

## 2026-10-18 — managed-router method grain: families left without a route [priority: low]

**Signal:** The method-grain review of the managed-router archetype (design question 11;
`docs/architecture/managed-router-protocol-design.md` §6 "Method grain (design question
11)") leaves two end states some reference families cannot reach through the contract:

- **Zones on Nokia SR OS.** No zone firewall; every `FirewallZones` member is per-method
  unsupported there (documented absence; design §8, SR OS list).
- **Zone networks on IOS-XE, VRP, Comware, OneOS6, FortiOS and RouterOS.** A zone keeps
  only interfaces; `add_zone_network` and `remove_zone_network` are refused (design §8).
  Whether a shared capability publishes values most families refuse is the open §11 question
  on the shared-capability value space.

**Trigger to act:** A test that needs one of these end states on one of these families, or
the public proposal on the shared-capability value space (design §11).

**Out of scope right now because:** Each is a documented absence of the family, not a
contract defect; a new member would be a tier member with no consumer.

**Design notes (when picked up):** Zone networks belong to the value-space question
(union with per-value refusals, or intersection with an owning-archetype tier).

**Cross-references:** `firewall_zones.py`; design §6 "Method grain",
§8 "Lossy mappings", §11.

---

## 2026-10-18 — multi-step replaces outside the managed-router reference set [priority: low]

**Signal:** The PR #93 reviews asked two things of the list-replacing and record-shaped
writes: whether the in-flight window of a multi-step replace on a released member is a grain
question, and whether the record-shaped whole-replace writes (`Bgp.set_bgp_config`,
`Ospf.set_ospf_config`, `SiteToSiteVpn.set_vpn_config`, the deprecated
`SdwanPolicyManager.apply_policy`) should be split. The managed-router method-grain review
answered both on the eight router reference families: the record-shaped writes stay whole
(each concern has one writer) and state their failure outcome, and a window is judged at the
driver before it is read as a grain defect (a documented mechanism closes it, otherwise a
`lossy:` line of the family). The same writes on the appliance and switch archetypes'
families were not reviewed.

**Trigger to act:** The next archetype review of a device class composing these
capabilities (`sdwan`, `switch`), or a test on such a family that observes a window.

**Out of scope right now because:** The reference drivers that show a family's steps exist
only for the router families; judging other families needs their drivers.

**Design notes (when picked up):** Apply design question 11 per member with the three
levels of the managed-router design §6 "Method grain": the shape, the driver's documented
mechanism, then the family's `lossy:` line.

**Cross-references:** `docs/proposals/README.md` questions 8 and 11; managed-router design
§6 "Method grain", §8 "Failure outcomes".

---

## 2026-10-05 — `SnmpClient` typed varbind return [priority: low]

**Signal:** The typed SNMP members (`snmp_get`, `snmp_walk`, `snmp_set`,
`snmp_bulk_get`) take typed parameters but return the tool's output text, as the released
`execute_snmp_command` did. A test parses the varbinds itself.

**Trigger to act:** A second SNMP client implementer whose output parse can be compared
with the first, or a test that asserts on a varbind's type or value.

**Out of scope right now because:** One client family's output text is the only evidence;
a varbind record built from it would fix that tool's rendering into the contract.

**Design notes (when picked up):** a frozen `SnmpVarbind(oid, value_type, value)` record
whose `value_type` is the RFC 2578 SMI type (`SnmpValueType` plus the counter types a
read can return), returned by new members beside the text ones (shape 5).

**Cross-references:** `snmp_client.py`, `models/networking.py` (`SnmpValueType`),
`docs/architecture/precise-types-families.md` ("SNMP and NTP").
`docs/proposals/2026-10-05-precise-types.md`; PR #73.

---

## 2026-10-05 — QoE completions a measurement family cannot express [priority: low]

**Signal:** `MeasurementSpec.completion` is typed `QoeCompletion | str` (its deferral in
the 2026-06-11 bare-`str` entry is lifted by the precise-types proposal). Not every
reviewed family has every member: an independent browser-automation family has no form for
`COMMIT`, and its own `networkidle2` (at most two connections for 500 ms) has no member.
Values with no member stay readable as text during the deprecation period; a driver raises
for a member its tool cannot wait for.

**Trigger to act:** A test that needs a completion no member names, or a second
implementer family whose completions differ from the released one's.

**Out of scope right now because:** The four page-load states come from the released
implementers' family and the HTML standard's load events; adding a member for one
family's extra state would put that tool's vocabulary into the contract.

**Design notes (when picked up):** a new `QoeCompletion` member only when two families
share the state; otherwise the driver maps or raises, as now.

**Cross-references:** `models/qoe.py` (`PageCompletion`, `QoeCompletion`),
`docs/architecture/precise-types-families.md` (6, "Traffic generation, impairment and
QoE"), `docs/proposals/2026-10-05-precise-types.md` (P10).

---

## 2026-06-11 — appliance health / online capability [priority: medium]

**Signal:** Composing `SdwanApplianceDevice` wanted an online/uptime check, but the
existing `device_management.DeviceManagement` is **Linux-host-shaped** (ps options,
memory, board logs, boot-time log, arbitrary file content) — a cloud-managed
appliance can satisfy only a couple of its methods via its management API. Putting
it on the appliance archetype would be the same substrate mismatch the appliance
reshape removed (conntrack / pcap / ip_interface / nat), so it was **left off**.

**Trigger to act:** First test that needs to assert an appliance is reachable /
report uptime / reboot it through the typed contract.

**Update (2026-10-05):** `Router.read_telemetry() -> Telemetry` (the precise-types change)
reaches `SdwanApplianceDevice` through `routing: Router`. Its `Telemetry.uptime_seconds`
is `float | None`, the shape this entry's design note gives, so a cloud-managed appliance
that reports no uptime fills `None`; the rest of this entry stands.

**Out of scope right now because:** No current test needs it; `ApplianceUplinks`
status already implies reachability, and provisioning/health checks can use a
driver-internal call meanwhile. Designing a health capability speculatively risks
the wrong shape.

**Design notes (when picked up):** a small `ApplianceHealth` (or similar) Protocol —
`is_online() -> bool`, `get_uptime_seconds() -> float | None`, `reboot() -> None`,
maybe `read_event_log(since_s) -> list[...]` — mapping to the vendor's device-status
/ event endpoints. Add `health: ApplianceHealth` to `SdwanApplianceDevice` once
seeded. Do **not** reuse the host-shaped `DeviceManagement`.

**Cross-references:** `devices/sdwan.py` (`SdwanApplianceDevice`),
`device_management.py` (the host-shaped one to NOT reuse), `appliance_uplinks.py`.

**Update 2026-10-20 (CPE gateway design, M17):** the read-only base landed as
`testprotocols.device_health:DeviceHealth` (`is_online`, `get_seconds_uptime`,
`read_cpu_load`, `read_memory_utilization`, `read_running_processes`,
`read_log_entries`), split off `DeviceManagement`, which inherits it (`SPLITS.md`
2026-10-20). It differs from the sketch above in two ways: `get_seconds_uptime`
returns `float`, not `float | None` (an appliance that publishes no uptime raises
`NotSupportedError`), and the base carries the process-list read, which a closed
product may raise on. The appliance composes it as `health: DeviceHealth` when its
own trigger fires; the sketch's `reboot()` is `device_lifecycle`'s.

**Update (2026-10-23, the appliance verification record):** none of the five reviewed
families publishes an uptime duration through `Router.read_telemetry`; every reference
driver fills `Telemetry.uptime_seconds` with `None`. Three of the five publish a boot
time instead. So `DeviceHealth.get_seconds_uptime`, which raises where no uptime is
published, would raise on two families and need a derivation from the boot time on the
other three. Whether the appliance composes `DeviceHealth`, or `Telemetry` gains a boot
time beside the duration, is a question for the harmonisation review
(`docs/architecture/sdwan-appliance-protocol-design.md`, "Verification record
(2026-10-23)", findings).

**Update (2026-12-03, the harmonisation proposal, P3):** the boot-time half is answered:
`Telemetry.boot_time` (`datetime | None`) carries the device's boot time where the plane
publishes one, beside `uptime_seconds`, and a driver never computes one from the other.
Whether the appliance composes `DeviceHealth` stays open, since two of the five reviewed
appliance families publish neither an uptime nor a boot time
(`docs/proposals/2026-12-02-harmonisation.md`, P3 and "Not proposed").

---

## 2026-06-14 — `IgmpSnooping` [priority: HIGH]

**Signal:** The managed-switch design round
(`docs/architecture/l2-switch-protocol-design.md`) cross-vendor review found IGMP snooping
clears the strong-majority bar (5–6/6) across the reviewed access-switch
families, but the design-target (Meraki MS225) exposes **no API config** —
snooping runs by default and is toggled in the controller UI only — and no
switch test drives it yet.

**Trigger to act:** First switch scenario asserting multicast group containment
/ snooping behaviour at L2.

**Out of scope right now because:** No consumer test, and the design-target has
no programmatic surface to drive; a speculative shape would need rework on first
real use.

**Design notes (when picked up):** a snooping vocabulary (enable / querier /
group-membership read) seeded then. `models/multicast.py` currently holds only
the IGMPv3 record-type codes (`MulticastGroupRecordType`, RFC 3376) and the
`McastSource` / `McastGroup` aliases — **not** a snooping vocabulary. Coordinate
with `MulticastRouting` (below) for shared multicast vocab.

**Cross-references:** `docs/architecture/l2-switch-protocol-design.md`, `models/multicast.py`,
`MulticastRouting` (this file).

---

## 2026-06-14 — `PortMirror` (SPAN) [priority: medium]

**Signal:** Managed-switch design round: the SPAN-session concept is 6/6 present
across the reviewed access families, but it **straddles the
`TrafficControllerDevice` / `pcap` boundary** (capture is the traffic device's
job — the netem precedent in `SPLITS.md`), and the design-target exposes only a
per-port mirror, not a multi-source SPAN object.

**Trigger to act:** A test needing switch-side mirror-session config that is
distinct from host packet capture.

**Out of scope right now because:** No driving test, and the device-boundary
decision (switch-owned mirror vs traffic-controller capture) needs to be settled
on real evidence rather than guessed.

**Design notes (when picked up):** a `PortMirror` protocol (session: source
ports + direction → destination port) on the switch archetype; record the
boundary with `pcap` / `TrafficControllerDevice` explicitly.

**Cross-references:** `docs/architecture/l2-switch-protocol-design.md`, `pcap_capture.py`,
`SPLITS.md` (2026-05-02 netem precedent).

---

## 2026-06-14 — `MulticastRouting` (PIM) [priority: medium]

**Signal:** L3-switch design round (`docs/architecture/l3-switch-protocol-design.md`):
PIM-SM + RP reaches 5/6 present across the distribution review set
(Meraki / Aruba CX / Juniper / Catalyst full, FortiSwitch ◐ standalone-only,
UniFi ✗) — the **same headcount** as the admitted `GatewayRedundancy` — but is
deferred on the **driving-test discriminator**: high surface area and no switch
test drives it, whereas `GatewayRedundancy` carries a first-hop-failover test.

**Trigger to act:** A switch scenario asserting routed multicast distribution.

**Out of scope right now because:** Large, vendor-divergent surface admitted on
a real test, not on headcount alone.

**Design notes (when picked up):** reuse `RouteEntry` (`models/wan_edge.py`) and
a multicast vocab; coordinate with `IgmpSnooping` for shared multicast
vocabulary.

**Cross-references:** `docs/architecture/l3-switch-protocol-design.md`, `IgmpSnooping` (this
file), `models/multicast.py`.

---

## 2026-06-14 — `Bgp` on the mandatory `L3Switch` [priority: low / note]

**Signal:** L3-switch design round: the existing `Bgp` protocol (`bgp.py`) is
reusable as-is, but BGP **fails the L3-switch majority bar** (4/6 under the
◐-counts-as-present convention — Aruba CX / Juniper / Catalyst full, FortiSwitch
◐ standalone-only, absent on the design-target MS355 and on UniFi). It is
therefore composed only on the optional `L3SwitchRouted(L3Switch, Protocol)`
variant, never on the mandatory `L3Switch`.

**Trigger to act:** A switch test (across more than the routed minority) that
drives BGP into the mandatory baseline.

**Out of scope right now because:** Forcing a minority-of-segment capability onto
every L3 switch is exactly the one-vendor-shape risk the cross-vendor bar guards
against; the optional variant covers the routed deployments meanwhile.

**Design notes (when picked up):** promote `bgp: Bgp` from `L3SwitchRouted` to
the mandatory `L3Switch` only on test evidence; no model change needed
(`BgpConfig` / `BgpPeerStatus` / `BgpNeighbor` / `BgpSessionState` already live
in `models/sdwan_appliance.py`, imported by `bgp.py`).

**Cross-references:** `docs/architecture/l3-switch-protocol-design.md`, `bgp.py`,
`models/sdwan_appliance.py`.

---

## 2026-06-14 — `SwitchStacks` / stack-scoped config [priority: low]

**Signal:** Managed-switch design round: most reviewed families expose physical
stacking and stack-level state (and stack-level L3 on the distribution set); no
current test exercises it.

**Trigger to act:** A test asserting stack membership, stack-scoped config, or
stack-member failover.

**Out of scope right now because:** No consumer, and the surface is
vendor-divergent — seed on evidence.

**Design notes (when picked up):** a stack-membership read plus stack-scoped
config accessors; design the shape against the first consumer.

**Update 2026-06-15 (driver evidence — trigger NOT yet fired):** a Meraki
L3-switch driver hit the stack-scope endpoint divergence (per-device routing
endpoints return 400 on stack members) and absorbed it **driver-side** via
stack-scoped vs per-device endpoint selection (a `_stack.py` helper across
`routed_interfaces` / `static_routes` / `routing_read` / `interface_dhcp`); the
contract method shape was preserved. A driver needing stack membership
*internally* is **not** the trigger — the trigger remains a **test** asserting
stack membership / stack-scoped config / member failover. If/when it fires, the
shape is a composed `SwitchStacks` capability (optionally a
`L3SwitchStacked(L3Switch, Protocol)` tier that adds it, mirroring
`L3SwitchRouted`/`bgp`) — **not** a role-defined device type, since stacked/
standalone is mutable state, not a capability superset.

**Cross-references:** `docs/architecture/l2-switch-protocol-design.md`,
`docs/architecture/l3-switch-protocol-design.md`.

---

## 2026-06-14 — `IpSourceGuard` (`FirstHopSecurity` optional extension) [priority: low]

**Signal:** Spec-review feedback on the switch design proposed first-hop security;
the dedicated concept-check landed `FirstHopSecurity` (DHCP snooping + DAI) as an
`L2Switch` baseline capability, but **IP Source Guard** is present on only 5/6
reviewed hardware families (Aruba 1960, Catalyst 9200L, Juniper EX2300, Omada,
Arista) and is absent/uncertain on the cloud targets (Meraki MS225, UniFi), so it
was kept **out** of the baseline `FirstHopSecurity` shape.

**Trigger to act:** First test asserting source-IP filtering against the
DHCP-snooping binding table.

**Out of scope right now because:** Borderline cross-vendor and unproven on the
cloud design-target; the baseline DHCP-snooping + DAI surface covers the evidenced
cases.

**Design notes (when picked up):** add as an optional `FirstHopSecurity` method
(or a sibling capability) reusing the snooping binding-table model; drivers
lacking it raise unsupported-capability.

**Cross-references:** `docs/architecture/l2-switch-protocol-design.md` (`FirstHopSecurity`).

---

## 2026-06-14 — `Vrf` / multi-VRF awareness [closed 2027-01-02]

**Signal:** Spec-review feedback: modern distribution switches use VRFs for
segmentation. VRF is present on the enterprise on-box families (Catalyst 9300,
Aruba CX 6300, Juniper EX4400, Arista CCS-720XP) but **absent on the design-target
— Meraki MS225/MS355 have a single global routing table** (VRF on Meraki is
IOS-XE-only: MS390 / Cloud-Managed Catalyst, 17.18+) — and absent on UniFi. ~4/6
(5/7 with Arista), patterning exactly like `Bgp`.

**Trigger to act:** A VRF-capable driver **and** a test asserting per-VRF
segmentation / overlapping addressing.

**Out of scope right now because:** The design-target cannot exercise it, so the
L3 models are scoped to the default VRF (stated explicitly in the L3 design);
adding speculative multi-table fields ahead of a consumer violates the
grow-on-evidence rule.

**Design notes (when picked up):** add an optional `vrf: str | None = None` field
(default → global table, back-compatible) to `RoutedInterfaces` / `StaticRoutes`
/ `RoutingRead` / `Ospf` and a `vrf` selector on the reads; a driver without VRF
ignores it or raises unsupported-capability for a non-default value. This is a
`SPLITS.md`-worthy reshape of those models when it lands — pre-designed here to
keep the future change clean.

- 2026-09-28: `RouteEntry.vrf: str | None = None` landed with the managed-router
  archetype (design M21, M42) — the read field only. The `vrf` selector on the
  reads and the configuration fields on `RoutedInterfaces` / `StaticRoutes` /
  `Ospf` still wait for this entry's trigger.

**Cross-references:** `docs/architecture/l3-switch-protocol-design.md` (§New capabilities →
*Scope — default VRF only*; Arista v2 VRF note), `models/switch_routing.py`,
`static_routes.py`, `models/wan_edge.py` (`RouteEntry`).

**Update (2026-10-29, the L3 switch verification record):** the five on-box L3 columns'
planes address VRFs or routing instances, and no switch member or model carries one at
the verified pin, so the drivers address the default VRF and a non-default VRF has no
input to refuse. The entry's trigger and design notes stand
(`docs/architecture/l3-switch-protocol-design.md`, "Verification record (2026-10-29)",
findings).

**Update (2026-12-02, the harmonisation proposal):** the entry stands. No member of the
four archetype sets the review compared takes a VRF (only the read field `RouteEntry.vrf`
names one), so there is no multi-VRF shape to harmonise; the trigger and design notes are
unchanged (`docs/proposals/2026-12-02-harmonisation.md`, "Not proposed").

**Update (2026-12-04, the managed-router scope proposal):** the entry stays open. Two inputs
landed on one member or record each: P5, `NetworkProbe.icmp_can_reach(vrf=)`, the instance an
echo is sent in; P7, `StaticRoute.vrf`, the instance a static route is written in, the route
identified by its name within that instance (`remove_static_route(name, vrf=None)`; maintainer
decision 2026-12-05) and `list_static_routes` listing every instance. Both use the
vocabulary of `RouteEntry.vrf`, `None` the main table, and neither creates an instance.
P12 adds a third, `ProbeConfig.vrf`, the instance a configured `ReachabilityProbe` probe runs
in, in the same vocabulary. The `vrf` selector on the reads and the instance fields on
`RoutedInterfaces` and `Ospf` still wait for this entry's trigger
(`docs/proposals/2026-12-04-managed-router-scope.md`, P5, P7, P12). The main table has no
name in this vocabulary (maintainer decision 2026-12-05): a driver refuses the family's own
name or number for it per value, and a read reports it as `None`.

**Update (2026-12-26, the routing-processes proposal):** closed for `Ospf` and `Bgp`, whose
members select a process by the keyword `vrf` (and, for OSPF, `version`) and list every process
held (`list_ospf_processes`, `list_bgp_processes`), and for `RoutingRead`, whose entries are
tagged (`RouteEntry.vrf`). The pre-designed `vrf` field on the `Ospf` record is not taken: `None`
and the operational reads carry no record. The entry stays open for `RoutedInterfaces`: a
`RoutedInterface` does not say which instance it is in. *Trigger to act:* a test that has to read
or place an interface's instance (`docs/proposals/2026-12-25-routing-processes.md`, P1 to P3 and
"Out of scope").

**Update (2026-12-27, the left-out-objects proposals):** `vrf` has one meaning across the package,
the part of the device that has its own routes, whatever the family calls it, and `None` is the
instance the driver works in by default, which replaces "the main table" above
(`docs/archetypes/README.md`, "One meaning of `vrf`"). `StaticRoutes.list_vrfs` lists the instances a
device holds. An instance is now taken by the rule lists of `L3Firewall`, `L7Firewall`, `NatRules`,
`TrafficShaping`, `SdwanPolicyManager` and `SiteToSiteVpn`, by `ApplianceVlans`, by
`AaaClient.add_server` and by the syslog switch pair, and stated by `VlanConfig`, `DhcpLease`,
`NtpServer`, `SyslogServer`, `AaaServerConfig` and the next hop of a `StaticRoute` (`gateway_vrf`)
(`docs/proposals/2026-12-27-every-rule-shown.md`, P1; `2026-12-27-lan-and-routing-records.md`, P2;
`2026-12-27-probes-and-routes-shown.md`, P5; `2026-12-27-servers-channels-bindings.md`, P1, P2, P4).
The entry stays open for `RoutedInterfaces`, on the trigger of 2026-12-26.

**Update (2027-01-02, the router-settings proposal): closed for `RoutedInterfaces`, the last member
this entry named.** `RoutedInterface.vrf` states the instance an interface is in, and
`set_interface` moves it. The trigger, a test over several instances, was not met; the reason is
another and enough by itself: `list_interfaces` already lists the interfaces of every instance, and
a reader could not tell one in an instance of its own from one in the default instance
(`docs/proposals/2027-01-02-router-settings.md`, P1).

---

## 2026-06-14 — `Vxlan` / EVPN fabric [priority: low–medium]

**Signal:** Spec-review feedback: VXLAN + EVPN campus fabric is a defining
modern-distribution feature (Catalyst 9300, Aruba CX 6300, Arista 720XP).

**Trigger to act:** A campus-fabric test scenario (overlay reachability, VNI
mapping, EVPN peering).

**Out of scope right now because:** Massive, vendor-divergent surface area and no
driving test — same bucket as `MulticastRouting`.

**Design notes (when picked up):** a dedicated capability (VNI↔VLAN mapping, VTEP
config, EVPN address family) seeded on real evidence — large enough to warrant
its own design doc.

**Cross-references:** `docs/architecture/l3-switch-protocol-design.md`, `MulticastRouting`
(this file).

---

## 2026-06-14 — `RoutingPolicy` (route redistribution / route-maps / prefix-lists) [priority: medium]

**Signal:** Spec-review feedback: L3 switches running OSPF/BGP commonly
redistribute connected/static routes into the IGP via route-maps / prefix-lists.
Present on the on-box families, limited on the cloud target.

**Trigger to act:** A test asserting route redistribution or route filtering.

**Out of scope right now because:** The route-map / prefix-list **expression** is
highly vendor-divergent and there is no driving test; an intent-level shape needs
real evidence to avoid baking in one vendor's grammar.

**Design notes (when picked up):** either a `RoutingPolicy` capability (normalized
match/set predicates + redistribution rules) or bounded redistribution fields on
`Ospf` / `Bgp`; design the normalized expression on the first consumer.

**Cross-references:** `docs/architecture/l3-switch-protocol-design.md`, `bgp.py`,
`models/switch_routing.py` (`Ospf`).

**Update (2026-12-27):** the rules that decide which networks BGP advertises are read
(`BgpConfig.advertisement_rules`, `docs/proposals/2026-12-27-lan-and-routing-records.md`, P4),
redistribution included; no member writes one. The entry stays open for the write.

---

## 2026-06-14 — `Bfd` (Bidirectional Forwarding Detection) [priority: low]

**Signal:** Spec-review feedback: BFD is standard for fast convergence on
distribution uplinks alongside OSPF/BGP. Present on the on-box families,
limited/absent on the cloud target.

**Trigger to act:** A convergence-time test.

**Out of scope right now because:** No driving test; a speculative toggle adds
surface without evidence.

**Design notes (when picked up):** model as an optional toggle (interval /
multiplier) on `OspfInterfaceSettings` and `BgpNeighbor` — **not** a standalone
capability.

**Cross-references:** `docs/architecture/l3-switch-protocol-design.md`
(`OspfInterfaceSettings`), `bgp.py` (`BgpNeighbor`).

---

## 2026-06-15 — explicit per-port RADIUS-server selection on `AccessPolicy` [priority: low]

**Signal:** During the MD225 (Meraki MS-class) switch-driver implementation, the
`port_security.py` module docstring states the access policy *"references RADIUS
servers by name from the composed `radius` (`RadiusClient`) registry"* — but the
`AccessPolicy` record (`models/switch.py`) carries **no field naming which
servers** a port's policy should use. Today the link is implicit: a `DOT1X`
policy authenticates against whatever is registered in the composed
`RadiusClient`, with no per-port subset selection.

**Trigger to act:** First test or driver that must point different ports at
**different** registered RADIUS server sets (i.e. more than one server group in
play across the switch's access policies), rather than a single implicit
registry.

**Out of scope right now because:** No consumer needs per-port server selection;
the single implicit-registry link covers every evidenced 802.1X/MAB case, and the
reviewed design-target inlines one server set per access policy. Adding the field
speculatively ahead of a driving test risks the wrong shape (e.g. names vs group
ids).

**Design notes (when picked up):** add an optional
`radius_server_names: list[str] = field(default_factory=list)` to `AccessPolicy`
— empty meaning "driver uses the default/whole registry" so the change is
back-compatible. Drivers map the names → vendor server refs; on Meraki the names
resolve to the bound access policy's inline `radiusServers` array (see the
SPLITS.md shared-backing-object entry). This is a `SPLITS.md`-worthy model reshape
when it lands.

**Cross-references:** `port_security.py` (`PortSecurity`, the docstring claim),
`models/switch.py` (`AccessPolicy`), `radius_client.py` (`RadiusClient`),
`SPLITS.md` (2026-06-15 `RadiusClient`/`PortSecurity` shared-backing-object
entry).

**Update (2026-10-24, the L2 switch verification record):** one reviewed L2 column (and its
L3 counterpart) binds a port's 802.1X to a network-scope access policy that carries the
RADIUS servers; the reference driver applies the network's first custom policy, which
`AccessPolicy` cannot name. The trigger has not fired: no test points different ports at
different server sets (`docs/architecture/l2-switch-protocol-design.md`, "Verification
record (2026-10-24)", findings).

---

## Implemented

- **2026-06-12 — `SdwanPolicyManager` typed path-steering surface** (deferred
  2026-06-11): trigger fired — operator acceptance steering/route-decision
  tests drove the exact shape. Landed as `SteeringScope` / `FlowMatch` /
  `UplinkSelectionRule` + `set_uplink_selection` / `get_uplink_selection`;
  performance classes reuse `SLAPolicy` by name (no separate
  `PerformanceClass`). Both existing implementations migrated in step.
  Design record: `docs/architecture/typed-path-steering-protocol-design.md`.

- **2026-06-12 — Static-route configuration** (deferred earlier the same
  day): landed as the sibling `StaticRoutes` capability
  (`add_static_route` / `remove_static_route` / `list_static_routes` over
  `StaticRoute(name, destination_cidr, next_hop)`), composed on **both**
  WAN-edge archetypes — `Router` stays read-only. Per-entry CRUD (all five
  reviewed families store static routes as individual objects);
  configuration-view read deliberately added beyond the original sketch.
  Both existing implementations migrated in step.
  Design record: `docs/architecture/static-routes-protocol-design.md`. (From 0.14.0 the
  record is one entry per next hop and the removal takes the entry's key: the 2026-12-13
  bullet below.)

- **2026-06-12 — BGP configuration + operational read** (the last entry of
  the SD-WAN seeding round): landed as the sibling `Bgp` capability on both
  WAN-edge archetypes — `set_bgp_config` / `get_bgp_config` (whole-replace
  `BgpConfig(enabled, as_number, neighbors, advertised_networks)`) plus the
  operational reads `get_bgp_neighbors` (`BgpPeerStatus` with the RFC 4271
  `BgpSessionState` vocabulary) and `get_learned_routes`. Config is 5/5
  across the reviewed families; the operational reads are 4/5 and carry the
  unsupported-capability convention per method. Both existing
  implementations migrated in step.
  Design record: `docs/architecture/bgp-protocol-design.md`.

- **2026-08-23 — decoy-target derivation** (deferred earlier the same day):
  trigger fired at the agreed release window — landed in 0.11.2 as
  `testoperations.segmentation.derive_decoy_target` → `DecoyDerivation`
  (RFC 5737 TEST-NET-2, single fixed range, hard fail-closed; containment
  both ways; valid other-family entries skipped, malformed entries raise —
  never fail-open). Composes with `build_deny_rule`; the org-scope
  advertised-set supplier remains the deferred `OverlayAdvertisements`
  entry above.

- **2026-08-23 — result-returning reachability await** (deferred earlier
  the same day): trigger fired at the agreed release window — landed in
  0.11.2 as `testoperations.waiting.await_reachability` →
  `ReachabilityAwait`, over the shared private `_await_reading`
  reading-loop core; `wait_for_reachability` unchanged (the
  readiness/evidence split), anti-echo budget-expiry case in the unit
  suite. Design record: the dated contract note in
  `docs/architecture/testoperations-selection-and-waiting-design.md`.

- **2026-09-04 — `HeldPrefixes` (held addresses on an instrument's own
  interfaces)** (not previously deferred — landed on first consumer
  evidence): a substrate/tool capability, `hold(address)` / `release(address)`
  / `held()` over normalized `host/prefixlen` strings; the instrument
  allocates a loopback-class interface per held address, so no interface
  name crosses the contract and one address is released without disturbing
  another. Evidence, stated honestly: **one written consumer** (a consumer's
  LAN-side route-exchange scenario, where a routing peer holds the
  downstream prefix it advertises to the device under test) **and one
  planned** (a static-downstream scenario on the same instrument). Neutrality
  by substrate universality (Linux dummy as the vendor-free reference; five
  substrates surveyed, one implemented). **No upstream archetype member**: the
  routing-instrument archetype composing it stays downstream and lifts to
  commons when a second router instrument materializes — the archetype's own
  recorded trigger. Design record:
  `docs/architecture/held-prefixes-substrate-design.md` (substrate survey to
  ratify on landing).

- **2026-09-09 — `set_subnet_advertised` (single-subnet overlay
  advertisement flip)** (not previously deferred — landed on consumer
  evidence): a `testoperations.homing` operation, a read-modify-write over
  the whole-replace `SiteToSiteVpn` configuration — an existing entry keeps
  its position and takes the flag, an absent entry is appended on advertise
  and left absent on withdraw, the role and hubs pass through, subnets match
  by exact string, and a converged state performs no write. Evidence, stated
  honestly: **one private upstream consumer** (the homing helper
  `_set_advertise`, the same RMW shape with drop-on-withdraw — kept as is,
  since its callers delete the subnet's VLAN in the same operation) **and one
  written scenario consumer** (a consumer's static-downstream scenario, which
  advertises a static route's subnet into the overlay and withdraws it while
  the route stays local). One reviewed family lists static-route subnets in
  the overlay configuration automatically — live-observed, not published —
  and the operation does not encode it: the semantics hold either way.
  Observation for the record: three facet-level RMWs now exist over the
  whole-replace contract (this operation, `_set_advertise`, and a downstream
  full-tunnel hub-flag helper); a generic mutate-with-callback operation has
  no driving test, so consolidation is deferred to a third shared consumer.
  Proposal and review: the consumer's dated proposal record (2026-09-09,
  accept-with-conditions).
  **Update (2026-12-20, the own-state proposal, P4):** the operation reads the
  overlay in the current form of `get_vpn_config` (the legacy form for a driver
  that has no `form` parameter or refuses `"current"`) and rebuilds the record
  by copying it and changing `subnets` only, so the participation's own state
  and each hub's `default_route_enabled` pass through. A static route held
  switched off is no longer left out of the subnets a family derives from its
  static routes: the decision of 2026-12-17 ("a static route held switched off
  is not a local subnet") is reversed by the maintainer's decision of
  2026-12-18, and `SiteToSiteVpnConfig.subnets` lists the prefix of every
  source, the switched-off ones too. The operation's semantics are unchanged.

- **2026-12-03 — `SwitchQos` paired reads for `set_trust_mode` and `set_dscp_cos_map`**
  (deferred 2026-10-17): trigger fired — the harmonisation review, an archetype review of the
  device classes composing `SwitchQos`, took it up. Landed as `get_trust_mode(port) ->
  QosTrustMode` and `get_dscp_cos_map() -> dict[int, int]`, the whole table with defaults
  included, each per-method unsupported where the family publishes no such read;
  `set_dscp_cos_map` states that it replaces. Proposal:
  `docs/proposals/2026-12-02-harmonisation.md`, P8.

- **2026-12-03 — `EventLogEntry.hostname`: an empty string where a family publishes no
  host** (deferred 2026-10-22): trigger fired — a second archetype composes `DeviceHealth`
  (the managed router) on families whose log lines carry no host. Announced: the field
  narrows to `str | None`, `None` where the log line carries no host, and a driver never
  substitutes the device's own name; until removal it writes `""` there. Register row:
  `DEPRECATIONS.md`, `EventLogEntry.hostname` (`field`, `next release`). Proposal:
  `docs/proposals/2026-12-02-harmonisation.md`, P2.

- **2026-12-03 — `LinkHealthReport.loss_percent`: 0.0 where a family has no sample**
  (deferred 2026-10-23): trigger fired — the harmonisation review of the shared SD-WAN and
  gateway models. Announced: `loss_percent` narrows to `float | None`, `None` where no sample
  exists, and with it `route_installed` and `sla_compliant` to `bool | None`. Register row:
  `DEPRECATIONS.md`, `LinkHealthReport.loss_percent`, `route_installed` and `sla_compliant`
  (`field`, `next release`). The companion sentinels this entry listed are announced too:
  `RouteEntry.gateway`, `interface` and `metric` by PR #66 (their own register row), and
  `RedundancyGroup.virtual_ip`, which its 2026-10-29 update recorded, by the same proposal
  (register row `RedundancyGroup.virtual_ip` and `interface`). Proposal:
  `docs/proposals/2026-12-02-harmonisation.md`, P2.

- **2026-12-03 — `PortStatusEntry` error and discard counters: `0` where a family publishes
  none** (deferred 2026-10-24): trigger fired — the harmonisation review of the shared switch,
  appliance and gateway models. Announced: the four counters narrow to `int | None` with the
  default `None`, `None` where the family publishes no counter of that kind. Register row:
  `DEPRECATIONS.md`, `PortStatusEntry.rx_errors`, `tx_errors`, `rx_discards` and
  `tx_discards` (`field`, `next release`). Proposal:
  `docs/proposals/2026-12-02-harmonisation.md`, P2.

- **2026-12-04 — OSPF neighbour-state read** (deferred 2026-12-04): trigger fired — the
  approved managed-router request, intent I8, and its proposal. Landed as
  `Ospf.get_ospf_neighbors() -> list[OspfNeighborStatus]` (`router_id`, `address`, `interface`,
  `state`, `uptime_seconds`, `uptime_start`), the state an `OspfNeighborState` seeded whole
  from the RFC 2328 neighbour states plus `UNKNOWN`, the up time beside an `UptimeStart` that
  says what started its clock (maintainer decision 2026-12-05, the proposal's Design delta
  (2026-12-05)); a family with no neighbour read refuses the member. No OSPF reset (proposal
  "Out of scope"). Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P3.

- **2026-12-04 — `BgpPeerStatus` has no flap or uptime observation** (deferred 2026-10-06):
  trigger fired — the approved managed-router request, intent I8, and its proposal. Landed as
  the defaulted fields `BgpPeerStatus.uptime_seconds: int | None = None`, the up time the
  family prints for the session, `None` while it is not established and where the family
  prints no such time, and `uptime_start: UptimeStart | None = None`, what started that clock
  (`ESTABLISHED`, `EARLIER` or `UNSTATED`; maintainer decision 2026-12-05, the proposal's
  Design delta (2026-12-05)); no transition counter. A reset is confirmed by an uptime that
  has restarted, which holds for `ESTABLISHED` and `EARLIER`; for `UNSTATED` it rests on the
  family restarting the clock on a loss, which its documentation does not state. A transition or flap counter is left out: the families that print one count
  different things, so one field would hold several meanings (proposal "Out of scope").
  Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P4.

- **2026-12-04 — on-box ping: packet size, source interface and don't-fragment** (deferred
  2026-12-04): trigger fired — the approved managed-router request, intents I10 and I11, and
  its proposal. Landed as four defaulted keyword-only inputs on
  `NetworkProbe.icmp_can_reach`: `size` (the IP packet length, header included), `source` (a
  source address the device holds, address form only; a test wanting an interface passes
  its address from `RoutedInterfaces.get_interface`), `vrf` (the routing instance, in the
  vocabulary of `RouteEntry.vrf`) and `dont_fragment`; a family refuses per value what it
  cannot set. Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P5.

- **2026-12-04 — secondary addresses on `RoutedInterface`** (deferred 2026-12-04): trigger
  fired — the approved managed-router request, intent I20, and its proposal. Landed as the
  defaulted field `RoutedInterface.secondary_addresses: tuple[str, ...] = ()` after `mtu`,
  each `"address/prefix-length"`; `ip_address` and `subnet` stay the primary, a write
  replaces the set and the read reports it in no particular order, and a family or interface
  kind that cannot hold one refuses a non-empty tuple per value. IPv6 addresses stay with the
  2026-12-02 IPv6 entry. Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P6.

- **2026-12-04 — outbound source NAT (overload / PAT) on `NatRules`** (deferred 2026-12-04):
  trigger fired — the approved managed-router request, intent I21, and its proposal. Landed as
  `NatRules.set_outbound_rules` / `get_outbound_rules` over `OutboundNatRule` (`uplink`, the
  key; `source_cidrs`; `translated_address`, `None` the uplink's own), ports always rewritten,
  for a device whose outbound source translation is a table of rules, and as
  `NatRules.get_uplink_translation` / `set_uplink_translation` over `UplinkTranslation`
  (`uplink`, the key; `state`, an `UplinkTranslationState` of `OWN_ADDRESS`, `UNTRANSLATED`
  `OTHER` or `UNKNOWN`, `None` where the device does not publish it) for a device whose outbound source translation is a setting
  of each uplink; a device of the other kind refuses a pair whole (maintainer decision
  2026-12-05, the proposal's Design delta (2026-12-05)). The one home is `NatRules`: on a
  device whose `NatRules` writes outbound translation, by either pair, `FirewallZones.set_zone_defaults` refuses
  `masquerade=True` per value (widened 2026-12-06, PR #115 review; managed-router design §6). Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`,
  P1.

- **2026-12-04 — NAT translation read** (deferred 2026-12-04, from the per-class shaping
  counters, NAT translation read, tunnel reset entry): trigger fired — the approved
  managed-router request, intent I21, and its proposal. Landed as the typed read
  `NatRules.get_translations() -> list[NatTranslation]`, dynamic and static translations,
  `inside_address` always the inside host; no clear of the table or of any counter (proposal
  "Out of scope"). Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P2.

- **2026-12-04 — first-hop redundancy operational state** (deferred 2026-09-28): trigger
  fired — the approved managed-router request, intent I9, and its proposal. Landed as
  `GatewayRedundancy.get_group_status(group_id) -> RedundancyGroupStatus` (`state`, a
  `RedundancyState`; `active_address`, the interface address of the member active now, `None`
  where the family does not print it), keyed as `get_group`; a separate read record, not a
  field on `RedundancyGroup`. No forced-failover member: a test forces one with `set_group` or
  the group's interface set administratively down. Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P8.

- **2026-12-04 — per-class shaping counters** (deferred 2026-12-04, from the per-class shaping
  counters, NAT translation read, tunnel reset entry): trigger fired — the approved
  managed-router request, intent I12, and its proposal. Landed as the typed read
  `TrafficShaping.get_class_counters(uplink) -> list[ClassCounters]`, one record per class and
  direction the family counts (`matched_packets`, `matched_bytes`, `dropped_packets`,
  `dropped_bytes`, each `None` where unpublished; and, by the maintainer's decision of
  2026-12-05, `queue`, the shared queue a record's queue-level counters belong to, with
  `limiter_dropped_*` and `queue_dropped_*` saying where a drop happened, and
  `queue_matched_*` the traffic the queue received, `matched_*` staying the class's own); no clear (proposal "Out of scope"), a test
  reads twice and subtracts; a family with no per-class counter refuses the member. Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P9.

- **2026-12-04 — tunnel reset** (deferred 2026-12-04, from the per-class shaping counters, NAT
  translation read, tunnel reset entry): trigger fired — the approved managed-router request,
  intent I26, and its proposal. Landed as the white-box lever
  `SiteToSiteVpnWhiteBox.reset_tunnel(peer)`, not the design's
  `clear_security_associations(peer)`: the tunnel re-establishes on its own, `KeyError` for an
  unknown peer, a family that can only reset every peer at once refuses the member, and the
  reset tears down the key-exchange association with the peer and everything negotiated under
  it, a family that can only clear a peer's data associations refusing it (maintainer decision
  2026-12-05). The confirming read is
  `VpnPeerStatus.uptime_seconds`, the up time the family prints for the key-exchange
  association with the peer, whether or not the family offers `reset_tunnel`, beside
  `uptime_start` (`ESTABLISHED` or `UNSTATED`; maintainer decision 2026-12-05, the proposal's
  Design delta (2026-12-05)); both `None` where the family prints no time for that
  association. Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P10.

- **2026-12-04 — `ReachabilityProbe` (configured probe + result series)** (deferred
  2026-09-28): trigger fired — the approved managed-router request, intent I25, and its
  proposal. Landed as the capability `ReachabilityProbe` (`set_probe` / `get_probe` /
  `list_probes` / `remove_probe` / `get_probe_state`) over `ProbeConfig` (keyed as `ProbeKey`;
  `target`, ICMP echo only; `source`, an address the device holds; `interval_s`; `timeout_ms`;
  `vrf`; `enabled`; `schedule`, a `ProbeSchedule`, since 2026-12-26) and `ProbeState` (`verdict`, the plane's own verdict as a `ProbeVerdict`:
  `REACHABLE`, `UNREACHABLE`, or `NO_RESULT` while the device reports no result where the family's read
  shows that, `None` where the family
  publishes no verdict of its own (maintainer decision 2026-12-05), never `UNREACHABLE` for a
  probe that may not have run (`NOT_REACHED` where the family's word cannot tell); `rtt_ms`; `loss_percent`; `figures_span`, the `ProbeSpan` the
  figures cover, set exactly when a figure is set (maintainer decision 2026-12-05)). The design note is reversed: the state does not reuse
  `PathMetrics`, whose `jitter_ms` and `link_name` are required, and an echo probe has neither.
  `remove_probe` refuses while a static route follows the probe (`StaticRoute.probe`); no time
  of the last change and no general track object by which a feature other than a static route
  follows a probe (proposal "Out of scope"). Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P12.

- **2026-12-04 — `FlowExport` (exporter configuration)** (deferred 2026-09-28): trigger fired —
  the approved managed-router request, intent I24, and its proposal. Landed as the capability
  `FlowExport` (`set_flow_export` / `get_flow_export`) over `FlowExportConfig`
  (`collector_address`; `collector_port`, required; `protocol`; `interfaces`, whose received
  traffic is exported; `source`, an address the device holds, or `source_interface`
  (2027-01-01); `sampling_rate`, one packet in
  N). One collector; `None` removes the export. The design note is reversed: the export
  protocol is a field (`FlowExportProtocol`: NetFlow v5, NetFlow v9, IPFIX), as the test
  decodes what it captures. sFlow is not a member, and there is no flow-cache read (proposal
  "Out of scope"). Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P13.

- **2026-12-04 — interface speed / duplex / auto-negotiation writes** (deferred 2026-09-28):
  trigger fired — the approved managed-router request, intent I3, and its proposal. Landed as
  the capability `PortLink` (`set_port_link` / `get_port_link`) over `PortLinkConfig`
  (`auto_negotiate`; `speeds_mbps`, the set advertised, or the one forced speed; empty = not restricted, or none set with negotiation
  off (2027-01-01); `duplex`, full or half, `None` = not restricted or none set), keyed by
  the port name `PortStatus` lists. The read is the configured setting; the negotiated result
  stays on `PortStatus`. Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P14.

- **2026-12-04 — control-plane protection: the counters read** (deferred 2026-09-28): trigger
  fired — the approved managed-router request, intent I15, and its proposal. Landed as the
  capability `ControlPlaneProtection` (`get_control_plane_counters`, read only) over
  `ControlPlaneClassCounters` (`class_name`, the device's own word; `passed_packets` and
  `dropped_packets`, `None` = not published); a device with no control-plane policy returns
  `[]`. The write of a control-plane limit stays open in the entry below. Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P15.

- **2026-12-04 — management-plane posture: the service states** (deferred 2026-09-28): trigger
  fired — the approved managed-router request, intent I14, and its proposal. Landed as the
  capability `ManagementServices` (`list_services`, read only) over `ManagementServiceState`
  (`service`; `enabled`, `True` when the device accepts the service on at least one interface
  or line, an access filter aside, `None` where the family publishes no state); a service the
  family lacks is omitted. `ManagementService` gains `FTP` and `TFTP`. The scan from the test
  host stays the complementary check of what a host can reach. Stored secrets and defaults stay
  open in the entry below; the write of a service's state is its own entry (2026-12-04).
  Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P16.

- **2026-12-04 — SNMP-agent configuration: the communities** (deferred 2026-09-28): trigger
  fired — the approved managed-router request, intent I17, and its proposal. Landed as the
  capability `SnmpAgent` (`set_communities`, which replaces the list, / `get_communities`) over
  `SnmpCommunity` (`name`, the community string, required on a write and `None` on every read;
  `access`, `SnmpAccess`; `allowed_sources`, CIDRs, `()` = the device holds
  no list; the view and what the sources cover were added 2027-01-01). The design note is
  reversed: the source restriction lives on the community, not on the `management` binding of
  `AccessLists`; a family with both filters keeps both, and neither member writes the other's
  object. Version 3 users and the interface operational-state read stay open in the entry
  below. Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P17.

- **2026-12-04 — `PppSession` (tier capability), with 2026-09-29 `PppRouterDevice` (PPP/PPPoE
  tier)** (deferred 2026-09-28 and 2026-09-29): trigger fired — the approved managed-router
  request, intent I2, and its proposal. The design note is reversed: there is no `PppSession`.
  The read and the reset of a session were split off the CPE gateway's `WanConnection` into
  the capability `WanSession` (`get_wan_state` / `reset_session`, over `WanConnectionState`;
  `SPLITS.md` 2026-12-04), which `WanConnection` extends. On a router, *name* is the
  PPP-negotiated interface `RoutedInterfaces` lists; a family with no documented session reset
  refuses `reset_session`. The tier landed as `PppRouterDevice` (`wan_session: WanSession`),
  not registered. No session configuration on a router (proposal "Out of scope"). Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P20. `reset_session` is the family's
  documented session reset only (maintainer decision 2026-12-05): a family whose only way to
  make the session redial is an administrative down and up refuses it; on a router that lever
  is `RoutedInterface.enabled`, written by `RoutedInterfaces.set_interface` (the proposal's
  Design delta (2026-12-05), P20).

- **2026-12-04 — `CellularRouterDevice` (cellular tier) and `CellularWan` (tier capability):
  the read** (deferred 2026-09-28): trigger fired — the approved managed-router request,
  intents I22 and I23, and its proposal. Landed as the capability `CellularWan`
  (`get_cellular_state`, read only, keyed by the cellular data interface `RoutedInterfaces`
  lists) over `CellularState` (registration, operator name and PLMN digits, technology,
  `nr_standalone`, signal figures, access-point name, address, session; every field `None`
  where the family or the technology in use reports none) and `CellularTechnology` (one member
  per generation: `GSM`, `UMTS`, `LTE`, `NR`), and as the tier `CellularRouterDevice`
  (`cellular_wan: CellularWan`), not registered. The writes stay open in the entries below.
  Proposal: `docs/proposals/2026-12-04-managed-router-scope.md`, P18.

- **2026-12-04 — `DslRouterDevice` (xDSL tier) and 2026-09-28 `DslWan` (tier capability):
  the read** (deferred 2026-09-29 and 2026-09-28): trigger fired — its proposal; the tier
  stands on the evidence bar (a majority of the reviewed families), not on the request.
  Landed as the capability `DslWan` (`get_dsl_state`, read only, keyed by the family's own
  name for the line) over `DslLineState` (`state`, a `DslLineStatus`; `mode`, the trained
  standard in the family's own word; rates and noise margins, the rates `None` unless the line
  is up), and as the tier `DslRouterDevice` (`dsl_wan: DslWan`), not registered. The writes
  stay open in the entries below. Review condition C6 is met: the router reference drivers
  implement `get_dsl_state` on five of the eight families, so the tier ships. Proposal:
  `docs/proposals/2026-12-04-managed-router-scope.md`, P19.

- **2026-12-13 — `StaticRoute`: several next hops, and an interface as next hop** (deferred
  2026-12-09): trigger fired — the maintainer's proposal of 2026-12-11 for a complete shape
  before 0.14.0. Landed as one record per next hop: `StaticRoute` is keyword-only, `next_hop`
  is renamed `gateway`, `interface` and `distance` are added, an entry is identified by `(vrf,
  destination_cidr, gateway, interface)` and the name is a label; `remove_static_route` takes
  that key, its name form deprecated (a stated departure from the deprecation period for the
  record, the maintainer's decision of 2026-12-11). Several next hops are statable on 8 of 8
  router families and the interface next hop on 6 of 8; the entry stays open, narrowed to the
  interface next hop on the other 2 and to the forms the record still cannot state (a next hop
  learned from DHCP, a next hop in another routing instance;
  2026-12-09, below). Proposal:
  `docs/proposals/2026-12-11-reversible-writes.md`, P2.

---

## 2026-09-04 — budgeted BGP awaits (`await_bgp_session` / `await_learned_routes`) [priority: medium]

**Signal:** A consumer's LAN-side route-exchange scenario judges two BGP
convergences to a declared budget — the neighbour session reaching
Established, and the learned set (via one next hop) containing every expected
prefix — and records each as a polled observation with its cadence and
bounds, anchored at the appliance-side act. `testoperations.waiting` publishes
only the reachability sibling (`await_reachability`), whose private
reading-loop core is bool-typed and cannot keep a typed last reading
(`BgpSessionState`, a route list).
**Trigger to act:** the second use case that awaits a BGP session or learned
set (the consumer's planned static-downstream scenario reads the learned set
by reachability, not by BGP, so it is not that consumer).
**Out of scope right now because:** one consumer per await; the recorded bar
for a new waiting sibling is two consumers agreeing on the shape (the
`await_reachability` precedent). The consumer carries both as local helpers
composing the public `wait_until` (never the private core), with the typed
last reading, the `ReachabilityAwait` fields (`elapsed_s`, `polls`,
`poll_interval_s`, `not_converged_at_s`), an `anchor_monotonic` so the budget
runs from the act with no untimed head start, and the anti-echo
budget-expiry unit case.
**Design notes (when picked up):** two intent-named public siblings beside
`await_reachability` — `await_bgp_session(bgp, peer_ip, *, want=ESTABLISHED,
budget_s, interval_s, anchor_monotonic=None)` → a record with the last
`BgpSessionState | None`; `await_learned_routes(bgp, *, expected, next_hop,
budget_s, interval_s, anchor_monotonic=None)` → the last filtered route list
plus the prefixes still missing. The next-hop filter (`routes_via`) is a pure
step-layer projection with no framing and stays downstream. The private core
needs an internal generalization to keep a typed last reading before either
lands.
The same consumer also wraps `await_reachability` locally to run its budget
from the act anchor (`anchor_monotonic`: the head start comes off the budget
and is added back to the reported bounds; a first-poll hit is bounded at the
anchor, not at the head). That wrapper is a third candidate under the same
trigger; its upstream shape is an `anchor_monotonic` keyword on
`await_reachability` itself rather than a new sibling.
**Cross-references:** `bgp.py` (`get_bgp_neighbors` / `get_learned_routes`,
the reads polled), `docs/architecture/testoperations-selection-and-waiting-design.md`
(the dated contract note: a sibling joins on its own consumer evidence), the
2026-08-23 `await_reachability` entry (Implemented, this file).
**Update (2026-12-26):** both reads take the keyword `vrf`
(`docs/proposals/2026-12-25-routing-processes.md`, P3). Such an operation takes *vrf* from its
caller and passes it through; it does not choose the instance.

## 2026-08-12 — ECN observation (capture-analysis sibling) [priority: low]

**Signal:** Proposal review of the flow-marking observation operation
(`testoperations.marking_observation`, accepted 2026-08-12): "ECN or other
markings arrive as siblings on evidence" — an intent-named operation over
the family's shared private bracket, never a field-parameterized public
generalization.
**Trigger to act:** a test that needs ECN (or another marking) read at a
wire vantage.
**Out of scope right now because:** no consumer exists; the family grows
on evidence by convention.
**Design notes (when picked up):** sibling operation in `testoperations`
composing `_capture` (not a capability change — `PcapCapture` stays
lifecycle-plus-raw-read); occurrence-pinned field extraction and
outermost-header-wins merge per the family rules; selector reuse from
`marking_observation` where the selection semantics match.
**Cross-references:**
`docs/architecture/capture-analysis-operations-design.md` (family rules);
`testoperations/path_placement.py`, `testoperations/marking_observation.py`
(existing members). Note: this is an *operations-family* sibling logged
here for tracking continuity, not a missing capability protocol.

---

## 2026-08-17 — `MaliciousHostDevice` (threat-source archetype) [priority: MEDIUM]

**Signal:** The `PacketInjector` capability landed
(`docs/architecture/packet-injection-substrate-design.md`). The placed *threat-source*
role that composes it with existing host capabilities (`nmap_scanner`, `http_client`,
`pcap`, `network_probe`, `ip_interface`, `dhcp_client`, `syslog`, and — as a placed
floater — `attachment` / `pipe`) is a real archetype, requested by the first
security-detection consumer.

**Trigger to act:** a second, distinct consumer needing a placed threat-source role,
aligned on the composed shape.

**Out of scope right now because:** fully derivable plugin-local today — register
`MaliciousHostDevice(Protocol)` downstream via `register_device_type` (the import-time
purity gate runs downstream too), the `StreamingServerDevice` playbook — so it fails
the "can't be done without a commons change" test.

**Design notes (when picked up):** Option A (lean, purpose-built) composing only what a
threat source actually implements; on lift, decide explicitly whether it fires the
commons `PlacementPipe` / `NetworkAttachment` deferral triggers
(`capability-only-archetypes.md`); land in `devices/security.py`, registered
`linux_threat_source`.

**Cross-references:** `packet_injector.py`,
`docs/architecture/packet-injection-substrate-design.md`; the `StreamingServerDevice`
deferral (this file); `capability-only-archetypes.md`.

---

## 2026-08-17 — `StrikeLibrary` (named-strike catalogue selection) [priority: LOW]

**Signal:** Surveying commercial security appliances for the `PacketInjector` substrate
list surfaced a second mode beyond raw-packet / pcap emission: curated **strike
catalogues** — named CVE/malware/DDoS strikes selected by vendor id (libraries of tens
of thousands of entries). A test that must drive a *named* strike cannot express it
through `PacketInjector` ("put caller-supplied bytes on the wire").

**Trigger to act:** the first test that must drive a named vendor strike (not just
caller-supplied bytes).

**Out of scope right now because:** a named-strike catalogue is a different contract
shape that would leak vendor strike taxonomy (strike ids) into the neutral surface —
the anti-pattern `ThreatPrevention` / the appliance design forbid. Caller-supplied
emission covers the substrate-universal case.

**Design notes (when picked up):** model as a separate capability (a catalogue query +
a neutral strike descriptor); never inline a vendor's strike-id namespace; resolve the
neutrality question (can a strike be named without a vendor id?) before freezing.

**Cross-references:** `docs/architecture/packet-injection-substrate-design.md` (§4 scope
boundary); `packet_injector.py`; `threat_prevention.py`.

---

## 2026-08-21 — `ApplianceUplinkMembers` (per-HA-member uplink observation) [priority: medium]

**Signal:** Proposal review (2026-08-21, accept-with-conditions): a consumer
testbed's HA-pair verification found that `ApplianceUplinks.get_uplink`
returns one row for the logical appliance, so any uplink-health judgment
silently reads one warm-spare member — a member that keeps a wrong-era DHCP
lease across an L2 re-map under its wan port (no link event fires) black-holes
while the row stays green. Three live occurrences in two days on the
consumer's testbed; the per-member datum is not derivable from the existing
typed surface (`UplinkPorts` is declared topology, not live state; reading the
member's switch port observes the port, not the appliance's own lease state).

**Trigger to act:** a second folded-family consumer — a real FortiGate (FGCP)
or VeloCloud (Enhanced HA) driver — confirms or corrects the
`Mapping[member_id, UplinkStatus]` shape. The plugin-local
`HaApplianceDevice`-style archetype tier (if any consumer grows one) lifts to
commons on the same trigger, per the StreamingServerDevice precedent.

**Out of scope right now because:** the shape is proven on one folded family
(Meraki warm spare — full per-serial uplink rows). Of the reviewed families,
three fold the HA pair behind one logical device (Meraki full; FortiGate ◐ —
member-health surfaces, not per-uplink rows; VeloCloud topology-dependent —
per-member WAN-link rows on Enhanced HA, coarser on Standard) and two model
members as separate devices (Catalyst SD-WAN, Prisma SD-WAN), where the
capability is correctly absent rather than a gap. One-family-proven shapes
stay consumer-local per the grow-on-evidence rule; the first consumer runs it
as a declared local `runtime_checkable` protocol meanwhile, shaped for
re-homing.

**Design notes (when picked up):**
- Optional, composable capability beside `ApplianceUplinks` — never a
  mandatory `SdwanApplianceDevice` attribute (the isinstance gate would fail
  single-member products). Read-only.
- One method seeded: `get_member_uplink_rows(name) -> Mapping[str,
  UplinkStatus]` — member id -> the named uplink's row. Member ids are opaque
  strings (vendor serial, unit id), distinct and stable within a session, no
  cross-vendor meaning. Members without the named uplink are absent; empty
  mapping = no member reports it. An all-uplinks member view is deferred
  (grow on evidence).
- Reuses `UplinkStatus` unchanged — no new model vocabulary.
- Member-id coherence: the id space must let a consumer join per-member
  status rows to `UplinkPortRef.member` (ports vs status share the member
  concept; `SPLITS.md` 2026-06-15 shared-backing-object precedent). Record
  the coherence decision in a SPLITS/design note with the PR.
- Conformance: a two-member fake plus a single-member/absent case proving
  "capability absent -> fall back to the aggregate row".
- Dated design-doc note with the corrected per-family table
  (LEVELS.md-style "expected to satisfy / NOT satisfy") lands with the PR.

**Cross-references:** `appliance_uplinks.py` (the aggregate read this
refines), `uplink_ports.py` (`UplinkPorts` / `UplinkPortRef.member` — the
member identity to stay coherent with), `config_ownership.py` and
`models/switch_routing.py::RedundancyRole` (write-ownership and role
concerns deliberately NOT folded in here), `models/sdwan_appliance.py`
(`UplinkStatus`), `SPLITS.md` (2026-08-10 "two members, one model"
precedent; 2026-06-15 shared-backing-object precedent),
`StreamingServerDevice` entry (this file — the deferred-archetype
precedent).

---

## 2026-08-23 — `OverlayAdvertisements` (org-scope overlay-advertisement read) [priority: medium]

**Signal:** Proposal review (2026-08-23, accept-with-conditions): a consumer
suite's VPN-firewall selectivity test needs a deny-rule decoy target
**provably absent from the management domain's advertised overlay space**.
The VPN-scoped firewall rule set is organization-wide on the driving family,
so the safety claim is org-wide while the testbed declares only a sliver of a
shared org; a read-only census of that org found a reserved benchmark range
(`198.18.0.0/15`) carrying live occupants — including a foreign network's
export — so "reserved, therefore safe" is empirically false and the collision
check must be live and fail-closed on every run. No existing surface carries
the fact: `SiteToSiteVpn.get_vpn_config` is the own network's *declared*
config, `get_vpn_peers` is name/state/uplink only, and the device-vantage RIB
read is hub-domain-scoped — it cannot prove org-wide absence.

**Trigger to act:** a second testbed/consumer needs org-scope advertisement
reads, or the next `SiteToSiteVpn` minor-evolution release window. The first
consumer runs it as a declared plugin-local `runtime_checkable` protocol
meanwhile, shaped for re-homing (review-agreed shape below).

**Out of scope right now because:** single consumer today, and promotion
mid-use-case costs a shared-repo release plus a consumer pin bump.
One-consumer shapes stay plugin-local per the grow-on-evidence rule
(StreamingServerDevice / ApplianceUplinkMembers precedents, this file).

**Design notes (when picked up):**
- **Sibling optional protocol** beside `SiteToSiteVpn` — never folded into
  the per-network-scoped protocol (scope mixture), never a mandatory
  `SdwanApplianceDevice` attribute (the ◐ family below would fail the
  isinstance gate; mirror the ApplianceUplinkMembers optional-composition
  pattern). Read-only.
- Review-agreed shape: `get_org_advertised_subnets() ->
  list[AdvertisedSubnet]`; `AdvertisedSubnet(site_name, subnet)`.
  `site_name` is **diagnostic provenance** as the management plane names it —
  the testbed-level-name mapping rule is structurally inapplicable to foreign
  entities; record that decision in the promotion design doc.
- Contract semantics: bounded management-plane reads, never polled (on
  several families the faithful implementation is multi-call or a different
  vantage); operational failures raise; **empty list is a positive org-wide
  assertion**, never "unknown"; a partially-paginated read never returns.
- The promotion PR carries a dated design-doc decision on the org-scope
  contract tier — this would be the contract's first intrinsically org-scoped
  capability read, arguing past the recorded `l3_firewall.py` scope-note
  position ("wider-than-device scope is a driver/testbed concern, not a
  contract one") with the review's evidence. Generic evidence phrasing and
  public vendor citations only.
- Five-family check (run 2026-08-23 against published docs; re-verify the ◐
  cell at promotion): Meraki MX ✓ (org appliance VPN statuses →
  per-network exported subnets; published OpenAPI spec); Catalyst SD-WAN ✓
  (Manager OMP advertised-routes per device via the controller; fleet =
  iterate or controller vantage); Arista/VeloCloud ✓ (Orchestrator
  enterprise route table / Overlay Flow Control — single org-scope call);
  Prisma SD-WAN ✓ (site prefixes advertised into the fabric,
  controller-readable per site); FortiGate ◐ (reconstructable from the ADVPN
  hub/BGP-RR vantage; no dedicated fleet-advertisement REST read published —
  unsupported-capability convention). 4/5 + ◐, the same admission profile as
  the `bgp` operational reads.

**Cross-references:** `site_to_site_vpn.py` (the per-network-scoped protocol
it composes beside), `l3_firewall.py` (`set_vpn_rules` scope note — the
recorded position the promotion doc must argue past),
`models/sdwan_appliance.py` (`VpnSubnet` — declared-intent, a distinct
meaning from the observed org row), `ApplianceUplinkMembers` entry (this
file — optional-composition + plugin-local precedent), decoy-target
derivation (the consuming helper — implemented in 0.11.2, see the
Implemented section).

---

## 2026-09-28 — `ManagedRouterDevice` design record and matrix [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M9.
**Trigger to act:** a change to the managed-router core or a tier.
**Out of scope right now because:** the design record, cross-family matrix and landing manifest live in the design document; this entry points there.
**Design notes (when picked up):**
- Tier and deferral entries below each cite their manifest row.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M9.

---

## 2026-09-28 — `WanEdgeRouterDevice` (WAN-edge tier) [priority: medium]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M10.
**Trigger to act:** a WAN-edge router test from a second consumer or trigger family.
**Out of scope right now because:** a tier waits for a second consumer or trigger family.
**Design notes (when picked up):**
- Composes `Router`, `WanUplinks`, `UplinkPorts`, `L3Firewall`, `SdwanPolicyManager` (design §4, §6 WAN-edge surface).
- `WanLinkAdmin` deliberately not composed: the lever is `RoutedInterface.enabled`.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M10.

---

## 2026-09-28 — `SwitchedRouterDevice` (integrated-switch tier) [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M11.
**Trigger to act:** a router test that drives the integrated switch.
**Out of scope right now because:** a tier waits for its first consumer.
**Design notes (when picked up):**
- Reuses `SwitchPorts`, `SwitchVlans`, `SpanningTree`, `PortPoe` (design §4).
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M11.

---

## 2026-09-28 — `CellularRouterDevice` (cellular tier): the writes [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M12.
**Trigger to act:** a test that must change a cellular setting itself.
**Out of scope right now because:** the tier landed with its read (2026-12-04, Implemented); cellular writes are left out of that proposal, and disabling the interface is `RoutedInterfaces.set_interface` (`docs/proposals/2026-12-04-managed-router-scope.md`, P18 and "Out of scope").
**Design notes (when picked up):**
- The writes go on `CellularWan` (entry below; design §4); the tier composes it as it stands.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M12.

---

## 2026-09-29 — `DslRouterDevice` (xDSL tier): the writes [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M50.
**Trigger to act:** a test that must change an xDSL setting itself.
**Out of scope right now because:** the tier landed with its read (2026-12-04, Implemented); xDSL writes are left out of that proposal (`docs/proposals/2026-12-04-managed-router-scope.md`, P19 and "Out of scope").
**Design notes (when picked up):**
- The writes go on `DslWan` (entry below; design §4); the tier composes it as it stands.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M50.

---

## 2026-09-29 — `ManagedRouterCoreDevice` (lean base, candidate) [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M52.
**Trigger to act:** tests selected per device class, or the carrier / aggregation class's per-method refusals growing past the branch services.
**Out of scope right now because:** a handful of per-method refusals on one class is the mechanism working as designed; the extraction stays additive.
**Design notes (when picked up):**
- The core minus on-box NAT, zone firewall, DHCP server and client and site-to-site VPN; `ManagedRouterDevice` becomes its strict superset and keeps its members and registration (design §4 *A lean base, deferred*).
- First research per family where each class's feature line falls (design §11 question 9).
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M52.

---

## 2026-09-28 — `VoiceGatewayRouterDevice` (voice-gateway tier) [priority: medium]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M13.
**Trigger to act:** the first voice-gateway test.
**Out of scope right now because:** a tier waits for its first consumer.
**Design notes (when picked up):**
- Composes `RouterVoice` (entry below; design §6 Voice gateway).
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M13.

---

## 2026-09-28 — `SecuredRouterDevice` (security-bundle tier) [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M14.
**Trigger to act:** the first router security test.
**Out of scope right now because:** a tier waits for its first consumer; licence- and platform-scoped where present.
**Design notes (when picked up):**
- Reuses `L7Firewall`, `ContentFiltering`, `ThreatPrevention` as-is (design §6 Security bundles).
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M14.

---

## 2026-09-28 — EIGRP-class proprietary IGP (plugin-local only) [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M17.
**Trigger to act:** a single-vendor test that must drive it through a typed surface.
**Out of scope right now because:** one family of eight; never a neutral contract.
**Design notes (when picked up):**
- A plugin-local capability in the consumer, never a commons method.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M17.

**Update (2026-12-02, the harmonisation proposal, P5):** the entry stands. The proposal
grows `RouteOrigin` only by a routing protocol or route kind that families of at least two
vendors in at least two archetype sets print; EIGRP is printed by one vendor's families,
so it gets no member (`docs/proposals/2026-12-02-harmonisation.md`, P5 and "Not
proposed").

**Update (2026-12-07, the unambiguous-members proposal, P9):** the entry stands for the
protocol. `RouteOrigin` now admits a member for every origin a reviewed family prints, and
`RouteOrigin.EIGRP` names the routes the protocol installs; the protocol itself stays outside
the neutral contract (`docs/proposals/2026-12-05-unambiguous-members.md`, P9).

---

## 2026-09-28 — `CarrierEthernet` (EVC) for carrier Metro-Ethernet switches [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M18.
**Trigger to act:** assessed separately on test evidence.
**Out of scope right now because:** exceeds the enterprise switch shape; not part of the router class.
**Design notes (when picked up):**
- EVC, QinQ, service instances, MPLS L2VPN.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M18.

---

## 2026-09-28 — interface operational-state read and SNMP version 3 users [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M19.
**Trigger to act:** for SNMP version 3 users, a version 3 form of `SnmpClient`, with which they land as one piece. For the interface operational-state read: a test that needs it.
**Out of scope right now because:** the communities landed as `SnmpAgent` (2026-12-04, Implemented); `SnmpClient` speaks version 2c only, so a test could not use a version 3 user it configured (`docs/proposals/2026-12-04-managed-router-scope.md`, P17 and "Out of scope").
**Design notes (when picked up):**
- Operational state beyond `Router.get_wan_interface_status`; SNMP version 3 users beside the communities of `SnmpAgent`, verified by using them.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M19.

---

## 2026-09-28 — control-plane protection: the limit write [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M40.
**Trigger to act:** a test that must set a control-plane limit itself rather than find it provisioned on the test bed.
**Out of scope right now because:** the counters read landed as `ControlPlaneProtection` (2026-12-04, Implemented); the families protect the control plane by different mechanisms with no shared shape, and the limit is provisioned on the test bed (`docs/proposals/2026-12-04-managed-router-scope.md`, P15 and "Out of scope").
**Design notes (when picked up):** see the design document, row M40.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M40.

---

## 2026-09-28 — management-plane posture: stored secrets and defaults [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M41.
**Trigger to act:** a test that asserts on password, banner, timeout or stored-secret posture.
**Out of scope right now because:** the service states landed as `ManagementServices` (2026-12-04, Implemented); password, banner, timeout and stored-secret posture are left out of that proposal (`docs/proposals/2026-12-04-managed-router-scope.md`, P16 and "Out of scope"). The write of a service's state is its own entry (2026-12-04).
**Design notes (when picked up):** see the design document, row M41.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M41.

---

## 2026-09-28 — `CellularWan` (tier capability): the writes [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M43.
**Trigger to act:** a test that must change a cellular setting itself (with M12).
**Out of scope right now because:** the read landed as `CellularWan.get_cellular_state` (2026-12-04, Implemented); cellular writes are left out of that proposal (`docs/proposals/2026-12-04-managed-router-scope.md`, P18 and "Out of scope").
**Design notes (when picked up):**
- Cellular interface configuration.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M43.

---

## 2026-09-28 — `DslWan` (tier capability): the writes [priority: low]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M44.
**Trigger to act:** a test that must change an xDSL setting itself (with M50).
**Out of scope right now because:** the read landed as `DslWan.get_dsl_state` (2026-12-04, Implemented); xDSL writes are left out of that proposal (`docs/proposals/2026-12-04-managed-router-scope.md`, P19 and "Out of scope").
**Design notes (when picked up):**
- xDSL line configuration.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M44.

---

## 2026-09-28 — `RouterVoice` (tier capability) [priority: medium]

**Signal:** managed-router design, `docs/architecture/managed-router-protocol-design.md` M46.
**Trigger to act:** the first voice-gateway test (with M13).
**Out of scope right now because:** lands with its tier.
**Design notes (when picked up):**
- Voice-port inventory and admin state, trunk registration, active calls; call-routing configuration deferred separately.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` M46.

---

## 2026-10-06 — factory-reset scopes beyond the configuration erase [priority: low]

**Signal:** `DeviceLifecycle.factory_reset` erases the configuration and keeps the software
images; every reviewed managed-router family offers that reset. Five other scopes were seen,
each in one family only: erasing the configuration and the stored images (Cisco IOS XE,
`factory-reset all`); the same with the storage overwritten (Cisco IOS XE, `factory-reset all
secure`); keeping the interface addressing (FortiOS, `execute factoryreset2`); keeping the
local user accounts (RouterOS, `/system reset-configuration keep-users=yes`); and booting with
no default configuration (RouterOS, `no-defaults=yes`).
**Trigger to act:** a second family offering one of them, or a test that needs one.
**Out of scope right now because:** a scope one family alone offers verifies nothing across
families, and an enum of one member adds nothing to the configuration erase.
**Design notes (when picked up):** a keyword-only `scope` parameter on `factory_reset` (a
rung-5 `extend`), typed with a closed enum of the scopes two or more families offer; `None`
keeps today's configuration erase.
**Cross-references:** `docs/architecture/managed-router-protocol-design.md` §6 (`DeviceLifecycle`,
extended), M26, §9 Precise types (Factory-reset scopes).

---

## Workflow

When picking up a deferred capability:

1. Confirm the **trigger to act** has fired (consumer signal exists, not just
   speculative want).
2. Move the entry from this file's main section to a new "Implemented" section
   at the bottom (or delete it; git history preserves the design notes).
3. Implement: protocol module, dataclass models if needed, WhiteBox extension
   if appropriate, tests asserting the protocol shape.
4. Cross-reference any new device archetypes that should aggregate the new
   capability (e.g. `CpeDevice` should grow `l2_bridge: L2Bridge` once seeded).

---

## 2026-10-20 — `CpeGatewayDevice`: staged firmware pair, voice tier, dropped members, DS-Lite [priority: low]

**Signal:** The CPE gateway archetype track (`docs/architecture/cpe-gateway-protocol-design.md`, §6, §12). Four things the design
decided against building now, each with the trigger that reopens it.

**Trigger to act:**
- *The staged firmware pair* (`stage_image` / `activate_image`, the finer grain of
  `DeviceLifecycle.upgrade_firmware`; manifest row M21, `tier-staged`): the first dual-image
  product whose tests need the staged-image state read. Three of the five reviewed families
  upgrade in one action and none publishes a staged-image read, so the unsplit member is on the
  core and the pair is staged here. **Trigger fired (2026-12-01):** the staged pair, with
  `list_images` and `rollback_image`, landed with the managed-router design
  (`docs/architecture/managed-router-protocol-design.md` §12 M26; `SPLITS.md` 2026-12-01) on
  the dual-image router families; a gateway family that publishes staged images implements the
  staged members, and one that publishes none raises `NotSupportedError` from them (five since
  2027-01-01, with `commit_image`).
- *The voice tier* (`CpeGatewayVoiceTier` adding `voice: VoiceGateway`, with its SIP account,
  registration and analogue-line records; manifest rows M3 and M32, `tier-staged`; design
  `docs/architecture/cpe-gateway-protocol-design.md` §4, §6 "Mesh and voice"): a third
  reviewed family supporting the SIP account and its registration state (R54) beside the two
  that do, so that a majority of the five supports it, or a consumer whose tests need the
  gateway's own voice lines. The reference drivers found two of the five
  reviewed families publishing it, below the majority the design requires for a tier, so the
  shape is recorded in the design and nothing lands until then.
- *The dropped members* `wifi_rf` and `network_probe` (M37): a sourced matrix row for the
  operation on a majority of the reviewed families. Neither has a row in the design's §2; a
  consumer that needs one on a gateway composes it plugin-local until then.
- *DS-Lite* (an IPv4-over-IPv6 transition, M37): a matrix row. Two families publish it as a
  status; it would land as a `WanIpv6` part, not a second connection object. *Superseded
  2026-12-26*: the entry of that date on the four WAN states that read `UNKNOWN` carries it.

**Out of scope right now because:** each sits below the design's evidence bar (a majority of
the reviewed families) or has no matrix row; the design record is the archetype's design
document itself.

**Design notes (when picked up):** the staged pair keeps `upgrade_firmware` as the one-step
member and adds the two levers plus a staged-image read on `DeviceLifecycle`; the voice tier
lands as the design's §6 states it (five members over the TR-104 account and line objects,
the password `None` on every read). The DS-Lite form is
superseded by the entry of 2026-12-26 on the four WAN states that read `UNKNOWN`.

**Cross-references:** `docs/architecture/cpe-gateway-protocol-design.md` (§4 "Dropped members", §6 "The WAN connection" and "The generic
introductions", §6 "Mesh and voice", §12 M3, M21, M32 and M37); `devices/cpe_gateway.py`; `device_lifecycle.py`;
`models/cpe_gateway.py`.

## 2026-10-23 — `ApplianceVlans.get_dhcp_leases`: a lease table one of five reviewed families publishes [priority: low]

**Signal:** the SD-WAN appliance verification found the member's lease table published by
one of the five reviewed families. Two map it best-effort onto what the plane does publish
(a client table on one, the ARP table on the other, each with a stated gap), and two
publish no lease, binding or client-address read at all and raise unsupported.

**Trigger to act:** the harmonisation review (a best-effort member with its gap stated,
or a tier a test pins), or the first test that needs lease expiry rather than client
presence.

**Out of scope right now because:** the verification took the shipped shape as fixed;
the member is reachable on three families today, and no test has needed the expiry
field the two approximations cannot fill.

**Design notes (when picked up):** either state the best-effort reading in the member's
docstring (what a client table and an ARP table do and do not fill, `lease_expiry` as
`None` there), or move the member to a tier pinned by `isinstance`, as the CPE gateway
design does for members below its majority threshold.

**Cross-references:** `appliance_vlans.py` (`ApplianceVlans.get_dhcp_leases`),
`models/sdwan_appliance.py`; `docs/architecture/sdwan-appliance-protocol-design.md`
("Verification record (2026-10-23)", unsupported cells, column 1 and column 2 corrections);
`docs/architecture/cpe-gateway-protocol-design.md` (§6, the tier threshold).

**Update (2026-12-02, the harmonisation proposal):** the review this entry's trigger names
left the member and its placement unchanged (`docs/proposals/2026-12-02-harmonisation.md`,
"Not proposed"). The member's docstring already states the best-effort reading (an
approximation from observed clients, with no expiry or binding state, or
unsupported-capability). The trigger left is the first test that needs lease expiry
rather than client presence.

---

## 2026-10-24 — `RadiusClient.test_server_reachable`: a server-status read where a family publishes periodic probes, not an on-demand test [priority: low]

**Signal:** of the fourteen reviewed switch columns (seven L2, seven L3), five map the
member `RadiusClient.test_server_reachable` onto an on-demand server test; a sixth
publishes the test on its CLI only and raises unsupported on its graded plane; four
publish a periodic server-status probe instead and raise unsupported on the member; the
remaining four publish no test, and on one of them whether the product has one is not
settled by the published material (its classification is unverified).

**Trigger to act:** a test that needs a server's reachability on a family without an
on-demand test.

**Out of scope right now because:** the verification took the shipped shape as fixed; the
on-demand test serves the families that publish one, and no test has needed the probe
result on the others.

**Design notes (when picked up):** a status read beside the lever (the last probe result
and its time), per-method unsupported where no probe is published; whether it is a member
of `RadiusClient` or a sibling read is for the harmonisation review.

**Cross-references:** `radius_client.py` (`RadiusClient.test_server_reachable`),
`models/radius.py`; `docs/architecture/l2-switch-protocol-design.md` ("Verification record
(2026-10-24)", unsupported cells and findings); the 2026-06-15 per-port RADIUS-server
selection entry above.

**Update (2026-12-02, the harmonisation proposal):** the entry stands: the review adds no
status read, as a member of `AaaClient` (which `RadiusClient` now names) or as a sibling
read (`docs/proposals/2026-12-02-harmonisation.md`, "Not proposed"). The proposal's sentence
that the docstring says what raises (a periodic probe status is not an on-demand test) was
dropped by the maintainer's decision of 2026-12-02, because the managed-router design on
`main` admits a periodic status as a stated loss (the proposal's "Design delta
(2026-12-03)", (c)).

---

## 2026-12-02 — IPv6 in the released address-text fields [priority: low]

**Signal:** the harmonisation proposal (`docs/proposals/2026-12-02-harmonisation.md`,
"Driver-facing rules and text"). The released address-text fields carry no
address-family field: `src_cidr` and `dst_cidr` on `FirewallRule`, `NatRule` (and its
translated addresses), `SwitchAclRule`, `L3Rule` and `FlowMatch`; `lan_ip`, `public_ip` and
`allowed_remote_cidrs` on `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule` and
`NatInboundAllow`, where each record has them; `src_cidr` and `internal_host` on
`PortMapping`, whose `src_cidr` default `"0.0.0.0/0"` its docstring calls any source, an
IPv4 range. The records do not state one rule for it: `FirewallRule` says the address
family is not a contract dimension and is inferred from each rule's CIDR fields; the other
records say nothing about it. The reviewed families differ: some write
an IPv6 value into these fields, others refuse it per value (`docs/archetypes/README.md`,
"Per-value refusal").

**Trigger to act:** a consumer test that needs an IPv6 value in one of these fields.

**Out of scope right now because:** no consumer test has needed one, and the review
compared shapes the four archetype sets already carry; choosing the form now would guess
at a contract change.

**Design notes (when picked up):** an `address_family` selector on the record, or typed
address fields in place of the text; which one is decided when a consumer test needs IPv6
on one of these members. A typed field follows the deprecation shapes of
`docs/architecture/precise-types-design.md` (widen, then narrow).

**Update (2026-12-04, the managed-router scope proposal):** the entry stays open. That
proposal leaves the IPv6 form of its items out, and each waits for this entry's trigger
(`docs/proposals/2026-12-04-managed-router-scope.md`, "Out of scope").

**Cross-references:** `models/firewall.py` (`FirewallRule`, `NatRule`, `PortMapping`), `models/switch.py`
(`SwitchAclRule`), `models/sdwan_appliance.py` (`L3Rule`, `FlowMatch`, `PortForwardRule`,
`OneToOneNatRule`, `OneToManyNatRule`, `NatInboundAllow`);
`access_lists.py` (`AccessLists` closes a list in each address family the binding
filters); the 2026-10-05 precise-types entry above.

---

## 2026-12-02 — `NotSupportedError` and the no-acknowledgement error: named by the contracts, defined by no package [priority: low]

**Signal:** the harmonisation proposal ("Not proposed"). Protocol docstrings name
`NotSupportedError`, the unsupported-capability error; `docs/archetypes/README.md`
("Driver-facing rules") and the CPE gateway design document also name the driver's
no-acknowledgement error. `testprotocols` defines neither, so each driver raises its own:
its framework's error, or one it defines.

**Trigger to act:** a consumer that needs to catch either error without depending on a
driver framework.

**Out of scope right now because:** the harmonisation review compared the shapes of
shared concepts; defining the two errors adds public symbols, a contract addition for its
own proposal.

**Design notes (when picked up):** two public exception classes in `testprotocols`, which
drivers raise or subclass; decided in their own proposal.

**Update (2026-12-20, the own-state proposal):** `testoperations.homing` now raises a private
`NotSupportedError` (in a private refusal module of `testoperations`) and recognises a driver's refusal by
the class name along the exception's classes, until the shared class exists.

**Cross-references:** `docs/archetypes/README.md` ("Driver-facing rules", "Acknowledged
calls"); `docs/proposals/2026-12-02-harmonisation.md` ("Not proposed").

---

## 2026-12-03 — `RoutedInterface` default gateway [priority: low]

**Signal:** the harmonisation proposal (`docs/proposals/2026-12-02-harmonisation.md`, "Not
proposed"), from the L3 switch verification record: `RoutedInterface` names no default
gateway, and one reviewed switch column's plane requires one on the first IPv4 interface
(`docs/architecture/l3-switch-protocol-design.md`, "Verification record (2026-10-29)",
findings).

**Trigger to act:** a consumer test that writes the first IPv4 interface on a family whose
plane requires a default gateway there, or a second family that requires one.

**Out of scope right now because:** one switch column requires it, and the record carries
the interface's addressing identity only; a gateway field argued from one family is the
vocabulary growth the review declined.

**Design notes (when picked up):** a defaulted `default_gateway: str | None = None` after
the released fields of `RoutedInterface`, `None` where the interface names none; a family
that requires one refuses `None` on the interface that needs it per value
(`docs/archetypes/README.md`, "Per-value refusal"), and a family with no such setting
refuses a non-`None` value per value. Whether the gateway belongs on the interface or on
the routing configuration is decided with the consumer test.

**Cross-references:** `models/switch_routing.py` (`RoutedInterface`), `routed_interfaces.py`
(`RoutedInterfaces.set_interface`); `static_routes.py` (a default route as the other
form).

---

## 2026-12-03 — `BgpNeighbor` hold time, keepalive and multi-hop [priority: low]

**Signal:** the harmonisation proposal (`docs/proposals/2026-12-02-harmonisation.md`, "Not
proposed"), from the SD-WAN appliance verification record: `BgpNeighbor` carries no hold
time or multi-hop setting, and one reviewed appliance family requires both on a neighbour
(`docs/architecture/sdwan-appliance-protocol-design.md`, "Verification record
(2026-10-23)", findings); the keepalive is the timer paired with the hold time, which the
record does not name. No other set's model carries them; the record's docstring already
says timers and multi-hop grow on evidence.

**Trigger to act:** a consumer test that configures a BGP neighbour's timers or multi-hop,
or a second family that requires them.

**Out of scope right now because:** one appliance family requires them, and no test has
needed to set or read them; a field argued from one family is the vocabulary growth the
review declined.

**Design notes (when picked up):** defaulted fields after the released ones on
`BgpNeighbor`: `hold_time_s: int | None = None`, `keepalive_s: int | None = None` and
`multihop_ttl: int | None = None`, each `None` where the family's default applies; a family
that cannot write a value refuses it per value (`docs/archetypes/README.md`, "Per-value
refusal"). Added on a test, as defaulted fields, so no released driver or reader changes.
`BgpPeerGroup` gets them with `BgpNeighbor`: a group can hold the same settings
(`docs/proposals/2026-12-28-bgp-peer-groups.md`, "Out of scope"). Until then a write keeps
a group's, and a removed group takes them with it.

**Cross-references:** `models/sdwan_appliance.py` (`BgpNeighbor`, `BgpConfig`), `bgp.py`
(`Bgp.set_bgp_config`); `docs/architecture/bgp-protocol-design.md`.

---

## 2026-12-04 — `UspAgent.get_agent_state`: the agent's connection state is not readable [priority: low]

**Signal:** the review before the 0.14.0 release. The CPE gateway request (issue #98, I21) asks to read the USP agent's state once it connects to the controller. `UspAgent.get_agent_state` returns a `UspAgentState` that carries the endpoint identifier only: the design dropped a `connected` field because no reviewed family publishes a connection state (`docs/architecture/cpe-gateway-protocol-design.md` §6).
**Trigger to act:** a reviewed family, or a new one, that publishes the agent's connection state.
**Out of scope right now because:** no reviewed family publishes it; the outcome is observed from the controller side meanwhile.
**Design notes (when picked up):**
- A defaulted `connected: bool | None` on `UspAgentState`, `None` where the family publishes no state, added by a `feat:` change as the design says.
**Cross-references:** `usp_agent.py`, `models/cpe_gateway.py` (`UspAgentState`).

---

## 2026-12-04 — IPv6 LAN prefix read on the CPE gateway [priority: low]

**Signal:** the review before the 0.14.0 release. The CPE gateway request (issue #98, I4) asks to read the delegated prefix, the LAN prefix and the provisioning mode. `WanConnectionState` carries `delegated_prefix` and `provisioning_mode`; no member reads the prefix the LAN was numbered from (`InterfaceDhcp` is IPv4).
**Trigger to act:** a consumer test that asserts on the LAN's IPv6 prefix, or the proposal that adds IPv6 to the LAN-side members.
**Out of scope right now because:** the design's matrix row covers the delegated prefix only, and the LAN-side members carry no IPv6 form.
**Design notes (when picked up):**
- A read of the LAN prefix beside the delegated one, or an IPv6 part on the LAN addressing member; decided with the IPv6 question of the 2026-12-02 entry above.
**Cross-references:** `wan_connection.py`, `models/cpe_gateway.py` (`WanConnectionState`), `interface_dhcp.py`.

---

## 2026-12-04 — cross-family meaning: known divergences left for after 0.14.0 [priority: medium]

**Signal:** the review before the 0.14.0 release compared the reference drivers member by member. On three capabilities the same call does not mean the same thing on every reference family: the docstring does not decide the meaning, or not every reference driver follows it.
- `TrafficShaping`: `set_uplink_bandwidth` is an enforced limit on some families and a declared link capacity on others.
- `RoutingRead.get_routing_table`: some families return every routing instance, each entry tagged, as `RouteEntry` says, and some the default instance only.
- The health reads: `CpuLoad.percent` is averaged over a different window per family (*Update 2026-12-05*: settled by tags, not one window: `read_cpu_load(scope)` takes the scope the caller asks for, and `CpuLoad.percent_scope` / `percent_window_s` say what the figure covers, and the kernel's load average is its own read, the white-box `DeviceHealthWhiteBox.read_load_average` (2026-12-06); maintainer decision 2026-12-05); `MemoryUtilization.used_bytes` includes the page cache on some families and not on others; a `PortStatusEntry` counter of `0` stands for "not published" on some (already announced as `None`, `DEPRECATIONS.md`).
**Trigger to act:** a cross-family test of the member.
**Out of scope right now because:** each needs one meaning chosen, or confirmed, and the reference drivers aligned with it; 0.14.0 states one meaning for four other members and leaves these recorded.
**Design notes (when picked up):**
- One sentence in the member's or record's own docstring, as for the four members of the harmonisation proposal's Design delta (2026-12-04) (f); no new global rule.
- A family that cannot give the chosen meaning refuses per value or states the loss.
**Cross-references:** `traffic_shaping.py`, `routing_read.py`, `models/wan_edge.py` (`RouteEntry.vrf`), `device_health.py`, `models/device_management.py` (`CpuLoad`, `MemoryUtilization`), `models/switch.py` (`PortStatusEntry`); `docs/proposals/2026-12-02-harmonisation.md`, Design delta (2026-12-04) (f).
**Update 2026-12-07** (`docs/proposals/2026-12-05-unambiguous-members.md`):
- `set_uplink_bandwidth` is settled by P1: the limit pair holds enforced limits only, and a declared capacity has a pair of its own (`set_uplink_declared_capacity`, `get_uplink_declared_capacities`; `SPLITS.md` 2026-12-07). The `ShapingRule` limit is settled by `ShapingRule.limit_scope` (`docs/proposals/2026-12-25-filter-and-nat-rules.md`, P9, 2026-12-26).
- The "Shared-object scope" rule (`docs/archetypes/README.md`) is to be reviewed against question 12 across every member it touches, a review the maintainer schedules separately; P5 follows the rule as it stands ("Out of scope").

---

## 2026-12-04 — SD-WAN appliance and switch designs: no written list of test intents [priority: medium]

**Signal:** the review before the 0.14.0 release (PR #113; `docs/proposals/2026-12-02-harmonisation.md`, Design delta (2026-12-04) (f), records its decisions). The CPE gateway and managed-router designs each rest on a request with numbered test intents. The SD-WAN appliance and the L2 and L3 switch designs predate the archetype track: each states its scope in a sentence, and none lists test intents (`docs/architecture/sdwan-appliance-protocol-design.md`, `l2-switch-protocol-design.md`, `l3-switch-protocol-design.md`).
**Trigger to act:** the next change proposal to one of these designs, or a breadth review of one.
**Out of scope right now because:** an open item, not a capability: the breadth of these archetypes cannot be checked against a test scope until one is written.
**Design notes (when picked up):**
- A request in the form the archetype track uses (`docs/archetypes/README.md`, "The request"): abstracted test intents, each with the operations it exercises.
**Cross-references:** `docs/archetypes/README.md` ("The request"); the three design documents above.

---

## 2026-12-04 — `NtpSyncState`: the time of the last synchronisation [priority: low]

**Signal:** the review before the 0.14.0 release (PR #113). `NtpSyncState.last_sync` was removed before the release that would first have shipped it, because no reference driver fills it (`docs/architecture/managed-router-protocol-design.md` and `docs/architecture/cpe-gateway-protocol-design.md`, review records, 2026-12-04). The value is published: RFC 5905 §7.3 defines the reference timestamp as the time the system clock was last set or corrected, and the NTP status read of at least one reviewed family prints it.
**Trigger to act:** a consumer test that asserts on when the clock was last synchronised.
**Out of scope right now because:** no consumer asks for it, and no reference driver fills it.
**Design notes (when picked up):**
- A defaulted `last_sync: datetime | None = None` on `NtpSyncState`, `None` where the family prints no reference timestamp, added by a `feat:` change.
- The driver fills it from the reference timestamp of the family's NTP status read, not from the server's clock.
**Cross-references:** `ntp_config.py` (`NtpConfig.get_sync_state`), `models/switch.py` (`NtpSyncState`); RFC 5905 §7.3.

---

## 2026-12-04 — management-service activation write [priority: low]

**Signal:** `docs/proposals/2026-12-04-managed-router-scope.md`, P16 and maintainer decision 5. `ManagementServices.list_services` reads which management services the device accepts; no member sets them. Test-bed initialisation is expected to need that write.
**Trigger to act:** a second family whose write of a service's state shows a shape common with the first.
**Out of scope right now because:** the families show no common shape for setting which services are active; the write starts as a local definition in a consumer's plug-in when the need arrives.
**Design notes (when picked up):**
- One concern, a service on or off, keyed by `ManagementService`; not the management-access bundle the managed-router design declined.
- The read that confirms it is `ManagementServices.list_services`.
**Cross-references:** `management_services.py`, `models/router.py` (`ManagementServiceState`), `models/switch.py` (`ManagementService`); `docs/architecture/managed-router-protocol-design.md` M41.

---

## 2026-12-04 — PPP session configuration on a router [priority: low]

**Signal:** `docs/proposals/2026-12-04-managed-router-scope.md`, P20 and "Out of scope". `PppRouterDevice` composes `WanSession`, the read and the reset of a PPP or PPPoE session; no member on a router configures the session (credentials, service name, the interface it rides).
**Trigger to act:** a router test that must set up a PPP or PPPoE session itself rather than find it provisioned on the test bed.
**Out of scope right now because:** the proposal leaves PPP session configuration on a router out. Composing the gateway's `WanConnection` whole would encode its `DHCP` and `STATIC` modes a second time beside `RoutedInterfaces` and `DhcpClient` (`SPLITS.md` 2026-12-04).
**Design notes (when picked up):**
- A write of the PPP part alone, keyed by the PPP-negotiated interface `RoutedInterfaces` lists, beside `WanSession`; not `WanConnection` whole.
- `PppoeCredentials` and `HeldPppoeCredentials` are the precedent for the secret: a `Secret`, written `CLEAR` or `DEVICE_STORED`, read in the form the family gives it, and confirmed by the session reaching `WanStatus.CONNECTED` where the read does not give it.
**Cross-references:** `wan_session.py`, `wan_connection.py`, `models/cpe_gateway.py` (`PppoeCredentials`, `WanConnectionConfig`), `devices/router.py` (`PppRouterDevice`); `docs/architecture/managed-router-protocol-design.md` M45.

---

## 2026-12-04 — waits and sequences over the managed-router scope members [priority: low]

**Signal:** `docs/proposals/2026-12-04-managed-router-scope.md`, "Out of scope". The proposal adds reads and levers whose confirmation is temporal: a probe verdict (`ProbeState.verdict` leaving `NO_RESULT`), a BGP session or tunnel whose uptime restarts after a reset (`BgpPeerStatus.uptime_seconds`, `VpnPeerStatus.uptime_seconds`), a session that leaves `WanStatus.CONNECTED` and returns (`WanSession.reset_session`).
**Trigger to act:** a consumer test that needs one of these waits, or a second test that repeats the same sequence.
**Out of scope right now because:** waits and sequences are `testoperations`, and the proposal leaves every `testoperations` operation to a separate review; the members state no call order and no member waits.
**Design notes (when picked up):**
- A wait for a probe verdict before a test asserts on a route that follows the probe.
- A reset confirmed by an uptime lower than the time since the call, or by the status leaving and returning.
**Cross-references:** `reachability_probe.py`, `site_to_site_vpn.py` (`SiteToSiteVpnWhiteBox`), `wan_session.py`, `models/sdwan_appliance.py` (`BgpPeerStatus`, `VpnPeerStatus`); the 2026-09-04 budgeted-BGP-awaits entry (this file).
**Update 2026-12-07:** a reader or wait over the fields `docs/proposals/2026-12-05-unambiguous-members.md` adds (`UplinkStatus.carrying_traffic` and `state_basis`, the per-session `VpnPeerStatus` records, `BgpPeerStatus.admin_stopped`, `VpnSessionMetrics`) is for a separate review, as here; the proposal changes one operation, `testoperations.homing.verify_home` (P6), and the reset of a peer is confirmed on each of its records.

---

## 2026-12-05 — outbound source NAT on a family with two source-NAT modes: the table mode only [priority: low]

**Signal:** the reference drivers of the managed-router scope (`docs/proposals/2026-12-04-managed-router-scope.md`, P1; maintainer decision 2026-12-05). One reviewed family holds its outbound source NAT in one of two device-wide modes: a translation set on each forwarding policy, or a device-wide table of source-NAT rules. `NatRules.set_outbound_rules` / `get_outbound_rules` are implemented for the table mode only; a device in the per-policy mode refuses both members with `NotSupportedError`, naming the mode. Putting the device in the table mode is a testbed precondition, not a member of the contract.
**Trigger to act:** a test that needs outbound source NAT on such a device kept in the per-policy mode.
**Out of scope right now because:** in the per-policy mode the translation is a setting of each forwarding policy, which no member of `NatRules` or `FirewallZones` reads or writes; mapping it onto the rule table would give the member a second meaning, and changing the device's mode from a NAT member would change every policy's behaviour.
**Design notes (when picked up):**
- A per-policy translation is a property of the policy, so its home is the capability that owns the forwarding policy, not `NatRules`.
- The mode itself stays a testbed precondition unless a test must switch it.
**Cross-references:** `nat_rules.py` (`set_outbound_rules`, `get_outbound_rules`, the one-writer sentence), `firewall_zones.py`; the proposal's Design delta (2026-12-05), P1.

---

## 2026-12-05 — decode captured flow-export packets into one neutral flow record (`testoperations`) [priority: low]

**Signal:** `FlowExport.set_flow_export` guarantees that under each protocol a record carries at least the source and destination address and port, the protocol, the input interface, packets and bytes (`docs/proposals/2026-12-04-managed-router-scope.md`, P13). The guarantee is asserted by a capture toward the collector, and nothing turns that capture into something a test can compare (maintainer decision 2026-12-05).
**Trigger to act:** a consumer test that asserts on exported flow records; not for the 0.14.0 release.
**Out of scope right now because:** it is a `testoperations` helper, and the proposal leaves every `testoperations` operation to a separate review.
**Design notes (when picked up):**
- Decode NetFlow v5, NetFlow v9 (with its templates) and IPFIX packets from a capture into one neutral flow record: source and destination address and port, protocol, input interface, packets, bytes.
- Raise where a decoded record lacks one of those fields, so the record guarantee of `FlowExport` is checkable on a device.
- The protocol is `FlowExportConfig.protocol`; the capture comes from `PcapCapture` or the traffic controller.
**Cross-references:** `flow_export.py`, `models/router.py` (`FlowExportConfig`, `FlowExportProtocol`), `pcap_capture.py`; the 2026-12-04 waits-and-sequences entry (this file).

---

## 2026-12-05 — per-class match counters on families that count per queue: evidence check [priority: low]

**Signal:** `TrafficShaping.get_class_counters` names the shared queue in `ClassCounters.queue` (`docs/proposals/2026-12-04-managed-router-scope.md`, P9; maintainer decision 2026-12-05). On a family that counts per queue, rules that share a queue read one counter, reported as `queue_matched_*` and `queue_dropped_*`; `matched_*` is strictly the class's own classified traffic and is `None` there (maintainer decision 2026-12-05). Some of these families may also keep a per-rule match counter on the classifier rule itself, which would give an exact per-class `matched_*` beside the shared queue figures; the reference drivers have not checked for one.
**Trigger to act:** a test that needs an exact per-class match count on a family that counts per queue.
**Out of scope right now because:** the record already marks the shared figures through `queue`, and a test that needs exact per-class figures requires `queue` to be `None` or uses `matched_*` and `limiter_dropped_*`; a per-rule match counter is an evidence question per family, not a contract change.
**Design notes (when picked up):**
- Check, per family that counts per queue, whether the classifier rule has its own documented match counter, and on which read.
- Where one exists, the driver reports it as `matched_*` with the queue figures still under `queue`; a record then mixes the class's own matched count with shared queue drops, which the field definitions already allow.
**Cross-references:** `traffic_shaping.py` (`get_class_counters`), `models/router.py` (`ClassCounters`); the proposal's Design delta (2026-12-05), P9.

---

## 2026-12-07 — `TrafficShaping.get_uplink_measured_capacities`: the capacity a device measured for an uplink [priority: low]

**Signal:** `docs/proposals/2026-12-05-unambiguous-members.md`, P1 and "Out of scope" (maintainer decision 2026-12-06, 1). P1 gives the uplink's declared capacity a pair of its own (`set_uplink_declared_capacity`, `get_uplink_declared_capacities`), where a link whose capacity the device measures itself reads both directions `None`: nothing is declared for it. A read of the capacity the device measured is wanted beside the declared pair.
**Trigger to act:** evidence of where the reviewed families publish the measured figure: the read and the field, per family.
**Out of scope right now because:** where the reviewed families publish the measured figure could not be confirmed from their documentation; the proposal names the read as a gap, pending evidence.
**Design notes (when picked up):**
- `get_uplink_measured_capacities() -> dict[str, UplinkCapacity]`, keyed by the uplink name (`testprotocols.wan_uplinks`), as the proposal sketches it.
- `None` in a direction where the device holds no measurement for it; a family that never measures refuses the member (`NotSupportedError`).
- Read only: a measurement has no write, and it stays apart from the declared pair, as the declaration stays apart from the limit.
- `UplinkCapacity`'s docstring speaks of a declaration; reusing the record for a measurement widens that sentence.
**Cross-references:** `traffic_shaping.py`, `models/sdwan_appliance.py` (`UplinkCapacity`, `BandwidthLimit`); `SPLITS.md` 2026-12-07; the 2026-12-04 cross-family meaning entry (this file).

---

## 2026-12-07 — `StpMode`: split into a request enum and a result enum [priority: low]

**Signal:** `docs/proposals/2026-12-05-unambiguous-members.md`, P8 and "Out of scope" (maintainer decision 2026-12-06, 21). `StpMode` is both the enum a caller passes (`SpanningTree.set_mode(mode: StpMode)`) and the enum a read returns (`SpanningTree.get_mode`), which rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`) excludes: the request and the result are two enums. Its `UNKNOWN`, "a mode the driver cannot classify", may also absorb real vendor modes the enum has no member for, which rule 1 excludes. `BridgeConfig.stp_mode` (`L2Bridge`) is the same enum on a write (`create_bridge`) and on a read (`list_bridges`, `get_bridge`).
**Trigger to act:** a reviewed switch family that reports a mode the enum has no member for, or the next change proposal to `SpanningTree` or `L2Bridge`.
**Out of scope right now because:** the maintainer decided no split in this cycle; it is a rung-5 change on a released enum, with its deprecation period. Meanwhile `StpMode.UNKNOWN` passed to `set_mode` or in the `BridgeConfig` given to `create_bridge` is a caller error (`ValueError`), raised before any write; on a read it is the cannot-tell member, and `BridgeConfig.stp_mode = None` keeps "not reported".
**Design notes (when picked up):**
- A request enum with no cannot-tell member, and a result enum whose `UNKNOWN` is an unrecognised word only (rules 1 to 3 of "The cannot-tell member").
- First a check of which modes the reviewed switch families report; each reported mode is a member of the result enum, not `UNKNOWN`.
- A rung-5 change: the released parameter of `set_mode` and the return of `get_mode` are retyped by deprecation, and `BridgeConfig.stp_mode` follows.
**Cross-references:** `spanning_tree.py`, `l2_bridge.py`, `models/l2_common.py` (`StpMode`), `models/cpe_gateway.py` (`BridgeConfig`); `docs/architecture/precise-types-design.md` ("The cannot-tell member").

---

## 2026-12-13 — `InterfaceDhcp`: a device-wide service switch with a third, "not configured" state [priority: low]

**Signal:** `docs/proposals/2026-12-11-reversible-writes.md`, P6 (*The switch*). `InterfaceDhcp.get_dhcp_service_enabled` returns `True`, `False`, or `None` where the family has no such switch. The proposal names a switch with a third, "not configured" state beside on and off and leaves the meaning of `None` for it to the maintainer; no reviewed family shows one, so the contract states nothing for it (the maintainer's decision of 2026-12-13).
**Trigger to act:** the first family whose device-wide DHCP service switch shows a "not configured" state on a cited page.
**Out of scope right now because:** every reviewed family with the switch holds it as on or off; a meaning chosen without a family would be a guess.
**Design notes (when picked up):**
- `bool | None` cannot carry three states beside "no such switch": either the unconfigured state reads as the device's documented effective value, and a write-back of the found value then configures what was unconfigured (a stated loss), or the read becomes an enum with a member for it.
- The write side: whether a caller can return the switch to "not configured", and by which value.
**Cross-references:** `interface_dhcp.py` (`get_dhcp_service_enabled`, `set_dhcp_service_enabled`); the 2026-12-13 refusals entry (this file).

---

## 2026-12-13 — `WanMode`: split into a request enum and a result enum [closed 2026-12-26]

**Signal:** `docs/proposals/2026-12-11-reversible-writes.md`, "Out of scope" and "Release and migration" (the round-one review, note N4). `WanMode` is both the enum a caller passes (`WanConnection.set_wan_connection`, through `WanConnectionConfig.mode`) and the enum a read returns (`get_wan_connection`, `list_wan_connections`), and its `UNKNOWN` is carried on a write: a write may carry it for a connection that reads `UNKNOWN`, where it leaves the addressing method as held. Rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`) keeps a cannot-tell member out of a request enum: the request and the result are two enums. The proposal does not touch it and records it beside `StpMode` (the entry above), as a released member; it is not at the tag `v0.13.0`, so it is new in 0.14.0 with the CPE gateway archetype. The proposal no longer cites it as a precedent.
**Trigger to act:** the CPE gateway pass of the reversible-writes work, or the next change proposal to `WanConnection`, or before 0.14.0 (while the split needs no deprecation period).
**Out of scope right now because:** the proposal that records it changes no member of `WanConnection`. Before 0.14.0 ships the split changes an unreleased enum and needs no deprecation period; after it, it is a rung-5 change with its period.
**Design notes (when picked up):**
- A request enum whose "keep as held" is an explicit member a caller chooses (as `RemoteLoginAuth.AS_HELD`, P8 of the proposal), and a result enum whose `UNKNOWN` is the cannot-tell member only (as `RemoteLoginAuthKind`).
- A restore then maps the result member to the request member of the same name and `UNKNOWN` to the keep-as-held member, a transition for `testoperations` (rule C6 of the precise-types design).
**Cross-references:** `wan_connection.py`, `models/cpe_gateway.py` (`WanMode`, `WanConnectionConfig`); `docs/architecture/precise-types-design.md` ("The cannot-tell member"); the 2026-12-07 `StpMode` entry (this file).
**Closed (2026-12-26, `docs/proposals/2026-12-15-wan-mode-split.md`, P1):** `WanMode` is the request enum, with `AS_HELD`, and `WanModeKind` the result enum, with `UNKNOWN`; `testoperations.wan_connection.restore_request` maps the one to the other. The IPv6 mode is split in the same way (P2).

---

## 2026-12-07 — the session metrics read on the probe families: the orchestration broken down [priority: low]

**Signal:** `docs/proposals/2026-12-05-unambiguous-members.md`, P11 and "Out of scope" (the round-2 review, note N3). On the families whose driver runs a probe per peer and tunnel, `SiteToSiteVpn.get_vpn_session_metrics(timespan_s)` configures or starts a probe, waits for the window and reads the result: an orchestration inside one member, kept whole as the released `get_vpn_path_metrics` already is.
**Trigger to act:** a test that needs the probe, the wait or the cleanup under its own control, or a second operation that repeats the sequence.
**Out of scope right now because:** the breakdown is a later item; the member is kept whole until then, and its records carry `VpnMetricsSpan.REQUESTED_WINDOW` on those families.
**Design notes (when picked up):**
- The `ReachabilityProbe` members (`set_probe`, `get_probe_state`, `remove_probe`), combined by a `testoperations` operation that owns the wait for the window and the cleanup of the probe.
- The session read stays the member a test calls where the device publishes a per-session figure of its own.
**Cross-references:** `site_to_site_vpn.py` (`get_vpn_session_metrics`), `reachability_probe.py`, `models/sdwan_appliance.py` (`VpnSessionMetrics`, `VpnMetricsSpan`); the 2026-12-04 waits-and-sequences entry (this file).

---

## 2026-12-07 — two follow-ups the unambiguous-members proposal leaves out [priority: low]

**Signal:** `docs/proposals/2026-12-05-unambiguous-members.md`, "Out of scope".
- A name for a rung-5 narrowing in `docs/proposals/README.md`: P7 narrows released docstrings and records it as `extend`, which the ladder defines as "add a member" (the round-2 review, note N4); a separate `docs:` change.
- A retype of `RouteEntry.origin` to text: the maintainer's fallback should `RouteOrigin` grow out of hand (P9).
**Trigger to act:** the next `docs:` change to the placement ladder, for the first; for the second, the P9 trigger, a prompt and not an automatic switch: more than ten members admitted on one reviewed family's evidence alone, or an origin that can be named only by a vendor's word.
**Out of scope right now because:** neither changes a member in this cycle; the proposal names both as separate changes.
**Design notes (when picked up):**
- Past the P9 trigger, the next proposal that adds an origin argues why the enum stays; a retype to text is a retype by deprecation.
**Cross-references:** `docs/proposals/README.md` (the placement ladder), `models/wan_edge.py` (`RouteOrigin`, `RouteEntry.origin`); the 2026-09-28 EIGRP entry (this file).

---

## 2026-12-07 — `SiteToSiteVpn.get_vpn_peers` on a dual-stack unit whose tunnel identifier names no address family [priority: low]

**Signal:** `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P1 (*Address family*) and Device checks, 1. A family that runs an IPv4 and an IPv6 session to one peer over one uplink holds two sessions whose key parts (`kind`, `name`, `uplink`, `remote_device`, `remote_transport`) can be equal. They are two records only where the device's own identifier of the tunnel includes the address family. Where it does not, the key cannot be stated and `get_vpn_peers` fails with the no-acknowledgement error, naming the peer, on a unit that holds both sessions ("Ambiguous object", `docs/archetypes/README.md`). A family that prints the address family in a field of its own beside the tunnel (a path type), not in the remote transport's word, fails the same way: `VpnPeerStatus` has no field for it.
**Trigger to act:** a recorded reply that shows how such a family tells the two sessions apart (Device checks, 1), or a test that reads peer state on a dual-stack unit of such a family.
**Out of scope right now because:** no recorded reply shows the family's identifier of the two sessions; a field for the address family would be added on that evidence, not ahead of it.
**Design notes (when picked up):**
- Where the device's identifier carries the address family, `remote_transport` carries the device's word as printed and nothing is added.
- Where the family prints it in a field of its own, a defaulted key field on `VpnPeerStatus` (and the matching part of `VpnSessionMetrics`), `None` where the record names no address family, added by a `feat:` change.
**Update (2027-01-02, the router-settings proposal):** the key has a sixth part, `VpnPeerStatus.tunnel_address`, the far end's address inside the overlay (`docs/proposals/2027-01-02-router-settings.md`, P5). The read now fails only where the two sessions also carry the same tunnel address, or none. The entry stays open for those.
**Cross-references:** `site_to_site_vpn.py` (`get_vpn_peers`), `models/sdwan_appliance.py` (`VpnPeerStatus`, `VpnPeerKind`).

---

## 2026-12-07 — `VpnExclusion`: the exclusion exits the record does not state [priority: low]

**Signal:** `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P4 and Device checks, 3. `VpnExclusion.exit` states three exits: an uplink name, a class of uplinks (`UplinkClass`) and the device's own selection among the uplinks the family breaks out to the internet by (`ExclusionExit.DEVICE_CHOICE`). On the family whose exclusion is a path-policy rule, the exit holds active paths, backup paths and failure paths, each path a path type and a circuit label, and a label may be a wildcard over a whole circuit category. The record states active direct paths with concrete labels (an `UplinkClass`) and one active direct path whose label is the documented wildcard over the whole public circuit category (`DEVICE_CHOICE`). Every other exit comes under "Ambiguous object" (`docs/archetypes/README.md`): backup paths, failure paths, a wildcard other than the documented whole-public-category form (the private-category wildcard among them), and a mix of a direct and an overlay path. `get_vpn_exclusions(form="current")` raises naming the exclusion and what its exit holds, and a `set_vpn_exclusions` entry that would replace such an exclusion is refused per value, naming it.
**Trigger to act:** a recorded count of units holding such exits (Device checks, 3), or a test that writes or reads an exclusion with a backup or failure path.
**Out of scope right now because:** the record holds one exit per exclusion; an ordered set of exits with fallback, and a direct exit by the device's selection among private circuits, are concepts no other reviewed family is recorded holding.
**Design notes (when picked up):**
- An ordered exit list (active, then backup, then failure) on `VpnExclusion`, keeping `exit` as the active exit; or a record of its own for the path-policy exit.
- A private-category device choice is not `DEVICE_CHOICE`, whose set is the public circuits on that family; it needs its own member or a class form.
**Cross-references:** `site_to_site_vpn.py` (`get_vpn_exclusions`, `set_vpn_exclusions`), `models/sdwan_appliance.py` (`VpnExclusion`, `UplinkClass`, `ExclusionExit`), `sdwan_policy_manager.py` (`get_uplink_selection`, `set_uplink_selection`).

---

## 2026-12-07 — a static-route read on the archetypes that compose `IpRouting` [priority: low]

**Signal:** `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, P7. `IpRouting.delete_route(destination)` selects the static route `add_route(destination, gw_interface)` installs by its destination alone, although a host may hold two routes to one destination. The CPE, client and WAN host archetypes that compose `IpRouting` compose no `RoutingRead`, so no read in the contract shows the static routes `add_route` installs: neither the deletion nor a key with the gateway interface can be confirmed by a read. The member keeps *destination* as its key, and on a host that holds two or more static routes to it the call removes every one of them (`docs/archetypes/README.md`, the removal by key); for the period of this entry, the observation that confirms a deletion is a reachability probe toward *destination* from the host (the route's traffic no longer takes the deleted route).
**Trigger to act:** a test that needs to read the static routes such a host holds, or one that removes one of two routes to one destination.
**Out of scope right now because:** a trailing *gw_interface* on `delete_route` would select a route no read in the contract could confirm; the read comes first.
**Design notes (when picked up):**
- A read of the host's static routes on `IpRouting` (or `RoutingRead` composed by these archetypes), each route with its destination and its gateway interface.
- With the read in place, a re-key of `delete_route` by `(destination, gw_interface)` through rung 5, the released form kept for a period.
**Cross-references:** `ip_routing.py` (`add_route`, `delete_route`), `routing_read.py` (`RoutingRead`), `devices/cpe.py`, `devices/client.py`, `devices/wan.py`.

---

## 2026-12-07 — one device list, the entries a list read leaves out, and own or shared configuration: the concerns to follow [priority: medium]

**Signal:** `docs/proposals/2026-12-07-unambiguous-members-addendum.md`, "Out of scope" ("To follow, in a proposal of its own"). Three concerns the reference drivers met while implementing `docs/proposals/2026-12-05-unambiguous-members.md` are named gaps, to be proposed together; question 12 of `docs/proposals/README.md` (*One device list*, *Visibility*) states what they must meet:
- which members share one device list, and the position of an entry across them (a first-match list that holds the entries of several members, or a policy table that holds firewall rules and translation rules);
- a read of the entries a list read leaves out, each with the reason it leaves it out;
- whether a unit's configuration is its own or taken from a shared object, with the switch between the two.

Until that proposal lands, a member the addendum adds or changes refuses where it cannot be
right (`NotSupportedError`, naming the object, the list or the setting, before any write): a write
that would move an entry it reports across an entry it does not report ("Matched by key",
`docs/archetypes/README.md`), and (raising the no-acknowledgement error, from 2026-12-25) a read
whose order is not the order the device evaluates. A unit whose configuration of that kind is taken
from a shared object follows "Shared-object scope" (`docs/archetypes/README.md`). A released read
that leaves entries out keeps its docstring's statement under "Read and write reach"; under question
12 that is a note on a released member, and the proposal to follow is its rung-5 correction.
**Trigger to act:** the proposal to follow. Related, listed apart in the addendum's "Out of scope": modelling the reasons an entry is left out as fields of the records (a disabled flag first), the maintainer's recorded plan after 0.14.0.
**Out of scope right now because:** the members that meet these concerns are that proposal's; the addendum's items refuse where they cannot be right instead.
**Design notes (when picked up):**
- The shared lists the addendum records: exclusions and steering rules in one policy list on three appliance families (P4, the exclusion members' mark); the URL rules in the outbound firewall list on one family (P10, the URL members' mark); a prefix list the overlay advertisement and `BgpConfig.advertised_networks` may share (P3, `set_bgp_config` the owner).
- The left-out entries the addendum's reads refuse on: `ContentFiltering.get_url_patterns` on a unit where it would leave an entry out (P10).
- The switch between own and shared configuration, beside "Shared-object scope" (the 2026-12-04 cross-family meaning entry, this file).
- **Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P4 and P5):** the second concern is largely answered. A list read reports a rule with a condition the record has no field for and names the condition (`unreported_matches`), and raises, naming the entry, where a reported field would be false; `get_url_patterns` raises that no-acknowledgement error instead of refusing the read. What is left out by design (an entry of another function of the same list, a server the caller did not configure, a syslog destination no role selects a message for) is stated in the docstring. The first concern is settled in part (2026-12-26): between lists whose meaning fixes the order, a block goes first ("Matched by key"); the entry of 2026-12-26 on an order across two rule lists tracks the rest. The third stands; for the prefix list, neither `set_bgp_config` nor the overlay flag is refused over the other (the 2026-12-25 entry, this file).
- An action per content category (P10, "Out of scope") follows with the read of left-out entries it depends on; a URL pattern behind a warning page the user may pass (P10, "Out of scope") follows once a family's evidence states that its appliance enforces it.
**Cross-references:** `site_to_site_vpn.py` (`set_vpn_exclusions`, `set_vpn_config`), `sdwan_policy_manager.py` (`set_uplink_selection`), `content_filtering.py` (`get_url_patterns`, `set_url_patterns`), `l3_firewall.py`, `l7_firewall.py`, `bgp.py` (`set_bgp_config`); `docs/archetypes/README.md` ("Matched by key", "Shared-object scope", "Read and write reach"); the 2026-12-04 cross-family meaning entry (this file).

---

## 2026-12-09 — `StaticRoute`: an interface next hop on 2 router families, and the forms once not statable [priority: low]

**Signal:** narrowed 2026-12-13. The entry as first logged (several next hops, and a next hop that is not an address, which `StaticRoute.next_hop` could not state) is closed by `docs/proposals/2026-12-11-reversible-writes.md`, P2 (Implemented, 2026-12-13): `StaticRoute` is one record per next hop, with `gateway`, `interface` and `distance`. What is left: (1) the interface next hop on the 2 of 8 router families whose cited pages do not show its form: there `StaticRoutes.list_static_routes` still raises naming an entry whose next hop is an interface ("Ambiguous object", `docs/archetypes/README.md`), and `add_static_route` refuses such an entry per value; (2, closed 2026-12-27, the update below) on every family, the forms the record could not state: a next hop learned from DHCP, and a next hop in another routing instance. Until 2026-12-27 `list_static_routes` raised naming such an entry (the proposal's P2 and "Out of scope").
**Trigger to act:** for (1), a page of the family's own operating system showing the interface next-hop form, or the proposal's device check 2; for (2), a test on a device holding such an entry.
**Out of scope right now because:** a new write is sent only on a cited form, and a read that cannot state an entry raises rather than report it wrongly (the proposal's "Evidence level").
**Design notes (when picked up):**
- (1) needs no contract change: the driver reads and writes `interface` on that family once its form is cited, as on the 6 router families that read it today.
- (2) needs a way for the record to state the entry (a learned next hop, a next hop's own instance), by a change proposal on that test's evidence (done 2026-12-27, the update below). Until then `list_static_routes` raised over the entry, and `remove_static_route` is sent over it, by key and by name: `docs/proposals/2026-12-24-driver-rules.md`, P2, withdrew the refusal the maintainer had decided on 2026-12-14 and 2026-12-15. Only where the entry's key cannot be read and it may be the one named does the key form raise the no-acknowledgement error, nothing sent (P7); making the interface-only entries statable is the fix, after 0.14.0, with the work on why a read leaves objects out. The discard entry left this entry on 2026-12-26 (`docs/proposals/2026-12-25-router-and-switch-records.md`, P8: `StaticRoute.discard` and `discard_notice`).
- The appliance and switch families whose pages show neither the distance nor the interface next hop are recorded in the 2026-12-13 entry (this file), for their archetype's pass.
**Update (2026-12-27, `docs/proposals/2026-12-27-probes-and-routes-shown.md`, P4 and P5):** (2) is closed. `StaticRoute.gateway_learned` states a next hop learned by DHCP or PPP and `StaticRoute.gateway_vrf` one looked up in another routing instance; both are parts of the key. (1) stays.
**Cross-references:** `static_routes.py` (`list_static_routes`, `add_static_route`), `models/sdwan_appliance.py` (`StaticRoute`); `docs/architecture/static-routes-protocol-design.md` (2026-12-09 and 2026-12-13 deltas); the 2026-12-13 reversible-writes entry (this file).

---

## 2026-12-13 — reversible writes: members and values refused for now [priority: low]

**Signal:** `docs/proposals/2026-12-11-reversible-writes.md`, "Release and migration" (*`GAPS.md` entries*, *Placement against the core threshold*) and condition C1 of its reviews. The proposal makes every write the managed router composes undoable through the contract and states one static route per next hop. A new write or removal is sent only where its form is on a cited page of the family's own operating system, and a setting a family may or may not hold refuses until that is established; what is left is refused per value or per member (`NotSupportedError`) and recorded here, per family set, by count. Switch counts: P2 to P6 count the 7 switch reference families that compose the routing capabilities; P7 names its base with each count (5 switch families compose `Bgp`, 7 compose `Ospf`); P10 counts the 11 of the 14 switch reference families that implement the `AaaClient` read (the proposal's *Affected* counted 9 then). The managed router's core threshold is every trigger family and 5 of the 8 router families (`docs/archetypes/README.md`, "The evidence bar"); a member below it is a documented per-method unsupported case, never a tier (`docs/architecture/managed-router-protocol-design.md`, §12, rows M96–M113).
- **Below the core threshold**, each a documented per-method unsupported case refused (`NotSupportedError`) on every family that does not implement it: `RoutedInterfaces.remove_interface` (7 of 8 router families, 2 of 3 trigger families); `list_interface_services` and `set_interface_service_enabled` (2 of 8, 1 of 3); `GatewayRedundancy.remove_group` (7 of 8, 2 of 3, from the device check of 2026-12-17; 6 of 8, 1 of 3 before); `FirewallZones.get_zone_firewall_enabled` and `set_zone_firewall_enabled` (2 of 8, 2 of 3); `InterfaceDhcp.get_dhcp_service_enabled` and `set_dhcp_service_enabled` (3 of 8, 2 of 3); `Bgp.get_device_router_id` (5 of 8, 1 of 3) and `set_device_router_id` (4 of 8, 1 of 3, from 2026-12-26); `OperatorLogin.get_aaa_model_enabled` and `set_aaa_model_enabled` (1 of 8, 1 of 3); `get_remote_login_auth` and `set_remote_login_auth` (3 of 8, 2 of 3); `AaaClient.get_server_order` and `set_server_order` (4 of 8, 1 of 3); `DeviceLifecycle.remove_image` (6 of 8, 2 of 3); `NatRules.get_nat_interface_marks` and `set_nat_interface_marks` (1 of 8, 1 of 3); `get_one_to_one_uplink_states` and `set_one_to_one_uplink_enabled` (2 of 8, 1 of 3). Where a family holds no such setting, the read returns `None` and the family does not count. Three cases: where the family holds the setting, the read returns it; where the family's cited pages establish that it holds no such setting, the read returns `None` and the write refuses; where the cited pages neither show the setting nor establish its absence, the family refuses the member. The counts are those the router reference drivers implement before the `feat!:` PR (2026-12-14); where they differ from the proposal's placement table, none crosses the core threshold, and the placements stand.
- **Refused by design, not for now:** `AccessLists.get_rule_table` (2 of 8, 0 of 3, from 2026-12-27), below the core threshold too. The 6 families that bind a list to each interface judge their filters in separate stages, so they have no one order to return. This is not a gap, and no page or device check lifts it. So is `FirewallZones.list_interface_groups` (2 of 8, 0 of 3, from 2026-12-27): the families that refuse it hold no such group beside their zones.
- **P2, `StaticRoutes`:** the interface next hop on 2 of 8 router families (the 2026-12-09 entry, narrowed); a second distance-like setting beside `distance` on 1 router family and 2 appliance families (on the 2 appliance families which setting is the administrative distance is a device check); a per-route preference beside the per-next-hop one on 1 router family and on the switch family that runs the same operating system, whose reads raise naming such an entry and whose writes onto that route are refused per value (on the switch family from 0.14.0, the maintainer's decision of 2026-12-15; its released read listed the route without the per-route preference); the appliance and switch families whose pages show neither the distance nor the interface next hop, lifted in their archetype's pass. Each is lifted by a page of the family's own operating system showing the form.
- **P3, `RoutedInterfaces`:** `remove_interface` refused on 1 router family, whose own command reference shows no removal form while pages of the same operating system for other platforms disagree with each other, lifted by a device check; on 5 more, the interface kinds beyond those their pages show are refused per value (the Ethernet sub-interface among them on 1), each lifted by a page showing the kind's form; the switch families without a cited removal form, lifted in the switch pass. The interface-service pair is refused on 5 router families and 5 of the 7 switch families until it is established whether they hold their interfaces in services with a state of their own; 1 router family and 2 switch families read `None`, their cited pages establishing that they hold none. On 1 of the 7 switch families the only way back from a routed port to a layer-2 mode is the removal of the port's routed entry, which no cited page shows: `SwitchPorts.set_port` refuses `PortMode.ROUTED` over a port held in layer-2 mode per value, and `set_interface` naming such a port is refused per value, so a routed port cannot be asked for through the contract there; a port the device already holds routed reads `ROUTED`, and `ACCESS` or `TRUNK` over it is refused per value; lifted by a page showing that removal.
- **P4, `GatewayRedundancy`:** `remove_group` refused on 1 router family, lifted by a page showing the form, and on 4 of the 7 switch families: on 3 whose cited pages show no group-removal form, lifted by such a page, and on the 1 that refuses the capability (5 of 7 before 2026-12-17). On 1 more router family, whose pages show a removal for each setting of the group but none for the group, a device check of 2026-12-17 showed that removing each held setting of a group with its own removal form removes the group, and that one removal form naming the group removes it whole; that family implements `remove_group` from 2026-12-17 (it was refused on 2 router families before). The check was observed with the interface administratively down, and the one-line removal over a group of two settings only: the same removal over a group on a live interface, and the one-line removal over a group holding a preemption setting or a further virtual address (which the check took apart setting by setting only), were not observed and stay open within device check 4 on that family; the driver's `unverified:` lines state both limits. Under the rule of the proposal's *Device checks* (which sends and checks "each form taken from the same operating system on another release or platform"), so does the 1 switch family that runs the same operating system, with an open device check of its own (`remove_group` is built on 3 of the 7 switch families, 2 before). By the maintainer's decision of 2026-12-17, on each family that refuses `remove_group`, `set_group` refuses to create a group (`NotSupportedError`, nothing sent), and a write onto a group the device already holds stays allowed, since it can be written back; the refusal lifts with that of `remove_group`, per family, by a cited page or a device check showing the removal form. The contract's shape does not change: what is open is what a family's sources show, and "Undo" (`docs/archetypes/README.md`) asks for the refusal before a stated loss. So no family can create a group that no member of the contract removes (before the decision, 2 router families and 4 switch families could: a stated gap against "Undo", now closed). A write of a further virtual address, a priority or a preemption is refused per value on a family whose cited pages do not show its form, lifted by such a page.
- **P5, `FirewallZones`:** on 1 router family `DROP` is refused per value within one zone (two of its pages disagree), from the management zone to the device, and with the `any` zone, lifted by the proposal's device check 5; on 1 router family `set_zone_firewall_enabled(True)` is refused per value where no held profile holds the zone pairs (where more than one does, it raises the no-acknowledgement error its read raises, from 2026-12-25), lifted by a member that names the profile (a device holding no such profile cannot be brought to the enabled state through the contract, a stated gap against "Undo"); `remove_forwarding` on the CPE gateway families without a cited form, lifted in the gateway pass. The zone firewall switch pair on the CPE gateway families is read and written on 1 of 5, on the boolean firewall enable its own data-model definition shows, and refused on 4 until it is established (on 1 of them the device's firewall holds a level of several values and no boolean switch: the 2026-12-15 firewall-level entry, this file).
- **P6, `InterfaceDhcp`:** `set_dhcp_service_enabled(False)` is refused per value while the device holds DHCP configuration on 1 router family, whose switch-off deletes all of it (settled by the maintainer on 2026-12-11); a page showing a switch-off that keeps the configuration reopens it. On the switch families the pair is read and written on 3, whose pages show a switch; 1 reads `None`, its cited pages establishing that it holds no such switch; the others refuse both members until it is established. On the router families the pair is read and written on 3, reads `None` on 3, a complete command reference, command tree, or complete reference of the feature's whole configuration tree, of their own operating system, establishing that they hold no device-wide switch, and is refused on 2 until it is established. On the CPE gateway families it is read and written on none: 1 reads `None`, the complete reference of the feature's whole configuration tree, of its own operating system, establishing the absence; 4 refuse both members until it is established (on 1 of them the switch shown is the DHCP mode of one network's interface, a single-pool state that `set_interface_dhcp` writes, not a device-wide switch), each lifted in the gateway pass.
- **P7, `Bgp` and `Ospf`, router families:** `enabled=False` refused per value for want of a cited off form on 1 of 8 for BGP and 2 of 8 for OSPF, lifted by a page showing it (the family whose device has no off state, and the family whose BGP command reference has no off form, refuse by design, not a gap); the running BGP router ID on 1 of 8, lifted by a page showing the output (the running OSPF router ID is read on 8 of 8; on 1 the running ID of an OSPFv3 process is refused per value, lifted by a page showing its output); the removal of a configured BGP router ID on 1 router family, lifted by a page showing the form; `get_device_router_id` on 3 router families, until a page shows a device-wide router ID setting, and on 9 of the 10 switch and appliance families that compose `Bgp` (1 switch family implements it: its one router ID setting). From 2026-12-26 the read has a write, `set_device_router_id` (`docs/proposals/2026-12-25-routing-processes.md`, P5), on 4 of the 5 router families that read the setting and on the 1 switch family; the fifth router family implements the member and refuses every change per value, until a page or a device check shows the write. Trigger for the home of the pair: an archetype that composes `Ospf` without `Bgp`, with a reviewed family whose OSPF falls back to the device-wide setting and a test that needs to write it there, brings the home of the pair back for review (the 2026-12-26 `L3Switch` entry, this file). The configured BGP router ID pair is implemented on the 5 switch families (on 1 of them, and on 1 router family, BGP holds no router ID of its own: from 2026-12-26 the read is `None` there and a value is refused per value, naming `set_device_router_id`); on the 5 appliance families that compose `Bgp` the read is implemented on 4 of 5, the write on 3 of 5, and the pair refused on 1, lifted by a page showing the setting; on the fourth the read reports a cited field and the write refuses every change, lifted by a page or a device check showing the write's effect. The running router IDs on the shared families: `get_bgp_router_id` is read on 3 of the 5 switch `Bgp` families and refused on 2 and on the 5 appliance families; `get_ospf_router_id` is read on 3 of the 7 switch `Ospf` families and refused on 4 (1 of them refusing `Ospf` whole), each lifted by a page showing the output.
- **P7, the shared families** (the grading of 2026-12-12, recorded in the proposal): `enabled=False` is refused per value on 2 of 5 switch `Bgp` families, 4 of 5 appliance `Bgp` families and 1 of 7 switch `Ospf` families, an acceptance only with AS 0 counted as a refusal (a further switch family refuses `Ospf` whole): on 2 it is accepted only with AS 0, the device's only off state; on 4 the family's reference shows no process switch; on 1 the page names the field but not its effect, lifted by a device check. `None` is refused per value on 2 appliance `Bgp` families and 1 switch `Ospf` family: on 1 appliance `Bgp` family and the 1 switch `Ospf` family the never-configured state of an object that always exists is on no page, so the read never returns `None` and the family states the gap, lifted by a page or a device check showing the never-configured reply; on 1 appliance `Bgp` family no operation removes the section and the pages describe an omitted part as following an inherited profile. A write that changes the AS of a held process is refused per value on 2 appliance `Bgp` families: on 1 the AS is shared beyond the managed object (from 2026-12-25 it is written there, the driver stating its reach); on 1 the documentation prints a remove-then-configure procedure for an AS change, which a device check may relax. On the 1 appliance family whose BGP object takes effect only through its association with a service context, `enabled=False` stays refused until a page or a device check shows what detaching does; a found detached object, once associated by `enabled=True`, cannot be written back through the contract, a stated gap against "Undo" (the maintainer's decision of 2026-12-15).
- **P8, `OperatorLogin`:** per-level orders on the families without levels are not gaps (the device has none). The AAA model's switch-off is refused on its 1 family, whose pages call it not recommended and not supported and do not state its effect (settled by the maintainer on 2026-12-11), lifted by the proposal's device check 8. The AAA model pair reads `None` on 3 of 8 router families, whose complete command reference or command tree establishes that they hold no such switch (each with a device check), and both members raise `NotSupportedError` on 4 of 8, whose cited pages neither show the switch nor establish its absence, each lifted by such a reference or a device check. The remote-login pair is refused on 3 of 8 until established (2 more read `None`: their remote logins always use the login order), and a mode (`LOCAL_ACCOUNTS` among them) is refused per value on each family whose pages do not show its form; a write of `None` for the login order is refused per value on the 1 family where the device check made before the `feat!:` PR found that "nothing configured" is not a state of its own (its read reports the methods the device applies, never `None`), by design, not a gap.
- **P9, `SiteToSiteVpn`:** hubs under a non-spoke role are refused per value on 4 router families whose pages are silent, until a page shows whether their hub-role devices hold entries for other hubs; hub entries under the hub role are read, not written, on 2 router families, until a page shows the hub's own form for an entry for another hub.
- **P10, the tagged secret:** `UNREADABLE` on 1 of 8 router families for the SNMP community, on 1 of 8 for a RADIUS AAA key and on 1 of the 7 that hold a TACACS+ client for a TACACS+ key, and, on the 11 switch families that implement the `AaaClient` read, for a key not printed and, on 9 of them, for a key printed in a stored form (the other 2 read a stored RADIUS or TACACS+ key `DEVICE_STORED`; a key held in clear reads `CLEAR` on 5 of them, on 3 `unverified:`), each lifted by a page showing the stored input form, or a documented read of the clear text (a family is counted by the form its read gives for a secret the device prints in its stored form, and as `CLEAR` only where the device prints the secret itself: the AAA secret reads, for a RADIUS key, `DEVICE_STORED` on 5 of 8 router families, `CLEAR` on 2, `UNREADABLE` on 1, and for a TACACS+ key, on the 7 that hold a TACACS+ client, `DEVICE_STORED` on 5, `CLEAR` on 1, `UNREADABLE` on 1; the SNMP community `CLEAR` on 5, `DEVICE_STORED` on 2, `UNREADABLE` on 1). The server order, read and written per protocol, is held on 4 of 8 router families: on 3 one order per protocol, on 1 a single list for the one protocol it holds, which refuses the other protocol (it has no client for it). 2 router families read `None` for each protocol they hold a client for (servers, but no order of their own across them); the pair is refused on 2 router families and on 9 of the 11 switch families that implement the `AaaClient` read, until it is established whether they hold such an order (the other 2 read `None`; none returns an order); on 1 switch family the device holds an order per profile, which the pair does not state, not settled.
- **P11, `DeviceLifecycle`:** none on the router families: the 2 families that hold images in banks refuse `remove_image` by design, not a gap. The CPE gateway families refuse it where their pages show no form, lifted in the gateway pass.
- **P12, `TrafficShaping`:** the removal of the uplink binding after a limit of `0` on 1 router family, stated in a `lossy:` line, lifted by a page showing the interface's unbind of its output policy.
- **P14, `NatRules`:** the marks pair refused on 5 of 8 router families (2 read `None`: they hold no marks; on 1 of the 5 a per-interface NAT setting the pair cannot state is held, the 2026-12-15 entries, this file) and the 1:1-uplink pair on 4 of 8 (2 read `None`), and both on the 5 appliance families, until it is established whether they hold NAT marks or a per-uplink 1:1 switch; a mark's removal or an uplink's switch-off where its form is not cited.
- **P13, `AccessLists`:** both members refused on 2 router families, whose filter is a block of rules or policies of the binding's own with no list a binding can name; the unbind (`set_bound_list(…, None)`) is cited on all 6 list families: on the 1 cited before, and, by the device check made before the `feat!:` PR, on 3 by a form that names the list and on 2 by a form that names the slot only (on 1 of them its print `unverified:`), so none refuses `None`. The caller names the slot (the binding, a management binding with its `service`, the direction and the address family; the maintainer's decision of 2026-12-15; where several management services share a slot any one of them names it, and a write through one changes the filter of every service sharing it), so lists in different slots of one binding are separate answers. While one slot holds more than one list, the read raises naming them and the write refuses the slot per value (the maintainer's decision of 2026-12-14); a pair for several lists in one slot is a later candidate (the 2026-12-14 candidates entry, this file).
**Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P2, P5 and P7):** a refusal of this list whose ground is that the object holds a setting no read reports, or that another function reaches the setting, is withdrawn; the refusals for want of a cited form stand. Where a bullet says that a write over an entry its read raises over is refused per value, the write raises the same no-acknowledgement error. `set_bound_list(…, None)` unbinds a slot that holds several lists.
**Trigger to act:** per bullet: the page or device check it names, or the archetype pass it names (the 2026-12-13 passes entry, this file).
**Out of scope right now because:** the evidence level of the proposal: a write or removal is sent only on a cited form, and a pair whose setting a family may not hold refuses until that is established; guessing a form would make a write the contract cannot vouch for.
**Design notes (when picked up):**
- A lifted refusal is a driver change with its citation and, where the proposal names one, its device check; no contract change, except where a bullet names a member (the profile member of P5).
- A member below the core threshold that a lifted refusal brings to every trigger family and 5 of 8 router families is placed again in the manifest by a dated note.
**Cross-references:** `static_routes.py`, `routed_interfaces.py`, `gateway_redundancy.py`, `firewall_zones.py`, `interface_dhcp.py`, `bgp.py`, `ospf.py`, `operator_login.py`, `site_to_site_vpn.py`, `aaa_client.py`, `snmp_agent.py`, `device_lifecycle.py`, `traffic_shaping.py`, `nat_rules.py`, `access_lists.py`; `docs/architecture/managed-router-protocol-design.md` (§12, rows M96–M113; the 2026-12-13 deltas), `docs/architecture/bgp-protocol-design.md` and `docs/architecture/l3-switch-protocol-design.md` (2026-12-13 deltas); the 2026-12-09 `StaticRoute` entry and the 2026-12-13 `WanMode` entry (this file).

---

## 2026-12-13 — reversible writes: the archetype passes and the restore mapping, after 0.14.0 [priority: low]

**Signal:** `docs/proposals/2026-12-11-reversible-writes.md`, "Out of scope". The proposal makes every write the managed router composes undoable before 0.14.0, and defers the same work elsewhere:
- **SD-WAN appliance pass:** the undo inventory of the capabilities only the appliance composes; the one-direction declared capacity of `TrafficShaping`; `StaticRoute` `distance` and the interface next hop on the appliance families whose pages do not show them now; the read and write of hubs under any role on the appliance families that hold such a list.
- **Managed switch pass:** the undo inventory of the switch-only capabilities; a `LinkAggregation.remove_group` under an identifier the device assigns (on all eight router families the caller chooses it); the members the proposal leaves refused for now on the switch families (its P2 to P7).
- **CPE gateway pass:** the undo inventory, the largest; the upgrade in one action; the Wi-Fi passphrase as a tagged secret (the `Secret` record is shaped for it); the members refused for now on the gateway families (its P5, P6 and P11).
- **`testoperations`:** any operation over the new members (a restore helper, a wait for a switch), among them the restore mapping of the remote-login modes (`RemoteLoginAuthKind` to `RemoteLoginAuth`, `UNKNOWN` to `AS_HELD`), a transition that belongs in `testoperations` under rule C6 of `docs/architecture/precise-types-design.md`.
**Trigger to act:** a test of that archetype that needs to restore what it changed, or the archetype's next change proposal; for `testoperations`, a second consumer that restores the remote-login modes or waits for a switch.
**Out of scope right now because:** the proposal completes the managed router first, and the passes follow 0.14.0, one per archetype; a member shared with the router is brought under the rules by the proposal already, and a member of a capability only the deferred archetype composes keeps the behaviour its docstring states until its pass.
**Design notes (when picked up):**
- Each pass applies the three driver-facing rules of `docs/archetypes/README.md` ("Undo", "Secrets", "No side effects") to that archetype's own capabilities, with a side-effect sweep of its reference drivers, as the proposal's P1 did for the router.
**Cross-references:** `docs/proposals/2026-12-11-reversible-writes.md` ("Out of scope"); the 2026-12-13 refusals entry and the 2026-12-07 `StpMode` entry (this file); `docs/architecture/sdwan-appliance-protocol-design.md`, `docs/architecture/l3-switch-protocol-design.md`, `docs/architecture/cpe-gateway-protocol-design.md`.

---

## 2026-12-14 — reversible writes: candidates after 0.14.0 [priority: low]

**Signal:** the maintainer's decisions of 2026-12-14 on what the router reference drivers found while bringing every member of `docs/proposals/2026-12-11-reversible-writes.md` under its rules. Each keeps the 0.14.0 contract as it stands, with a refusal or a raise, and names an additive change for later:
- **The bound list, several lists in one slot.** `AccessLists.get_bound_list` and `set_bound_list` name the slot (the binding, the direction and the address family), so lists in different slots of one binding are each read and written by their own call; while one slot holds more than one list, the read raises naming them, and a write of a name raises the same error (`None` unbinds the slot, from 2026-12-25). A pair that reads and writes the several lists of one slot as a list is a later candidate, added beside the pair that names one list per slot.
- **The removals the proposal keeps: closed (2026-12-25).** The candidate was to bring `FirewallZones.remove_zone_interface` and `remove_zone_network`, `LinkAggregation.remove_group`, `ReachabilityProbe.remove_probe` and `AaaClient.remove_server` under the refusal over a setting no read reports. That refusal is withdrawn (`docs/proposals/2026-12-24-driver-rules.md`, P2), so there is nothing left to bring them under.
- **A burst size on a rate limit: closed (2026-12-28).** `ShapingRule.limit_burst` and `BandwidthLimit.down_burst` and `up_burst` report the burst beside the rate, and the paired writes set it (`docs/proposals/2026-12-27-burst-size.md`, P1 and P2).
- **A burst in milliseconds or packets.** On the reviewed families it stands only beside a rate in percent or in packets, which no record holds: the read raises over such a limit, whatever its burst.
**Trigger to act:** for the list-valued pair, a test on a device whose slot holds more than one list; for the burst in milliseconds or packets, a test on a device that holds one.
**Out of scope right now because:** each is additive, and 0.14.0 states the case, so no read reports state wrongly.
**Design notes (when picked up):**
- The list-valued pair is new members beside the pair that names one list per slot, not a retype of it: that pair stays correct where the slot holds one list.
- The note of 2026-12-14, "the burst field defaults to 'not stated' so that released records and hand-built ones keep their meaning", holds for a read only. Its second half is overturned (`docs/proposals/2026-12-27-burst-size.md`, P1): a rule or a limit built by hand without a burst asks for the device's own, and a burst the read reports is removed. A request without a burst cannot mean both "keep the held one" and "the device's own".
- A limit in percent or packets and its burst in milliseconds or packets are one change.
**Cross-references:** `access_lists.py` (`get_bound_list`, `set_bound_list`), `firewall_zones.py`, `link_aggregation.py`, `reachability_probe.py`, `aaa_client.py` (`remove_server`), `traffic_shaping.py`; the 2026-12-09 `StaticRoute` entry and the 2026-12-13 refusals entry (this file); `docs/proposals/2026-12-11-reversible-writes.md` (P1 "Whom the rules bind", P13, and its record of 2026-12-14); `docs/proposals/2026-12-24-driver-rules.md` (P2, P4, P6).

---

## 2026-12-15 — `StaticRoute`: the settings an entry holds that the record cannot state [priority: medium]

**Signal:** the maintainer's decision of 2026-12-15 on what the reference drivers found beside the record's fields (`vrf`, `destination_cidr`, `gateway`, `interface`, `name`, `distance`, `probe`): a static route can hold further settings the record cannot state, and some drivers carried them across a write unreported. For 0.14.0 one rule holds on every family: where an entry holds such a setting off its documented default, `StaticRoutes.list_static_routes` raises the no-acknowledgement error naming the entry by its key and the setting ("Ambiguous object", `docs/archetypes/README.md`; it may quote the held line, as "Error text" allows); a write of that entry's key is refused per value (`NotSupportedError`) and nothing is sent; the reads and writes of every other entry are unaffected. A setting at its documented default reads as before. By kind, as the reference drivers hold them:
- **Router families (8 of 8 raise over such a setting):** a route kept when its interface or next hop goes down on 4; a liveness check bound to the route (bidirectional forwarding detection or a gateway check) on 5; a second ranking or a weight beside the distance on 3; a backup next hop or backup interface on 2; and settings particular to one product (a multicast mark, a synchronisation with a label protocol, a forwarding-table install switch, a source address, a scope).
- **Switch families (the 6 of the 7 routing switch families that implement `StaticRoutes`; the 7th refuses the capability whole):** a numeric route tag on 4 (the base fields: the 2026-12-17 entry below); a liveness check bound to the route on 3; a route kept when its interface goes down on 1; a per-route preference beside the per-next-hop one on 1; an entry switched off on 2 (the 2026-12-17 entry below); and settings particular to one product (a management next hop, routing-protocol flags, a forwarding address).
- **Appliance families (5 of 5):** an entry switched off on 2 (the 2026-12-17 entry below); a second ranking and a weight beside the distance on 1; a liveness check bound to the route on 1; settings particular to one product on every family (string tags, a network context, an advertised scope, a source address or match, a pinned uplink or VLAN, DHCP data held on the route); and a field the driver's sources do not name.
**Trigger to act:** for the base fields, a proposal of its own before 0.14.0 (design notes below); for the product-specific settings, a test on a device that holds one, after 0.14.0.
**Out of scope right now because:** a read that reported such an entry without the setting would look complete and is not, and a write that carried it unreported would keep what no read shows; 0.14.0 states the raise instead.
**Design notes (when picked up):**
- Base fields, in a proposal of their own before 0.14.0, for the router set: an entry switched off (its administrative state) and the numeric route tag, each an optional field of `StaticRoute` (a defaulted field, rung 3), `None` where the family holds no such setting or none is configured, never "not read"; a family without the setting refuses a value other than `None` per value. The second ranking and the weight (no single meaning on the cited pages), the route kept when its interface goes down and the liveness binding (their meanings differ between families) are not in it and keep raising.
- Product-specific settings, after 0.14.0: a white-box method on the static-routes capability whose definition carries the family's further fields (`packages/testprotocols/LEVELS.md`), not a wider record; until a family's extension exists its base read raises over such a setting, as above.
**Cross-references:** `static_routes.py` (`list_static_routes`, `add_static_route`, `remove_static_route`), `models/sdwan_appliance.py` (`StaticRoute`); the 2026-12-09 `StaticRoute` entry and the 2026-12-13 refusals entry, P2 (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P2.

**Update (2026-12-17, the static-route base fields proposal, P1 and P2):** the base fields are done for the router set (`docs/proposals/2026-12-17-static-route-base-fields.md`): `StaticRoute.tag` (`int | None = None`, the numeric route tag) and `StaticRoute.enabled` (`bool = True`, the entry's administrative state). "A numeric route tag" (6 router families) and "an entry switched off while kept in the configuration" (4 router families) have left the router list above; they stay in the switch and appliance lists, with a pointer to the 2026-12-17 entry below. The design note above is met with one difference: the administrative state is `enabled: bool = True`, not an optional field, since "enabled" is a true statement on a family without the setting. Some forms of the tag and the switch-off still raise on router families, under rule (d) and rule (b) of that proposal: a second tag, a tag with a type qualifier and a backup tag (2 families); a tag or a switch-off held above the route (1 family); and a switched-off statement of another kind inside the route. Two new raises. First, on the 1 router family whose reference prints no default for the administrative state, the list read raises over every entry that prints no state and a write of its key is refused per value, until device check 5 of that proposal is made or a cited page of the family's documentation states the default; then an entry at the default reads the value the default gives. Second, on 1 router family and 1 switch family, the list read raises over the routes of a static block where an applied configuration group holds static-route statements, or where the driver cannot tell what an applied group holds (a group applied inside a group; an applied name that matches no held group), and a write of an affected key or into that block is refused per value; before, such routes were read without the group's statements. The way out is group expansion in the reference drivers (after 0.14.0; the 2026-12-17 configuration-groups entry below), or device check 7 of that proposal on the router family. The rest of the entry stands: the other base-field candidates and the product-specific settings keep raising.

**Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P2, P4 and P7):** the blanket raise is dropped. An entry that holds one of the settings above is reported with the fields the record has, the driver's docstring names the setting, and a write that keeps the entry keeps it. The raise stays only where a reported field would be false: a second ranking or a per-route preference beside the distance, a health check the record cannot name (`probe=None` would say there is none), and the tag forms and the two interim raises of the update above. A write of such a key raises the same no-acknowledgement error instead of a per-value refusal, and `remove_static_route` is sent. The list by kind stays as input for new fields: which of them the record should state is decided by the visibility review before 0.14.0, and the product-specific ones go to a family's extension as the design note says.

**Update (2026-12-26, `docs/proposals/2026-12-25-router-and-switch-records.md`, P8):** a route that discards traffic, and whether the device tells the sender, are fields now (`StaticRoute.discard`, `discard_notice`), so neither belongs to the settings above.

---

## 2026-12-15 — `NatRules`: a NAT zone binding the marks pair cannot state [priority: low]

**Signal:** the maintainer's decision of 2026-12-15. Where a family holds a NAT-relevant per-interface or per-uplink setting that `NatRules.get_nat_interface_marks` / `set_nat_interface_marks` or `get_one_to_one_uplink_states` / `set_one_to_one_uplink_enabled` cannot state, the pair is refused (`NotSupportedError`), not `None`: a `None` would state that the family holds no such setting. On 1 of the 5 appliance families an interface is bound to a NAT zone, an object of its own that NAT policy rules match on, in place of an inside or outside mark; the marks pair is refused there.
**Trigger to act:** a test that needs to set or restore an interface's NAT zone.
**Out of scope right now because:** the setting is neither an inside or outside mark nor a per-uplink 1:1 switch, so neither pair can state it, and reporting the pair without it would hide state a NAT test depends on.
**Design notes (when picked up):**
- A candidate for product-specific state: a white-box method of the family's own after 0.14.0, not a wider mark record.
**Cross-references:** `nat_rules.py` (`get_nat_interface_marks`, `set_nat_interface_marks`, `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled`, `get_uplink_translation`); the other 2026-12-15 `NatRules` entries and the 2026-12-13 refusals entry, P14 (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P14.

---

## 2026-12-15 — `NatRules`: a per-VLAN, per-uplink NAT exception the marks pair cannot state [priority: low]

**Signal:** the maintainer's decision of 2026-12-15 (the rule as in the zone-binding entry above: the pair is refused, not `None`). On 1 of the 5 appliance families a VLAN holds an override that switches NAT off for one uplink, which no VLAN read reports; the marks pair is refused there.
**Trigger to act:** a test that needs to set or restore such an exception.
**Out of scope right now because:** the setting is neither an inside or outside mark nor a per-uplink 1:1 switch, so neither pair can state it, and reporting the pair without it would hide state a NAT test depends on.
**Design notes (when picked up):**
- Product-specific: a white-box method of the family's own, not a wider mark record.
**Cross-references:** `nat_rules.py` (`get_nat_interface_marks`, `set_nat_interface_marks`, `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled`, `get_uplink_translation`); the other 2026-12-15 `NatRules` entries and the 2026-12-13 refusals entry, P14 (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P14.

---

## 2026-12-15 — `NatRules`: an uplink translation switch that may also govern the 1:1 mappings [priority: low]

**Signal:** the maintainer's decision of 2026-12-15 (the rule as in the zone-binding entry above). On 2 of the 5 appliance families the per-uplink switch `get_uplink_translation` reads and writes may also stop the 1:1 mappings on that uplink; no page says whether it does. The 1:1-uplink pair is refused there, and on 1 of them the marks pair too (its per-interface switch is NAT-relevant state the marks cannot state).
**Trigger to act:** a page of the family stating whether the switch also stops the 1:1 mappings: if it says it does not, the 1:1-uplink pair reads `None` there, an established absence.
**Out of scope right now because:** the setting is neither an inside or outside mark nor a per-uplink 1:1 switch, so neither pair can state it, and reporting the pair without it would hide state a NAT test depends on.
**Design notes (when picked up):**
- None beyond the page; the pair's shape stays.
**Cross-references:** `nat_rules.py` (`get_nat_interface_marks`, `set_nat_interface_marks`, `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled`, `get_uplink_translation`); the other 2026-12-15 `NatRules` entries and the 2026-12-13 refusals entry, P14 (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P14.

---

## 2026-12-15 — `NatRules`: a line sharing another interface's NAT settings [priority: low]

**Signal:** the maintainer's decision of 2026-12-15 (the rule as in the zone-binding entry above). On 1 of the 8 router families an interface can hold no NAT configuration of its own and be translated with the settings of another, named interface. The marks pair is refused there, on every device of the family, since it is not established that the family holds no inside or outside mark.
**Trigger to act:** a test that needs such a line, or a second family that holds one.
**Out of scope right now because:** the setting is neither an inside or outside mark nor a per-uplink 1:1 switch, so neither pair can state it, and reporting the pair without it would hide state a NAT test depends on.
**Design notes (when picked up):**
- The line names another interface: a record of its own (interface, source interface), should a second family hold it.
**Cross-references:** `nat_rules.py` (`get_nat_interface_marks`, `set_nat_interface_marks`, `get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled`, `get_uplink_translation`); the other 2026-12-15 `NatRules` entries and the 2026-12-13 refusals entry, P14 (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P14.

---

## 2026-12-15 — `FirewallZones`: a device-wide firewall level the zone firewall switch cannot state [priority: low]

**Signal:** the maintainer's decision of 2026-12-15. On 2 of the 5 CPE gateway families the device's firewall holds a device-wide level of several values (a high, a low, an advanced or policy level, on 1 also an off value), set beside the zones. `FirewallZones.get_zone_firewall_enabled` / `set_zone_firewall_enabled` are a boolean switch, and a level is not a switch: a write of `True` cannot say which level. So the pair is not built on a level. On 1 of the 2 the family's own data-model definition shows a boolean firewall enable beside the level: the pair reads and writes that boolean, and the level is a setting it cannot state (stated with the driver). On the other the definition shows no such boolean, and the pair is refused (`NotSupportedError`). No router family shows such a level.
**Trigger to act:** a test that needs to set or restore the firewall level; the white-box work after 0.14.0.
**Out of scope right now because:** a level has no single meaning across the families that hold one (their sets of values differ), and mapping it to `True` / `False` would make a read that cannot be written back as found.
**Design notes (when picked up):**
- A product-specific method of the family's own, carrying the level with its own values, after 0.14.0; not a widening of the boolean pair.
- Where the level holds an off value, whether that value and the boolean pair can both be held needs the family's definition.
**Cross-references:** `firewall_zones.py` (`get_zone_firewall_enabled`, `set_zone_firewall_enabled`); the 2026-12-13 refusals entry, P5, and the 2026-12-13 archetype-passes entry, CPE gateway pass (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P5.

---

## 2026-12-15 — `AccessLists`: a file-transfer service on SSH filtered by a list of its own [priority: low]

**Signal:** the maintainer's decision of 2026-12-15. On 1 of the 8 router families the file-transfer service that rides on SSH (`ManagementService` counts SCP and SFTP as SSH) is a service of its own, off by default, with a filter slot of its own beside the SSH slot. `ManagementBinding(service=ManagementService.SSH)` names the SSH slot alone: `AccessLists.get_bound_list`, `set_bound_list` and `set_acl` read and write that slot only, and never the file-transfer slot. A list bound there by another hand stays untouched, and no read reports it, so a test that filters SSH cannot see a further narrowing of file-transfer access. That the SSH list, applied when a connection opens, also covers the file-transfer sessions is the family's driver's `unverified:` claim, a device check.
**Trigger to act:** a test that needs to filter or restore file-transfer access over SSH on such a family, or a second family with a separate file-transfer filter slot.
**Out of scope right now because:** `ManagementService` has no file-transfer member beside SSH, and adding one is a modelling change with its own evidence; until then the slot is outside the contract's reach and no write of the contract changes it.
**Design notes (when picked up):**
- A file-transfer service of its own in `ManagementService` (a request and its read), after 0.14.0, with the work on what a read leaves out.
**Cross-references:** `access_lists.py` (`get_bound_list`, `set_bound_list`, `set_acl`), `models/switch.py` (`ManagementService`, `ManagementBinding`); the 2026-12-13 refusals entry, P13 (this file); `docs/proposals/2026-12-11-reversible-writes.md`, P13.

---

## 2026-12-17 — `StaticRoute.tag` and `enabled`: the switch and appliance families [priority: medium]

**Signal:** the two base fields are implemented in full on the 8 router families. On the 6 routing-switch families that implement `StaticRoutes` and the 5 appliance families, a write of a tag or of `enabled=False` is refused per value, and a held numeric tag (4 switch families) or switched-off entry (2 switch, 2 appliance families) makes `list_static_routes` raise naming the entry and the setting, as before the fields existed. On 1 switch family the read also raises where it did not before: over the routes below a default tag held above the route, and over the routes of a static block where an applied configuration group holds static-route statements or where the driver cannot tell what an applied group holds, a write of an affected key or into that block refused per value (the 2026-12-15 entry above, its update). On the 2 router families that hold no numeric tag and the 4 that hold no switch for an entry, the refusal is a documented unsupported case and stays.
**Trigger to act:** the switch pass and the appliance pass after 0.14.0, or a test on a switch or appliance that holds a tagged or switched-off route.
**Out of scope right now because:** the refusal and the raise report nothing false, and the passes need facts no cited page gives yet (an update of a held next-hop object's tag on 1 switch family; the default of the state on 1 appliance family; the next hop's schema on 1 appliance family).
**Design notes (when picked up):** no contract change: each driver implements the fields under the rules of the proposal. String labels on a route (1 appliance family) are not the numeric tag and go to that family's white-box extension. Reporting the effective value of a setting held above the route is a driver change on the families that have one.
**Cross-references:** `models/sdwan_appliance.py` (`StaticRoute`), `static_routes.py`; the 2026-12-15 `StaticRoute` entry (this file); `docs/proposals/2026-12-17-static-route-base-fields.md`.

**Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P7):** where the signal says that a write of an entry the read raises over is refused per value, it raises the same no-acknowledgement error.

**Update (2026-12-20, the own-state proposal, P2):** the `enabled` half is done on every set. A switched-off entry is reported and written on the 2 routing-switch and the 2 appliance families that hold the form, where the read raised and the write was refused; the removal refusal over a switched-off entry goes on 1 routing-switch and 1 appliance family. A family without the form reads `True` and refuses `False` per value (4 routing-switch and 2 appliance families; 1 more appliance family until a page shows its form). No block above the route plays a part in the entry's `enabled` any more: the raise and the refusal over a switched-off block go, and a record whose route statement or own next-hop statement is switched off reads `False`. The tag half stands as written: the interim on the switch and appliance families, and a tag held above the route, keep raising.

---

## 2026-12-17 — configuration groups not expanded by the reads of 3 reference families [priority: medium]

**Signal:** the static-route base fields `feat:` PR (PR #128). On 1 router family and 2 switch families, the operating system can apply configuration groups whose statements the device merges into the configuration; the reference drivers' reads of the members they implement read the configuration as written and do not expand applied groups. A read of a member whose statements an applied group holds can then look complete when it is not ("Visibility", `docs/proposals/README.md`, question 12). That PR covers the static-route blocks only: on 1 router family and 1 switch family `list_static_routes` raises where an applied group holds static-route statements or where the driver cannot tell what an applied group holds (the 2026-12-15 `StaticRoute` entry, its update). The reads of the other members on those families (interfaces, VLANs, routing protocols, filters, among others) are unchanged.
**Trigger to act:** after 0.14.0, the work on why a read leaves objects out; or a test on such a family whose device applies groups to a member it reads.
**Out of scope right now because:** expansion touches the read of every member those drivers implement and needs the family's merge rules for each; before 0.14.0 only the static-route raise is added, since that block is what the base fields' reads would otherwise report incompletely.
**Design notes (when picked up):**
- A driver change, no contract change: a read reports the configuration the device applies, an applied group's statements included, or raises naming the group where it cannot tell what the group holds.
**Cross-references:** `static_routes.py` (`list_static_routes`); the 2026-12-15 `StaticRoute` entry and the 2026-12-17 `StaticRoute.tag` and `enabled` entry (this file); `docs/proposals/2026-12-17-static-route-base-fields.md` (device check 7).

---

## 2026-12-20 — own state: states left without a member [priority: low]

**Signal:** the own-state proposal (`docs/proposals/2026-12-18-own-state-per-object.md`, "Out of scope" and each item's "Out of this item"; its `feat!:` PR, PR #132). Where at least two reviewed families document an object's own switch, the record has a field for it (P2 to P18). Below that bar a state stays plugin-local: the contract has no member or field, a driver states the state it reads where it can, and a family's read keeps raising over what it cannot state (the 2026-12-13 refusals entry, this file). The states below have no member or field, each with the count the proposal gives.
- **Routing and VPN (P2, P3, P4, P6, P7, P8):** an address row's own switch on 1 router family (held switched off, the read raises naming it and a write that would change it is refused per value: `docs/archetypes/README.md`, "Own state" and "Ambiguous object"); a device-wide switch-off of every physical interface on 1 family; a diagnostics override of the configured state on 1 family; an instance whose switch-off moves its interfaces elsewhere on 1 family (a question of instance membership, not of state); an advertisement object held switched off on 1 family (the read raises naming it and a write that would change it is refused per value, as for the address row) and an IKE gateway held but not applied on 1 operating system; a stop or activation held on a peer group or template, or on the process (the process-wide stop of every session on 1 family; the process-level default that decides whether new neighbours are activated on 2); an advertised network held switched off on 2 families, through general configuration mechanisms; an OSPF area's own record (the area's switch is a list of areas on `OspfConfig`, `areas` stays `list[str]`; no record per area); a device-wide switch for IPv4 routing that OSPF requires on 1 family; a virtual address held switched off on its own on 1 family, whose read keeps raising over it; a tracked object that puts a redundancy group into its initial state on 2 families of 1 operating system (operational); a statement above the group kept without being applied on 1 operating system.
- **Probes and flow export (P9):** the device-wide probe client and the device-wide flow service, 2 families each; removing an interface from the export (the only "off" form on 3 families) is a removal, not a held state.
- **Filters, firewalls, NAT, shaping (P10 to P13):** a switch on a whole access list (1 operating system, 2 families, and the management filter state of 1 router family) and a switch on the statement that binds a list (1 operating system, 2 families, and 1 router family whose binding is a jump rule with its own switch), whose reads keep raising over them, naming them; the operational "not in use" flag of 1 router family; a rule's four-valued status on 1 gateway family; the chain switch and active level of 1 family and the levels of 1 more (not switches); a device-wide connection-tracking setting on 1 family; the L7 rule's switch on 1 appliance family; a per-entry operational field for "on, but not taking effect" (page-level on 1 family, driver-cited on 1 more); a NAT pool or rule set switched off on 1 operating system and a device-wide NAT mode on 1 operating system (2 families); a group switch over default rules the read does not report on 1 appliance family; an operational "invalid" flag of 1 router family, whose read keeps raising over it; the binding statement of a policy held off by the keep-and-skip mechanism of 1 operating system. A schedule on a policy, a rule or a block is a setting of its own ("Read and write reach"), outside this entry.
- **DHCP, management servers, ports, uplinks (P14 to P17):** the own switch of a DHCP reservation (4 families) and of a DHCP option (2 families), a candidate for an item of its own; the switch of a reserved range (1 family) and a lease lock on a global pool (1 family); the routing-instance switch that no DHCP member reads (it plays no part in `set_interface_dhcp`, which no longer refuses a write for an interface in such an instance); a switch per AAA protocol over every server of it (1 router family); a device-wide switch over every physical port (1 family); an aggregate whose switch-off downs its members (2 families); the meaning of `StpPortState.DISABLED`, which waits for the families' pages; the second appliance form on the management interface (1 family); a connection's persistence (runtime-only on 1 family).
- **Wi-Fi and CPE gateway (P18):** a device switch above every mapping protocol (2 families); a DNS upstream's own switch (1 family); the radio switch a BSS shares (1 family); a WPS read from a session word (1 family).
- **Members the items decline to add:** a binding read for `TrafficShaping` (which policy an uplink binds: held on 5 of 8 router families, driver-cited, 2 of 3 trigger families, not established on the third and on the appliance families).
- **Two per-method unsupported cases:** on the router set, the NTP client's switch pair (`NtpConfig.get_ntp_enabled`, `set_ntp_enabled`) on the 2 router trigger families whose cited pages neither show the switch nor establish its absence: both members raise (`NotSupportedError`) there until a page or a device check settles it (the proposal's device checks, P15); on the CPE gateway set, `PortLink.set_port_enabled` on the 1 family whose stored switch form is not established (4 of 5 implement it).
**Update (2026-12-22, the proposal's round 2, P11, P17, P18):** the zone's and the pair's writes and the rule's switch in place are members now: `FirewallZones.set_zone_enabled`, the `enabled` keyword of `FirewallZones.set_forwarding` and `PacketFilter.set_rule_enabled` (no state field stays read-only); so is the write of the BSS's second switch, `WifiBss.set_access_point_enabled` (P18). The appliance uplink switch is no longer staged: `SdwanApplianceDevice` composes `wan_admin` (P17; `SPLITS.md`, the 2026-06-12 entry, its note of 2026-12-22). They left this entry.
**Update (2026-12-26, `docs/proposals/2026-12-25-router-and-switch-records.md`, P7):** so did the own switch of a DHCP reservation and of a DHCP option: `DhcpReservation.enabled` and `DhcpOption.enabled`.
**Update (2026-12-25, `docs/proposals/2026-12-24-driver-rules.md`, P7):** where a bullet says that a write over an object its read raises over is refused per value, the write raises the same no-acknowledgement error.
**Update (2026-12-27, `docs/proposals/2026-12-25-syslog-transport.md`, P3):** so did the device-wide logging switch: `SyslogConfig.get_syslog_enabled` and `set_syslog_enabled` (their own entry of that date, this file).
**Trigger to act:** per bullet. The generic trigger of the proposal: a second reviewed family that documents the form (or, for a state field, the form on at least two reviewed families), a test that needs it with the tier bar met, or the page or device check a bullet names. For the device switch above the mapping protocols: a second trigger family holds it.
**Out of scope right now because:** each is below the bar the proposal applies (a state field needs two reviewed families that document the form; a member needs the core threshold or a tier), or it is another object's setting, which plays no part in the member that reads or writes the object. Promoting a single-family form would put one family's mechanism into the public contract.
**Design notes (when picked up):**
- A state of an object the contract holds a record for: a defaulted field on the record (rung 3), keyword-only, the on value as the default, read on every family (`True` where the family has no switch), `False` refused per value where it cannot be held.
- A state of an object the contract has no record for: a new member through the placement ladder, with its own proposal; never a field that combines one object's state with another's.
- The one-family forms stay in the family's plugin as white-box extensions (`packages/testprotocols/LEVELS.md`) until the trigger.
**Cross-references:** `docs/proposals/2026-12-18-own-state-per-object.md` ("Out of scope", "Out of this item" of P2 to P18, "Device checks"); `docs/archetypes/README.md` ("Own state", "Kinds of state"); `SPLITS.md`, 2026-06-12 (`WanLinkAdmin`, reversed for the appliance on 2026-12-22); the 2026-12-13 refusals entry and the 2026-12-17 `StaticRoute` entries (this file).

---

## 2026-12-25 — settings two functions reach: one function per setting [closed 2026-12-27]

**Signal:** `docs/proposals/2026-12-24-driver-rules.md`, P5. Two members of the contract write one device setting, on the families that hold it once. Neither is refused over the other: both are sent, both reads agree afterwards, and the driver's docstring states the shared place. One writer per setting is the better design (`docs/proposals/README.md`, question 11, *Orthogonal*), and a refusal in a driver does not give a setting one writer. The settings, each with the functions that reach it:
- **A router ID BGP and OSPF read as one device setting: closed (2026-12-26).** `Bgp.set_device_router_id` is its one writer and `Bgp.get_device_router_id` its one read; on a family whose protocols hold no router ID of their own, the protocol members read none and refuse a value (`docs/proposals/2026-12-25-routing-processes.md`, P5).
- **An overlay advertisement whose list BGP advertises from:** `SiteToSiteVpn.set_vpn_config` (`VpnSubnet.advertise`) and `Bgp.set_bgp_config` (`BgpConfig.advertised_networks`).
- **The login order and the server order:** `OperatorLogin.set_login_order` and `AaaClient.set_server_order`.
- **The accounting port of a server and the login-accounting switch:** `AaaClient.add_server` and `update_server` (`acct_port`), and `OperatorLogin.set_accounting`, on a family whose login accounting is one switch for every server.
- **A port's administrative state:** `PortLink.set_port_enabled`, `SwitchPorts.set_port` (`SwitchPort.enabled`) and `RoutedInterfaces.set_interface` (`RoutedInterface.enabled`).
- **An overlay tunnel's administrative state:** `RoutedInterfaces.set_interface` and `SiteToSiteVpn.set_vpn_config` (`SiteToSiteVpnConfig.enabled`).
- **Outbound translation:** `FirewallZones.set_zone_defaults` (*masquerade*), and `NatRules.set_outbound_rules` or `NatRules.set_uplink_translation`.
- **A static-route field the device keeps per route:** `StaticRoutes.add_static_route` on each next hop of the route (`name`, `distance`, `tag`, `enabled`): one function, several records.
**Update (2026-12-27): closed, both functions kept in every open row.** The maintainer decided each row in the contract review before 0.14.0. No member or field changes; the texts of two rows were wrong and are corrected. The reasons that hold for the first four rows below: both functions are sent and both reads agree, the driver's docstring says so, and dropping one of the two takes a lever or a read from the families that hold two settings there.
- **Overlay advertisement and BGP networks:** the two functions ask different questions (which local networks the overlay offers, which networks BGP originates), and on most reviewed families they are two objects. Without `VpnSubnet.advertise`, 3 of the 5 appliance families lose their only lever.
- **Login order and server order:** they are one device list on 1 of the 8 reviewed router families only, and on 2 of the 8 the server order is the only way to say which RADIUS server is asked first.
- **A port's state:** the three functions name different objects, a link, a switch port and a routed interface. They are one setting only on a routed port.
- **An overlay tunnel's state:** the overlay switch acts on every tunnel of the participation, the interface switch on one.
- **A static-route field held per route:** one function, not two. The effect on the sibling next hops is the device's, is stated, and is what the read then shows.
- **The accounting port and the login-accounting switch:** two settings, not one. `acct_port` is the port the device holds for the server, also while accounting is off; whether operator sessions are accounted is read by `OperatorLogin.get_accounting`.
- **Outbound translation:** two settings, not one. No reviewed family holds one setting that both functions reach: a zone's *masquerade* is read by `FirewallZones.get_zone_defaults`, and `NatRules.get_outbound_rules` leaves it out. The sentence that both reads agree afterwards is removed from the three docstrings.
**Update (2027-01-02, the router-settings proposal): a new row, both functions kept.** The maintainer decided two things (`docs/proposals/2027-01-02-router-settings.md`, "Decisions of the maintainer", 2 and 3). One member for one device object is preferred, not required: several members may address the values of one object where that makes them more portable, with as little overlap as possible, preferably none. And one overlap stays:
- **The description of an interface:** `RoutedInterfaces.set_interface` (`RoutedInterface.description`) and, on some families, `SwitchPorts.set_port` (`SwitchPort.description`) for a routed port, or `LinkAggregation` (`LinkAggregationGroup.name`) for an aggregate. Each member reads and writes the text, and the docstrings say so. A field that only reads there would refuse on one interface what it writes on another.
What follows is the entry's original text, of 2026-12-25.
**Trigger to act:** the contract review before the 0.14.0 release, which must decide each row: a pair can be merged without a deprecation period only while it is unreleased.
**Out of scope right now because:** giving a setting one function changes members, which is a contract change of its own with its own proposal; the rule above keeps every write possible and every read true until then.
**Design notes (when picked up):**
- Decide per row: one function for the setting, with the other member's field dropped or read only, or both kept with the reason stated. Count first on how many reviewed families the setting is held once.
- `PortLink`, `AaaClient.set_server_order`, `OperatorLogin` and the `NatRules` outbound pairs are new in 0.14.0; `SwitchPorts.set_port`, `set_interface`, `set_zone_defaults`, `set_bgp_config` and `set_vpn_config` are released, so a released field dropped there takes a period (`RoutedInterface.enabled`, `SiteToSiteVpnConfig.enabled`, `StaticRoute.tag` and `enabled` are new).
**Cross-references:** `bgp.py`, `ospf.py`, `site_to_site_vpn.py`, `operator_login.py`, `aaa_client.py`, `port_link.py`, `switch_ports.py`, `routed_interfaces.py`, `firewall_zones.py`, `nat_rules.py`, `static_routes.py`; `docs/archetypes/README.md` ("Shared-object scope"); `docs/architecture/managed-router-protocol-design.md` (2026-12-25 delta).

---

## 2026-12-26 — an order across two rule lists that share one device list [priority: medium]

**Signal:** `docs/proposals/2026-12-24-driver-rules.md`, "Design delta (2026-12-25)", P3 (placement), accepted by the maintainer on 2026-12-26. On 2 reviewed families the outbound firewall rules, the application rules and, on 1 of them, the URL patterns are rules of one device list in which the first match decides. The contract writes them through `L3Firewall.set_outbound_rules`, `L7Firewall.set_rules` and `ContentFiltering.set_url_patterns`. Each call states the order inside its own list and none states an order across them, so the driver puts a block of either list ahead of an allow of the other ("Matched by key", `docs/archetypes/README.md`), and no read shows the place of a rule of one list among those of another. A test that wants, say, an address rule that allows ahead of an application rule that blocks the same traffic cannot ask for it. The same holds for a rule of each list that blocks the same traffic, one with `DENY` and one with `REJECT` (or a `BLOCK` URL pattern beside a rule that rejects): the traffic is blocked, and no call says whether the sender gets an answer. Overlapping entries inside one list can be tested in any order: that order is never changed. *Update 2026-12-26* (`docs/proposals/2026-12-25-filter-and-nat-rules.md`, P1): the same holds on the 2 router families with one rule table, for the rules of an interface (`AccessLists.set_acl`) beside the rules between two zones (`FirewallZones.set_forwarding`). *Update 2026-12-27*: there a read does show the order, `AccessLists.get_rule_table`; a caller still cannot choose it. On the appliance families too (`docs/proposals/2026-12-27-every-rule-shown.md`, P4): `L3Firewall.get_rule_table` returns the rules of the device's one table in the order in which they decide.
**Trigger to act:** a test that needs a chosen order across two of these lists.
**Out of scope right now because:** no such test exists yet, and only a change of the contract can give a caller this order.
**Design notes (when picked up):**
- State the order in the contract, never through the order of the calls: the result would then depend on earlier calls, and no read would show it.
- The read must report the same order, so that what was written reads back.
**Cross-references:** `l3_firewall.py`, `l7_firewall.py`, `content_filtering.py`, `access_lists.py`, `firewall_zones.py`; `docs/archetypes/README.md` ("Matched by key"); `docs/proposals/README.md` (question 12, *One device list*).

---

## 2026-12-26 — rules without the driver's mark that no function reports [priority: high]

**Signal:** `docs/proposals/2026-12-24-driver-rules.md`, "Design delta (2026-12-25)", P4 item 5. In some device lists a driver recognises the rules of a function by a mark it writes or by the name of the container it writes them into, because the rule's content does not show which function it belongs to. A rule another hand wrote there is reported by no function, and the driver's docstring says so. These lists are the one exception to "every rule is visible in exactly one place" (`docs/archetypes/README.md`, "Read and write reach"):
- `SiteToSiteVpn.get_policy_routes`, which returns such entries since 2026-12-27, is refused as "not read yet" on 2 families, so an entry of another hand that lets traffic past a tunnel is reported by no function there: on 1 router family the terms of a firewall filter another hand wrote that send a flow to a routing instance; on 1 appliance family a traffic policy of another name.
- `TrafficShaping`, `SdwanPolicyManager` and the exclusions, and `L3Firewall` and `L7Firewall` where the controller's release is below 20.15, on 1 appliance family: a rule in a policy container of another name, since nothing in the container tells its direction or function. From that release on `L3Firewall.get_rule_table` returns the firewall rules, each with the name of its policy (`docs/proposals/2026-12-27-every-rule-shown.md`, P5).
**Update 2026-12-26:** the same proposal ends two lists this entry named: the outbound NAT rules (P5) and the access lists of the 2 router families with one rule table (P1). Both reads now report every rule that belongs to their list, whoever made it.
**Update 2026-12-27 (closed for the rules between two interfaces):** `AccessLists.get_acl` leaves such a rule to `list_forwarding`, and on these 2 families some were reported by neither: on the 1 named for `FirewallZones`, a rule the driver did not write, and on the other, a rule between two interfaces that are not both zones. `AccessLists.get_rule_table` returns every rule of the device's rule table that can match a binding's traffic, these included, whoever made it. It has no write: no member removes such a rule.
**Update 2026-12-27 (`docs/proposals/2026-12-27-every-rule-shown.md`):** four more lines are closed. `NatRules.get_port_forwarding_rules` reports a rule that sends traffic to the device itself (`PortForwardRule.lan_ip` `None`, P2). `SiteToSiteVpn.get_policy_routes` reports every entry that sends a flow around the routing table, except on the 2 families above (P3). `TrafficShaping.get_shaping_rules` reports a mark and its queue whoever wrote them, rules that share one queue with one `limit_group` (P6). `FirewallZones.list_interface_groups` reports every interface group, zone or not (P7).
**Update 2026-12-28 (stages outside the one rule table):** on the same 2 router families the device also has stages outside that table that can decide a binding's traffic, some ahead of it: on 1, a filter ahead of the table, a check of the source address and a bridge's own filter; on the other, a block-list of an interface and policy tables of other kinds; and, for the management binding, the limits on who may reach the device (the addresses a service or a user accepts, the management-access settings). No read reports their rules; the driver's docstring of `AccessLists.get_rule_table` names each stage and the bindings it can decide for (`docs/proposals/2026-12-25-filter-and-nat-rules.md`, "Design delta (2026-12-27, first review of PR #145)"). **Trigger to act on these stages:** a test that needs to see the rules of such a stage.
**Trigger to act:** the next change to the member named, or a test that needs to see another hand's rule there. The maintainer accepted these lists on 2026-12-26 as named, temporary gaps, to be decided one by one. Each is due before 0.14.0 or is stated in its release notes; what misses that release ships as released behaviour, and this entry tracks the follow-up.
**Out of scope right now because:** reporting them changes the record or its key, which a proposal has to carry.
**Cross-references:** `nat_rules.py`, `access_lists.py`, `site_to_site_vpn.py`, `traffic_shaping.py`, `firewall_zones.py`; `docs/archetypes/README.md` ("Read and write reach").

---

## 2026-12-26 — objects that a read leaves out on some families [priority: high]

**Signal:** `docs/proposals/2026-12-24-driver-rules.md`, "Design delta (2026-12-25)", P4. The reading of the 32 reference drivers found these kinds of object that a read leaves out although its docstring promised every one. The record cannot name the object, or the driver reaches only a part of the device. The docstrings now say so, and each driver states it:
- `StaticRoutes.list_static_routes`, on 1 router family: a route of another logical device on the same router. No proposal covers it.
- `ApplianceVlans.list_vlans`, on 1 appliance family, added on 2026-12-27: the single LAN of a network whose VLANs are switched off. The interface does not say whether a DHCP server or a relay runs there, nor its options, so `dhcp_mode` would be a guess. Device check: with VLANs off, set a DHCP option and look for it in every read of the appliance.
- `ApplianceVlans.list_vlans`, on 2 appliance families, added on 2026-12-27: an address on a port itself, which the device holds as an interface and not as a LAN network. No member of the appliance archetype shows it.
- `ProbeConfig.owner`, on 2 router families, added on 2026-12-27: the free text the device calls "owner" is not reported; it is no part of the probe's key. The trigger is a test that needs the text.
- `Ospf` and `Bgp`: the interim on processes ended on 2026-12-26 (`docs/proposals/2026-12-25-routing-processes.md`). A process of another routing instance or OSPF version, or under another number, is listed by `Ospf.list_ospf_processes` and `Bgp.list_bgp_processes` and selected by `vrf` and `version`; so are the neighbours of OSPF version 3. What the two listings still leave out: on 2 families, a process of another virtual device, which the management interface does not show, so that an empty list does not rule one out; on 1 router family and, added on 2026-12-27, 1 switch family, a process of a logical system, which the interface shows and no `vrf` names (the review records of `docs/architecture/managed-router-protocol-design.md` state it too, "2026-12-26 — delta: OSPF and BGP processes are listed and selected"); on 1 switch family, an OSPF version 3 process where the unit does not answer the path the driver asks, which no page shows. Where the list would be empty and the interface shows a process left out, the listing raises. The configuration reads and writes answer for the selected instance of the virtual device the driver manages: a process of another virtual device or logical system is neither reported nor removed, and where the management interface does not show it the driver cannot name it, so neither `None` nor a removal that returns rules one out. A process of another device context is out of the proposal's scope.
**Update 2026-12-27:** the other lines this entry held are closed. By `docs/proposals/2026-12-27-every-rule-shown.md`: the entries of another segment in the rule lists (P1) and a rule between two zones that no list covers (P4). By `docs/proposals/2026-12-27-lan-and-routing-records.md`: a gateway group of a second protocol (P1), the VLANs of another segment (P2), a LAN network without a VLAN id (P3), an advertised network held as a wider filter (P4), an interface whose subnet the configuration does not state (P6) and, on 1 switch family, the OSPF settings of another instance (P7: only other devices of the network can run them; the proposal names the device check). By `docs/proposals/2026-12-27-probes-and-routes-shown.md`: the probes of another owner or without a tag (P1) and the routes of another segment (P3). By `docs/proposals/2026-12-27-servers-channels-bindings.md`: the AAA servers without a name (P1), the port channels without a port (P3), and the syslog destinations of another segment (P4) or with other messages only (P5).
**Trigger to act:** for a process of another device context, a test that addresses one; for the OSPF version 3 process, the page or device check that shows its path; for the rest, the next change to the member named, or a test that needs to see such an object. The maintainer accepted these cases on 2026-12-26 as named, temporary gaps, to be decided one by one. The case of `Ospf` and `Bgp` marked "added on 2026-12-27" was added with PR #143 and accepted on that day on the same terms. Each is due before 0.14.0 or is stated in its release notes.
**Out of scope right now because:** reporting them changes a record or its key, or what a driver's inventory names, which a proposal has to carry.
**Cross-references:** `static_routes.py`, `appliance_vlans.py`, `models/router.py` (`ProbeConfig`), `ospf.py`, `bgp.py`; `docs/archetypes/README.md` ("Read and write reach").

---

## 2026-12-26 — policy rules of several functions in one list that cannot stand side by side [priority: medium]

**Signal:** `docs/proposals/2026-12-24-driver-rules.md`, "Design delta (2026-12-25)", P3 (placement). On 1 reviewed appliance family the steering rules, the tunnel exclusions and the shaping rules are entries of one policy list in which the first match decides. Its documents print one such list per segment, each entry with its match and its action. No call states an order across the three, so the driver refuses a rule that may share traffic with an entry of another of them (`SdwanPolicyManager.set_uplink_selection`, `SiteToSiteVpn.set_vpn_exclusions`, `TrafficShaping.set_shaping_rules`; "Matched by key", `docs/archetypes/README.md`). The missing states on that family:
- a shaping rule by application, application class, host name or DSCP value beside a steering rule or an exclusion made from a plain flow match: no field tells the two apart, so they may share traffic;
- a held overlap (another hand's, say) once a write removed one of the two rules: writing it back is a new rule, and is refused.
The three inbound lists of `NatRules` share one list on the same family. There a rule that overlaps only a part of another list's rule is sent as it falls, since a port forward names no outside address and refusing it would leave no port forward beside a 1:1 rule on one uplink. The driver states this as a deviation; which of the two then takes the traffic is an open device check.
**Trigger to act:** a test that needs steering and application shaping, or an exclusion, together on such a family; for the inbound lists, the result of the device check.
**Out of scope right now because:** only an order stated in the contract can give a caller these states, and no test needs one yet.
**Cross-references:** `sdwan_policy_manager.py`, `site_to_site_vpn.py`, `traffic_shaping.py`, `nat_rules.py`; the entry "an order across two rule lists that share one device list" of 2026-12-26.

---

## 2026-12-26 — `WanModeKind`, `WanIpv6ModeKind`: states a device reports that read `UNKNOWN` [priority: medium]

**Signal:** `docs/proposals/2026-12-15-wan-mode-split.md`, P1, P2 and "Decisions reopened". Rule 1 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`) asks for a member of its own for a state the device does report. By the maintainer's decision of 2026-12-25 four such states read `UNKNOWN` in 0.14.0, a dated exception to that rule. Counts are of the 5 reviewed families of the CPE gateway:
- IPv4 switched off on the connection: 2 families.
- IPv4 carried over IPv6 (DS-Lite): 1 family as a mode word.
- IPv6 in a tunnel: 1 family.
- a DHCPv6 address without a prefix: 1 family.

A second point: a read that gives `WanIpv6ModeKind.DISABLED` does not name the method the switched-off part has. A test that writes a method over such a part and then `DISABLED` has it off again, with the new method.
**Trigger to act:** for the four states, the first change proposal to `WanConnection` after 0.14.0, or a test that must tell one of them from "cannot tell". For the held method, a test that switches such a part on and must put its method back.
**Out of scope right now because:** the maintainer keeps 0.14.0 to the split of the enums; a member added to a result enum later breaks no record and no signature, and the docstrings of both enums name the states until then.
**Design notes (when picked up):**
- Each state is settled by a member of its own in the result enum, and in the request enum where a family can write it; DS-Lite may also need its tunnel endpoint.
- The held method is settled by a field that names it beside `DISABLED`.
- This entry supersedes the DS-Lite lines of the 2026-10-20 entry on `CpeGatewayDevice` (this file).
**Cross-references:** `models/cpe_gateway.py` (`WanModeKind`, `WanIpv6ModeKind`), `wan_connection.py`; `docs/architecture/cpe-gateway-protocol-design.md` (delta of 2026-12-26).

---

## 2026-12-26 — `WanUplinks`: several uplinks on one interface [priority: low]

**Signal:** `docs/proposals/2026-12-15-wan-mode-split.md`, P5. On 1 of the 5 reviewed SD-WAN appliance families an interface can carry several uplinks, each with its own address, next hop, VLAN and key. The naming rule (`testprotocols.wan_uplinks`) now lets each take the device's own key of the uplink. The driver work is open: until it is done, a driver may keep failing the read for such an interface, naming it, and its docstring says so. Open device checks on that family:
- whether its management interface lists a second uplink as a second link on the same interface;
- which of the two keys that management interface gives a link stays the same when the link's configuration is edited;
- whether a link has a switch of its own, beside the one of the interface.
**Trigger to act:** a test bed with an interface that carries several uplinks.
**Out of scope right now because:** the wording had to come before the release, since a name that changes later breaks its users; no test bed has such an interface.
**Design notes (when picked up):**
- An uplink alone on its interface keeps the interface's name.
- A steering rule or a NAT rule that names only the interface is not translatable one to one: a write is refused and a read fails, as the rule states. `WanLinkAdmin` is the exception: the interface's switch is written and acts on all its uplinks.
**Cross-references:** `wan_uplinks.py`, `wan_link_admin.py`, `nat_rules.py`, `models/router.py`; `docs/proposals/README.md` (question 12, "Identity").

---

## 2026-12-26 — `WifiBssConfig`, `WifiStation`: values with two meanings, and values missing for some rows only [priority: medium]

**Signal:** `docs/proposals/2026-12-25-wifi-not-reported.md`, open points 2 and 3 and its first review (note N2). Counts are of the 5 reviewed families of the CPE gateway.
- `WifiBssConfig.vlan_id` and `max_clients`: `None` means "untagged" or "no limit", and on some families also "not reported".
- `WifiBssConfig.radius_server_name`: `None` where the mode is not an Enterprise one, and where the device does not name the server of an Enterprise BSS; `security_mode` tells the two apart.
- `WifiStation.rssi_dbm`: 1 family documents a value for "unknown"; it and the two rates (`tx_rate_mbps`, `rx_rate_mbps`) are missing on 1 other for a station whose driver read failed.
- `bssid`: 3 drivers return `""` where the device shows none.
- `WifiStation.capability_flags`: 4 drivers return an empty list without saying whether the device reports any.
**Trigger to act:** the next change proposal to either record after 0.14.0, or a check that shows a reviewed family reporting no value at all for one of these fields (the first condition of "The no-period exception", `docs/architecture/precise-types-design.md`).
**Out of scope right now because:** a wider type does not separate the two meanings of `None`, and for the other fields no reviewed family is shown to report no value at all, so the exception does not apply.
**Design notes (when picked up):**
- `vlan_id` and `max_clients` need a separate form for "not reported", as `WanUnreported` is for the WAN connection's tag.
**Cross-references:** `models/wifi.py` (`WifiBssConfig`, `WifiStation`), `wifi_bss.py`, `wifi_stations.py`; the 2026-10-05 Wi-Fi entry (this file).

---

## 2026-12-26 — QoS rules bound to a VLAN or a routed interface [priority: low]

**Signal:** `docs/proposals/2026-12-25-router-and-switch-records.md`, P4 and open point 4, accepted by the maintainer on 2026-12-26. `SwitchQos.get_port_rules` returns the rules of every list bound to a port or to the whole switch. A list bound to a VLAN or a routed interface can mark the same traffic, and no member reads it; the driver's docstring says where the family has such lists.
**Trigger to act:** a test that needs to see, or to set, the marking a VLAN or a routed interface applies.
**Out of scope right now because:** such a rule is not the port's, and which one applies depends on the packet, so a read per port could not state it truthfully.
**Design notes (when picked up):**
- A read keyed by the object the list is bound to, with the same `managed` mark, rather than a wider `get_port_rules`.
- A QoS write per port is not included either: no test asks for it yet.
**Cross-references:** `switch_qos.py` (`get_port_rules`, `set_rules`); `models/switch.py` (`PortQosRule`); `docs/architecture/l2-switch-protocol-design.md` (2026-12-26 delta).

---

## 2026-12-26 — `GatewayRedundancy`: IPv6 groups [priority: medium]

**Signal:** `docs/proposals/2026-12-25-router-and-switch-records.md`, P14. All 10 reviewed families of the capability hold IPv6 groups in a form of their own. The key names the address family since 2026-12-27 (`docs/proposals/2026-12-27-lan-and-routing-records.md`, P1). A driver that does not cover the IPv6 groups refuses `IpFamily.V6`, leaves them out and says so.
**Trigger to act:** a test that needs an IPv6 group.
**Out of scope right now because:** what is missing is the driver's part on the 4 families that do not cover them, not the contract.
**Cross-references:** `gateway_redundancy.py`; `models/switch_routing.py` (`RedundancyGroup`); `docs/archetypes/README.md` ("Read and write reach").

---

## 2026-12-26 — saving the running configuration, and a read of unsaved changes [priority: medium]

**Signal:** `docs/proposals/2026-12-25-router-and-switch-records.md`, P15 and "Out of scope". On a family that boots from a saved configuration, `DeviceLifecycle.reset` loses what was written and not saved, and the driver never saves as part of a reset. No member saves the running configuration on request, and no read says whether unsaved changes exist, so a test cannot make a setting outlast a reset, nor see that it will not.
**Trigger to act:** a test that needs a written setting to survive a reset, after 0.14.0.
**Out of scope right now because:** both are new members and need a proposal of their own; `reset` states what happens without them.
**Design notes (when picked up):**
- One member that saves, acknowledged as any write, and one read of whether the running and the saved configuration differ.
- A family with one configuration has nothing to save; what its members answer is to be stated.
- `activate_image` and `rollback_image` save on some families as a side effect, which their drivers state.
**Cross-references:** `device_lifecycle.py` (`reset`, `activate_image`, `rollback_image`, `export_configuration`).

---

## 2026-12-26 — `ReachabilityProbe`: the start and end forms a schedule cannot state [priority: low]

**Signal:** `docs/proposals/2026-12-25-probe-schedule.md`, P1 ("Forms that still raise") and "Out of scope". `ProbeConfig.schedule` states a start now, at a time or on a trigger, a lifetime, a daily repeat and an age-out; `interval_s` `None` states one run. This ended the stopgap of 2026-12-22, by which every start other than "now" raised. The forms that still make `get_probe` raise the no-acknowledgement error, naming the probe, and `set_probe` of that probe raise it too (`list_probes` lists its key), counted over the 8 reviewed router families:
- a start after a delay, on 2: what the device then holds, the delay or the resolved time, is not established, so a round trip is not proven;
- a start at a random moment, on 1, and an end given as a time or as a delay, on 1: below the two-family bar for a field.
`remove_probe` can still take such a probe away. A delay counted from the moment the probe or the device starts (1 family) is no start time: it is not reported, and a write keeps it as held.
**Trigger to act:** a page or a device that shows what is held for a delayed start, or a test that needs one of the forms.
**Out of scope right now because:** a field that cannot be shown to read back would promise a round trip no document supports, and no test needs the one-family forms.
**Design notes (when picked up):** a further `ProbeStart` value and a defaulted field on `ProbeSchedule` add a form without changing a write that exists.
**Cross-references:** `models/router.py` (`ProbeSchedule`, `ProbeStart`, `ProbeConfig`), `reachability_probe.py` (`set_probe`, `get_probe`); `docs/proposals/2026-12-18-own-state-per-object.md` (P9); the 2026-12-20 own-state entry (this file).

---

## 2026-12-26 — `L3Switch`: "OSPF runs with router ID X" on a family with only a device-wide router ID [priority: low]

**Signal:** `docs/proposals/2026-12-25-routing-processes.md`, P5 ("An archetype this leaves without a route"). The archetype `L3Switch` composes `Ospf` and not `Bgp`, which is on `L3SwitchRouted`. On 1 reviewed switch family the protocols hold no router ID of their own; the setting is the device's, written by `Bgp.set_device_router_id`. The missing state, for a test typed to `L3Switch` on that family: "OSPF runs with router ID X". The running ID stays readable by `Ospf.get_ospf_router_id`, where the family prints it.
**Trigger to act:** an archetype that composes `Ospf` without `Bgp`, with a reviewed family whose OSPF falls back to the device-wide setting and a test that needs to write it there, brings the home of the pair back for review.
**Out of scope right now because:** no test needs the state, and the family's reference driver is typed to `L3SwitchRouted`, which reaches it.
**Design notes (when picked up):** move the pair to a home both archetypes compose, or compose `Bgp` on the archetype; never a second writer through `OspfConfig.router_id`.
**Cross-references:** `bgp.py` (`get_device_router_id`, `set_device_router_id`), `ospf.py`, `devices/switch.py`; the 2026-12-13 reversible-writes entry, P7 (this file).

---

## 2026-12-26 — a 1:1 NAT rule that allows a protocol outside `RuleProtocol` [priority: low]

**Signal:** `docs/proposals/2026-12-25-filter-and-nat-rules.md`, P3. A rule record names a protocol that `RuleProtocol` has no member for (GRE, ESP, OSPF, a protocol number) in `unreported_matches`. `NatInboundAllow` has no such field, and a 1:1 rule can hold several allowances, so there is no single rule to put the word on. `NatRules.get_one_to_one_rules` raises over the rule, and the whole list cannot be read while it is held.
**Trigger to act:** a device or a test that holds such an allowance.
**Out of scope right now because:** the proposal records the case and does not decide it; the empty list still removes such a rule.
**Design notes (when picked up):** `unreported_matches` on `NatInboundAllow`, or a protocol number beside `RuleProtocol`, decided for every rule record at once.
**Cross-references:** `models/sdwan_appliance.py` (`NatInboundAllow`, `OneToOneNatRule`), `nat_rules.py`.

---

## 2026-12-26 — a port mapping of a protocol outside `PortMappingProtocol` [priority: low]

**Signal:** `docs/proposals/2026-12-25-filter-and-nat-rules.md`, P3. `PortMappingProtocol` has TCP, UDP and both, and no `ANY`, so a mapping of another protocol has no true value for `PortMapping.protocol`. The read raises over it, and the whole list cannot be read while it is held.
**Trigger to act:** a gateway that holds such a mapping, or a test that needs one.
**Out of scope right now because:** a new member of a released enum changes what every reader of the record has to handle, and no test needs it yet.
**Cross-references:** `models/firewall.py` (`PortMapping`, `PortMappingProtocol`), `firewall.py`.

---

## 2026-12-26 — a shaping rule with a limit of each scope [priority: low]

**Signal:** `docs/proposals/2026-12-25-filter-and-nat-rules.md`, P9. `ShapingRule` holds one limit and one `limit_scope`. On 1 of the 13 reviewed shaping families a rule can hold two: one that all matched traffic shares and one for each client. `TrafficShaping.get_shaping_rules` raises over such a rule, and the whole list cannot be read while it is held.
**Trigger to act:** a test that needs both limits on one rule, or a device found holding them.
**Out of scope right now because:** no test needs both yet.
**Design notes (when picked up):** a second limit field, or a list of limits with a scope each; the first keeps the released field.
**Cross-references:** `models/sdwan_appliance.py` (`ShapingRule`, `LimitScope`), `traffic_shaping.py`.

---

## 2026-12-27 — a shaping rule on a port that takes IPv4 packets only [priority: medium]

**Signal:** `docs/proposals/2026-12-25-filter-and-nat-rules.md`, "Design delta (2026-12-26)", P8. On 7 of the 8 reviewed router families the classifier behind a `PortMatch` is an IPv4 one. The released `PortMatch` says nothing about the address family, so the rule reads as if it took IPv6 packets too. `ShapingRule.unreported_matches` names the address family for a rule on a DSCP value, and the drivers state the loss for a rule on a port. This is one of the exceptions that "Read and write reach" (`docs/archetypes/README.md`) names, and the docstrings of `ShapingRule` and `TrafficShaping.get_shaping_rules` say it.
**Trigger to act:** a test that shapes IPv6 traffic by port, or a device check that shows the classifier takes both.
**Out of scope right now because:** naming the condition would make a released request read back differently on every one of these families, and writing a second classifier for IPv6 is a form no driver cites yet.
**Design notes (when picked up):** write one classifier per address family and read the pair as one rule, as one family's driver does; name the family on a held rule that has one of the two only.
**Cross-references:** `models/sdwan_appliance.py` (`ShapingRule`, `PortMatch`), `traffic_shaping.py`; `docs/archetypes/README.md` ("Read and write reach").

---

## 2026-12-27 — `SyslogConfig`: syslog's own switch, a per-method unsupported case [priority: low]

**Signal:** `docs/proposals/2026-12-25-syslog-transport.md`, P3. `SyslogConfig.get_syslog_enabled` and `set_syslog_enabled` reach the switch above the destinations of *vrf*, one per device on every family but one. Of the 28 reference families that implement the capability, 9 document it: 3 of 8 router, 4 of 11 switch, 1 of 5 appliance and 1 of 4 gateway families (the proposal counts 7; its "Design delta (2026-12-27)" adds 2 switch families). That is below the core threshold on every archetype. On the other 19 no complete reference was read for its absence, so both members raise `NotSupportedError` there.
**Trigger to act:** per family, a complete reference or a device check: one that shows the switch makes the driver implement the pair, one that establishes its absence makes the read return `None`.
**Out of scope right now because:** the refusal reports nothing false, and `SyslogServer.enabled`, the state of one destination, does not depend on it.
**Cross-references:** `syslog_config.py`, `models/syslog.py`; `docs/archetypes/README.md` ("The evidence bar"; "The reference corpus and the `conformance` check"); the 2026-12-20 own-state entry (this file).

---

## 2026-12-27 — `AaaClient.add_server`: a server without a name, or held in another object, cannot be put back [priority: low]

**Signal:** `docs/proposals/2026-12-27-servers-channels-bindings.md`, P1 and maintainer decision 4. `list_servers` reports every server, one without a name (`name=None`) and one that exists only in a named entry or a server group (`held_in`) included, and `remove_server(server_id=)` can remove it. `add_server` requires a name and takes no container, so a test cannot put such a server back. Since 2027-01-01 an order that holds a server without a name is read and written (`ServerById`); what stays open is registering it again after a removal.
**Trigger to act:** a test that has to restore one.
**Out of scope right now because:** no test needs it, and the write needs a form for the container.
**Cross-references:** `aaa_client.py`, `models/radius.py` (`AaaServerConfig`, `AaaContainer`).

---

## 2026-12-27 — `BindingSource`: split into a request enum and a result enum [priority: low]

**Signal:** `docs/proposals/2026-12-27-servers-channels-bindings.md`, P6 and maintainer decision 5. `BindingSource` is both the enum a caller passes (`FirstHopSecurity.set_dai`) and the enum a read returns (`FhsBinding.source`), and it now has `UNKNOWN`, which rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`) keeps out of a request enum. As a request it is a `ValueError`.
**Trigger to act:** the next change to `FirstHopSecurity`, or a source the enum lacks.
**Out of scope right now because:** a second enum changes the released type of `FhsBinding.source`, a rung-5 change with its deprecation period.
**Cross-references:** `first_hop_security.py`, `models/switch.py` (`BindingSource`, `FhsBinding`); the entry on `StpMode` of 2026-12-07.

---

## 2026-12-27 — `TrafficShaping`: a queue for traffic selected by address, with one limit per direction [priority: low]

**Signal:** `docs/proposals/2026-12-27-every-rule-shown.md`, P6. On 1 router family a queue can select its traffic by address, without a packet mark, and hold one limit for each direction. `ShapingRule` holds one limit, so `get_shaping_rules` does not report such a queue; the driver's docstring says so.
**Trigger to act:** a test that has to read or remove such a queue.
**Out of scope right now because:** the record needs a second limit, or a rule per direction, which no other reviewed family asks for.
**Cross-references:** `traffic_shaping.py` (`get_shaping_rules`), `models/sdwan_appliance.py` (`ShapingRule`).

---

## 2026-12-27 — `RoutingRead`: a routing table that does not tell a route's instance [priority: low]

**Signal:** `docs/proposals/2026-12-27-every-rule-shown.md`, P1. `RouteEntry.vrf` `None` is the instance the driver works in by default. On 1 appliance family the routing table names no instance, so every route reads `None`, also one that may belong to another instance: `None` cannot say "not reported" there. The driver's docstring states it.
**Trigger to act:** a test that reads the instance of a route there, or a page or device check (routes in two instances) that shows where the table names it.
**Out of scope right now because:** `RouteEntry.vrf` is a released field, and a new value in it needs a proposal; a guessed instance would be a false fact.
**Design notes (when picked up):** a cannot-tell member beside the name, as `DhcpLease.vrf` has `LeaseVrf.NOT_REPORTED`.
**Cross-references:** `models/wan_edge.py` (`RouteEntry`); `docs/archetypes/README.md` ("One meaning of `vrf`").

---

## 2026-12-27 — `ShapingRule.limit_group`: several records of one device rule that share a limit for each client [priority: low]

**Signal:** `docs/proposals/2026-12-27-every-rule-shown.md`, P6. On 1 appliance family one held rule can match several kinds of traffic and reads as several `ShapingRule` records, one per match. The limit is per client (`LimitScope.CLIENT`), and each client has it once for all of them together. The family has no object that names such a limit, so *limit_group* is refused there, and the records look as if each had a limit of its own. The driver's docstring states it.
**Trigger to act:** a test that measures one client's limit over traffic of two of these matches.
**Out of scope right now because:** *limit_group* is the device's own name of the object that holds the limit, and a name the driver makes up would be a false fact.
**Cross-references:** `models/sdwan_appliance.py` (`ShapingRule`), `traffic_shaping.py`.

---

## 2026-12-27 — `StaticRoute`: a route to a site outside the overlay [priority: medium]

**Signal:** `docs/proposals/2026-12-27-probes-and-routes-shown.md`, P3. On 1 appliance family a static route can lead to a site outside the overlay. The entry names that site and its gateway, and has no next-hop address and no interface of the device, so `StaticRoute` cannot state it. `StaticRoutes.list_static_routes` raises the no-acknowledgement error naming the entry, so the whole list cannot be read while one is held. Writes and removals of other routes are sent and keep it.
**Trigger to act:** a test on a device that holds such a route.
**Out of scope right now because:** the next hop needs a form of its own in the record and in its key, which a proposal has to carry.
**Cross-references:** `static_routes.py` (`list_static_routes`), `models/sdwan_appliance.py` (`StaticRoute`); the 2026-12-09 and 2026-12-15 `StaticRoute` entries (this file).

---

## 2026-12-27 — `PolicyRoute`: a filter's default action that forwards [priority: low]

**Signal:** `docs/proposals/2026-12-27-every-rule-shown.md`, P3. On 1 router family a filter has a default action for traffic none of its entries matches, and that action can forward the flow around the routing table. It is no entry of the filter, and `PolicyRoute` has no field that marks a default, so `SiteToSiteVpn.get_policy_routes` does not list it. The driver's docstring says so.
**Trigger to act:** a test that needs to see such a default action.
**Out of scope right now because:** a record without a match reads as a rule for all traffic, and not as the answer for what nothing else matched.
**Design notes (when picked up):** a mark as `PolicyTableRule.is_default` has it.
**Cross-references:** `site_to_site_vpn.py` (`get_policy_routes`), `models/firewall.py` (`PolicyRoute`, `PolicyTableRule`).

---

## 2026-12-27 — `VpnSubnet`: the subnet names no routing instance [priority: low]

**Signal:** `docs/proposals/2026-12-27-lan-and-routing-records.md`, P2. `VlanConfig.vrf` names the instance of a LAN network and `VpnSubnet`, the subnet a site advertises into the overlay, does not. Two instances may hold one subnet: `SiteToSiteVpn.get_vpn_config` then returns two equal records on a family that keeps its subnets per segment, and nothing tells them apart. For the same reason `testoperations.homing` refuses a VLAN with a *vrf* (`NotSupportedError`) before its first write.
**Trigger to act:** a test that homes a client in a VLAN of another instance, or one that checks the overlay subnets of a site with one subnet in two instances.
**Out of scope right now because:** the field is a change of a released record with its own evidence to collect.
**Cross-references:** `site_to_site_vpn.py`, `models/sdwan_appliance.py` (`VpnSubnet`, `VlanConfig`); `testoperations.homing`.

---

## 2026-12-27 — `Bgp.get_bgp_neighbors`: the session of a neighbour accepted from a range [priority: low]

**Signal:** `docs/proposals/2026-12-27-lan-and-routing-records.md`, P5. `BgpConfig.neighbor_ranges` states the ranges from which the device accepts neighbours that are not configured one by one. `get_bgp_neighbors` lists the configured neighbours only, so no read reports the session of a neighbour accepted from a range.
**Trigger to act:** a test that needs the state of such a session.
**Out of scope right now because:** no test needs it, and the read needs a mark that tells such a neighbour from a configured one.
**Cross-references:** `bgp.py` (`get_bgp_neighbors`), `models/sdwan_appliance.py` (`BgpNeighborRange`).

---

## 2026-12-28 — `SyslogConfig.set_syslog_servers`: one switch family has no form that removes its server [priority: low]

**Signal:** `docs/proposals/2026-12-25-syslog-transport.md`, P1, "Design delta (2026-12-27)". On 1 switch family, the one whose setting holds a single server and names no transport, "no server held" cannot be reached again once a server is held: the empty list over it is refused per value. Source: the family's API reference for the remote-logging setting, which the reference driver cites, describes the server's host and no form that clears it; its request example prints an empty host beside port 0, which the page's own range excludes, so it documents no such form. A first server is written all the same: a named exception to "Undo", *Removals*, by the maintainer's decision of 2026-12-28 (the delta of that date of `docs/architecture/l2-switch-protocol-design.md`).
**Trigger to act:** a page or a device check that shows a form that clears the server, for example an empty or an absent host: the driver then sends it for the empty list, and the exception ends.
**Out of scope right now because:** no form is invented, and a switch-off is never sent in place of a removal. `enabled=False` stops the log, and another server can take the held one's place.
**Cross-references:** `syslog_config.py`, `models/syslog.py`; `docs/archetypes/README.md` ("Undo", *Removals*; "Refusal grounds").

---

## 2026-12-28 — BGP peer groups: the group, its settings and its members [closed 2026-12-29]

**Closed 2026-12-29** by `docs/proposals/2026-12-28-bgp-peer-groups.md`: `BgpConfig.peer_groups` holds the groups, `BgpNeighbor.groups` a neighbour's, and every level states its own settings only.

---

## 2026-12-29 — A whole BGP section that follows a profile [priority: low]

**Signal:** on one reviewed SD-WAN appliance family a site's BGP section can follow a profile of the controller as a whole. The first write through `Bgp.set_bgp_config` cuts the site off from its profile, and this contract has no way back (`docs/proposals/2026-12-28-bgp-peer-groups.md`, "Out of scope").
**Trigger to act:** a consumer test that needs a site to follow its profile again, or a second family that holds a routing section in this way.
**Out of scope right now because:** it is one level above a neighbour and touches more than BGP.
**Cross-references:** `bgp.py` (`Bgp.set_bgp_config`), `models/sdwan_appliance.py` (`BgpConfig`).

---

## 2026-12-28 — `SLAPolicy.min_mos`: one figure can be a different bar on two families [priority: low]

**Signal:** `docs/proposals/2026-12-27-sla-policy-thresholds.md`, P1. The voice-quality score behind the threshold is worked out with a codec the family chooses, and the record does not name it. So one `min_mos` can be a different bar on the 2 appliance families that hold it.
**Trigger to act:** a test that compares one figure, or one failover, across the two families.
**Out of scope right now because:** how a device measures a path is no condition of the policy; the driver's docstring names the codec.
**Cross-references:** `models/wan_edge.py` (`SLAPolicy`, `PathMetrics.mos`), `sdwan_policy_manager.py` (`configure_sla_policy`).

---

## 2026-12-28 — `SLAPolicy`: limits on application measurements, held as a hard and a soft limit [priority: low]

**Signal:** `docs/proposals/2026-12-27-sla-policy-thresholds.md`, P1. On 1 appliance family a policy also limits what the device measures of an application (the failure rate of connections, the round trip, the response time), each as a hard and as a soft limit. No page tells how the two differ, so no field states them: each is a word of `unreported_conditions` with its figure, and a write keeps it.
**Trigger to act:** a page that tells hard from soft, or the device check that shows which of the two the controller's own page stores; and a test that has to set such a limit.
**Out of scope right now because:** a field needs one stated meaning (`docs/archetypes/README.md`, "A condition a test needs has a field").
**Cross-references:** `models/wan_edge.py` (`SLAPolicy.unreported_conditions`).

---

## 2026-12-28 — performance policy rules that no function reports [priority: medium]

**Signal:** `docs/proposals/2026-12-27-sla-policy-thresholds.md`, P2. On 1 appliance family the rule that names an SLA policy is no steering rule. It is a rule of a separate performance policy, with a match, an order and actions of its own, one of which says what happens where no path meets the policy. No function reports these rules. `UplinkSelectionRule.performance_class` and `when_no_path_meets` read `None` there and refuse a value.
**Trigger to act:** a test that has to read or write such a rule, or to see why the device moved the traffic there.
**Out of scope right now because:** joining the action to a steering rule needs a match the driver would have to work out ("Nothing derived"), and a function of its own needs its own evidence.
**Cross-references:** `sdwan_policy_manager.py` (`get_uplink_selection`, `get_sla_policies`), `models/sdwan_appliance.py` (`UplinkSelectionRule`).

---

## 2027-01-01 — `OperatorLogin`: no member writes the setting that decides what follows a refusal [priority: low]

**Signal:** `docs/proposals/2027-01-01-router-state-as-found.md`, P2, and note N7 of its round-2 review. `OperatorLogin.get_login_after_refusal` reads whether a login goes on to the next entry after a server refused the operator. On 1 of the 8 reviewed router families one setting decides it, and no member writes that setting; on the others it is the family's own behaviour, or a word of the order (`LocalAccounts.ALSO_AFTER_REFUSAL`).
**Trigger to act:** a test that has to change the setting, or to put it back after something else changed it.
**Out of scope right now because:** no test asks for it, and one family holds it as a setting.
**Cross-references:** `operator_login.py` (`get_login_after_refusal`, `AfterRefusal`).

---

## 2027-01-01 — `testoperations`: the captures an operation starts by itself give no duration [priority: low]

**Signal:** the implementation of `docs/proposals/2027-01-01-router-state-as-found.md`, P9. `path_placement` and `marking_observation` start their captures through one helper (`testoperations._capture.capture_shared_window`), which calls `PcapCapture.start_capture` without *duration_s*. On 1 of the 8 reviewed router families every capture ends by itself, and a call without a duration is refused per value, so these operations cannot capture on it.
**Trigger to act:** a test that runs one of these operations with a capture point on such a family.
**Out of scope right now because:** the proposal names `tcpdump` only, and a duration for a shared window needs a rule for how much longer than the window the capture runs.
**Design notes (when picked up):**
- The operation knows its window; a duration derived from it with a margin would also end a capture that a stopped test run leaves behind.
**Cross-references:** `testoperations/_capture.py`, `path_placement.py`, `marking_observation.py`; `pcap_capture.py` (`start_capture`).

---

## 2027-01-01 — `DhcpClient`: a release or a renew can be a change of the configuration [priority: medium]

**Signal:** `docs/proposals/2027-01-01-router-state-as-found.md`, P12, row 19, withdrawn for this reason ("Out of scope": the DHCP client's line of an interface). On 1 reviewed router family no command releases or renews a lease: the client is switched off and on again on the interface. After a release, what the client's line held (the host name, the client identifier) is lost, since no record states it, and a renew after a release switches the client on without it.
**Trigger to act:** a test that releases a lease on such a family and has to put the interface back as found.
**Out of scope right now because:** no record states the client's line, and a text that says what a release takes with it needs that record first.
**Design notes (when picked up):**
- A read and a write of the client's line of an interface close it: whether the client is on, its host name and its client identifier.
**Cross-references:** `dhcp_client.py` (`release_dhcp`, `renew_dhcp`, `observe_lease`); `routed_interfaces.py` (`set_interface`, an address taken at run time).

---

## 2027-01-02 — `AaaServerConfig`: the number of retransmissions of a login server [priority: low]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". A family holds how often a request is sent again beside the timeout of a login server. One number has two meanings: 3 is four requests on some families and three on others, and for three families no page says which.
**Trigger to act:** a test that sets or compares the number of requests, and a page or a device check that settles the meaning for those three families.
**Out of scope right now because:** a field needs one meaning, a count that is the same on every family, and it cannot be filled on three of them.
**Design notes (when picked up):**
- State the number of requests sent in all, the first included, and have the driver convert.
**Cross-references:** `models/radius.py` (`AaaServerConfig.timeout_ms`), `aaa_client.py`.

---

## 2027-01-02 — a source, a facility or a timeout held beyond the server's entry [priority: low]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope", and decision 1 of the maintainer. Families hold the source of NTP, syslog or login requests, the syslog facility or the timeout of a login server for the whole device, an instance, a segment, a server group or several services. The fields of `NtpServer`, `SyslogServer` and `AaaServerConfig` state what the server's own entry holds and read `None` there; no member reads the wider setting.
**Trigger to act:** a test that has to read or set such a value, or to put it back.
**Out of scope right now because:** it is a setting of another object, and no test needs it yet.
**Design notes (when picked up):**
- A pair of members of its own, one that reads the setting and one that writes it. It does not overlap with the fields: neither reports nor writes the other's value.
**Cross-references:** `models/switch.py` (`NtpServer`), `models/syslog.py` (`SyslogServer`), `models/radius.py` (`AaaServerConfig`); `docs/archetypes/README.md` ("Shared-object scope").

---

## 2027-01-02 — BGP: a password on the process or on a range of neighbours, a key chain, TCP-AO [priority: low]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". `BgpNeighbor.password` and `BgpPeerGroup.password` state the TCP MD5 secret of a neighbour and of a group. Three families hold one on the whole process, and three on a range of accepted neighbours (`BgpNeighborRange`). A key chain or TCP-AO protects a session in place of the password.
**Trigger to act:** a test that removes a range or the process and puts it back; for a key chain or TCP-AO, a test that needs such a session.
**Out of scope right now because:** no test does; a key chain is an object of its own, with several keys and lifetimes. Until then the driver's docstring names them (`lossy:`).
**Cross-references:** `models/sdwan_appliance.py` (`BgpConfig`, `BgpNeighborRange`, `BgpNeighbor`, `BgpPeerGroup`).

---

## 2027-01-02 — `RoutedInterface`: a second text beside the description [priority: low]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". 2 families hold an alias beside the description of an interface. A removal loses it.
**Trigger to act:** a test that sets it, or that removes the object and needs it back.
**Out of scope right now because:** no test needs it yet; until then the driver's docstring names it (`lossy:`).
**Cross-references:** `models/switch_routing.py` (`RoutedInterface.description`).

---

## 2027-01-02 — `RoutedInterface`: the IPv6 addresses of an interface [priority: medium]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". At least 6 of the 8 router families hold IPv6 addresses on an interface beside the IPv4 ones, and the record has no field for them. A removal loses them.
**Trigger to act:** a test that sets them, or that removes the object and needs them back.
**Out of scope right now because:** no test needs them yet; until then the driver's docstring names them (`lossy:`).
**Cross-references:** `models/switch_routing.py` (`RoutedInterface.ip_address`, `secondary_addresses`); `GAPS.md`, 2026-12-02 (IPv6 in the released address-text fields).

---

## 2027-01-02 — `BgpNeighbor`: communities sent, next-hop-self, stored received routes [priority: medium]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". Three settings of a neighbour have no field: whether communities are sent to it (at least 8 families), next-hop-self (at least 8) and whether the routes received from it are stored (at least 7). A neighbour that is removed and added again comes back without them.
**Trigger to act:** a test that sets one of them, or that removes the object and needs one of them back.
**Out of scope right now because:** no test needs them yet; until then the driver's docstring names them (`lossy:`).
**Design notes (when picked up):**
- Like the other settings of the record: each states what the neighbour holds itself, `None` where it holds none, with a member of `BgpSetting` and the same field on `BgpPeerGroup`.
**Cross-references:** `models/sdwan_appliance.py` (`BgpNeighbor`, `BgpPeerGroup`, `BgpSetting`); the 2026-12-03 entry on timers and multi-hop (this file).

---

## 2027-01-02 — `VpnHub`: the priority of a hub and its multicast entry [priority: low]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". 3 families hold a priority on a hub's entry, and 2 an entry that sends multicast to the hub. A hub that is removed and added again comes back without them.
**Trigger to act:** a test that sets one of them, or that removes the object and needs one of them back.
**Out of scope right now because:** no test needs them yet; until then the driver's docstring names them (`lossy:`).
**Cross-references:** `models/sdwan_appliance.py` (`VpnHub`).

---

## 2027-01-02 — `SiteToSiteVpnWhiteBox.reset_tunnel`: one of two hubs that share an outer address [priority: low]

**Signal:** `docs/proposals/2027-01-02-router-settings.md`, "Out of scope". *name* and *tunnel_address* together identify a hub, and `reset_tunnel` takes a name, so it resets the sessions of every hub that carries the name.
**Trigger to act:** a test that has to reset one of them.
**Out of scope right now because:** no test needs it yet.
**Design notes (when picked up):**
- A selector with the tunnel address, keyword-only, beside *peer*.
**Cross-references:** `site_to_site_vpn.py` (`reset_tunnel`), `models/sdwan_appliance.py` (`VpnHub.tunnel_address`).

---

## 2027-01-02 — `VpnSessionMetrics`: figures per tunnel address [priority: low]

**Signal:** the implementation of `docs/proposals/2027-01-02-router-settings.md`, P5. `VpnPeerStatus.tunnel_address` joined the key of the peer record. A metrics record has no such part, so its figures never resolve it: two sessions that differ only in the tunnel address share one metrics record. The only reference driver that reports them holds no such address.
**Trigger to act:** a family that publishes its path figures per tunnel address.
**Out of scope right now because:** a key part that no family fills would state nothing.
**Design notes (when picked up):**
- A part *tunnel_address* of the key, `None` meaning "not resolved", as for the other parts.
**Cross-references:** `site_to_site_vpn.py` (`get_vpn_session_metrics`, *The join*), `models/sdwan_appliance.py` (`VpnSessionMetrics`).
