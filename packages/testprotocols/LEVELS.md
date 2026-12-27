# White-box extension log

Per the architecture rule: capability protocols ship a mandatory black-box
"sea-level" surface, plus optional `<Capability>WhiteBox(<Capability>, Protocol)`
extensions for deep introspection. White-box extensions land on tracked evidence
(consumer signal, design review). This file records the evidence.

Format per entry:

```
## YYYY-MM-DD — <Capability>WhiteBox seeded / extended

**Signal:** <consumer-or-reviewer-quote-or-summary>
**Methods:** <list of methods added to the WhiteBox extension>
**Black-box impact:** <which methods stayed on the base, which moved out>
**Rationale:** <why these methods are white-box and not black-box>
**Drivers expected to satisfy:** <which substrate/topology can back it>
**Drivers expected NOT to satisfy:** <which substrate/topology cannot>
```

---

## 2026-05-02 — `WifiRadioWhiteBox` seeded; `inject_radar_event` moved out of base

**Signal:** During Task 9 (manual review and acceptance gate of the ABC →
Protocol migration), the reviewer flagged: *"In wifi_radio.py, you have
inject_radar_event(). The docstring admits: 'Drivers without hardware/simulation
support (i.e. all real APs) raise NotImplementedError'. This breaks the
Liskov Substitution Principle. A black-box test operating against the
WifiRadio protocol should not have to try/except a NotImplementedError for
a standard method."*

**Methods:**
- `inject_radar_event(band, channel)` — moved from `WifiRadio` to `WifiRadioWhiteBox`. Docstring revised: drivers without hardware/simulation support **do not satisfy** the WhiteBox extension at all (rather than raising at call time).
- `get_raw_phy_dump() -> str` — newly seeded in WhiteBox per reviewer's example. Returns raw nl80211 / vendor PHY state for diagnostics.

**Black-box impact:** `WifiRadio` mandatory surface now contains only methods that any conforming WiFi-capable device can satisfy. No more LSP violations on the base Protocol.

**Rationale:** Synthetic radar injection requires kernel-side simulation (`mac80211_hwsim`) or vendor PHY-test harness. Real APs cannot back it without hardware modification. White-box extensions express this honestly: drivers that can't back it don't satisfy the extension; tests requiring it pin against the extension and collection-skip on insufficient drivers.

**Drivers expected to satisfy:** OpenWrt + `mac80211_hwsim`, vendor PHY-test stacks, simulated environments.

**Drivers expected NOT to satisfy:** Production AP firmware (RDK-B, OpenWrt without hwsim, vendor RTOS), all closed-firmware appliances.

---

## 2026-05-02 — `PacketFilterWhiteBox` seeded

**Signal:** During Task 9 review: *"PacketFilterWhiteBox: Add get_kernel_iptables_dump() or get_nftables_ruleset()."* Reviewer rationale: black-box `PacketFilter` operations don't let tests verify rules actually landed at the kernel level — only that the driver believes the rule was added. White-box dumps close the gap.

**Methods:**
- `get_kernel_iptables_dump() -> str` — raw `iptables-save` output for the legacy iptables backend.
- `get_nftables_ruleset() -> str` — raw `nft list ruleset` output for the nftables backend.

**Black-box impact:** None — these are new methods. The base `PacketFilter` Protocol is unchanged.

**Rationale:** The base `PacketFilter` Protocol describes intent (add a rule, list rules in this chain, get counters); driver-side translation can produce the right effect *or* silently lose the rule (e.g. table mismatch, family mismatch, vendor-CLI bug). Kernel-level verification is the deepest possible black-box check; making it a white-box extension keeps the base small while letting tests pin against the extension when they need byte-level verification.

**Drivers expected to satisfy:** Linux-substrate drivers that can `execute_command` into the box (OpenWrt, plain Debian / Ubuntu CPEs, prplOS).

**Drivers expected NOT to satisfy:** Vendor-RTOS drivers that don't expose iptables/nftables (Broadcom CFE-based, Realtek SDK-only firmware), TR-069-only-managed devices (no shell access), docker stubs that mock the underlying packet filter without a real kernel netfilter behind them.

---

## 2026-05-02 — `ConntrackWhiteBox` seeded

**Signal:** During Task 9 review: *"ConntrackWhiteBox: Add raw kernel conntrack -L dumping."* Black-box `Conntrack` operations let you list / count flows; the white-box dump lets you verify NAT-translation correctness, debug stuck flows, and confirm timeout behaviour.

**Methods:**
- `get_raw_conntrack_dump() -> str` — raw `conntrack -L` output (one line per flow with proto / src / dst / sport / dport / state / mark fields).

**Black-box impact:** None — new method. Base `Conntrack` Protocol unchanged.

**Rationale:** Same shape as `PacketFilterWhiteBox` — base describes operations, extension exposes raw kernel state for diagnostic pinning.

**Drivers expected to satisfy:** Linux-substrate drivers with shell access to a netfilter-based kernel.

**Drivers expected NOT to satisfy:** non-netfilter substrates, vendor-RTOS, TR-069-only, docker mocks.

---

## 2026-05-02 — `WifiMeshWhiteBox` seeded

**Signal:** During Task 9 review: *"WifiMeshWhiteBox: Add methods to read raw IEEE 1905.1 AL-entity state, raw EasyMesh TLVs, or raw controller logs."* Black-box `WifiMesh` operations cover the test-author API (set backhaul, add agent, steer client); white-box dumps let tests verify EasyMesh control-plane behaviour at the protocol level.

**Methods:**
- `get_raw_ieee1905_state() -> str` — verbatim 1905.1 AL-entity state dump.
- `get_raw_easymesh_tlvs(message_type=None) -> str` — recent observed TLVs, optionally filtered by message type.
- `get_controller_logs(since_seconds=60.0) -> str` — recent controller-side log lines.

**Black-box impact:** None — all new methods. Base `WifiMesh` Protocol unchanged.

**Rationale:** EasyMesh / 1905.1 control-plane debugging is essential for failure-mode triage but not necessary for steady-state black-box tests (which can poll topology / association events through the base Protocol). Extension lets tests requiring raw-protocol verification pin against the white-box without forcing every conforming controller to expose internal logs.

**Drivers expected to satisfy:** Open-source EasyMesh stacks (prplMesh on prplOS, hostapd-based controllers) with shell access. Possibly vendor controllers with documented diagnostic CLIs.

**Drivers expected NOT to satisfy:** Closed-source vendor controllers without diagnostic-CLI access, mesh-controller-as-a-cloud-service deployments.

---

## 2026-05-11 — `FirewallWhiteBox` seeded

**Signal:** Architecture / code divergence review (see SPLITS.md
2026-05-11 entry for the `PortForwarding` → `Firewall` fold). When
`Firewall` was created as a Protocol extension of `PacketFilter`, the
WhiteBox tier seeded automatically: the same `iptables-save` and
`nft list ruleset` dumps that back `PacketFilterWhiteBox` natively span
both filter rules and DNAT / port-forward entries, so the white-box
methods needed at the `Firewall` tier are identical to those at the
`PacketFilter` tier.

**Methods:**
- `get_kernel_iptables_dump() -> str` — raw `iptables-save` output (legacy backend); spans filter chains, NAT chains, and DNAT / port-forward entries.
- `get_nftables_ruleset() -> str` — raw `nft list ruleset` output (nftables backend); spans the full ruleset.

**Black-box impact:** None — these are new methods on the new
`FirewallWhiteBox` extension. The base `Firewall` Protocol mandates only
rule administration + port-forwarding methods.

**Rationale:** Same shape as `PacketFilterWhiteBox` — base describes
intent, extension exposes raw kernel state for diagnostic pinning. The
two WhiteBox extensions share their method set because Linux kernel
dumps cover the union of both tiers in one stream.

**Drivers expected to satisfy:** Linux-substrate drivers with shell
access (OpenWrt, plain Debian / Ubuntu CPEs, prplOS).

**Drivers expected NOT to satisfy:** Vendor-RTOS drivers without
iptables/nftables, TR-069-only-managed devices (no shell access),
docker stubs that mock the underlying packet filter without a real
kernel netfilter behind them.

---

## 2026-05-25 — `SipPhoneWhiteBox` seeded

**Signal:** Review of the `sip-telephony` example testbed revealed that L2 step definitions were sending raw `pexpect` commands (`netstat -un | grep ...`) to the L4 device to verify RTP port bindings. This breaks portability and substrate encapsulation.
**Methods:**
- `has_rtp_udp_bindings() -> bool` — newly seeded in WhiteBox. Returns True if the underlying OS has active UDP sockets in the RTP port range.
**Black-box impact:** Base `SipPhone` Protocol is unchanged. Tests operating in `--null-audio` environments can pin against the extension to verify signalling intent without requiring actual media flow analysis.
**Rationale:** Checking OS-level socket tables is a diagnostic workaround for environments where true media verification is impossible. Physical SIP phones (e.g. Cisco, Yealink) do not expose their socket tables via a standard API, so this check inherently requires deep OS access (white-box).
**Drivers expected to satisfy:** Linux-substrate softphones (e.g. `pjsua`) with shell access.
**Drivers expected NOT to satisfy:** Physical hardware SIP phones (closed firmware).

---

## 2026-09-28 — `BgpWhiteBox` seeded

**Signal:** the managed-router design (`docs/architecture/managed-router-protocol-design.md`
§7, M25/M38): resets of a routing peer, to make convergence tests reproducible.
**Methods:** `reset_session(peer: str, *, vrf: str | None = None) -> None` — a hard reset of
the BGP session to *peer* in the routing instance *vrf*, `None` the main table (*the keyword
added 2026-12-26, `docs/proposals/2026-12-25-routing-processes.md`, P3*), an operator
command on every reviewed router family but one, whose driver drops and re-opens the session
by the neighbour's admin toggle (the design's stage-4 record).
**Black-box impact:** none; `Bgp` keeps its configuration and operational reads, and no
method moved out of it.
**Rationale:** a lever with no intent-level equivalent; no appliance family publishes it,
so a `Bgp` member would leave every appliance driver permanently unsupported.
**Drivers expected to satisfy:** managed-router drivers; appliances with a console;
L3-switch drivers on families with an operator reset.
**Drivers expected NOT to satisfy:** dashboard-only appliances.

---

## 2026-12-04 — `SiteToSiteVpnWhiteBox` seeded

**Signal:** the managed-router scope proposal (`docs/proposals/2026-12-04-managed-router-scope.md`,
P10; the approved managed-router request, intent I26): a test tears down the tunnel to one peer
and sees it re-form. It replaces the open candidate's `clear_security_associations(peer)`: on
three of the reviewed router families the peer object is not a security association.
**Methods:** `reset_tunnel(peer: str) -> None` — tears down the tunnel to *peer* (its name as
`get_vpn_peers` reports it), which re-establishes on its own; `KeyError` for an unknown peer; a
family that can only reset every peer at once refuses the member. It tears down the
key-exchange association with the peer, and everything negotiated under it, so the tunnel is
re-established from the key exchange; a family that can only clear the data associations of a
peer refuses the member (maintainer decision 2026-12-05).
**Black-box impact:** none; no method moved out of `SiteToSiteVpn`. The confirming read is a
defaulted field on the base's record, `VpnPeerStatus.uptime_seconds` (the up time the family
prints for the key-exchange association with the peer, whether or not the family offers
`reset_tunnel`, restarting on every reset where the family prints it; `None` where the family
prints no time for that association), beside
`uptime_start`, what started that clock (`ESTABLISHED` or `UNSTATED`; maintainer decision
2026-12-05, the proposal's Design delta (2026-12-05)). *Update 2026-12-07*: `get_vpn_peers`
reports one record per session, so the reset, which tears down the key-exchange association
with the peer over every session, is confirmed on each record of the peer, each with its own
uptime fields (`docs/proposals/2026-12-05-unambiguous-members.md`, P6).
**Rationale:** a lever with no intent-level equivalent, as `BgpWhiteBox.reset_session`; no
cloud-managed appliance publishes it, so a `SiteToSiteVpn` member would leave every appliance
driver permanently unsupported.
**Drivers expected to satisfy:** managed-router drivers on families with a per-peer reset
of the key-exchange association; appliances with a console.
**Drivers expected NOT to satisfy:** dashboard-only appliances; families that can only reset
every peer at once.

---

## 2026-12-06 — `DeviceHealthWhiteBox` seeded

**Signal:** the PR #115 review, round 2, C1: the optional load-average read belongs on the
cheapest rung of the placement ladder that fits, which is a white-box extension, not a
capability of its own (maintainer decision 2026-12-06, option 1; the CPE gateway design's
delta 2026-12-06, amended).
**Methods:** `read_load_average() -> LoadAverage` — the kernel's one-, five- and
fifteen-minute load averages, the five- and fifteen-minute figures `None` where the family
prints only the one-minute figure. It has no scope, so it is never part of the scoped
processor read `DeviceHealth.read_cpu_load`. A router or gateway driver whose family
publishes no load average does not carry the extension (*aligned 2026-12-07 with the class
docstring: it read "a driver"*).
**Black-box impact:** none; no method moved out of `DeviceHealth`, which never carried the
read in a release. The host protocol `DeviceManagement` extends the white-box (every host
driver carries it, and a host that hides the figure refuses `read_load_average` with
`NotSupportedError`; *aligned 2026-12-07 with the class docstring,
`docs/proposals/2026-12-05-unambiguous-members.md`, "Release and migration"*), and its
released `get_load_avg` is deprecated in favour of `read_load_average().one_minute`
(`DEPRECATIONS.md`).
**Rationale:** only some reviewed families publish a kernel load average, too few for a base
member and too few for a tier (`docs/archetypes/README.md`); a white-box extension is the
rung for a read that only some drivers can back, and a test checks
`isinstance(device.health, DeviceHealthWhiteBox)` before it reads. On a router or gateway the
check promises the figure. Through `DeviceManagement` it does not: every host driver
satisfies the check, and a host that hides the figure refuses the member
(`NotSupportedError`) (*added 2026-12-06, the PR #115 review's last note N1*).
**Drivers expected to satisfy:** host-shaped drivers (`DeviceManagement`); router and gateway
drivers whose family prints the kernel's load average on its console or shell.
**Drivers expected NOT to satisfy:** families that publish only a processor-usage percentage,
including dashboard-only appliances and data-model-only gateways.

---

## Open candidates (signals received, action deferred)

- **`RoutingReadWhiteBox(RoutingRead, Protocol)`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). Raw RIB/FIB dump. *Drivers expected to satisfy:* router drivers and appliances with a console. *Drivers expected NOT to satisfy:* dashboard-only appliances. Seed on a consumer or reviewer signal.
- **`FirewallZonesWhiteBox(FirewallZones, Protocol)`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). The zone firewall's session table (the router analogue of `ConntrackWhiteBox`). *Drivers expected to satisfy:* router drivers and appliances with a console. *Drivers expected NOT to satisfy:* dashboard-only appliances. Seed on a consumer or reviewer signal.
- **a NAT white-box on `NatRules`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). The translation table; `clear_translations()`. *Withdrawn 2026-12-04:* the translation table landed as the typed core read `NatRules.get_translations()`, with no clear (`docs/proposals/2026-12-04-managed-router-scope.md`, P2).
- **`TrafficShapingWhiteBox(TrafficShaping, Protocol)`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). Per-class counters. *Withdrawn 2026-12-04:* the counters landed as the typed core read `TrafficShaping.get_class_counters(uplink)`, with no clear (`docs/proposals/2026-12-04-managed-router-scope.md`, P9).
- **`SdwanPolicyWhiteBox(SdwanPolicyManager, Protocol)`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). Probe statistics, track state, policy-route hit counts; `force_track_state(name, up | down)`. *Drivers expected to satisfy:* router drivers and appliances with a console. *Drivers expected NOT to satisfy:* dashboard-only appliances. Seed on a consumer or reviewer signal.
- **`BgpWhiteBox (further methods)`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). Raw per-neighbour received and advertised routes. *Drivers expected to satisfy:* router drivers and appliances with a console. *Drivers expected NOT to satisfy:* dashboard-only appliances. Seed on a consumer or reviewer signal.
- **a running-configuration section read** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). Home (`ConfigOwnership` or `DeviceInfo`) settled at seeding. *Drivers expected to satisfy:* router drivers and appliances with a console. *Drivers expected NOT to satisfy:* dashboard-only appliances. Seed on a consumer or reviewer signal.
- **`GatewayRedundancyWhiteBox(GatewayRedundancy, Protocol)`** — 2026-09-28, managed-router design (`docs/architecture/managed-router-protocol-design.md` §7, M20). Force a first-hop failover without failing the member. *Withdrawn 2026-12-04:* no forced-failover member; a test forces a failover with `set_group` or the group's interface set administratively down, and reads the result with `GatewayRedundancy.get_group_status` (`docs/proposals/2026-12-04-managed-router-scope.md`, P8).

- **`MacTableWhiteBox(MacTable, Protocol)`** — 2026-06-14, managed-switch design
  round (`docs/architecture/l2-switch-protocol-design.md`). Raw FDB dump (the
  `show mac address-table` / `show ethernet-switching table` equivalent) for
  ASIC/kernel-level FDB pinning, analogous to the `L2Bridge` `bridge fdb show`
  WhiteBox note in `GAPS.md`. *Method:* `get_raw_mac_table_dump() -> str`.
  *Black-box impact:* none — base `MacTable` returns normalized
  `MacTableEntry(mac, port, vlan)`; the raw dump lives on the WhiteBox only (LSP
  rule). *Drivers expected to satisfy:* on-box / structured-RPC families (Aruba
  CX, Juniper, Catalyst, Omada). *Drivers expected NOT to satisfy:* the
  design-target Meraki MS225 / MS355 (no FDB API). Seed when the base `MacTable`
  capability is implemented. No L3-only WhiteBox candidate identified yet.

- **CPE gateway white-box candidates** — 2026-10-20, the CPE gateway design
  (`docs/architecture/cpe-gateway-protocol-design.md`, §7 "White-box candidates"; manifest row M27). Recorded, not seeded;
  each lands when a consumer or reviewer signal names it. *Drivers expected to
  satisfy:* the shell, data-model and CLI families of the design's §2 (columns
  1, 2, 3 and 5). *Drivers expected NOT to satisfy:* the SOAP-only family
  (column 4), whose management plane publishes no raw state and no restart.
  - **`WanConnectionWhiteBox(WanConnection, Protocol)`** — *Methods:*
    `get_raw_connection_state(name) -> str` (the connection's full realised
    state); `expire_lease(name) -> None` (force the WAN lease to expire so the
    renew path runs).
  - **`L2BridgeWhiteBox(L2Bridge, Protocol)`** — *Methods:*
    `get_bridge_table(name) -> list[MacTableEntry]` (the forwarding table, typed
    with the shared `models/l2_common.py` vocabulary; the table read of the
    `GAPS.md` 2026-05-02 entry); `get_raw_bridge_state(name) -> str`.
  - **`HostFilterWhiteBox(HostFilter, Protocol)`** — *Method:*
    `get_raw_filter_rules() -> str` (the realised rules and schedule behind the
    blocks).
  - **`DnsForwarderWhiteBox(DnsForwarder, Protocol)`** — *Method:*
    `get_raw_forwarder_config() -> str`.
  - **`DeviceHealthWhiteBox(DeviceHealth, Protocol)`** — *Method:*
    `get_raw_process_table() -> str` (the host-shaped read `DeviceManagement`
    keeps at sea level on the hosts). *Seeded 2026-12-06* with
    `read_load_average` only (entry above); `get_raw_process_table` stays a
    candidate.
  - **`Tr069ClientWhiteBox(Tr069Client, Protocol)`** — *Method:*
    `restart_client() -> None` (restart the management client without changing
    its configuration; the sea-level `force_inform` provokes a session, not a
    restart).
  - **`UspAgentWhiteBox(UspAgent, Protocol)`** — *Method:* `restart_agent() ->
    None`.
  - **`InterfaceDhcpWhiteBox(InterfaceDhcp, Protocol)`** — *Method:*
    `expire_lease(mac) -> None` (the server-side counterpart for a LAN host).
  *Black-box impact:* none — every candidate adds raw reads or levers with no
  intent-level equivalent; the sea-level members carry every test the request
  names. The existing `FirewallWhiteBox`, `PacketFilterWhiteBox`,
  `WifiRadioWhiteBox` and `WifiMeshWhiteBox` apply to the gateway unchanged.

The architecture doc (vitro-bdd `architecture-overview.md` v2.0) initially listed
`FirewallWhiteBox`, `RoutingWhiteBox`, `SipPhoneWhiteBox`, `SipServerWhiteBox`
as seed extensions. `FirewallWhiteBox` and `SipPhoneWhiteBox` are seeded. The remaining two — `RoutingWhiteBox` and `SipServerWhiteBox` — remain aspirational; future consumer signals will
determine whether to seed them.
