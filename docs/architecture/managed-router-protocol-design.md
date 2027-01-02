# Design: vendor-neutral **managed router** archetype

| Field | Value |
| --- | --- |
| Status | verified |
| Author | rjvisser |
| Date | 2026-09-27 |
| Related | `docs/archetypes/README.md` (the track), `docs/architecture/sdwan-appliance-protocol-design.md` (the precedent), `docs/architecture/cpe-gateway-protocol-design.md` (the sibling that published `DeviceInfo`, `DeviceHealth` and `DeviceLifecycle.upgrade_firmware`), `docs/architecture/capability-only-archetypes.md`, `packages/testprotocols/SPLITS.md`, `packages/testprotocols/LEVELS.md`, `packages/testprotocols/GAPS.md` |

## 1. Charter

### The class, by the operations it publishes

A **managed router** is a closed network product — not a general-purpose
host — that forwards at layer 3, runs traditional routing (static routes, an
IGP, BGP), and publishes on its own management plane the operations that
define the class:

- **administration of its own interfaces** — take an interface down and up,
  read its state;
- **capture of its own traffic** to a file that can be fetched off the box;
- **interface-bound filtering** and a zone-based stateful firewall;
- **on-box services** — NAT, QoS by class (classify, mark, queue, shape), DHCP
  server and relay, first-hop redundancy, on-box reachability probes;
- **routing state and levers** — routing tables per routing instance, peering
  state, resets of a routing peer and of a wired access session;
- **device and management-plane operations** — reload, management-access
  filtering, log export, time synchronisation, operator authentication
  (central server with a local fallback).

How that management plane is reached — CLI, NETCONF/YANG, RESTCONF, gNMI, or a
controller that fronts it — is a driver concern and plays no part in the
definition. Management mode (on-box or controller-owned) is not a shape fact
either: a controller-owned instance publishes the same operations and differs
only in who may write configuration, which the existing `ConfigOwnership`
capability already carries. An instance belongs to the archetype when its
driver publishes the members; the `isinstance` gate decides.

The class spans four device classes that recur across every vendor's line-up:
the **carrier / aggregation edge** (a lean routing core, no LAN switching,
voice or access modems); the **enterprise branch** (routing plus on-box
security, services and, on many models, voice); the **small branch /
teleworker** unit (the branch set plus an integrated switch and xDSL and/or
cellular access); and the **industrial** router (a ruggedised subset of the
branch classes). Capability presence is platform-scoped inside every family —
a carrier platform omits what a branch platform carries — so the contract
needs per-method unsupported signalling even inside one family, and the
design (not this charter) decides the core and the tiers.

**Own-traffic capture reopens a recorded placement, in one respect.**
`SPLITS.md` (2026-06-15) placed `PcapCapture` on the inline
`TrafficControllerDevice` because that device sees every frame crossing the
path under test, and the host, appliance and switch archetypes exclude capture
on that ground. That placement stands: the traffic controller remains the wire
vantage of record. What it cannot see is the router's own vantage — traffic the
router originates or terminates on its control and management planes, traffic
between two of its interfaces that never crosses the inline point, and traffic
on the inside of the router's own translation or encryption. The class
publishes capture of exactly that traffic to a file on its own management
plane: IOS-XE's Embedded Packet Capture exports a capture file, and VRP on the
AR series captures packets to a file (`capture-packet`), and OneOS6 exports
its capture as a standard `.pcap` file (*OneOS6 Data Book*, Edition 17.1,
§13.3.6.4). The design carries the per-family evidence in its matrix. This <!-- neutrality: allow -->
charter therefore adds capture as a device-vantage operation of this class
without moving the traffic controller's.

Standalone switches that share an estate with these routers are out of scope:
they fold into the existing switch archetypes as a driver exercise.

### Boundary with the registered archetypes

- **`sdwan_appliance` (`SdwanApplianceDevice`)** — *under*-specified for this
  class: it publishes no interface administration, excluded because none of
  the reviewed appliance families publishes it (`SPLITS.md`, 2026-06-12), yet
  interface administration is this class's defining operation; and it carries
  no capture, which is placed on the traffic controller (`SPLITS.md`,
  2026-06-15; see the capture paragraph above). *Over*-specified in the other direction: its mandatory
  members include a WAN-uplink object model, SD-WAN policy and security
  bundles that a carrier/aggregation router cannot satisfy — on a router they
  are optional facets. A tier or extension of the appliance cannot fix both:
  adding interface administration to it would contradict the recorded
  appliance decision, and demoting its mandatory members would break its
  drivers. The router and the appliance share most service capabilities by
  **reuse of the same capability protocols**, not by one archetype extending
  the other.
- **`linux_sdwan_router` (`SdwanRouterDevice`, the Linux twin)** —
  *over*-specified: its members include host-substrate levers (connection
  table, per-netdev interface configuration, iptables NAT, host capture) that
  a closed router does not expose; a router driver could satisfy them only
  with stubs. No tier or extension closes that: a router tier on the twin
  would still inherit the mandatory host levers, and demoting them would
  break the twin's drivers, whose host levers are the reason the twin exists.
- **`managed_switch_l2`, `managed_switch_l3`, `managed_switch_l3_routed`** —
  *under*-specified: forwarding-tier archetypes keyed on VLANs and switch
  ports, with no WAN access, NAT, stateful firewall or routing-peer reset;
  their `switch_qos` classifies and marks (trust mode, DSCP↔CoS map,
  match→mark rules) but carries no queueing, shaping or per-class counters. *Over*-specified: every one of them mandates the switch
  port layer — `switch_ports`, `switch_vlans`, `spanning_tree`,
  `link_aggregation`, `port_poe`, `port_security`, `storm_control`,
  `mac_table`, `placement` — which a carrier/aggregation router with no LAN
  switching cannot satisfy. No tier or extension closes that: a router tier on
  `managed_switch_l3_routed` would still inherit the mandatory port layer, and
  demoting it would break the switch drivers. A router's integrated switch
  reuses the switch capability layer as an optional facet of this archetype
  instead.
- **`linux_cpe` (`CpeDevice`)** — *under*-specified: a residential gateway
  that publishes neither the routing-peer levers nor the enterprise services
  of this class. *Over*-specified: it mandates the Wi-Fi stack (`wifi_radio`,
  `wifi_bss`, `wifi_stations`, `wifi_rf`, `wifi_transitions`,
  `wifi_onboarding`), device management and lifecycle, a hardware console and
  the host levers (`ip_interface`, `conntrack`, host `nat`), which a closed
  router does not publish. No tier or extension closes that for the same
  reason as the switches: the mandatory members stay mandatory.
- **The remaining archetypes** (LAN, WLAN and QoE clients, SIP phone and
  server, WAN server, traffic controller and generator, ACS, provisioner,
  TFTP) are test-bed hosts, not network elements under test; none overlaps.

The conclusion is a separate archetype that composes what a managed router
publishes, reusing existing capability protocols wherever their shape holds.

### Trigger families

The triggering estate spans three vendor families, reviewed at these public
version lines:

- **Cisco IOS-XE, release 17.9 and later.** One software line across the
  enterprise branch, small branch, industrial and carrier/aggregation classes
  (the 17.9 train publishes release notes for the ISR 1000 and ISR 4000, the
  ASR 900/920 and ASR 1000, the Catalyst 8000 edge platforms and the Catalyst
  IR rugged routers). Classic IOS is out.
- **Huawei VRP 5.170, the VRP5 line on the AR / NetEngine AR series.** The
  carrier NetEngine 40E/8000 routers run the separate VRP8 train and are out
  of scope.
- **Ekinops OneAccess ONE-series on OneOS6 6.13 and later.** OneOS5 is
  excluded; 6.13 is the release the public *OneOS6 Data Book* (Edition 17.1)
  covers, and the floor since stage 4.

Every trigger family covers the branch classes with xDSL and cellular access
options; the carrier/aggregation class is evidenced by the IOS-XE family.

### Reviewed-family list (proposed for ratification)

Eight families: the three trigger families plus five competitors.

| Family | Role | Reason in |
| --- | --- | --- |
| Cisco IOS-XE ≥ 17.9 | trigger | triggering estate; spans all four device classes |
| Huawei VRP 5.170 (AR / NetEngine AR) | trigger | triggering estate; branch and small-branch classes |
| Ekinops OneOS6 ≥ 6.13 (ONE-series) | trigger | triggering estate; branch and small-branch classes with voice |
| Juniper Junos OS ≥ 22.4 (MX, ACX on Junos OS, SRX) | competitor | carrier edge to branch security router in one OS; Junos OS Evolved is a separate line and out |
| Nokia SR OS ≥ 22 (7750 SR; 7250 IXR platforms on SR OS — the SR Linux IXR models are out); 7705 SAR Gen 2 on SR OS ≥ 25.3 | competitor | carrier and aggregation edge; access/industrial variants with cellular |
| HPE Comware 7 (MSR) | competitor | full branch router with voice, DSL and cellular; Comware 5 is out |
| Fortinet FortiOS ≥ 7.2 (FortiGate as a branch router) | competitor | branch router; FortiGate is also a family of the SD-WAN appliance review, so the router and appliance matrices share one column for comparison |
| MikroTik RouterOS v7 | competitor | closed router product at the low end of the market; probes the neutrality envelope; v6 is out |

Excluded, with reasons: **Arista EOS** (aggregation and data-centre routing
without the branch service set — NAT, zone firewall, voice, xDSL or cellular
access); **Ubiquiti EdgeRouter** (effectively end of development).

Not reviewed: **Cradlepoint, Peplink, Versa, Palo Alto PAN-OS**. They are outside the triggering
estate and this charter makes no claim about their published operations; any
of them can join the list by a dated revision, as the appliance design's
fifth-family review did.

Eight families give denominators with meaning (a core threshold of every
trigger family plus a majority of eight), and the set covers every device
class twice or more outside the trigger families.

### Demand

The demand evidence is held privately by the maintainers (a private request
under `docs/archetypes/README.md`, "The request"). It asks for the operations
listed under "The class" above except two, which this charter carries on
family evidence rather than on demand: **own-traffic capture** and the
**zone-based stateful firewall with interface-bound data-plane filtering**.
The design's matrix carries the per-family evidence for both, and either is
dropped there if the evidence does not hold.

In addition, the demand asks for operations whose placement the design
decides — in the archetype, in a tier, or in a separate operational
capability outside the archetype shape:

- physical interface parameters (speed, duplex, negotiation, MTU) and header
  transparency in transit;
- software image lifecycle (stage, activate, roll back);
- configuration export and import;
- security posture of the management plane (services, stored secrets) and
  protection of the router's own control plane under load;
- monitoring access; command authorisation levels and accounting for
  operators (authentication itself — central server with a local fallback —
  is in the class list);
- flow export, configured probes and tracking, overlay tunnel state;
- link aggregation, cellular radio and subscription state, backup-WAN
  failover.

### Sources for the trigger version lines and for capture

- Cisco IOS XE 17.9 on the rugged IR platforms: "Release Notes for Cisco
  Catalyst IR1101, IR1800, IR8140, and IR8340 Routers (Cisco IOS XE Cupertino
  17.9.5)", cisco.com.
- Huawei VRP 5.170 on NetEngine AR: "Displaying Version Information",
  NetEngine AR V300R019 CLI-based Configuration Guide, support.huawei.com
  (`VRP (R) software, Version 5.170 (AR6300 V300R019C00)`), and the Common
  Criteria Security Target for the NetEngine AR6121 V300R019,
  commoncriteriaportal.org.
- Huawei VRP8 on the carrier NE40E: the Common Criteria Security Target for
  NE40E/CX600/ME60/NE20E V800R008, commoncriteriaportal.org.
- Ekinops OneOS6 6.13: *OneOS6 Data Book*, Edition 17.1 (3 October 2024,
  OneOS6 release 6.13; "Classification: Public"), Ekinops.
- Own-traffic capture to a file: "Packet Capture Configuration Command"
  (`capture-packet … destination file`), NetEngine AR V300R019 Command
  Reference, support.huawei.com; "Embedded Packet Capture Overview"
  (`monitor capture … export` to a PCAP file), Embedded Packet Capture
  Configuration Guide, Cisco IOS XE 17, cisco.com; "Capturing", *OneOS6 Data
  Book* Ed. 17.1 §13.3 (§13.3.6.4, p. 2235: the capture is exported "in the <!-- neutrality: allow -->
  standard .pcap format").

### Sources for the competitor version lines

- Junos OS 22.4 on the ACX, MX and SRX Series: "Release Notes: Junos OS Release
  22.4R1", juniper.net.
- SR OS 22 on the 7750 SR: "SR OS 22.10" documentation suite; 7705 SAR Gen 2 on
  SR OS: "7705 SAR Gen 2" documentation releases (25.3.R2 and later),
  documentation.nokia.com.
- Comware 7 on the MSR series: "HPE FlexNetwork MSR Router Series Comware 7
  Fundamentals Configuration Guide", hpe.com.
- FortiOS 7.2 (and capture to a PCAP file): "Using the packet capture tool",
  FortiGate / FortiOS 7.2.0 Administration Guide, docs.fortinet.com.
- RouterOS v7: "Upgrading to v7", RouterOS documentation, help.mikrotik.com.

### Open questions carried into exploration

- The OneOS6 minor version — resolved at stage 4: 6.13, the release the
  *OneOS6 Data Book* Ed. 17.1 covers (§11 question 2).
- Whether software and configuration lifecycle belong to the archetype or to
  a separate operational capability shared with other archetypes.

## 2. Cross-family matrix

✓ = fully present · ◐ = partial/caveated, the limit named in the cell ·
✗ = absent · ¹ = the cell rests on datasheets, not on a command-level source.
The OneOS6 column is graded from Ekinops's public command-level reference,
the *OneOS6 Data Book*, Edition 17.1 (OneOS6 6.13), cited by section and page
in §10. One OneOS6 cell keeps the ¹: voice, whose configuration the Data Book
refers to a separate OneOS6 Voice Book. Every ◐ and ✗ cell was a stage-4
verification item (§9); the stage-4 corrections are recorded in the review
record.

| Capability | Cisco IOS-XE ≥ 17.9 | Huawei VRP 5.170 | Ekinops OneOS6 ≥ 6.13 | Junos OS ≥ 22.4 | SR OS ≥ 22 | Comware 7 | FortiOS ≥ 7.2 | RouterOS v7 |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | :--: |
| Interface admin (shut/no-shut own interfaces) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Static routes (per-entry) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| OSPF | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| BGP (config + operational read) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| EIGRP / proprietary IGP | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| On-box NAT (source/PAT, static 1:1, port-forward) | ✓ | ✓ | ✓ | ✓ | ✗ (ISA/ESA large-scale NAT; no outcome-list mapping) | ✓ | ✓ | ✓ |
| Stateful/zone firewall | ◐ ZBF (zones hold interfaces; no per-zone forward default; no reject) | ◐ zones + ASPF (zones hold interfaces; defaults per interzone; no reject) | ◐ ZBF (ACS licence; zones hold interfaces) | ✓ | ✗ (AA firewall per subscriber; no zones) | ◐ (zones hold interfaces; zone pairs only; no reject) | ◐ (zones hold interfaces; device-originated traffic not policed) | ◐ zones as interface lists |
| Security bundles (IPS, URL filtering, app-aware firewall) | ✓ UTD (licensed) | ✓ IPS + URL filtering | ◐ DPI / app-ID only | ✓ SRX UTM (licensed) | ◐ 7750 / VSR with ISA Application Assurance (app-ID, URL filtering; no IPS); not SAR Gen 2 | ✓ IPS + URL filtering (licensed, model-scoped) | ✓ | ✗ (absence) |
| ACL / packet filtering (interface + direction) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| QoS (classify, mark DSCP, shape/police, queue) | ✓ MQC | ✓ MQC-style policy | ✓ CBQ/CB-WFQ/LLQ | ✓ CoS | ✓ H-QoS | ✓ | ◐ shaping-policy | ◐ mangle+queues |
| IPsec site-to-site | ✓ | ✓ | ✓ | ✓ | ◐ 7750 / VSR with ISA or ESA; static tunnels, state read only; not SAR Gen 2 | ✓ | ✓ | ✓ |
| Dynamic-overlay VPN (spoke-to-spoke shortcut) | ✓ DMVPN | ✓ DSVPN | ◐ NHRP shortcut over mGRE (encrypted only with SD-WAN group mode; IPv4) | ✓ ADVPN | ✗ | ✓ ADVPN(VAM) | ✓ ADVPN | ✗ |
| SLA-conditioned path steering (probe + track + policy routing) | ✓ IP SLA + track + PBR | ✓ NQA + track + PBR | ✓ RTR + track + PBR (native SD-WAN form licensed) | ✓ RPM + ip-monitoring | ◐ BFD- / ping-tracked static routes | ✓ NQA + track + PBR | ✓ SD-WAN rules | ◐ netwatch + routing marks |
| DHCP server (on-box) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| DHCP client | ✓ | ✓ | ✓ | ✓ | ✗ (management port, at boot / ZTP) | ✓ | ◐ no release | ✓ |
| NTP / syslog / SNMP | ✓ | ✓ | ✓ (SNTP client) | ✓ | ✓ | ✓ | ✓ | ✓ |
| FHRP (VRRP / HSRP-equivalent) | ✓ HSRP+VRRP | ✓ VRRP | ✓ VRRP | ✓ VRRP | ✓ VRRP | ✓ VRRP | ✓ VRRP | ✓ VRRP |
| IP SLA / reachability probing (configured probe + result read) | ✓ IP SLA | ✓ NQA + TWAMP | ✓ RTR (TWAMP initiator licensed) | ✓ RPM | ✓ OAM/TWAMP | ✓ NQA | ✓ SD-WAN performance SLA | ◐ netwatch |
| Flow telemetry (NetFlow/IPFIX-class) | ✓ FNF | ✓ NetStream | ✓ NetFlow v9 | ✓ J-Flow/IPFIX | ✓ Cflowd/IPFIX | ✓ NetStream | ✓ IPFIX | ◐ Traffic-Flow |
| On-box packet capture to file | ✓ EPC | ✓ capture-packet | ✓ .pcap export | ◐ SRX datapath ✓ / MX RE-bound | ✓ mirror-dest pcap | ✓ packet-capture (ingress only) | ✓ packet-capture entry (PCAP) | ✓ /tool sniffer (PCAPNG from 7.20) |
| Discovery (LLDP) | ✓ (+CDP) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Integrated L2 switching | ✓ | ✓ | ✓ | ✓ branch SRX | ◐ service-model | ◐ fixed MSR95x; module on MSR4000 | ✓ | ✓ |
| Cellular / LTE / 5G WAN | ◐ ISR and IR platforms | ✓ | ✓ LTE + 5G | ✓ LTE mPIM | ✗ not on the pinned platforms | ✓ | ◐ select models | ✓ |
| xDSL WAN | ◐ ISR with an xDSL module | ✓ | ✓ model-scoped (VDSL2, ADSL2+, G.SHDSL EFM) | ✓ VDSL2 mPIM | ✗ not on the pinned platforms | ✓ | ◐ 60E-DSL only | ✗ |
| Voice gateway (FXS/FXO/BRI/PRI, SIP trunk / SBC-class) | ◐ ISR with voice modules | ✓ | ✓¹ + embedded SBC | ✗ | ✗ | ✓ | ✗ | ✗ |
| **Charter operations** | | | | | | | | |
| Device reload (+ uptime / readiness read) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Management-access filtering (an ordered filter on traffic to the device's own management services) | ✓ service-level ACLs | ✓ user ACL | ✓ per-service ACLs | ✓ lo0 filter | ✓ management access filter | ✓ per-service ACLs | ✓ local-in policy | ✓ input chain |
| Operator authentication via RADIUS / TACACS+ with local fallback | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ◐ fallback via a local account | ◐ RADIUS only; local database first |
| Routing-table read per routing instance | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Routing-peer reset (operator command) | ✓ | ✓ | ◐ soft resets; hard reset by the neighbour's admin toggle | ✓ | ✓ | ✓ | ✓ | ✓ |
| Wired access-session reset (PPPoE reconnect / WAN DHCP renew) | ✓ | ✓ | ◐ PPPoE reconnect; no DHCP release or renew | ✓ | ✗ (no in-band DHCP-client or PPPoE WAN interface) | ✓ | ✓ | ✓ |
| Physical interface parameters (speed, duplex, auto-negotiation) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Interface MTU | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Software image lifecycle (stage, activate, roll back) | ✓ | ✓ | ✓ two banks | ✓ | ✓ | ✓ | ✓ physical units | ✓ |
| Configuration export / import | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Management-plane posture (unused services, stored secrets) | ◐ checklist | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Control-plane protection | ✓ CoPP | ✓ cpu-defend | ✓ DDoS protection | ✓ | ✓ | ✓ | ✓ local-in policy | ✓ input chain |
| SNMP agent access (communities / v3 users, source-restricted) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Command authorisation and accounting | ✓ | ✓ | ◐ TACACS+ only | ✓ | ✓ | ✓ | ◐ profile returned at login, not per command | ◐ group returned at login; login/logout accounting |
| Overlay / IPsec tunnel state read | ✓ | ✓ | ✓ | ◐ SRX, MX with services card | ◐ 7750 / VSR | ✓ | ✓ | ✓ |
| Link aggregation (LACP) on routed interfaces | ◐ documented for ASR | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Cellular radio and subscription state read | ◐ ISR and IR platforms | ✓ | ✓ | ◐ SRX with LTE mPIM | ✗ | ✓ | ✓ model-scoped | ✓ |
| Backup-WAN failover and fail-back | ✓ | ✓ | ✓ | ✓ | ◐ tracked static routes | ✓ | ✓ | ✓ |

> **Citation status.** Every cell is backed by a source in §10, assessed at
> the version lines the charter pins (§1): IOS-XE ≥ 17.9, VRP 5.170 on
> NetEngine AR (V300R019 guides), OneOS6 ≥ 6.13, Junos OS ≥ 22.4, SR OS ≥ 22
> (7705 SAR Gen 2 ≥ 25.3), Comware 7, FortiOS ≥ 7.2, RouterOS v7. The OneOS6
> cells cite the *OneOS6 Data Book* Ed. 17.1 by section and page; before
> stage 4 they rested on datasheets and brochures, and a cell with no
> command-level source was marked ◐¹. No 7705 SAR Gen 2 document could be
> reached at stage 4, so every SR OS cell reflects the 7750 SR and VSR set,
> and a SAR Gen 2 restriction beyond it is unverified (§10). A few cells
> rest on the existence of the cited document rather than a quoted passage,
> and a few ✗ cells on the absence of any documented section; §10
> marks both (*(existence)*, *(absence)*).

**What a cell asserts.** A ✓ records that the family *publishes the
operations* behind the row — a configuration write with its paired read, an
operational read, or an exec-level lever — through some management plane of
its own. Which plane (CLI, NETCONF/YANG, RESTCONF, gNMI, vendor REST, or a
controller fronting the box), whether a licence gates it, and whether a given
instance exposes it are driver facts, recorded in §8; they never decide a cell.

**Classification of the surface (of 8):**

- **Universal (mandatory baseline)** — interface admin (8);
  static/OSPF/BGP (8); ACL filtering (8); IPsec s2s (7 + 1 ◐); DHCP server
  (8); NTP/syslog/SNMP (8 — the core composes NTP and syslog; the SNMP
  agent's configuration is deferred, M19, and has no core member);
  VRRP-shaped FHRP (8, configuration; §6); QoS *by intent* (6 + 2 ◐); flow
  telemetry (7 + 1 ◐); LLDP discovery (8).
- **Strong-majority (baseline, per-method unsupported-capability)** — on-box
  NAT (7 ✓ + 1 ✗, SR OS); DHCP client (6 ✓ + 1 ◐ + 1 ✗ — ✗ on SR OS, whose
  client addresses the management port only; ◐ on FortiOS, which publishes
  no release); stateful/zone firewall (1 ✓ + 6 ◐ + 1 ✗ — present on seven
  families and all three trigger families; zones hold interfaces only on
  every family but Junos, §6); configured reachability probing (7 ✓ + 1 ◐);
  **on-box packet capture (7 ✓ + 1 ◐)**; dynamic-overlay VPN (5 ✓ + 1 ◐ +
  2 ✗, present on all three trigger families); **SLA-conditioned path
  steering (6 ✓ + 2 ◐ — WAN-edge tier, by composition, §6)**.
- **Minority / additive (optional tiers)** — integrated switching (6 + 2 ◐,
  model-scoped); cellular WAN (5 + 2 ◐ + 1 ✗); xDSL WAN (4 + 2 ◐ + 2 ✗);
  **voice gateway (3 ✓ + 1 ◐ + 4 ✗ — on all three trigger families, ◐ on one)**;
  **security bundles (5 ✓ + 2 ◐ + 1 ✗ — security tier, §6)**.
- **Excluded from the neutral contract** — EIGRP (1/8).

**Charter operations (of 8)** — placement in §6 and §12:

- **Present on every family** (✓ or ◐, no ✗) — device reload (8); routing
  table per routing instance (8); physical interface parameters (8);
  interface MTU (8); software image lifecycle (8); configuration export and
  import (8); control-plane protection (8); SNMP agent access (8);
  management-access filtering (8); routing-peer reset (7 + 1 ◐);
  backup-WAN failover (7 + 1 ◐); link aggregation (7 + 1 ◐);
  management-plane posture (7 + 1 ◐); operator authentication with local
  fallback (6 + 2 ◐); tunnel state read (6 + 2 ◐); command authorisation and
  accounting (5 + 3 ◐).
- **Present on a majority, ✗ on one family** — wired access-session reset
  (6 ✓ + 1 ◐ + 1 ✗): ✗ on SR OS, which has no in-band DHCP-client or PPPoE
  WAN interface, and present on all three trigger families. It stays core as
  a documented per-method unsupported case on SR OS, by the single-family ✗
  rule below.
- **Access-WAN facets** — cellular radio and subscription state (5 ✓ + 2 ◐ +
  1 ✗), on the cellular tier; xDSL and PPP sessions are tiers of their own
  (§4).

**2026-12-04 — the deferred surface placed.** The managed-router scope
proposal (`docs/proposals/2026-12-04-managed-router-scope.md`) places parts of the surface this
section counts but left without a member: the SNMP agent's communities are
core (`SnmpAgent`, P17); configured reachability probing and flow telemetry
are core (`ReachabilityProbe`, `FlowExport`, P12, P13); physical interface
parameters, control-plane protection and management-plane posture gain core
members (`PortLink`, `ControlPlaneProtection`, `ManagementServices`, P14 to
P16); and the cellular, xDSL and PPP facets land as tiers with their reads
(P18 to P20). No cell or count changes; the classification above stands as
written.

**How the OneOS6 column was settled.** Until stage 4 a ◐¹ cell recorded
presence that a datasheet or brochure claimed without a command-level source;
the classification counted it as present, weaker than a ✓, and much of the
core rested on such cells. The *OneOS6 Data Book* Ed. 17.1 settled all
nineteen: sixteen are ✓, and three are ◐ with the limit named — routing-peer
reset (soft resets only), wired access-session reset (PPPoE reconnect, no DHCP
release or renew) and command authorisation and accounting (TACACS+ only).
None became ✗. The Data Book also moved cells the datasheets had graded: the
dynamic overlay (✗ → ◐, the NHRP shortcut), path steering (◐ → ✓, the
base-OS probe, track and policy routing), and the SNMP agent and
management-plane posture (◐ → ✓). The only cell still resting on datasheets
is voice (¹).

**A single-family ✗ — the rule, once, for the archetype.** The rule was
first written for the OneOS6 column and never fired there. A core member that
is ✗ on one family and present (✓ or ◐) on the other seven, and on every
trigger family, **stays core as a documented per-method unsupported case** on
that family, recorded in its reference driver with its source; no member moves
to a tier on one family's ✗. At stage 4 it applies to SR OS: wired
access-session reset (above), and the members behind the NAT, zone-firewall and
DHCP-client cells, which were already strong-majority with per-method
signalling. The exception is **interface admin**, the class's defining lever
(§1): a ✗ there would mean the family does not publish the operation that
defines the class, a question about its place among the reviewed families,
returned through a charter revision rather than by moving the lever to a
tier. Interface admin is ✓ on all eight. Capture is argued the same way in §6.

## 3. Decision

Add a vendor-neutral **`ManagedRouterDevice`** archetype (registered
`managed_router`), **alongside** — not replacing — `SdwanRouterDevice` and
`SdwanApplianceDevice`. It composes what a managed router universally
exposes, carries interface-admin and on-box capture as first-class levers, and
grows the additive facets (the appliance's WAN-edge surface, integrated
switching, access-WAN, voice gateway, security bundles) as **optional tiers**.

The core composes existing capabilities except one, argued on the
placement ladder (§4, §6): `OperatorLogin`, a concern no protocol owns.
`DeviceHealth`, the read-only base split off `DeviceManagement`, and the
identity properties of `DeviceInfo` landed with the CPE gateway design
(`docs/architecture/cpe-gateway-protocol-design.md`, rows M14 and M18 there); the
router composes both as published. The two
capabilities without a consumer (`ReachabilityProbe`, `FlowExport`) are
**GAPS-deferred** until one needs them, per the repo's first-consumer bar.
The host-substrate levers (`conntrack`, `ip_interface`, iptables `nat`) stay
on the twin; the boundary with the twin is tabulated in §5. Packet capture is
on the core: the traffic controller remains the wire vantage of record, and
the router adds the device vantage (§6).

**2026-12-04 — the two deferred capabilities land.** `ReachabilityProbe` and
`FlowExport` are no longer deferred: the managed-router scope proposal
(`docs/proposals/2026-12-04-managed-router-scope.md`, P12 and P13) adds them to the
core, with the approved managed-router request as their consumer (intents I25
and I24). The same proposal adds four further core capabilities (`PortLink`,
`ControlPlaneProtection`, `ManagementServices`, `SnmpAgent`; P14 to P17) and
three tiers (P18 to P20). The paragraph above stands as history.

## 4. The archetype

The mandatory **core** is the lean universal surface — satisfiable by a
carrier-aggregation box that has no LAN switching, no access modems, no voice
ports, and no "active WAN uplink" concept. On such a box the core's branch
services — on-box NAT, the zone firewall, the DHCP server and client, and
site-to-site VPN — are the per-method unsupported cases (§8), a handful of
members rather than a separate archetype (below, *A lean base, deferred*). The additive facets are
**orthogonal axes**, not a linear superset chain (a teleworker unit has
switching **and** access-WAN **and** WAN-edge reads **and** possibly voice; a
carrier box has none), so they are modelled as independent optional tier
Protocols. Concrete *combined* tier archetypes are **composed on consumer
evidence** — plugin-local first, lifted to commons on a second consumer (the
`StreamingServerDevice` / `MaliciousHostDevice` playbook) — rather than
pre-enumerating the power set here.

```python
@runtime_checkable
class ManagedRouterDevice(BaseDeviceProtocol, Protocol):
    """Managed router — universal core. Vendor-neutral; satisfiable by
    any router whose driver publishes the members below. The reviewed
    families and their evidence are in
    docs/architecture/managed-router-protocol-design.md (§2, §10);
    management mode and transport are driver concerns."""

    interfaces: RoutedInterfaces         # reuse + `enabled` field (SPLITS) — admin state + L3 identity of own interfaces: the defining lever (§6)
    routing_read: RoutingRead            # reuse — RIB read (RouteEntry, + defaulted `vrf` field) (§6)
    static_routes: StaticRoutes          # reuse — per-entry CRUD
    ospf: Ospf                           # reuse — OspfVersion.V3 per-method
    bgp: Bgp                             # reuse — config + operational reads
    nat: NatRules                        # reuse as-is — outcome-shaped; the de-branded name of `ApplianceNat` (SPLITS, §6)
    acl: AccessLists                     # reuse — bound to an `AclBinding`: an interface, a VLAN, or the device's own management services; the de-branded name of `SwitchAcl` (SPLITS, §6)
    firewall_zones: FirewallZones        # reuse — zone-shaped stateful admission; per-method unsupported (1 ✓ + 6 ◐ + 1 ✗) (§6)
    traffic_shaping: TrafficShaping      # reuse — QoS by intent via ShapingRule (classify/mark/limit/prioritise); appliance-shaped caps per-method (§6)
    vpn: SiteToSiteVpn                   # reuse — static IPsec s2s + overlay role model; overlay reads per-method (§6)
    interface_dhcp: InterfaceDhcp        # reuse — per-interface DHCP server/relay over the appliance DHCP sub-models; pool bounds as published (§6)
    dhcp_client: DhcpClient              # reuse — WAN-interface client
    fhrp: GatewayRedundancy              # reuse — VRRP-shaped
    network_probe: NetworkProbe          # reuse — on-box one-shot reachability (ping/traceroute); feeds `await_reachability` (§6)
    pcap: PcapCapture                    # reuse — on-box capture at the device vantage; tool-named methods renamed (extend); per-method unsupported (§6)
    ntp: NtpConfig                       # reuse — server list and the sync-state read, as published (§6)
    syslog: SyslogConfig                 # reuse — telemetry path (as appliance)
    discovery: Discovery                 # reuse — LLDP-shaped (CDP is a driver detail)
    info: DeviceInfo                     # reuse as published — hardware model = coverage axis; running version `software_version` (§6)
    ownership: ConfigOwnership           # reuse — monitored-vs-managed
    port_status: PortStatus              # reuse as-is — link state, speed, duplex, error counters per physical port (§6 Placement of the charter operations)
    link_aggregation: LinkAggregation    # reuse as-is — LACP groups on routed interfaces (§6)
    device_lifecycle: DeviceLifecycle    # EXTENDED — reload, readiness, `upgrade_firmware` and the configuration archive as published; staged image members and the import's `replace` keyword added (§6)
    health: DeviceHealth                 # reuse as published — online state, uptime, processor, memory, processes, event log (§6)
    aaa: AaaClient                       # reuse, renamed from RadiusClient; TACACS+ added (extend) — the device's one AAA-server registry (§6)
    operator_login: OperatorLogin        # NEW — operator login policy over registry servers: login order with local fallback, command authorisation, accounting (§6)

register_device_type("managed_router", ManagedRouterDevice)
```

**One new capability at seed, argued in §6:** `OperatorLogin`, a concern no
existing protocol owns. `DeviceHealth`, the read-only base split off
`DeviceManagement` (the `Router`→`RoutingRead` precedent), landed with the CPE
gateway design and is composed as published. Every other member exists today;
each change to an existing one is placed on the
placement ladder in §6 and listed in §12. Where a disposition has a fallback,
§6 states the condition that would move to it.

Optional tier Protocols (each a strict `(ManagedRouterDevice, Protocol)`
superset adding one facet):

```python
@runtime_checkable
class WanEdgeRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the WAN-edge surface the appliance archetype publishes — uplink
    reads, the edge firewall triad, uplink wiring, and SD-WAN policy — so a
    test written against the appliance's shared subset runs here unchanged.
    Absent on carrier-aggregation cores (no 'active WAN uplink').
    `WanLinkAdmin` is deliberately NOT composed here: the lever is already
    encoded once on the core (`interfaces` + `enabled`), and a second
    label-scoped encoding would be the redundant-encoding smell SPLITS.md
    exists to catch."""
    routing: Router                      # reuse — WAN-uplink read surface (read-only)
    uplinks: ApplianceUplinks            # reuse — UplinkStatus (address, gateway, DNS, state) per uplink; de-branded name on landing (SPLITS, §6)
    uplink_ports: UplinkPorts            # reuse — declared uplink→switch-port wiring (testbed topology fact)
    l3_firewall: L3Firewall              # reuse — outbound/inbound/VPN rule triad, derived as interface ACLs (§6)
    sdwan_policy: SdwanPolicyManager     # reuse — SLA policies + uplink selection by composition (probe + track + policy routing); per-method (§6)

@runtime_checkable
class SwitchedRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the integrated-switch facet — small-branch models with an integrated
    switch, and switch service modules in modular chassis. Reuses the existing switch layer."""
    switch_ports: SwitchPorts            # reuse
    switch_vlans: SwitchVlans            # reuse
    spanning_tree: SpanningTree          # reuse
    port_poe: PortPoe                    # reuse (PoE-capable models)

@runtime_checkable
class CellularRouterDevice(ManagedRouterDevice, Protocol):
    """Adds a cellular WAN modem — LTE/5G radio and subscription state and the
    cellular interface. Branch, small-branch and industrial models; often
    without xDSL (a branch box with LTE backup and Ethernet or fibre access)."""
    cellular_wan: CellularWan            # NEW (tier) — LTE/5G modem state + config

@runtime_checkable
class DslRouterDevice(ManagedRouterDevice, Protocol):
    """Adds a built-in xDSL modem — line state and configuration. Small-branch
    and industrial models; often without cellular."""
    dsl_wan: DslWan                      # NEW (tier) — xDSL line state + config

@runtime_checkable
class PppRouterDevice(ManagedRouterDevice, Protocol):
    """Adds PPP/PPPoE sessions — configuration, status and reset. PPPoE rides
    xDSL and Ethernet or fibre access alike, so it is not tied to the modem
    tiers."""
    ppp: PppSession                      # NEW (tier) — PPP/PPPoE session config + status + reset

@runtime_checkable
class VoiceGatewayRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the voice-gateway facet — analog/digital voice ports (FXS/FXO/
    BRI/PRI), SIP trunk registration, and call-state reads. Present on the
    branch and teleworker platforms of 4/8 reviewed families and on all three
    trigger families; absent on carrier cores. (§6 Voice)"""
    voice: RouterVoice                   # NEW (tier) — port inventory + admin/oper state, trunk status, active calls

@runtime_checkable
class SecuredRouterDevice(ManagedRouterDevice, Protocol):
    """Adds the security bundles the appliance archetype carries as mandatory
    members — application-aware firewall, content filtering, intrusion and
    malware prevention — reused as-is. Licence- or platform-scoped where
    present; absent on carrier cores. The family evidence is in
    docs/architecture/managed-router-protocol-design.md (§2, §6)."""
    l7_firewall: L7Firewall              # reuse — application-match rules; per-method where no app engine
    content_filtering: ContentFiltering  # reuse — category + URL rules
    security: ThreatPrevention           # reuse — IPS/IDS mode, anti-malware, security events; per-method
```

**2026-12-04 — the core and the tiers as landed.** The managed-router scope
proposal (`docs/proposals/2026-12-04-managed-router-scope.md`) adds six core attributes
after `operator_login`: `probes: ReachabilityProbe` (P12), `flow_export:
FlowExport` (P13), `port_link: PortLink` (P14), `control_plane:
ControlPlaneProtection` (P15), `management_services: ManagementServices`
(P16) and `snmp_agent: SnmpAgent` (P17). Three tiers land, not registered: a
test pins against them with `isinstance`. `CellularRouterDevice` composes
`cellular_wan: CellularWan`, its read only (P18).
`DslRouterDevice` composes `dsl_wan: DslWan`, its read only (P19).
`PppRouterDevice` composes `wan_session: WanSession` in place of
`ppp: PppSession`: the read and the reset of a session, split off the CPE
gateway's `WanConnection`, with no session configuration on the router (P20).
The sketches above, and the "One new capability at seed" paragraph, stand as
the archetype was first designed.

Registration of the tier archetypes is **deferred to consumer evidence**: which
facet combinations become named commons device types depends on which the test
environment actually instantiates. The `register_device_type` purity gate runs
downstream, so a testbed can register a combined archetype plugin-local until a
second consumer justifies lifting it.

The three access-WAN tiers are separate because the access options do not
travel together: the recurring branch configurations include LTE without
xDSL, xDSL with LTE, and xDSL without LTE, and PPPoE runs over xDSL and over
Ethernet or fibre access. One bundled tier would make a model claim the
modem it lacks and refuse it per method.

**A lean base, deferred.** The device classes of §1 do nest in one place:
the carrier / aggregation class publishes the core minus the branch services
(on-box NAT, zone firewall, DHCP server and client, site-to-site VPN — the
cells SR OS answers ✗ and a carrier-metro platform of a branch family omits).
A lean base `ManagedRouterCoreDevice` holding the rest of the core, with
`ManagedRouterDevice` a strict superset of it, would let a test select the
aggregation class by type rather than meet its per-method refusals. It is
**deferred**: a handful of per-method refusals on one class is the
mechanism working as designed, and the extraction stays open without a
break — `ManagedRouterDevice` keeps its members and its `managed_router`
registration, every driver and test that satisfies it today still does,
and only the new base takes a new name. The trigger and the research it
needs are in §11 (question 9) and §12 (M52).

### Standalone switches — scoping note

Standalone switches sometimes present in the same estate are **not** modelled by
this archetype. Expectation:

- **Enterprise access/distribution switches** fold into the existing
  vendor-neutral `L2Switch` / `L3Switch` / `L3SwitchRouted` archetypes via a
  CLI/NETCONF driver. Those archetypes are capability-shaped and already
  anticipate on-box/structured-RPC switch families in `LEVELS.md`
  (`MacTableWhiteBox` note), so this is primarily a **driver** exercise, not a
  commons change.
- **EtherSwitch service modules** are the integrated-switch facet of a
  *router* — covered here by the `SwitchedRouterDevice` tier (§4), which reuses
  the same switch capability layer.
- **Carrier Metro-Ethernet switches** (EVC, QinQ, service-instance / pseudowire,
  MPLS L2VPN) exceed the enterprise `L2Switch`/`L3Switch` shape and are recorded
  as a **candidate `GAPS.md` entry** (`CarrierEthernet` / EVC capability) to
  assess separately on real test evidence.

## 5. Reuse vs. net-new

Dispositions are the *evaluated* result of the §6 zero-contract-change test,
not a presumption: **reuse** (as-is), **reuse + field / rename** (a
`SPLITS.md` entry, no new protocol), **extend** (a member added to an
existing protocol, rung 5), **new** (a capability no existing protocol owns,
rung 6), **defer** (a `GAPS.md` entry until a consumer), **new (tier)**
(lands with the first consumer of the tier).

| Concern | Capability | Disposition | X-vendor (of 8) | Notes |
| --- | --- | --- | :--: | --- |
| Interface admin + L3 identity | `RoutedInterfaces` (+ `RoutedInterface.enabled`) | **reuse + field** | 8 | one encoding of the lever, mirrors `SwitchPort.enabled`; fallbacks in §6 |
| RIB read | `RoutingRead` | reuse | 8 | `get_routing_table() -> [RouteEntry]`; per-VRF tagging in the row below |
| Static routes | `StaticRoutes` | reuse | 8 | per-entry CRUD |
| OSPF | `Ospf` | reuse | 8 | v3 per-method; all eight reference drivers implement v3 (VRP and Comware refuse it per value without a configured router ID) |
| BGP | `Bgp` | reuse | 8 | config + operational reads (per-method) |
| NAT | `ApplianceNat` | **reuse, rename on landing** | 7 + 1 ✗ | already outcome-shaped; §6 |
| ACL filtering | `SwitchAcl` | **reuse, rename on landing** | 8 | binding string = interface name, or `management`; §6 |
| Stateful / zone firewall | `FirewallZones` | reuse | 1 + 6 ◐ + 1 ✗ | zone membership + zone-pair policy = the ZBF shape; network members per-method (zones hold interfaces on every family but Junos); §6 |
| QoS by intent | `TrafficShaping` | reuse | 6 + 2 ◐ | `ShapingRule` = classify + mark + limit + priority; caps per-method; §6 |
| IPsec s2s + dynamic overlay | `SiteToSiteVpn` | reuse | 7 + 1 ◐ / 5 + 1 ◐ + 2 ✗ | s2s universal; overlay per-method; §6 |
| Per-interface DHCP (server / relay) | `InterfaceDhcp` | reuse | 8 | `InterfaceDhcpConfig` shares the appliance DHCP sub-models (`DhcpMode`, `DhcpOption`, `DhcpReservation`, `ReservedRange`); the pool bounds `pool_start` / `pool_end` as published; §6 |
| DHCP client | `DhcpClient` | reuse | 6 + 1 ◐ + 1 ✗ | ✗ on SR OS (the management port's, at boot / ZTP); ◐ on FortiOS (no release); the observed-lease members per-method on every family (§6) |
| FHRP | `GatewayRedundancy` | reuse | 8 | **VRRP-shaped** (HSRP/GLBP are Cisco-local) |
| One-shot reachability | `NetworkProbe` | reuse | ICMP 8, TCP 7, UDP 5 | on-box ping/traceroute; feeds `await_reachability`; §6 |
| Configured probe + result series | `ReachabilityProbe` | **defer (GAPS)** | 7 + 1 ◐ | IP SLA/NQA/RPM/TWAMP-class; reuse `PathMetrics` when it lands; §6 |
| Flow telemetry | `FlowExport` | **defer (GAPS)** | 7 + 1 ◐ | exporter config intent; needs a collector-side consumer; §6 |
| On-box packet capture | `PcapCapture` | **reuse; methods renamed (extend)** | 7 + 1 ◐ | device-vantage capture; the file is fetched off-box or pushed to the harness; §6 |
| NTP / syslog | `NtpConfig` / `SyslogConfig` | reuse | 8 | telemetry path = syslog (as appliance); `NtpConfig.get_sync_state` as published (§6) |
| Discovery | `Discovery` | reuse | 8 | LLDP-shaped |
| Model identity, running version | `DeviceInfo` | reuse | 8 / 8 | the model is the coverage axis; the running version is `software_version`, published with the CPE gateway design beside `manufacturer`, `serial_number`, `oui` and `hardware_version` (§6); management mode stays a driver fact (§8) |
| Config ownership | `ConfigOwnership` | reuse | n/a | monitored-vs-managed |
| Physical link state, speed, duplex (read) | `PortStatus` | reuse | 8 | the switch archetype's status read, unchanged; setting speed and duplex deferred (GAPS) |
| Interface MTU | `RoutedInterface.mtu` | **reuse + field** | 8 | defaulted `int | None = None` beside `enabled` |
| Routing table per routing instance | `RouteEntry.vrf` | **reuse + field** | 8 | defaulted `str \| None = None` (the global table), the shape `GAPS.md` 2026-06-14 pre-designed; a router returns every VRF's entries, tagged (§6) |
| Link aggregation | `LinkAggregation` | reuse | 7 + 1 ◐ | the switch archetype's LACP groups, on routed interfaces |
| WAN DHCP release / renew | `DhcpClient` | reuse | with the access-session row (6 + 1 ◐ + 1 ✗) | already on the core; ✗ on SR OS per method (§2) |
| Tunnel state | `SiteToSiteVpn.get_vpn_peers` | reuse | 6 + 2 ◐ | already on the core |
| Routing-peer reset | `BgpWhiteBox.reset_session` | **white-box, seeded** | 7 + 1 ◐ | a console lever no appliance publishes (§7) |
| Reload and readiness | `DeviceLifecycle.reset`, `wait_for_boot` | reuse | 8 | the CPE archetype's reset and boot wait, unchanged |
| Uptime, online state | `DeviceHealth` | reuse | 8 | the read-only base split off `DeviceManagement`, published with the CPE gateway design; its four further reads (processor, memory, processes, event log) are per-method where a family publishes none (§6) |
| Software image, configuration archive | `DeviceLifecycle` | **extend** | 8 | `upgrade_firmware` and the `bytes` archive as published with the CPE gateway design; the staged image members and the import's `replace` keyword added (§6) |
| Management-access filtering | `SwitchAcl` binding `management` | reuse, binding documented | 8 | an ordered filter on traffic to the device's own services (§6) |
| AAA-server registry | `AaaClient` (renamed `RadiusClient`, + `protocol`) | **extend + rename** | 8 | the one registry, per `SPLITS.md` 2026-06-15 (§6) |
| Operator login policy | `OperatorLogin` | **new** | 6 + 2 ◐ / 5 + 3 ◐ | login order with local fallback; command authorisation and accounting (§6) |
| Backup-WAN failover | `Router` + composition | reuse (tier) | 7 + 1 ◐ | `WanEdgeRouterDevice`; floating / tracked routes (§6 SD-WAN policy) |
| Cellular radio state, PPPoE session reset | `CellularWan`, `PppSession` | new (tier) | 5 + 2 ◐ + 1 ✗ / 6 + 1 ◐ + 1 ✗ | `CellularRouterDevice`, `PppRouterDevice` |
| WAN-uplink reads | `Router`, `ApplianceUplinks` | reuse (tier); `ApplianceUplinks` renamed on landing | n/a | `WanEdgeRouterDevice`; the two status records already coexist on the appliance (§6) |
| Uplink wiring | `UplinkPorts` | reuse (tier) | n/a | `WanEdgeRouterDevice`; testbed topology fact |
| Edge firewall triad | `L3Firewall` | reuse (tier) | 8 | `WanEdgeRouterDevice`; derived as interface ACLs on WAN / tunnel interfaces (§6) |
| SD-WAN policy (SLA + uplink selection) | `SdwanPolicyManager` | reuse (tier), by composition | 6 + 2 ◐ | `WanEdgeRouterDevice`; probe + track + policy routing; per-method (§6) |
| Security bundles | `L7Firewall` / `ContentFiltering` / `ThreatPrevention` | reuse (tier) | 5 + 2 ◐ + 1 ✗ | `SecuredRouterDevice` (§6) |
| Integrated switching | `SwitchPorts`/`SwitchVlans`/`SpanningTree`/`PortPoe` | reuse (tier) | 6 + 2 ◐ | `SwitchedRouterDevice` |
| Cellular WAN | `CellularWan` | **new (tier)** | 5 + 2 ◐ + 1 ✗ | `CellularRouterDevice` |
| xDSL WAN | `DslWan` | **new (tier)** | 4 + 2 ◐ + 2 ✗ | `DslRouterDevice` |
| PPP/PPPoE | `PppSession` | **new (tier)** | with access-WAN | `PppRouterDevice`; rides xDSL and Ethernet or fibre access |
| Voice gateway | `RouterVoice` | **new (tier)** | 4 | `VoiceGatewayRouterDevice`; 3/3 trigger families; §6 |

**2026-12-04 — dispositions changed by the managed-router scope proposal**
(`docs/proposals/2026-12-04-managed-router-scope.md`). The rows above stand as history.
Configured probe + result series: `ReachabilityProbe`, **new** (core); its
result is its own record, `ProbeState`, not `PathMetrics` (P12). Flow
telemetry: `FlowExport`, **new** (core); the export protocol is a field
(P13). Setting speed and duplex: `PortLink`, **new** (core); the read stays
on `PortStatus` (P14). Tunnel reset: `SiteToSiteVpnWhiteBox.reset_tunnel`,
**white-box, seeded** (P10). Cellular radio state: `CellularWan`, **new
(tier)**, read only (P18). PPPoE session reset and PPP/PPPoE: `WanSession`,
split off the CPE gateway's `WanConnection`, in place of `PppSession` (P20).
xDSL WAN: `DslWan`, **new (tier)**, read only (P19).

### Shared with the appliance

The functional overlap with the managed SD-WAN appliance is large, and the
management transport is not a protocol fact (§1). Read against
`SdwanApplianceDevice`'s seventeen members, the managed router covers every
one — by reuse, or by derivation from the capabilities it does compose:

| `SdwanApplianceDevice` member | Managed-router home | How |
| --- | --- | --- |
| `routing: Router` | `WanEdgeRouterDevice` | reuse as-is |
| `static_routes`, `bgp`, `vpn`, `traffic_shaping`, `appliance_nat`, `syslog`, `info`, `ownership` | core | reuse as-is |
| `uplinks` | `WanEdgeRouterDevice` | reuse; de-branded name on landing, by the NAT rule (§6, §12) |
| `uplink_ports` | `WanEdgeRouterDevice` | reuse as-is |
| `l3_firewall` | `WanEdgeRouterDevice` | reuse; the driver derives the triad as interface ACLs (§6) |
| `sdwan_policy` | `WanEdgeRouterDevice` | reuse; behaviour by composition, per-method (§6) |
| `l7_firewall`, `content_filtering`, `security` | `SecuredRouterDevice` | reuse as-is (§6) |
| `lan: ApplianceVlans` | derivable | `RoutedInterfaces` + `InterfaceDhcp` over the same DHCP sub-models; `ApplianceVlans` satisfiable by derivation (§6) |

A test step typed against any capability in the first six rows runs on both
archetypes without change. The unit of reuse is the capability protocol under
structural typing (the operations already work that way — `await_reachability`
is typed against `NetworkProbe`, the failover operation against `Router`), so
no shared base archetype is introduced: a superset relation fails on carrier
cores, and a common base would only help a step that needs several capabilities
at once, which consumers already express as structural slices. Revisit only if
implementation shows the same multi-capability step written twice.

### Boundary with the Linux twin

The mirror of the §5 "shared with the appliance" table. The twin
(`SdwanRouterDevice`, `linux_sdwan_router`) is a general-purpose host; the
managed router is a closed product (§1). Each row names a lever one side has
and what the other side uses instead.

| Lever | Linux twin | Managed router |
| --- | --- | --- |
| Connection table | `conntrack` (+ `ConntrackWhiteBox`) | none at sea level; nearest analogue a zone-firewall session-table white-box read (§12) |
| Per-`netdev` interface config (`ip addr/link/mtu/mac`) | `ip_interface` (`IpInterface`) | `interfaces: RoutedInterfaces` (+ `enabled`), the configured L3 object (§6) |
| NAT | iptables `nat` (`Nat`) | the outcome-shaped NAT capability (§6) |
| Interface administration | via host shell, `wan_admin: WanLinkAdmin` | published on the box, `interfaces` + `enabled` (§6) |
| Own-traffic capture | host `pcap: PcapCapture` (tcpdump) | `pcap: PcapCapture` on the box, file fetched off-box (§6); the traffic controller stays the wire vantage of record (`SPLITS.md` 2026-06-15) |

The twin keeps its host levers and their `*WhiteBox` extensions unchanged.

## 6. Modelling decisions

Each call below runs under three rules: **test a zero-contract-change
derivation in the driver before accepting any contract change** (the rule the
review skill applies to every proposal); the archetype boundary is the
published operation set (§1, §1); management mode and transport are driver
facts that never enter a shape (§8). Where a call records fallbacks, the order
is the implementer's ladder and the condition that would move down it is
stated.

### Interface admin — one encoding, on the configured object
The universal, defining lever is "administratively bring **any** interface
up/down and read its state." Three existing surfaces carry the verb:
`WanLinkAdmin` (`bring_wan_down(label)` / `bring_wan_up(label)`, an opaque
label a router driver could treat as an interface name), `SwitchPort.enabled`
(admin state on the switch's configured port object), and `RoutedInterfaces`
(`list/get/set_interface` over `RoutedInterface(name, mode, ip_address,
subnet, vlan_id)` — the SVI / routed-port / loopback surface of the L3-switch
archetype, which is exactly a router's interface surface).

**Decision: `RoutedInterfaces`, with a defaulted `enabled: bool = True` field
on `RoutedInterface`.** One object carries L3 identity *and* admin state,
mirroring `SwitchPort.enabled`; `get_interface` reads the configured state
back; interface configuration (address, mode, VLAN) comes with it. A defaulted
field is not source-breaking for the L3 switch that already composes the
capability. Two conventions travel with the field, in the same `SPLITS.md`
entry (§12):

- **Dynamically addressed interfaces.** A DHCP-client or PPPoE WAN interface
  has no static address. `ip_address` / `subnet` read back as the current
  address, empty when unassigned; a write with empty addressing leaves the
  interface's addressing untouched, so admin state can be set on any interface
  without inventing an address.
- **One encoding.** `WanEdgeRouterDevice` does not add `WanLinkAdmin` on top
  (§4); the lever exists once, on the configured object.

**What would overturn it.** The §9 conformance run of the first driver over
the four interface kinds — a routed port with a static address, a DHCP-client
or PPPoE WAN interface, a loopback, an SVI or sub-interface — must round-trip
`enabled` on each without the driver writing an address it was not given. If
that fails, the fallbacks in order are `WanLinkAdmin` with the label as the
interface name (zero contract change; its docstring's "host-substrate lever"
framing becomes a `SPLITS.md` note; costs the configuration read), and
only then a new `InterfaceAdmin`, justified solely by an admin-versus-
operational state read neither surface carries. An operational-state read
beyond the WAN-edge tier's `Router.get_wan_interface_status` is a `GAPS.md`
entry (§12), not a seed member.

Two consequences of a *configured* object as the lever (§8): a
controller-owned instance can satisfy it through a controller push — faithful,
but a configuration transaction at controller latency, never an operational
lever — and a convergence measurement therefore keeps its act on the traffic
controller regardless of who owns the box, the `SPLITS.md` 2026-06-12
rationale unchanged.

**Where a routed interface has a switch-port counterpart.** On `L3Switch`,
which composes both `SwitchPorts` and `RoutedInterfaces`, a routed port is
visible through both, and both carry `enabled`. Amended at the method-grain
review (M67, §6 "Method grain"): `set_interface` writes `enabled` where the
interface carries its own administrative leaf — every router interface, and an
SVI on a CLI-managed switch. Where the interface's administrative state is its
port's (a routed port on an L3 switch) or absent (an SVI on an API-managed
switch, whose routing-interface object has no administrative field and links a
routed interface to its port), `set_interface` refuses per value an `enabled`
that differs from what the device holds, and `SwitchPorts.set_port` is the
lever, so the two writers never meet on one leaf. On a managed router with no
switch-port counterpart (the core), `RoutedInterface.enabled` is the only
encoding. **Overturned** by a switch family whose routed port carries an
administrative leaf separate from the port's. M3's `SPLITS.md` entry records
this.

### LAN side — the L3-switch split; `ApplianceVlans` derivable
The appliance's `lan: ApplianceVlans` folds VLAN, gateway address and DHCP into
one `VlanConfig`. The L3-switch design split the same intent into
`RoutedInterfaces` (L3 identity) + `InterfaceDhcp` (`InterfaceDhcpConfig`) over
the **same DHCP sub-models** — `DhcpMode`, `DhcpOption`, `DhcpReservation`,
`ReservedRange`. The router takes the split: its interface set (routed ports,
loopbacks, SVIs) is not VLAN-keyed. Model-level reuse is therefore complete —
the 2026-09-03 `ReservedRange` work and any appliance DHCP test port to the
router unchanged — and a driver may additionally satisfy `ApplianceVlans` **by
derivation** (list the SVIs with their VLAN id and DHCP) if an appliance-written
LAN test needs it; no contract change. The derivation is the
portable direction that exists today; the end-state reshape in the other
direction — the appliance composing the pair and `ApplianceVlans` retired — is
recorded as a `SPLITS.md` candidate with its trigger and prerequisites (§12),
and `ApplianceVlans` keeps its name until then (§6 WAN-edge surface).

`InterfaceDhcp` at stage 4: the per-interface binding is a driver mapping, and
two families bend it. A OneOS6 pool serves the interface whose subnet holds it
(there is no per-interface binding, and server mode needs the interface
address); the SR OS local server is platform-scoped (7450 ESS, 7750 SR, VSR;
relay elsewhere) and its fixed reservations need a local user database, so a
reservation is refused per value. The losses per family are in §8.

### WAN-edge surface — the appliance's, reused
Three appliance members fit a WAN-edge router unchanged; a fourth,
`sdwan_policy`, fits by composition and has the next subsection to itself:

- **`L3Firewall`** — the outbound / inbound / VPN rule triad over `L3Rule`. The
  2026-06-14 `SPLITS.md` entry kept the triad off switches as "gateway-shaped";
  a WAN edge *is* a gateway. A router driver derives it as ACLs: outbound =
  the LAN-to-WAN direction on the WAN interfaces, inbound = WAN ingress, VPN =
  the tunnel interfaces. This puts two rule records on one archetype
  (`SwitchAclRule` on the core's interface-bound ACL, `L3Rule` on the tier) —
  the price of appliance-test reuse, recorded in §12, and consistent with that
  entry's decision to keep the two records separate.
- **`ApplianceUplinks`** — `UplinkStatus` (address, gateway, DNS, state) per
  uplink; richer than `Router`'s `LinkStatus`. The appliance already composes
  both reads, so composing both here adds no new redundancy. The router
  composes it as its **own** surface, so the NAT rule applies: the name is
  de-branded on landing (§12). `ApplianceVlans` is the contrast case — the
  router only derives it as a view, so it keeps its name.
- **`UplinkPorts`** — the declared uplink→switch-port wiring, a testbed
  topology fact with no vendor in it; the placement work reads it on any WAN
  edge.

### SD-WAN policy — behaviour by composition, on the WAN-edge tier
`SdwanPolicyManager` has no *native object* on a managed router: no platform
in the reviewed set carries an "SLA policy" or an "uplink selection rule" as a
single configuration entity on its own management plane (a controller fronting
the box may — that is the appliance archetype's driver path, §8). That does not exclude it. The contract
names **behaviour** — steer the flows matching `FlowMatch` to
`preferred_uplink` while `performance_class` (an `SLAPolicy` of latency /
jitter / loss thresholds) is met and fail over when it is not; carry
default-routed traffic on the default uplink — and every reviewed family but
FortiOS and SR OS composes exactly that behaviour from primitives it *does*
publish: a configured probe (IP SLA / NQA / RPM / RTR), a track object bound
to the probe's threshold state, and policy routing whose next hop is
conditioned on the track (IOS-XE `set ip next-hop verify-availability …
track`; VRP policy routing and static routes with `track nqa`; OneOS6 RTR
probes, object tracking and track-conditioned policy routing, all base-OS
features, with the native SD-WAN form the licensed option; Junos RPM +
ip-monitoring; Comware NQA + track + PBR; RouterOS netwatch + routing marks,
scripted, ◐). FortiOS carries the object natively as SD-WAN rules; SR OS
tracks static next hops by BFD or a CPE check but has no track-conditioned
policy routing (◐). That is 6 ✓ + 2 ◐ — the strong-majority bar of §2 — so
`sdwan_policy` is composed on `WanEdgeRouterDevice` with per-method
unsupported-capability. The OneOS6 cell is graded from the *OneOS6 Data
Book*; no stage-4 reference driver exercises it, because `sdwan_policy` sits
on the tier.

A sequence of CLI steps is a **mechanism**, and mechanisms never enter the
contract: this is the DMVPN / ADVPN / DSVPN argument again, and in truth every
capability on a CLI-managed router is "a sequence of CLI steps" (a NAT rule is
an ACL, a pool and an interface binding). What makes a composed implementation
legitimate is the general rule in §8; applied here:

- **Fidelity, not approximation.** `configure_sla_policy` maps onto probe
  thresholds and `set_uplink_selection` onto track-conditioned policy routing
  with the contract's meaning intact. The appliance review's VeloCloud finding
  draws the line: where a platform steers on fixed built-in classes only, the
  driver raises unsupported-capability rather than approximating with knobs
  that mean something else.
- **Reads from device state.** `get_uplink_selection`, `get_sla_policies`
  and `get_default_uplink` reconstruct the applied policy from the primitives
  on the box — which requires the driver to name what it writes after the rule
  and policy names it was given (route-map entries, probes, tracks), a
  driver-contract note in §12. A driver-side ledger alone is not a read of
  device state: it lies after an out-of-band change, and `ConfigOwnership`
  exists precisely to say whether this session owns the writes.
- **A failed apply raises naming the step.** A multi-step apply on an
  immediate-apply CLI is not atomic. A step that fails midway raises naming
  the step and the driver puts nothing back: the steps applied before it
  stay, or, where the write goes through a commit (the IOS-XE candidate
  datastore or the OneOS6 NETCONF transaction where enabled), the as-found
  policy stays. A test that continues reads the policy (§8 Failure outcomes).
- **Per-method.** `apply_policy(dict)` stays the vendor-shaped escape hatch
  (unsupported unless the driver documents a schema); `get_application_flows`
  needs an application engine (NBAR / NetStream application awareness / DPI —
  per platform); `set_active_active_vpn` maps onto concurrently active overlay
  tunnels with ECMP or policy routing, per platform.

### Security bundles — a tier, reused as-is
`L7Firewall`, `ContentFiltering` and `ThreatPrevention` are appliance members.
They are not universal on routers — but they are not cloud-only either: IOS-XE publishes
Unified Threat Defense (Snort IPS/IDS, URL filtering) on the ISR 4000 /
Catalyst 8000 classes under a security licence; NetEngine AR V300R019 publishes
IPS and URL filtering ("Deep Security"); Junos SRX and FortiOS carry full UTM;
Comware 7 publishes licensed IPS and URL filtering on its larger MSR models;
OneOS6 has DPI and application recognition but no IPS or anti-malware; SR OS
has Application Assurance (application identification, URL filtering) on the
7750 and VSR with an ISA, and no IPS; RouterOS has none. 5 ✓ + 2 ◐ + 1 ✗,
platform- and licence-scoped inside each family, and only partial on one
trigger family (OneOS6) — a **tier**, `SecuredRouterDevice` (§4),
reusing the three capabilities as-is so that every appliance security test
ports unchanged. Lands on the first router security test (§12).

### NAT — reuse the outcome-shaped capability, rename on landing
The set exhibits **five attachment models** for the same outcomes: interface
inside/outside (IOS-XE / VRP / Comware / OneOS6), zone-pair rule-sets (Junos),
policy/VIP objects (FortiOS), a global rule chain (RouterOS), subscriber CGN
pools (Nokia). A neutral NAT contract must therefore be keyed to the
**outcome** — source/overload (PAT), static 1:1, destination/port-forward —
never the attachment. `ApplianceNat` (`OneToOneNatRule` / `OneToManyNatRule` /
`PortForwardRule`, each a list-replace) is *already* outcome-shaped, so the
first driver reuses it **as-is**; the de-branded name (`EdgeNat` / `NatRules`,
models shared, both edge archetypes migrated) is the `SPLITS.md` generalisation
that lands *with* this archetype rather than before it.

SR OS is ✗ for the three outcome lists: its NAT is large-scale NAT on an
ISA/ESA card, a static 1:1 mapping exists only as a deterministic prefix map
(mappable in principle, declined as a list replace with a paired read), and a
port forward is an exec action outside the configuration, so every member
raises. On every family but the appliance-shaped ones, a NAT entry
translates and admission is the ACL or the zone firewall:
`OneToOneNatRule.allowed_inbound` and `PortForwardRule.allowed_remote_cidrs`
are appliance-shaped, so a driver refuses a value it cannot enforce, or
records that the entry does not enforce it (the lossy list, §8). NAT entries
carry no name on IOS-XE and OneOS6 (a rule reads back named after its
mapping), and Comware's 1:1 mappings are global, so the 1:1 list shares one
uplink.

**2026-12-04 — the inbound allowance of a 1:1 rule.** For
`OneToOneNatRule.allowed_inbound` the alternative "records that the entry does
not enforce it" of the passage above no longer applies: a family that cannot
hold an allowance refuses a non-empty list per value (the harmonisation
proposal's Design delta (2026-12-04) (f), the maintainer's decision). The
sentence stands as written for `PortForwardRule.allowed_remote_cidrs`, which
that decision does not change. The record above stands as written.

**2026-12-04 — outbound source NAT and the translation read.** The
source/overload outcome this section names has its own list on `NatRules`:
`set_outbound_rules` / `get_outbound_rules` over `OutboundNatRule` (one rule
per uplink, keyed by the uplink; ports always rewritten; `translated_address`
`None` for the uplink's own address). The translation table is a typed core
read, `get_translations()` over `NatTranslation`, with no clear, in place of
the NAT white-box candidate of §7 (`docs/proposals/2026-12-04-managed-router-scope.md`,
P1 and P2). Outbound translation has one writer per device: on a device whose
`NatRules` writes outbound rules, `FirewallZones.set_zone_defaults` refuses
`masquerade=True` per value (P1); the CPE and CPE gateway archetypes keep the
flag. The record above stands as written.

**2026-12-05 — outbound source NAT in two pairs, one meaning each.** The
rule list above read two ways across the reference drivers: the rules the
driver manages on a device with a rule table, and the translation state of
each uplink on a device where translation is a setting of the uplink. By the
maintainer's decision of 2026-12-05, each kind of device has its own pair.
`set_outbound_rules` / `get_outbound_rules` serve a device whose outbound
source translation is a table of rules: the list is the rules the member
manages, and the empty list means it holds no rule, not that nothing is
translated. `get_uplink_translation` / `set_uplink_translation` over
`UplinkTranslation` (`uplink`, `state`) serve a device whose outbound
source translation is a setting of each uplink: every uplink the device
holds is listed with its `UplinkTranslationState` (`OWN_ADDRESS`,
`UNTRANSLATED`, `OTHER`; `None` where the device does not publish it), a
default the device holds included, and a write changes one uplink; an
uplink whose state is `OTHER` or `None` is refused per value before any
write. A device
of the other kind refuses a pair whole with `NotSupportedError`
(`docs/proposals/2026-12-04-managed-router-scope.md`, Design delta
(2026-12-05)). The paragraph above stands as written.

**2026-12-06 — one writer covers both pairs.** By the maintainer's decision
of 2026-12-06 (PR #115 review), outbound translation has one writer per
device: on a device whose `NatRules` writes outbound translation, by either
pair (`set_outbound_rules` or `set_uplink_translation`),
`FirewallZones.set_zone_defaults` refuses `masquerade=True` per value.
By the maintainer's decision of the same day, `UplinkTranslationState`
gains `UNKNOWN`, a translation word the driver does not recognise, never
raised and never mapped to another state; `set_uplink_translation` refuses
an uplink in that state per value, as for `OTHER`.

### ACL filtering vs. zone firewall — two shapes, both already modelled
Two distinct concepts, kept separate (the `SwitchAcl`-vs-`FirewallZones`
precedent), and **both have an existing contract**:

- **ACL filtering** (8/8) — an ordered rule list bound to an interface +
  direction. `SwitchAcl.set_acl(binding, direction, rules)` binds to a
  free-form string documented as "a port or `vlan:<id>`"; binding to an
  interface name is a **zero-contract-change** derivation. Reuse as-is; the
  de-branded name (`AccessLists`) is a `SPLITS.md` rename on landing.
- **The ACL contract** (confirmed by the maintainer at stage 4, and stated in
  the `AccessLists` docstring, M6). A list is ordered, the first matching
  rule decides, and **traffic no rule matches is denied**. Every non-empty
  list is closed, in each address family the binding filters, by an explicit
  deny-all closing element the driver writes and the read strips (unless the
  lists the binding holds have no other rule: it is then returned as the
  deny-all rule it is) — never by leaving a list empty. An empty rule list removes the filter: every slot the
  driver owns for the binding is unbound and the driver's objects are
  deleted, while objects it did not write survive. `get_acl` on any
  fail-open state — an unbound address family, a missing or empty list (from
  2027-01-01 only where the traffic is shown to pass: the delta of that date), a
  closing element that is not an active deny-all (disabled, negated or
  narrowed), or a vendor default that passes unmatched traffic — returns the
  rules followed by an allow-any rule, so a read after the write does not
  match the rules written.
  The contract does not rest on vendor defaults, which differ: the implicit
  deny closes a list on IOS-XE, Junos and OneOS6; VRP's traffic filter and
  Comware's packet filter permit unmatched traffic; FortiOS local-in and
  RouterOS chains are open by default; the SR OS management access filter's
  default action is to ignore the match. Every reference driver writes the
  close explicitly, whatever its family's default.
- **Stateful / zone firewall** (1 ✓ + 6 ◐ + 1 ✗) — return-traffic admission
  with per-session state, expressed by **behaviour**. `FirewallZones` already
  models zone CRUD, interface/network membership, zone defaults, and
  **zone-pair forwarding policy** (`set_forwarding(src_zone, dst_zone,
  action)`) — the shape IOS-XE zone-pairs, VRP zones/interzones with ASPF,
  and Junos security zones share. Reuse it; the shape held on every family
  that has zones, with these per-method limits. Zones hold interfaces only
  on IOS-XE, VRP, OneOS6, Comware, FortiOS and RouterOS, and only Junos
  holds networks (address books), so `add_zone_network` is per-method
  unsupported. Forward defaults are per interzone (VRP), the device's global
  policy (Junos) or an implicit drop between zones (IOS-XE, Comware, OneOS6),
  not per zone, and several families have no reject action. RouterOS maps
  zones onto interface lists (◐). OneOS6 implements zones where the ACS
  licence is active, and its writes fail on an unlicensed unit. SR OS has
  the AA stateful firewall, per subscriber and without zones, and raises on
  every member. The masquerade / MSS-clamp toggles on `set_zone_defaults` are
  per-method on routers (FortiOS sets NAT and MSS per policy). Whether an
  accepted direction is stateful is unstated in the contract: Comware's
  driver writes a stateless permit, OneOS6's inspects. A new
  `StatefulFirewall` is introduced only if the zone shape fails on a trigger
  family; at stage 4 it did not. Keep it **distinct** from the ACL —
  stateless ordered filtering and stateful admission are different shapes on
  different subsets of the fleet.

**Management-access filtering is a binding of the same ACL.** Every reviewed
family restricts who reaches its own management services with an ordered
filter on traffic *to the device*, and the filter matches the service by
protocol and port: IOS-XE, VRP, Comware 7 and OneOS6 bind an ACL per service
(service-level ACLs for NETCONF/RESTCONF, `access-class` on the VTY lines,
the HTTP/HTTPS and SNMP ACL options; on OneOS6 a source-address list per
service for Telnet, SSH, SCP, SNMP and NETCONF, with no binding for the web
GUI); Junos filters on the loopback, SR OS with its management access
filter, FortiOS with local-in policy and RouterOS with the input chain —
each one ordered list for the whole device. So the binding
**`management`** on the de-branded ACL capability carries it:
`set_acl("management", AclDirection.INGRESS, rules)`, the service expressed by
each `SwitchAclRule`'s `protocol` and `dst_port`, which the rule already has.
A per-service platform's driver splits the rules by service; the narrower
binding `management:<service>` is accepted where a test needs one service
alone. Nothing about the contract changes but the documented binding values,
which the M6 docstring already touches (rung 1: a driver mapping, recorded).
The rung-6 alternative — a per-service prefix list on a new capability —
fails on the evidence: only RouterOS publishes a plain per-service prefix list
as its primary form (and it has the input chain as well), and a prefix list
cannot say "deny this source, permit the rest of its subnet" the way the
families' ordered filters can.

Two stage-4 notes on the binding. The whole-device forms (the Junos loopback
filter, the RouterOS input chain, FortiOS local-in) filter every packet to
the device, routing protocols included, and the contract closes each address
family the binding filters: a closed IPv4-only `management` list therefore
also closes IPv6 (on Junos it drops neighbour discovery, OSPFv3 and BGP over
IPv6 unless the list admits them). OneOS6's local access list and its ZBF
management zone also filter all traffic to the device, so the driver uses the
per-service lists instead. VRP's web server takes an IPv4 list only, and no
IPv6 web access is documented.

**2026-12-04 — the SNMP source restriction moves to the community.** For
SNMP, the rejection of a per-service source list above is reversed on new
evidence: on most reviewed families the restriction attaches to the SNMP
community, and three router reference drivers refuse the SNMP `management`
binding for that reason; they keep refusing it. The restriction is `SnmpCommunity.allowed_sources` on the new core capability
`SnmpAgent` (`docs/proposals/2026-12-04-managed-router-scope.md`, P17). A family with
both filters keeps both, and neither `SnmpAgent.set_communities` nor
`AccessLists.set_acl` writes the other's object. The `management` binding
stands as written for every other service.

The WAN-edge tier's `L3Firewall` triad (§6 WAN-edge surface) is not a third
filtering shape: it is a derivation over this interface-bound ACL, with the
triad's three lists mapped onto WAN and tunnel interfaces, kept so that
appliance-written firewall tests run on a WAN-edge router unchanged.

### QoS — `TrafficShaping` already carries the intent
QoS is present on 8/8 but is the **most model-divergent** capability in the
set: MQC class/policy-maps (IOS-XE / VRP / Comware), CBQ/CB-WFQ/LLQ (OneOS6),
Junos CoS, Nokia H-QoS, FortiOS shaping-policies, RouterOS mangle+HTB. The
neutral contract must express **intent** — *classify on a match, mark DSCP,
rate-limit, prioritise* — and expose none of the policy-map / queue-tree
machinery. `ShapingRule(name, match_type, value, bandwidth_limit_kbps,
dscp_tag, priority)` already carries **all four verbs**, so `TrafficShaping.set_shaping_rules` *is* the intent-level QoS
contract. Reuse it. Per-method: the appliance-shaped `set_uplink_bandwidth`
maps to a WAN-interface shaper, `set_global_client_bandwidth` is unsupported
(already 2/5 on appliances), and application-ID `match_type` values are
supported only where the platform has an application engine (per-value
unsupported, as for the appliance). The name is a de-branding candidate, not a
blocker.

### VPN — reuse `SiteToSiteVpn` for both static and dynamic overlay
`SiteToSiteVpn` is already neutral (role/hubs/subnets + peer status,
name-referenced, crypto-param-free) and its hub/spoke role model fits
dynamic-overlay topologies. Static IPsec s2s is universal; the dynamic-overlay
*behaviour* (automatic spoke-to-spoke shortcut) is 5 ✓ + 1 ◐ + 2 ✗ via
**incompatible mechanisms** — NHRP (DMVPN, and OneOS6's shortcut over
multipoint GRE), IKEv2 shortcut exchange (ADVPN), VAM registration (Comware
ADVPN), FortiOS shortcut offers, DSVPN — and present on all three trigger
families: OneOS6's NHRP shortcut is encrypted only in combination with its
SD-WAN IPsec group mode and runs over IPv4 (◐), and its dynamic virtual
tunnel interface is the hub-side IPsec template. The contract carries the
behaviour, never a mechanism; the Nokia and MikroTik drivers raise
unsupported-capability for the overlay read, and the OneOS6 driver
implements it. SR OS static tunnels, each with its own security policy, have
no projection onto the role / hubs / subnets model, so the SR OS driver
reads tunnel state only and raises on the configuration, exclusion and
path-metric members. A shortcut-status read stays a "grow on evidence"
addition.

Contract notes from stage 4, per method:

- `get_vpn_path_metrics` has no past window on any CLI family: IOS-XE, VRP,
  OneOS6, Junos and Comware measure a forward window with a probe per peer
  (no MOS), FortiOS reports the SD-WAN health check's current values, and
  RouterOS has none (its active peers carry counters and state only), so it
  raises.
- `set_vpn_exclusions` names flows, not an attachment point. Drivers derive
  the LAN side from the advertised subnets, and the breakout exit needs a
  point-to-point uplink or a next hop the contract does not carry.
- `VpnHub.use_default_route` has no per-hub form on IOS-XE. FortiOS and
  RouterOS dial one hub per spoke (further hubs are refused per value);
  Comware registers with at most two VAM servers.

### Reachability — one-shot now, configured probes deferred
- **`NetworkProbe`** (reuse, on the core). Every reviewed family originates
  `ping`/`traceroute` from the box, so a router driver satisfies the one-shot
  contract with no contract change — and
  `testoperations.waiting.await_reachability`, which is typed against
  `NetworkProbe`, then works from the router's vantage unchanged. This is the
  first-consumer path. Per member, the reference drivers found: ICMP
  (`icmp_can_reach`) on all eight; TCP (`tcp_can_connect`) on seven —
  FortiOS publishes none, OneOS6 and SR OS use the Telnet client, RouterOS a
  transient Netwatch TCP entry; UDP (`udp_can_reach`) on five (IOS-XE, VRP,
  OneOS6, Junos, Comware), each a configured-probe type run once. FortiOS,
  SR OS and RouterOS raise per method for the members they lack.
- **`ReachabilityProbe`** (**GAPS-deferred**). The configured-probe surface
  (IP SLA / NQA / RPM / TWAMP: a probe the router *keeps running* plus a result
  series) is a genuinely different shape — config + operational read — and
  7 ✓ + 1 ◐ across the set — and it has no consumer. The repo's bar
  (`HeldPrefixes` landed on first consumer evidence, the BGP awaits were
  deferred without it) says defer. When it lands: the result record reuses **`PathMetrics`**
  (latency/jitter/loss, already the return type of `Router.get_wan_path_metrics`
  and `SiteToSiteVpn.get_vpn_path_metrics`), and the `SPLITS.md` 2026-08-10
  rule applies — two members may share one model, never one member two
  meanings.

**2026-12-04 — `ReachabilityProbe` lands, core.** The configured probe is a
core capability (`probes: ReachabilityProbe`), with the approved managed-router
request as its consumer (intent I25): `set_probe` / `get_probe` /
`list_probes` / `remove_probe` over `ProbeConfig` (ICMP echo only), and
`get_probe_state` over `ProbeState` (`reachable`, the plane's own verdict,
`None` before a first result; `rtt_ms`; `loss_percent`). The result does not
reuse `PathMetrics`: its `jitter_ms` and `link_name` are required, and an echo
probe has neither. A static route may follow a probe (`StaticRoute.probe`),
and `remove_probe` refuses while one does; a family that replaces a probe by
delete-and-re-create records, in a `lossy:` line with its source, the window
in which such a route is withdrawn (`docs/proposals/2026-12-04-managed-router-scope.md`,
P12). The one-shot `icmp_can_reach` gains keyword-only `size`, `source`,
`vrf` and `dont_fragment` inputs (P5). The bullets above stand as history.

### Flow telemetry — deferred
`FlowExport` (exporter config: collector, sampling, timeouts) is 7 ✓ + 1 ◐
and has no existing overlap — and no consumer. A test that asserts on exported
flows needs a collector on the harness side that does not exist either.
**GAPS-deferred** until that test appears; the design note (protocol is a
driver detail; sFlow's packet-sampling semantics are a driver note, not a
contract fork) carries over unchanged.

**2026-12-04 — `FlowExport` lands, core.** The exporter is a core capability
(`flow_export: FlowExport`), with the approved managed-router request as its
consumer (intent I24): `set_flow_export` / `get_flow_export` over
`FlowExportConfig` (one collector, its address and port, the exported
interfaces, a source address and a sampling rate; `None` removes the export;
from 2027-01-01 the source may be an interface, `source_interface`).
The design note above is reversed: the export protocol is a field
(`FlowExportProtocol`: NetFlow v5, NetFlow v9, IPFIX), because a test decodes
what it captures; sFlow is not a member, and there is no flow-cache read
(`docs/proposals/2026-12-04-managed-router-scope.md`, P13). The paragraph above stands as
history.

### On-box packet capture — the device vantage
**Decision: `pcap: PcapCapture` on the core, its tool-named methods renamed
(an `extend`, §12), per-method unsupported.**

Own-traffic capture is one of the operations that define the class (§1). A
managed router captures to a file on its own management plane: Embedded
Packet Capture on IOS-XE 17.x, `capture-packet` on VRP, mirror-destination
pcap on SR OS (7750 SR and 7705 SAR), `packet-capture` on Comware 7, the
packet-capture entries on FortiOS (a `config firewall sniffer` entry, which
is the Monitor's "packet capture entry" by inference (§8), created, then
started, stopped and downloaded as a PCAP file by its id; `diagnose
sniffer` is the text-only CLI path), `/tool
sniffer` on RouterOS, and OneOS6's capture session, exported "in the
standard .pcap format" (*OneOS6 Data Book* Ed. 17.1
§13.3.6.4) — seven ✓ — with Junos (full datapath capture on SRX, RE-bound <!-- neutrality: allow -->
only on MX) as ◐. That clears the strong-majority bar. The Junos driver
implements the three methods and records the MX limit; a family that cannot
capture on a given platform raises unsupported-capability per method.

**The OneOS6 cell and the core threshold — settled.** The design argued that
capture on the core did not rest on the OneOS6 cell, which no public source
then settled. At stage 4 the *OneOS6 Data Book* settled it as ✓: the file is
available after the capture stops, is overwritten when the next capture
starts, and is pulled over SCP. Capture is therefore on all three trigger
families.

**Why the router carries it beside the traffic controller.** The traffic
controller sees every frame on the wire between two devices; the router sees
what *it* forwarded, marked, translated or dropped. The two vantages disagree
exactly when a test cares — a DSCP remark applied on egress, a NAT
translation, a packet the zone firewall admitted or refused. The traffic
controller stays the **wire vantage of record** (`SPLITS.md` 2026-06-15); the
router adds the **device vantage**. Archetypes that do not publish capture —
the dashboard-only appliance families, switches that only mirror — do not
compose it; a console-bearing edge that publishes it may satisfy the same
capability (§7).

**Shape.** `PcapCapture` is a lifecycle-plus-raw-read contract
(`start_tcpdump(interface, port, output_file, filters) -> handle`,
`stop_tcpdump(handle)`, `tshark_read_pcap(fname, …) -> str`; the
capture-analysis family design records that framing). A router driver
satisfies its shape: `start`/`stop` drive the on-box capture session with the
handle as the session name, and the read obtains the finished file and runs
tshark on the harness host. The file reaches the harness one of two ways:
**pulled** — the box keeps the file and the driver fetches it (SCP/SFTP/TFTP,
whatever the platform offers: IOS-XE, VRP, OneOS6, Comware 7 local files,
RouterOS, FortiOS) — or **pushed** — the box streams the capture to a file URL it is
given (SR OS `mirror-dest` pcap, which buffers on the CPM and transfers over
FTP or TFTP; Comware 7's `write url` form), in which case the driver passes a
harness-side file server as the destination and reads the file there. The capture-analysis operations
(`path_placement`, `marking_observation`) then run over a router vantage
unchanged, and `capture_shared_window` can bracket a router capture beside a
traffic-controller capture in one shared window.

**The method names are de-branded here.** They carry tools a router never
runs, and the rule that de-brands `ApplianceNat`, `ApplianceUplinks` and
`SwitchAcl` with this archetype (rename when the archetype composes the
capability as its own surface, §12 M7) applies to `PcapCapture` equally.
`start_capture`, `stop_capture` and `read_capture` are added with the current
signatures; `start_tcpdump`, `stop_tcpdump` and `tshark_read_pcap` stay
declared for the deprecation period and delegate. A protocol method rename
adds a member, so the row is an `extend`: every `PcapCapture` implementer
(the host, client, traffic and voice archetypes' drivers) adds the three new
names, each a one-line delegation, in the release that lands it (§12 M37).
M35 is recorded as `deprecate` because it lands in the same release as an
`extend` of its own protocol (M33), whose migration line already has every
implementer adding members (the CPE gateway design recorded the
`verify_booting` rename, M29 here, the same way beside its `DeviceLifecycle`
extension); `PcapCapture` has no such
extension here, so its rename is the `extend` (`docs/proposals/README.md`,
"How rung 5 is done").

**Limits (driver notes, not contract shape).** On-box capture is buffer- and
count-bounded, may be CPU-punted and rate-limited, is control-plane-only on
some carrier platforms (Junos MX), and is never a line-rate instrument; the
file must be fetched off-box before it is read (§8). The reference drivers
add, per family: Comware captures incoming packets only, so a capture misses
the egress remark and the NAT the device-vantage argument above cites; OneOS6
and VRP keep 64 bytes of each packet by default (headers, not payloads); a
VRP capture runs to its own bound (at most 300 s or 1000 packets, no early
stop); SR OS needs classic-engine switching authorised in the operator's
profile, and its capture mirrors the whole port; FortiOS filters a capture
by its entry's host, port and protocol fields only (an IPv6 host is refused
per value), keeps the entry until a read with `rm_pcap` removes it after a
good decode (a refused download or a failed decode leaves it, so the read
can be retried; a start rejected after the create leaves it, its id named
in the error), and on 7.0.x ends a capture at 4000 packets by default;
RouterOS has one
sniffer, which stops at its file limit and writes PCAPNG from 7.20. The full
list is in §8, lossy mappings.

### Placement of the charter operations — the placement ladder

Every operation the charter adds is placed on the cheapest rung of the
placement ladder (`docs/archetypes/README.md`) that genuinely fits:

| Operation | Rung | Home | Why no cheaper rung |
| --- | --- | --- | --- |
| Link state, speed, duplex (read) | 2 reuse | `PortStatus` | — |
| Link aggregation | 2 reuse | `LinkAggregation` | — |
| WAN DHCP release / renew | 2 reuse | `DhcpClient` | — |
| Tunnel state | 2 reuse | `SiteToSiteVpn.get_vpn_peers` | — |
| Backup-WAN failover | 2 reuse (tier) | `Router` + composition | — |
| Routing table per routing instance | 3 defaulted field | `RouteEntry.vrf: str \| None = None` | no capability reads another VRF's table; a defaulted field keeps every `RoutingRead` implementer compiling. It is the field `GAPS.md` 2026-06-14 pre-designed, landing ahead of the rest of that design (below) |
| Interface MTU | 3 defaulted field | `RoutedInterface.mtu: int \| None = None` | the rung-2 candidate `IpInterface.get_interface_mtu_size` / `set_interface_mtu_size` carries the concern but is a host-substrate lever, kept off a closed router (§5 Boundary with the Linux twin); the configured L3 interface already carries `enabled`, and the MTU is one more attribute of it |
| Routing-peer reset | 4 white-box | `BgpWhiteBox.reset_session(peer)` | a lever, not an intent; no appliance publishes it, so a `Bgp` member would break every appliance driver |
| Reload and readiness | 2 reuse | `DeviceLifecycle.reset(method)`, `wait_for_boot(timeout_s)` | — |
| Firmware upgrade in one action; configuration export / import | 2 reuse | `DeviceLifecycle.upgrade_firmware(image: ImageSource)`, `export_configuration() -> bytes`, `import_configuration(archive: bytes, …)` | — (published with the CPE gateway design; a router driver realises `upgrade_firmware` as its own `stage_image`, `activate_image` and `reset`, in that order) |
| Image list / stage / activate / roll back; merge on import | 5 extend | `DeviceLifecycle.list_images`, `stage_image(image: ImageSource)`, `activate_image`, `rollback_image`; `import_configuration`'s `replace: bool = True` keyword | no capability carries them; `DeviceLifecycle` owns the device's lifecycle concern and already holds the one-action upgrade, of which the staged members are the finer grain, so a new capability is not earned. A family that upgrades in one action and publishes no staged images (most CPE gateway families) raises `NotSupportedError` from the four staged members, and a family whose import only replaces refuses `replace=False` per value |
| Running version | 2 reuse | `DeviceInfo.software_version` | — (published with the CPE gateway design, beside `manufacturer`, `serial_number`, `oui` and `hardware_version`) |
| Uptime, online state | 2 reuse | `DeviceHealth` | — (the read-only base split off `DeviceManagement`, published with the CPE gateway design with four further reads: processor, memory, processes, event log) |
| Management-access filtering | 1 driver-only | `SwitchAcl` binding `management` (and `management:<service>`) | an ordered filter on traffic to the device, the shape every family publishes (above); only the documented binding values change, in the M6 docstring |
| AAA-server registry (RADIUS and TACACS+) | 3 defaulted field + 5 extend + 5 deprecate | `RadiusServerConfig.protocol`; `add_server` / `update_server` gain `protocol`; `RadiusClient` → `AaaClient` | `RadiusClient` is the device's AAA-server registry (`SPLITS.md` 2026-06-15), not a switch-only one; a second registry would be two points of control over one backing object, the clobber that decision exists to prevent. TACACS+ enters as a protocol value; `L2Switch` drivers accept the keyword and reject TACACS+ where the family has none |
| Operator login order with local fallback; command authorisation; accounting | 6 new capability | `OperatorLogin` | no protocol owns operator login policy: the registry owns which servers exist, not how operators log in. It references registry servers by name, as `WifiBss` does, so the registry stays single. Placing it on the registry instead would push three permanent stubs onto every `L2Switch` driver whose family keeps operator login in a cloud dashboard |
| SNMP agent access (communities, v3 users) | deferred | `GAPS.md` (M19) | the source restriction is the `management` binding; community and user configuration waits for a test that needs it |
| Capture method names | 5 extend | `PcapCapture.start_capture` / `stop_capture` / `read_capture` | the de-brand rule of M7 (above, On-box packet capture); a method rename adds members |
| Boot detection | 2 reuse | `DeviceLifecycle.verify_booting` | — (the rename of `verify_cpe_is_booting`, the only CPE-branded name the router would implement, published with the CPE gateway design; the old name is declared for the deprecation period and delegates) |
| PPPoE session reset; cellular radio state | 6 new capability (tier) | `PppSession`, `CellularWan` | the access-WAN tiers' own capabilities (§4) |
| First-hop redundancy configuration (group, virtual address, priority role, interface) | 2 reuse | `GatewayRedundancy` (`list_groups` / `get_group` / `set_group` over `RedundancyGroup`) | — |
| First-hop redundancy operational state (which member is active) | deferred | `GAPS.md` (M47) | `GatewayRedundancy` is configuration-only; an operational read is a sea-level addition that lands on the first test asserting convergence, as an `extend` or a defaulted field on the group record |
| Forced first-hop failover | white-box candidate | `GatewayRedundancyWhiteBox` (§7) | a lever with no intent-level equivalent; recorded as a candidate, not seeded |
| Setting speed and duplex; control-plane protection; management-plane posture | deferred | `GAPS.md` (M39–M41) | the demand reads negotiation from both ends; control-plane policies differ in shape per family; posture is a checklist, verified from the test host |

**2026-12-04 — placements changed by the managed-router scope proposal**
(`docs/proposals/2026-12-04-managed-router-scope.md`). The rows above stand as history;
these replace their placement:

| Operation | Rung | Home | Item and note |
| --- | --- | --- | --- |
| SNMP agent access (communities) | 6 new capability | `SnmpAgent` (`set_communities` / `get_communities`), the source restriction on the community | P17; version 3 users stay in `GAPS.md`, to land with a version 3 `SnmpClient` |
| Cellular radio state | 6 new capability (tier) | `CellularWan` on `CellularRouterDevice`, read only | P18 |
| PPPoE session reset | 5 extend (split) | `WanSession`, split off `WanConnection`, on `PppRouterDevice` | P20; no `PppSession`, no session configuration on the router |
| First-hop redundancy operational state | 5 extend | `GatewayRedundancy.get_group_status` over `RedundancyGroupStatus` | P8 |
| Forced first-hop failover | withdrawn | — | P8; a test forces one with `set_group` or the group's interface set administratively down |
| Tunnel reset | 4 white-box | `SiteToSiteVpnWhiteBox.reset_tunnel(peer)` | P10 |
| Setting speed and duplex | 6 new capability | `PortLink` | P14; the read stays on `PortStatus` |
| Control-plane protection | 6 new capability | `ControlPlaneProtection`, the counters read only | P15; the limit is test-bed provisioning |
| Management-plane posture | 6 new capability | `ManagementServices`, the service states read only | P16; stored secrets and defaults stay in `GAPS.md` |

Posture is no longer verified from the test host alone. A scan from a test
host sees only what is reachable from that host's side through the
management filters: a service that is enabled but filtered, or enabled on
another interface or in another routing instance, reads as closed. A UDP
service that answers nothing to an unauthenticated request cannot be told
from a closed port. And a scan only infers the configured state. The device's
own read, `ManagementServices.list_services`, says what the device is
configured to accept, and the scan stays the complementary check of what a
host can reach (P16, review condition C5). SNMP agent configuration is
therefore no longer deferred with M19, as "What became of
`ManagementAccess`" below records.

**`DhcpClient` on a router (stage 4).** The WAN client's
`observe_lease` / `release_observed_lease` members are unsupported on every
reviewed family, because the client is the interface's own addressing mode,
not a separate lease the device observes; they are per-method unsupported on
this archetype, and the members are appliance-shaped. The release and renew
levers vary: release is a configuration toggle on VRP and OneOS6 (the client
stays off until renew turns it back on); Comware and OneOS6 renew by
re-running the client (a new DISCOVER, not a unicast RENEW); FortiOS
publishes a renew but no release (◐); SR OS has no in-band client (✗).

**`DeviceLifecycle`, extended.** The CPE gateway design published the
one-action upgrade and the configuration archive (its row M19); this
design adds the staged image members and the import's `replace` keyword
(`SPLITS.md` 2026-12-01):

```python
class DeviceLifecycle(Protocol):
    # as published: verify_booting (verify_cpe_is_booting deprecated, delegating),
    # wait_for_boot, factory_reset, reset, finalize_boot
    def upgrade_firmware(self, image: ImageSource) -> None: ...     # as published; on a router: stage_image, activate_image, reset
    # added
    def list_images(self) -> list[SoftwareImage]: ...                # image_id, version, running, next_boot
    def stage_image(self, image: ImageSource) -> str: ...            # returns an image id
    def activate_image(self, image_id: str, *, restart: bool = False) -> None: ...  # at the next reset, or at once (2027-01-01)
    def rollback_image(self, *, restart: bool = False) -> None: ...
    def commit_image(self) -> None: ...                              # 2027-01-01: keeps an image the family takes back otherwise
    # as published, the keyword added
    def export_configuration(self) -> bytes: ...                     # the family's own archive, opaque
    def import_configuration(self, archive: bytes, replace: bool = True) -> None: ...
```

**Decision.** One protocol holds both image shapes. `upgrade_firmware` stays
the one-action member; a router driver realises it as its own `stage_image`,
`activate_image` and `reset`, in that order, each step named in a rejection,
and it is confirmed by `wait_for_boot` and then `DeviceInfo.software_version`.
`stage_image` takes the `ImageSource` `upgrade_firmware` takes, so the image's
address and its optional `checksum_sha256` have one home: where *image*
carries a checksum the transfer is verified against it and a mismatch raises
naming the step. A family that upgrades in one action (the CPE gateway
families) raises `NotSupportedError` from the staged members (four; five from
2027-01-01, with `commit_image`). Overturned
by a family whose staged image state `SoftwareImage` cannot carry, which would
make the staged members a capability of their own.

**Decision.** The import takes `replace: bool = True`: with it the device's
configuration becomes the archive, without it the archive is merged into the
configuration the device holds. Every router family takes a configuration
either whole or merged; a family whose import only replaces (the CPE gateway
families) refuses `replace=False` per value, before any I/O. One member with a
defaulted keyword rather than a second member every implementer answers.
Overturned by a family whose merge and replace cannot share one member's
stated outcomes (§8 Failure outcomes).

The archive is `bytes`, opaque to the contract, like a white-box raw read: a
test round-trips it (export, change, import, compare), it never interprets
it. A family whose configuration is text hands that text encoded. The module
docstring has no CPE framing: the contract is any device's boot, reset,
software and configuration lifecycle.

**What the reference drivers found in the image writes.** Two-bank families
(OneOS6, FortiOS) cannot run "activate, roll back, activate a third": staging
a third image replaces the rollback target. OneOS6 and Junos OS publish no
read of a pending boot switch, so `next_boot` rests on the driver's own
record, and a family whose pending switch is invisible needs device-side,
boot-scoped state for it (the OneOS6 driver keeps a marker file on the
device), because driver memory would let a fresh driver overwrite the
activated bank. RouterOS keeps no previous image outside RouterBOARD NAND
partitions; rollback after the reboot re-activates the staged previous
package. An SR OS image is a directory of runtime files, under a same-version
rule for fallbacks. A Comware package id does not survive decompress-and-
delete. IOS-XE install mode activates only with a reload, so the driver uses
bundle-mode boot variables.

**`DeviceHealth`**, composed as published (the read-only base split off
`DeviceManagement` with the CPE gateway design, its row M14, recorded in
`SPLITS.md` by its row M16; `DeviceManagement` inherits it, its row M15):

```python
class DeviceHealth(Protocol):
    def is_online(self) -> bool: ...
    def get_seconds_uptime(self) -> float: ...
    def read_cpu_load(self) -> CpuLoad: ...                    # percent, load_average_1m
    def read_memory_utilization(self) -> MemoryUtilization: ...
    def read_running_processes(self) -> list[ProcessInfo]: ...
    def read_log_entries(self) -> list[EventLogEntry]: ...     # a line that is not a syslog entry is left out
```

A router family maps its published read onto each model; a figure the family
does not publish is `None` where the model allows it, and a read the family
does not publish at all raises `NotSupportedError`. This design neither
extends nor splits the protocol. Overturned by a router health figure the
models cannot carry, which would widen the model by a defaulted field, as the
CPE gateway design states for `CpuLoad`.

**`DeviceInfo`**, composed as published (the CPE gateway design, its row M18):

```python
class DeviceInfo(Protocol):
    @property
    def model(self) -> str: ...
    @property
    def manufacturer(self) -> str: ...          # NotSupportedError where no field is published
    @property
    def serial_number(self) -> str: ...         # NotSupportedError where no field is published
    @property
    def software_version(self) -> str: ...      # the running software version, as the device publishes it
    @property
    def oui(self) -> str | None: ...
    @property
    def hardware_version(self) -> str | None: ...
```

A router family reads each property from its published inventory or version
read; nothing is filled from a constant the device does not print, and a
property whose field the family does not print raises the unsupported case
(`manufacturer`, `serial_number`) or is `None` (`oui`, `hardware_version`).
Overturned by a test that needs such a property on a family that does not
print it, which would take it from a source outside the device (the test-bed
inventory), still not from a constant.

**`NtpConfig.get_sync_state`** and **`InterfaceDhcpConfig.pool_start` /
`pool_end`**, composed as published (the CPE gateway design, its rows M23 and
M25). `get_sync_state() -> NtpSyncState` (status, server, offset, last
synchronisation) reads the family's published association or status, and
raises `NotSupportedError` where none is published. The pool bounds are
written as the pool's range where the family has a range setting; a family
without one raises `NotSupportedError` before any write when either bound is
not `None`, never ignoring a bound, and a reserved range outside the bounds
is `ValueError` before any write. `get_interface_dhcp` returns the held
bounds, `None` where the pool is the whole subnet. Neither changes the
protocol; the losses per family are §8 lines.

**`AaaClient`** (`RadiusClient` renamed, the old name a deprecated alias;
`RadiusServerConfig` → `AaaServerConfig` likewise):

```python
class AaaProtocol(StrEnum):
    RADIUS = "radius"
    TACACS_PLUS = "tacacs+"

class AaaClient(Protocol):
    def add_server(self, name: str, address: str, secret: str,
                   port: int | None = None,            # None = the protocol's default port
                   acct_port: int | None = None,
                   protocol: AaaProtocol = AaaProtocol.RADIUS) -> None: ...
    def update_server(self, name: str, *, …, protocol: AaaProtocol | None = None) -> None: ...
    # remove_server, list_servers, get_server, test_server_reachable as today
```

`AaaServerConfig` gains `protocol: AaaProtocol = AaaProtocol.RADIUS`. The
`port` default widens from `1812` to "the protocol's default", so a TACACS+
server does not inherit a RADIUS port; callers passing a port are unaffected.

The registry at stage 4: `test_server_reachable` has no on-demand request on
OneOS6 or RouterOS (per-method unsupported); the Junos test takes the secret
in clear, so only servers registered in the session can be probed, and has
no TACACS+ form; SR OS reports its periodic health check. The docstring's
"sentinel user" request has no form on these families. Ports: SR OS RADIUS
ports are protocol-wide, a OneOS6 RADIUS server carries one port (no
accounting port), RouterOS accounting is service-wide, and a OneOS6 host
carries one definition per protocol.

**`OperatorLogin`** (sketch; the review settles the signatures):

```python
class LocalAccounts(Enum):     # a plain Enum: never equal to a server name
    LOCAL = "local"            # the device's own accounts

LOCAL_ACCOUNTS: Final = LocalAccounts.LOCAL   # neutrality: allow (an enum member)
LoginSource = str | LocalAccounts   # a registered server name, or the device's own accounts (more members since: the deltas of 2026-12-26 and 2027-01-01)

class OperatorLogin(Protocol):
    def get_login_order(self) -> list[LoginSource]: ...
    def set_login_order(self, order: list[LoginSource]) -> None: ...  # registry server names, then the local accounts as the fallback
    def get_command_authorization(self) -> list[LoginSource]: ...     # [LOCAL_ACCOUNTS] = local privilege levels only
    def set_command_authorization(self, order: list[LoginSource]) -> None: ...
    def get_accounting(self) -> list[str]: ...                        # [] = no accounting
    def set_accounting(self, servers: list[str]) -> None: ...
```

Every source is a server name registered on `AaaClient` or `LOCAL_ACCOUNTS`; the
driver builds the family's method list or server group from them.
Per-method, or per value, unsupported where a family lacks a form. The
reference drivers found:

- **FortiOS** — authorization is the administrator profile a TACACS+ server
  returns at login, not a per-command check; TACACS+ accounting is a separate
  setting (up to three servers, each with its own key); the local fallback is
  a local administrator account, first or last, never absent.
- **RouterOS** — RADIUS only, with no TACACS+ client; the local database is
  always consulted first and RADIUS only for a user it does not hold, which
  is not a fallback for unreachable servers; authorization is the user group
  returned at login; accounting covers login and logout.
- **OneOS6** — authorization and session and command accounting are TACACS+
  only; local-first and no-local orders exist for RADIUS only.
- **Junos and SR OS** — a login order names methods, holding every
  registered server of a method in registry order, one run each; a subset or
  an interleaving is refused per value. On SR OS the command-authorization
  local fallback is the login order's `local` method, so the two lists are
  coupled.
- **Comware** — the login-order write also sets the VTY lines'
  authentication mode, a side effect the driver records.

**What became of `ManagementAccess`.** The round-1 design proposed one new
capability for four things. The review traced each to an owner: source
restriction is a binding of the ACL capability, the server registry is
`RadiusClient`'s (renamed), SNMP agent configuration stays deferred with
M19, and what remains — how operators log in, what their commands are
authorised against, where their sessions are accounted — is one concern with
no owner, **operator login policy**. That residue is `OperatorLogin`, a
consumer of the registry rather than a second registry.

**The per-VRF read and the pre-designed VRF shape.** `GAPS.md` 2026-06-14
pre-designed multi-VRF as an optional `vrf: str | None = None` field on the
routed interfaces, static routes, routing reads and OSPF, plus a `vrf`
selector on the reads. This design lands the field on `RouteEntry` only, in
that entry's name and type, and leaves the selector and the configuration
fields to that entry's trigger (a test asserting per-VRF segmentation). What
the read means meanwhile: a router's driver returns every VRF's routes, each
tagged, so a test can assert what a VRF holds; it cannot place an interface
in a VRF through the contract, because `RoutedInterfaces` stays scoped to the
global table until the gap lands. The `GAPS.md` entry is updated at landing
to record that the read field arrived first (§12 M42).

**2026-12-26 — the selector lands for OSPF and BGP.** The members of `Ospf` and `Bgp` take the
keyword `vrf`, and those of `Ospf` the version (`docs/proposals/2026-12-25-routing-processes.md`,
P1 to P3). It is an argument and not the pre-designed field on the OSPF record, since `None`, the
neighbours and the router IDs carry no record. The routing read keeps every table, each entry
tagged; `Bgp.get_learned_routes` returns those of the one instance named. `RoutedInterfaces`
still names no instance. The paragraph above stands as history.

### Voice gateway — a fourth optional tier
Voice is 4/8 across the reviewed set (IOS-XE, VRP, Comware, OneOS6) — below
the core bar — but **present on every trigger family**: analog and digital
voice ports (FXS/FXO/BRI/PRI), SIP trunking, and on OneOS6 an embedded SBC;
on IOS-XE and VRP it is platform-scoped to the branch classes with voice DSP
hardware. Below the core bar but universal on the trigger set, it is an
optional tier: `VoiceGatewayRouterDevice` (§4) with one new tier capability,
**`RouterVoice`**, landing with the first voice-gateway consumer at `GAPS.md`
priority medium.

Shape at that point (recorded now so the tier is self-documenting): voice-port
inventory with admin/oper state per port (FXS/FXO/BRI/PRI), SIP trunk /
registration status, and an active-call count — reads and the port admin
lever. **Call-routing configuration** (dial-peers / route patterns / number
manipulation) is the most vendor-divergent surface in the domain and is
**deferred** as a separate entry. The existing voice contracts do not fit:
`SipServer` is a registrar/PBX on a Linux host (users, voicemail, RTP-engine
stats), `SipPhone` an endpoint; `RouterVoice` reuses their SIP vocabulary
where it matches (e.g. the `get_active_calls` reading) and shares no
archetype.

### Method grain (design question 11)

Design question 11 (added to the public question sets on 2026-10-15) was
applied to the 26 capabilities of `ManagedRouterDevice`: 39 writes and 11
levers on the eight reference families, and ruled on by the maintainer
(Review record, 2026-10-18).
Atomicity is decided at three levels:

- **L1, the shape:** the Atomic and Orthogonal checks on the member set; only
  a split or a merge changes it. An orchestration across members (a sequence
  over time, an input derived from another capability) is an L1 question too.
- **L2, the driver:** a documented mechanism that closes a window is a
  condition on the driver.
- **L3, the family:** a window no documented mechanism avoids is a `lossy:`
  line with its source (§8).

An in-flight window is not a shape defect until L2 is exhausted. Each
decision below names its level. Where the analysis found a condition
particular to the decision, the bullet states it; every other bullet is
overturned only by the general rule of its level, marked "(general rule)":

- **L1:** a member in range comes to write a part of the decision's concern
  (question 11's Orthogonal check), or the Orchestration check finds a
  sequence or derived input the decision does not place.
- **L2:** the vendor section the mechanism rests on does not hold; the window
  then returns as an L3 `lossy:` line of that family.
- **L3:** the family documents a mechanism that avoids the window; the window
  then becomes an L2 condition.

A per-family refusal is placed at L1: it is an outcome of the Orthogonal and
Covered checks with no member change.

- **`AaaClient`.**
  - [L1] `add_server` stays core and whole, as the coarser member the split
    members would define: it writes the entry and its parameters. A finer
    member, a server entry without its parameters (`register_server(name,
    address)`, with `update_server` setting them), holds on five of the eight
    families; a trigger family requires the secret with the entry, so it is
    below the core threshold. It is recorded and kept local (`SPLITS.md`,
    2026-10-18); its trigger is a second consumer that needs a server entry
    without its parameters. `add_server` is kept, not split, because it is
    released and the families that require the secret have no other route to
    the end state. Overturned if every family holds the entry without its
    parameters; `add_server` is then `register_server` followed by
    `update_server` everywhere and is split through rung 5.
  - [L1] On RouterOS login accounting is one switch for every server, so
    `add_server` and `update_server` refuse per value an entry without an
    accounting port while it is on, and an entry with one while it is off: the
    accounting switch belongs to the login service, not to the entry. The
    docstrings name the remedy (login accounting off first, or an accounting
    port). Overturned if RouterOS documents an accounting setting per entry.
  - [L2] OneOS6 `update_server` adds a changed address on the same protocol
    to the held group before removing the old one. (general rule)
  - [L2] On a protocol change IOS-XE, VRP and Comware write the other
    protocol's entry before removing the held one: two objects, so the
    server stays registered. That one name may be held by both objects is
    unverified. A device that refuses it rejects the new entry's first line,
    the held entry stays, and the protocol change never succeeds on that
    device, with or without the secret. A rejection later in the sequence
    leaves the name on both objects, an exception to one entry per name
    that exists only after a rejected change: the name reads twice, the
    complete entry first (address and every key line printed; on Comware a
    key line of every kind the scheme writes), then the entry that prints
    an address, then RADIUS, and `get_server` returns the first;
    `remove_server` removes both (the contract's failure-outcome paragraph
    of `update_server`; the *failure outcome* line of each family, §8). The
    working entry is never hidden where the read shows its address and
    every key line; where the held entry is keyed in a place the read does
    not show (a global key, a per-server key form, a scheme missing a
    kind), a change to RADIUS cut short after its address line reads the
    half-written RADIUS entry.
  - [L3] FortiOS keeps delete-first: a protocol change deletes the held
    entry before creating the other, with the secret given or the held one
    read in plain (the documented `?plain-text-password=1` read; refused per
    value where that read is refused or gives no plain value). The two
    tables are documented, one name in both at once is not, and a user
    group names its member servers by name alone; its `lossy:` line, §8.
    Overturned if Fortinet documents one name in both tables at once; the
    order then becomes an L2 condition.
  - [L3] A changed port or protocol on OneOS6 removes the held definition
    before writing the new one: the Data Book allows one definition per host
    and protocol, and a login method names its group by name alone, so
    nothing is written under the held name first (its `lossy:` line, §8).
    (general rule)
- **`AccessLists`.**
  - [L1] `set_acl` stays whole: the list and its binding slot have one writer
    each. Shared slots are answered by ordering (FortiOS, RouterOS), by filter
    lists (Junos) and by SR OS's per-value refusal. A split into a named-list
    member and a binding member was considered and declined: it removes no
    window, and FortiOS holds no unbound list.
  - [L2] A replace never leaves a bound list missing where the family
    documents a way. Each family uses its own mechanism: another generation
    bound beside the held one (Comware), a generation swap in one command (VRP
    management slots), an in-place edit by sequence number (IOS-XE IPv4
    lists, and IPv6 lists where a number is free: the next bullet), a block
    moved ahead before the held one goes (FortiOS), one retargeted jump
    (RouterOS), or one commit (Junos, SR OS). (general rule)
  - [L2] **IOS-XE IPv4 in-place edit.** The IPv4 sequence-numbering guide
    (IOS XE Release 3E) documents placement by number, removal by `no <n>`,
    the duplicate rules (an entry identical to a held one but for its
    number changes nothing; a number already held is refused),
    `ip access-list resequence`, and the numbers as `show ip access-lists`
    prints them (they are "not nvgened"). The driver reads the numbers from
    that show and never enters a kept entry again: kept entries keep their
    held numbers and are not sent, each new entry is added at a free number
    between its neighbours', each dropped entry is removed by its number,
    and where no number is free between two kept entries the list is
    resequenced first (a planned resequence is always sent, even when
    nothing else changes in that list, since the binding's other lists are
    numbered from it). The edit holds one guarantee per line: after every
    line a packet meets the held or the new verdict, and the list is never
    empty (the guide: "An interface with an empty access list applied to it
    permits all traffic"); where an in-place edit would leave it empty for a
    moment under every order of the steps, the list is rebuilt instead
    (below). Because the numbers are not saved, a reload reverts each IPv4
    list to the default numbering on its own: an L3 window with its
    `lossy:` line (§8), after which the first replace rebuilds where reason
    6 or 7 below holds; for IPv6 whether the numbers survive a reload is
    unverified. (general rule)
  - [L2] **IOS-XE IPv6 reading.** The IPv6 ACL guide (Cisco IOS, 15.2S)
    prints `[sequence value]` in the `permit` and `deny` syntax and an
    example listing entries by `sequence`; it states no placement, removal,
    duplicate rule or resequence. The driver reads the IPv4 rules as holding
    for IPv6 (inferred) and writes the keyword leading where the syntax
    prints it trailing (inferred), and edits a bound IPv6 list in place as
    it does an IPv4 one, without the resequence step. This rests on that
    reading, not on a documented mechanism. Overturned if a Cisco document
    or an observation on a 17.x device shows that placement or removal by
    the number does not hold; the IPv6 edit then returns as an L3 window
    (the list rebuilt on every replace).
  - [L3] **IOS-XE rebuild windows.** Where the edit cannot reach the new
    list, the driver rebuilds the list in place on that call, and only for
    one of eight recorded reasons; the binding then points at a missing or
    partial list for a moment, and a missing list passes every packet. Each
    reason is a window of the `lossy:` rebuild line (§8):
    1. the list is held as the other kind (standard or extended): the edit
       adds and removes entries in a list of the kind it writes, and no
       source read changes a list's kind in place; closes if Cisco
       documents one;
    2. the list's show and running-configuration reads disagree on its
       entries, so its numbers are not known: a read condition, kept as a
       `lossy:` line; closes only with a read that gives the numbers;
    3. the list holds a remark or an entry the driver never writes, or a new
       rule carries a remark, and the list does not already hold the new
       list exactly: no sequence number is stated for a remark; closes if
       Cisco documents a remark placed by number;
    4. the entries the list keeps would change their relative order:
       nothing documented reorders entries in place (a kept entry cannot be
       entered again, and a resequence keeps the order); closes if Cisco
       documents a move of an entry;
    5. an entry other than the closing deny-all is held at 2147483647: the
       close would be refused there (a number already held is refused); a
       driver decision (the close always stands at 2147483647, the one place
       the read strips it), kept as a `lossy:` line;
    6. an in-place edit would leave the list with no entry for a moment:
       the empty list permits all traffic. The driver tries four orders of
       the in-place steps and rebuilds only where none keeps the list
       non-empty with every packet on the held or the new verdict, in two
       shapes: (a) the new list is the close alone and the list holds a
       deny-all it drops (the close's duplicate) but no other deny entry;
       (b) the close is the list's only held entry, the new list's first new
       entry is a deny-all, and it adds no other deny entry. In both the
       close and a deny-all are one entry under the duplicate rule, so
       neither can go in while the other stands. A driver decision (one
       close form), kept as a `lossy:` line, that closes only with a second
       close form;
    7. a kept rule's copies stand at different numbers, or out of order,
       across the binding's lists (an IPv4 list resequenced while its IPv6
       twin keeps entries, lists written by another writer, kept entries in
       order within each list but not across them); the IPv6 list, or the
       later service's, gives way: a driver decision (a rule keeps one
       number in every list of its binding, so the read merges its copies),
       kept as a `lossy:` line; the resequence case closes if an IPv6
       resequence is documented;
    8. no number is free between two kept entries of an IPv6 list, or of an
       IPv4 list already resequenced on that call: no IPv6 resequence is
       documented, and the driver resequences once per call; the IPv6 case
       closes if an IPv6 resequence is documented.
  - [L3] Mixed moments remain on Comware, FortiOS and IOS-XE (an in-place
    edit meets the held or the new verdict, never neither). VRP's interface
    binding is undone first. OneOS6 binds the other generation over the
    held one, a re-bind its Data Book does not document, and its entry
    editing can neither place nor delete a rule's remark. The OneOS6 line is
    overturned if the Data Book documents either; the others follow the
    general rule.
- **`Bgp`.**
  - [L1] `set_bgp_config` stays whole and states its failure outcome.
    (general rule)
  - [L2] RouterOS writes only the networks that differ. (general rule)
  - [L1] The `reset_session` lever is unchanged. (general rule)
- **`DeviceLifecycle`.**
  - [L1] `rollback_image` stays whole, a driver member. Its retirement to a
    `testoperations` operation over `list_images` and `activate_image` was
    conditional on one family-neutral choice rule (the running image when
    another image is `next_boot`, otherwise the single listed image that is
    not running) reproducing every family's member. The reference drivers
    showed it does not: with an image pending, rule and drivers agree on all
    eight; with none pending and another image staged but never activated,
    IOS-XE, VRP, Comware, Junos and RouterOS raise (IOS-XE: unless its boot
    list holds a fallback entry, which then boots next), SR OS re-selects the
    running image, and FortiOS and OneOS6 take the other slot (§8, each
    family's `rollback_image` line). "Previous image" is each family's own
    notion, which `SoftwareImage` does not carry. Overturned by a
    `SoftwareImage` notion of "previous" that every family can fill, or by a
    choice rule verified on all eight families.
  - [L1] `import_configuration` returns at the acknowledgement of its
    activation step, as `reset` does: on a family that restarts to take the
    configuration (VRP, OneOS6, FortiOS, RouterOS), the configuration is held
    once the caller's `wait_for_boot` returns, the same promise as `reset`'s.
    The import-then-boot sequence is a `testoperations` operation. (general
    rule)
  - [L1] Image install, reset and boot wait are an orchestration across
    members, owned by the caller. (general rule)
  - [L3] On IOS-XE and SR OS, `activate_image` has a boot-list moment with no
    traffic effect. (general rule)
- **`DhcpClient`.** [L1] Unchanged. Release, renew and the lease wait are the
  caller's sequence. (general rule)
- **`GatewayRedundancy`.**
  - [L2] A changed virtual address is added before the old one goes
    (Comware), replaced in one commit (Junos), or enabled once addressed
    (RouterOS). (general rule)
  - [L3] On OneOS6 the group has no virtual address between `no address` and
    the new `address`. Overturned if the Data Book states that an added
    address becomes the main one once the old one is removed.
- **`FirewallZones`.**
  - [L1] `add_zone(name, *, default_input: DefaultAction, default_forward:
    DefaultAction, default_output: DefaultAction)` is split from `create_zone`
    and is core: it holds on seven families, every trigger family among them,
    and SR OS has no zones. The keyword names are `Zone`'s field names.
    Masquerade and MSS clamping stay `set_zone_defaults`': their off state
    needs no object on any zone family. `create_zone(Zone)` is deprecated at
    rung 5 and delegates to the split members. Membership and networks get
    one writer each, the inverse pairs. Overturned if a trigger family, or
    enough families to leave fewer than five, cannot hold the zone with its
    defaults and no members (the core threshold).
  - [L1] The three default actions stay in creation by the Covered rule. A
    zone's fixed initial default needs another member's object, and one
    family of eight holds it (no trigger family); a fixed-defaults
    `add_zone(name)` is therefore not added. Overturned if most ratified
    families and every trigger family can hold a zone without its default
    objects.
  - [L1] **Router-portable zone value set.** A managed-router suite keeps
    its zone values inside the set every zone family holds: the input
    default `accept` or `drop`, the output default `accept`, the forward
    default `drop`, and a zone pair's action `accept` or `drop`; no
    `reject`, no zone networks, no masquerade and no MSS clamping. The output
    default is `accept` alone because FortiOS does not police the unit's own
    traffic and refuses an output `drop` per value. `FirewallZones` is shared
    with the CPE archetype, whose model carries the wider values, and most
    router families refuse those per value, so a suite outside the set is not
    portable across routers. The contract keeps the wider values; whether a shared capability
    should publish values most of its families refuse is open (§11).
    Overturned if the router families come to hold the wider values (a
    ratified family set on which they hold).
  - [L1] No coarser one-call member is added. Overturned by a named consumer
    need.
  - [L1] `add_zone_network` and `remove_zone_network` are refused on the six
    families whose zones keep only interfaces, and on SR OS. Overturned if a
    family documents zone networks.
  - [L1] `set_forwarding` stays whole; on VRP an interzone's first value
    stays in creation by the Covered rule. (general rule)
  - [L2] RouterOS writes only the named zone's rules. FortiOS keeps the
    zone's local-in entries ahead of the management block, the worked example
    of L2: a refusal was expected, and an ordering in the driver closed the
    window. RouterOS keeps the 1:1 source NAT entries ahead of masquerade.
    (general rule)
- **`InterfaceDhcp`.**
  - [L1] **The pool is explicit input.** On seven families `set_interface_dhcp`
    took the pool's network and router from the interface's address, an input
    derived from another capability. `InterfaceDhcpConfig` gains `network` and
    `gateway` (defaulted fields on the released switch model, M62; the derived
    form deprecated at rung 5, M69): with both given the driver writes them as
    the pool and does not check them against the interface (one without the
    other is `ValueError` before any I/O); while they are absent the driver
    keeps deriving them, the deprecated form, and after the period they are
    required in server mode. The derivation becomes a `testoperations`
    operation (the address read, then the write). Overturned if the interface's
    address becomes `InterfaceDhcp`'s own concern, so that the pool is no
    longer an input derived from another capability.
    *Amended 2026-12-26*
    (`docs/proposals/2026-12-25-router-and-switch-records.md`, P6): `gateway`
    is the list `gateways`, never required: `[]` beside a *network* is a pool
    that hands out no gateway. Gateways without a *network* are the
    `ValueError`, and after the period *network* alone is required in server
    mode.
  - [L2] The pool is changed in place. (general rule)
  - [L3] IOS-XE, OneOS6 and VRP negate a changed keyed option first. (general
    rule)
- **`RoutedInterfaces`.**
  - [L1] `set_interface` refuses per value an `enabled` that differs from the
    overlay's state on the overlay's tunnel, on Comware, IOS-XE, Junos, OneOS6
    and VRP, because that state is `SiteToSiteVpn`'s (the overlay tunnel
    decision under `SiteToSiteVpn` below; its overturn condition applies).
  - [L1] **`enabled` per interface nature** (amends M3, §6 Interface admin):
    `set_interface` writes `enabled` where the interface carries its own
    administrative leaf (every router interface; an SVI on a CLI-managed
    switch). Where the state is its port's (a routed port on an L3 switch) or
    absent (an SVI on an API-managed switch), it refuses per value an
    `enabled` that differs from what the device holds, and
    `SwitchPorts.set_port` is the lever. Overturned by a switch family whose
    routed port carries an administrative leaf separate from the port's.
  - [L2] Junos keeps a VRRP group under a changed address. (general rule)
- **`LinkAggregation`, `NtpConfig`, `SyslogConfig`.** [L1] Unchanged; no
  window. (general rule)
- **`NatRules`.**
  - [L1] The three lists are three concerns, each whole. On seven families
    they share one NAT object. (general rule)
  - [L2] RouterOS patches entries in place. (general rule)
  - [L3] Comware, IOS-XE, OneOS6 and VRP remove a changed mapping, then add
    it; overturned if a vendor document states that a re-issued mapping
    replaces the held one. RouterOS's two 1:1 directions disagree between two
    requests. (general rule)
- **`OperatorLogin`.**
  - [L1] The three writes stay whole. Servers resolve by name from the
    `AaaClient` registry. On the families that copy an entry (OneOS6 for all
    three writes, Junos for accounting, FortiOS), a later `update_server`
    does not reach the copy, and the caller re-issues the write. (general
    rule)
  - [L1] **One encoding of local-only.** `[LOCAL_ACCOUNTS]` is the local-only
    order of both order members, written and read; an empty order is invalid
    input on `set_login_order` and `set_command_authorization` (`ValueError`
    before any I/O). On SR OS and RouterOS command authorization follows the
    login order, so `set_command_authorization` accepts only the order the
    held login order implies and refuses another per value (§8); in that
    order the local accounts are `LOCAL`, also where the login order holds
    `ALSO_AFTER_REFUSAL`, a member of a login order only. Overturned
    if a family distinguishes "no command authorization" from local
    authorization; the empty order then gains that meaning.
  - [L2] VRP binds the server template before the scheme; FortiOS lifts the
    remote administrator's restriction first. (general rule)
- **`Ospf`.**
  - [L1] `set_ospf_config` stays whole and states its failure outcome: the
    router ID path is a driver condition, not a reason to split. (general
    rule)
  - [L2] Only the differing lines are written. A changed router ID is written
    in place and followed by the family's documented process restart; the
    process is never removed. This covers OSPFv2 and OSPFv3 on Comware,
    IOS-XE, OneOS6 and VRP; the IOS-XE OSPFv3 path rests on the section §8
    quotes (general rule).
  - [L2] **Comware and OneOS6 OSPFv3 reading.** Their OSPFv3 restart keeps
    the configuration (Comware 7 Command Reference 11-OSPFv3, `reset ospfv3
    process`: "Keeps previous OSPFv3 configurations"; *OneOS6 Data Book* Ed.
    17.1 §8.13.3 p.1508, `clear ipv6 ospf process`) and neither reference
    states its effect on the router ID, so the router ID written in place
    before the restart is in effect either way.
    Overturned if the vendor states that the OSPFv3 restart does not re-elect
    the configured router ID; the rebuild then returns as an L3 line.
  - [L2] On FortiOS and RouterOS the configured router ID is what the paired
    read shows; when the running process adopts it is not stated. Overturned
    if a vendor page requires a restart, which then becomes a driver
    condition.
- **`PcapCapture`.** [L1] Unchanged. The capture window (start, the caller's
  traffic, stop, read) is the caller's sequence. (general rule)
- **`StaticRoutes`.** [L1] Unchanged. On FortiOS the overlay's default route
  belongs to `SiteToSiteVpn`: it is left out of the reads, and its name is
  reserved (`ValueError` from `add_static_route`, `KeyError` from
  `remove_static_route`). (general rule)
- **`TrafficShaping`.**
  - [L1] `set_shaping_rules` stays whole; the uplink binding is
    `set_uplink_bandwidth`'s. (general rule)
  - [L1] RouterOS refuses, per value, a rule limit beside a downlink limit,
    and the reverse (one packet mark per packet). Overturned if RouterOS
    documents a queue that keeps both limits on one mark.
  - [L2] A changed rule's other generation goes ahead of the held one
    (Comware `insert-before`, VRP precedence). IOS-XE and OneOS6 swap a
    changed match inside its class and append a changed tail under second
    names before the held tail goes. The tail's extra steps are accepted: time
    is not a window. (general rule)
  - [L3] Comware, IOS-XE, OneOS6 and VRP keep mixed moments. (general rule)
- **`SiteToSiteVpn`.**
  - [L1] **The overlay tunnel's administrative state belongs to
    `SiteToSiteVpn`** (its overlay state, written by `set_vpn_config`).
    `RoutedInterfaces.set_interface` refuses a differing `enabled` on that
    interface on Comware, IOS-XE, Junos, OneOS6 and VRP; FortiOS, RouterOS
    and SR OS have no shared leaf. Two released capabilities on two
    archetypes (`RoutedInterfaces` on `switch`, `SiteToSiteVpn` on `sdwan`)
    share the leaf, so a `SPLITS.md` entry records the decision (M68).
    Overturned if this design gives the tunnel's administrative state to
    `RoutedInterfaces`.
  - [L1] `set_vpn_config` and `set_vpn_exclusions` stay whole: the shared
    tunnel state, default route and policy table are answered, and
    `set_vpn_config` states its failure outcome. (general rule)
  - [L1] On five families the drivers derive the exclusions' LAN side from
    the interfaces whose addresses lie inside the advertised subnets: the
    member names flows, not an attachment point, and the released appliance
    platform writes exclusions network-wide with no interface dimension.
    Overturned by a consumer that wants exclusions on some LAN interfaces
    only; the item is open in §11.
  - [L2] Only differing overlay lines are written. The exclusions' other
    generation goes inside the applied policy, with a changed exit as a second
    class on OneOS6. (general rule)
  - [L3] IOS-XE and OneOS6 negate a changed overlay line first. The
    exclusions keep mixed moments on Comware, IOS-XE, OneOS6 and VRP. (general
    rule)
- **`ConfigOwnership`, `DeviceHealth`, `DeviceInfo`, `Discovery`,
  `NetworkProbe`, `PortStatus`, `RoutingRead`.** [L1] Reads; unchanged.
  `NetworkProbe`'s one-shot probe keeps its timeout inside the member (the
  probe's own meaning). (general rule)

## 7. Levels

### Intent (sea-level) and mechanism (white-box)
The appliance capabilities were shaped by cloud management APIs: each is an
*aggregation* of what the cloud layer executes on the box, and a router with
console access can do more than that aggregate — and less. Neither access path
is a superset of the other: the console exposes the mechanism and the raw
state; the cloud API exposes network- and organisation-wide views and
cloud-aggregated telemetry (application flows, the org-scope overlay
advertisements) that no console has. The portable surface is the
**intersection**, and that intersection is the **intent level** — which is why
§5 reuses the appliance's aggregated surface as the router's black-box
interface unchanged.

The finer console granularity is real, but its axis is **intent versus
mechanism**, not cloud versus console, and the repo already has that axis:
`LEVELS.md` gives every capability a mandatory black-box "sea-level" surface
plus optional `<Capability>WhiteBox(<Capability>, Protocol)` extensions that
land on tracked evidence. Applied to this archetype, console granularity takes
three forms, of which two have merit:

- **Raw-state reads that prove a write landed** — white-box, per the
  packet-filter precedent in `LEVELS.md` (black-box operations show only that
  the driver *believes* the rule was added). For capabilities satisfied by
  composition (§8) this is worth more, not less: the §9 composition
  conformance wants typed reads of the primitives — the raw RIB/FIB, the zone
  session table, the NAT translation table, per-class shaping counters, probe
  statistics and track state behind `sdwan_policy`, IKE/IPsec security
  associations, a running-configuration section. The neutrality rule holds
  here as everywhere: the verb and the return type stay vendor-neutral (a raw
  RIB dump is a legitimate verb, a vendor command name is not), and no vendor
  name enters a method, model or enum at any level. What is substrate-specific
  is the *payload* — that is what "raw" means — so it is opaque to the
  contract, and a test that interprets it is pinned to that substrate, which
  is exactly why such reads are white-box (the `LEVELS.md` 2026-05-02
  precedents: the raw PHY dump, the kernel filter dumps, the raw conntrack
  table, all opaque `str` on the vendor-free Linux reference substrate). For
  this class, structured operational state (NETCONF/YANG, OpenConfig where
  the platform publishes it) is preferred over CLI text; text is the floor,
  not the norm. Candidates in §12.
- **Levers with no intent-level equivalent** — white-box, per the
  radar-injection precedent. Console access adds a class of them: reset a BGP
  session, clear NAT translations, clear IPsec security associations, force a
  track or probe state to simulate an SLA breach without touching the wire.
  They make convergence tests reproducible, are near-universal on routers, and
  are published by no cloud-managed appliance — so the sea-level surface
  cannot carry them without breaking substitutability for every appliance
  driver. A driver that cannot back the extension does not satisfy it; a test
  that needs it pins against the extension and collection-skips otherwise.
- **Mechanism-level configuration writes** (route-map entries, class-maps,
  track objects as protocol surface) — **no merit as protocols.** They are
  vendor-shaped by construction and fail the neutrality check, and they would
  open a second write path for behaviour the intent level already encodes —
  the redundant-encoding smell, and a `ConfigOwnership` problem (whose write
  is it?). The one exception is a primitive that is itself cross-vendor
  neutral — a configured probe is one, and it is already the deferred
  `ReachabilityProbe` (§6 Reachability). Such a primitive lands as a
  **sea-level** capability on its own evidence and the composed driver then
  builds on it; that is a sea-level question, not a white-box one.

**Selecting the level needs no mechanism of its own.** A driver either
satisfies a `WhiteBox` extension or does not; a test declares the level it
needs by pinning against the extension (`isinstance`), exactly as the existing
white-box tests do. No granularity flag. Which levels an instance offers is
therefore the set of extensions its driver satisfies, and for white box the
enabling fact is **console availability**: a controller-managed edge keeps its
console and offers both levels; a dashboard-only appliance offers sea level
only. Management mode never enters (§8). Two cautions: the whole-list-replace
semantics the appliance capabilities inherited from cloud APIs stay at the
black-box level and a console driver *diffs* — there is no case for a
white-box per-entry write path; and appliances that do have a console (a
Catalyst SD-WAN edge, a FortiGate) may satisfy router-style extensions while a
dashboard-only appliance cannot, which the convention already handles.

### White-box candidates

**`LEVELS.md` (white-box candidates, §7):** one extension is seeded with the
archetype — `BgpWhiteBox`, below — and every other candidate lands on signal
per the convention. The console-granularity review identified them in the two
kinds the convention admits:

- *Raw-state reads* (prove a composed write landed; pin diagnostics):
  `RoutingReadWhiteBox` — raw RIB/FIB dump; `FirewallZonesWhiteBox` — session
  table (the router analogue of `ConntrackWhiteBox`); a NAT white-box on the
  de-branded NAT capability — translation table; `TrafficShapingWhiteBox` —
  per-class counters; `SdwanPolicyWhiteBox` — probe statistics, track state,
  policy-route hit counts; `SiteToSiteVpnWhiteBox` — IKE/IPsec security
  associations; `BgpWhiteBox` — per-neighbour received/advertised routes raw;
  a running-configuration section read (home — `ConfigOwnership` or
  `DeviceInfo` — to settle at seeding). Payloads are substrate state, opaque
  to the contract; verbs and return types stay vendor-neutral, and structured
  operational state is preferred over CLI text where published (§7).
- *Levers with no intent-level equivalent* (reproducible convergence tests):
  `BgpWhiteBox.reset_session(peer)` — **seeded with this archetype**, on the
  charter's demand for routing-peer resets (§6 Placement of the charter
  operations); a NAT white-box `clear_translations()`;
  `SiteToSiteVpnWhiteBox.clear_security_associations(peer)`;
  `SdwanPolicyWhiteBox.force_track_state(name, up | down)` — simulate an SLA
  breach without impairing the wire; `GatewayRedundancyWhiteBox` — force a
  first-hop failover (lower the local priority or shut the tracked interface)
  without failing the member.

Each candidate is recorded in `LEVELS.md` when a consumer or reviewer signal
lands it, with the drivers expected to satisfy it (router drivers;
console-bearing appliances) and not (dashboard-only appliances). The seeded
one lands with this entry (§12 M38):

> **`BgpWhiteBox` seeded.**
> **Signal:** the managed-router charter's demand for resets of a routing
> peer, to make convergence tests reproducible (§1, §6 Placement of the
> charter operations).
> **Methods:** `reset_session(peer: str) -> None` — a hard reset of the BGP
> session to *peer*, an operator command on every reviewed family but OneOS6,
> which publishes soft resets only; its driver drops and re-opens the session
> by the neighbour's admin toggle (§2, stage 4).
> **Black-box impact:** none; `Bgp` keeps its configuration and operational
> reads, and no method moves out of it.
> **Rationale:** a lever with no intent-level equivalent; no appliance family
> publishes it, so a `Bgp` member would leave every appliance driver
> permanently unsupported.
> **Drivers expected to satisfy:** managed-router drivers; console-bearing
> appliances; L3-switch drivers on families with an operator reset.
> **Drivers expected NOT to satisfy:** dashboard-only appliances.

**2026-12-04 — `SiteToSiteVpnWhiteBox` seeded; three candidates withdrawn.**
By the managed-router scope proposal (`docs/proposals/2026-12-04-managed-router-scope.md`):
`SiteToSiteVpnWhiteBox` is seeded with one lever, `reset_tunnel(peer)`, in
place of the candidate `clear_security_associations(peer)` above, because on
three of the reviewed router families the peer object is not a security
association. The tunnel re-establishes on its own, and what a reset tears
down is the family's, named in the driver; its confirming read is
`VpnPeerStatus.uptime_seconds`, the time since the association
`reset_tunnel` tears down was established (P10). Three candidates are
withdrawn: the NAT white-box, whose translation table is the typed core read
`NatRules.get_translations()`, with no `clear_translations()` (P2);
`TrafficShapingWhiteBox`, whose counters are the typed core read
`TrafficShaping.get_class_counters(uplink)` (P9); and
`GatewayRedundancyWhiteBox`, with no forced-failover member, a test forcing
one with `set_group` or the group's interface set administratively down and
reading the result with `GatewayRedundancy.get_group_status` (P8). The
configured probe that "Intent (sea-level) and mechanism (white-box)" calls
the deferred `ReachabilityProbe` landed as that sea-level capability (P12).
`LEVELS.md` records each. The lists above stand as history.

## 8. Driver-facing neutrality notes

- **Per-method, not per-vendor.** Presence is platform-scoped inside every
  family (a vendor's carrier-metro platform omits the NAT/ZBF/voice/DSL its
  branch platforms carry), and licence-scoped on some (the OneOS6 zone
  firewall, TWAMP initiator and dynamic virtual tunnel interface under its
  ACS licence, and the NETCONF server on some OneOS6 models).
  Unsupported-capability
  signalling is per method, per the established convention — never "this
  whole capability is absent for vendor X."
- **Configuration ownership is an instance fact; management mode is not a
  shape fact.** Whether this session may write the device's configuration is
  published by `ConfigOwnership.manages_network` — true for a driver that owns
  the writes (locally, or through a controller), false for a console driver
  attached to a controller-owned box, which is then a reads-plus-white-box
  driver and tests that write skip on that fact. Controller-managed instances
  exist in all three trigger families (Catalyst SD-WAN controller mode; the
  OneOS6 SD-WAN Director; iMaster NCE for NetEngine AR); in each, the write
  path and its latency (a controller push is a configuration transaction,
  never an operational lever) are driver notes, and no method changes shape.
  A driver must not mix planes silently — a controller overwrites
  console-side configuration and vice versa — so a driver refuses *local
  writes* on a controller-owned box; it never refuses an archetype on mode.
  If a firmware or ownership fact beyond the boolean must cross the boundary,
  the boundary-fact rule of `capability-only-archetypes.md` puts it on
  `DeviceInfo` / `ConfigOwnership` as a read-only property, never on the
  archetype.
- **`ConfigOwnership` is adopted for this class, ahead of its recorded
  trigger.** `capability-only-archetypes.md` defers the capability beyond the
  appliance until the first monitored-but-not-managed device in an inventory.
  For this class the trigger is met in kind if not yet in an inventory:
  controller-owned instances exist in every trigger family (the bullet above),
  and the class definition (§1) keeps management mode out of the shape *by*
  this capability. Composing it now costs a driver one property
  (`manages_network`, true for the first drivers, §11 question 1); adding it
  later would be a new mandatory member of the archetype, breaking every router
  driver. The adoption is recorded against that document's deferral note
  (§12 M49).
- **Composition is a mechanism, not an approximation.** A capability is
  satisfied by a *sequence* of platform primitives — several CLI commands, a
  probe plus a track plus a policy route — on the same terms as by a single
  native object, provided (1) the composed behaviour has the contract's
  meaning, not a look-alike (the VeloCloud SLA precedent); (2) the `get_*`
  read reconstructs from device state, which means the driver names what
  it writes deterministically; (3) a sequence that fails midway raises naming
  the step and puts nothing back (Failure outcomes, below); (4) the
  cross-vendor bar is judged on the
  behaviour, never on the existence of a native object. §6 applies this to
  `sdwan_policy` and `l3_firewall`; it applies equally to NAT, zones and QoS on
  a CLI-managed box.
- **White-box extensions: satisfy or do not; console availability enables
  them.** A driver either satisfies a `<Capability>WhiteBox` extension or does
  not — never raises at call time — and a test that needs one pins against it
  and collection-skips otherwise (`LEVELS.md`). The enabling fact is a console
  or equivalent raw-state and exec-level access, which a controller-owned edge
  keeps and a dashboard-only appliance lacks; management mode never enters.
  Verbs and return types stay neutral; the payload is opaque substrate state
  that pins the reading test; structured operational state is preferred over
  CLI text where the platform publishes it (§7, §12).
- **VRRP is the only portable FHRP.** HSRP and GLBP are Cisco-local; the
  `GatewayRedundancy` contract stays VRRP-shaped, and a Cisco driver maps HSRP
  onto it.
- **EIGRP is Cisco-only** (informational RFC 7868; 1/8 in the reviewed set). It
  is **excluded from the neutral contract** — the router-world analogue of
  keeping vendor strike-ids out of `PacketInjector`/`ThreatPrevention`. A Cisco
  driver that must drive EIGRP does so through a plugin-local capability, never
  a commons method. Deferred entry in §12.
- **OSPFv3 is per-method.** `OspfConfig.version = OspfVersion.V3` is
  unsupported where a platform lacks it. All eight reference drivers implement
  OSPFv3 (OneOS6 documents it; the earlier datasheet reading of "v2 only" was
  wrong); VRP and Comware refuse it per value without a configured router ID.
- **Vendor and mechanism names never enter the contract — at either level.**
  "DMVPN" / "ADVPN" / "DSVPN" / "VAM" are vendor terms for one behaviour; the
  contract names the behaviour. The same holds for white-box extensions: a
  raw-dump verb is neutral, a vendor command name is not, and the
  substrate-specific part is confined to the opaque payload (§7).
  The §9 vendor-isolation grep enforces it over the package source.
- **Config-transaction semantics: assume immediate-apply, acknowledge, do not verify.**
  The on-box CLI of all three trigger families is immediate-apply (IOS-XE
  `configure terminal`; VRP5; OneOS6). Commit semantics exist but are optional
  or path-bound: the IOS-XE NETCONF candidate datastore is off by default and
  enabled per device (`netconf-yang feature candidate-datastore`, running
  datastore otherwise; confirmed-commit since 17.1.1); OneOS6 NETCONF is
  transactional; a controller-owned instance's writes are controller
  transactions (ownership bullet above); Junos and model-driven SR OS are
  commit-based throughout. A neutral driver **reports the acknowledgement and
  reads nothing back**, whichever model the family uses — a driver-contract
  note, not a protocol shape: the call returns once the family acknowledged
  every step and raises on a rejection, and whether the device then holds the
  state asked for is shown by the contract's paired read, which the test makes
  (§9 Write outcome). What a device changes on a write (an order, a default,
  a form) is a sentence in the member's docstring where all or most families
  make the change, and otherwise a line of the family's list below.
  The whole-list-replace semantics several reused capabilities carry stay at
  the contract level; a driver on a per-entry management plane *diffs* — there
  is no per-entry write path beside the list write. A list replace over a CLI
  is not atomic on the immediate-apply and per-request families: how each
  driver keeps a bound list from going missing, and the mixed moments that
  remain, are §6 "Method grain (design question 11)" and the family lists
  below; Junos and SR OS commit atomically. An SR OS commit is not persistence: committed changes
  are lost on reload unless saved. Configuration import differs in latency:
  VRP and OneOS6 replace through the start-up file and a reboot, FortiOS and
  RouterOS restart, and Comware replaces live.
- **Failure outcomes.** A write promises its acknowledgement, and no driver
  puts anything back on a failure path. A write rejected at any step of a
  multi-step state write (a list replace, delete-then-create, a
  create-or-replace) raises naming the step, and the driver sends nothing
  more. The state is then the as-found state where the family commits
  atomically, otherwise the steps applied before the rejection. Putting the
  as-found state back would make a non-transactional family look
  transactional, with a second multi-step write that can itself fail; a test
  that continues after a rejection reads the state. Each replace or
  create-or-replace member, the image writes among them, says so in its own
  words: "A write rejected at any step raises naming the step; the driver
  puts nothing back. The state is then the as-found … where the family
  commits atomically, otherwise the steps applied before the rejection."
  (design question 8). A removal of one entry (`delete_zone`,
  `remove_zone_interface`, `remove_server`, `remove_group`,
  `remove_static_route`) is a single step and carries no such sentence. A
  step the device leaves unanswered, so that the session is lost, may have
  taken effect: the call raises and sends nothing more. Per family, from the
  apply model each reference driver's session cites:
  - **IOS-XE, VRP, OneOS6 and Comware — immediate-apply: the steps applied
    before the rejection stay.** Each configuration command takes effect as
    it is entered. IOS-XE: source: unverified — the Configuration Fundamentals Configuration
    Guide, IOS XE 17.x ("Using the Cisco IOS Command-Line Interface";
    "Managing Configuration Files": a command entered in a configuration
    mode is executed at once and changes the running configuration; the
    NETCONF candidate datastore, off by default, is not the driver's route).
    VRP: source: unverified — the NetEngine AR V300R019 Configuration Guide, Basic Configuration
    ("CLI Overview", configuration effective modes: in the immediate mode a
    command takes effect once it is entered). OneOS6: *OneOS6 Data Book* Ed.
    17.1, §1.1.4.6 "Concatenation of Commands", p.28 (each configuration <!-- neutrality: allow -->
    command is compared with the device's configuration and its delta
    applied as it is entered; the NETCONF candidate plane is not this
    route). Comware: source: unverified — the Comware 7 Fundamentals Configuration Guide ("Using
    the CLI"; "Managing configuration files": a command entered in system
    view changes the running configuration at once, and saving it is a
    separate step).
  - **Junos — commit: as found.** A statement or `commit` refused, or a
    statement not acknowledged, leaves the as-found configuration: nothing
    takes effect before `commit`, which checks the candidate and activates it
    as a whole (CLI User Guide, "Commit a Junos OS Configuration"), and the
    session's `rollback 0` discards the private candidate (CLI Reference,
    `rollback`). A `commit` not acknowledged may have taken effect.
    Operational requests are outside the candidate: `activate_image` and
    `rollback_image` deviate (the family's list).
  - **SR OS — commit: as found.** A line or `commit` refused, or a line not
    acknowledged, leaves the as-found configuration: the session's `discard`
    drops the private candidate, and a failed commit rolls the running
    configuration back itself while keeping the changes in the candidate
    (MD-CLI User Guide §4.9.5; private candidate §4.2.2). A `commit` not
    acknowledged may have taken effect. The boot options are a region of
    their own, committed and then saved: `activate_image` and
    `rollback_image` deviate (the family's list).
  - **FortiOS — immediate per request: the requests sent before the
    rejection stay.** Each REST request to a `/api/v2/cmdb/…` configuration
    table applies on its own (an HTTP status of 400 or above is the
    rejection), and no driver opens a transaction; a list replace creates
    the new block, moves it ahead, then deletes the held block (the
    `AccessLists.set_acl` line of the family's list).
  - **RouterOS — immediate per request: the requests sent before the
    rejection stay.** One object per request (PUT adds, PATCH sets, DELETE
    removes, POST runs a command; RouterOS REST API, "Overview"), with no
    transaction.

  The four deviating members, each a member of a commit family whose write
  does not end in one discardable commit, are `DeviceLifecycle.activate_image`
  and `rollback_image` on Junos and on SR OS; each family's list states what
  a failure leaves. The device-wide operations — `reset`, `factory_reset`
  and `import_configuration` — act on the whole device: a failure raises
  (`factory_reset` may report it as `False`) and the device keeps what it
  took; `reset` is confirmed by the matching `wait_for_boot`
  (`DeviceLifecycle`). `import_configuration` has two outcomes, split at its
  activation step, the first step that changes what the device runs or will
  run at its next start. A failure before it (the transfer, or a staging or
  next-start setting refused, or not acknowledged while the device still
  answers) raises naming the step and puts nothing back: a next-start setting
  written before the failure stays. A failure at or after it raises, and the
  device keeps what it took. A step the device leaves unanswered, before or
  at the activation step, may have taken effect: the call raises and sends
  nothing more. A restart step or a single-line step that is refused, or
  answered with the session back at its prompt before any restart, has
  applied nothing and is before the activation step; a step met with
  silence, or whose acknowledgement never came, is at it. A step that runs
  many lines in place (the RouterOS import, the FortiOS script run, the
  OneOS6 run of the placed file, the IOS-XE copy into the running
  configuration or replace command) and is refused partway keeps the lines
  it took: it is at the activation step. The activation step per family:
  - **IOS-XE**: the replace command; for a merge, the copy into the running
    configuration.
  - **Comware**: the replace command; for a merge, the first merged line.
  - **Junos and SR OS**: the commit. A delete, load or commit refused, or a
    delete or load not acknowledged, is discarded with the candidate, so it
    leaves the as-found state; a commit not acknowledged may have taken
    effect, so it raises.
  - **VRP and OneOS6**: the restart into the new start-up file. A failure
    before it raises with the next-start setting at the import: on VRP the
    next-startup configuration stays set to the imported file, on OneOS6
    `bsaStart.cfg` stays at the import. For a merge on VRP, the first
    applied line; for a merge on OneOS6, the `exec` of the placed file.
  - **RouterOS**: the configuration reset that runs the content after its
    restart; for a merge, the import of the file.
  - **FortiOS**: the configuration restore, which restarts the device; for a
    merge, the script run.

  Restoring is the caller's: export the configuration before the call, and
  import the export again (`replace=True`) after a failure. Files a call
  places on the device and leaves after a failure (a staged image, a
  configuration file) are not partial state: the state a failure outcome
  names is what the device runs and what it will run at its next start. A
  family's boot file, the file the device starts from (the OneOS6 start-up
  file), is not a staged file: writing it is a next-start setting, which
  stays after a failure.
- **Driving a CLI.** A CLI driver runs every command against an expectation
  table, matched in this order: the family's rejections, the family's rules
  for the command (a confirmation question, progress output), the prompt,
  the end of the session, the timeout. Each rule names its source (the
  published output it matches, or for a silent success the document that
  shows the silence) and whether it acknowledges the command. A command left
  unacknowledged is interrupted and the prompt awaited before the error is
  raised, so the next command cannot reach a pending question; a session the
  prompt does not return to sends nothing more. The command's echo is
  stripped from its output, never awaited. On a real terminal, output
  arrives in parts: a pattern that ends at the end of a line can match a
  line received only in part, so patterns need a distinctive prefix. Paging
  is disabled at session setup, since a pager waits for a key no rule
  answers, and no pattern may match the command's own echo. What an
  interrupt does on each vendor (at a question, in a running command, at an
  idle prompt) is unverified.
- **Programmatic-transport floor (driver fact, never a cell).** CLI + ≥1
  programmatic interface, and that interface is NETCONF/YANG on six of eight
  families (IOS-XE, VRP, OneOS6, Junos, SR OS, Comware — all three trigger
  families among them); IOS-XE additionally offers RESTCONF and gNMI. The
  2017 OneOS6 announcement names a REST API, but the *OneOS6 Data Book*
  documents a NETCONF server and no REST API. FortiOS uses **REST for
  configuration and the CLI for exec-level levers** (factory reset, partition
  switch, hard BGP reset, ping, DHCP renew); RouterOS uses **REST for
  configuration and commands and SFTP for files** (REST moves no binary
  file). On some OneOS6 models the NETCONF server is licence-flagged — a
  per-instance fact handled like any other unsupported method. Drivers own
  the transport choice (a NETCONF-first driver family covers the trigger
  estate); the protocol surface is transport-agnostic because two reviewed
  families have no NETCONF and configure over REST. A REST read of one object
  that answers "not found" reads as absent where the family's API documents
  that answer, and is otherwise a `lossy:` line of that family.
- **On-box capture is bounded.** Buffer/count limits, possible CPU punt and
  rate limiting, control-plane-only on some carrier platforms, and a file that
  must be fetched off-box before it is read. The traffic controller remains
  the line-rate wire vantage; the router capture is device-vantage evidence.
- **Service-scoped platforms.** On Nokia SR OS an L3 interface lives inside an
  IES/VPRN service and L2 is VPLS/Epipe, not a global-scope interface or an
  EtherSwitch. A driver maps the neutral per-interface / per-port surface onto
  the service model; the contract assumes neither global-scope interfaces nor a
  hardware switch. An IES or VPRN interface is up only while its service is
  enabled (disabled by default), so a driver enables the service with the
  interface.
- **Single-filter-slot families.** SR OS allows one IP filter per interface
  direction and the first match ends evaluation, so the ACL and the QoS
  classifier cannot share a direction; a driver refuses per value rather than
  compose them. Junos composes capability-owned filters through filter
  lists.
- **Neutral zone names are not namespaced.** On Comware the five system zones
  (Local, Trust, DMZ, Management, Untrust) exist once any zone is created, and
  zone names are case-insensitive, so a neutral zone named `dmz` is the system
  zone.
- **Driver mechanisms (method grain).** The level-2 mechanisms of §6 "Method
  grain (design question 11)", per family; each rests on the source named,
  and if that section does not hold the window returns as a `lossy:` line of
  the family (the lists below).
  - **IOS-XE:** a bound IPv4 access list edited in place by sequence number
    (kept entries never sent again; resequenced first where no number is
    free), and a bound IPv6 list edited the same way without the resequence
    (placement by the number inferred);
    OSPF writes only what differs, and a changed router ID is set in place and
    the process restarted: `clear ip ospf process` for OSPFv2, `clear ipv6 ospf
    1 process` for OSPFv3 (source: *Cisco IOS IPv6 Command Reference*, chapter
    "router-id (IPv6) through show bgp ipv6 labels", `router-id (IPv6)`, Usage
    Guidelines: "the new router ID is used at the next reload or at a manual
    OSPFv3 process restart. To manually restart the OSPFv3 process, use the
    clear ipv6 ospf process command."; the same reference, chapter "IPv6
    Commands: clear ipv6 mo to ct", `clear ipv6 ospf`: "clear ipv6 ospf
    [process-id] {process | force-spf | redistribution}", "Use the process-id
    option to clear only one OSPF process."; no IOS XE 17.x OSPFv3 command
    reference could be opened); the DHCP pool changed in place; overlay lines
    written only where they differ; the exclusions' other route-map entry inside
    the applied map; a changed shaping match swapped inside its class, and a
    changed tail appended under second names (the `TrafficShaping` line below);
    the other protocol's server block written before the held one goes; the
    overlay tunnel refusal.
  - **VRP:** management slots swap generations in one command; the OSPF
    router ID in place plus `reset ospf 1 process` / `reset ospfv3 1`
    (Command Reference §10.5.74 `router-id (OSPFv3)` p.3520, §10.5.73 `reset
    ospfv3` p.3519; Configuration Guide IP Unicast Routing §6.18.1
    "Resetting OSPFv3": reset "to validate the modification"; the reset's
    confirmation wording is not printed in the reference); DHCP in place;
    overlay diff writes; the exclusions' classifier generation by
    precedence; per-rule shaping generation by precedence; the server
    template bound before the scheme; the other protocol's server template
    written before the held one goes; the overlay tunnel refusal.
  - **Comware:** the other ACL number bound beside the held one; OSPF as
    VRP's, with `reset ospfv3 1 process` (the OSPFv3 reading of §6); DHCP
    options in place; a changed virtual IP added before the old one goes;
    overlay diff writes; the other policy-based-route node; per-rule shaping
    generation by `insert-before`; the other protocol's scheme written before
    the held one goes; the overlay tunnel refusal.
  - **OneOS6:** the OSPF router ID in place plus `clear ip ospf process` /
    `clear ipv6 ospf process` (the OSPFv3 reading of §6); DHCP in place;
    overlay diff writes; exclusions by the other `match access-group` line,
    and for a changed exit the other class in the applied policy-route-map;
    shaping by the match swap and the tail generation; `update_server` makes
    before it breaks on a changed address (a changed port or protocol is its
    `lossy:` line); the overlay tunnel refusal; `reset_session` sends `no
    shutdown` on every exit once the `shutdown` write started; a retry after a
    rejected exclusions replace takes a still-bound class or match line out
    before deleting its objects.
  - **Junos:** one commit for every multi-step write; a changed virtual
    address replaced in the same commit; the VRRP group kept under its
    address; a zone network removed by its address-book name; the overlay
    tunnel refusal.
  - **SR OS:** one commit for every multi-step write.
  - **FortiOS:** the new ACL block moved ahead before the held one goes;
    exclusions and shaping updated in place; the remote administrator's
    restriction lifted first; the overlay's route left out of the static
    reads, its name reserved; the zone's local-in entries kept ahead of the
    management block.
  - **RouterOS:** ACL generation chains with one retargeted jump, the
    management list a user chain whose permits `return`; the OSPF template
    and the DHCP network patched; VRRP enabled after its address; only the
    differing overlay policies, below the exclusions; the bypass policy, mark
    rules, queue and NAT entries patched; only the named zone's or pair's
    rules; only the differing BGP networks; the 1:1 `srcnat` entries kept
    ahead of masquerade.
- **Identity, health, lifecycle, sync state and pool bounds (reference
  drivers).** What the eight reference drivers share on the members this
  design composes as published (§6); what differs per family is a line of
  its list under Lossy mappings.
  - `DeviceInfo` — every value comes out of the family's inventory or version
    read, never from a constant. `manufacturer` raises `NotSupportedError`
    before any I/O on IOS-XE, OneOS6, Junos OS, SR OS and FortiOS, which print
    no manufacturer field; no family prints an OUI, so `oui` is `None` on all
    eight, and nothing is derived from a printed MAC address.
  - `DeviceHealth` — `load_average_1m` is `None` on every family but Junos OS,
    the one family that prints a load average (where a family prints one- and
    five-minute figures, they are utilisations). `read_running_processes` is
    read on IOS-XE, Junos OS and Comware and refused before any I/O on VRP,
    OneOS6, SR OS, FortiOS and RouterOS: none of the five prints a process list
    carrying both a process id and a CPU time in a published unit, which
    `ProcessInfo` requires. `read_log_entries` leaves out a line that is not a
    syslog entry, and its `priority` is `None` on all eight (no log buffer
    prints a syslog priority (PRI) or facility code).
  - `DeviceLifecycle.upgrade_firmware` — on all eight the family's own
    `stage_image`, `activate_image` and `reset`, in that order; a failed step
    raises naming that step, and nothing is sent after it.
  - `DeviceLifecycle.stage_image` — `ImageSource.checksum_sha256` is checked
    after the transfer on Junos OS, VRP and Comware, which publish a SHA-256
    digest of a stored file: a digest that differs raises a rejection
    naming that step (the transferred file stays), a reply that prints no
    digest raises as unacknowledged, and a checksum that is no SHA-256 digest
    (64 hexadecimal digits) is `ValueError` before any I/O. On IOS-XE, OneOS6,
    SR OS, FortiOS and RouterOS a checksum is refused per value before any I/O
    (`NotSupportedError`), with the source of the absence in the family's line.
    `upgrade_firmware` checks or refuses it the same way.
  - `DeviceLifecycle.export_configuration` and `import_configuration` — every
    router family's configuration is text: the export is that text encoded as
    UTF-8, and the import decodes the archive strictly, so an archive that is
    no UTF-8 text is the caller's error (`ValueError` before any I/O). The
    merge path (`replace=False`) is kept on all eight.
  - `NtpConfig.get_sync_state` — read from the family's association or status
    read on all eight; the forms each family's document prints and the ones
    inferred are lines of its list. `last_sync` is `None` on every family: none
    prints the time of the last synchronisation (a printed reference time is
    the reference timestamp or the server's clock).
  - `InterfaceDhcp` (pool bounds) — written as the pool's range on seven
    families and refused per value before any I/O on IOS-XE. On every family a
    bound that is not an address, a start after the end, a reserved range that
    is not a pair of addresses, ends before it starts or lies outside the bounds
    and, with a given `network`, a bound outside it, a bound on its network or
    broadcast address (a /30 or shorter subnet) or bounds that leave no address
    once the gateway is excluded are the caller's error (`ValueError` before
    any I/O). In the deprecated form (no `network` given) the subnet is the
    interface's and is known only after the configuration read: on the seven
    families that write the range the same checks run against it after that
    read and before any write. Bounds with no subnet to hold them (the
    interface has no address) are `ValueError` on Junos OS, SR OS, FortiOS and
    RouterOS and refused per value on VRP and Comware (their lines). On FortiOS the
    server's body is built after its two reads and before the interface's relay
    setting is written, so the caller error precedes every write. On IOS-XE the
    refusal comes without those checks. Bounds that
    are the subnet's hosts read back `None` on all seven families. A bound left
    `None` beside a given one reads back as the subnet's first or last host on
    VRP, OneOS6 and Comware; on Junos OS, SR OS and FortiOS as that host or,
    where the gateway is that host, as the gateway's neighbour; on RouterOS as
    `None` (its line).
- **Lossy mappings (reference drivers).** Every mapping the eight reference
  drivers record as losing information (archetype-track verification question
  4), by family and member, in public terms: 507 lines. Each family's
  list also carries, marked *failure outcome*, what a failed write leaves on
  that family beyond the family's rule in Failure outcomes (17 lines). The
  four deviating members (`activate_image` and `rollback_image` on Junos and
  SR OS) are lines of their families' lists. The method-grain review (§6 "Method grain (design
  question 11)", 2026-10-18) added the windows no documented mechanism
  avoids, each with its `source:` and the family that avoids it, and the
  per-family refusals its decisions state. The lists also carry what a
  family changes on a write that the member's docstring does not state: the
  driver's own write shaping (a sanitised or derived name, a network-normalised
  CIDR, a dotted mask, an interface's logical unit, the text the family writes
  an option in) and a normalisation one or two families make (the write-outcome
  change, 2026-10-16). The lines on the identity, health, image checksum, sync-state
  and pool-bound members carry what each family prints, what it refuses and
  why, and which forms are inferred rather than printed (the shared outcome
  is the bullet above). A test that reads a field listed here compares what
  the family can hold, not what was written; the full per-method record lives
  with the drivers in the private reference corpus.
  - **Cisco IOS-XE** (61, and 3 failure outcomes)
    - `AaaClient` — the server test uses the server's configured timeout; the
      probe's timeout is not passed.
    - `AaaClient` — a server named `local` is refused per value: the login and
      authorization method lists name the local accounts `local`.
    - `AaaClient.update_server` — a *protocol* change from a held TACACS+ entry
      given without *secret* is refused per value: the change replaces the
      `tacacs server` entry with a `radius server` one, and no source read
      documents how a `tacacs server` key prints, so the held key is not
      carried. From a held RADIUS entry the key is carried as the
      configuration prints it, its type word kept (`key 7`, `key 6`, `key 0`);
      a held entry that prints no key, or one in a form the driver does not
      read, is refused per value. source: Cisco IOS Security Command
      Reference: Commands D to L, `key (config-radius-server)` and `key
      (TACACS+)`.
    - `AaaClient.update_server` (failure outcome) — a *protocol* change writes
      the new `radius server` or `tacacs server` block, then removes the held
      one (two objects, so the server stays registered); it is not atomic:
      each line takes effect as it is entered, and the driver puts nothing
      back. A rejected first line (the new block's header) leaves the held
      block as it was; a rejected later line of the new block (its address,
      port or key) leaves the new block as far as it was written, possibly
      without its key, beside the held one; a rejected removal leaves both
      blocks. In the last two cases the name is held by both objects, an
      exception to one entry per name that exists only after a rejected
      change: `list_servers` lists the name twice, the complete entry
      (address and key printed) first, else the entry that prints an
      address, else RADIUS; `get_server` returns the first. The working entry
      is never hidden where the read shows its address and key; a held
      `tacacs server` keyed by the global `tacacs-server key` reads as
      incomplete, so a change to RADIUS cut short after its address line
      reads as the half-written RADIUS entry. `remove_server` removes both,
      and `update_server` with the partial block's protocol completes it and
      removes the other. That a `tacacs server` block is
      accepted under a name a `radius server` block holds, and the reverse,
      is unverified; were it refused, the new block's first line is rejected,
      the held block stays, and the protocol change never succeeds on that
      device, with or without *secret*.
    - `AccessLists` — `management` lists are service-level ACLs that match the
      source only; a rule reads back with the service it selected (any, or TCP
      and the service's port), and a single-service management binding's rule
      reads back as any/any.
    - `AccessLists` — an empty rule set unbinds every slot of the binding and
      removes the driver's lists, so the services and interface families are
      unfiltered.
    - `AccessLists` — an address family no rule lands in holds only the
      driver's deny-all closing entry at the highest sequence number, which the
      read strips only in exactly that form; any other entry there reads back,
      and a fail-open slot reads back with a trailing allow-any rule.
    - `AccessLists.set_acl` — a replace edits each bound list in place by
      sequence number, the numbers read from `show ip access-lists` / `show
      ipv6 access-list`: an entry the new list keeps keeps its held number and
      is never entered again (an entry identical to a held one but for its
      number changes nothing, so re-entering it at a new number and removing
      the old one would lose it); each new entry is added at a free number
      between its neighbours' (ascending), then each dropped entry is removed
      by its number (descending). A held closing entry the new list does not
      keep at 2147483647 (the caller's rules hold a deny-all, or a resequence
      moved it) is removed first, another entry being held (the implicit deny
      stands in for it); where the close is wanted and not held there, it is
      added as soon as no held deny-all would make it a duplicate: first, or
      right after the last such entry is removed. The list holds an entry
      after every line: where that order would empty it, the planner takes
      the first of three other orders that does not (the new entries ahead of
      the first new deny-all before the close goes; the new deny entries
      first where the close is the only held entry; the held permits and
      deny-alls before the close where the new list is the close alone), each
      keeping every packet on the held or the new verdict. A packet meets the
      held or the new verdict (a mixed moment), never neither. Where no
      number is free between two kept entries of an IPv4 list, `ip
      access-list resequence` runs first (sent even when nothing else changes
      in that list, the binding's other lists being numbered from it) and the
      numbers are computed from it. For IPv6
      the same rules (placement by `sequence N`, removal by `no sequence N`,
      the duplicate rules) are inferred, the keyword is written leading where
      the syntax prints it trailing, and no IPv6 resequence is documented
      (the IPv6 Command Reference pages `permit (IPv6)` and `deny (IPv6)`
      could not be opened). Unverified, and never sent by the driver: which
      rule wins when an entry both matches a held entry and stands at a held
      number, and whether `no <n>` for a number the list does not hold is
      accepted. source: Security Configuration Guide: Access Control Lists,
      Cisco IOS XE Release 3E, "IP Access List Entry Sequence Numbering" ("If
      you enter an entry that matches an already existing entry (except for
      the sequence number), then no changes are made."; "If you enter a
      sequence number that is already present, the following error message
      is generated: Duplicate sequence number."; `ip access-list resequence
      access-list-name starting-sequence-number increment`; "Use the no
      sequence-number command to delete an entry"); Cisco IOS IPv6
      Configuration Guide, 15.2S, "IPv6 Access Control Lists" (`permit` and
      `deny` print `[sequence value]`; the verification example lists
      `sequence 10`). Junos and SR OS commit once; RouterOS retargets one
      jump.
    - `AccessLists.set_acl` — a list is rebuilt in place on that call (`no ip
      access-list …` / `no ipv6 access-list …`, then rebuilt under the same
      name while bound) where, and only where, one of eight reasons holds:
      (1) the list is held as the other kind (standard or extended); (2) the
      list's show and running-configuration reads disagree on its entries;
      (3) the list holds a remark or an entry the driver never writes, or a
      new rule carries a remark, and the list does not already hold the new
      list exactly; (4) the entries the list keeps would change their
      relative order; (5) an entry other than the closing deny-all is held at
      2147483647; (6) an in-place edit would leave the list with no entry for
      a moment; (7) a kept rule's copies stand at different numbers, or out
      of order, across the binding's lists (an IPv4 list resequenced while
      its IPv6 twin keeps entries, lists written by another writer, kept
      entries in order within each list but not across them), the IPv6 list,
      or the later service's, giving way; (8) no number is free between two
      kept entries of an IPv6 list, or of an IPv4 list already resequenced on
      that call. Reason (6) fires only where no order of the in-place steps
      keeps the list non-empty with every packet on the held or the new
      verdict (the planner tries four orders; an exhaustive search over every
      held → new pair of up to three rules finds no other order where it
      fires): (a) the new list is the close alone (nothing kept or added) and
      the list holds a deny-all it drops (the close's duplicate) but no other
      deny entry; (b) the close is the list's only held entry, the new list's
      first new entry is a deny-all (the close's duplicate), and it adds no
      other deny entry. Nothing documented
      reorders entries in place, and no IPv6 resequence is documented. The
      binding then points at a missing or partial list for a moment, and a
      missing list passes every packet. source: Security Command Reference
      D-L, `ip access-group` ("If the specified access list does not exist,
      all packets are passed"); "Commented IP Access List Entries" (a remark
      goes before or after an entry; no sequence number is stated for it);
      "IP Access List Entry Sequence Numbering" ("An interface with an empty
      access list applied to it permits all traffic."). Each reason and what
      would close it: §6 "Method grain", `AccessLists`.
    - `AccessLists.set_acl` — an IPv4 list's sequence numbers do not survive
      a reload: they are "not nvgened" and revert to the default start and
      increment, 10 apart, each list on its own. Until the next replace a
      rule in both families may read back once per family, and the close
      (then at a low number) reads back as a deny-all rule. The first replace
      after it moves the close back to 2147483647 in place and rebuilds a
      list whose rule copies no longer share their twin's numbers (reason 7)
      or that holds only the close and gets nothing else (reason 6). Whether
      an IPv6 list's numbers survive a reload is unverified (the IPv6 guide
      says nothing; the driver treats it as an IPv4 list). source: "IP Access
      List Entry Sequence Numbering" ("Sequence numbers are not nvgened.
      That is, the sequence numbers themselves are not saved.").
    - `AccessLists.set_acl` — a rule identical to an earlier one in the same
      list (its comment aside) is not written: the device would make no
      change for it, and it never decides a packet (first match wins); the
      read shows it once. A deny-all rule of the caller's takes the closing
      entry's place.
    - `AccessLists` — an entry is read only in the form the driver writes
      (`permit`/`deny`, the written protocol, its addresses, `eq`/`range`
      ports); any other field or state — another protocol, `gt`/`lt`/`neq`,
      `time-range`, `fragments`, `dscp`, `established`, `log`, an object
      group — makes the binding read fail-open, and a rule whose IPv4 and
      IPv6 copies differ reads back once per family.
    - `AccessLists` — the `management` VTY binding is every `line vty` range
      the device prints; a range without the driver's list, or with another
      list, reads fail-open.
    - `AccessLists`, `SiteToSiteVpn.set_vpn_exclusions` and `StaticRoutes` — a
      CIDR (a rule's source and destination, an exclusion's, a route's
      destination) is written network-normalised (host bits cleared), and
      reads back so.
    - `Bgp` — disabling BGP removes the process, so it reads back with AS 0 and
      no neighbours; per-VRF address families are not read.
    - `DeviceHealth.get_seconds_uptime` — uptime is reported to the minute.
    - `DeviceHealth` — the processor load is the five-second utilisation of
      `show processes cpu`; memory is `show memory`'s system total, used and
      free, its kilobytes read as 1024 bytes (inferred); a process's CPU time
      is whole seconds and its name as the list prints it, and a `Runtime(ms)`
      header (releases before 15.0(1)M) is read in milliseconds (inferred); a
      log entry's host is the configured `hostname` (a buffered message prints
      none) and its tag `FACILITY-SEVERITY-MNEMONIC`. source: Configuration
      Fundamentals Command Reference, `show processes cpu`, `show memory`,
      `show logging`.
    - `DeviceInfo` — the serial number and the hardware version are the SN and
      VID of the entity named `Chassis` in `show inventory` (an empty VID is
      `None`); that an IOS XE router names its chassis entity so is inferred
      from the reference's sample. `manufacturer` is refused: neither `show
      inventory` nor `show version` prints one. source: Configuration
      Fundamentals Command Reference, `show inventory`.
    - `DeviceLifecycle.activate_image` — the boot statements are rewritten in
      order: a moment with no traffic effect in which the boot list does not yet
      name the new image first. source: Configuration Fundamentals Configuration
      Guide, IOS XE 17.x, "Loading and Managing System Images" (`boot system`).
      Comware avoids it.
    - `DeviceLifecycle.rollback_image` — with no image pending, the BOOT
      variable's second entry (the fallback behind the running image) becomes
      the next boot; with no such entry it raises: there is no previous image to
      return to, also when another image is staged and was never activated.
      source: Configuration Fundamentals Configuration Guide, IOS XE 17.x,
      "Loading and Managing System Images" (`boot system`).
    - `DeviceLifecycle` — an image's version is parsed from its file name.
    - `DeviceLifecycle.reset` — there is one reload; the method names the
      channel, and the family resets through its own session without reading
      it.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.import_configuration` — lines the device generates after
      a replace (version, boot markers, licence, platform defaults) are in the
      export besides the content.
    - `DeviceLifecycle.import_configuration` (failure outcome) — whether the
      replace command accepts the header of the family's own export is
      unverified; this matters to a caller that restores by importing an
      export again.
    - `DeviceLifecycle.stage_image` — a checksum is refused per value: `verify`
      digests a stored file with MD5 or, since 16.5.1, SHA-512 only. source:
      Cisco IOS XE Software Integrity Assurance, "MD5 File Validation"; the
      Cisco-IOS-XE-verify-rpc YANG model (`verify-action-hash-method`).
    - `DhcpClient.release_ipv6` — there is no DHCPv6 release alone: restarting
      the client releases and solicits again; `stateless` selects nothing.
    - `DhcpClient.renew_ipv6` — `stateless` selects nothing.
    - `Discovery` — CDP neighbours are not merged; the read is LLDP only.
    - `FirewallZones.add_zone` — a forward `accept` is refused per value: ZBF
      has no per-zone forward default (above).
    - `FirewallZones.create_zone` (failure outcome) — the deprecated member runs
      `add_zone`, then `add_zone_interface` per interface, each applied as it
      runs: a member rejected after the first leaves what the members before it
      wrote.
    - `FirewallZones.remove_zone_network` — refused, as `add_zone_network` is: a
      zone keeps only interfaces.
    - `FirewallZones` — ZBF has no per-zone forward default, so
      `default_forward` reads back drop; reject has no ZBF action and is
      refused per value.
    - `GatewayRedundancy` — first-hop redundancy is mapped onto HSRP; the role
      reads from HSRP priority (above 100 primary, at or below spare); VRRP
      groups are not listed.
    - `InterfaceDhcp.set_interface_dhcp` — a changed keyed pool option is
      negated before its new value, so a lease served in between lacks that
      option. source: IP Addressing: DHCP Configuration Guide, Cisco IOS XE
      Release 3S, "Configuring the Cisco IOS XE DHCP Server". Comware sets
      options in place; Junos and SR OS commit once.
    - `InterfaceDhcp.set_interface_dhcp` — the server matches a directly
      connected client to the pools that contain the subnet configured on the
      receiving interface (a relayed one by the giaddr), so a given network
      outside the interface's subnet is written as given and serves no client of
      that interface. source: IP Addressing: DHCP Configuration Guide, Cisco IOS
      XE Release 3S, "Configuring the Cisco IOS XE DHCP Server", "DHCP Address
      Pool Selection".
    - `InterfaceDhcp` — the pool's gateway is kept out of the leases by `ip dhcp
      excluded-address <gateway>` when it lies inside the network; a reserved
      range of exactly the gateway reads back absent: the read filters the
      driver's own exclusion of the gateway. source: the same chapter,
      "Excluding IP Addresses".
    - `InterfaceDhcp` — lease time is kept in minutes; an INTEGER option is
      written as four bytes whatever the option code's width and reads back as
      HEX (a value outside 0 to 2**32-1 is refused per value); excluded
      addresses carry no label, so a reserved range's comment is lost; a
      lease's hostname is not in the binding table.
    - `InterfaceDhcp` — the lease is rounded down to whole minutes; a
      reservation's MAC reads back in lower-case colon form, a client
      identifier's `01` prefix dropped.
    - `InterfaceDhcp` — pool bounds are refused per value: a pool has no range
      setting (it leases every address of its network not excluded), and a DHCP
      class's `address range` makes the pool a restricted access pool that
      serves matching clients only. source: IP Addressing: DHCP Configuration
      Guide, IOS XE 17.x, "Configuring the Cisco IOS XE DHCP Server".
    - `NatRules` — static NAT entries carry no name: names read back derived
      from the entry (1:1 the public IP; a forward protocol/public port), and
      entry order is not kept.
    - `NatRules` — static NAT admits inbound flows; admission is the ACL or the
      zone firewall, so a 1:1 rule's default `allowed_inbound=[]` is not
      enforced by the entry.
    - `NatRules` — a 1:1 rule and a 1:Many rule's forwards read back with uplink
      `"any"`, as does a port forward spanning every `ip nat outside`
      interface.
    - `NatRules` (the three lists) — a changed mapping is removed, then added,
      so between the two the address or port is not translated. source: IP
      Addressing Services Command Reference, `ip nat inside source static` (a
      static entry is not edited in place). FortiOS updates one object in place;
      Junos commits once.
    - `NtpConfig` — VRF-scoped servers read back without their VRF.
    - `NtpConfig.get_sync_state` — the association marked `*` in `show ntp
      associations` gives the server and the offset in milliseconds, the form
      the document prints; a reply with associations and none marked
      (unsynchronised) and an empty reply (disabled) are inferred, and `%NTP is
      not enabled.` as the reply with no NTP configured is unverified. source:
      Cisco technical note "Verify NTP Status with the Show NTP Associations
      Command".
    - `OperatorLogin` — a method list naming a group the driver did not write
      reads back by the group's name; the none, enable and line methods are not
      read.
    - `OperatorLogin.set_command_authorization` — authorization is written for
      privilege level 15; lower levels keep their own lists.
    - `Ospf` — an area with no interface has no object, so areas read back as
      the configured interfaces' areas; processes other than 1 are not read.
    - `PcapCapture` — Embedded Packet Capture filters by ACL or match
      expression, not tcpdump syntax; a `CaptureFilter` is lowered to an IPv4
      extended access list (protocol, host and port, each direction), and what
      that list cannot say (an IPv6 address, ICMP6) is refused per value.
    - `PortStatus` — a link status other than up (and not administratively
      down) reads DOWN; a duplex naming neither full nor half reads AUTO.
    - `RoutedInterfaces.set_interface` — an `enabled` that differs from the
      overlay's state on the overlay's tunnel is refused per value: the tunnel's
      administrative state is `SiteToSiteVpn`'s (§6 "Method grain (design
      question 11)", `SiteToSiteVpn`). source: Interface and Hardware Component
      Command Reference, `shutdown` (the tunnel interface's `shutdown` / `no
      shutdown`).
    - `RoutedInterfaces` — secondary and IPv6 addresses are not carried; only
      the primary IPv4 address.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — IS-IS, RIP, EIGRP and other origins read as UNKNOWN; the
      administrative distance is dropped, the metric kept.
    - `SiteToSiteVpn.set_vpn_config` — a changed keyed overlay line is negated
      before its new value. source: DMVPN Configuration Guide, IOS XE 17.x (`ip
      nhrp nhs`); IP Routing Configuration Guide, `ip prefix-list … seq`.
      Comware and VRP set the lines in place.
    - `SiteToSiteVpn.set_vpn_exclusions` — the other route-map entry is added
      inside the applied map before the held one goes: while both are present, a
      flow either generation excludes is excluded (a mixed moment). source: IP
      Routing: Protocol-Independent Command Reference, `route-map` (sequence
      number). Junos commits once; FortiOS and RouterOS update one object.
    - `SiteToSiteVpn` — a peer is named by its NBMA (underlay) address, not the
      testbed site name.
    - `StaticRoutes` — unnamed routes and VRF routes are not listed.
    - `SyslogConfig` — there are no per-destination log roles, so every
      destination reads back EVENT_LOG.
    - `TrafficShaping.set_shaping_rules` — a changed tail of classes is appended
      under the other generation's names before the held tail is removed, last
      to first: each packet meets the held class it matched first, or the new
      one (a mixed moment); a retry after a rejected replace passes the same
      moment. source: QoS: Modular QoS Command-Line Interface Configuration
      Guide, "Applying QoS Features Using the MQC" ("If a packet matches more
      than one traffic class in the traffic policy, the first traffic class
      defined in the policy will be used."); Cisco IOS Quality of Service
      Solutions Command Reference, `class (policy-map)` ("Without this option,
      the class map is appended to the end of the policy map."). Junos and SR OS
      commit once; Comware and VRP generate one class per changed rule.
    - `TrafficShaping` — a HOST match is NBAR2's HTTP host match (HTTPS hosts
      are not matched); rule names are normalised to MQC characters.
    - `TrafficShaping` — a policy-map class line the driver does not write
      (other than `police cir`, `set dscp`, `priority`, `bandwidth remaining
      ratio`) is not read; a class holding no priority line reads priority
      NORMAL.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      interface that could be one is read (loopbacks, VLAN interfaces and Null0
      included); one without a limit reads `BandwidthLimit(0, 0)` (unlimited).
  - **Huawei VRP** (62, and 3 failure outcomes)
    - `AaaClient` — the AAA test uses the template's timeout; an HWTACACS
      template's authorization and accounting servers are written as its
      authentication server (one registry entry is one server).
    - `AaaClient` — a server named `local` is refused per value: the scheme's
      modes name the local accounts `local`.
    - `AaaClient.update_server` — a *protocol* change given without *secret*
      is refused per value, in both directions: the new template could take
      only the held key's cipher text, and the manual says a cipher text set
      for one feature is not used by another. source: Command Reference,
      "About This Document", Security Conventions, password setting, p.3
      ("When you configure a password in cipher text, different features
      cannot use the same cipher-text password").
    - `AaaClient.update_server` (failure outcome) — a *protocol* change writes
      the new RADIUS or HWTACACS template, then removes the held one (`undo
      radius-server template` / `undo hwtacacs-server template`); it is not
      atomic: each line takes effect as it is entered, and the driver puts
      nothing back. A rejected first line (the new template's view) leaves the
      held template as it was; a rejected later line of the new template (a
      server line or its `shared-key`) leaves the new template as far as it
      was written, possibly without its key, beside the held one; a rejected
      removal leaves both templates. In the last two cases the name is held
      by both templates, an exception to one entry per name that exists only
      after a rejected change: `list_servers` lists the name twice, the
      complete entry (address and key printed) first, else the entry that
      prints an address, else RADIUS; `get_server` returns the first. The
      working entry is never hidden where the read shows its address and
      key; a held template keyed by the per-server `… shared-key cipher …`
      form reads as incomplete, so a change to RADIUS cut short after its
      address line reads as the half-written RADIUS template.
      `remove_server` removes both, and `update_server` with the partial
      template's protocol completes it and removes the other. That an
      HWTACACS template is accepted under a name a RADIUS template holds, and
      the reverse, is unverified (Command Reference §21.2.54 p.9770, §21.3.16
      p.9816 state neither); were it refused, the new template's first line
      is rejected, the held one stays, and the protocol change never succeeds
      on that device.
    - `AccessLists` — `management` lists are basic (source-only) user ACLs; a
      rule reads back with the service it selected (any, or TCP and the
      service's first port).
    - `AccessLists` — the web server's ACL is IPv4 only, so an IPv6 rule lands
      in the VTY lists alone and reads back as a VTY rule.
    - `AccessLists` — every non-empty list ends in the driver's closing deny at
      the highest rule ID, stripped only while it denies everything; any other
      rule there reads back and leaves a traffic-filter or web list open; a
      fail-open list reads back with an allow-any tail.
    - `AccessLists` — a rule is read only in the form the driver writes
      (`permit`/`deny`, the written protocol, `source`/`destination`,
      `eq`/`range` ports); any other field or state — another protocol,
      `gt`/`lt`, `time-range`, `fragment`, `vpn-instance`, `dscp`, `logging`,
      … — makes the binding read fail-open, and a rule whose IPv4 and IPv6
      copies differ reads back once per family.
    - `AccessLists` — the VTY binding is every open VTY line the device
      prints, the default five included; the driver binds the base range and
      every range beyond it apart, and a line without the driver's list reads
      fail-open.
    - `AccessLists.set_acl` — an interface binding is undone before the
      referenced list is modified, so the direction is unfiltered until it is
      bound again; the management slots swap generations in one command, with no
      window. source: NetEngine AR V300R019 Command Reference §22.7.5
      `traffic-filter` pp.11264–11265; §4.8.2 p.120, §4.10.5 p.244 ("only the
      latest configuration takes effect"). Comware binds both generations.
    - `AccessLists`, `SiteToSiteVpn.set_vpn_exclusions` and `StaticRoutes` — a
      CIDR (a rule's source and destination, an exclusion's, a route's
      destination) is written network-normalised (host bits cleared), and
      reads back so.
    - `Bgp` — disabling BGP removes the process (AS 0, no neighbours);
      VPN-instance address families are not read.
    - `DeviceHealth.get_seconds_uptime` — uptime is reported to the minute.
    - `DeviceHealth` — the processor load is the control plane's current CPU
      usage in `display cpu-usage`, the data plane's not carried; free memory
      is total minus used (`display memory-usage` prints no free figure;
      inferred); a log entry's tag is `ModuleName/Severity/Brief` and its time
      stamp the text printed. source: Command Reference §5.1.1 `display
      cpu-usage` pp.481–482, §5.1.10 `display memory-usage` p.526, §5.3.12
      `display logbuffer` pp.588–589.
    - `DeviceHealth.read_running_processes` — refused: `display cpu-usage`
      prints a process list, but its Runtime is "System running time calculated
      based on CPU tick" with no length of a tick, and `ProcessInfo` requires a
      CPU time. source: Command Reference §5.1.1, Table 5-1.
    - `DeviceInfo` — the serial number is the ESN of `display esn`, the
      manufacturer the backplane's `VendorName` in `display elabel backplane`,
      and the hardware version the backplane's PCB version in `display
      version`; a reply that prints no backplane block gives `None` (inferred).
      source: Command Reference §5.1.5 pp.494–495, §5.1.6 pp.495–496, §5.1.18
      pp.541–542.
    - `DeviceLifecycle` — an image's version is parsed from its file name.
    - `DeviceLifecycle.rollback_image` — with no image pending it raises: there
      is no previous image to return to, also when another image is staged and
      was never activated. source: NetEngine AR V300R019 Command Reference,
      "Configuring System Startup Commands" and "Upgrade Commands".
    - `DeviceLifecycle.reset` — there is one reboot; the method names the
      channel, and the family resets through its own session without reading
      it.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.import_configuration` — device-generated lines (printed
      defaults, version header) are in the export besides the content.
    - `DeviceLifecycle.import_configuration` (failure outcome) — a replace
      that fails before its restart leaves the next-startup configuration set
      to the imported file, so the next start runs it.
    - `DeviceLifecycle.stage_image` — a checksum is checked with `display
      system file-sha256` after the download; that the bare file name resolves
      in `flash:`, where the download writes, is inferred. source: Command
      Reference §4.12.16 pp.413–414.
    - `DhcpClient` — there is no release command: release turns the client off
      (deleting the obtained address), and it stays off until renew turns it
      back on.
    - `DhcpClient.release_ipv6` — `stateless` selects nothing.
    - `DhcpClient.renew_ipv6` — `stateless` selects nothing.
    - `FirewallZones.add_zone` — a forward `accept` is refused per value:
      filtering is per interzone (above).
    - `FirewallZones.create_zone` (failure outcome) — the deprecated member runs
      `add_zone`, then `add_zone_interface` per interface, each applied as it
      runs: a member rejected after the first leaves what the members before it
      wrote.
    - `FirewallZones.remove_zone_network` — refused, as `add_zone_network` is: a
      zone keeps only interfaces.
    - `FirewallZones` — filtering is per interzone, not per zone, so
      `default_forward` reads back drop (every interzone between the driver's
      zones denies both directions); reject has no packet-filter action. An
      interzone default that is neither permit nor deny cannot be named: its
      read raises.
    - `GatewayRedundancy` — the role reads from VRRP priority against 100;
      preemption is the default and is not written.
    - `InterfaceDhcp.set_interface_dhcp` — a changed DNS list or gateway is
      cleared before the new one is written. source: Command Reference §9.3.40
      `dhcp server dns-list`, §9.3.43 `dhcp server gateway-list`, §9.3.32
      p.2425. Comware sets it in place.
    - `InterfaceDhcp.set_interface_dhcp` — the interface pool (`dhcp select
      interface`) serves the interface's own subnet; a given `network` other
      than that subnet needs a global pool, and the reference driver writes no
      global pool and refuses such a network per value, before any write (after
      the read of the running configuration it needs). The given gateway is
      written as `dhcp server gateway-list`, which the device keeps out of the
      leases itself; the read reports the `gateway-list` address, else the
      interface's address. source: Command Reference §9.3.32 `dhcp select
      interface` pp.2425–2426, §9.3.42 p.2440, §9.3.43 `dhcp server
      gateway-list` pp.2442–2443.
    - `InterfaceDhcp` — lease time is kept in minutes; an INTEGER option is
      written as four bytes whatever the option code's width and reads back as
      HEX (a value outside 0 to 2**32-1 is refused per value); excluded ranges
      carry no label; a lease's hostname is not in the lease table.
    - `InterfaceDhcp` — the lease is rounded down to whole minutes; a
      reservation's MAC reads back in lower-case colon form.
    - `InterfaceDhcp` — pool bounds are the interface pool's `dhcp server
      ip-range`; bounds that are the subnet's hosts write no range. That the
      pool holds one range, so a changed range is written in place, is
      inferred. source: Command Reference §9.3.48 pp.2448–2449.
    - `LinkAggregation` — the aggregation mode is the Eth-Trunk's, so every
      member shares it.
    - `NatRules` — a rule's name is the entry's description (other characters
      become `_`); an entry without one reads back with a derived name; entry
      order is not kept.
    - `NatRules` — a NAT entry admits inbound flows; admission is the ACL or
      the zone firewall, so a 1:1 rule's default `allowed_inbound=[]` is not
      enforced.
    - `NatRules` — an uplink spanning every `nat outbound` interface reads
      back `"any"`, and a 1:Many rule's forwards read back with uplink
      `"any"`; a forward's name reads back with the characters the name
      field cannot hold as `_`.
    - `NatRules` (the three lists) — `undo`, then add. source: Command Reference
      §9.5.29 `nat static` p.2677, §9.5.27 `nat server` p.2671. FortiOS updates
      in place; Junos commits once.
    - `NtpConfig` — VPN-instance servers read back without their instance.
    - `NtpConfig.get_sync_state` — `display ntp-service status` prints the
      synchronised form (the reference clock ID as the server, the offset in
      milliseconds); the unsynchronised reply is described in Table 5-43 but
      not printed, and the disabled state, from `undo ntp-service enable` in
      the running configuration, is inferred. source: Command Reference §5.4.3
      pp.639–640, §5.4.13 p.654.
    - `OperatorLogin.get_command_authorization` — reads `[LOCAL_ACCOUNTS]` while
      no authorization mode is written: local authorization is the default.
      source: Command Reference §21.1.24 `authorization-mode` p.9537.
    - `OperatorLogin` — the domain binds one server template per protocol: an
      order names at most one RADIUS and one HWTACACS server, shared by login,
      authorization and accounting.
    - `OperatorLogin` — command authorization is written for level-3
      (management) commands.
    - `Ospf` — there is no administratively shut process, so disabling removes
      it and reads back empty; processes other than 1 are not read.
    - `PcapCapture` — the capture filters by ACL, not tcpdump syntax; a
      `CaptureFilter` is lowered to an IPv4 advanced ACL (protocol, host and
      port, each direction), and what that ACL cannot say (an IPv6 address,
      ICMP6) is refused per value.
    - `PcapCapture` — a capture ends at its own bound (at most 300 s or 1000
      packets); there is no early stop, so stop waits for the file.
    - `PcapCapture` — at most 64 bytes of each packet at up to 256 packets per
      second: the decode sees headers only.
    - `PortStatus` — a current state other than UP (and not administratively
      down) reads DOWN; a duplex other than FULL or HALF reads AUTO.
    - `RoutedInterfaces.set_interface` — an `enabled` that differs from the
      overlay's state on the overlay's tunnel is refused per value: the tunnel's
      administrative state is `SiteToSiteVpn`'s (§6 "Method grain (design
      question 11)", `SiteToSiteVpn`). source: Command Reference §6.1.17
      `shutdown (interface view)` p.846.
    - `RoutedInterfaces` — secondary and IPv6 addresses are not carried.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutedInterfaces` — the MTU is the IP MTU; the default (1500; a dialer's
      1492) is not printed and reads back None.
    - `RoutingRead` — RIP, IS-IS, UNR and other origins read as UNKNOWN; the
      preference is dropped, the cost kept.
    - `SiteToSiteVpn.set_vpn_exclusions` — the breakout is a traffic classifier
      with a traffic behavior `redirect ip-nexthop` in a traffic policy applied
      inbound on the LAN interfaces; while the new classifier and the held one
      are both bound, by precedence, a mixed moment. The redirect's next hop is
      that of the default route out of the overlay tunnel's underlay `source`,
      read from the routing table when the call runs; with none the behavior
      carries no redirect and the list reads back empty. A changed next hop
      takes the other generation, as a changed list does (precedence 10 and 20
      alternate); an IPv6 flow is refused per value (the redirect is valid for
      IPv4 packets only). source: Command Reference §10.11.63 pp.4528–4531
      (`redirect ip-nexthop`), §22.1.52 p.11111 (`traffic-policy` inbound),
      §22.1.3 p.11022 (`classifier … behavior … precedence`), §10.10.9 `display
      ip routing-table` p.4331. Junos commits once; FortiOS and RouterOS update
      one object.
    - `SiteToSiteVpn` — a peer the inventory does not name reads back by its
      public (NBMA) address or DNS name.
    - `SiteToSiteVpn.get_vpn_peers` — a peer not in the up state reads
      UNREACHABLE; the device publishes no separate down word.
    - `StaticRoutes` — routes without a description and VPN-instance routes are
      not listed.
    - `SyslogConfig` — there are no per-destination log roles; every
      destination reads back EVENT_LOG.
    - `TrafficShaping.set_shaping_rules` — while both generations are bound,
      each packet meets the held or the new treatment. source: Command Reference
      §22.1.3 p.11022 (`classifier … behavior … precedence`), §22.1.48 p.11103.
      Junos and SR OS commit once.
    - `TrafficShaping` — rule names are normalised; a priority is written as an
      EF (HIGH) or AF (LOW) queue with a fixed share.
    - `TrafficShaping` — a traffic behavior line the driver does not write
      (other than `car cir`, `remark dscp`, `queue ef`, `queue af`) is not
      read; a behavior holding no queue line reads priority NORMAL.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      interface that could be one is read (loopbacks, VLAN interfaces and NULL0
      included); one without a limit reads `BandwidthLimit(0, 0)` (unlimited).
  - **Ekinops OneOS6** (78, and 3 failure outcomes)
    Data Book sections are cited here in full; a driver docstring cites a
    four-part section by its parent section and page, a form difference, not
    a disagreement.
    - `AaaClient` — a RADIUS server definition carries one port, the
      authentication port: `acct_port` reads None and an accounting port is
      refused per value; keys print scrambled.
    - `AaaClient` — a host carries one definition per protocol, so two registry
      names on one host share it.
    - `AaaClient` — a server named `local` is refused per value: the login
      method names the local accounts `local`.
    - `AaaClient.update_server` — a changed port or protocol removes the held
      definition (and, on a protocol change, its group) before writing the new
      one, so between the two the server is not registered; a rejection at a
      later step leaves it removed, and the driver puts nothing back. A changed
      address on the same protocol joins the held group before the old one
      leaves it. Every changed address, port or protocol rewrites the
      definition: without *secret* the held key is written back with the
      keyword it prints with, and a held definition that prints no key, or one
      in a form the driver does not read, is refused per value. source: *OneOS6
      Data Book* Ed. 17.1 §2.3.1.1 pp.148–149 and §2.3.2 pp.152–154 (one <!-- neutrality: allow -->
      definition per host and protocol: "it is not possible to have two TACACS
      servers with the same IP address and different ports"; no statement that
      a re-issued definition replaces the held one); §2.3.3 p.157 (a login
      method names a group by its name alone, so no group of the other
      protocol is written under the held name first). Junos and SR OS commit
      once.
    - `AccessLists.set_acl` — a replace builds the other generation, binds it in
      every slot, then removes the held lists; a second `bind` replacing the
      first is undocumented, and entry editing is declined because a rule's
      remark can be neither inserted at a position nor deleted by name. source:
      *OneOS6 Data Book* Ed. 17.1 §2.5.1.3 p.204, §6.6.2.5 p.1095, §6.6.2.1 <!-- neutrality: allow -->
      p.1084, §6.6.2.2 p.1085. Junos and SR OS commit once. <!-- neutrality: allow -->
    - `AccessLists` — each driver rule is preceded by a remark carrying its
      position and comment.
    - `AccessLists` — every non-empty list ends in the driver's deny-all
      closing entry, stripped only as the last entry in exactly that form; a
      fail-open list reads back with an allow-any tail.
    - `AccessLists` — a `management` rule is filed under the services its
      protocol and port select (any; TCP 22 SSH and SCP; UDP 161 SNMP; …);
      service lists hold source addresses only; a single-service management
      binding's rule reads back any/any. The SSH service is the SSH and SCP
      bindings together, written identically; when the two lists differ, the
      read shows a trailing allow-any rule, not the written list.
    - `AccessLists` — a reflexive entry in the other direction's list admits
      return traffic ahead of this direction's list; one direction's read does
      not look at the other's.
    - `AccessLists`, `Bgp`, `SiteToSiteVpn` and `StaticRoutes` — a CIDR (a
      rule's source and destination, an advertised network, an overlay subnet
      or exclusion, a route's destination) is written network-normalised
      (`<network>/<length>`), and reads back so.
    - `Bgp` — disabling BGP removes the process (AS 0, no neighbours); a
      neighbour without a remote AS is not listed; VRF processes and the
      multiprotocol form are not read (the driver writes the IPv4 unicast
      default form).
    - `DeviceHealth` — the processor load is the control cores' last-second
      load in `show system cpu` (their mean where there are several: inferred),
      the forwarding cores not carried; memory is the control partition's Linux
      RAM in `show memory details`, its free figure the estimate after
      reclaiming the page cache. source: Data Book §2.1.5.3.1 p.75, §2.1.5.4 <!-- neutrality: allow -->
      pp.85–87.
    - `DeviceHealth.read_running_processes` — refused: `show processes
      control-plane status` prints CPU and memory per group of Linux services,
      with no process id and no CPU time. source: Data Book §2.1.5.3.3
      pp.81–82.
    - `DeviceHealth.read_log_entries` — under the default configuration (no
      `logging timestamp`) events are logged without a stamp, and the read
      returns `[]`; a stamped entry's host is the configured hostname, it has
      no tag, and its severity stays in the message. The Data Book prints no
      `show logging` line whole: the line form is assembled from the stamp
      forms and event bodies it prints (inferred). source: Data Book §13.1.2.3 <!-- neutrality: allow -->
      p.2191, §13.1.2.10 p.2199, §13.1.3.1 p.2201. <!-- neutrality: allow -->
    - `DeviceInfo` — the serial number and the hardware version are the `Serial
      Number` and `HW Revision` rows of `show product-info-area`.
      `manufacturer` is refused: that table prints a manufacturing location and
      date, and neither `show system status` nor `show system hardware` prints
      a manufacturer. source: Data Book §2.1.5.1 pp.68–72. <!-- neutrality: allow -->
    - `DeviceLifecycle` — an image's id is its software version read from the
      banks; the staged file's name is not kept.
    - `DeviceLifecycle.reset` — the method names the channel, and the family
      resets through its own session without reading it.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.factory_reset` — the whole user space is cleaned and
      restored, not only the configuration.
    - `DeviceLifecycle.list_images` — OneOS6 publishes no read of a pending
      bank switch; the next-boot image is the driver's pending marker, so a
      switch made or cancelled outside the driver is not seen.
    - `DeviceLifecycle.stage_image` — staging is refused while the marker holds
      a switch; a switch made outside the driver is not seen and is
      overwritten.
    - `DeviceLifecycle.activate_image` — the pending state is the driver's
      marker; a switch made or cancelled outside the driver is not seen, and a
      revert over it toggles it.
    - `DeviceLifecycle.activate_image` and `rollback_image` (failure outcome) —
      a failure after the acknowledged bank switch (the driver's pending
      marker not written) leaves the switch pending and the marker as found,
      so `list_images` does not report it; a switch applied but not
      acknowledged may have taken effect, and OneOS6 publishes no read of a
      pending switch.
    - `DeviceLifecycle.rollback_image` — as `activate_image`: a switch made or
      cancelled outside the driver is not seen.
    - `DeviceLifecycle.rollback_image` — with no switch pending, the other
      bank's image becomes the next boot (two banks), also when another image is
      staged and was never activated. source: *OneOS6 Data Book* Ed. 17.1 §2.1.3
      pp.50–59.
    - `DeviceLifecycle.import_configuration` — defaults the device prints are
      in the export besides the content; content already held is not imported again (a
      replace reboots); a replace leaves the content as the saved start-up
      file.
    - `DeviceLifecycle.import_configuration` (failure outcome) — the start-up
      file (`bsaStart.cfg`) is the file the device boots from, a next-start
      setting, not a staged file: a replace that fails before its restart
      leaves it at the import, so the next start runs the content.
    - `DeviceLifecycle.stage_image` — a checksum is refused per value: the
      device checks a download itself, `show soft-file info` and `show
      software-image` print a 32-bit header checksum, and `software-image
      verify` prints no digest. source: Data Book §2.1.3.3.4 p.56, §2.1.3.6 <!-- neutrality: allow -->
      p.58, §2.1.3.7 p.59, §2.1.5.2 p.73. <!-- neutrality: allow -->
    - `DhcpClient.release_ipv6` — `stateless` selects nothing.
    - `DhcpClient.renew_ipv6` — `stateless` selects nothing.
    - `Discovery.get_neighbors` — the management address is not read; the
      capitalised local interface name is mapped back to the configured name.
    - `FirewallZones.add_zone` — a forward `accept` is refused per value:
      traffic between zones needs a permitting zone pair (above).
    - `FirewallZones.add_zone` — a zone name that is not one word of at most 60
      characters, or that is the predefined `management`, is refused per value.
      source: *OneOS6 Data Book* Ed. 17.1 §11.1.3 p.1971, §11.1.1 p.1967.
    - `FirewallZones.create_zone` (failure outcome) — the deprecated member runs
      `add_zone`, then `add_zone_interface` per interface, each applied as it
      runs: a member rejected after the first leaves what the members before it
      wrote.
    - `FirewallZones.remove_zone_network` — refused, as `add_zone_network` is: a
      zone keeps only interfaces.
    - `FirewallZones` — traffic between zones needs a permitting zone pair, so
      `default_forward` reads back drop; reject has no policy action; a zone
      pair whose policy is not one filter-less rule cannot be named, and its
      read raises; an accepted direction is stateful (inspect).
    - `FirewallZones` — the device-bound defaults are the pairs with the
      management zone; when absent a direction reads accept (the implicit
      all-traffic pairs); the driver's firewall profile lives in the default
      VRF.
    - `GatewayRedundancy.set_group` — the group has no virtual address between
      `no address` and `address <new>`. source: Data Book §8.16.2.3 p.1539. <!-- neutrality: allow -->
      Comware adds before it removes; Junos and SR OS commit once.
    - `GatewayRedundancy` — the role reads from priority against 100; a group
      holds several virtual addresses, of which the first (main) is read;
      preemption is the default and is not written.
    - `InterfaceDhcp.set_interface_dhcp` — a changed keyed option is negated
      first. source: Data Book §1.1.4.6 p.28, §2.2.2.1 p.136 (the delta model, <!-- neutrality: allow -->
      stated in general, not per key), §6.8.2.2.5 p.1151. Comware sets options <!-- neutrality: allow -->
      in place.
    - `InterfaceDhcp.set_interface_dhcp` — a pool is bound to no interface: it
      serves requests arriving on an interface whose subnet holds its addresses,
      with that interface's mask, so a given network outside the interface's
      subnet is written as given and serves no client of that interface. source:
      Data Book §6.8.2.2.5 p.1151, §6.8.2.2.8 p.1153. <!-- neutrality: allow -->
    - `InterfaceDhcp` — an empty option value is refused per value (the
      running configuration drops it), and a decimal option is bounded to 0 to
      2**32-1 (unverified); a lease is written in whole minutes; a lease's
      hostname is read as the binding table prints it.
    - `InterfaceDhcp` — options, reservations and reserved ranges read back
      sorted; a reservation's MAC reads back in lower case; an option reads back in the text the family writes for it;
      the lease is rounded down to whole minutes.
    - `InterfaceDhcp` — a reserved range of the gateway alone is the driver's
      exclusion of the gateway and is not read back.
    - `InterfaceDhcp` — pool bounds are the pool's `network range`, written
      with a `netmask` line beside it so the network reads back; that line also
      sets the mask handed to clients (DHCP option 1), otherwise the receiving
      interface's. source: Data Book §6.8.2.2.5 p.1151, §6.8.2.2.9 p.1154.
    - `LinkAggregation` — the mode is each member's (LACP active or static); a
      group reads LACP unless a member is static, so a group without members
      reads LACP.
    - `NatRules` — NAT entries have no name: a rule reads back named after its
      mapping and is compared in that form; entry order is not kept.
    - `NatRules` — a NAT entry translates; admission is the ACL or zone
      firewall, so `allowed_inbound` / `allowed_remote_cidrs` are refused per
      value.
    - `NatRules` — an uplink spanning every translating interface reads back
      `"any"`, and a 1:Many rule's forwards read back named
      `<protocol>/<public port>` with uplink `"any"`.
    - `NatRules` (the three lists) — `no`, then add. source: Data Book §6.7.2.5 <!-- neutrality: allow -->
      p.1113, §6.7.2.6 p.1114. FortiOS updates in place; Junos commits once. <!-- neutrality: allow -->
    - `NtpConfig` — the SNTP client polls every server and picks the best
      stratum, so no server is preferred (`prefer` refused per value);
      VRF-scoped servers read back without their VRF.
    - `NtpConfig.get_sync_state` — the server whose `receive` column in `show
      sntp` is `synced`; the `synced` and `-` rows are printed, while a table
      of `-` rows only (unsynchronised) and an empty table (disabled) are
      inferred; no offset is published (`offset_ms` is `None`). source: Data
      Book §2.1.8.4.4 p.111.
    - `OperatorLogin.set_accounting` — the write copies the registry entry into
      the accounting method list, so a later `AaaClient.update_server` does not
      reach the copy; the caller re-issues the write.
    - `OperatorLogin.set_command_authorization` — the write copies the registry
      entry into the authorization method list, so a later
      `AaaClient.update_server` does not reach the copy; the caller re-issues
      the write.
    - `OperatorLogin.set_login_order` — the write copies the registry entry into
      the login method list, so a later `AaaClient.update_server` does not reach
      the copy; the caller re-issues the write.
    - `OperatorLogin` — a method list names one group of one protocol, with
      local first or last; local-first and no-local orders exist for RADIUS
      only; other orders are refused per value.
    - `OperatorLogin.set_command_authorization` — the local accounts alone read
      back `[LOCAL_ACCOUNTS]`.
    - `Ospf` — disabling removes the process; VRF processes are not read.
    - `Ospf` — an interface's participation is written as a `network` statement
      for the interface's own subnet, read from `RoutedInterfaces` at write time
      (a registry dependency): an address changed later leaves a stale
      statement, visible in the read.
    - `PcapCapture` — packets are recorded to the session's packet length (64
      bytes by default, left unchanged): headers, not payloads; the buffer is
      128 kB, circular.
    - `PcapCapture` — a `CaptureFilter` becomes the session's IPv4 access list
      (protocol, host and port, each direction); an IPv6 address or ICMP6 has
      no entry in that list and is refused per value.
    - `PortStatus` — a port is named as configured (the capitalised read mapped
      back); a negotiated port reads its negotiated duplex, never AUTO.
    - `PortStatus` — a status not starting with up (and not administratively
      down) reads DOWN; a duplex naming neither full nor half reads AUTO.
    - `RoutedInterfaces.set_interface` — an `enabled` that differs from the
      overlay's state on the overlay's tunnel is refused per value: the tunnel's
      administrative state is `SiteToSiteVpn`'s (§6 "Method grain (design
      question 11)", `SiteToSiteVpn`). source: Data Book §3.3.1.1 p.606 (the <!-- neutrality: allow -->
      interface's `shutdown` / `no shutdown`).
    - `RoutedInterfaces` — secondary and IPv6 addresses are not carried.
    - `RoutedInterfaces` — the default IP MTU (1500) is not printed and reads
      back None.
    - `RoutedInterfaces` — an SVI is a BVI (the routed interface of a bridge
      group), keyed by bridge group: its `vlan_id` is None unless it carries
      dot1q encapsulation; a VLAN sub-interface reads as a routed interface
      with that VLAN.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — RIP, IPsec, PPP and other routes read as UNKNOWN; the
      distance is dropped, the metric kept; the output interface is read as
      printed; connected routes are CONNECTED (no separate local route).
    - `SiteToSiteVpn.set_vpn_config` — a changed keyed overlay line is negated
      first. source: Data Book §1.1.4.6 p.28, §2.2.2.1 p.136, §9.6.3–9.6.5 <!-- neutrality: allow -->
      pp.1758–1762. Comware and VRP set the lines in place.
    - `SiteToSiteVpn.set_vpn_exclusions` — until the held class is removed it
      matches first (the held exit); afterwards the new one does: a mixed
      moment. With the same exit, the other list generation is added inside the
      applied class map before the held list goes: while both are matched, a
      flow either generation excludes is excluded. source: Data Book §8.7.2.2 <!-- neutrality: allow -->
      p.1355. Junos commits once; FortiOS and RouterOS update one object.
    - `SiteToSiteVpn` — a peer the inventory does not name reads back by its
      outer (NBMA) address; the prefix list keeps no entry order, so subnets
      read back sorted.
    - `SiteToSiteVpn.get_vpn_path_metrics` — loss, RTT and jitter are the
      latest measurement's, not averaged over the window.
    - `SiteToSiteVpn.get_vpn_peers` — a peer not in the up state reads
      UNREACHABLE; the device publishes no separate down word.
    - `StaticRoutes` — unnamed routes, routes to an interface or to the DHCP
      gateway, and VRF routes are not listed; a name reads back with the
      characters a `name` word cannot hold as `_`, cut to 128 characters.
    - `SyslogConfig` — the events sent to servers are chosen globally, so there
      are no per-destination roles (EVENT_LOG); the facility and a TCP or TLS
      transport are not carried.
    - `TrafficShaping.set_shaping_rules` — while both tails sit in the bound
      policy, a mixed moment. source: Data Book §10.1.2.2.1 p.1824 (classes <!-- neutrality: allow -->
      parsed in configuration order), p.1826, §10.1.2.1 p.1813. Junos and SR OS <!-- neutrality: allow -->
      commit once; Comware and VRP generate one class per changed rule.
    - `TrafficShaping.set_shaping_rules` — a rule named `vpn-exclusions` or
      `vpn-exclusions-b` is refused per value: those class names carry the
      exclusions' policy-route classes.
    - `TrafficShaping` — rule names are normalised; a priority is a priority
      class (HIGH, 20 %) or a bandwidth-share class (LOW, 10 %); a limit is a
      policer.
    - `TrafficShaping` — a policy-map class line the driver does not write
      (other than `police cir`, `set ip dscp`, `priority`, `bandwidth`) is not
      read; a class holding no priority or bandwidth line reads priority
      NORMAL.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      interface that could be one is read (loopbacks and VLAN interfaces
      included); one without a limit reads `BandwidthLimit(0, 0)` (unlimited).
  - **Juniper Junos OS** (62, and 2 failure outcomes)
    - `AaaClient` — a name is a configuration-group name (other characters read
      back as `_`); the RADIUS test takes the secret in clear, so only a RADIUS
      server registered through this driver instance can be probed; there is no
      TACACS+ probe.
    - `AaaClient.update_server` — every update rewrites the server's group
      whole (`delete groups …`, one commit): without *secret* the held secret
      is carried as the configuration prints it (`secret "$9$…"`), and a held
      group that prints no secret, or one in another form, is refused per
      value. On a unit with a master password for configuration encryption
      the configuration prints secrets as `$8$`, so there every update
      without *secret* is refused per value (the `$8$` form is documented, its
      input form is not). That `secret` takes a `$9$` value as the encrypted
      form is unverified. source: CLI Reference `radius-server (System)`,
      `tacplus-server`; "Master Password for Configuration Encryption".
    - `AccessLists` — a comment survives only inside a term name (other
      characters read back as `_`).
    - `AccessLists` — the `management` list is the whole loopback filter (every
      packet to the Routing Engine, routing protocols included, with an
      implicit discard at the end); an IPv4-only list also closes IPv6,
      dropping ND, OSPFv3 and BGP over IPv6 unless the list admits them.
    - `AccessLists` — the access list is the last filter of the unit's filter
      list; filters the driver did not write stay ahead of it and are not read.
    - `AccessLists` — every non-empty filter ends in the closing discard term
      at the highest term number, which the read strips only as the last term
      in that form; any other term of that number reads back, and a family
      with no active access-list filter bound reads back with a trailing
      allow-any rule.
    - `AccessLists` — a term is read only in the form the driver writes (one
      source address, destination address, protocol, source port, destination
      port, then accept or discard); any other condition, an `except` clause,
      a list of values, another action, a term the driver did not name, a
      deactivated term, filter or binding, or terms out of the written order
      make the binding read fail-open, and a rule whose IPv4 and IPv6 terms
      differ reads back once per family.
    - `AccessLists`, `Bgp`, `FirewallZones`, `SiteToSiteVpn` and
      `StaticRoutes` — a CIDR (a rule's source and destination, an advertised
      network, a zone's network, an overlay subnet or exclusion, a route's
      destination) is written network-normalised (host bits cleared), and
      reads back so.
    - `Bgp` — neighbours outside the two driver-named groups, and routing
      instances' BGP, are not read.
    - `DeviceHealth` — the processor load is 100 minus the Idle percent of the
      in-charge Routing Engine's first CPU utilization block in `show chassis
      routing-engine` (`Primary` as the later releases' word for the in-charge
      state: inferred), with its one-minute load average; memory is `show
      system memory`'s total and free (used = total − free), its Kbytes read as
      1024 bytes (inferred); a process's CPU time is whole seconds and `??` is
      no terminal (inferred); a log entry's tag is the process name without its
      id (the `name[pid]:` form is inferred), and the file is read as printing
      oldest first (inferred). source: CLI Reference, `show chassis
      routing-engine`, `show system memory`, `show system processes`, `show
      log`.
    - `DeviceInfo` — the serial number and the hardware version are the Serial
      number and Version of the `Chassis` row of `show chassis hardware` (an
      empty Version is `None`). `manufacturer` is refused: neither `show
      version` nor `show chassis hardware` prints one. source: CLI Reference,
      `show chassis hardware`.
    - `DeviceLifecycle` — an image's version is parsed from its package name.
    - `DeviceLifecycle.reset` — there is one reboot; the method names the
      channel, and the family resets through its own session without reading
      it.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.factory_reset` — zeroizing also erases log files and key
      values, not only the configuration.
    - `DeviceLifecycle.activate_image` (failure outcome) — a deviating member:
      the install (`request system software add`) is an operational request,
      not a candidate statement, so no `rollback 0` discards it: a failure
      after the install was acknowledged (a reply that does not name the
      package, the driver's pending marker not written) raises with the
      package installed for the next boot, and `list_images`, which takes the
      next boot from that marker, may not report it.
    - `DeviceLifecycle.rollback_image` (failure outcome) — a deviating member:
      `request system software rollback` is an operational request, not a
      candidate statement: a failure after it was acknowledged (the pending
      marker not cleared) raises with the rollback in effect for the next
      boot and the marker still naming the package installed before.
    - `DeviceLifecycle.rollback_image` — with no install pending in the driver's
      marker it raises: there is no previous image to return to, also when
      another package is staged and was never activated. source: Junos OS
      Software Installation and Upgrade Guide, `request system software add` and
      `request system software rollback`.
    - `DeviceLifecycle.import_configuration` — statements the device adds
      (version, printed defaults) are in the export besides the content.
    - `DeviceLifecycle` — the pending install is tracked in a device-held
      marker stamped with the boot it was written in; an install or rollback
      made outside the driver is not seen, and the next-boot read then names
      the marker's package or the running release.
    - `DeviceLifecycle.stage_image` — a checksum is checked with `file checksum
      sha-256` after the copy; the reference's sample digest is a placeholder,
      so the hexadecimal form of a real digest is inferred. source: CLI
      Reference, `file checksum sha-256`.
    - `DhcpClient` — release clears the client binding; the reference does not
      say a DHCPRELEASE is sent, and the client then starts over on its own.
    - `DhcpClient.release_ipv6` — `stateless` selects nothing.
    - `DhcpClient.renew_ipv6` — `stateless` selects nothing.
    - `Discovery` — the neighbour summary carries no management address.
    - `FirewallZones.add_zone` — a forward default other than the global default
      policy, and an input `reject`, are refused per value (above).
    - `FirewallZones` — the forward default is the device's global default
      policy, not the zone's; a write of another value is refused per value.
    - `FirewallZones` — the input default is the zone's host-inbound traffic
      (accept = all system services and protocols, drop = none); reject has no
      host-inbound form.
    - `GatewayRedundancy`, `InterfaceDhcp`, `Ospf` and `RoutedInterfaces` — an
      interface reads back with its logical unit (`ge-0/0/1` reads
      `ge-0/0/1.0`).
    - `GatewayRedundancy` — the role reads from priority against 100;
      preemption is the default and is not written; a VRRP group lives under
      one of the interface's IPv4 addresses, so an interface without one cannot
      hold a group.
    - `InterfaceDhcp.set_interface_dhcp` — the local server selects the pool
      whose network holds the address of the interface the request arrived on
      (or the relay's gateway address), so a given network outside the
      interface's subnet is written as given and serves no client of that
      interface. source: CLI Reference, `ip-address-first` (`pool-match-order`,
      the default: "If no gateway IP address is present, the local server uses
      the IP address of the receiving interface").
    - `InterfaceDhcp` — reservation names and range comments are Junos names
      (other characters read back as `_`); a name with the driver's prefix
      reads back as no name. An address option carries one address (a list is
      refused per value), and an integer option is a signed 32-bit value
      (refused per value outside it); both bounds are unverified.
    - `InterfaceDhcp` — a reservation's MAC reads back in lower case; an option reads back in the text the family writes for it.
    - `InterfaceDhcp` — pool bounds are the pool's `range` entries less the
      gateway: a bound on the gateway reads back as its neighbour. source: CLI
      Reference, `address-assignment (Address-Assignment Pools)`.
    - `LinkAggregation` — the aggregation mode is the bundle's, so every member
      shares it.
    - `NatRules` — a rule's name is the Junos rule name (characters
      normalised).
    - `NatRules` — a port forward matches its port on any destination address
      arriving from the uplink (the contract gives no public address).
    - `NatRules` — static NAT has no inbound allowance of its own; admission is
      the security policy, so a 1:1 rule's `allowed_inbound` must be empty.
    - `NtpConfig` — a server's routing instance, key and version are not read.
    - `NtpConfig.get_sync_state` — the association whose tally in `show ntp
      associations` is `*` or `o` gives the server and offset, the form the
      document prints; a reply with associations and none followed
      (unsynchronised) and an empty reply (disabled) are inferred. source: CLI
      Reference, `show ntp associations`.
    - `OperatorLogin.set_accounting` — the write copies the registry entry into
      the accounting configuration, so a later `AaaClient.update_server` does
      not reach the copy; the caller re-issues the write.
    - `OperatorLogin` — a login order names methods, so it holds every
      registered server of a method, in registry order, one run per method; a
      subset or an interleaving is refused per value.
    - `OperatorLogin` — command authorization is TACACS+ only (every registered
      TACACS+ server supplies the profile); `LOCAL_ACCOUNTS` is the fallback to
      the local login class, so `[LOCAL_ACCOUNTS]` leaves commands to the local
      class.
    - `OperatorLogin.get_command_authorization` — `[LOCAL_ACCOUNTS]` reads back
      while no server supplies the profile (the local login class alone, an
      unconfigured device included); with servers, they read back while the
      driver's authorization marker is configured, and the local fallback after
      them only when configured explicitly, so a device relying on the
      documented default reads its servers without it.
    - `OperatorLogin.set_accounting` — the servers read back in registry
      order, not the order written.
    - `Ospf` — routing instances' OSPF is not read; with both versions
      configured, OSPFv2 is read.
    - `PcapCapture` — the capture is selected by a sampling firewall filter,
      not tcpdump syntax; a `CaptureFilter` becomes the term's match
      conditions (protocol, address, port), and an IPv6 address or ICMP6 (the
      filter is IPv4) is refused per value; the sampling filter runs first and
      passes every packet on, and stop removes it.
    - `PortStatus` — Junos counts drops, not discards; drops are read as
      discards.
    - `PortStatus` — a physical link other than Up (and not administratively
      down) reads DOWN; a link mode other than Full-duplex or Half-duplex
      reads AUTO.
    - `RoutedInterfaces.set_interface` — an `enabled` that differs from the
      overlay's state on the overlay's tunnel is refused per value: the tunnel's
      administrative state is `SiteToSiteVpn`'s (§6 "Method grain (design
      question 11)", `SiteToSiteVpn`). source: CLI Reference, `disable
      (Interface)` (the `st0` unit's `disable`).
    - `RoutedInterfaces` — further IPv4 and IPv6 addresses are not carried; the
      first IPv4 address is read.
    - `RoutedInterfaces` — the MTU is the logical interface's IP MTU; the
      physical media MTU is not read.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — Access, Aggregate, IS-IS, RIP and other routes read as
      UNKNOWN; the preference is dropped; only the active route's selected next
      hop is read; non-unicast tables are skipped.
    - `SiteToSiteVpn` — a peer the inventory does not name reads back by its
      public address.
    - `SiteToSiteVpn.set_vpn_exclusions` — the breakout action is terminating,
      so a breakout flow is not evaluated by the access list after it in the
      unit's filter list.
    - `SiteToSiteVpn.set_vpn_exclusions` — a port the filter names by service
      (`http`) reads back as any port.
    - `StaticRoutes` — routes without a description, other routing instances'
      routes and further next hops are not listed.
    - `SyslogConfig` — EVENT_LOG is the facility `any`. No cited page shows that
      another facility holds exactly one of the other roles, so `authorization`,
      `firewall` and the rest read as the device's own words
      (*other_messages*), and SECURITY, FLOWS and URLS are refused per value
      (corrected 2026-12-28: `docs/proposals/2026-12-27-servers-channels-bindings.md`,
      P5, the family's row and "Design delta").
    - `SyslogConfig` — roles read back de-duplicated and sorted.
    - `TrafficShaping` — rule names are normalised to term-name characters; a
      priority is a default forwarding class (the scheduler map is the
      device's).
    - `TrafficShaping` — an uplink is its physical interface (class of service
      shapes the interface).
    - `TrafficShaping` — classifier terms pass packets on, so a later matching
      term can set another class or marking; the last match holds.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      interface that could be one is read (every physical interface, the
      loopback and the management port included); one without a limit reads
      `BandwidthLimit(0, 0)` (unlimited).
  - **Nokia SR OS** (52, and 2 failure outcomes)
    - `AaaClient` — a name is a configuration-group name (characters
      normalised).
    - `AaaClient` — a server named `local` is refused per value: the
      authentication order names the local accounts `local`.
    - `AaaClient` — the RADIUS authentication and accounting ports are
      protocol-wide: a per-server port other than 1812, or an accounting port,
      is refused per value; `acct_port` reads None.
    - `AaaClient.test_server_reachable` — the status is the periodic health
      check's, per method and address, not a fresh request within the timeout.
    - `AaaClient.update_server` — every update rewrites the group's servers
      whole (`delete` of its remote servers, one commit): without *secret* the
      held secret is pasted back as printed (`"<cipher> hash2"`), and a held
      server that prints no secret, or one not in that form, is refused per
      value. source: MD-CLI Command Reference, `configure system security aaa
      remote-servers radius | tacplus server`; MD-CLI User Guide §4.12.1 (an
      encrypted value is pasted back as printed).
    - `AccessLists` — an interface has one IPv4 and one IPv6 filter per
      direction and a match ends evaluation: a foreign filter or the QoS
      classifier on the slot is not composed with, and the write and read are
      refused per value. A non-empty list closes both families, so an IPv4-only
      list also takes the IPv6 slot and is refused when the QoS classifier
      holds it.
    - `AccessLists` — `management` is the system-wide management access filter:
      one list for every service, entries match no destination address and no
      port range, and there is no egress list.
    - `AccessLists` — an entry is read only in the form the driver writes
      (the protocol, its address, `eq`/`port`/`range` ports, one `accept` or
      `drop`); any other match field, another action, an entry without an
      action, or an embedded filter inside the driver's filter makes the
      binding read fail-open, and a rule whose IPv4 and IPv6 entries differ
      reads back once per family.
    - `AccessLists.get_acl` — a management filter whose IPv4 or IPv6 default
      action passes unmatched traffic reads back with an allow-any tail; reject
      reads as deny.
    - `AccessLists`, `Bgp` and `StaticRoutes` — a CIDR (a rule's source and
      destination, an advertised network, a route's destination) is written
      network-normalised (host bits cleared), and reads back so.
    - `Bgp` — neighbours outside the driver's group and VPRN BGP are not read.
    - `DeviceHealth` — the processor load is `show system cpu`'s Usage share of
      the sample period; memory is the pools' summary in `show system
      memory-pools`, total being the current total size plus the available
      memory (inferred), so used plus free is below total; a log entry's host
      is the system name and its tag the application, its severity, event id
      and subject not carried. source: Clear, Monitor, Show, and Tools CLI
      Command Reference Guide, `show system cpu`, `show system memory-pools`,
      `show log log-id`.
    - `DeviceHealth.read_running_processes` — refused: `show system cpu` prints
      CPU time per task group and `show system memory-pools` per pool; no read
      prints a process id. source: the same guide.
    - `DeviceInfo` — the serial number is the Hardware Data of the "Chassis 1
      Detail" section of `show chassis detail` (that every platform prints the
      section so is inferred from the one sample). `manufacturer` is refused:
      no chassis or Hardware Data label carries one, and the vendor named in
      the version banner's text is not taken; no hardware revision is published
      (`None`). source: Clear, Monitor, Show, and Tools CLI Command Reference
      Guide, `show chassis` (Table 75).
    - `DeviceLifecycle` — the running image is the booted BOF's primary
      location, so a fallback boot is not seen; the version is read from the
      first runtime file.
    - `DeviceLifecycle` — a reboot starts from the saved configuration:
      committed but unsaved changes are lost.
    - `DeviceLifecycle.activate_image` — the boot options are their own
      configuration region (`edit-config bof`): its `commit` takes effect and
      `admin save bof` follows, so between the two the committed location is
      not yet in the saved boot options: a boot-list moment with no traffic
      effect. source: MD-CLI User Guide §4.9.5. Comware avoids it.
    - `DeviceLifecycle.activate_image` (failure outcome) — a deviating member:
      a save refused or not acknowledged raises with the new image locations
      committed and not saved to the BOF file. source: MD-CLI User Guide
      §4.9.5.
    - `DeviceLifecycle.rollback_image` (failure outcome) — a deviating member,
      as `activate_image`: a refused or unacknowledged `admin save bof` raises
      with the booted image's location committed and not saved.
    - `DeviceLifecycle.rollback_image` — with no image pending it re-selects the
      running image's location: no change, also when another image is staged and
      was never activated. source: SR OS Basic System Configuration Guide 22.10,
      "Boot Options".
    - `DeviceLifecycle.reset` — there is one reboot; the method names the
      channel, and the family resets through its own session without reading
      it.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.import_configuration` — elements the device prints
      (defaults, header comments) are in the export besides the content.
    - `DeviceLifecycle.stage_image` — a checksum is refused per value, a driver
      decision: `file checksum sha256` digests one file, while an image is a
      directory of two or more runtime files and `ImageSource` carries one
      digest. source: Basic System Configuration Guide 24.10, "Displaying file
      checksums"; MD-CLI Command Reference Guide, `file checksum`.
    - `Discovery` — the neighbour summary carries no management address; the
      neighbour's port ID is as advertised (often an ifIndex, not a port name).
    - `GatewayRedundancy` — the role reads from priority against 100;
      preemption is the default and is not written; owner mode is not used;
      only the first backup address is read.
    - `InterfaceDhcp.set_interface_dhcp` — the local server selects the pool by
      the relay's gateway address, the interface's own address (`pool-selection
      use-gi-address`), so a given network outside the interface's subnet is
      written as given and serves no client of that interface. source: MD-CLI
      Command Reference, `configure router dhcp-server dhcpv4 pool-selection
      use-gi-address scope`.
    - `InterfaceDhcp` — reserved ranges carry no label (a range with a comment
      is refused per value); an integer option is refused per value; an
      option reads back in the text the family writes for it.
    - `InterfaceDhcp` — pool bounds are the pool subnet's `address-range`
      entries less the gateway: a bound on the gateway reads back as its
      neighbour. source: MD-CLI Command Reference Guide, `configure router
      dhcp-server dhcpv4 pool` (`subnet … address-range … end`).
    - `LinkAggregation` — the aggregation mode is the LAG's, so every member
      shares it; a LAG without a description reads back by its name.
    - `NtpConfig` — a server's router instance, key and version are not read
      (servers are written in the Base instance).
    - `NtpConfig.get_sync_state` — `show system ntp` gives the disabled state
      (not configured, or administratively down), and the association whose
      State in `show system ntp servers` is `chosen` gives the server and
      offset; the labels and the synchronised form are printed, while the `No`
      and `down` line forms, a reply with no chosen association and `chosenPPS`
      in lower case are inferred. source: Clear, Monitor, Show, and Tools CLI
      Command Reference Guide, `show system ntp` (Table 359).
    - `OperatorLogin` — a login order names methods, each once, holding every
      registered server of a method in registry order; a subset or an
      interleaving is refused per value.
    - `OperatorLogin` — command authorization and accounting are per method;
      `LOCAL_ACCOUNTS` in the authorization list is the authentication order's
      local method, so the authorization list and the login order are coupled:
      `set_command_authorization` accepts only the order the held login order
      implies and refuses another per value. source: MD-CLI Command Reference,
      `system security user-params authentication-order order` (the order serves
      authentication and authorization).
    - `OperatorLogin.set_accounting` and `set_command_authorization` — the
      servers read back in registry order, not the order written.
    - `Ospf` — other instances and VPRN OSPF are not read; with both versions
      configured, OSPFv2 is read.
    - `PcapCapture` — the capture mirrors the interface's whole port (every SAP
      or VLAN on it) in both directions; a `CaptureFilter` that constrains
      anything (protocol, host or port) is refused per value, since the mirror
      carries no match fields.
    - `PcapCapture` — the CPM buffer holds 20 MB and drains every 0.5 s, so
      faster capture drops packets; the file is complete only after stop.
    - `PortStatus` — the counters are the port's Ethernet statistics; LAG and
      connector ports are listed as the port listing shows them.
    - `PortStatus` — an operational state other than up (with the
      administrative state up) reads DOWN; an operational duplex other than
      full or half reads AUTO.
    - `RoutedInterfaces` — secondary IPv4 and IPv6 addresses are not carried.
    - `RoutedInterfaces` — VPRN interfaces read as `<service>:<interface>`;
      their routing instance is not carried.
    - `RoutedInterfaces` — an SVI's VLAN is the dot1q tag of its VPLS's first
      SAP; a QinQ tag reads as no VLAN.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — Local routes read as CONNECTED; IS-IS, RIP, aggregate and
      other routes read as UNKNOWN; the preference is dropped; a local route's
      next hop is its interface.
    - `SiteToSiteVpn` — a peer the inventory does not name reads back by its
      peer address.
    - `StaticRoutes` — routes without a description, VPRN, black-hole and
      indirect routes, and further next hops are not listed.
    - `SyslogConfig` — a role is an event stream (EVENT_LOG main, SECURITY
      security); FLOWS and URLS are not log sources and are refused per value;
      at most 10 collectors.
    - `SyslogConfig` — roles read back de-duplicated and sorted.
    - `TrafficShaping` — a rule's name is its entry description (80
      characters); a priority is a forwarding class, and queueing is the port's
      QoS policy.
    - `TrafficShaping` — an address-range rule matches the destination address
      only.
    - `TrafficShaping` — the ingress rate is whole Mbps (other values refused
      per value); an uplink reads back by its port, and a zero limit (0/0)
      reads back as no entry for the port.
    - `TrafficShaping.get_shaping_rules` — an `action fc` the driver does not
      write (other than `ef` and `af`) reads priority NORMAL, as does an entry
      without one.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      configured port is read, access ports included; one without a limit
      reads `BandwidthLimit(0, 0)` (unlimited).
  - **HPE/H3C Comware 7** (67, and 3 failure outcomes)
    - `AaaClient` — an HWTACACS scheme's authorization and accounting servers
      are written as its authentication server; secondary servers are not
      carried.
    - `AaaClient` — a server named `local` is refused per value: the domain's
      method lists name the local accounts `local` beside the scheme names.
    - `AaaClient.test_server_reachable` — the timeout is not passed (the
      scheme's timers apply); an HWTACACS server's state is the device's
      tracking, not a login sent now.
    - `AaaClient.update_server` — a *protocol* change from a held RADIUS
      scheme given without *secret* is refused per value: the new HWTACACS
      scheme's authorization server needs a key the held scheme never carried
      (a RADIUS scheme's `key` names authentication and accounting only). From
      a held HWTACACS scheme each key line of the new scheme is the held line
      of the same kind, in the form the configuration prints it (`cipher` or
      `simple`), and a kind the held scheme prints no key for is refused per
      value; that a RADIUS scheme takes an HWTACACS scheme's encrypted key is
      unverified.
      source: Command Reference 02-AAA, `key (RADIUS scheme view)` and `key
      (HWTACACS scheme view)` ("cipher: Specifies the key in encrypted form").
    - `AaaClient.update_server` (failure outcome) — a *protocol* change writes
      the new RADIUS or HWTACACS scheme, then removes the held one (`undo
      radius scheme` / `undo hwtacacs scheme`); it is not atomic: each line
      takes effect as it is entered, and the driver puts nothing back. A
      rejected first line (the new scheme's view) leaves the held scheme as
      it was; a rejected later line of the new scheme (a `primary` line, or a
      `key` line, whose carried key's acceptance by the other scheme is
      itself unverified) leaves the new scheme as far as it was written,
      possibly without its key, beside the held one; a rejected removal
      leaves both schemes. In the last two cases the name is held by both
      schemes, an exception to one entry per name that exists only after a
      rejected change: `list_servers` lists the name twice, the complete
      entry (address and a key line of every kind the scheme writes) first,
      else the entry that prints an address, else RADIUS; `get_server`
      returns the first. The working entry is never hidden where the read
      shows its address and every key line; a held scheme missing a key line
      of a kind it writes reads as incomplete, so a change to RADIUS cut
      short after its address line reads as the half-written RADIUS scheme.
      `remove_server` removes both, and `update_server` with the partial
      scheme's protocol completes it and removes the other. That an HWTACACS
      scheme is accepted under a name a RADIUS scheme holds, and the reverse,
      is unverified (Command Reference 02-AAA, `radius scheme` and `hwtacacs
      scheme`, state neither); were it refused, the new scheme's first line
      is rejected, the held one stays, and the protocol change never succeeds
      on that device.
    - `AccessLists` — a `management` rule is filed under the services its port
      selects (any; TCP 22 SSH, 23 Telnet, 80 HTTP, 443 HTTPS); a
      single-service management binding's rule reads back any/any.
    - `AccessLists` — every non-empty list ends in the driver's closing deny at
      the highest rule ID, stripped only while it denies everything; any other
      rule there reads back and leaves an interface list open; a fail-open list
      reads back with an allow-any tail.
    - `AccessLists` — a rule is read only in the form the driver writes
      (`permit`/`deny`, the written protocol, `source`/`destination`,
      `eq`/`range` ports, the interface's `vpn-instance`); any other field or
      state — another protocol, `gt`/`lt`/`neq`, `time-range`, `fragment`,
      `dscp`, `logging`, an object group, another VPN instance — makes the
      binding read fail-open, and a rule whose IPv4 and IPv6 copies differ
      reads back once per family.
    - `AccessLists` — on an interface bound to a VPN instance, every driver
      rule, the closing rule too, carries that instance; a rule written
      without it, or with another, reads fail-open there.
    - `AccessLists.set_acl` — on an interface, another `packet-filter` number is
      bound beside the held one before the held one goes; how two lists in one
      direction are evaluated is not stated by the vendor, and each closes with
      an explicit rule, so a verdict both agree on holds. A login service's new
      binding replaces the held one in one command. source: Comware 7
      Configuration Guide 01-ACL ("a maximum of 32 ACLs to the same direction of
      an interface"); Command Reference 01-ACL `packet-filter`; Command
      Reference 14-SSH `ssh server acl`, 03-Login management `telnet server
      acl`. Junos and SR OS commit once.
    - `AccessLists`, `SiteToSiteVpn` and `StaticRoutes` — a CIDR (a rule's
      source and destination, an overlay subnet or exclusion, a route's
      destination) is written network-normalised (host bits cleared), and
      reads back so.
    - `Bgp` — disabling BGP removes the instance; a peer not enabled in the
      IPv4 unicast family is not listed; BGP-VPN instances are not read.
    - `DeviceHealth.get_seconds_uptime` — uptime is reported to the minute.
    - `DeviceHealth` — the processor load is the five-second total usage of
      `display cpu-usage`; memory is the `Mem:` row of `display memory`, its
      buffers and cache summed and the available figure from the `-/+
      Buffers/Cache` row, its KB read as 1024 bytes (inferred); a process's CPU
      time is the HH:MM:SS `display process` prints (read as CPU time and, from
      100 hours on, as whole hours: inferred); a log entry's tag is
      `Module/Level/Mnemonic`. source: Comware 7 Command Reference 11-Device
      management `display cpu-usage`, `display memory`; 16-Process monitoring
      and maintenance `display process`; 25-Information center `display
      logbuffer`.
    - `DeviceInfo` — the serial number and the manufacturer are
      `DEVICE_SERIAL_NUMBER` and `VENDOR_NAME` of slot 0's block in `display
      device manuinfo` (slot 0 as the device itself: inferred; an IRF system
      prints a block per slot); no hardware version is published (`None`).
      source: Comware 7 Command Reference 11-Device management, `display device
      manuinfo`.
    - `DeviceLifecycle` — an image's version is parsed from its file name;
      running images without a staged package are listed by their system image
      file, without a version.
    - `DeviceLifecycle.rollback_image` — with no image pending it raises: there
      is no previous image to return to, also when another image is staged and
      was never activated. source: Comware 7 Fundamentals Command Reference,
      `boot-loader`.
    - `DeviceLifecycle.reset` — the method names the channel, and the family
      resets through its own session without reading it; a forced reboot is
      not used.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.factory_reset` — restoring the factory defaults also
      clears the operation data, not only the configuration.
    - `DeviceLifecycle.import_configuration` — device-generated lines are
      in the export besides the content.
    - `DeviceLifecycle.import_configuration` (failure outcome) — whether the
      replace command accepts the header of the family's own export is
      unverified; this matters to a caller that restores by importing an
      export again.
    - `DeviceLifecycle.stage_image` — a checksum is checked with `sha256sum`
      after the download; that the command takes the file's path on flash is
      inferred (the reference names a file bare). source: Command Reference
      05-File system management `sha256sum`.
    - `DhcpClient` — there is no renew command: renew re-runs the client
      (release, then a new DISCOVER / SOLICIT), not a unicast RENEW.
    - `DhcpClient.release_ipv6` — `stateless` selects nothing.
    - `DhcpClient.renew_ipv6` — `stateless` selects nothing.
    - `Discovery.get_neighbors` — the list form carries no management address.
    - `FirewallZones.add_zone` — a forward `accept` is refused per value:
      traffic between zones needs a permitting zone pair (above).
    - `FirewallZones.create_zone` (failure outcome) — the deprecated member runs
      `add_zone`, then `add_zone_interface` per interface, each applied as it
      runs: a member rejected after the first leaves what the members before it
      wrote.
    - `FirewallZones.remove_zone_network` — refused, as `add_zone_network` is: a
      zone keeps only interfaces.
    - `FirewallZones` — traffic between zones is discarded unless a zone pair
      permits it, so `default_forward` reads back drop; reject has no
      packet-filter action; a zone pair with any policy other than the driver's
      permit-everything pair cannot be named, and its read raises.
    - `FirewallZones` — the permitted direction is stateless packet filtering
      (the ASPF return-traffic policy is not written); zone names are
      case-insensitive and five system zones (Local, Trust, DMZ, Management,
      Untrust) exist once any zone is created, so a neutral zone named like one
      is that system zone.
    - `GatewayRedundancy` — the role reads from priority against 100;
      preemption is the default and is not written; second and later virtual
      IPs are not read.
    - `InterfaceDhcp.set_interface_dhcp` — an address pool applied to the
      receiving interface is the one the server selects for that interface's
      clients, whatever its network, so a given network outside the interface's
      subnet is written as given and served to that interface's clients. source:
      Configuration Guide 03-DHCP, "Principles for selecting an address pool";
      Command Reference 03-DHCP `dhcp server apply ip-pool`.
    - `InterfaceDhcp` — an INTEGER option is written as four bytes whatever the
      option code's width and reads back as HEX (a value outside 0 to 2**32-1
      is refused per value); an empty option value is refused per value (the
      display drops it); the excluded range has no label and is global; a
      lease's hostname is not in the lease table.
    - `InterfaceDhcp` — the pool's subnet and gateway are the given `network`
      and `gateway`; while they are absent, the interface's address at write
      time, and a pool written for an interface without an address has neither.
    - `InterfaceDhcp` — a reservation's MAC reads back in lower-case colon
      form; reserved ranges read back sorted.
    - `InterfaceDhcp` — the pool's gateway is kept out of the leases by the
      pool's own `forbidden-ip <gateway>` when it lies inside the network, and
      is not read as a reserved range. source: Command Reference 03-DHCP
      `forbidden-ip` (DHCP address pool view).
    - `InterfaceDhcp` — pool bounds are the pool's `address range`, written in
      place; bounds that are the subnet's hosts write no range. source: Command
      Reference 03-DHCP `address range`.
    - `LinkAggregation` — the aggregation mode is the group's, so every member
      shares it.
    - `NatRules` — a rule's name is the mapping's rule name (normalised); a
      mapping without one reads back with a derived name; entry order is not
      kept.
    - `NatRules` — 1:1 mappings are global and apply on every interface with
      static NAT enabled, so the 1:1 list shares one uplink (per-rule uplinks
      refused per value).
    - `NatRules` — a NAT mapping translates; admission is the ACL or zone
      firewall, so `allowed_inbound` / `allowed_remote_cidrs` are refused per
      value.
    - `NatRules` — an uplink spanning every `nat outbound` interface reads
      back `"any"`, and a 1:Many rule's forwards read back with uplink
      `"any"`; a forward's name reads back with the characters the name
      field cannot hold as `_`.
    - `NatRules` (the three lists) — `undo`, then add. source: Comware 7 Command
      Reference 05-NAT, `nat static outbound`, `nat server`. FortiOS updates in
      place; Junos commits once.
    - `NtpConfig` — VPN-instance servers read back without their instance.
    - `NtpConfig.get_sync_state` — the clock status of `display ntp-service
      status` (both forms printed), the system peer as the server, and the
      offset of the session `display ntp-service sessions` marks as the current
      reference source (`None` where none is marked); a running configuration
      without `ntp-service enable` is disabled, which for a device started with
      its factory default configuration is inferred. source: Command Reference
      06-NTP.
    - `OperatorLogin.get_command_authorization` — while no `authorization
      command` is written, reads the domain's `authorization default` methods,
      which then apply, and `[LOCAL_ACCOUNTS]` while those are not written
      either. source: Command Reference 02-AAA `authorization command`
      (Default), `authorization default` ("The default authorization method of
      an ISP domain is local").
    - `OperatorLogin` — a method list names at most one RADIUS and one HWTACACS
      scheme, with local only first or last; command authorization is HWTACACS
      or local; login accounting takes one scheme; command accounting is
      HWTACACS only.
    - `OperatorLogin.get_login_order` — reads `[]` in two states. One: VTY
      logins do not authenticate through the domain: the VTY line class
      without `authentication-mode scheme` (the VTY default is password), or a
      VTY line view with its own mode other than scheme (or `protocol inbound`
      alone, which leaves the line at the default). Two: the VTY lines are in
      scheme mode but the default domain holds no `authentication login`
      line, so its `authentication default` methods (local by default) apply.
      `[]` then names no source the contract has: it is not the local-only
      order, which reads `[LOCAL_ACCOUNTS]`. `set_login_order` writes the
      domain's `authentication login` line and scheme mode in the class view
      and in each such line view. source: Command Reference 03-Login
      management `line class vty`, `line vty`, `authentication-mode`;
      Configuration Guide 03, "User lines" ("A non-default setting in user
      line view takes precedence over a non-default setting in user line
      class view"); Command Reference 02-AAA `authentication login`,
      `authentication default`.
    - `OperatorLogin.set_accounting` — a RADIUS server accounts login sessions
      only; command accounting is HWTACACS alone, so none is written for RADIUS
      (an as-found HWTACACS command accounting is removed).
    - `Ospf` — disabling removes the process; processes other than 1 are not
      read.
    - `PcapCapture` — the device captures incoming packets only: an interface
      capture sees what it receives, not what it sends.
    - `PcapCapture` — a `CaptureFilter` becomes the capture filter expression
      (libpcap grammar); the ICMP and ICMP6 qualifiers are not quoted in the
      reference (unverified).
    - `PortStatus` — the interface display counts errors, not discards
      (discards read 0).
    - `PortStatus` — a current state other than UP (and not administratively
      down) reads DOWN; a speed-duplex text naming neither full nor half
      duplex reads AUTO.
    - `RoutedInterfaces.set_interface` — an `enabled` that differs from the
      overlay's state on the overlay's tunnel is refused per value: the tunnel's
      administrative state is `SiteToSiteVpn`'s (§6 "Method grain (design
      question 11)", `SiteToSiteVpn`). source: Command Reference 18-Tunneling,
      `shutdown` ("shut down a tunnel interface", tunnel interface view).
    - `RoutedInterfaces` — secondary and IPv6 addresses are not carried.
    - `RoutedInterfaces` — the default MTU (1500 on Ethernet, VLAN and
      aggregate interfaces) is not printed and reads back None.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — RIP, IS-IS and other origins read as UNKNOWN; the
      preference is dropped, the cost kept; the output interface is read in its
      abbreviated printed form.
    - `SiteToSiteVpn.set_vpn_exclusions` — while both nodes sit in the applied
      policy, a mixed moment. source: Configuration Guide 08-Policy-based
      routing, "Policy" ("A smaller node number has a higher priority"). Junos
      commits once; FortiOS and RouterOS update one object.
    - `SiteToSiteVpn` — a peer the inventory does not name reads back by its
      public address; a spoke registers with at most two VAM servers (primary
      and secondary); only advertised subnets are held, and they read back
      sorted.
    - `SiteToSiteVpn.get_vpn_peers` — a peer not in the up state reads
      UNREACHABLE; the device publishes no separate down word.
    - `StaticRoutes` — routes without a description, routes to an output
      interface without a next hop, and VPN-instance routes are not listed.
    - `SyslogConfig` — there are no per-destination roles (EVENT_LOG); a log
      host's facility, filter and TCP options are not carried.
    - `TrafficShaping.set_shaping_rules` — while both generations are
      associated, a mixed moment. source: Command Reference 02-QoS, `classifier
      behavior` (`insert-before`). Junos and SR OS commit once.
    - `TrafficShaping` — rule names are normalised; a priority is an EF (HIGH)
      or AF (LOW) queue with a fixed share.
    - `TrafficShaping` — a traffic behavior line the driver does not write
      (other than `car cir`, `remark dscp`, `queue ef`, `queue af`) is not
      read; a behavior holding no queue line reads priority NORMAL.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      interface that could be one is read (loopbacks, VLAN interfaces and NULL0
      included); one without a limit reads `BandwidthLimit(0, 0)` (unlimited).
  - **Fortinet FortiOS** (69, and 1 failure outcome)
    - `AaaClient` — secondary and tertiary servers of an entry are not carried;
      a RADIUS entry's accounting goes to one accounting server at the entry's
      address.
    - `AaaClient.list_servers` — an entry whose fields cannot be read (a name,
      address or port that is no text or no number, an accounting table that
      is no list of objects) is not listed; a read of it by name raises.
    - `AaaClient.test_server_reachable` — the timeout is not passed (the
      entry's own timeout applies).
    - `AaaClient.update_server` — a *protocol* change without *secret*
      carries the held secret: it is read in plain with `GET
      /api/v2/cmdb/user/radius/<name>?plain-text-password=1` (`user/tacacs+/
      <name>` for a TACACS+ entry) and written as the new entry's `secret` /
      `key`. Where the plain read is refused, or returns no plain value (an
      `ENC …` form, a mask, nothing), the change is refused per value before
      any write: the driver never writes the server without its key. The
      reply's field names (`secret` on a RADIUS entry, `key` on a TACACS+ one,
      as the CLI Reference names the settings), that a value not in plain
      shows the read was not granted, and whether a unit needs an
      administrator profile or setting for the plain read (the tip states
      none) are unverified. The tip says the secondary server's secret is not
      visible with this read; the driver carries the primary server only, as
      it writes one. source: Fortinet Community technical tip "Using the
      FortiGate API to retrieve the RADIUS or TACACS+ secret key" ("it is
      possible to view the decrypted form by querying the FortiGate's API.
      The query will be done with '?plain-text-password=1'"; the paths
      `/api/v2/cmdb/user/radius/…` and `…/user/tacacs+/…`; "The secondary
      server's secret will NOT be visible with this method").
    - `AaaClient.update_server` — a *protocol* change (with *secret*, or the
      held secret read in plain) deletes the held entry from its table before
      creating the entry in the other table, so between the two the server is
      not registered; a rejected create leaves it removed, and the driver puts
      nothing back. The tables
      differ (`user/radius`, `user/tacacs+`), but whether the unit accepts one
      name in both at once is not documented (a user group names its member
      servers by name alone, `config user group` `set member`), so the driver
      does not write the new entry first. source: CLI Reference `config user
      radius`, `config user tacacs+`, `config user group`.
    - `AccessLists` — an interface binding filters forwarded traffic only
      (traffic to the unit is the `management` binding's); an accepted flow is
      admitted by the ACL's firewall policy and no later policy (NAT, security
      profiles) sees it; `management` is one list for every service and
      interface (a single-service management binding cannot be bound).
    - `AccessLists.set_acl` — while the new block's entries move ahead and the
      held block is deleted, each packet meets the start or the end verdict, but
      the list as a whole is neither. source: FortiOS 7.2.0 CLI Reference,
      `config firewall local-in-policy`, `move <id> before <id>`; 7.2.0
      Administration Guide, "Local-in policy". The window holds on 7.2, the
      line the driver targets. From 7.4.1 a configuration transaction on the
      REST API is the mechanism that avoids it, and a driver for 7.4.1 or later
      is expected to use it. source: FortiOS 7.4 Administration Guide,
      "Workspace mode" (changes are "not implemented until the transaction is
      committed"). Junos and SR OS commit once.
    - `AccessLists` — an entry is read only as the driver writes it (enabled,
      no negate, the `always` schedule, the binding's interfaces, one
      service, one address per field, no Internet Service or user match);
      any other entry of the block, and an active entry the driver did not
      write that sits ahead of the block and can match the binding's
      traffic, make the binding read fail-open; a policy whose IPv4 and IPv6
      halves differ, or lack one, reads back once per family.
    - `Bgp` — "disabled" is local AS 0 with no neighbours or networks (there is
      no enable switch).
    - `Bgp.get_bgp_neighbors` — the received-prefix count is not in the
      neighbour monitor (None).
    - `Bgp.get_learned_routes` — path attributes beyond the next hop are not
      carried.
    - `Bgp.get_bgp_neighbors` and `get_learned_routes` — a neighbour or path
      monitor row that cannot be read (a field that is no text or no number)
      is not listed.
    - `DeviceHealth` — the uptime, processor and memory figures are read from
      `get system performance status` over the CLI, the REST API publishing no
      uptime duration (a REST resource-usage `uptime` field that a vendor staff
      reply contradicts is not read); the uptime is in whole minutes, so
      `wait_for_boot` needs the CLI session. The processor figure is user +
      system + nice of the `CPU states` line; memory is the `Memory` line's
      total, used and free, read as KiB (inferred), the freeable figure not
      carried. source: FortiOS 6.0 CLI Reference, `get system performance
      status`; Fortinet technical tip "How to check FortiGate uptime using the
      CLI and GUI".
    - `DeviceHealth.read_running_processes` — refused: `diagnose sys top`
      prints process name, PID, status, CPU and memory usage, but no CPU time.
      source: FortiOS 6.2 Cookbook, "Running processes".
    - `DeviceHealth.read_log_entries` — the system event log in memory, over
      REST (the endpoint, `GET /api/v2/log/memory/event/system`, is inferred);
      an entry's timestamp is the row's `date` and `time` as printed, its host
      the `devname` and its tag the `subtype`. The `devname` and `msg` fields
      are unverified (the reference read names `date`, `time`, `subtype` and
      `level`). source: FortiOS 7.2.7 Log Message Reference, "Log message
      fields".
    - `DeviceInfo` — the serial number is the `serial` of the system status
      read; `manufacturer` is refused and `hardware_version` is `None`: the
      read prints neither. source: FortiOS 7.4 REST API, `GET
      /api/v2/monitor/system/status` (the FortiOS 7.4.8 sample of the Fortinet
      technical tip "Python script example for FortiGate REST API").
    - `DeviceLifecycle` — an image's id is the unit's name for the installed
      image (model, version, build) from the partition list; the staged file's
      name is not kept.
    - `DeviceLifecycle.rollback_image` — with no image pending, the other
      partition's image becomes the next boot (two partitions). source: FortiOS
      7.2.0 Administration Guide, "Upgrading individual device firmware";
      FortiOS 7.2.0 CLI Reference, `execute set-next-reboot`.
    - `DeviceLifecycle.reset` — the method names the channel, and the family
      resets through its own session without reading it.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.stage_image` — an FTP server's port and credentials are
      not passed.
    - `DeviceLifecycle.import_configuration` — statements the unit prints
      (defaults, generated objects) are in the export besides the content;
      content already held is not imported again (the restore restarts the
      unit).
    - `DeviceLifecycle.stage_image` — a checksum is refused per value: `execute
      restore secondary-image` takes no digest, and no FortiOS reference read
      publishes a check of a stored image against a SHA-256 (an absence,
      unverified as such). source: FortiOS 6.0 CLI Reference, `execute restore
      secondary-image`.
    - `DhcpClient` — `stateless` selects nothing; the interface's DHCPv6 mode
      is its configuration.
    - `Discovery` — the local port is an index, not a name; LLDP reception must
      be enabled.
    - `Discovery` — a neighbour row that cannot be read (a field that is no
      text, an address list that is no list of objects) is not listed.
    - `FirewallZones.add_zone` — an output `drop` or `reject`, and an input
      `reject`, are refused per value.
    - `FirewallZones.remove_zone_network` — refused, as `add_zone_network` is: a
      zone keeps only interfaces.
    - `FirewallZones` — an input default of reject reads as drop (a local-in
      deny drops).
    - `FirewallZones` — a policy whose action is neither accept nor deny
      (IPsec, redirect, …) cannot be named: its read raises, and writes leave
      it as found.
    - `FirewallZones.list_zones` — a zone whose member list the unit prints in
      a form that cannot be read is not listed; a read of it by name raises.
    - `GatewayRedundancy` — the role reads from priority against 100; IPv6
      virtual routers are not carried.
    - `GatewayRedundancy` — a virtual router that cannot be read (a VRID or
      priority that is no number, an address or interface name that is no
      text) is not listed, nor are the entries of a VRRP table that is no list
      of objects; a read of it by VRID raises.
    - `InterfaceDhcp` — the pool is the given `network` without the given
      `gateway` (while they are absent, the interface's subnet without its own
      address); an excluded range's comment is not carried; at most four DNS
      servers; an integer option is refused per value; an option reads back in
      the text the family writes for it.
    - `InterfaceDhcp.get_dhcp_leases` — the lease's VLAN is not reported (0).
    - `InterfaceDhcp.get_dhcp_leases` — a lease whose hostname is no text
      (null: the client sent none) reads hostname `""`; a lease whose MAC or
      address cannot be read is not listed, so one client never fails the
      list.
    - `InterfaceDhcp` — pool bounds are the server's `ip-range` entries, split
      around the gateway: a bound on the gateway reads back as its neighbour.
      In the deprecated form the bounds are checked against the interface's
      subnet after the server and interface reads; a bound outside it, bounds
      leaving no address once the gateway is excluded, or any bound on an
      interface without an address raise `ValueError` before any write, the
      relay setting included. source: CLI Reference, `config system dhcp
      server` (`config ip-range`).
    - `LinkAggregation` — LACP passive reads as LACP; the LACP rate and the
      redundant-interface type are not carried.
    - `LinkAggregation` — an aggregate whose name or member list cannot be
      read (no text, no list of objects) is not listed.
    - `NatRules` — a 1:1 mapping's inbound allowances belong to the firewall
      policies referencing the VIP and are not carried; VIPs are unordered; a
      1:Many rule's forwards read back with their rule's uplink.
    - `NtpConfig` — there is no preferred-server flag (`prefer=False`); the
      FortiGuard servers (the default) read as no servers.
    - `NtpConfig.get_sync_state` — `diagnose sys ntp status` over the CLI:
      `synchronized: yes` with the `selected` peer and its clock offset is the
      form the document prints; the `no` and `disabled` values, and the line's
      presence while synchronisation is disabled, are inferred; the server is
      the configured name the selected peer was resolved from. source: Fortinet
      technical tip "Troubleshooting Tip: NTP synchronization issue".
    - `OperatorLogin.set_accounting` — TACACS+ accounting is a setting of its
      own that holds each server's key, copied from the registry entry, so a
      later `AaaClient.update_server` does not reach the copy; the caller
      re-issues the write.
    - `OperatorLogin` — the local fallback of command authorization is implicit
      (a local administrator keeps its profile), so servers read back with the
      local accounts last whether or not the order names them, and the local
      accounts alone read back `[LOCAL_ACCOUNTS]`; accounting is unordered
      (registry order).
    - `Ospf` — OSPFv2 assigns areas by network prefix, not per interface, so an
      interface without an IPv4 address cannot be placed; OSPFv3 is per
      interface; an automatic cost reads None; "disabled" is the process
      without areas, networks and interfaces.
    - `Ospf` — OSPFv2 participation is a `network` statement for the interface's
      own subnet, read from `RoutedInterfaces` at write time (a registry
      dependency): an address changed later leaves a stale statement, visible in
      the read.
    - `PcapCapture` — the unit keeps a capture under its entry's id, not the
      output file name; the driver maps one to the other, and `read_capture`
      takes either.
    - `PcapCapture` — a capture is a `config firewall sniffer` entry, created
      first (the unit assigns its id), then started, stopped and downloaded by
      that id over the Monitor API; the entry and its results stay on the
      unit after `stop_capture`, and only `read_capture` with `rm_pcap` clears
      the results and removes the entry. That the Monitor's "packet capture
      entry" is this entry is inferred; the start, stop and download replies,
      the filter fields on 7.2.0, and the actions on 7.4.4 and later (where
      the GUI keeps its captures in `config firewall on-demand-sniffer`) are
      unverified. source: the fortinet.fortios Ansible collection,
      `fortios_monitor` (`start.system.sniffer`, `stop.system.sniffer`,
      `clear.system.sniffer`: `mkey`, "ID of packet capture entry", an
      integer), `fortios_monitor_fact` (`system_sniffer_download`) and
      `fortios_firewall_sniffer`; FortiOS CLI Reference, `config firewall
      sniffer`; FortiOS 7.0 Administration Guide, "Packet capture filters".
    - `PcapCapture` — a `CaptureFilter` becomes the entry's `host`, `port` and
      `protocol` fields (the protocol as its IANA number): an IPv6 host is
      refused per value (the documented forms are IPv4), and the deprecated
      `start_tcpdump` raises `ValueError` for an `additional_filters`
      expression and a non-integer port (the entry has no free-form filter
      field). A capture no IPv4 host narrows keeps IPv6 packets, one nothing
      constrains keeps every packet, and a port without a protocol matches TCP
      and UDP (inferred from the fields' descriptions).
    - `PcapCapture.start_capture` — a start rejected after the entry was
      created leaves the entry on the unit (the driver puts nothing back); the
      error carries the entry's id in a note, and the output file maps to it,
      so a DELETE of the entry (`/api/v2/cmdb/firewall/sniffer/<id>`) removes
      it.
    - `PcapCapture.start_capture` — the entry is created with the table's
      default `status enable`; the same table holds the one-arm sniffer
      policies, and any effect of an enabled entry beyond the capture is not
      documented. That an entry created with `status disable` would still
      start is unverified, so the driver does not create it disabled. source:
      FortiOS CLI Reference, `config firewall sniffer` (`status`
      "Enable/disable the active status of the sniffer", default enable).
    - `PcapCapture` — on FortiOS 7.0.x the entry's `max-packet-count` defaults
      to 4000, so a longer capture ends by itself; the driver sets no bound
      (7.4.1 prints no such field), and the bound on 7.2 and 7.4, if any, is
      unverified. source: FortiOS CLI Reference 7.0.11, `config firewall
      sniffer`.
    - `PcapCapture.read_capture` — with `rm_pcap` the read stops at a failed
      step and raises naming it, nothing put back: a refused download or a
      failed decode leaves the results and the entry on the unit (the read
      can be retried); after a good decode a refused clear leaves the results
      and the entry, and a refused removal leaves the entry with its results
      cleared, the decoded output not returned (the error's note names the
      entry).
    - `PcapCapture.read_capture` (failure outcome) — each step (download,
      clear results, remove capture entry) is named on a failure, and
      nothing is sent after it: the clear and the removal run only after a
      good decode, and no removal follows a refused clear.
    - `PortStatus` — discards are not in the interface monitor (0); an
      administratively down interface reads DISABLED.
    - `PortStatus` — a duplex other than 1 (full) or 0 (half), or none, reads
      AUTO.
    - `PortStatus` — a monitor record that cannot be read (a name that is no
      text, a speed or counter that is no whole number) is not listed; an
      interface whose configured name is no text is not known to be down.
    - `RoutedInterfaces` — secondary and IPv6 addresses are not carried;
      aggregate members are not routed interfaces.
    - `RoutedInterfaces` — a VLAN interface is created only with its parent,
      which the contract does not carry, so a write names an existing VLAN
      interface.
    - `RoutedInterfaces` — an interface whose fields cannot be read (a name or
      address that is no text, an MTU or VLAN ID that is no number) is not
      listed; a read of it by name raises. A leased address the monitor prints
      as no text reads as none (the configured address).
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — the administrative distance is not carried; RIP, IS-IS
      and kernel routes read as UNKNOWN.
    - `RoutingRead` — a monitor row that cannot be read (a field that is no
      text or no number) is not listed.
    - `SiteToSiteVpn` — one phase 1 names one remote gateway, so a spoke dials
      its first hub and further hubs are refused per value; DISABLED leaves the
      provisioned tunnel without role or selectors; unadvertised subnets are
      not written; an exclusion is IPv4 with one port range per side.
    - `SiteToSiteVpn` — path metrics are the SD-WAN health check's current
      values on the tunnel, not a window.
    - `StaticRoutes` — routes are keyed by sequence number with the name in the
      comment (entries without one, or whose comment is no text, are not
      testbed-owned); the exit interface is derived from the next hop and not
      carried.
    - `StaticRoutes` — the overlay's default route is an entry of the static
      route table: it is left out of the static-route reads and its name is
      reserved (`add_static_route` raises `ValueError`, `remove_static_route`
      raises `KeyError`).
    - `SyslogConfig` — every destination receives the event, security and
      web-filter logs at its severity; only forward-traffic logs are per
      destination (FLOWS), so a destination reads EVENT_LOG plus FLOWS when on.
    - `TrafficShaping` — an IP-range match is an address object; a port match
      is a service on TCP and UDP.
    - `TrafficShaping.get_uplink_limits` — the uplinks are the interfaces the
      unit marks as WAN; one without a limit reads `BandwidthLimit(0, 0)`
      (unlimited), and a limit on an interface of another role is not read.
  - **MikroTik RouterOS** (56)
    - `AaaClient.add_server` and `update_server` — accounting is one switch of
      the login service (`/user aaa accounting`) for every server, so an entry's
      accounting port cannot be given against it: an entry without an
      accounting port is refused per value while login accounting is on (a
      factory unit has it on), and an entry with one while it is off. source:
      RouterOS documentation, "User" ("Remote AAA": `accounting`).
    - `AccessLists` — an interface binding filters forwarded traffic only
      (traffic to the router is the `management` binding's input chain);
      `management` is one list for every service and interface; the per-service
      form is a prefix allow-list that cannot order or deny, so a
      single-service management binding is refused per value.
    - `AccessLists` — an entry is read only in the form the driver writes; an
      active entry of the driver's block in any other form (a port match the
      model cannot carry, another action, an added matcher) is left out, and
      the binding reads fail-open (a trailing allow-any rule).
    - `Bgp` — the local AS and advertised networks are the driver's template
      and address list; a neighbour is a driver-named connection using the
      template (eBGP or iBGP by AS numbers); connections and templates the
      driver did not name are not read; a network is sent only if a matching
      IGP route exists.
    - `Bgp.get_bgp_neighbors` — a session not established reads IDLE (a flag,
      not the FSM state); a neighbour without a session reads IDLE with no
      count.
    - `Bgp.get_learned_routes` — path attributes are not carried.
    - `Bgp.reset_session` — the peer is looked up in the driver's
      configuration; the session list supplies only the identifier the reset
      addresses, so a configured neighbour with no session listed (nothing to
      reset) raises.
    - `DeviceHealth` — the processor figure is `cpu-load` (all cores); used
      memory is the total less the free, the REST values read as byte counts
      (inferred); a log entry's timestamp is its `time` as printed (the date
      left out for an entry of the same day), its tag the `topics` and its host
      the router's identity. source: RouterOS documentation, "Resource", "Log".
    - `DeviceHealth.read_running_processes` — refused: the profiler reports CPU
      usage per process class, without process ids. source: RouterOS
      documentation, "Profiler".
    - `DeviceInfo` — the manufacturer is `/system resource` `platform` (the
      field is printed; that the platform name is the manufacturer's is
      inferred); the serial number is `/system routerboard` `serial-number`,
      refused on a router that is no RouterBOARD (x86, CHR), which prints none
      (inferred); no hardware revision is published (`None`). source: RouterOS
      documentation, "Resource", "RouterBOARD".
    - `DeviceInfo.software_version` — the release channel after the version
      number is dropped.
    - `DeviceLifecycle` — an image's id is its RouterOS version from the file
      listing; the package file name is not kept; RouterBOOT firmware is not an
      image here.
    - `DeviceLifecycle.rollback_image` — with no image waiting it raises:
      RouterOS keeps no previous image, so another image is activated by its id.
      source: RouterOS documentation, "Upgrading and installation" ("Standard
      upgrade", "Manual upgrade").
    - `DeviceLifecycle.factory_reset` — no option is sent (the options that
      keep users or skip the defaults keep part of the configuration), so the
      router users go too and the harness then logs in with the default
      account.
    - `DeviceLifecycle.factory_reset` — the method names the channel, and the
      family resets through its own session without reading it.
    - `DeviceLifecycle.reset` — the method names the channel, and the family
      resets through its own session without reading it.
    - `DeviceLifecycle.stage_image` — a staged file is identified by name and
      package version; a damaged held file of that name is not detected or
      fetched again.
    - `DeviceLifecycle.import_configuration` — defaults the router prints are
      in the export besides the content; content already held is not imported again (a
      replace reboots).
    - `DeviceLifecycle.stage_image` — a checksum is refused per value: the
      fetch tool's properties name no checksum, and the file list no hash.
      source: RouterOS documentation, "Fetch", "Files".
    - `DhcpClient` — `stateless` selects nothing; the DHCPv6 client's request
      is its configuration.
    - `Discovery` — the neighbour's port is its interface-name field (inferred
      for LLDP); the management address is the neighbour's highest configured
      address; CDP- and MNDP-only neighbours are not read.
    - `FirewallZones.remove_zone_network` — refused, as `add_zone_network` is: a
      zone keeps only interfaces.
    - `FirewallZones` — the IPv6 filter carries the same block as IPv4 and the
      reads take the IPv4 one; a default with no active rule reads accept (the
      chain's own default).
    - `FirewallZones` — a driver rule edited by hand to an action the contract
      cannot name (passthrough, jump, return, …) is written back whole by
      every other write, but reading it raises.
    - `FirewallZones` — a zone pair or default held by two driver rules reads
      its first rule (the one the chain evaluates, as on FortiOS); the next
      zone write keeps only that one.
    - `GatewayRedundancy` — the role reads from priority against 100; VRRP
      interfaces are driver-named; IPv6 virtual routers are not carried.
    - `InterfaceDhcp` — the pool is the given `network` without the given
      `gateway` (while they are absent, the interface's subnet without its own
      address) and the reserved ranges; a reserved range reads back as a gap
      (comment not carried); servers the driver did not name are not read. An
      address option carries one address (a list is refused per value), and an
      integer option is bounded to 0 to 2**32-1 (refused per value); both bounds
      are unverified.
    - `InterfaceDhcp` — an option reads back in the text the family writes for it.
    - `InterfaceDhcp.get_dhcp_leases` — the lease's VLAN is not reported (0).
    - `InterfaceDhcp` — pool bounds are the pool's `ranges` (the bounds less
      the reserved ranges and the gateway), read back as its first and last
      address: a side at the subnet's edge reads `None`, so a reserved range or
      a bound at that edge reads back as a bound or as `None`, and a bound on
      the gateway reads back as its neighbour. In the deprecated form the bounds
      are checked against the interface's subnet after the address read; a
      bound outside it, bounds leaving no address once the gateway is excluded,
      or any bound on an interface without an address raise `ValueError` before
      any write (no pool without a subnet is written, so no bounds read back
      `(None, None)` for want of one). Bounds and reserved ranges that together
      leave the pool no address raise `ValueError` before the first write.
      source: RouterOS documentation, "IP Pools" (`ranges`).
    - `LinkAggregation` — other bonding modes are not aggregation groups and
      are not read; LACP passive reads as LACP; the LACP rate and hash policy
      are not carried.
    - `NatRules.set_one_to_one_rules` — a 1:1 mapping is two entries, so between
      the two `PATCH`es the directions disagree. source: RouterOS documentation,
      "NAT" (`netmap`, one direction per entry); REST API "Overview" (one object
      per request). FortiOS holds both directions in one object; Junos commits
      once.
    - `NatRules` — a 1:1 mapping's inbound allowances are the filter's and are
      not carried; lists are unordered; a 1:Many rule's forwards read back with
      their rule's uplink; a forward's uplink "any" is a
      rule without an ingress interface (it also matches LAN-side traffic).
    - `NetworkProbe` — the ICMP probe passes when any of the echoes is
      answered, and the timeout is the REST call's own bound (60 s), not per
      echo; the TCP probe is a transient Netwatch TCP-connect entry removed
      after its first status.
    - `NtpConfig` — DHCP-added (dynamic) servers are not read; there is no
      server preference (`prefer` refused per value).
    - `NtpConfig.get_sync_state` — the client's `status`, `synced-server` and
      `system-offset`: `stopped` or a disabled client is disabled,
      `synchronized` synchronised, `waiting` and `using-local-clock`
      unsynchronised; the REST form of `system-offset` (seconds as text) is
      unverified. source: RouterOS documentation, "NTP".
    - `OperatorLogin.set_command_authorization` — authorization is the user
      group the login returns, so only the order the held login order implies is
      accepted; another is refused per value. source: RouterOS documentation,
      "User" ("Remote AAA": `use-radius`, `default-group`); "User Manager",
      "Attributes" (`Mikrotik-Group`: "User's group for local users.").
    - `OperatorLogin` — the local accounts read back first in a login order,
      whatever the order written, and an order without servers reads back as
      the local accounts alone; the local accounts alone in command
      authorization read back `[LOCAL_ACCOUNTS]`; accounting reads back
      unordered.
    - `Ospf` — the instance and areas are driver-named, and others are not
      read; a template names one interface; a template without a cost reads
      None; "disabled" means the instance, its areas and templates are removed.
    - `PcapCapture` — there is one sniffer, so one capture at a time, and the
      handle is the capture file's name; a `CaptureFilter` becomes the
      sniffer's match fields (protocol, host address, port), and ICMP6 has no
      sniffer protocol value and is refused per value; a start sets every
      field, so a field the filter leaves out does not keep the previous
      capture's.
    - `PcapCapture` — the sniffer stops itself at its file limit (1000 KiB by
      default), so a longer capture ends early.
    - `PortStatus` — drops are the interface's receive/transmit drop counters
      (queue drops not added); no link reads DOWN, disabled reads DISABLED.
    - `PortStatus` — a port whose monitor reports no rate reads duplex AUTO.
    - `RoutedInterfaces` — further and IPv6 addresses are not carried (the
      first static IPv4 is read); bonding members and VRRP interfaces are not
      routed interfaces; a bridge with ports reads as a routed interface, one
      without as a loopback.
    - `RoutedInterfaces` — a VLAN interface is created only with its parent,
      which the contract does not carry, so a write names an existing VLAN
      interface.
    - `RoutedInterfaces` — the subnet is written as a dotted mask, and reads
      back so (a prefix length written reads back dotted).
    - `RoutingRead` — the metric carried is the route's distance, not a
      protocol metric (OSPF cost, BGP MED); RIP, DHCP, modem and VPN routes
      read as UNKNOWN.
    - `SiteToSiteVpn` — one peer names one remote address, so a spoke initiates
      to its first hub (further refused); the hub's overlay address stands for
      the networks behind it; unadvertised subnets are not written; DISABLED
      disables the peer and removes the driver's policies.
    - `SiteToSiteVpn.set_vpn_exclusions` — a policy port the device names by
      service reads back as any port.
    - `SiteToSiteVpn.get_vpn_peers` — a hub reads only its connected spokes;
      the uplink is the peer's local address.
    - `SiteToSiteVpn.get_vpn_peers` — a peer not in the up state reads
      UNREACHABLE; the device publishes no separate down word.
    - `StaticRoutes` — routes are keyed by the id the router assigns, with the
      name in the comment (uncommented or dynamic entries are not
      testbed-owned); routes are written to the main table.
    - `SyslogConfig` — a server is a driver-named remote logging action in list
      order; roles are topics (EVENT_LOG info, FLOWS firewall); SECURITY and
      URLS have no topic and are refused per value.
    - `TrafficShaping.set_shaping_rules` and `set_uplink_bandwidth` — a rule's
      limit beside a held downlink limit, and the reverse, are refused per
      value: one packet mark per packet. source: RouterOS documentation,
      "Queues" (no queue keeps both limits on one mark).
    - `TrafficShaping` — a port match classifies TCP and UDP alike; a limit of
      0 is no limit.
    - `TrafficShaping.get_uplink_limits` — the device marks no uplink, so every
      interface row is read (bridges, VLANs and the loopback included); one
      without a limit reads `BandwidthLimit(0, 0)` (unlimited).

## 9. Verification

The design is verified against the reference corpus (`docs/archetypes/README.md`,
"The reference corpus and the `conformance` check") before it lands, and by
the usual gates after.

**Reference drivers (stage 4).** One reference driver per ratified family —
eight — in the maintainers' private corpus, in the shape a real driver takes:
a `VitroDevice` with the family's published transports as routes, one
implementation per capability, every method carrying out the family's
published operation with a `source:` citation, and every unsupported cell
raising `NotSupportedError` with the source of the absence. They are written
against the core code on this design's `archetype:` PR and prove that each
member maps onto each family's way of working; they are never run against a
device. What they must show for this archetype in particular:

- **Interface admin over the four interface kinds** (§6 Interface admin): a
  routed port with a static address, a DHCP-client or PPPoE WAN interface, a
  loopback, and an SVI or sub-interface — `enabled` round-trips on each without
  the driver writing an address it was not given, for every family that
  publishes the kind. A family that cannot is the overturn condition of §6.
- **The per-method unsupported cells** of §2: every ◐ and ✗ cell is an explicit
  `NotSupportedError` with a source, or a mapping with a source that settles it
  as ✓, and the generated reference matrix agrees with §2 cell by cell
  (verification question 3). The checkable list is every ◐ and ✗ cell of §2
  as it stands when Status moves to `accepted for verification`, every ◐¹ of
  the OneOS6 column among them.
- **Capture with its transfer path** (§6 On-box packet capture): the capture
  mapping names how the file reaches the harness on each family — pulled
  off-box by the driver, or pushed by the box to a harness-side file server
  (SR OS, and Comware 7's URL form).
- **Composition read** (§6 SD-WAN policy): for every member a family
  satisfies by a sequence of primitives, the mapping names the primitives it
  writes after the rule and policy names it was given, so the member's read
  reconstructs from device state.
- **The plugin driver shape**: one typed route holder per transport, every
  capability aliased from it explicitly, and static conformance checked by
  the type checker on the concrete driver class.
- **Write outcome** (§8, acknowledge, do not verify; failure outcomes). A
  write promises its acknowledgement, not the device's resulting state: the
  call returns normally only when the family acknowledged the write, and
  raises a rejection error when the device refused it, from the device's own
  error output or status. Whether the device then holds the state asked for is
  shown by the contract's paired read (design question 8) and confirmed by the
  test, directly or through a `testoperations` operation it opts into — never
  by the driver reading the state back. What the device normalises on a write
  (ordering, filled defaults, a mode it forces) is stated in the member's
  docstring, or, for one or two families, in the family's §8 list, so the test
  author compares with that knowledge. A removal promises the same: the
  acknowledgement of the delete, not the absence. A rejection partway through
  a multi-step write raises naming the step, and the driver writes nothing on
  the failure path; the state after a rejection is the as-found state where
  the family commits atomically, otherwise the steps applied before the
  rejection (§8 Failure outcomes, per family). A lever names the observation
  that confirms it. The core makes this possible — every write has a read that
  shows its effect (`docs/archetypes/README.md`, design question 8):
  `set_interface` / `get_interface`, `add_server` / `get_server`, `set_acl` /
  `get_acl`, the `set_*` / `get_*` pairs of NAT, zones, QoS, VPN, NTP, syslog,
  OSPF, BGP, first-hop redundancy, link aggregation, interface DHCP and
  operator login, `import_configuration` / `export_configuration`, and the
  image writes against `list_images` (the staged id is listed; the activated
  image, or after a rollback the previous one, is `next_boot`). The levers are
  reload and reset (confirmed by `wait_for_boot` and the uptime), the firmware
  upgrade (confirmed by `wait_for_boot` and then
  `DeviceInfo.software_version`), factory reset, boot finalisation, DHCP
  release and renew, capture start and stop (confirmed by `read_capture` of the
  stopped file) and the routing-peer reset (the device's acknowledgement). The
  test reads the confirming observation after the lever. The driver performs no
  check after a lever: it raises when the device rejects the lever or when the
  acknowledgement the family publishes for it is missing
  (`docs/archetypes/README.md`, "Write outcome" and "Acknowledged calls"),
  except that `factory_reset` may report a refusal as `False`; the error type
  is the driver's. What three calls confirm, and
  what they leave to the caller:
  - **The routing-peer reset.** The neighbour's session state alone cannot
    show that a reset happened when the session re-establishes fast.
    Confirming that it went down and came back is temporal, a
    `testoperations` concern, and the model has no flap or uptime
    observation for a peer (`GAPS.md`).
  - **A reachability probe.** A device that refuses to run a probe raises;
    `False` means the probe ran and the target did not answer.
  - **A DHCP renew.** The call returns once the device has issued the
    renew. When the new lease shows depends on the server, and confirming
    it is the caller's.

**Package gates (stage 4 and after).** Per-capability protocol-conformance
tests; archetype registration and the `runtime_checkable` `isinstance` gate
in the device-types test; the `register_device_type` capability-only purity
gate (`test_archetype_purity.py`); strict mypy and pyright; the twin,
appliance, CPE, switch and host regressions, unchanged by the reuse
dispositions except the defaulted fields, the de-branding renames (with their
deprecated aliases) and the `extend` rows, whose added members every existing
implementer carries (§12); the neutrality scan and the review
of every public text.

**Real drivers (after landing, in consumer plugins).** The version-pinned
re-verification of the three trigger columns against the exact firmware the
first drivers attach to, the OneOS6 column against the *OneOS6 Data Book*
grading of stage 4 among them; a capture conformance run proving the file the router
wrote is read through the driver's transfer path and can be bracketed beside
a traffic-controller capture; and a composition conformance run proving
that the reads reconstruct from device state and that a sequence failed
midway raises naming the step, at least on `sdwan_policy.set_uplink_selection` and
`l3_firewall.set_outbound_rules`. Those are driver facts; a failure that
changes the shape returns through a `delta:`.

### Precise types

**The rule.** Every change in this section follows C1–C6 of
`docs/architecture/precise-types-design.md`: the records are plain dataclasses, a
deprecation is stated (docstring, `@deprecated` on a member or class, register row,
changelog), and `testoperations` carries the transition; a renamed class follows rung 5
and stays a plain alias.

Each change, the rule it follows, the form a released caller or implementer keeps, and
the reader that serves both forms:

| Change | Rule | Old form | Reader |
| --- | --- | --- | --- |
| renamed capabilities (`NatRules`, `WanUplinks`, `AaaClient`) and `RadiusServerConfig` (M4, M5, M35) | rung 5 rename | plain alias `Old = New` (register kind `alias`) | — |
| `PcapCapture` new names (`start_capture`, `stop_capture`, `read_capture`) and `CaptureFilter` (M37, M81) | shape 5 + C5 | old names `@deprecated` | the `testoperations` capture operations fall back to the old names; their `filters` and `opts` give way to `capture_filter`, `display_filter` and `fields` (M93) |
| `AclBinding`, `ManagementService` (M6), `LoginSource` (M36) | new, C4/C5 (a new type takes the bare `E`) | none (new on this design's PR) | — |
| zone actions: `Zone`, `ZonePolicy` and the `FirewallZones` setters take `DefaultAction \| str` (M88, M89) | C4 | plain word stored as given | — |
| `factory_reset` erases the configuration (M80) | docstring narrowing, effective at once (released signature) | `method` unchanged | — |
| `set_uplink_bandwidth`, `set_global_client_bandwidth`: `0` is no limit in that direction, as in `BandwidthLimit` (§6 QoS; M78) | docstring narrowing, effective at once (released signatures) | parameters unchanged | — |
| port and match pairs: `SwitchAclRule`, `FlowMatch`, `PortForwardRule` ports; `ShapingRule`, `L7Rule` match (`TrafficMatch`) (M82–M85, M87) | C3 | text field kept | `testoperations.pairs` |
| `BandwidthLimit` readers: `get_uplink_limits`, `get_global_client_limit` (§6 QoS; M76, M77) | shape 5 | tuple readers `@deprecated` | — |
| `SwitchAcl` (M6) | rung 5; a separate deprecated class, not an alias; `L2Switch.switch_acl` narrows to `AccessLists` at removal (shape 6) | `str` binding | `testoperations.pairs.parse_acl_binding` |
| placeholder announcements: `""`, `0`, `"any"` and `["any"]` as "not reported" or "any" on `RouteEntry`, `DhcpLeaseObservation`, `SwitchAclRule`, `FlowMatch`, `NatInboundAllow`, `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule`, `DhcpLease` and `VpnPeerStatus` (M86) | shape 6 | — | — |

The empty tuple of a typed port field has three meanings, each stated on its record: any
port (`SwitchAclRule`, `FlowMatch`), no port given (`PortForwardRule`), and invalid
(`PortMatch`, which holds at least one range).

The register rows are in `packages/testprotocols/DEPRECATIONS.md`; a placeholder
announcement narrows the field at its removal step, not before.

**Vocabulary and boundary decisions.**

- `ManagementService` is the contract's neutral set, not a device vocabulary: a service
  only one family offers cannot be expressed, by design.
- `LoginSource = str | LocalAccounts` (more members since: the deltas of 2026-12-26 and
  2027-01-01) is a sum type of a server name and a plain-`Enum` sentinel, not a C4 `E | str` widening: the local-accounts member never equals a
  server name.
- The stated exception: `read_capture(display_filter, fields)` takes two open values in
  the decoder's own language (display-filter text and field names), as the
  capture-analysis operations `marking_observation` and `path_placement` use them; the
  contract does not type a decoder's grammar.
- Not adopted, with the reasons:
  - a reset-method enum: no released spellings exist, a released caller passes `"sw"`,
    and no family acts on the method;
  - a factory-reset scope enum: every scope beyond the configuration erase is offered by
    one family, `all` included (the next table);
  - a typed DHCP option content: every family writes `(type, text)`, so the released
    pair is kept, with the integer width stated;
  - a typed twin for `NatInboundAllow.ports`: no family accepts an inbound allowance.

**Factory-reset scopes.** What the reviewed families offer beyond the reset
`factory_reset` performs:

| Scope | Families (of 8) | Status |
| --- | --- | --- |
| configuration erase, images kept | 8 | what `factory_reset` does |
| configuration and images (`all`) | 1 (IOS XE) | `GAPS.md` |
| secure erase | 1 (IOS XE) | `GAPS.md` |
| keep interfaces | 1 (FortiOS) | `GAPS.md` |
| keep accounts | 1 (RouterOS) | `GAPS.md` |
| no defaults | 1 (RouterOS) | `GAPS.md` |

Every reference driver sends its configuration erase whatever `method` says; the IOS XE
driver sends `factory-reset config` and no longer sends `factory-reset all`. The five
wider scopes are one `GAPS.md` entry (2026-10-06, factory-reset scopes beyond the
configuration erase).

**DHCP option values.** `DhcpOption` keeps its released `(type, value)` pair, *value*
being text of the kind *type* names. Its docstring states one rule beyond that: an
`INTEGER` value's width is fixed by its option code (RFC 2132 and the code's own
definition), and a driver refuses a value its device cannot carry. The
IOS XE and VRP reference drivers write an integer as 4-byte hex whatever the code's
width, and it reads back as `HEX`; each records this as a documented `lossy:` line.

**Corpus impact.** The reference drivers read each port and match pair through
`testoperations.pairs`, fill both forms on every read, and refuse a stated
constraint (a VLAN id, a binding name, port bounds, a bandwidth sign, a capture port)
with `ValueError` before any I/O; `NotSupportedError` stays for a value a family cannot
express.

## 10. Sources

The charter (§1) carries the sources for the trigger version lines, capture and the competitor version lines. The matrix sources follow.

Public vendor documentation consulted for the §1 baselines and the §2 concept
check. The vendor-isolation rule forbids vendor names and URLs in the
`testprotocols` package **source**, not in this design record — the same
convention the SD-WAN appliance doc follows.

**Cisco (IOS-XE 17.9 baseline)**

- IOS XE Cupertino 17.9.1 release-notes index (platform families):
  <https://www.cisco.com/c/en/us/support/ios-nx-os-software/ios-xe-cupertino-17-9-1/model.html>
- Release Notes for Cisco ISR 1000 Series, IOS XE 17.9.x:
  <https://www.cisco.com/c/en/us/td/docs/routers/access/1100/release/17-9/isr1k-rel-notes-xe-17-9-x.html>
- Release Notes for Cisco ASR 920 Series, IOS XE 17.9.x:
  <https://www.cisco.com/c/en/us/td/docs/routers/asr920/release/notes/17-9-1/b-rn-xe-17-9-1-asr920.html>
- Release Notes for Cisco ASR 900 Series, IOS XE 17.9.x:
  <https://www.cisco.com/c/en/us/td/docs/routers/asr903/release/notes/17-9-1/b-rn-xe-17-9-x-asr900.html>
- Release Notes for Catalyst IR1101, IR1800, IR8140, IR8340, IOS XE 17.9.1:
  <https://www.cisco.com/c/en/us/td/docs/routers/IIoT/release-notes/17-9-1/b-17-9-1-release-notes-iot-router.html>
- Catalyst SD-WAN onboarding guide — autonomous and controller modes:
  <https://www.cisco.com/c/en/us/td/docs/routers/sdwan/26x-later/onboarding/sdwan-onboarding-guide/device-install-upgrade-17-2-later/autonomous-and-controller-modes.html>
- Catalyst 8500 software configuration guide — deploy IOS-XE and SD-WAN:
  <https://www.cisco.com/c/en/us/td/docs/routers/cloud_edge/c8500/software-configuration-guide/c8500-software-config-guide/Autonomous-Controller.html>
- Programmability Configuration Guide, IOS XE Cupertino 17.9.x (NETCONF,
  RESTCONF, gNMI, model-driven telemetry, ZTP):
  <https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/prog/configuration/179/b_179_programmability_cg.html>
- NETCONF Protocol chapter, 17.9.x (candidate datastore, confirmed commit):
  <https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/prog/configuration/179/b_179_programmability_cg/m_179_prog_yang_netconf.html>
- Security and VPN Configuration Guide, IOS XE 17.x — Zone-Based Policy
  Firewalls (the ◐ since stage 4: a zone is a group of interfaces, traffic
  between zones drops without a per-zone forward default, and there is no
  reject action):
  <https://www.cisco.com/c/en/us/td/docs/routers/ios/config/17-x/sec-vpn/b-security-vpn/m_sec-zone-pol-fw-xe.html>
- Security Configuration Guide: Access Control Lists, IOS XE Release 3E —
  "IP Access List Entry Sequence Numbering" (placement by number, `no
  <n>`, the duplicate-entry and duplicate-number rules, `ip access-list
  resequence`, `show ip access-lists`; "Sequence numbers are not
  nvgened"):
  <https://www.cisco.com/en/US/docs/ios-xml/ios/sec_data_acl/configuration/xe-3e/sec-acl-seq-num.html>
- IPv6 Configuration Guide, Cisco IOS 15.2S — "IPv6 Access Control Lists"
  (`[sequence value]` in the `permit` and `deny` syntax; `show ipv6
  access-list` printing `sequence 10`; no placement, removal or resequence
  stated):
  <https://www.cisco.com/en/US/docs/ios-xml/ios/sec_data_acl/configuration/15-2s/ip6-acls.html>
- Network Services Configuration Guide, IOS XE 17.x — Embedded Packet Capture:
  <https://www.cisco.com/c/en/us/td/docs/routers/ios/config/17-x/ntw-servs/b-network-services/m_nm-packet-capture-xe.html>
- CUBE Configuration Guide, IOS XE 17.6 onwards — supported platforms (voice
  platform scoping):
  <https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/voice/cube/ios-xe/config/ios-xe-book/supported-platforms.html>
- Security Configuration Guide: Unified Threat Defense, IOS XE 17 — Snort IPS
  (security-bundle tier):
  <https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/sec_data_utd/configuration/xe-17/sec-data-utd-xe-17-book/snort-ips.html>
- IP Routing Configuration Guide, IOS XE 17.x — PBR support for multiple
  tracking options (IP SLA + track + `set ip next-hop verify-availability`;
  SD-WAN policy by composition):
  <https://www.cisco.com/c/en/us/td/docs/routers/ios/config/17-x/ip-routing/b-ip-routing/m_iri-pbr-mult-track-0.html>

**Huawei (VRP 5.170 / NetEngine AR V300R019 baseline)**

- NetEngine AR V300R019 — displaying version information (`Version 5.170`):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112347/fd9eedcc/displaying-version-information>
- NetEngine AR V300R019 NETCONF YANG API Reference (firewall, NetStream, NQA,
  TWAMP, LLDP, SNMP):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112399>
- NetEngine AR V300R019 — QoS: configuring a traffic policy:
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112355/cd28133e/configuring-a-traffic-policy>
- NetEngine AR600/6100/6200/6300 V300R019 Command Reference — NAT configuration
  commands:
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112391/29a820da/nat-configuration-commands>
- NetEngine AR V300R019 — Security: example for configuring ASPF and port
  mapping (firewall zones / interzone):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112357/f571c524/example-for-configuring-aspf-and-port-mapping>
- NetEngine AR V300R019 — VPN configuration guide (IPsec, L2TP, DSVPN):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112360>
- NetEngine AR V300R019 — Reliability configuration guide (NQA, VRRP,
  interface backup):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112356>
- NetEngine AR V300R019 — Network Management and Monitoring: configuring
  NetStream sampling:
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112354/bd07da44/https&>
- NetEngine AR V300R019 — Interface Management: LTE links as primary WAN links:
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112349/1685693/lte-links-as-primary-wan-links>
- NetEngine AR V300R019 Web-based Configuration Guide — DSL interface
  (ADSL/VDSL/G.SHDSL cards):
  <https://support.huawei.com/enterprise/it/doc/EDOC1100112364/72651b2b/dsl-interface>
- NetEngine AR V300R019 — Voice configuration guide (PBX, voice ports):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112359>
- NetEngine AR V300R019 — packet capture (web guide) and configuring the
  device to capture packets (CLI guide):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112364/8d49ae6e/packet-capture>,
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112354/bd0e10ad/configuring-the-device-to-capture-packets>
- Classic AR (AR100–AR3600) V300R003 NETCONF YANG API Reference (programmatic
  floor on the classic line):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100022096>
- NE40E V800R023 configuration guide (the VRP8 carrier train, out of scope
  pending §11):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100335685/1b7bdeb9/upgrade-maintenance-configuration>
- AR600/AR6100/AR6200/AR6300 life-cycle bulletins (V300R019/R021/R022):
  <https://support.huawei.com/enterprise/en/routers/ar611-pid-253265923/bulletins?type=life-cycle-notices>
- NetEngine AR V300R019 — Security: configuration examples for URL filtering,
  and the web-guide Deep Security wizard (IPS + URL filtering; security-bundle
  tier):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112357/629f2418/configuration-examples-for-url-filtering>,
  <https://support.huawei.com/enterprise/kz/doc/EDOC1100112364/4cf1c502/deep-security-configuration-wizard>
- NetEngine AR V300R019 — IP Unicast Routing: routing policy and static-route
  configuration (policy routing and static routes tracked by NQA; SD-WAN
  policy by composition):
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112352/894629ea/configuring-a-routing-policy>,
  <https://support.huawei.com/enterprise/en/doc/EDOC1100112352/bfd73d2e/static-route-configuration>

**Ekinops (OneAccess ONE-series / OneOS6 6.13 baseline)**

- *OneOS6 Data Book*, Edition 17.1, 3 October 2024 (OneOS6 release 6.13;
  "Classification: Public"), Ekinops — the command-level reference every
  OneOS6 cell cites by section and page since stage 4 (§2, and the
  charter-operation sources below).
- "All-in-One Box" solution page (the "one box" positioning):
  <https://www.ekinops.com/solutions/voice-data-access/all-in-one-box>
- OneOS6 announcement, 2017-12-18 (NETCONF and REST APIs, all functions in
  YANG; the REST API is not in the *OneOS6 Data Book*, which documents the
  NETCONF server only):
  <https://www.ekinops.com/news/corporate/oneaccess-puts-choice-in-the-hands-of-operators-with-its-new-oneos6-operating-system>
- OneOS6 product page:
  <https://www.ekinops.com/products-services/products/compose/oneos6>
- Small & branch office data routers (ONE421/531/621/641; CLI, TR-069, SNMP,
  NETCONF/YANG):
  <https://www.ekinops.com/products-services/products/oneaccess/voice-data-routers/small-branch-office>
- Mid to large enterprise data routers (ONE2560/2561/3540):
  <https://www.ekinops.com/products-services/products/oneaccess/voice-data-routers/mid-to-large-enterprise>
- ONE621 datasheet (2026 — routing, NAT/NAPT, ACL, ZBF, CBQ/LLQ QoS, IPsec/
  IKEv2/DVTI, VRRP, NetFlow, QoS measurement probe, NETCONF 1.0/1.1, LTE Cat 6
  / 5G, 4/8-port switch, Wi-Fi 6, eSBC option):
  <https://www.ekinops.com/images/resources/datasheets/03ds-one621-ekinops.pdf>
- ONE2540 datasheet (2022 — stateful firewall rules, NAT rules, NETCONF
  server (licensed), flow capture and decoding, EEM, ONeSBC):
  <https://www.ekinops.com/images/resources/datasheets/03ds-one2540-ekinops.pdf>
- ONE421 / ONE521 / ONE531 datasheets (VDSL2 vectoring/bonding, ADSL2+,
  G.SHDSL.bis EFM bonding, LTE):
  <https://www.ekinops.com/images/resources/datasheets/03ds-one421-ekinops.pdf>,
  <https://www.ekinops.com/images/resources/datasheets/03ds-one521-ekinops.pdf>,
  <https://www.ekinops.com/images/resources/datasheets/03ds-one531-ekinops.pdf>
- ONE526 / ONE1526 datasheets (FXS/FXO/BRI, PRI E1/T1, embedded SBC):
  <https://www.ekinops.com/images/resources/datasheets/03ds-one526-ekinops.pdf>,
  <https://www.ekinops.com/images/resources/datasheets/03ds-one1526-ekinops.pdf>
- ONE-5G datasheet:
  <https://www.ekinops.com/images/resources/datasheets/03ds-one5g-ekinops.pdf>
- SD-WAN Xpress datasheet (the OneOS6 platform list; "one box solution"):
  <https://www.ekinops.com/images/resources/datasheets/04ds-sd-wan_xpress-ekinops.pdf>
- OneOS6-LIM datasheet (same OS on uCPE; NETCONF/YANG, embedded probes):
  <https://www.ekinops.com/images/resources/datasheets/04ds-oneos6_lim-ekinops.pdf>

**Juniper Junos**

- Use packet capture to analyze network traffic (SRX `forwarding-options
  packet-capture`):
  <https://www.juniper.net/documentation/en_US/junos/topics/example/security-packet-capture-device-enabling.html>
- Data path debugging and trace options:
  <https://www.juniper.net/documentation/us/en/software/junos/network-mgmt/topics/topic-map/data-path-debugging-and-trace-options.html>
- Consulted in the 2026-08-20 review (`juniper.net/documentation`): NETCONF /
  Junos XML API overview; ADVPN; SRX port-switching modes; SRX LTE and VDSL2
  Mini-PIMs; RPM.

**Nokia SR OS**

- 7750 SR OAM and Diagnostics Guide 22.5 — PCAP packet capture (mirror-dest
  pcap, `debug pcap … capture start`):
  <https://infocenter.nokia.com/public/7750SR225R1A/topic/com.nokia.OAM_Guide/pcap_packet_cap-ai9exgsu3c.html>
- 7705 SAR OAM guide 23.4 — packet capture:
  <https://infocenter.nokia.com/public/7705SAR234R1A/topic/com.nokia.oam-guide/packet_capture-ai9o99jjr7.html>
- Consulted in the 2026-08-20 review (`documentation.nokia.com`,
  `infocenter.nokia.com`): model-driven management interfaces; 7750 local DHCP
  server; Multiservice ISA/ESA (NAT/firewall); 7705 SAR-Hm (cellular), SAR-M
  xDSL module; OAM/TWAMP.

**HPE Comware (H3C MSR)**

- H3C MSR610–3600 Comware V7 R6749, Network Management and Monitoring
  Configuration Guide — packet capture configuration (`packet-capture local
  interface … write { filepath | url url }`; "save the captured packets to a
  .pcap file"; "to a remote file on an FTP server or to a local file"). The
  R0615 chapter cited before no longer resolves:
  <https://www.h3c.com/en/d_202604/2810660_294551_0.htm>
- Consulted in the 2026-08-20 review (`hpe.com/psnow`, vendor manuals):
  Comware 7 Fundamentals / NETCONF; FlexNetwork MSR ADVPN (VAM); MSR LTE /
  ADSL2+ / G.SHDSL modules; FXS/FXO/E1 voice SICs; NQA; NetStream.

**Fortinet FortiOS**

- FortiOS 7.2 administration guide — using the packet capture tool ("The
  capture can be saved as a PCAP file"; Network > Diagnostics, Save as pcap):
  <https://docs.fortinet.com/document/fortigate/7.2.0/administration-guide/462154/using-the-packet-capture-tool>
- The fortinet.fortios Ansible collection (Fortinet's published collection),
  the only public record of the REST capture calls — `fortios_monitor`:
  `start.system.sniffer`, `stop.system.sniffer` and `clear.system.sniffer`,
  each taking one parameter, `mkey`, "ID of packet capture entry", an
  integer; `fortios_monitor_fact`: `system_sniffer_download` ("Download a
  stored packet capture."); `fortios_firewall_sniffer`: the capture entry's
  table, its `id` ("'0' is a special placeholder that allows the backend to
  assign the latest available number") and its filter fields:
  <https://ansible-galaxy-fortios-docs.readthedocs.io/en/main/fortios_monitor.html>,
  <https://docs.ansible.com/ansible/latest/collections/fortinet/fortios/fortios_monitor_module.html>
- FortiOS CLI Reference — `config firewall sniffer` (7.4.1: `id` 0–9999,
  `interface`, `host`, `port`, `protocol` "as defined by IANA", `ipv6`,
  `non-ip`, `status` default enable, no `max-packet-count`; the 7.2.0
  reference prints none of the filter fields; the 7.0.11 reference prints
  them and `max-packet-count`, default 4000):
  <https://docs.fortinet.com/document/fortigate/7.4.1/cli-reference/307620/config-firewall-sniffer>
- FortiOS 7.0 Administration Guide — "Performing a sniffer trace or packet
  capture", "Packet capture filters" (a filter per capture: interface,
  hosts, ports, VLANs, protocol, IPv6 and non-IP packets; start, stop and
  download per filter; "You cannot download the output file while the
  filter is running"):
  <https://docs.fortinet.com/document/fortigate/7.0.13/administration-guide/680228>
- FortiOS 7.4 New Features — "Store packet capture criteria" (from 7.4.4 the
  GUI keeps its captures in `config firewall on-demand-sniffer`):
  <https://docs.fortinet.com/document/fortigate/7.4.0/new-features/29834/store-packet-capture-criteria-7-4-4>
- Fortinet Community technical tip — "Using the FortiGate API to retrieve the
  RADIUS or TACACS+ secret key" (a REST read returns the secret encrypted,
  and with `?plain-text-password=1` on `/api/v2/cmdb/user/radius/<name>` or
  `…/user/tacacs+/<name>` decrypted; the secondary server's secret is not
  visible that way):
  <https://community.fortinet.com/fortigate-3/technical-tip-using-the-fortigate-api-to-retrieve-the-radius-or-tacacs-secret-key-227412>
- FortiOS 7.6 administration guide — performing a sniffer trace or packet
  capture (`diagnose sniffer packet`, text output — the CLI path):
  <https://docs.fortinet.com/document/fortigate/7.6.4/administration-guide/680228/performing-a-sniffer-trace-or-packet-capture>
- Consulted in the 2026-08-20 review (`docs.fortinet.com`): FortiOS REST
  Config/Monitor API; ADVPN and shortcut paths; VRRP; hardware switch;
  traffic-shaping policy; link-monitor; 60E-DSL datasheet.

**MikroTik RouterOS**

- RouterOS documentation — Packet Sniffer (`/tool/sniffer` start/stop/save to
  pcap):
  <https://help.mikrotik.com/docs/spaces/ROS/pages/8323088/Packet+Sniffer>
- Consulted in the 2026-08-20 review (`help.mikrotik.com`, `mikrotik.com`):
  RouterOS REST API; OSPF; BGP; mangle/queues; netwatch; Traffic-Flow; LTE/5G
  product group.

**In-repo precedents relied on**

- `SPLITS.md` 2026-05-02 (netem off the twin), 2026-06-12 (`WanLinkAdmin` off
  the appliance; `Router` read-only), 2026-06-15 (`pcap` composed on
  `TrafficControllerDevice`), 2026-08-10 (two members, one `PathMetrics`
  model), 2026-09-04 (`NetworkAttachment.test_interface`, boundary-fact rule).
- `GAPS.md` 2026-06-14 (`Bgp` on the L3 switch), 2026-09-04 (`HeldPrefixes`
  landed on first consumer; budgeted BGP awaits deferred).
- `docs/architecture/capture-analysis-operations-design.md` (`PcapCapture` as
  lifecycle-plus-raw-read; `capture_shared_window`).
- `docs/architecture/sdwan-appliance-protocol-design.md` (five-family review,
  version-pinned re-verification precedent; the VeloCloud SLA-fidelity
  finding), `docs/architecture/typed-path-steering-protocol-design.md`
  (`UplinkSelectionRule` / `SLAPolicy` semantics), `SPLITS.md` 2026-06-14
  (`SwitchAcl` vs the `l3_firewall` triad).

### Sources for the charter-operation rows and the re-checked cells

Cells marked *(existence)* rest on the cited document's existence and title
rather than a quoted passage.

**Cisco IOS-XE ≥ 17.9** (cisco.com) — reload: Configuration Fundamentals
Command Reference (cf_r1); management-access filtering: "Service-Level ACLs
for NETCONF-YANG and RESTCONF", Programmability Configuration Guide, IOS XE
17.9.x ("connection requests are filtered based on the source IP address";
https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/prog/configuration/179/b_179_programmability_cg/m_179_prog_service-level_acls.html),
and the IOS XE Software Hardening Guide (`access-class` on the VTY lines, SNMP
community ACLs; https://www.cisco.com/c/en/us/support/docs/ip/access-lists/13608-21.html)
— the Management Plane Protection chapter cited in round 1 restricts
management traffic to designated interfaces, not sources, and no longer
supports the cell;
AAA and fallback: "Configuring Authentication", AAA Configuration Guide;
per-VRF routing table and DHCP release/renew: IP Addressing Services Command
Reference [4000 Series ISRs]; BGP peer reset: "BGP 4 Soft Configuration", IP
Routing Configuration Guide 17.x; speed, duplex, MTU: Interface and Hardware
Component Command Reference [4000 Series ISRs]; image lifecycle: "Installing
the Software using install Commands", ISR 4000 and ASR 1000 Software
Configuration Guides, IOS XE 17; configuration replace: "Configuration Replace
and Rollback", System Management Configuration Guide 17.x; posture: Cisco IOS
XE Software Hardening Guide; control-plane protection: "Control Plane
Policing", QoS Configuration Guide 17.x; SNMP: "Configuring SNMP Support",
SNMP Configuration Guide IOS XE 17; command authorisation and accounting:
"Configuring Authorization" and "Configuring Accounting", AAA Configuration
Guides; tunnel state: `show crypto session`, Security Command Reference, and
the DMVPN Configuration Guide; link aggregation: "Configuring IEEE 802.3ad
Link Bundling", Carrier Ethernet Configuration Guide [ASR 1000]
*(existence)*; cellular state: "LTE Support on Cisco 4000 Series ISR", ISR
4000 Software Configuration Guide, IOS XE 17; backup-WAN failover: "Basic IP
Routing", IP Routing Configuration Guide 17.x; platform scoping of voice and
xDSL: "Configuring Voice Functionality", ISR 4000 Software Configuration
Guide, IOS XE 17, and the Broadband Access Aggregation and DSL Configuration
Guide; security bundles: "Snort IPS", Security Configuration Guide: Unified
Threat Defense, IOS XE 17 ("available only in Security Packages which
require a security license"), with UTD present on the 17.9 train per the ISR
1000 17.9.x release notes; dynamic-overlay VPN: the ISR 1000 17.9.x release
notes (DMVPN caveats on the 17.9 train) *(existence)* — no 17.9-specific
DMVPN configuration-guide page resolved.

**Huawei VRP 5.170** (support.huawei.com, NetEngine AR600/AR6100/AR6200/AR6300
V300R019 Command Reference EDOC1100112391 and topic configuration guides) —
reload: "Device Status Checking Commands"; management-access filtering:
"Configuring and Applying a User ACL"; AAA: "AAA Configuration Commands";
per-instance routing table: "IP Routing Basic Configuration Commands"; peer
reset: "BGP Configuration Commands"; access session: "Resetting PPPoE
Sessions" and "DHCP Configuration Commands"; physical parameters: "Configuring
the Auto-Negotiation Function"; MTU: "Configuring the MTU on an Interface";
image lifecycle: "Configuring System Startup Commands" and "Upgrade Commands";
configuration export: "Saving the Configuration File" and "Backing Up the
Configuration File"; posture: AR Router Security Hardening and Maintenance
Guide, "Device Login Security"; control-plane protection: "Default Settings
for Local Attack Defense"; SNMP: "Setting SNMP Parameters on a Managed
Device", V300R019 MIB Reference; command authorisation: "AAA Configuration
Commands"; tunnel state: "IPSec VPN", Web Configuration Guide; link
aggregation: "Creating an Eth-Trunk"; cellular state: "Cellular Interface
Configuration Commands"; backup-WAN failover: "Configuring Interface Backup in
Active/Standby Mode"; zone firewall ◐ (stage 4): Configuration Guide —
Security, security zones ("an interface or a group of interfaces"), and the
Command Reference firewall chapter (interzone packet-filter defaults).
Huawei's pages render empty to automated fetches; these citations were taken
from the indexed page titles and excerpts, and the stage-4 reference driver
from the published guides.

**Ekinops OneOS6 ≥ 6.13** (*OneOS6 Data Book*, Edition 17.1, by section and
page; official Ekinops material only) — interface admin: §3.3.1.1 p. 606; <!-- neutrality: allow -->
OSPFv2 and OSPFv3: §8.12 p. 1471 and §8.13 p. 1500–1509; zone firewall (ACS
licence; zones hold interfaces): §11.1 p. 1964, §11.1.3.1.1 p. 1971, §2.14.4 <!-- neutrality: allow -->
p. 425; dynamic overlay (NHRP shortcut over multipoint GRE, encrypted only
with the SD-WAN IPsec group mode, IPv4): §9.6.1 p. 1756, §9.1.1.1 p. 1552, <!-- neutrality: allow -->
§9.6.3–9.6.5 p. 1758–1762, and the hub-side dynamic virtual tunnel interface
§9.4.1 p. 1746; path steering (RTR probe, object tracking, policy routing
conditioned on a track; TWAMP initiator ACS-licensed): §10.2.3 p. 1880,
§2.11.5 p. 342, §8.7.2.3.3.1 p. 1361, §2.14.4 p. 425; NTP (an SNTP client), <!-- neutrality: allow -->
syslog and SNMP v1/v2c/v3: §2.1.8.4.2 p. 110, §2.8.1.1.1 p. 287, §2.6 <!-- neutrality: allow -->
p. 254–282; configured probing: §10.2.3 p. 1880–1901; flow telemetry
(NetFlow v9): §12.4 p. 2152; on-box capture (exported "in the standard .pcap
format"; available after stop, overwritten on the next start; pulled over
SCP): §13.3.3–13.3.7 p. 2228–2237, §13.3.6.4 p. 2235, §2.5.8 p. 246; LLDP: <!-- neutrality: allow -->
§4.1 p. 898–901; integrated switching: §3.3.2.2.4 p. 642; cellular WAN and <!-- neutrality: allow -->
cellular radio and subscription state (equipment, SIM and network reads):
§3.2.5 p. 544, §3.2.5.9 p. 583–601; xDSL WAN: §3.2.1 p. 474, §3.2.2 p. 490, §3.2.3 p. 501; <!-- neutrality: allow -->
voice: the hardware inventory lists the FXS and FXO ports (§2.1.5.1 p. 71) <!-- neutrality: allow -->
and the Data Book refers voice configuration to a separate OneOS6 Voice Book
(for example §2.11 p. 341), so the cell keeps the ONE526 / ONE1526 datasheets
(¹); reload and uptime: §2.1.4.1 p. 60, §2.1.5.3.1 p. 75; <!-- neutrality: allow -->
management-access filtering (a list of permitted source addresses per
service — Telnet, SSH, SCP, SNMP, NETCONF; no binding for the web GUI):
§2.5.1.3 p. 204, §2.5.3.2.9 p. 215, §2.5.8 p. 246, §2.6.5 p. 274, §2.9.5.2 <!-- neutrality: allow -->
p. 320, §2.12 p. 381; operator authentication (local-first and no-local orders for
RADIUS only): §2.4.4.1.1 p. 187–188; per-VRF routing table: §8.1 <!-- neutrality: allow -->
p. 1325–1326; routing-peer reset (soft resets only; the hard reset is the
neighbour's admin toggle): §8.11.3.1 p. 1453–1454, §8.11.2.2.7 p. 1414; wired <!-- neutrality: allow -->
access-session reset (PPPoE reconnect; no DHCP release or renew): §3.3.4.2 <!-- neutrality: allow -->
p. 859, §6.8.2.1.1 p. 1135; physical interface parameters: §3.3.2.2.2 <!-- neutrality: allow -->
p. 625–630, §3.3.1.2.1 p. 608; MTU: §6.3.4 p. 1065; image lifecycle (two <!-- neutrality: allow -->
banks): §2.1.3 p. 50–59, Annex H.6.2 p. 2530; configuration export and
import: §2.2.3 p. 139, §2.1.2.3.1 p. 48, §2.2.5 p. 141; management-plane <!-- neutrality: allow -->
posture (per-service enable and binding, PBKDF2-hashed passwords, password
policies, secure boot): §2.5.1.1 p. 202, §2.4.1.1.1 p. 164, §2.4.2 p. 178, §2.1.3.9 <!-- neutrality: allow -->
p. 59; control-plane protection (DDoS protection: CPU and protocol
policers): §11.2 p. 2012–2029; SNMP agent access: §2.6 p. 254–282, §2.6.4
p. 261; command authorisation and accounting (TACACS+ only; RADIUS takes
system accounting only): §2.4.4.2 p. 191, §2.4.4.3 p. 194; AAA registry (one <!-- neutrality: allow -->
port per RADIUS server; no on-demand test): §2.3.1.1 p. 148, §2.3.4 <!-- neutrality: allow -->
p. 159–161; tunnel state: §9.6.7 p. 1764, §9.3.11 p. 1699–1713; link
aggregation: §3.3.3.3.1 p. 805–812; NAT: §6.7.2.2 p. 1110, §6.7.2.7 p. 1115; <!-- neutrality: allow -->
DHCP server: §6.8.2.2 p. 1149–1151; security bundles (DPI and application <!-- neutrality: allow -->
recognition, no IPS): §12.3 p. 2140; backup-WAN failover: §3.3.5.4 p. 888 and "Ethernet Backup over 4G or 5G" <!-- neutrality: allow -->
(https://www.ekinops.com/solutions/voice-data-access/ethernet-backup-over-4g-or-5g).
Before stage 4 these cells cited the ONE621 datasheet, the Ekinops security
brochure (https://www.ekinops.com/images/resources/brochures/03sb_security-ekinops.pdf)
and the product datasheets listed above; the Data Book supersedes them.

**Juniper Junos OS ≥ 22.4** (juniper.net TechLibrary) — `request system
reboot`; "Example: Control Management Access on Juniper Networking Devices";
"Authentication Order for RADIUS, TACACS+, and Local Password"; `show route
table` and `show route instance`; `clear bgp neighbor`; `clear pppoe sessions`
and `clear dhcp client binding`; `auto-negotiation` and `mtu (interfaces)`;
`request system software add` and `rollback`; "Loading Configuration Files";
"Master Password for Configuration Encryption"; "Configuring Control Plane
DDoS Protection"; "SNMP Communities" and "Configure SNMPv3"; "TACACS+
Authentication"; "IKE for IPsec VPN" and "Service Sets for Static Endpoint
IPsec Tunnels"; `show lacp interfaces`; "Configuring the LTE Mini-PIM on SRX
Series Devices"; "Static Route Preferences and Qualified Next Hops" and
"Real-Time Performance Monitoring Overview"; re-checked cells: UTM feature
notes (22.2R1) and "Enhanced Web Filtering"; "Auto Discovery VPNs"; "Use
Packet Capture to Analyze Network Traffic"; management-access filtering:
"Example: Configure a Stateless Firewall Filter to Accept Traffic from
Trusted Sources" (a filter on the loopback) and SNMP `clients`; path
steering: `show services ip-monitoring status` and "Real-Time Performance
Monitoring"; security bundles: "Content Security overview" (formerly UTM;
licensed) and "IDP overview".

**Nokia SR OS ≥ 22 / 7705 SAR Gen 2 ≥ 25.3** (documentation.nokia.com) —
"Model-driven management interfaces" (24.7); 7705 SAR Gen 2 System Management
and Interface Configuration Guides (25.3); System Management Guide, security
(RADIUS / TACACS+, authorisation profiles, accounting); L3 Services Guide,
VPRN show commands; BGP command reference; Triple Play Guide, PPPoE (subscriber
side); "Boot Options" (22.10); "System Management" (23.10.1, rollback);
Advanced Configuration Guide, "Distributed CPU Protection"; SNMP (23.3.1);
Multiservice ISA and ESA Guide, "IP tunnels" (25.7, IPsec scope); 7705 SAR Gen 2
documentation suite (25.3; its one hardware guide is for a single fixed chassis); BFD and VRRP
configuration; DHCPv4 server; TWAMP Light and STAMP (OAM Guide 22.7); Cflowd /
IPFIX; "Mirror services" (22.10.3); DHCP client ✗ and wired access-session
reset ✗ (stage 4): "Zero Touch Provisioning", Basic System Configuration
Guide 22.10, §7.2.2 (DHCP discovery on the management port at boot; no in-band
DHCP-client or PPPoE WAN interface); NAT ✗ (stage 4): Multiservice ISA and
ESA Guide, chapter 7 (large-scale NAT; static 1:1 only as a deterministic
prefix map; port forwards as an exec action outside the configuration); zone
firewall ✗ (stage 4): Multiservice ISA and ESA Guide §3.1.7, "Stateful
firewall service" (per subscriber), and the MD-CLI Command Reference (no
security-zone element); IPsec (static tunnels, state read only): Multiservice
ISA and ESA Guide, chapter 4, and the CLI reference for the IPsec tunnel show
command (platforms 7450 ESS, 7750 SR, VSR); ACL: "Filter Policies", Router Configuration
Guide 22.10 ("associated with interfaces, services, or subscribers
separately in the ingress and egress directions"); management-access
filtering: "Management Access Filters", System Management Guide 23.10.1 ("an
ordered list of entries");
security bundles: "Application Assurance", Multiservice ISA and ESA Guide
22.10 (application identification, URL filtering, AA stateful firewall; no
IPS/UTM content inspection); path steering: IP Router Configuration Guide
22.10 (BFD- and CPE-check-tracked static next hops). **7705 SAR Gen 2 could
not be verified at stage 4:** no SAR Gen 2 document was reachable, so the SR
OS reference driver and every SR OS cell reflect the 7750 SR and VSR set, and
any SAR Gen 2 restriction beyond §2 is unverified.

**HPE Comware 7 (MSR)** — HPE's TechHub library no longer resolves; the cells
cite H3C's MSR Comware 7 manuals (h3c.com; the same Comware 7 CLI) and HPE
MSR Comware 7 manuals as published: Fundamentals Command Reference (reboot,
boot-loader, `save`, `configuration replace`); Comware 7 Configuration Guides
R0615 (management-access ACLs, AAA with local fallback); MSR5600 IP Routing and
BGP configuration guides (per-instance routing table, `reset bgp`); Layer 2 —
WAN Access Configuration Guide (`reset pppoe-client`); Interface Command
Reference R0305 (speed, duplex, negotiation) *(existence)*; Layer 3 — IP
Services Configuration Guide (MTU, NAT, DHCP, ADVPN); MSR5600 Command Reference
V7-R6749 (login management, attack defence, SNMP, RBAC, AAA); IPsec and IKE
command reference (MSR810/2600/3600); Layer 2 — LAN Switching Command
Reference (route aggregation); mobile communication modem management commands
(MSR5600); High Availability Command Reference (`backup interface`, `backup
track`); MSR954 Network Management and Monitoring Command Reference (NQA,
NetStream, NTP, SNMP, `packet-capture … write`); Security Configuration Guide
(ASPF, IPsec); IPS and URL filtering: MSR610–3600 V7 R6749 Security
Configuration Guide, IPS and URL filtering chapters ("The IPS module requires
a license"; model-scoped — not the MSR810-SI); management-access filtering:
MSR V7 "Login management configuration" (`telnet server acl`, `ssh server
acl`, `ip http acl`, `ip https acl`, SNMP ACLs; https://www.h3c.com/en/d_201904/1166158_294551_0.htm);
path steering: R6749 policy-based routing with track (NQA + track + PBR);
VRRP and LLDP *(existence)*; platform scoping of integrated switching: MSR4000
QuickSpecs and the FlexNetwork Router Series datasheet; zone firewall ◐
(stage 4): Security Command Reference, security zones (a zone holds
interfaces and interface-VLAN pairs), and Security Configuration Guide,
"Security zone-based packet processing rules" (traffic between zones is
discarded unless a zone pair permits it); capture ingress only: Network
Management and Monitoring Configuration Guide, packet capture ("captures
incoming packets").

**Fortinet FortiOS ≥ 7.2** (docs.fortinet.com) — `execute reboot`;
"Hardening" (7.2.0 best practices); "Remote authentication for
administrators" (7.2.4); inter-VDOM routing example; `execute router clear
bgp`; `execute interface` (DHCP renew, PPPoE reconnect); "Interface MTU packet
size"; "Upgrading individual device firmware" (7.2.0) and `execute
set-next-reboot`; "Configuration backups"; `config firewall local-in-policy`
(7.2.4); "SNMP v3 users" (7.2.4); "Remote administrators with TACACS+ VSA
attributes" (7.2.4); "IPsec monitor" (7.2.4); "Aggregation and redundancy"
(7.2.0); "Checking the modem status" (7.2.0); "Link monitoring and failover"
(7.2.4) and "SD-WAN performance SLA"; path steering: "SD-WAN rules" (7.2.0);
security bundles: "Security profiles" and "Intrusion prevention" (7.2.0);
management-access filtering: "Local-in policy" (7.2.0; trusted hosts are the
per-administrator form); re-checked cells: "Using the packet
capture tool" (7.2.0), "Security profiles", "ADVPN and shortcut paths"
(7.2.0), `config system netflow`, "LLDP reception", "Hardware switch" (7.2.0),
"VRRP"; stage-4 corrections: zone firewall ◐ — Administration Guide "Zone"
("a group of one or more physical or virtual FortiGate interfaces") and
"Local-in policy", CLI Reference `config system zone`; DHCP client ◐ — the
FortiOS 6.0 CLI Reference `execute interface` (DHCP and DHCPv6 renew, PPPoE
reconnect, no release); command authorisation and accounting ◐ — CLI
Reference 7.2.0 "config log tacacs+accounting setting" and "config log
tacacs+accounting filter" (up to three servers, each with its own key; login,
configuration-change and CLI-command audits). The `execute` commands are
documented only up to the FortiOS 6.0 CLI Reference; the 7.x references list
configuration commands only.

**MikroTik RouterOS v7** (manual.mikrotik.com, help.mikrotik.com) — system
reboot and resource; "Services"; AAA user and RADIUS; "VRF"; BGP session;
DHCP and pppoe-client; interface ethernet (speed, auto-negotiation, MTU);
system package (update, downgrade); configuration management and backup;
"Securing your router" and the list of menus with sensitive parameters;
firewall filter (input chain); SNMP; IPsec (active peers, installed SAs);
bonding; LTE/5G; IP route (check-gateway) and Netwatch; re-checked cells:
packet sniffer (PCAPNG), traffic flow, neighbour discovery, switch-chip
features, OSPF, queues; path steering: "Netwatch" and "Policy Routing";
management-access filtering: firewall filter (input chain) and "Services"
(`address=`, the per-service prefix list); stage-4 corrections: operator
authentication ◐ and command authorisation and accounting ◐ — "User",
"Summary" and "Remote AAA" ("authenticated using either a local database or
a designated RADIUS server"; the local database first; the login group
returned by RADIUS; login and logout accounting), and "RADIUS"; zone firewall
◐ — "Interface Lists", "Common Firewall Matchers and Actions" and "Filter";
capture — "Packet Sniffer" ("Starting with RouterOS 7.20, the sniffer tool
saves captured packets in PCAPNG format"). The ✗ cells for EIGRP, xDSL, voice
and security bundles rest on the absence of any manual section *(absence)*.

## 11. Open questions

Answers refine the design before the design review; none blocks the
restructure.

1. **Controller-owned instances — resolved (maintainer, 2026-09-27).** The
   first drivers assume no controller-owned instances. Adding them later is
   additive and changes no contract: a `controller` route in the consumer's
   driver beside `cli`, `ConfigOwnership.manages_network` set accordingly,
   per-method unsupported where a controller does not publish an operation,
   and the existing waiting operations for push latency (§8).
2. **OneOS6 minor version — resolved (stage 4, 2026-09-29).** 6.13, the
   release the *OneOS6 Data Book* Edition 17.1 covers (§1).
3. **OneOS6 capture semantics — resolved (stage 4, 2026-09-29).** The
   capture is exported "in the standard .pcap format" (*OneOS6 Data Book*
   Ed. 17.1 §13.3.6.4); the file is available after stop and overwritten on <!-- neutrality: allow -->
   the next start. The OneOS6 reference driver implements the three methods
   and pulls the file over SCP; the cell is ✓ (§2, §6).
4. **OneOS6 steering without the SD-WAN licence — answered in part (stage 4,
   2026-09-29).** RTR probes, object tracking and policy routing conditioned
   on a track are base-OS features (*OneOS6 Data Book* Ed. 17.1 §10.2.3,
   §2.11.5, §8.7.2.3.3.1); the TWAMP initiator needs the ACS licence (§2.14.4), <!-- neutrality: allow -->
   and the native SD-WAN form needs an SD-WAN licence. The `sdwan_policy` cell
   is ✓ by composition. No reference driver exercises it, because the member
   is on the WAN-edge tier; the first tier consumer's driver confirms it.
5. **De-branded names — resolved (maintainer, 2026-09-27).** `ApplianceNat`
   → `NatRules`, `ApplianceUplinks` → `WanUplinks`, `SwitchAcl` →
   `AccessLists`, each with a deprecated alias for the deprecation period
   (at least one MINOR and six months; §12).
6. **Competitor cells against the pinned version lines — resolved
   (2026-09-27).** Every column was re-checked at its pinned line (§2, §10).
7. **Placement of the charter operations — revised in round 2
   (2026-09-28).** Each operation is placed on the placement ladder in §6,
   with the reason no lower rung fits; round 1's conditions moved the AAA
   registry to `RadiusClient`, source restriction to the ACL, uptime to a
   split base, the running version to `DeviceInfo`, and withdrew
   `ManagementAccess` (§6, §12 M21–M42).
8. **A read for the image writes — resolved (maintainer, 2026-09-28).**
   Design question 8 (`docs/archetypes/README.md`) found `stage_image`,
   `activate_image` and `rollback_image` without a read that shows their
   effect. `DeviceLifecycle` gains `list_images() -> list[SoftwareImage]`
   (image id, version, running, next boot) in the M26 extension; every
   reviewed family publishes the boot-image listing, and the extension is
   already breaking for `DeviceLifecycle` implementers, so it adds one member
   to the same migration. Stage 4 qualified "next boot": OneOS6 and Junos OS
   publish no read of a pending switch, so there it rests on the driver's own
   record (§6, `DeviceLifecycle`).
9. **A lean base for the carrier / aggregation class — deferred
   (maintainer, 2026-09-29).** The class publishes the core minus the
   branch services, which today are per-method unsupported on it (§4 *A
   lean base, deferred*; M52). Before a lean base is extracted, research
   per family where each class's feature line falls — which of on-box NAT,
   zone firewall, DHCP server and client, IPsec and dynamic overlay the
   carrier-metro platforms of the branch families (IOS-XE, VRP, Comware,
   Junos) omit — so the base is drawn from evidence across the eight, not
   from one family's ✗ cells. The extraction is additive: no member of
   `ManagedRouterDevice` moves or changes.
10. **Method grain (design question 11, added to the public sets 2026-10-15)
    — resolved (maintainer, 2026-10-18).** The four checks of question 11
    were applied to every write and lever on the eight reference families,
    over four iterations of prototypes; the loop stopped at its cap
    with no grain candidate failing (Review record, 2026-10-18). The
    maintainer ruled on every member and on twelve questions (§6 "Method
    grain"; §12 M53–M72):
    - `FirewallZones.add_zone` split from `create_zone`, core, with
      `create_zone` deprecated at rung 5; its keyword names are `Zone`'s
      fields, typed `DefaultAction`, without masquerade and MSS clamping;
    - `AaaClient.register_server` recorded below the core threshold and kept
      local, with its trigger;
    - `DeviceLifecycle.rollback_image` kept whole as a driver member: no
      family-neutral choice rule reproduces it on all eight families;
    - `import_configuration` returns at the acknowledgement of its
      activation step, as `reset` does; the boot wait is the caller's;
    - `[LOCAL_ACCOUNTS]` is the one encoding of local-only on both order
      members, and an empty order is invalid;
    - the M3 view rule amended per interface nature (M67);
    - the DHCP pool made explicit input through rung 5 (M62) (as recorded
      2026-12-01: two defaulted fields, M62, with the derived form deprecated
      at rung 5, M69);
    - the IOS-XE shaping tail's extra steps accepted (time is not a window),
      and the OneOS6 concatenation reading acknowledged;
    - the VRP exclusions breakout corrected to the documented transit form;
    - per-family refusals on eight members; the record-shaped writes
      confirmed whole, each stating its failure outcome; the remaining
      windows as `lossy:` lines (§8).
11. **Shared-capability value space — open (maintainer, 2026-10-18; a
    public proposal after the archetype is published).** `FirewallZones`
    is shared with the CPE archetype, whose model carries values most router
    families refuse per value (`reject`, zone networks, masquerade, MSS
    clamping). The router suites keep to the portable set (§6 "Method grain",
    `FirewallZones`). The question for the public proposal: does a shared
    capability publish the union of its archetypes' values with per-value
    refusals, or the intersection, with the wider values on a tier the owning
    archetype composes? If the intersection is chosen, its rung-5 wave (four
    `Zone` fields, two members, three `set_zone_defaults` parameters, and a
    `ZoneAction` enum beside `DefaultAction`) rides with the publication wave
    of this archetype, and so does the end of the DHCP pool derivation (M62,
    M69): after the period, `network` is required in server mode (`gateways`
    is not: an empty list is a pool that hands out no gateway;
    amended 2026-12-26).
12. **Exclusions on some LAN interfaces only — open against the
    Orchestration check (maintainer, 2026-10-18).** On five families the
    drivers derive the exclusions' LAN side from the interfaces inside the
    advertised subnets (§6 "Method grain", `SiteToSiteVpn`). Trigger: a
    consumer that wants exclusions on some LAN interfaces only; the LAN side
    then becomes explicit input through rung 5, with a `testoperations`
    operation for the derivation (M63).
13. **IOS-XE shaping tail — an open improvement, not a question
    (maintainer, 2026-10-18).** The tail generation's extra steps are
    accepted. Placing a changed class ahead of the held one (`class …
    insert-before`) would narrow the tail; the QoS command reference
    documents that keyword for flexible packet matching policies only, so
    the improvement waits on a section that documents it for the policies
    the driver writes.

## 12. Landing manifest

Every symbol change the body proposes. `core` rows land on this design's
`archetype:` PR at stage 4 with changelog entries citing this document and
the row id; `tier-staged` rows become `GAPS.md` pointers at merge. Outcomes
record the design review: round 1 (2026-09-28) returned conditions C1–C15
and round 2 (the same day) conditions R2 C1–R2 C13, approve with conditions;
every row carries the conditions that bind it. Rows M53–M72 record the
method-grain review (§6 "Method grain (design question 11)"), as the
maintainer ruled on 2026-10-18; no M64 lands (a `get_server` contract
sentence that would have come with a promoted `register_server`). Rows M73–M75
record what the merge of the CPE gateway design added to this design
(2026-12-01); M29–M32 are superseded by that design's rows, which landed the
same symbols first. The Mechanism column is the row's placement-ladder rung:
a docstring sentence on a member the router composes as published, released
or not, is `reuse` (as M73). M65 is recorded so too, but it rides M26's
`extend` of the same protocol: it changes when the published, unreleased
`import_configuration` returns, which is not a no-change reuse, and it breaks
no released caller. A contract sentence on the unreleased `OperatorLogin` is
part of that `new capability` (M36); M57 changes no symbol (`driver-only`);
M62's two fields are `defaulted field`s, and the end of the derived pool is
M69's `deprecate`, breaking at removal. Rows M76–M92 (2026-12-01) give a row to changes this design
made earlier that the changelog cited by section: §6 QoS and §9 Precise types
(M76–M90, under the precise-types rule) and the docstring sentences the
write-outcome change of 2026-10-16 added to released writes (M91, M92); no
decision changes. Row M93 (2026-12-02) gives a row of its own to the
`testoperations` capture-operation parameters the changelog had cited under
M37, whose Symbol is the protocol rename alone; row M94 (2026-12-02) does the
same for the shared capture window's stop guarantees; no decision changes.
Row M95 (2026-12-02) records the per-family refusal of an update given
without the secret where the update rewrites the entry and the family cannot
carry the held secret into it: a protocol change on VRP in both directions,
on IOS-XE from a held TACACS+ entry and on Comware from a held RADIUS entry;
any update on Junos OS and SR OS, and a changed address, port or protocol on
OneOS6, when the held secret is not printed in a form the driver carries; and
a protocol change on FortiOS where the documented plain-text read of the held
secret is refused or gives no plain value. The changelog cites it beside
M33; it is a per-family condition, accepted as M58–M61 were.
Rows M96–M113 (2026-12-13) record the members the reversible-writes proposal
(`docs/proposals/2026-12-11-reversible-writes.md`) adds or changes, one row
per row of its placement table, with exactly that table's placement; the
rows of the members it changes keep their placement (see the paragraph
after the table).

| Id | Kind | Symbol | Mechanism | Placement | Breaking | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| M1 | new archetype | `testprotocols.devices:ManagedRouterDevice` (registered `managed_router`) | archetype | core | no | accepted with conditions (C1; R2 C1, R2 C10), 2026-09-28 |
| M2 | new field | `testprotocols.models:RoutedInterface.enabled` (`bool = True`) | defaulted field | core | no | accepted, 2026-09-28; amended by `docs/proposals/2026-12-11-reversible-writes.md` P3 (on the family with interface services `enabled` is the interface's own state (M98), and `""` on a write removes the held primary address, a stated departure; placement unchanged), accepted with conditions, 2026-12-11 |
| M3 | SPLITS entry | `RoutedInterface.enabled` and the addressing convention (§6 Interface admin); the `L3Switch` rule as amended (M67): `set_interface` writes `enabled` where the interface carries its own administrative leaf, and refuses per value a differing `enabled` where the state is its port's or absent, `SwitchPorts.set_port` being the lever | record | core | no | accepted with conditions (R2 C4), 2026-09-28; the view rule amended per interface nature (M67), 2026-10-18 |
| M4 | rename | `testprotocols:ApplianceNat` → `testprotocols:NatRules`, deprecated alias for the deprecation period | deprecate | core | no | accepted, 2026-09-28; amended by `docs/proposals/2026-12-11-reversible-writes.md` P14 (the marks and the 1:1-uplink pairs land on `NatRules` (M111, M112), and its rule writes no longer set either; placement unchanged), accepted with conditions, 2026-12-11 |
| M5 | rename | `testprotocols:ApplianceUplinks` → `testprotocols:WanUplinks`, deprecated alias for the deprecation period | deprecate | core | no | accepted, 2026-09-28 |
| M6 | rename | `testprotocols:SwitchAcl` → `testprotocols:AccessLists` (not a `PacketFilter` name: that family is per-chain host rule administration over `FirewallRule`, a different shape), deprecated alias for the deprecation period; binding docstring "port, `vlan:<id>`, interface name, or `management` (traffic to the device's own services; `management:<service>` for one service)"; the ACL contract (§6: first match, unmatched traffic denied, explicit close, `[]` removes the filter, fail-open reads allow-any) in the protocol docstring; on landing `SwitchAcl` stays a separate deprecated class, not an alias (its binding stays the released `str`, while `AccessLists` binds an `AclBinding`), and `L2Switch.switch_acl` narrows to `AccessLists` at removal | deprecate | core | no | accepted with conditions (C10; R2 C11), 2026-09-28; ACL contract confirmed (stage-4 finding), 2026-09-29 |
| M7 | SPLITS entry | the four de-brandings (M4–M6, M37) and the rule that only a shared shape is de-branded (`ApplianceVlans` keeps its name) | record | core | no | accepted with conditions (C13; R2 C11), 2026-09-28 |
| M8 | SPLITS entry | observations recorded without a change: two rule records on one archetype (`SwitchAclRule` core, `L3Rule` tier); composition read-back as a driver-contract note; `TrafficShaping` a de-brand candidate; the `ApplianceVlans` reshape candidate with its trigger and prerequisites | record | core | no | accepted with conditions (C13), 2026-09-28 |
| M9 | GAPS entry | `ManagedRouterDevice` design record and matrix (this document) | record | core | no | accepted, 2026-09-28 |
| M10 | new tier | `testprotocols.devices:WanEdgeRouterDevice` (`Router`, `WanUplinks`, `UplinkPorts`, `L3Firewall`, `SdwanPolicyManager`) | archetype | tier-staged — a WAN-edge router test from a second consumer or trigger family | no | accepted, 2026-09-28 |
| M11 | new tier | `testprotocols.devices:SwitchedRouterDevice` (the switch capability layer) | archetype | tier-staged — a router test that drives the integrated switch | no | accepted with conditions (R2 C1), 2026-09-28 |
| M12 | new tier | `testprotocols.devices:CellularRouterDevice` (`CellularWan`, M43); split from the access-WAN tier 2026-09-29 (M50, M51) | archetype | tier — `CellularRouterDevice` | no | accepted with conditions (R2 C5), 2026-09-28; split by the maintainer, 2026-09-29; landed by proposal 2026-12-04 P18 (not registered), 2026-12-04 |
| M13 | new tier | `testprotocols.devices:VoiceGatewayRouterDevice` (`RouterVoice`, M46) | archetype | tier-staged — the first voice-gateway test | no | accepted with conditions (R2 C5), 2026-09-28 |
| M14 | new tier | `testprotocols.devices:SecuredRouterDevice` (`L7Firewall`, `ContentFiltering`, `ThreatPrevention`) | archetype | tier-staged — the first router security test | no | accepted with conditions (C1, C6), 2026-09-28 |
| M15 | GAPS entry | `testprotocols:ReachabilityProbe` (configured probe + result series, `PathMetrics`) | record | core | no | accepted, 2026-09-28; landed by proposal 2026-12-04 P12 (`probes: ReachabilityProbe`; the result is `ProbeState`, not `PathMetrics`), 2026-12-04 |
| M16 | GAPS entry | `testprotocols:FlowExport` (exporter configuration intent) | record | core | no | accepted, 2026-09-28; landed by proposal 2026-12-04 P13 (`flow_export: FlowExport`; the export protocol is a field), 2026-12-04; amended by `docs/proposals/2026-12-11-reversible-writes.md` P1 (`set_flow_export(None)` also takes away the record fields and the collector port and source an earlier write set; placement unchanged), accepted with conditions, 2026-12-11; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P13 (an export no interface feeds, `None` on a write as the device default, the rate in effect on a read; placement unchanged), accepted, 2026-12-26 |
| M17 | GAPS entry | an EIGRP-class proprietary IGP (plugin-local, never neutral) | record | tier-staged — a single-vendor test that must drive it through a typed surface | no | accepted, 2026-09-28 |
| M18 | GAPS entry | `CarrierEthernet` (EVC) for carrier Metro-Ethernet switches | record | tier-staged — assessed separately on test evidence | no | accepted, 2026-09-28 |
| M19 | GAPS entry | interface operational-state read beyond `Router.get_wan_interface_status`, and SNMP-agent configuration (communities, v3 users; the source restriction was the `management` ACL binding, M6, until 2026-12-04, and is the community's from then, P17) | record | core (the communities); tier-staged — a test that needs the interface operational-state read, or a version 3 `SnmpClient` for v3 users | no | accepted with conditions (C14; R2 C8), 2026-09-28; landed by proposal 2026-12-04 P17 for the communities (`snmp_agent: SnmpAgent`), 2026-12-04; amended by `docs/proposals/2026-12-11-reversible-writes.md` P10 (`SnmpCommunity.name` is a tagged `Secret`, read in the form the device gives it; placement unchanged), accepted with conditions, 2026-12-11 |
| M20 | LEVELS entry | the open white-box candidates of §7, recorded as candidates, not seeded (the seeded `BgpWhiteBox` is M38) | record | core | no | accepted with conditions (C14; R2 C9), 2026-09-28; `SiteToSiteVpnWhiteBox` seeded and three candidates withdrawn by proposal 2026-12-04 P10, P2, P9 and P8 (§7), 2026-12-04 |
| M21 | new field | `testprotocols.models:RouteEntry.vrf` (`str \| None = None`, the global table), the `GAPS.md` 2026-06-14 shape | defaulted field | core | no | accepted with conditions (C2), 2026-09-28 |
| M22 | new field | `testprotocols.models:RoutedInterface.mtu` (`int \| None = None`) | defaulted field | core | no | accepted with conditions (R2 C6), 2026-09-28 |
| M23 | composition | `testprotocols:PortStatus` on `ManagedRouterDevice` | reuse | core | no | accepted, 2026-09-28 |
| M24 | composition | `testprotocols:LinkAggregation` on `ManagedRouterDevice` | reuse | core | no | accepted, 2026-09-28 |
| M25 | white-box extension | `testprotocols:BgpWhiteBox` with `reset_session(peer)` | white-box | core | no | accepted with conditions (C14), 2026-09-28 |
| M26 | protocol extension | `testprotocols:DeviceLifecycle`: `list_images` (with the `SoftwareImage` model), `stage_image(image: ImageSource) -> str`, `activate_image`, `rollback_image`, and `import_configuration`'s `replace: bool = True` keyword; `upgrade_firmware`, `export_configuration() -> bytes` and `import_configuration(archive: bytes)` as published with the CPE gateway design (row M19 there); a family that upgrades in one action raises `NotSupportedError` from the four staged members, and a family whose import only replaces refuses `replace=False` per value | extend | core | yes | accepted with conditions (C3, C11; stage-4 finding: `list_images`), 2026-09-28; restated on the published members (maintainer ruling), 2026-12-01; amended by `docs/proposals/2026-12-11-reversible-writes.md` P11 (`remove_image` (M110); the way back after `upgrade_firmware` and `factory_reset` stated; placement unchanged), accepted with conditions, 2026-12-11 |
| M27 | new protocol | `testprotocols:ManagementAccess` with `ManagementService`, `AuthMethod`, `AaaServer`, `SnmpAccess` — withdrawn; its concerns are placed by M6, M19, M33–M36 | new capability | core | no | declined (C9, C10), 2026-09-28 |
| M28 | SPLITS entry | `DeviceLifecycle` gains the staged image members and the import's `replace` keyword (M26) rather than a capability of their own: the staged members are the finer grain of the published `upgrade_firmware`, and the extension leaves no composing archetype permanently unsupported; `SPLITS.md` 2026-12-01 | record | core | no | accepted, 2026-09-28; restated (maintainer ruling), 2026-12-01 |
| M29 | method rename | `testprotocols:DeviceLifecycle.verify_cpe_is_booting` → `verify_booting`, both declared for the deprecation period, the old delegating; lands with the `DeviceLifecycle` extension | deprecate | core | no | accepted, 2026-09-28; superseded: landed with the CPE gateway design, row M20 there, 2026-12-01 |
| M30 | protocol extension | `testprotocols:DeviceInfo`: the running version as a read-only property, published as `software_version` beside `manufacturer`, `serial_number`, `oui` and `hardware_version`; module docstring's extension point taken | extend | core | yes | accepted with conditions (C3), 2026-09-28; superseded: landed with the CPE gateway design, row M18 there, 2026-12-01 |
| M31 | new protocol (split) | `testprotocols:DeviceHealth` (`is_online`, `get_seconds_uptime`, and as published `read_cpu_load`, `read_memory_utilization`, `read_running_processes`, `read_log_entries`), inherited by `DeviceManagement` | new capability | core | no | accepted with conditions (C11), 2026-09-28; superseded: landed with the CPE gateway design, rows M14 and M15 there, 2026-12-01 |
| M32 | SPLITS entry | `DeviceHealth` split off `DeviceManagement` so a closed device composes the health reads without the host-shaped members (the `Router`→`RoutingRead` precedent) | record | core | no | accepted with conditions (C11), 2026-09-28; superseded: landed with the CPE gateway design, row M16 there, 2026-12-01 |
| M33 | protocol extension | `testprotocols:RadiusClient.add_server` / `update_server` gain `protocol: AaaProtocol`; `add_server`'s `port` default widens to the protocol's default | extend | core | yes | accepted with conditions (C9), 2026-09-28; amended by `docs/proposals/2026-12-11-reversible-writes.md` P10 (`add_server` and `update_server` take `str \| Secret`; placement unchanged), accepted with conditions, 2026-12-11; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P12 (the keyword `acct_secret`; placement unchanged), accepted, 2026-12-26 |
| M34 | new field | `testprotocols.models:RadiusServerConfig.protocol` (`AaaProtocol = AaaProtocol.RADIUS`), with the `AaaProtocol` enum | defaulted field | core | no | accepted with conditions (C9), 2026-09-28; amended by `docs/proposals/2026-12-11-reversible-writes.md` P10 (`AaaServerConfig.secret`, a defaulted tagged `Secret` the read fills; placement unchanged), accepted with conditions, 2026-12-11; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P9, P12 (`AaaProtocol` a plain `Enum`; `AaaServerConfig.acct_secret`; placement unchanged), accepted, 2026-12-26 |
| M35 | rename | `testprotocols:RadiusClient` → `testprotocols:AaaClient`, `RadiusServerConfig` → `AaaServerConfig`, deprecated aliases for the deprecation period; lands with M33 | deprecate | core | no | accepted with conditions (C9), 2026-09-28 |
| M36 | new protocol | `testprotocols:OperatorLogin` (login order with local fallback, command authorisation, accounting; servers named from the `AaaClient` registry; `LOCAL_ACCOUNTS`) | new capability | core | no | accepted with conditions (C9, C10; R2 C12), 2026-09-28; amended by `docs/proposals/2026-12-11-reversible-writes.md` P8 (orders per level (`level` required, keyword-only), `None` for nothing configured, the AAA model and remote-login pairs (M107, M108); the order writes no longer switch the AAA model, the remote-login lines or the server order; placement unchanged), accepted with conditions, 2026-12-11; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P9, P10 (`AaaProtocol` and `NO_CHECK` as sources; accounting per `AccountingScope`; placement unchanged), accepted, 2026-12-26 |
| M37 | method rename | `testprotocols:PcapCapture.start_tcpdump` / `stop_tcpdump` / `tshark_read_pcap` → `start_capture` / `stop_capture` / `read_capture`, both names declared for the deprecation period, the old delegating | extend | core | yes | accepted with conditions (C13; R2 C13), 2026-09-28 |
| M38 | LEVELS entry | `BgpWhiteBox` seeded (the entry in §7): signal, methods, black-box impact, rationale, drivers expected to satisfy and not | record | core | no | accepted with conditions (C14), 2026-09-28 |
| M39 | GAPS entry | setting interface speed, duplex and auto-negotiation (the read is `PortStatus`, M23) | record | core | no | accepted with conditions (C14), 2026-09-28; landed by proposal 2026-12-04 P14 (`port_link: PortLink`), 2026-12-04; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P5 (`speeds_mbps`, a set, for `speed_mbps`; placement unchanged), accepted, 2026-12-26 |
| M40 | GAPS entry | control-plane protection (policy shapes differ per family) | record | core | no | accepted with conditions (C14), 2026-09-28; landed by proposal 2026-12-04 P15 (`control_plane: ControlPlaneProtection`, the counters read; the limit write stays in `GAPS.md`), 2026-12-04 |
| M41 | GAPS entry | management-plane posture (unused services, stored secrets), verified from the test host until 2026-12-04; from then the device's own read, with the scan as the complementary check (P16) | record | core | no | accepted with conditions (C14), 2026-09-28; landed by proposal 2026-12-04 P16 (`management_services: ManagementServices`, the service states; stored secrets and defaults stay in `GAPS.md`), 2026-12-04 |
| M42 | GAPS entry | update to `GAPS.md` 2026-06-14 (`Vrf`): the read field landed first (M21); the `vrf` selector on the reads and the configuration fields wait for that entry's trigger | record | core | no | accepted with conditions (C2), 2026-09-28 |
| M43 | new protocol (tier) | `testprotocols:CellularWan` (modem radio and subscription state, cellular interface configuration) | new capability | tier — `CellularRouterDevice` | no | accepted with conditions (R2 C5), 2026-09-28; landed by proposal 2026-12-04 P18 (the read; the writes stay in `GAPS.md`), 2026-12-04 |
| M44 | new protocol (tier) | `testprotocols:DslWan` (xDSL line state and configuration) | new capability | tier — `DslRouterDevice` | no | accepted with conditions (R2 C5), 2026-09-28; landed by proposal 2026-12-04 P19 (the read; the writes stay in `GAPS.md`), 2026-12-04 |
| M45 | new protocol (tier) | `testprotocols:WanSession` (PPP/PPPoE session status and reset), split off the CPE gateway's `WanConnection`; planned as `PppSession` with session configuration, which is dropped on the router | new capability | tier — `PppRouterDevice` | no | accepted with conditions (R2 C5), 2026-09-28; landed by proposal 2026-12-04 P20 (`WanSession`; `SPLITS.md` 2026-12-04), 2026-12-04; a split of the unreleased `WanConnection` (P20 Mechanism `extend`, rung 5; no released driver breaks) |
| M46 | new protocol (tier) | `testprotocols:RouterVoice` (voice-port inventory and admin state, trunk registration, active calls) | new capability | tier-staged — the first voice-gateway test (with M13) | no | accepted with conditions (R2 C5), 2026-09-28 |
| M47 | GAPS entry | first-hop redundancy operational state (which member is active per group) on `GatewayRedundancy`; the forced failover is the `GatewayRedundancyWhiteBox` candidate (§7, M20), withdrawn 2026-12-04 | record | core | no | accepted with conditions (R2 C9), 2026-09-28; landed by proposal 2026-12-04 P8 (`GatewayRedundancy.get_group_status`; its `GAPS.md` entry is under Implemented), 2026-12-04 |
| M48 | SPLITS entry | `AccessLists` named away from the `PacketFilter` family, and why the two stay distinct (M6) | record | core | no | accepted with conditions (R2 C11), 2026-09-28 |
| M49 | design-note update | `docs/architecture/capability-only-archetypes.md`: `ConfigOwnership` adopted on `ManagedRouterDevice` ahead of its recorded trigger, with the reason (§8) | record | core | no | accepted with conditions (R2 C10), 2026-09-28 |
| M50 | new tier | `testprotocols.devices:DslRouterDevice` (`DslWan`, M44); split from the access-WAN tier | archetype | tier — `DslRouterDevice` | no | accepted by the maintainer, 2026-09-29; landed by proposal 2026-12-04 P19 (not registered), 2026-12-04 |
| M51 | new tier | `testprotocols.devices:PppRouterDevice` (`PppSession`, M45; composes `WanSession` from 2026-12-04); split from the access-WAN tier | archetype | tier — `PppRouterDevice` | no | accepted by the maintainer, 2026-09-29; landed by proposal 2026-12-04 P20 (not registered), 2026-12-04 |
| M52 | new archetype (candidate) | `testprotocols.devices:ManagedRouterCoreDevice` — a lean base, the core minus on-box NAT, zone firewall, DHCP server and client and site-to-site VPN, with `ManagedRouterDevice` its strict superset (§4 *A lean base, deferred*) | archetype | tier-staged — tests selected per device class, or the aggregation class's per-method refusals growing past the branch services; needs the per-family research of §11 question 9 first | no | deferred by the maintainer, 2026-09-29 |
| M53 | protocol extension | `testprotocols:FirewallZones.add_zone(name, *, default_input: DefaultAction, default_forward: DefaultAction, default_output: DefaultAction)` — the zone with its three default actions and no members; the keyword names are `Zone`'s fields; masquerade and MSS clamping stay `set_zone_defaults`'; a family refuses per value a default its zones cannot hold (§6 Method grain, `FirewallZones`) | extend | core (seven of eight families, every trigger family) | yes | accepted (maintainer), 2026-10-18; amended by `docs/proposals/2026-12-11-reversible-writes.md` P5 (`add_zone` refused per value while the zone firewall is off, on the family with the switch (M101); placement unchanged), accepted with conditions, 2026-12-11; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P11 (placement unchanged), 2026-12-20 |
| M54 | method deprecation | `testprotocols:FirewallZones.create_zone(Zone)` deprecated for the period, delegating to `add_zone`, `add_zone_interface`, `add_zone_network` and `set_zone_defaults`; `DEPRECATIONS.md` row; `deprecation_parity.py` | deprecate | core | no | accepted (maintainer), 2026-10-18 |
| M55 | SPLITS entry | `create_zone` split at question 11: membership and networks to the inverse pairs, the three default actions kept in creation by the Covered rule (a fixed-defaults `add_zone(name)` holds on one family of eight, no trigger family), no coarser one-call member without a named consumer need | record | core | no | accepted (maintainer), 2026-10-18 |
| M56 | SPLITS entry | `AaaClient.register_server(name, address)` recorded below the core threshold and kept local; `add_server` stays as the coarser member the split members would define; trigger: a second consumer that needs a server entry without its parameters | record | tier-staged — that consumer | no | accepted: keep local (maintainer), 2026-10-18 |
| M57 | retirement condition (unreleased) | `testprotocols:DeviceLifecycle.rollback_image` kept whole as a driver member: its retirement to a `testoperations` operation required a family-neutral choice rule reproducing it on all eight families, and the reference drivers showed none does (no image pending: five families raise (IOS-XE: unless its boot list holds a fallback entry, which then boots next), SR OS re-selects the running image, FortiOS and OneOS6 take the other slot; §8) | driver-only | core | no | kept whole: retirement condition failed (maintainer), 2026-10-18 |
| M58 | per-family condition | `testprotocols:RoutedInterfaces.set_interface` refuses per value an `enabled` that differs from the overlay's state on the overlay's tunnel on IOS-XE, VRP, Comware, OneOS6 and Junos; the `source:` lines cite §6 (the overlay tunnel decision) and the vendor page for the leaf | reuse | core | no | accepted (maintainer), 2026-10-18; the refusal is withdrawn by `docs/proposals/2026-12-24-driver-rules.md` P5 (placement unchanged), 2026-12-25 |
| M59 | per-family condition | `testprotocols:TrafficShaping.set_shaping_rules` and `set_uplink_bandwidth` refuse on RouterOS a rule limit beside a downlink limit, and the reverse | reuse | core | no | accepted (maintainer), 2026-10-18 |
| M60 | per-family condition | `testprotocols:AaaClient.add_server` and `update_server` refuse on RouterOS, per value, an entry without an accounting port while login accounting is on, and an entry with one while it is off (one accounting switch for every server); the docstrings name the remedy | reuse | core | no | accepted (maintainer), 2026-10-18; the refusal is withdrawn by `docs/proposals/2026-12-24-driver-rules.md` P5 (placement unchanged), 2026-12-25 |
| M61 | per-family condition | `testprotocols:FirewallZones.add_zone_network` and `remove_zone_network` refused on the six families whose zones keep only interfaces (and SR OS, no zones) | reuse | core | no | accepted (maintainer), 2026-10-18 |
| M62 | new fields | `testprotocols.models:InterfaceDhcpConfig.network` and `gateway` (`str \| None = None`): the server-mode pool as explicit input, written as given and not checked against the interface; `get_interface_dhcp` returns the held pool; the derivation becomes a `testoperations` operation; `SPLITS.md` entry | defaulted field | core | no | accepted (maintainer), 2026-10-18; amended by `docs/proposals/2026-12-11-reversible-writes.md` P6 (a held range that excludes pool addresses is reported as a reserved range, no driver adds one of its own, and `DISABLED` removes the interface's server and relay configuration; placement unchanged), accepted with conditions, 2026-12-11; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P6 (`gateways`, a list, for `gateway`; an empty one is a pool that hands out none; placement unchanged), accepted with conditions, 2026-12-26 |
| M63 | open item | the exclusions' LAN side, derived from the interfaces inside the advertised subnets on five families, open in §11 against the Orchestration check; trigger: a consumer that wants exclusions on some LAN interfaces only | record | tier-staged — that consumer | no | accepted: open (maintainer), 2026-10-18 |
| M65 | contract change (unreleased) | `testprotocols:DeviceLifecycle.import_configuration(archive: bytes, replace: bool = True)` returns at the acknowledgement of its activation step, as `reset` does; on a restarting family the configuration is held once the caller's `wait_for_boot` returns; the member was published with the CPE gateway design (row M19 there) and is not yet released | reuse | core | no (never released) | accepted (maintainer), 2026-10-18; restated on the published signature, 2026-12-01 |
| M66 | contract change (unreleased) | `testprotocols:OperatorLogin`: `[LOCAL_ACCOUNTS]` is the local-only order of `set_login_order` / `get_login_order` and `set_command_authorization` / `get_command_authorization`; an empty order is invalid (`ValueError` before any I/O); on SR OS and RouterOS `set_command_authorization` accepts only the order the held login order implies | new capability | core | no (never released) | accepted (maintainer), 2026-10-18; amended by `docs/proposals/2026-12-11-reversible-writes.md` P8 (`None` returns to "nothing configured" where that is a state of its own on the family; `[]` stays a `ValueError`; placement unchanged), accepted with conditions, 2026-12-11 |
| M67 | SPLITS entry | M3's view rule amended per interface nature: `set_interface` writes `enabled` where the interface carries its own administrative leaf, and refuses per value a differing `enabled` where the state is its port's or absent, `SwitchPorts.set_port` being the lever; overturned by a switch family whose routed port carries a leaf separate from the port's | record | core | no | accepted (maintainer), 2026-10-18; the refusal where the state is the port's (not where it is absent) is withdrawn by `docs/proposals/2026-12-24-driver-rules.md` P5 (placement unchanged), 2026-12-25 |
| M68 | SPLITS entry | the overlay tunnel's administrative state belongs to `SiteToSiteVpn` (its overlay state); `RoutedInterfaces.set_interface` refuses a differing `enabled` on that interface (M58); `set_vpn_config`'s docstring states it | record | core | no | accepted (maintainer), 2026-10-18; the refusal is withdrawn by `docs/proposals/2026-12-24-driver-rules.md` P5 (placement unchanged), 2026-12-25 |
| M69 | field deprecation | `testprotocols.models:InterfaceDhcpConfig` in server mode without `network` and `gateway` (the pool derived from the interface's address) deprecated; at removal both are required in server mode (§11 question 11); `DEPRECATIONS.md` row | deprecate | core | no now; yes at removal | accepted (maintainer), 2026-10-18; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P6 ("both are required" becomes "*network* is required"; placement unchanged), accepted with conditions, 2026-12-26 |
| M70 | docstring | `testprotocols:StaticRoutes.add_static_route`, `remove_static_route` and `list_static_routes`: a family that keeps the overlay's default route in the static table leaves it out of the reads and reserves its name (`ValueError`, `KeyError`) | reuse | core | no | accepted (maintainer), 2026-10-18; amended by `docs/proposals/2026-12-11-reversible-writes.md` P2 (the static-route sentences restated for one record per next hop (M96); placement unchanged), accepted with conditions, 2026-12-11 |
| M71 | docstring | `testprotocols:SdwanPolicyManager.apply_policy` (deprecated) states its failure outcome, the wording round the PR #93 review left open; `set_bgp_config`, `set_ospf_config` and `set_vpn_config` state theirs from the 2026-10-16 write-outcome change (M91, unreleased) | reuse | core | no | accepted (maintainer), 2026-10-18; amended by `docs/proposals/2026-12-11-reversible-writes.md` P7, P9 (`set_bgp_config(None)` and `set_ospf_config(None)` remove the process and `enabled=False` is a held, switched-off process; `set_vpn_config` keeps hubs under any role on the families that hold them and refuses them elsewhere; placement unchanged), accepted with conditions, 2026-12-11 |
| M72 | docstring (unreleased) | `testprotocols:OperatorLogin.set_login_order`, `set_command_authorization` and `set_accounting`: on a family that copies a server's registry entry, a later `AaaClient.update_server` does not reach the copy, and the caller re-issues the write | new capability | core | no (never released) | accepted (maintainer), 2026-10-18 |
| M73 | composition | `testprotocols:DeviceLifecycle.upgrade_firmware(image: ImageSource)` on `ManagedRouterDevice`, as published with the CPE gateway design (row M19 there): a router driver realises it as its own `stage_image`, `activate_image` and `reset`, in that order, each step named in a rejection with nothing sent after it; the checksum behaviour is `stage_image`'s; the docstring sentence lands with M26 | reuse | core | no | accepted (maintainer ruling), 2026-12-01 |
| M74 | composition | `testprotocols:NtpConfig.get_sync_state` (with `NtpSyncState`) on `ManagedRouterDevice`, as published with the CPE gateway design (row M23 there): read from the family's published association or status, `NotSupportedError` where none is published | reuse | core | no | accepted (verified against the reference drivers), 2026-12-01 |
| M75 | composition | `testprotocols.models:InterfaceDhcpConfig.pool_start`, `pool_end` on `ManagedRouterDevice`'s `InterfaceDhcp`, as published with the CPE gateway design (row M25 there): written as the pool's range where the family has a range setting, otherwise `NotSupportedError` before any write when either is not `None`; a reserved range outside the bounds is `ValueError` before any write; `get_interface_dhcp` returns the held bounds | reuse | core | no | accepted (verified against the reference drivers), 2026-12-01 |
| M76 | protocol extension | `testprotocols.traffic_shaping:TrafficShaping.get_uplink_limits() -> dict[str, BandwidthLimit]` and `get_global_client_limit() -> BandwidthLimit`, the record-returning names of the tuple readers (every uplink listed; one without a limit reads `BandwidthLimit(0, 0)`), with `testprotocols.models:BandwidthLimit` (`down_kbps`, `up_kbps`; `0` unlimited; not negative, stated) | extend | core | yes | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §6 QoS, §9); verified against the reference drivers, 2026-12-01 |
| M77 | method deprecation | `testprotocols.traffic_shaping:TrafficShaping.get_uplink_bandwidth` and `get_global_client_bandwidth` deprecated for the period, returning M76's limits as the released tuples; `DEPRECATIONS.md` rows | deprecate | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §6 QoS, §9); verified against the reference drivers, 2026-12-01 |
| M78 | contract narrowing | `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth` and `set_global_client_bandwidth`: `0` is no limit in that direction, as in `BandwidthLimit` (released: unstated); a driver never writes a zero rate; effective at once, signatures unchanged | extend | core | yes | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §6 QoS, §9); verified against the reference drivers, 2026-12-01; amended by `docs/proposals/2026-12-11-reversible-writes.md` P12 (a limit of `0` also takes away the uplink binding the limit put on; placement unchanged), accepted with conditions, 2026-12-11 |
| M79 | docstring | `testprotocols.traffic_shaping:TrafficShaping.set_uplink_bandwidth`: the limits are not negative; a driver refuses a negative value before any device I/O | reuse | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §6 QoS, §9); verified against the reference drivers, 2026-12-01 |
| M80 | contract narrowing | `testprotocols.device_lifecycle:DeviceLifecycle.factory_reset(method)` erases the configuration and keeps the software images (released: the scope was unstated); `method` keeps its released meaning; the wider scopes are a `GAPS.md` entry (2026-10-06; §9 "Factory-reset scopes") | extend | core | yes | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M81 | new model | `testprotocols.models:CaptureFilter` (`protocol`, `host`, `port` 1 to 65535, stated; `None` does not constrain), the `capture_filter: CaptureFilter \| None = None` of `PcapCapture.start_capture` (M37); `read_capture`'s two decoder values are the stated exception (§9) | defaulted field | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M82 | field retype | the released text forms now `… \| None`: `testprotocols.models:SwitchAclRule.src_port`, `dst_port`, `FlowMatch.src_port`, `dst_port` (default `"any"`, `None` read as `"any"`), `PortForwardRule.public_port`, `local_port` (required), `ShapingRule.match_type`, `value` and `L7Rule.match_type`, `value` (required); a reader reads the pair by the stated rule | extend | core | yes | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M83 | new fields | the typed forms, keyword-only, default `None`: `SwitchAclRule.src_ports`, `dst_ports`, `FlowMatch.src_ports`, `dst_ports`, `PortForwardRule.public_ports`, `local_ports` (`tuple[PortRange, ...] \| None`) and `ShapingRule.match`, `L7Rule.match` (`TrafficMatch \| None`); the empty tuple's meaning stated per record | defaulted field | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M84 | new models | `testprotocols.models:TrafficMatch` (`ApplicationMatch \| CategoryMatch \| HostMatch \| PortMatch \| IpRangeMatch`) and its five records, plain frozen records with stated constraints, the type of M83's `match` | defaulted field | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M85 | field deprecation | M82's text forms deprecated for the period: at removal the `SwitchAclRule` and `FlowMatch` typed ports default to `()`, the `PortForwardRule` typed ports and the `ShapingRule` / `L7Rule` `match` become required; `DEPRECATIONS.md` rows | deprecate | core | no now; yes at removal | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M86 | placeholder announcements | the placeholders `""`, `0`, `"any"` and `["any"]` read as "not reported" or "any" on `RouteEntry`, `DhcpLeaseObservation`, `SwitchAclRule`, `FlowMatch`, `NatInboundAllow`, `PortForwardRule`, `OneToOneNatRule`, `OneToManyNatRule`, `DhcpLease` and `VpnPeerStatus` deprecated; each field narrows to `… \| None` (or an empty list) at its removal step; `DEPRECATIONS.md` rows | deprecate | core | no now; yes at removal | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M87 | testoperations change | `testoperations.pairs`: the readers `switch_acl_rule_src_ports`, `switch_acl_rule_dst_ports`, `flow_match_src_ports`, `flow_match_dst_ports`, `port_forward_rule_public_ports`, `port_forward_rule_local_ports`, `shaping_rule_match`, `l7_rule_match` and the parsers `parse_traffic_match`, `parse_acl_binding`; each goes in the release that removes its text fields | record | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M88 | field and parameter widening | `testprotocols.models:Zone.default_input`, `default_forward`, `default_output`, `ZonePolicy.action` and the `FirewallZones.set_zone_defaults` / `set_forwarding` actions now `DefaultAction \| str` (C4), stored as given; the released defaults kept | extend | core | yes | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01; amended by `docs/proposals/2026-12-11-reversible-writes.md` P5 (`DROP` refused per value where it does not read back as a held pair; placement unchanged), accepted with conditions, 2026-12-11 |
| M89 | field and parameter deprecation | the plain `str` of M88 deprecated for the period; the fields and parameters narrow to `DefaultAction` at removal; `DEPRECATIONS.md` rows | deprecate | core | no now; yes at removal | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M90 | docstring | `testprotocols.models:DhcpOption`: an `INTEGER` value's width is fixed by its option code, and a driver refuses a value its device cannot carry (§9 "DHCP option values") | reuse | core | no | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); verified against the reference drivers, 2026-12-01 |
| M91 | docstring | the failure outcome ("A write rejected at any step raises naming the step; the driver puts nothing back. …") on released writes that stated none: `Bgp.set_bgp_config`, `Ospf.set_ospf_config`, `GatewayRedundancy.set_group`, `LinkAggregation.set_group`, `InterfaceDhcp.set_interface_dhcp`, `RoutedInterfaces.set_interface`, `SiteToSiteVpn.set_vpn_config`, `FirewallZones.create_zone`, `add_zone_interface`, `set_zone_defaults` and `set_forwarding` | reuse | core | no | accepted (the write-outcome rule, review record 2026-10-16) |
| M92 | docstring | the paired read's normalisation, one neutral sentence per member, on released writes: `Bgp.set_bgp_config`, `Ospf.set_ospf_config`, `LinkAggregation.set_group`, `NtpConfig.set_ntp_servers`, `SyslogConfig.set_syslog_servers`, `RoutedInterfaces.set_interface`, `SiteToSiteVpn.set_vpn_config`, `InterfaceDhcp.set_interface_dhcp` and `FirewallZones.create_zone`; `InterfaceDhcpConfig` and `get_interface_dhcp` state how the pool bounds compose with `network` (the bounds lie inside the pool's subnet, `ValueError` otherwise; `None` is that whole subnet) | reuse | core | no | accepted (the write-outcome rule, review record 2026-10-16); the pool-bounds sentence after the verification of 2026-12-01 |
| M93 | testoperations change | `testoperations.pcap_capture:tcpdump(capture_filter)` and `read_tcpdump(display_filter, fields)`, keyword-only, the typed options the operations pass to M37's new names; `tcpdump(filters)` (a BPF `str`) and `read_tcpdump(opts)` (decoder arguments) deprecated for the period, warning at the caller and going through the released names; `DEPRECATIONS.md` rows | deprecate | core | no now; yes at removal | follows the precise-types rule (C1–C6 of `docs/architecture/precise-types-design.md`; §9); row added on the verification review's condition C3, 2026-12-02 |
| M94 | testoperations change | the shared capture window (`testoperations._capture.capture_shared_window`) that `testoperations.path_placement:count_signature_on_path`, `locate_streams_by_size`, `await_stream_on_path` and `testoperations.marking_observation:observe_flow_dscp` run: every started capture is stopped on every exit (a later start raising, an interrupted wait, a stop raising), every stop is attempted, and one error is raised after the stops with the others added as notes (an interrupt outranks an ordinary error and is raised from a failed start it outranks, which is then its cause, not a note); no signature changes | reuse | core | no | closes the follow-up recorded in the review record's 2026-10-18 entry; row added on the verification review's condition C4, 2026-12-02 |
| M95 | per-family condition | `testprotocols:AaaClient.update_server` refuses per value, before any write, an update given without *secret* where the update rewrites the entry and the family cannot carry the held secret into it. Refused outright: a *protocol* change on VRP in both directions, on IOS-XE from a held TACACS+ entry and on Comware from a held RADIUS entry (VRP: its manual says a cipher-text password set for one feature cannot be used by another; IOS-XE: no printed form of a `tacacs server` key is documented; Comware: the new HWTACACS scheme needs an authorization key the held RADIUS scheme never carried); RouterOS refuses TACACS+ whole. Carried, and refused per value only where the held key cannot be read: IOS-XE from a held RADIUS entry and Comware from a held HWTACACS entry, in the form their configuration read prints (IOS-XE with its type word, `key 7`, `key 6` or `key 0`; Comware `cipher` or `simple`), refusing a held entry that prints no key or one in a form the driver does not read; Junos OS and SR OS, which rewrite the group whole on every update, refusing any update when the held secret is not printed in the form they carry (Junos OS `$9$`, so every update on a unit with a master password for configuration encryption, which prints `$8$`; SR OS `hash2`) or not at all; OneOS6, refusing a changed address, port or protocol when the held key prints none or in a form the driver does not read; FortiOS, which reads the held secret with the documented `?plain-text-password=1` query and writes it into the new entry, refusing a protocol change where that read is refused or gives no plain value. The driver never rewrites a server without its key; the docstring names the remedy (pass *secret* with the change) | reuse | core | no | accepted (maintainer), 2026-12-02; row added on the refreshed verification review's code note N1 (review record, 2026-12-02); FortiOS moved to the carrying families on the third review's archetype condition C1 |
| M96 | method extension | `testprotocols:StaticRoutes.remove_static_route` key form (`destination_cidr`, `gateway`, `interface`, `vrf`), the name form deprecated (`DEPRECATIONS.md`); `testprotocols.models:StaticRoute` one record per next hop: keyword-only, `next_hop` renamed `gateway`, `interface` and `distance` added, the name a label; identity `(vrf, destination_cidr, gateway, interface)` | deprecate | core (8 of 8 router families; 3 of 3 trigger families) | yes (the record; a stated departure, the maintainer's decision of 2026-12-11) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P2 |
| M97 | protocol extension | `testprotocols:RoutedInterfaces.remove_interface(name)`; a family refuses per value an interface kind its cited pages show no removal form for | extend | documented per-method unsupported case (7 of 8 router families; 2 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P3 |
| M98 | protocol extension | `testprotocols:RoutedInterfaces.list_interface_services`, `set_interface_service_enabled`, with `testprotocols.models:InterfaceService`; `set_interface` was refused per value while the interface's service is down (withdrawn, see the Outcome) | extend | documented per-method unsupported case (2 of 8 router families; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P3; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P3 (placement unchanged), 2026-12-20 |
| M99 | protocol extension | `testprotocols:GatewayRedundancy.remove_group(group_id, interface)`; `testprotocols.models:RedundancyGroup` gains `secondary_virtual_ips`, `priority` and `preempt`, required keyword-only (a stated departure, the maintainer's decision of 2026-12-11; the fields are core, as the record is) | extend | documented per-method unsupported case (7 of 8 router families; 2 of 3 trigger families, from the device check of 2026-12-17; 6 of 8 and 1 of 3 before; `GAPS.md` 2026-12-13) | yes | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P4; amended 2026-12-17 (the maintainer's decision: on a family that refuses `remove_group`, `set_group` refuses to create a group; placement unchanged) |
| M100 | protocol extension | `testprotocols:FirewallZones.remove_forwarding(src_zone, dst_zone)`; `DROP` refused per value where it does not read back; the `delete_zone` refusal | extend | core (7 of 8 router families, every family that composes `FirewallZones`; 3 of 3 trigger families) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P5 |
| M101 | protocol extension | `testprotocols:FirewallZones.get_zone_firewall_enabled`, `set_zone_firewall_enabled`; the zone writes were refused per value while the zone firewall is off (withdrawn, see the Outcome) | extend | documented per-method unsupported case (2 of 8 router families; 2 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1, and C2 of the round-3 review), 2026-12-11; proposal 2026-12-11 P5; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P11 (placement unchanged), 2026-12-20 |
| M102 | protocol extension | `testprotocols:InterfaceDhcp.get_dhcp_service_enabled`, `set_dhcp_service_enabled`; the server and relay writes were refused per value while the service is off (withdrawn, see the Outcome); no driver-added reserved range | extend | documented per-method unsupported case (3 of 8 router families; 2 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P6; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P14 (placement unchanged), 2026-12-20 |
| M103 | protocol extension | `testprotocols:Bgp.get_bgp_router_id`, the router ID BGP runs with | extend | core (7 of 8 router families; 3 of 3 trigger families) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P7 |
| M104 | protocol extension | `testprotocols:Bgp.get_configured_bgp_router_id`, `set_configured_bgp_router_id`, the router ID configured for BGP, `None` none configured | extend | core (8 of 8 router families; 3 of 3 trigger families) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P7 |
| M105 | protocol extension | `testprotocols:Bgp.get_device_router_id`, the router ID configured device-wide; no write | extend | documented per-method unsupported case (5 of 8 router families; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P7 |
| M106 | protocol extension | `testprotocols:Ospf.get_ospf_router_id`, the router ID the OSPF process runs with | extend | core (8 of 8 router families; 3 of 3 trigger families) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P7 |
| M107 | contract change (unreleased) | `testprotocols:OperatorLogin.get_aaa_model_enabled`, `set_aaa_model_enabled`; the order writes were refused per value while the AAA model is off (withdrawn, see the Outcome) | new capability | documented per-method unsupported case (1 of 8 router families; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | no (never released) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P8; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P15 (placement unchanged), 2026-12-20 |
| M108 | contract change (unreleased) | `testprotocols:OperatorLogin.get_remote_login_auth`, `set_remote_login_auth`, with `testprotocols.models:RemoteLoginAuth` (request), `RemoteLoginAuthKind` (result) and `RemoteLoginLine`; the login-order write was refused per value while a line does not authenticate by the login order (withdrawn, see the Outcome) | new capability | documented per-method unsupported case (3 of 8 router families; 2 of 3 trigger families; `GAPS.md` 2026-12-13) | no (never released) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P8; the refusal while a line does not use the login order is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P15, round 2 (placement unchanged), 2026-12-22; amended by `docs/proposals/2026-12-25-router-and-switch-records.md` P11 (`RemoteLoginAuthKind.OWN_ORDER`; placement unchanged), accepted, 2026-12-26 |
| M109 | protocol extension | `testprotocols:AaaClient.get_server_order(protocol)`, `set_server_order(protocol, names)`, the server order per protocol: the order in which the device tries its held servers of one protocol, `None` where the family holds servers of it but no order of its own across them, refused for a protocol it has no client for or whose order its cited pages do not show; the login-order write refused per value while that protocol's order does not hold its servers in the order given | extend | documented per-method unsupported case (4 of 8 router families: on 3 one order per protocol, on 1 a single list of its one protocol; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P10; the login-order write's refusal over the server order is withdrawn by `docs/proposals/2026-12-24-driver-rules.md` P5 (placement unchanged), 2026-12-25 |
| M110 | protocol extension | `testprotocols:DeviceLifecycle.remove_image(image_id)` | extend | documented per-method unsupported case (6 of 8 router families; 2 of 3 trigger families; `GAPS.md` 2026-12-13; the 2 bank families refuse by design) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P11 |
| M111 | protocol extension | `testprotocols:NatRules.get_nat_interface_marks`, `set_nat_interface_marks`, with `testprotocols.models:NatInterfaceRole` and `NatInterfaceMark`; the NAT rule writes were refused per value while a mark they need is missing (withdrawn, see the Outcome) | extend | documented per-method unsupported case (1 of 8 router families; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P14; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P12 (placement unchanged), 2026-12-20 |
| M112 | protocol extension | `testprotocols:NatRules.get_one_to_one_uplink_states`, `set_one_to_one_uplink_enabled`, with `testprotocols.models:OneToOneUplinkState`; `set_one_to_one_rules` was refused per value while a rule's uplink is not switched on (withdrawn, see the Outcome) | extend | documented per-method unsupported case (2 of 8 router families; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P14; the refusal while the setting it depends on is off is withdrawn by `docs/proposals/2026-12-18-own-state-per-object.md` P12 (placement unchanged), 2026-12-20 |
| M113 | contract change (unreleased) | `testprotocols:AccessLists.get_bound_list`, `set_bound_list`, the caller names the slot (binding, direction, address family); `set_acl` with an empty list refused per value while the slot holds a list without the driver's mark; the open-binding sentence | extend | core (6 of 8 router families; 3 of 3 trigger families; on the 2 rule-block families each member is a documented per-method unsupported case, `GAPS.md` 2026-12-13) | no (never released) | accepted with conditions (C1), 2026-12-11; proposal 2026-12-11 P13; `set_acl`'s refusal of an empty list over a list without the mark is withdrawn by `docs/proposals/2026-12-24-driver-rules.md` P6 (placement unchanged), 2026-12-25 |
| M114 | new field | `testprotocols.models:StaticRoute.tag` (`int \| None = None`), the numeric route tag, `1` to `4294967295`, `None` the entry carries none; not part of the key | defaulted field | core (6 of 8 router families; 3 of 3 trigger families) | no | accepted with conditions (C1, C3), 2026-12-17; proposal 2026-12-17 P1 |
| M115 | new field | `testprotocols.models:StaticRoute.enabled` (`bool = True`), the entry's administrative state, `False` held switched off | defaulted field | read on 8 of 8; `False` a documented per-value unsupported case (4 of 8 router families; 0 of 3 trigger families) | no | accepted with conditions (C2, C3), 2026-12-17; proposal 2026-12-17 P2 |
| M116 | extend (unreleased) | `testprotocols:PortLink.set_port_enabled(port, enabled)`, the port's own administrative setting, read back by `PortStatusEntry.admin_enabled` | extend | core (8 of 8 router families, every trigger family; 6 page-cited, 2 driver-cited); on the CPE gateway set 4 of 5, the 1 whose stored form is not established a documented per-method unsupported case | no (never released) | accepted, 2026-12-22; proposal 2026-12-18 P16 (PR #132) |
| M117 | protocol extension | `testprotocols:NtpConfig.get_ntp_enabled`, `set_ntp_enabled`, the NTP client's own switch | extend | below the core threshold on the router set: a documented per-method unsupported case on the 2 router families that do not implement it (6 of 8 router families do; 1 of 3 trigger families; `GAPS.md` 2026-12-20); core on the CPE gateway set | yes (driver authors) | accepted, 2026-12-22; proposal 2026-12-18 P15 (PR #132) |
| M118 | protocol extension | `testprotocols:Ospf.list_ospf_processes`, with `testprotocols.models:OspfProcess` and `OspfAddressFamily`; `vrf` and `version` on the members of `Ospf` (`get_ospf_config` without `version` deprecated) | extend | core (8 of 8 router families; 3 of 3 trigger families); a non-`None` `vrf` a documented per-value unsupported case on 1 of 8 | yes (driver authors) | accepted with conditions (C1), 2026-12-26; proposal 2026-12-25 (routing processes) P1, P3 |
| M119 | protocol extension | `testprotocols:Bgp.list_bgp_processes`, with `testprotocols.models:BgpProcess`; `vrf` on the members of `Bgp` and on `BgpWhiteBox.reset_session` | extend | core (8 of 8 router families; 3 of 3 trigger families); a non-`None` `vrf` a documented per-value unsupported case on 1 of 8 | yes (driver authors) | accepted with conditions (C1), 2026-12-26; proposal 2026-12-25 (routing processes) P2 to P4 |
| M120 | protocol extension | `testprotocols:Bgp.set_device_router_id`, the write of the router ID configured outside any protocol (M105 gains its write) | extend | documented per-method unsupported case (4 of 8 router families; 1 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted with conditions (C1), 2026-12-26; proposal 2026-12-25 (routing processes) P5 |
| M121 | contract change (unreleased) | `testprotocols:AccessLists.get_rule_table(binding, direction)`, the rules of the device's one rule table that can match a binding's traffic, in evaluation order, with `testprotocols.models:TableRule`, `RuleSource`, `RuleInterface` and `RuleInterfaceKind`; no write | extend | documented per-method unsupported case (2 of 8 router families, those with one rule table; 0 of 3 trigger families; `GAPS.md` 2026-12-13) | no (never released) | the maintainer's decision, 2026-12-27; proposal 2026-12-25 (filter and NAT rules) P1, "Design delta (2026-12-27)" |
| M122 | protocol extension | `testprotocols:SyslogConfig.get_syslog_enabled`, `set_syslog_enabled`, syslog's own switch above the destinations of *vrf* (keyword-only, `None` the default instance; proposal 2026-12-27 (servers, channels and bindings) P4), which every router family refuses per value | extend | documented per-method unsupported case (3 of 8 router families; 2 of 3 trigger families; `GAPS.md` 2026-12-27) | yes (driver authors) | accepted with conditions (C1), 2026-12-25; proposal 2026-12-25 (syslog transport) P3 |
| M123 | protocol extension | `testprotocols:StaticRoutes.list_vrfs`, the routing instances the device holds, `None` the driver's default one; no write | extend | core (8 of 8 router families; 3 of 3 trigger families) | yes (driver authors) | accepted, 2026-12-28; proposal 2026-12-27 (every rule shown) P1 |
| M124 | protocol extension | `testprotocols:SiteToSiteVpn.get_policy_routes`, every entry that sends a flow around the routing table, with `testprotocols.models:PolicyRoute`, `PolicyRouteAction` and `PolicyRouteTraffic`; no write | extend | core (7 of 8 router families; 3 of 3 trigger families) on this archetype; optional in the capability; on the 1 whose driver cannot read the entries yet a documented per-method unsupported case (`GAPS.md` 2026-12-26) | yes (driver authors) | accepted, 2026-12-28; proposal 2026-12-27 (every rule shown) P3 |
| M125 | protocol extension | `testprotocols:FirewallZones.list_interface_groups`, the named interface groups a rule can refer to, with `testprotocols.models:InterfaceGroup`; no write | extend | documented per-method unsupported case (2 of 8 router families; 0 of 3 trigger families; `GAPS.md` 2026-12-13) | yes (driver authors) | accepted, 2026-12-28; proposal 2026-12-27 (every rule shown) P7 |

M45's `PppSession` carries the PPPoE session reset (§6 Placement of the
charter operations).

**2026-12-04 — rows placed by the managed-router scope proposal**
(`docs/proposals/2026-12-04-managed-router-scope.md`). Rows M15, M16, M39, M40 and M41
move from `tier-staged` to `core`, M19 to `core` for its communities, and
M12, M43, M44, M45, M50 and M51 to their tiers; each Outcome names the item
that landed it, and each `GAPS.md` entry is closed under Implemented or
narrowed to what is left out. M45 is `WanSession`, which carries the PPPoE
session reset in place of `PppSession`, with no session configuration on the
router (P20). Review condition C6 is met: the router reference drivers
implement `DslWan.get_dsl_state` on five of the eight families, so the tier
rows M44 and M50 land.

**2026-12-13 — rows placed by the reversible-writes proposal**
(`docs/proposals/2026-12-11-reversible-writes.md`, "Release and migration",
*Placement against the core threshold*; condition C1 of its reviews). Rows
M96–M112 carry the placements of that table: the key form of
`remove_static_route` (a changed member), `remove_forwarding`,
`get_bgp_router_id`, the configured BGP router ID pair and
`get_ospf_router_id` are core, each reaching every trigger family; every
other new member is a documented per-method unsupported case, below the
core threshold (every trigger family and 5 of 8 router families), with its
`GAPS.md` entry (2026-12-13), and none becomes a tier. A member counts on a
family where the family implements it on a setting the device holds; a read
that returns `None` because the family holds no such setting, and a
refusal, do not count. The rows of the members the proposal changes (M2,
M4, M16, M19, M26, M33, M34, M36, M53, M62, M66, M70, M71, M78 and M88)
name the item in their Outcome; their placement stays `core`.
Row M113 (the bound list of an access-list binding, P13, detachable from the
rest of the proposal) is core: 6 of 8 router families hold a list object a
binding names, every trigger family among them; the 2 rule-block families
refuse both members, each a documented per-method unsupported case with its
`GAPS.md` entry.

**2026-12-14 — the counts as built.** The router reference drivers implement
every new and changed member before the `feat!:` PR, and the counts of rows
M98, M101, M103, M106, M108, M109 and M112 are those they implement, where
the proposal's table counted fewer: the interface-service pair 2 of 8 (1 of
3 trigger families), the zone firewall switch pair 2 of 8 (2 of 3), the
running BGP router ID 7 of 8, the running OSPF router ID 8 of 8 (on 1 the
running ID of an OSPFv3 process is refused per value until a page shows its
output), the remote-login pair 3 of 8 (2 of 3), the server-order pair 4 of 8
(1 of 3; on 3 one order per protocol, on 1 a single list for the one
protocol it holds) and the 1:1-uplink pair 2 of 8 (1 of 3). No member
crosses the core threshold in either direction: every placement stands.
The other rows' counts are as built.

**2026-12-17 — the group removal.** A device check on 1 router family,
whose pages show a removal for each setting of a redundancy group but none
for the group, showed that removing each held setting of a group with its
own removal form removes the group, and that one removal form naming the
group removes it whole (observed with the interface administratively down);
that family implements `GatewayRedundancy.remove_group`. Row M99 counts 7
of 8 router families and 2 of 3 trigger families (6 of 8 and 1 of 3
before); the family that still refuses is a trigger family, so the member
stays below the core threshold and its placement stands. By the
maintainer's decision of the same date, on a family that refuses
`remove_group`, `set_group` refuses to create a group (`NotSupportedError`,
nothing sent), and a write onto a group the device already holds stays
allowed; the refusal lifts per family with that of `remove_group`. No
family can then create a group that no member removes (`GAPS.md`, the
2026-12-13 refusals entry; the proposal's note of 2026-12-17 on P4).

**2026-12-17 — rows placed by the static-route base fields proposal**
(`docs/proposals/2026-12-17-static-route-base-fields.md`, "Release and
migration"; conditions C1 to C3 of its round-1 review). Rows M114 and M115 are the
two defaulted fields of `StaticRoute` after `distance`. `tag` is core: the
numeric route tag is held on 6 of 8 router families, every trigger family
among them; the other 2 read `None` and refuse a tag per value. `enabled` is
read on 8 of 8, `True` a fixed value on the 4 families whose entry has no
switch; the value `False` is held on 4 of 8 router families and on no
trigger family, and is a documented per-value unsupported case on the other
4. A field of a core record cannot be a tier, and its default is a true
statement on the families without the setting, so neither row becomes one.

**2026-12-20 — rows placed by the own-state proposal**
(`docs/proposals/2026-12-18-own-state-per-object.md`; its `feat!:` PR, PR #132). Every item the
managed router composes gives each of the 8 router families the object's own state: the entry of a
static route (P2), a routed interface and its service (P3), the overlay participation and its
default-route entry (P4), a BGP neighbour's two switches (P6), an OSPF interface statement and area
(P7), a redundancy group (P8), a probe and a flow export (P9), an access-list rule (P10), a zone
and a pair (P11), a NAT entry (P12), a shaping rule (P13), a DHCP server or relay (P14), a syslog
destination, an NTP server and the client's own switch, a RADIUS or TACACS+ server and an SNMP
community (P15), a port's own setting (P16) and a connection's (P17, which reads `None` on the
router until a driver's sources show a setting of the session's own). The manifest rows of the
changed members keep their placement: each state field is a defaulted field of a record that the
earlier rows placed, read on 8 of 8 families, `True` a fixed value and `False` a documented
per-value unsupported case where the family has no switch, so no row becomes a tier and no row's
Outcome changes beyond the amendment note. The prerequisite refusals that rows M53, M98, M101,
M102, M107, M111 and M112 recorded are withdrawn by the proposal (P1, P3, P11, P12, P14, P15): a
write is sent whatever the state of a setting it depends on and the device's refusal is a rejection
error; those rows say so in their Outcome column. Two members new in this cycle get rows: M116,
`PortLink.set_port_enabled`, which all 8 router families implement (6 page-cited, 2 driver-cited),
core; and M117, the NTP client's switch pair `NtpConfig.get_ntp_enabled` and `set_ntp_enabled`,
implemented on 6 of the 8 and on 1 of the 3 trigger families, below the core threshold: a
documented per-method unsupported case on the 2 trigger families whose cited pages neither show the
switch nor establish its absence (`GAPS.md`, 2026-12-20; a device check settles it). The `INIT`
state of a redundancy group is operational only, and the verdict of a probe that does not run is
`NO_RESULT`, not `PENDING` (the delta of 2026-12-05 below says `PENDING`, which stands there as
history). The administrative stop of a BGP session (`admin_stopped`) stays an operational report;
`admin_stopped_basis`, named in the section of 2026-12-07, is not shipped. Round 2 of the proposal
(2026-12-22) leaves no state field read-only: `PacketFilter.set_rule_enabled`,
`FirewallZones.set_zone_enabled` and the keyword `enabled` of `FirewallZones.set_forwarding` write
the states P11 adds, each placed as its field is (a write on the families that hold the switch,
`False` a documented per-value unsupported case elsewhere), so no row is added and no Outcome
changes; it also withdraws the last two refusals over another object's state, that of
`InterfaceDhcp.set_interface_dhcp` for an interface in another routing instance (P14) and that of
`OperatorLogin.set_login_order` while a remote-login line does not use the login order (P15), and
`OperatorLogin.set_aaa_model_enabled(False)` is refused only where switching back on is documented
as unsupported, the member's own undo. A probe's `enabled` means held scheduled to run, starting
now (P9); round 3 (2026-12-22) adds that a probe whose schedule holds a start time or a trigger
other than "now", which the field cannot state, makes `get_probe` and `list_probes` raise naming it
and `set_probe` of that name refused per value, by configuration, whatever the time or the trigger;
the schedule settings are a proposal of their own before this release, after which such a probe is
reported and the raise goes (done on 2026-12-26: `ProbeConfig.schedule`, the delta of 2026-12-26 at
the end). A delay after the probe or the device starts is not a start time and is not reported; a
delay held as the start itself is one (the proposal's Design delta of 2026-12-25, (c)). An access
list's closing element that is on is returned where the lists the binding holds have no other rule,
so that a binding that denies everything does not read as one without a filter (the same delta,
(d), in place of P10's strip). Counts rest on the reference corpus; the proposal's device checks
stay open, each with the behaviour it states until it is made.

## Review record

- **2026-08-20 to 2026-09-07 — exploration before the track existed.** Five
  revisions on branch `explore/managed-router-archetype` (the three-family
  context, the appliance-overlap review, the two-level review, management mode
  removed from the shape argument, definition by published operations). That
  branch becomes `archetype/<slug>` after this charter merges; its history is
  summarised here and carried into the design's record.
- **2026-09-27 — chartered under the archetype track.** VRP8 out; the OneOS6
  generation is the floor; the family list above is proposed for
  ratification by this charter's review.
- **2026-09-27 — charter review, round 1: approve with conditions (C1–C8).**
  Applied in round 2: C1 capture argued as reopening the SPLITS 2026-06-15
  placement for the device vantage only, and the appliance citation
  corrected; C2 the switch and CPE boundaries argued on their mandatory
  members; C3 competitor version lines pinned; C4 the Cradlepoint / Peplink /
  Versa exclusion replaced by "not reviewed", without a claim about their
  operations; C5 capture and the zone firewall carried on family evidence, not
  on demand; C6 physical interface parameters kept only in the deferred list;
  C7 wired access-session reset added to the routing levers; C8 public sources
  for the trigger version lines added.
- **2026-09-27 — charter review, round 2: approve with conditions (C1–C6);
  charter merged (#62), family list ratified.** Applied as the first commit of
  the exploration branch: C1 the Cisco capture source is the Embedded Packet
  Capture Configuration Guide; C2 the switch under-specification restated
  (`switch_qos` classifies and marks but has no queueing, shaping or per-class
  counters); C3 the no-tier-or-extension argument added for the Linux twin;
  C4 FortiOS kept for its shared column with the appliance review, PAN-OS
  moved to "not reviewed"; C5 MTU and header transparency, and control-plane
  protection, placed in the deferred list; C6 time synchronisation kept in
  the class list only, and operator authentication (class) split from
  command authorisation and accounting (deferred) deliberately.
- **2026-09-28 — design review, round 1: request changes (C1–C15, seven
  blocking).** Applied in round 2:
  - C1 family names removed from the `ManagedRouterDevice` and
    `SecuredRouterDevice` docstrings, which cite this record instead.
  - C2 the per-VRF field takes the shape `GAPS.md` 2026-06-14 pre-designed
    (`RouteEntry.vrf: str | None = None`), and what the read means while
    `RoutedInterfaces` is global-table-scoped is stated (§6, M21, M42).
  - C3 the running version moves to `DeviceInfo.firmware_version` (M30).
  - C4 the IOS-XE management-access cell re-cited to the service-level ACLs
    and the hardening guide, and the row restated as an ordered filter on
    traffic to the device (§2, §10).
  - C5 the Comware capture citation replaced; FortiOS capture confirmed ✓
    (the packet capture tool saves a PCAP file); one count, 6 ✓ + 2 ◐, in §2,
    §5 and §6.
  - C6 the stale ² legend removed; the path-steering and security-bundle
    competitor cells cited; SR OS security bundles ✗ → ◐ (Application
    Assurance) and Comware ◐ → ✓ (licensed IPS and URL filtering); the SR OS
    DHCP-client and ACL cells and the IOS-XE UTD and DMVPN cells cited, the
    last *(existence)*.
  - C7 §9 states the rule: every ◐ and ✗ cell, every OneOS6 ◐¹ among them, is
    a stage-4 verification item; §2 says how a ◐¹ counts.
  - C8 the pushed-capture case recorded (SR OS, Comware's URL form).
  - C9 the AAA-server registry stays single on `RadiusClient`, renamed
    `AaaClient`, with TACACS+ as a protocol value (M33–M35); operator login
    policy is the new `OperatorLogin`, a consumer of the registry by name
    (M36).
  - C10 source restriction is the ACL's `management` binding (M6);
    `ManagementAccess` is withdrawn (M27 declined) and its residue named.
  - C11 uptime is `DeviceManagement.get_seconds_uptime`, shared through the
    split base `DeviceHealth` (M31, M32); `get_uptime_s` dropped.
  - C12 the OneOS6 capture cell does not decide the core placement of
    capture, argued in §6; the cell itself is a stage-4 verification item.
  - C13 the `PcapCapture` methods de-branded as an `extend` (M37).
  - C14 M20 no longer contradicts M25, and the `BgpWhiteBox` `LEVELS.md` entry
    is written out (§7, M38); M19 and the SNMP placement agree; M39–M41
    record the three deferrals.
  - C15 every row carries its round-1 outcome.
- **2026-09-28 — design review, round 2: approve with conditions (R2 C1–C13,
  none blocking). Status moved to `accepted for verification`.** Applied:
  - R2 C1 the last vendor product term removed from a tier docstring.
  - R2 C2 five §5/§6 counts brought into line with §2 (path steering, where
    SR OS is ◐, not ✗; configured probing; cellular; xDSL; switching).
  - R2 C3 the ◐¹ legend restated; §10 names which OneOS6 ◐¹ cells a feature
    line claims and which are unverified assumptions.
  - R2 C4 admin-state precedence where a routed interface has a switch-port
    counterpart (§6 Interface admin, M3).
  - R2 C5 the four tier capabilities carry their own rung (M43–M46).
  - R2 C6 the rejected rung-2 MTU candidate named in the ladder row.
  - R2 C7 the ◐¹ rule stated once for the OneOS6 column: every member stays
    core as a per-method unsupported case on a single ✗, except interface
    admin, whose ✗ is a charter question (§2).
  - R2 C8 the SNMP part of the NTP/syslog/SNMP row marked deferred.
  - R2 C9 the FHRP reuse scoped to configuration; the operational read
    deferred (M47) and the forced failover a white-box candidate (§7).
  - R2 C10 `ConfigOwnership` adopted with the reason recorded (§8, M49)
    (maintainer decision).
  - R2 C11 `PacketFilterAcl` renamed `AccessLists` (maintainer decision; M6,
    M48).
  - R2 C12 `-ization` in `OperatorLogin`'s method names.
  - R2 C13 M37 kept as `extend` and argued against M29 and M35 (§6 On-box
    packet capture): a protocol method rename alone adds a member (#65);
    M29 and M35 ride their protocols' `extend` rows. Status and the PR body
    refreshed.
- **2026-09-28 — stage 4 finding: a read for the image writes.** The new
  design question 8 (*every write verifiable*, PR #68) found `stage_image`,
  `activate_image` and `rollback_image` without a read. Maintainer
  decision: `DeviceLifecycle.list_images()` with the `SoftwareImage` model,
  in M26 (§6, §9, §11 question 8).
- **2026-09-29 — stage 4: reference drivers. Status moved to `verified`.**
  Eight reference drivers, one per ratified family, live in the private
  reference corpus, written against the core code on this PR; coverage and
  §2 agreement are green at corpus commit 2d2708e, and the corpus agreement
  test follows the corrected §2 of this revision. A final whole-branch
  review tightened the ACL reads across the families: a rule now counts
  only in the exact form the driver writes it, in each address family;
  inactive entries and foreign entries ahead read fail-open. IOS-XE, Junos
  and SR OS now write the explicit closing element, and Junos's pending
  software install is kept in a device-held marker; coverage and §2
  agreement stay green at corpus commit 92dbe7a. Maintainer decisions: the
  ACL contract confirmed; the four zone-firewall cells ◐; SR OS wired
  access-session reset ✗, kept core by the single-family ✗ rule; the OneOS6
  column graded from the public *OneOS6 Data Book*, Edition 17.1 (OneOS6
  6.13). Findings folded in:
  - §2, 40 cells corrected: the 38 the drivers' evidence contradicts, and
    two OneOS6 cells graded from the Data Book beyond them. Zone firewall ◐ on IOS-XE, VRP, Comware and
    FortiOS (zones hold interfaces; no per-zone forward default; no reject),
    with reasons restated on OneOS6 and RouterOS (interface lists): 1 ✓ +
    6 ◐ + 1 ✗. SR OS ✗ for NAT, zone firewall, DHCP client and wired
    access-session reset, and its IPsec reason restated (static tunnels,
    state read only). FortiOS DHCP client ◐ (no release) and its command
    authorisation reason corrected (TACACS+ accounting is published; the
    profile is returned at login). RouterOS operator authentication and
    command authorisation ◐ (RADIUS only, local database first, group at
    login, login/logout accounting) and its capture label (PCAPNG from
    7.20). Twenty-five OneOS6 cells graded from the Data Book: all nineteen
    ◐¹ settled (sixteen ✓, three ◐ with the limit named, none ✗), OSPFv3
    present, the zone-firewall reason restated, the dynamic overlay ✗ → ◐
    (NHRP shortcut), and path steering, the SNMP agent and management-plane
    posture ✓; the two beyond the drivers' list are cellular radio state and
    posture. Counts brought into line in §2, §4, §5 and §6.
  - §1, §10, §11: the OneOS6 floor is 6.13; capture exported as `.pcap`;
    the Data Book added to the sources with per-cell citations, the 2017 REST
    claim marked as absent from it; voice the one ¹ left; FortiOS, RouterOS,
    SR OS, VRP, Comware and IOS-XE sources for the corrected cells; 7705 SAR
    Gen 2 recorded as unverifiable; questions 2 and 3 resolved, 4 answered
    in part, 8 qualified.
  - §6: the ACL contract stated (and in the `AccessLists` docstring, M6);
    the zone-firewall limits per family; NAT admission belongs to the ACL or
    zone firewall, SR OS ✗, unnamed and global NAT entries; management
    filtering per service on OneOS6 and the whole-device forms closing IPv6;
    the overlay present on all three trigger families, with path-metric,
    exclusion and hub notes; one-shot reachability per member (ICMP 8, TCP 7,
    UDP 5); capture 7 ✓ + 1 ◐ with per-family limits; the `OperatorLogin`,
    `AaaClient`, `DhcpClient` and image-lifecycle findings per family.
  - §8: licence-scoped OneOS6 features; OSPFv3 on all eight; a CLI list
    replace is not atomic, and import latency; the transport bullet
    corrected (OneOS6 NETCONF with no REST API; FortiOS REST plus CLI levers;
    RouterOS REST plus SFTP); SR OS services enabled with their interfaces;
    single-filter-slot families; unnamespaced zone names; and the lossy
    mappings, every one the reference drivers record (272), plus the IOS-XE
    ACL rebuild window found in review.
  - §7 and `LEVELS.md`: the seeded `BgpWhiteBox` entry (M38) no longer
    claims an operator hard reset on every family (OneOS6 publishes soft
    resets only).
- **2026-09-29 — maintainer review of the device classes.** The recurring
  classes of §1 checked against the tiers. The access-WAN tier (M12) split
  into three — `CellularRouterDevice` (M12), `DslRouterDevice` (M50) and
  `PppRouterDevice` (M51) — because LTE without xDSL, xDSL without LTE and
  PPPoE over fibre all recur. A lean base for the carrier / aggregation
  class (M52) is deferred: its branch-service refusals stay per method,
  the extraction stays additive, and it waits on the per-family research
  of §11 question 9.
- **2026-10-06 — design question 8, failure outcomes: met.** The half of
  question 8 added after the image-writes finding above: every multi-step
  state write states the as-found state in its own docstring. The
  device-wide operations (`reset`, `factory_reset`, `import_configuration`)
  state the failure outcome of their kind once, in the lever class
  (`DeviceLifecycle`): they act, raise on a failure and never undo, and
  restoring is the caller's (export, then import again). §8 "Failure
  outcomes" carries the rule with the activation step per family, §8 "Undo
  policy" what a write does when its as-found state cannot be read, and §9
  "Verified writes" what the levers confirm. The image writes carry known
  deviations from their as-found sentence, listed per family in §8 "Lossy
  mappings" as failure outcomes. The lever half is met with one
  narrowing: the routing-peer reset and the DHCP renew now rest on the
  device's acknowledgement, since no read of the capability shows their
  effect (`GAPS.md`, "`BgpPeerStatus` has no flap or uptime observation").
- **2026-10-16 — write outcome: a write promises its acknowledgement.** The
  rule the public READMEs adopted on 2026-10-16 (docs PRs #88, #89 and #91;
  the released docstrings in PRs #90 and #92) replaces the 2026-10-06 one: a
  driver reads nothing back after a write and puts nothing back on a failure
  path. This design was brought onto that `main`. The 29 multi-step state
  writes this archetype adds, beside the five released ones, now say "A
  write rejected at any step raises naming the step; the driver puts nothing
  back. The state is then the as-found … where the family commits
  atomically, otherwise the steps applied before the rejection."
  `DeviceLifecycle` states that no member undoes; `import_configuration`
  returns on the device's acknowledgement, puts nothing back before its
  activation step (a next-start setting is no longer set back: the failure-outcome
  decision of 2026-10-06 narrowed by the maintainer on 2026-10-16) and keeps what the
  device took at or after it. What a device changes on a write was mined
  from the reference drivers' read-backs before they go (corpus `477712b`):
  a normalisation all or most of the eight families make is one neutral
  sentence on the member (the order BGP, OSPF, LAG, NTP, syslog, zone and NAT
  reads report; a disabled BGP or OSPF process; OSPF area IDs, areas and the
  chosen router ID; syslog roles; a reserved range's comment; an MTU at the
  device default; hubs outside the spoke role; the export after an import),
  while the driver's own write shaping and a one- or two-family
  normalisation are lines of the family lists in §8 "Lossy mappings". §8
  "Config-transaction semantics" now reads acknowledge, do not verify; §8
  "Failure outcomes" carries the rule and the outcome per family
  (immediate-apply: the steps applied before stay; Junos and SR OS: as found
  through the commit; FortiOS and RouterOS: the requests sent before stay)
  with the four deviating members (`activate_image` and `rollback_image` on
  Junos and SR OS); §8 "Undo policy" is withdrawn (its REST "not found" read
  rule moves to the transport bullet), and the family lines that described a
  put-back or a failed read-back's restore are gone, or restated as what the
  failure leaves. §9 "Verified writes" is now "Write outcome", in the public
  README's words; the pair list and the levers stand, since question 8's
  shape rule still holds.
- **2026-10-18 — method grain (design question 11): four iterations on
  prototypes, converged at the cap; ruled by the maintainer.** Each
  iteration analysed the shape, prototyped its candidates outside this
  design, and verified them on the eight families:

  | iteration | candidates | atomicity rows | verification rows |
  | --- | --- | --- | --- |
  | 0 | 35 | 228 | 424 |
  | 1 | 38 | 158 | 80 |
  | 2 | 42 | 71 | 72 |
  | 3 (the cap) | 42 | 20 | none |

  A review of the assembled package (2026-10-17) returned approve with eight
  conditions, all applied before the gate: `add_server` kept as the coarser
  member the split members define; `add_zone` typed `DefaultAction`; no
  mechanism resting on an unopened vendor section (the IOS-XE sections are
  quoted in §8, and where a section does not state what a mechanism needs
  the window is a `lossy:` line); the derived inputs either split through
  rung 5 or left open with a trigger; the capture-path cleanup corrections
  landing with publication; the `rollback_image` retirement resting on a
  stated choice rule checked per family; the `L3Switch` answer recorded in M3's
  `SPLITS.md` entry; the overlay tunnel ownership written in §6 and
  `SPLITS.md`.

  The gate (maintainer, 2026-10-18) ruled on 55 rows (the 39 writes, the 11
  levers, `rollback_image`, two reads and two declined candidates) and on
  twelve questions, and added one ruling of its own, the router-portable
  zone value set (§6, §11 question 11), whose output default the final
  review narrowed to `accept` (FortiOS refuses an output `drop`). Outcome (§6 "Method grain", §11
  questions 10–13, §12 M53–M72):
  - `FirewallZones.add_zone` added and core, with `create_zone` deprecated;
  - `AaaClient.register_server` recorded below the core threshold, kept
    local;
  - `DeviceLifecycle.import_configuration` returning at its activation
    step's acknowledgement; `rollback_image` kept whole, because the
    reference drivers showed that no family-neutral choice rule reproduces
    it (its retirement condition failed);
  - `[LOCAL_ACCOUNTS]` the one encoding of local-only;
  - the DHCP pool explicit input through rung 5;
  - per-family refusals on eight members;
  - the record-shaped writes confirmed whole, each stating its failure
    outcome, which answers the PR #93 carry;
  - the remaining windows as `lossy:` lines (§8).

  Finding (maintainer, 2026-10-17): atomicity is decided at three levels
  (shape, driver, family), and an in-flight window is not a shape defect
  until the driver level is exhausted. A later public `docs:` change states
  it in the question set's explainer; the two exits of `testoperations`'
  `capture_shared_window` that did not stop the capture (a later start
  raising, a stop raising) were recorded as a public follow-up and are fixed
  on this design's `archetype:` PR (verification review condition,
  2026-12-02): every started capture is stopped on every exit. The corpus
  promotion then aligned the eight family sections of
  §8 with the reference drivers (2026-10-18).
- **2026-12-01 — the CPE gateway design merged in; identity, health and
  lifecycle as published.** The CPE gateway design had landed `DeviceInfo`
  (six properties, the running version as `software_version`), `DeviceHealth`
  (six reads), `DeviceLifecycle.upgrade_firmware(image: ImageSource)` and the
  `bytes` configuration archive before this design. The router composes them
  as published: M29–M32 are superseded by that design's rows, and M26, M28 and
  M65 are restated on the published members. Two maintainer rulings:
  - `DeviceLifecycle` is one protocol holding both image shapes:
    `upgrade_firmware` and the staged members `list_images`,
    `stage_image(image: ImageSource) -> str`, `activate_image` and
    `rollback_image`. A router driver realises `upgrade_firmware` as its own
    `stage_image`, `activate_image` and `reset`, in that order (M73); a CPE
    gateway driver implements the staged members (five from 2027-01-01, with
    `commit_image`) where its family publishes staged images and raises `NotSupportedError` from them where it
    publishes none.
  - The configuration transfer is `export_configuration() -> bytes` and
    `import_configuration(archive: bytes, replace: bool = True)`; a CPE gateway
    family refuses `replace=False` per value.

  `SPLITS.md` records the extension (2026-12-01). The sync-state read and the
  DHCP pool bounds, which the same merge brought, are composed as published
  (M74, M75).
- **2026-12-01 — verification after the merge with `main`: the eight
  families conformant.** The eight reference drivers follow the merged
  contract (reference corpus commit `406df8e`) and are conformant.
  The regenerated reference matrix holds 117 members (107 before:
  `DeviceInfo.firmware_version` gone; the five further `DeviceInfo`
  properties, the four `DeviceHealth` reads, `DeviceLifecycle.upgrade_firmware`
  and `NtpConfig.get_sync_state` added) and 844 ✓ and 84 ✗ cells (774 and 74
  before; the eight boundary-fact cells unchanged). The ten new ✗ cells are
  `DeviceInfo.manufacturer` on IOS-XE, OneOS6, Junos OS, SR OS and FortiOS
  and `DeviceHealth.read_running_processes` on VRP, OneOS6, SR OS, FortiOS
  and RouterOS. Folded back in place:
  - §8: the outcome the eight share on identity, health, lifecycle, sync
    state and pool bounds, and 47 family lines: what each family prints,
    refuses and infers; the SHA-256 check after the transfer on Junos OS, VRP
    and Comware, and the per-value refusal of a checksum on the other five;
    the pool range written on seven families and refused per value on
    IOS-XE; FortiOS's uptime, processor and memory figures read over the CLI
    at whole-minute uptime resolution, a REST uptime field that a vendor
    staff reply contradicts no longer read.
  - §2: no cell changed. The new ✗ cells are per-method refusals inside rows
    that stay ✓ (no row grades identity fields or a process list), and the
    IOS-XE pool-bound refusal is per value inside its DHCP-server ✓.
  - §12: M74 and M75 accepted, since they compose members published with the
    CPE gateway design and all eight drivers implement or refuse them with
    sources; the Mechanism of M57–M62, M65, M66 and M69–M72 set to its
    placement-ladder rung, no row's decision changed; the CPE gateway design's
    rows cited exactly (M18, M19, M14–M16).
  - The CPE gateway design's M21 and its §6 overturn passage record that the
    staged pair's trigger fired with this design's M26.

  Status stays `verified`.
- **2026-12-02 — verification review folded.** The verification review ran
  on this PR's head `45a2a55` against reference corpus commit `1fbca48`, the
  pin to that head (`conformance`: 32 of 32 families across the four
  archetypes); `406df8e`, named above, is its ancestor, and the commits
  between them send secret-bearing lines elided in every error text on the
  router set, implement the staged image members on the one gateway family
  that publishes staged images, and share one upgrade-step helper. Both legs:
  approve with conditions.
  - Code leg, C1: the *Breaking for driver authors* entry for
    `AaaClient.add_server` states the whole duty (`port: int | None = None`,
    `None` resolved to the protocol's default port, the resolved port read
    back). Notes: code N1, the `add_server` and `update_server` docstrings
    say what a protocol change does to the held ports and that an accounting
    port for an entry that is TACACS+ after the call is a caller error; N4, the
    released decoder argument text single-quotes the display filter (it sent
    `-Y "…"`, it sends `-Y '…'`), so a shell reads any filter back as written.
  - Archetype leg, C1: the reference matrix graded
    `TrafficShaping.get_global_client_bandwidth` ✓ on the eight families,
    where it refuses on all eight; each driver's deprecated reader now states
    its own refusal. The matrix holds 117 members and 836 ✓ and 92 ✗ cells
    (844 and 84 in the entry above; the eight boundary-fact cells unchanged).
    C2: `SoftwareImage` is a frozen record. C3: row M93 for the
    `testoperations.pcap_capture` parameters and their deprecations, which the
    changelog cited M37 for. C4: `capture_shared_window` stops every capture
    it started when a later start raises and attempts every stop when one
    raises (row M94; the 2026-10-18 follow-up above is closed). Notes: N2,
    this entry; N5, §9 says what the test observes after a lever; N7, the
    `rollback_image` and `list_images` docstrings say the case with no
    activation pending is per family, and the CPE gateway design records its
    column (its entry of this date). Left with the maintainer: archetype
    N1, N6 and N8 (vendor pages the review could not open).
  - The reference drivers follow the clarified `AaaClient` sentences on the
    eight router families and on the switch set (reference corpus commit
    `dc42f7e`); the pin to this PR's new head follows it on the companion
    branch.

  No manifest Outcome or placement changes other than the added rows (M93,
  M94 and, below, M95). Status stays `verified`.

  The refreshed review on `de7f75e` approved on both legs with no
  conditions; its notes are folded here, together with the documentation
  spot-check the first review's archetype notes N1, N6 and N8 asked for.
  - Code N1 (refreshed review): the `update_server` docstring states that on a
    family where an update rewrites the entry (a protocol change; on some
    families any change), the family carries the held secret into the
    rewritten entry where it can and refuses per value an update given without
    the secret where it cannot; the changelog duty says the same. A family
    carries the secret where its sources document the printed encrypted form
    and an input form for it, or where the input form is undocumented but
    configurations carry that form as standard practice and the family commits
    once (Junos OS, the input form unverified); where a source contradicts the
    carry, or half of it is undocumented and the rewrite is not atomic, the
    driver refuses per value. A protocol change without the secret is refused
    on VRP in both directions (its manual says a cipher text set for one
    feature is not used by another), on FortiOS in both directions (the REST
    path was read as documenting neither the read form nor its write-back;
    superseded by the third review, below: FortiOS now carries the secret read
    in plain), on IOS-XE from a held TACACS+ entry and on Comware from a held
    RADIUS entry (the new scheme needs an authorization key the held one never
    carried). Junos OS and SR OS rewrite the group on every update and refuse
    any update without the secret when the held secret is not printed in the
    form they carry (on Junos OS, every update on a unit with a master
    password for configuration encryption); OneOS6 refuses a changed address,
    port or protocol without the secret when the held key cannot be read.
    IOS-XE from a held RADIUS entry, Comware from a held HWTACACS entry,
    OneOS6, Junos OS and SR OS carry the held secret in the form their
    configuration read prints. Row M95 and the §8 lines of the six families
    concerned record it; Junos OS and SR OS gained their `update_server` line
    in this fold. An earlier draft of this entry had VRP carrying the secret
    and the lists at 495 lines; neither was published, and both are superseded
    by this paragraph.
  - On a protocol change IOS-XE, VRP and Comware write the other protocol's
    entry before removing the held one. Their *failure outcome* lines state
    what a rejected step leaves: the held entry after a rejected first line;
    the new entry as far as written, possibly without its key, beside the
    held one after a rejected later line; both after a rejected removal. The
    name is then listed twice, the complete entry first, and removing the
    server removes both. A device that refuses one name for both objects
    rejects the first line, and the change never succeeds there (§6
    `AaaClient`). OneOS6, with one definition per host and protocol, removes
    the held definition first on a changed port or protocol, an L3 window
    with its `lossy:` line.
  - Code N2 (refreshed review): `capture_shared_window` shows a failed start
    once, as the cause of the interrupt that outranks it, not also as a note
    (row M94). Archetype N1 (refreshed review): the Junos OS port resolution
    on a protocol change is stated as contract behaviour, not a loss; the
    line leaves the seven family lists in §8 that carried it.
  - Two reference-driver defects were found while folding and fixed in the
    drivers before this record was written. First, the reason for the
    refusals: the drivers had refused a protocol change without the secret
    on five families because the held secret "cannot be reused", which the
    cited pages contradict (they document an encrypted input form). They
    now carry the held secret on the terms above, refuse per value where a
    held key is absent or unread (it had been dropped silently), and refuse
    on VRP after all, whose manual contradicts the carry. Second, the IOS-XE
    access-list edit: the IPv4 edit
    described at the approved head re-entered kept entries at new numbers
    after a resequence and then removed their old numbers; the IPv4 guide
    says an entry identical to a held one but for its number changes
    nothing, so the device ignored the re-entry and the removal deleted the
    kept entry. The edit now never sends a kept entry again: it adds new
    entries at free numbers between their neighbours', removes dropped
    entries by number, resequences an IPv4 list only where no number is
    free, and rebuilds the list in the eight recorded cases (§6
    `AccessLists`, §8). The FortiOS driver's deprecated `start_tcpdump` now
    raises `ValueError` for an `additional_filters` expression or a
    non-integer port, which the capture entry has no field for; that is a
    reference-driver behaviour, recorded here and in §8, not a contract
    change.
  - The spot-check, by what it read. SR OS: the classic-CLI capture
    procedure is confirmed against the OAM and Diagnostics Guide (24.10
    §2.1.3.4 "PCAP", 25.7 "Capturing mirrored packets"; the guide says the <!-- neutrality: allow -->
    procedure applies to the classic CLI only); the MD-CLI forms the driver
    writes (`admin-state`, `mirror-source … ingress | egress`), transfer
    over TFTP (the Classic CLI Command Reference) and the `//` engine switch
    (MD-CLI User Guide §6.1) were not opened. IOS-XE: the `sequence`
    keyword on IPv6 `permit` and `deny` was read in the Cisco IOS IPv6
    Configuration Guide of the 15.2S train, which states no placement,
    removal or resequence by it; the IOS XE 17.x guide and the IPv6 Command
    Reference pages `permit (IPv6)` and `deny (IPv6)` were not opened. The
    IPv6 edit therefore rests on a reading (§6 "IOS-XE IPv6 reading"), and
    the rebuild cases stay L3 windows with their `lossy:` lines; no window
    changed level. FortiOS: the capture is reworked to the sequence the
    fortinet.fortios Ansible collection documentation records (an entry
    created, then started, stopped, downloaded, cleared and removed by its
    id) and to the CLI Reference's `config firewall sniffer`; that the
    Monitor's "packet capture entry" is that table's entry is inferred, the
    replies are unverified, and the vendor's REST API reference was not
    opened. The §8 line on capture rows whose id cannot be read is dropped,
    since no driver read stands behind it. VRP and OneOS6: the VRP capture
    reference and the *OneOS6 Data Book* capture section were not opened.
    The IOS XE 17.x pages, the IPv6 Command Reference, the FortiOS REST API
    reference, the SR OS MD-CLI and Classic CLI references, the VRP capture
    reference and the Data Book section stay with the maintainer.
  - A last sync with the reference drivers added the IOS-XE edit's per-line
    guarantee (after every line a packet meets the held or the new verdict,
    and a list is never empty; where it would be, the list is rebuilt), the
    eight recorded rebuild reasons in place of six, a planned IPv4
    resequence always sent, and the IPv4 reload as a `lossy:` line; the reads
    after a rejected protocol change on IOS-XE, VRP and Comware (the name
    read twice, the complete entry first, an exception to one entry per name
    that the `update_server` failure-outcome paragraph now states); and the
    FortiOS read with `rm_pcap`, which removes the capture after a failed
    download or decode too. A final sync ordered a doubled name's reads
    complete entry, then the one that prints an address, then RADIUS, with
    the case it cannot cover stated (a held entry keyed where the read does
    not show it); recorded the FortiOS delete-first window on a protocol
    change and the result a refused clear or removal costs after a good
    decode; and noted that the IOS-XE empty-list rebuild also fires in a few
    cases where an in-place order exists.
  - The §8 lists now hold 507 lines (IOS-XE 61, VRP 62, OneOS6 78, Junos OS
    62, SR OS 52, Comware 67, FortiOS 69, RouterOS 56) and 17 failure
    outcomes, counted by script. No grade, manifest Outcome or placement
    changes beyond the text of row M95; Status stays `verified`.
  - The reference drivers as this entry describes them are at reference
    corpus commit `8e60816`; the pin to this PR's new head follows it on the
    companion branch.

  The third review ran on `ffc3ced` against the companion branch's pin
  commit `c0ad43d` (its parent is `8e60816`). Code leg: approve, with notes
  N1 and N2. Archetype leg: approve with conditions C1–C3, with notes N1
  and N2. Folded:
  - Archetype C1: the Fortinet Community tip the FortiOS `update_server`
    line cited documents a plain-text read of the held secret
    (`?plain-text-password=1` on `/api/v2/cmdb/user/radius/<name>` and
    `…/user/tacacs+/<name>`), so the refusal's stated reason did not hold.
    The driver now reads the held secret in plain and writes it into the
    new entry, and refuses per value, before any write, only where that read
    is refused or gives no plain value; the reply's field names and any
    prerequisite of the read are unverified, and the delete-first window
    stays (§6 `AaaClient`, §8 FortiOS, row M95 and its paragraph). The
    families that refuse outright are now VRP in both directions, IOS-XE
    from a held TACACS+ entry and Comware from a held RADIUS entry;
    RouterOS refuses TACACS+ whole.
  - Archetype C2: FortiOS `read_capture` with `rm_pcap` stops at the failed
    step: the clear and the removal run only after a good decode, and no
    removal follows a refused clear; a refused download or a failed decode
    leaves the capture for a retry (§6 Limits, §8 FortiOS).
  - Archetype C3: the IOS-XE planner tries four orders of the in-place
    steps, so reason 6 fires only where no order keeps the list non-empty,
    in two shapes (the new list the close alone, dropping a deny-all; the
    close the only held entry, the first new entry a deny-all, no other
    deny added); the "known needless window" is gone (§6 `AccessLists`,
    §8 IOS-XE).
  - Code N1 and archetype N1: the `update_server` failure-outcome
    paragraph now says `get_server` returns the first entry `list_servers`
    lists for a name held in both forms, true on IOS-XE, VRP and Comware
    (the changelog duty says the same). Code N2: the docstring's refusal of
    an update without the secret now says "before any write", as the
    changelog duty does; both sentences are re-pinned by their tests.
  - Archetype N2: the reference drivers of this fold are at reference
    corpus commit `eb4e949`; `8e60816`, named above, is its ancestor
    (through the pin commit `c0ad43d` the review read), and the companion
    branch's next pin commit follows `eb4e949`.

  The §8 lists still hold 507 lines and 17 failure outcomes, counted by
  script. No grade, manifest Outcome or placement changes beyond the text of
  row M95; Status stays `verified`.
- **2026-12-03 — delta: `DeviceInfo` absence and `oui` (harmonisation P1).**
  The harmonisation proposal (`docs/proposals/2026-12-02-harmonisation.md`,
  P1) changes two decisions of this design, which stand above as history: §6
  "Modelling decisions", the `DeviceInfo` paragraph (a property whose field
  the family does not print raises the unsupported case for `manufacturer`
  and `serial_number`), and §8, the identity line of the reference-driver
  outcome (`oui` is `None` on all eight, and nothing is derived from a
  printed MAC address).
  - `manufacturer` and `serial_number` are `str | None`, `None` where the
    family prints no such field, and no member raises for an unprinted field.
    `manufacturer` is read on three families and `None` on five;
    `serial_number` is read on all eight, `None` on one family's devices that
    are not its vendor's own boards.
  - `oui` is the vendor-assigned identifier, six upper-case hexadecimal
    digits, by the source order the `DeviceInfo` docstring states: a
    published OUI field; the address the vendor calls the base, chassis or
    system MAC; or, only on hardware the vendor itself builds, a burned-in
    address the family prints as permanent, marked as inferred; never an
    address an operator or hypervisor can set, and `None` on a virtual
    platform. As a verification outcome, not a rule of the contract, the
    reference drivers report an `oui` from an address only where they
    establish vendor-built hardware (a positive identification, a source
    that exists only on such hardware, or a documented check of the vendor's
    virtual-product names); elsewhere they return `None` (the proposal's
    Design delta (e)).
  - Outcome on the eight families: the base or chassis address on one; an
    inferred burned-in source on five, one of them a factory-written address
    label per slot; `None` on two, for which neither a positive
    identification of the vendor's hardware nor a documented check of its
    virtual-product names was found. The proposal's evidence counted three
    families that print an address their vendor calls base or chassis; its
    Design delta records the outcome.

  No §2 cell, manifest Outcome or placement changes; Status stays `verified`.
- **2026-12-03 — delta: the other harmonisation items, as verified (P2, P5,
  P10 and the rule alignments).** The same proposal and its `feat:` PR change
  further lines of §8, which stand above as history. Each is a verification
  outcome on the eight reference drivers, not a new decision of this design.
  - P10, `DeviceHealth.read_running_processes`: `ProcessInfo.cpu_time` is
    `timedelta | None`, so a process list that carries no CPU time is read,
    each row with `None`. Two of the five families recorded above as refusing
    the member return the list so; three keep refusing. This supersedes those
    two families' "refused" lines, whose reason was a CPU time the family
    prints in no published unit or not at all, the "refused before any I/O
    on" five sentence of the shared outcome and, in the 2026-12-01
    verification entry, the list of ten ✗ cells with its counts: of those
    ten, the five `DeviceInfo.manufacturer` cells return `None` (the delta
    above) and two of the five `read_running_processes` cells return the
    list.
  - P5, `RoutingRead`: `RouteOrigin.RIP` is read on all eight families,
    `ISIS` on six and `AGGREGATE` on three (P5's evidence counted two:
    the third reads an IS-IS summary route as `AGGREGATE`, under P5's
    sentence on the origin a family's cited reference describes that
    way). The eight per-family lines that
    list RIP or IS-IS among the origins "read as UNKNOWN" are superseded for
    those origins; an origin with no member still reads `UNKNOWN`, the loss
    stated.
  - P2, the sentinel fields: `EventLogEntry.hostname` is `""` on the four
    families whose log line carries no host, where the driver gave the
    device's configured host name before; a redundancy group holding several
    virtual addresses reads back with its first, one family's driver aligned
    to it; one family states the loss in its discard counters,
    which it fills from the drops its interface read prints.
    `GatewayRedundancy.set_group` with no virtual address writes a group
    holding none on two families and is refused per value on six.
  - Rule alignments: `DhcpMode.RELAY` with no relay targets is a `ValueError`
    before any request on all eight; `SyslogConfig.set_syslog_servers` refuses a list past the
    family's stated maximum per value, before any request, on the one family
    that states one; `LinkAggregationGroup.name` is the group's description
    on six families and its identifier on the two whose groups carry none
    (the proposal's Design delta (d)); every argument-only check precedes
    any request (the proposal's Design delta (e)).

  No manifest Outcome or placement changes; Status stays `verified`.
- **2026-12-04 — delta: `NtpSyncState.last_sync` removed before the release
  that first ships it.** The §6 and §8 lines on `NtpConfig.get_sync_state`
  that name `last_sync` stand above as history, with one correction. The §8
  reason, that no family prints the time of the last synchronisation, does
  not hold: RFC 5905 §7.3 defines the reference timestamp as the time the
  system clock was last set or corrected, and the NTP status read of at least
  one reviewed family prints it. What holds is that no reference driver fills
  the field, so the record carries status, server and offset. `last_sync` is
  re-added as a defaulted field when a consumer needs it, and the printed
  reference timestamp is the published evidence for that re-addition
  (`packages/testprotocols/GAPS.md`, 2026-12-04, "`NtpSyncState`: the time of
  the last synchronisation"). No §2 cell, manifest Outcome or placement
  changes; Status stays `verified`.
- **2026-12-04 — the triggers of the deferred rows, read against the
  request.** By the maintainer's decision, the triggers of these manifest
  rows are read as met by the approved managed-router request, cited by
  intent id: M12 and M43 (intents I22 and I23); M15 (intent I25); M16
  (intent I24); M19, its SNMP-agent half (intent I17; the interface
  operational-state read keeps its trigger); M39 (intent I3); M40 (intent
  I15); M41 (intent I14); M45 and M51 (intent I2); M47 (intent I9); and the
  `GAPS.md` entry on confirming a BGP peer reset (2026-10-06, "`BgpPeerStatus`
  has no flap or uptime observation"; intent I8). The request asks for the
  outcome each of them waits for, so each waits for its proposal, not for
  demand. xDSL (M44, M50) is read as met too: it rests on the request's
  device-class scope, not on a numbered intent. The manifest rows stand as
  written, and each entry of `packages/testprotocols/GAPS.md` carries the
  trigger as now read. No manifest Outcome or placement changes; Status
  stays `verified`.
- **2026-12-04 — delta: managed-router scope completion (P1 to P20).** The
  managed-router scope proposal (`docs/proposals/2026-12-04-managed-router-scope.md`)
  closes the needs of the approved managed-router request that this design
  left unserved, before the archetype's first release. Dated deltas record
  each change where the body states the earlier decision, which stands as
  history: §2 (the deferred surface placed), §3 (the two deferred
  capabilities), §4 (six core attributes; three tiers, `WanSession` in place
  of `PppSession`), §5 (dispositions), §6 "NAT" (outbound rules and the
  translation read on `NatRules`; one writer of outbound translation),
  "Management-access filtering" (the SNMP source restriction on the
  community), "Reachability" (`ReachabilityProbe` core, no `PathMetrics`; a
  static route may follow a probe), "Flow telemetry" (`FlowExport` core, the
  protocol a field) and the placement table (posture read from the device
  beside the test-host scan), §7 (`SiteToSiteVpnWhiteBox.reset_tunnel`
  seeded; three candidates withdrawn) and §12 (rows M12, M15, M16, M19, M20,
  M39 to M41, M43 to M45, M47, M50 and M51). The per-family lines of §8 stand
  until the reference drivers implement or refuse each member with its cited
  source, which binds the `feat:` PR (review condition C7). Status stays
  `verified`.
- **2026-12-05 — delta: outbound source NAT split in two pairs (P1).** The
  maintainer's decision of 2026-12-05, recorded in the proposal's Design
  delta (2026-12-05): `set_outbound_rules` / `get_outbound_rules` serve a
  device whose outbound source translation is a table of rules, and the new
  `get_uplink_translation` / `set_uplink_translation` over
  `UplinkTranslation` a device whose outbound source translation is a setting
  of each uplink, its `state` a three-way `UplinkTranslationState` or `None`
  where the device does not publish it; a device of the other kind refuses a
  pair whole. Dated
  paragraph in §6 "NAT"; no manifest row changes. Status stays `verified`.
- **2026-12-05 — delta: the OSPF neighbour and BGP peer uptimes carry what
  started their clock (P3, P4).** The maintainer's decision of 2026-12-05,
  recorded in the proposal's Design delta (2026-12-05): devices print these
  up times for different spans, so `OspfNeighborStatus` and `BgpPeerStatus`
  carry `uptime_start: UptimeStart | None = None` beside `uptime_seconds`
  (`ESTABLISHED`, `EARLIER`, `UNSTATED`), set exactly when the time is set,
  in place of one strict meaning that left another span `None`. No manifest
  row changes. Status stays `verified`.
- **2026-12-05 — delta: the VPN peer uptime is defined by the association
  (P10).** The maintainer's decision of 2026-12-05, recorded in the
  proposal's Design delta (2026-12-05): `VpnPeerStatus.uptime_seconds` is
  the up time the family prints for the key-exchange association with the
  peer, whether or not the family offers `reset_tunnel`, and the record
  carries `uptime_start: UptimeStart | None = None` beside it
  (`ESTABLISHED` or `UNSTATED`; `EARLIER` is not used there), set exactly
  when the time is set. No manifest row changes. Status stays `verified`.
- **2026-12-05 — delta: an unrecognised WAN session status is `UNKNOWN`
  (P20).** The maintainer's decision of 2026-12-05, recorded in the
  proposal's Design delta (2026-12-05): `WanStatus` gains `UNKNOWN`, and
  `WanSession.get_wan_state` reports a printed status word the driver does
  not recognise as `UNKNOWN` on every archetype, in place of the router-only
  rule that such a word raises; a reply that carries no status at all
  raises. No manifest row changes. Status stays `verified`.
- **2026-12-05 — delta: `reset_session` is a documented session reset only
  (P20).** The maintainer's decision of 2026-12-05, recorded in the
  proposal's Design delta (2026-12-05): a family whose only way to make
  the session redial is an administrative down and up refuses
  `WanSession.reset_session`; on a router that lever is the interface's
  administrative state, `RoutedInterface.enabled` written by
  `RoutedInterfaces.set_interface`. §6 "Interface admin — one encoding" and
  `SPLITS.md` 2026-09-28 stand: `WanLinkAdmin` stays off the router. No
  manifest row changes. Status stays `verified`.
- **2026-12-05 — delta: `reset_tunnel` tears down the key-exchange
  association (P10).** The maintainer's decision of 2026-12-05, recorded in
  the proposal's Design delta (2026-12-05): the reset tears down the
  key-exchange association with the peer and everything negotiated under
  it; a family that can only clear a peer's data associations refuses it.
  The §7 sentence that what a reset tears down is the family's stands above
  as history. `VpnPeerStatus.uptime_seconds` confirms the reset on every
  family that offers it, where the family prints it. No manifest row
  changes. Status stays `verified`.
- **2026-12-05 — delta: a static route is its name within its instance
  (P7).** The maintainer's decision of 2026-12-05, recorded in the
  proposal's Design delta (2026-12-05): `(vrf, name)` identifies a static
  route. `add_static_route` updates in place only a route of that name in
  `route.vrf`; `StaticRoutes.remove_static_route` gains `vrf: str | None =
  None` (the main table); the rule that `name` is the one handle across
  instances, and the per-value refusal of a prefix held in another instance
  on a prefix-named family, are withdrawn. No manifest row changes. Status
  stays `verified`.
- **2026-12-05 — delta: the probe verdict says what it means (P12).** The
  maintainer's decision of 2026-12-05, recorded in the proposal's Design
  delta (2026-12-05): `ProbeState.reachable` is replaced by `verdict:
  ProbeVerdict | None` (`REACHABLE`, `UNREACHABLE`, `PENDING`); `None`
  means the family publishes no verdict of its own, never derived. The §6
  text naming `reachable` stands above as history. No manifest row changes.
  Status stays `verified`.
- **2026-12-05 — delta: the probe figures say what they cover; pending is
  never reported as unreachable (P12).** The maintainer's decision of
  2026-12-05, recorded in the proposal's Design delta (2026-12-05):
  `ProbeState` gains a last field `figures_span: ProbeSpan | None = None`
  (`LATEST_ECHO`, `LAST_ROUND`, `CURRENT_ROUND`, `WINDOW`, `UNSTATED`), set
  exactly when `rtt_ms` or `loss_percent` is set, both figures of one read
  over the same span. `UNREACHABLE` means the probe ran and found the target
  unreachable; a family whose own verdict word covers both reports
  `UNREACHABLE` only where a second documented value of the same read shows a
  result exists, `PENDING` where it shows none, and the new `ProbeVerdict`
  member `NOT_REACHED` where it cannot tell the two apart; `None` keeps its
  one meaning (no verdict of its own). No manifest row changes. Status stays
  `verified`.
- **2026-12-05 — delta: the class counters name a shared queue and say where
  drops happened (P9).** The maintainer's decision of 2026-12-05, recorded in
  the proposal's Design delta (2026-12-05): `ClassCounters` gains defaulted
  `queue` (the queue a record's queue-level counters belong to, shared by
  every record naming it; `None`, every counter the class's own),
  `limiter_dropped_packets` / `_bytes` (the class's own rate limiter) and
  `queue_dropped_packets` / `_bytes` (drops in the queue) and
  `queue_matched_packets` / `_bytes` (the traffic the queue received);
  `matched_*` is strictly the class's own (`None` on a family that counts per
  queue). `dropped_*` is the family's printed total for the class only, never
  summed by a driver. No manifest row changes. Status stays `verified`.
- **2026-12-05 — delta: `read_cpu_load(scope)`; the figure's window is a
  tag.** The maintainer's decision of 2026-12-05, recorded in the CPE gateway
  design's delta of that date (the member's home, row M15 there):
  `DeviceHealth.read_cpu_load` takes a required `scope: CpuScope`, and
  `CpuLoad` gains `percent_scope` and `percent_window_s`. A router family
  that prints a control-processor figure answers `CONTROL_PLANE` and refuses
  `ALL_CPUS` unless it prints that too. The §6 sketch naming
  `read_cpu_load()` stands above as history. No manifest row changes. Status
  stays `verified`.
- **2026-12-05 — delta: `NtpSyncStatus`, one meaning per member, plus
  `UNKNOWN`.** The maintainer's decision of 2026-12-05, recorded in the CPE
  gateway design's delta of that date (the type's home, row M23 there):
  `DISABLED` means NTP off or no server configured, never configured with no
  server reachable yet, which is `UNSYNCHRONISED`; a status word the driver
  does not recognise is the new last member `UNKNOWN`, never raised and never
  mapped to another member. The per-family `get_sync_state` notes above read
  under these meanings. No manifest row changes. Status stays `verified`.
- **2026-12-05 — delta: managed objects are identified by the driver's name
  mark.** The maintainer's decision of 2026-12-05 (condition I1 of the
  pre-PR review of this branch, 2026-12-05, recorded with PR #115): the
  rules `NatRules.set_outbound_rules` / `get_outbound_rules` manage, and the
  objects `AccessLists.set_acl` deletes for an empty list, are those that
  carry the driver's name mark, a name the driver gives every object it
  creates, stated by the driver; an object without the mark is neither
  listed nor changed, whoever created it. This is the mark exception of
  "Read and write reach" (`docs/archetypes/README.md`). The §6 and per-family
  text on objects the driver "did not write" reads under this. No manifest
  row changes. Status stays `verified`.
- **2026-12-05 — delta: the load average is its own read.** The
  maintainer's decision of 2026-12-05, recorded in the CPE gateway design's
  delta of that date (rows M14 and M15 there): `read_cpu_load(scope)`
  returns the processor-usage percentage only, and `DeviceHealth` gains
  `read_load_average() -> LoadAverage`. A router family that prints no
  kernel load average refuses that member. No manifest row changes. Status
  stays `verified`.
- **2026-12-06 — delta: the load average is an optional capability.** By
  the maintainer's decision of 2026-12-06, recorded in the CPE gateway
  design's delta of that date: `read_load_average` is not a member of
  `DeviceHealth` but of the white-box extension `DeviceHealthWhiteBox`
  (the capability form `LoadAverageRead` was withdrawn the same day, PR #115
  review round 2, C1), which a router driver whose family prints a kernel
  load average carries on its `health` object; a driver whose family prints
  none does not carry it. The bullet above is superseded on that point. No
  manifest row changes. Status stays `verified`.
- **2026-12-07 — delta: the declared uplink capacity, unsupported on all
  eight families (P1).** The unambiguous-members proposal
  (`docs/proposals/2026-12-05-unambiguous-members.md`, P1; its `feat:` PR)
  narrows `TrafficShaping.set_uplink_bandwidth` / `get_uplink_limits` to a
  limit the device enforces and adds a declared-capacity pair,
  `set_uplink_declared_capacity` / `get_uplink_declared_capacities`
  (`UplinkCapacity`; `SPLITS.md`, 2026-12-07). Every family keeps the limit
  pair, the mixed family refusing a non-zero downlink limit per value, since
  its downlink figure is a reference the input policy is computed against
  and limits no traffic. No family has a declared form the new pair can
  write, so the pair is recorded here as a documented per-method
  unsupported case on all eight families, which keeps it below this
  archetype's core threshold without a capability of its own. It is
  revisited if the proposal's device check 2 shows that the mixed family's
  downlink reference figure can stand as a downlink-only declaration.
- **2026-12-07 — delta: a member for every printed origin (P9).** The same
  proposal, P9, supersedes the per-family lines that read EIGRP, kernel,
  subscriber, DHCP, PPP, VPN and modem routes "as UNKNOWN" for those
  origins: `RouteOrigin` gains `EIGRP`, `KERNEL`, `SUBSCRIBER`, `DHCP`,
  `PPP`, `VPN` (an IPsec route included) and `CELLULAR` (a modem's data
  session), a member for every origin a reviewed family prints, named for
  the protocol or the route kind, and `UNKNOWN` means only that the origin
  is not known (the producer does not classify the route, or the driver
  does not recognise the printed word). Until the proposal's device check 5
  shows whether the two subscriber words name the same route kind, each of
  the two drivers maps its word to `SUBSCRIBER` only where its cited
  documentation says the route is installed for an access session the
  device terminates, and otherwise reads it `UNKNOWN`, listed as a check.
  The maintainer's fallback, should the enum grow out of hand, is a retype
  of `RouteEntry.origin` to text by deprecation; its trigger is a prompt
  to reconsider, not an automatic switch: when more than ten members are
  admitted on one reviewed family's evidence alone, or an origin can be
  named only by a vendor's word, the next proposal that adds an origin
  argues why the enum stays (`GAPS.md`, 2026-12-07).
- **2026-12-07 — delta: the other items of the same proposal, as they
  reach this archetype.** P7: the paired writes are written under "Read
  and write reach" (`docs/archetypes/README.md`), so the per-family
  `StaticRoutes` lines that leave uncommented routes out as not
  testbed-owned are superseded: every static route the record describes
  is listed and managed, whoever created it. P11: the per-family
  `SiteToSiteVpn.get_vpn_path_metrics` lines describe the read now
  deprecated; the per-session read `get_vpn_session_metrics` is recorded in
  the site-to-site VPN design's delta of the same day. P6: the session key
  `(name, uplink, remote_device, remote_transport)` has no remote part on
  these families, which build one tunnel per peer and local interface.
- **2026-12-07 — delta: the addendum items, as they reach this archetype.**
  The addendum to the same proposal
  (`docs/proposals/2026-12-07-unambiguous-members-addendum.md`; the same
  `feat:` PR) changes these records and the deltas above, which stand as
  written. P2's placement: `get_vpn_session_metrics` was placed as core on
  a count of 5 of 8 families, the three trigger families among them, made
  before the merged proposal's device checks. The recorded counts give 2
  families under the merged proposal's rules, neither a trigger family, 2
  under the addendum's, 4 more once a recorded check settles them (the
  three trigger families, whose printed probe result's coverage is unread,
  and one whose statistic is to be named), and 2 that publish no overlay
  figure, against this archetype's core threshold, the three trigger
  families and 5 of 8. The member is recorded here as **optional**: it
  stays declared on `SiteToSiteVpn`, a family without an admitted figure
  refuses it with the source of the absence, no core claim rests on it,
  and it becomes core by a dated note here when recorded checks bring the
  set over the threshold, the trigger families' checks first. P1, P3 and
  P4 reach `SiteToSiteVpn` as the site-to-site VPN design's delta of the
  same day records: every family here builds tunnels per peer address and
  reports kind `SITE` only; a family whose overlay advertises from a
  prefix list reports each local subnet with that list's evaluation of its
  exact prefix, and refuses every flag change per value until its driver
  states, with its source, whether that object is the one
  `BgpConfig.advertised_networks` writes (where it is, `set_bgp_config`
  owns it). P7: a redundancy group is identified by `(interface,
  group_id)` (`GatewayRedundancy.get_group` gains a trailing `interface`,
  omissible for the period; `set_group` writes and leaves alone by that
  key), and an aggregation group by the device's own identifier,
  `LinkAggregationGroup.group_id`, with `remove_group(group_id=)`, as the
  switch designs' deltas of the same day record; each list record states
  its key (the NAT records by public address and uplink, a port forward by
  protocol, public ports and uplink and a forward nested in a NAT record
  by its parent's key and its own protocol and public ports, the shaping
  rules by their match, the DHCP reservations by MAC within their
  interface's scope),
  and a device holding two entries of one key refuses every write of the
  list ("Matched by key"). P9: `RouteOrigin` gains `NHRP`, `ODR` and
  `LISP`, which the drivers of one family here map from the origin words
  its route table prints, beside `OMP` from an appliance family; a printed
  origin with no member still reads `UNKNOWN` until a later proposal
  names it. P11:
  `RuleAction.REJECT` names an access-list rule itself set to answer the
  sender, and `DENY` narrows at the end of its period; on the four
  families whose access-list rule actions are not yet read from their
  command reference, `REJECT` is refused per value. `ShapingRule.priority_level` carries the device's own
  priority number where the family has more levels than the three neutral
  ones, and a write sets only what its read reports back. P13:
  `BgpPeerStatus.admin_stopped_basis` names where `admin_stopped` comes
  from (the BGP design's delta of the same day); on this archetype the
  operational basis is recorded on one family, and the device
  configuration is the basis on three: on one recorded from its command
  reference, and on two whose neighbour shutdown setting in the
  configuration read is a device check, `admin_stopped` and its basis
  reading `None` there until the check is recorded; the others read
  `None`.
- **2026-12-09 — delta: sentences the same `feat:` PR adds beyond the
  addendum.** These sentences, which no proposal item records, are
  recorded here; the `feat:` PR is PR #122, and the sentences carry the
  maintainer's decisions of 2026-12-08, save the one dated below; the
  records above and their deltas stand as written.
  `RoutedInterface.subnet` is the network the interface address lies in,
  as a prefix, read in the standard spelling in every family
  (`docs/archetypes/README.md`, "Reads back"), and a write accepts any
  valid spelling of the network, the network with a dotted mask
  (`192.0.2.0/255.255.255.0`) included; a mask alone is a caller error.
  The per-family `RoutedInterfaces` lines above are superseded, as of this
  delta, where they say the field reads back dotted: the device may hold a
  dotted mask, and the field reads back as a prefix on every family (the
  L3 switch design's delta of the same day). The stated form takes effect
  in this release without a deprecation period, by the maintainer's
  decision of 2026-12-10, since two forms could not coexist with one
  meaning; this is a maintainer departure outside the no-period exception
  (`docs/architecture/precise-types-design.md`, "The no-period
  exception", the paragraph of 2026-12-10). `DhcpOption`
  (§9, "DHCP option values"): *code* is 1 to 254, another code a caller
  error; an option is identified by *code* within its list, the same code
  twice refused per value; where the carrying record has the field, the
  subnet mask (1), the default gateway (3), the DNS servers (6) and the
  lease time (51) are written through it, such a code in the list being a
  caller error, and a read that finds both under one code and differing
  fails ("Ambiguous object"). `AccessLists.set_acl`: a list another binding
  also names is not rewritten in place; the driver gives the binding a
  list of its own where the family can, and otherwise refuses the write
  per value, naming the other bindings. `AaaClient.add_server` and
  `update_server`: *address* is an IP address or a host name, and a family
  whose device form takes only an IP address refuses a host name per
  value. The static-route sentences are recorded in the static-routes
  design's delta of the same day, and `ShapingRule.priority`, now optional
  beside `priority_level`, in the SD-WAN appliance design's.
- **2026-12-13 — delta: reversible writes (P1 to P12, P14).** The
  reversible-writes proposal (`docs/proposals/2026-12-11-reversible-writes.md`,
  accepted with conditions on 2026-12-11; its `feat!:` PR) changes these
  records; the records above and their deltas stand as written, and the
  placements are rows M96–M112 of §12. Counts are of the eight router
  families and the three trigger families, from the reference corpus.
  P1: three driver-facing rules, "Undo", "Secrets" and "No side effects"
  (`docs/archetypes/README.md`), bind every write of every capability this
  archetype composes; a removal this proposal adds or changes is refused
  while the object holds a setting no read reports, and the removals it
  does not touch keep their stated behaviour this cycle. The side-effect
  sweep of the router drivers found writes that set something outside
  their own object (a device-wide service, a device-wide profile, a list
  other services read, flow-export leftovers); each is now a setting of its
  own with its own read and write and a refusal of the dependent write, a
  leftover the write takes away, or a stated effect (the configuration saved
  on image activation, the accounting destination removed with its server).
  P2: `StaticRoute` is one record per next hop, keyword-only, `next_hop`
  renamed `gateway`, `interface` and `distance` added, identified by
  `(vrf, destination_cidr, gateway, interface)`, the name a label;
  `remove_static_route` gains the key form and its name form is deprecated;
  several next hops are statable on 8 of 8, the distance cited on 8 of 8, the
  interface next hop on 6 of 8 (the read refuses such an entry on 2); core;
  the key form is refused per value over an entry the read cannot state.
  P3: `remove_interface` on 7 of 8 (2 of 3 trigger families), below the
  threshold; `""` on a write removes the held primary address, sent on 8 of
  8, a stated departure; the interface-service pair on the 2 families whose
  interfaces sit in services of their own (1 of 3 trigger families), below
  the threshold. P4:
  `remove_group` on 6 of 8 (1 of 3 trigger families; 7 of 8 and 2 of 3
  from 2026-12-17, §12, the paragraph of that date), below the threshold;
  `RedundancyGroup` gains `secondary_virtual_ips`, `priority` and `preempt`,
  required keyword-only, a stated departure, the priority read on 8 of 8.
  P5: `remove_forwarding` on 7 of 8, every family that composes the
  capability, core; the zone firewall switch pair on 2 of 8 (2 of 3 trigger
  families), below the threshold; `DROP` refused where it does not read back, and the
  `delete_zone` refusal, each on 1 family. P6: the DHCP service switch pair
  on 3 of 8 (2 of 3 trigger families), below the threshold; `DISABLED`
  removes the server and relay configuration on 8 of 8; no driver adds a
  reserved range of its own. P7: no process reads and writes `None` on 8 of
  8; `enabled=False` is a held, switched-off process, held for BGP on 5 of 8
  and for OSPF on 5 of 8 and refused per value elsewhere; the running router
  IDs core, BGP's on 7 of 8 and OSPF's on 8 of 8; the configured BGP router ID pair on 8 of 8,
  core; `get_device_router_id` on 5 of 8 (1 of 3 trigger families), below
  the threshold; `OspfConfig.router_id` reports the configured ID only.
  P8: orders per privilege level on the 3 families with levels,
  `None` for nothing configured on 3 of 8; the AAA model pair on 1 family
  and the remote-login pair on 3 of 8 (2 of 3 trigger families), both below
  the threshold, and the order writes no longer switch either; a line that
  itself checks the device's local user table, whatever the login order
  holds, is in the mode `LOCAL_ACCOUNTS`. P9: hubs under a non-spoke role
  are read on 3 families and written under the hub role on 1 of them; a
  write carrying them is refused per value on the other 6 of the 7
  families that publish the member; on the 2 families whose advertisement
  is an ordered prefix list, `advertise=False` is refused per value where
  a later held entry would decide the prefix, since turning the subnet back
  on would be refused. P10: `Secret` and
  `SecretForm` (one enum for read and write, a recorded exception); the
  SNMP community is read tagged on 8 of 8 (`UNREADABLE` on 1), the AAA
  secret on 8 of 8 (`UNREADABLE` on 1 for a RADIUS key, on 1 of the 7 that hold a TACACS+
  client for a TACACS+ key); the server-order pair, per protocol, on 4 of 8
  (1 of 3 trigger families; on 3 one order per protocol, on 1 a single list
  of its one protocol), below the threshold. P11: `remove_image` on the 6 families that hold
  images as files (2 of 3 trigger families), below the threshold, the 2
  bank families refusing by design; the way back after an upgrade and after
  a factory reset is stated. P12: `NORMAL` removes a held priority on 6 of
  8, and a limit of `0` takes away the uplink binding the limit put on
  where its form is cited (6 of the 7 families that bind one). P14: the
  NAT interface marks pair on 1 family and the 1:1-uplink pair on 2, below
  the threshold; the rule writes no longer set them and are refused per
  value while a setting they need is missing.

- **2026-12-13 — delta: the bound list of an access-list binding (P13).** The
  reversible-writes proposal (`docs/proposals/2026-12-11-reversible-writes.md`,
  P13, accepted with conditions on 2026-12-11) adds two members to
  `AccessLists`, which is unreleased, so its rows are amended in place; the
  placement is row M113 of §12. Counts are of the eight router families and
  the three trigger families, from the reference corpus. `get_bound_list`
  returns the device's own name of the list a binding holds, whoever bound
  it, `None` where it holds none; `set_bound_list` makes the binding hold an
  existing list (`KeyError` where the device holds none of that name) or, with
  `None`, unbinds whatever list the slot holds, deleting it only where it
  carries the driver's mark and no other binding names it; it writes no rule.
  Both are core at 6 of 8 (every trigger family among them); the 2 families
  whose filter is a block of rules or policies of the binding's own refuse both
  members, so that `None` keeps one meaning. `set_acl` with an empty list now
  has one meaning on every family: it takes away what the capability manages,
  and where the slot holds a list without the driver's mark it is refused per
  value, naming the list and the unbind form, so the 2 families that unbind any
  list at the slot stop doing so. A slot found holding a shared list is
  restored with `set_bound_list(binding, direction, family, found_name)`. An open
  binding reads as its rules followed by an allow-any rule, and writing that
  read back gives the same read. The unbind form is cited on all 6 list
  families: on 1 before, and by the device check made before the `feat!:`
  PR on 3 a form that names the list and on 2 a form that names the slot
  only. While a slot
  holds more than one list, the read raises naming them and the write
  refuses the slot per value. By the maintainer's decision of 2026-12-15
  the caller names the slot: `get_bound_list(binding, direction, family)`
  and `set_bound_list(binding, direction, family, list_name)`, one call
  naming exactly one slot of the device (a management binding with its
  `service`); `family` `None` means that the family's slot is not divided by
  address family, `ManagementBinding(service=X)` names the slot that filters
  service X (where several services share it, any one of them names it, and
  a write through one changes the filter of every service sharing the slot),
  and `ManagementBinding()` names the slot only where one filter covers every
  management service; a call whose division the family does not hold is
  refused per value, saying how the family divides its slots. Lists in different slots of one binding are
  separate answers; a restore writes each found name back to its own slot,
  since a restore by name could bind more slots than were found. By the
  maintainer's decision of 2026-12-15 (a further one) any one service of a
  shared management slot names it for this pair, unlike `set_acl`, whose
  rules select a service by protocol and port.

- **2026-12-25 — delta: the driver-facing rules, one consistent set.** The
  driver-rules proposal (`docs/proposals/2026-12-24-driver-rules.md`, P1 to
  P7; its `feat:` PR) changes these records; the records above and their
  deltas stand as written, and where they say otherwise this delta replaces
  them. Counts are of the eight router families, from the proposal. No row
  of §12 changes its placement. P2: a removal takes the object whole,
  settings no read reports included; the refusal "while the object holds a
  setting no read reports" (the 2026-12-13 delta, P1) is withdrawn, and an
  object that only names the removed one does not block it: `remove_probe`
  is sent while a static route follows the probe, `remove_interface` while
  an OSPF area or a DHCP server names the interface. A family that cannot
  remove the object keeps its refusal. P3: a write whose list leaves out a
  key the device holds twice is sent and removes both entries; a list that
  keeps the key is refused per value ("a device holding two entries of one
  key refuses every write of the list", the 2026-12-09 delta, is replaced).
  P4: every rule record of the archetype gains `unreported_matches`, the
  match conditions the record has no field for in the device's own words; a
  read reports such a rule instead of leaving it out or raising. P5: "one
  writer covers both pairs" (2026-12-06) is reopened: where
  `FirewallZones.set_zone_defaults` and a `NatRules` pair reach one outbound
  translation, both are sent, both reads agree afterwards, and the driver
  states the shared place. The same holds for a router ID BGP and OSPF read
  as one setting, the login order and the server order (refused over each
  other on 6 of 8 before), an accounting port while login accounting is one
  switch for every server, a port's administrative state, an overlay
  tunnel's, the overlay flag whose list `BgpConfig.advertised_networks`
  writes, and a static-route field held per route. Which function each such
  setting should have is decided per row by the contract review before
  0.14.0 (`GAPS.md`, 2026-12-25). P6, `AccessLists`: `set_acl` with an empty
  list unbinds whatever list the binding holds, and a list without the
  driver's mark stays on the device; where another binding shares the list,
  the driver writes a list of the binding's own, also beside a management
  binding, whose list stays as held; where the family cannot, it writes the
  shared one, which is refused where a management binding uses that list; a
  rule tied to a time range is read with the time range named in
  `unreported_matches`; `set_bound_list(…, None)` also unbinds a slot that
  holds several lists. An open binding reads as its rules followed by an
  allow rule for each part left open, allow-any only where everything is
  open; the per-family lines above that say "an allow-any rule" or "an
  allow-any tail" are read so. P7: a write that would keep or change an
  object its read raises over raises the same no-acknowledgement error,
  where these records say "refused per value".
  `InterfaceDhcp.set_interface_dhcp`: where a held DHCP option differs from
  the field that states its code, the read raises (the 2026-12-09 delta),
  and a write in server mode sets the field and removes the option; the same
  holds for a held range bound, mask, gateway or DNS server list the record
  cannot state (both accepted by the maintainer on 2026-12-26).
- **2026-12-26 — delta: the router records, one meaning per value.** The
  router-and-switch-records proposal
  (`docs/proposals/2026-12-25-router-and-switch-records.md`, P5 to P15; its
  `feat:` PR) changes these records; the records above and their deltas stand
  as written, and where they say otherwise this delta replaces them. Counts
  are of the eight router families, from the proposal and its Design delta. No
  row of §12 changes its placement. P5: `PortLinkConfig.speeds_mbps`, a set,
  takes the place of `speed_mbps`: 4 families hold several advertised speeds,
  the others refuse more than one. P6: `InterfaceDhcpConfig.gateways` is a
  list; `[]` beside a *network* is a pool that hands out no gateway, and after
  the period only *network* is required ([L1], M62, M69, §11 question 11). P7:
  a reservation and an option carry their own switch. P8: a discard route is
  stated by `StaticRoute` on all eight, 3 of them establishing whether the
  sender is told. P9: `AaaProtocol` is a plain `Enum`, and `LoginSource = str
  | LocalAccounts | AaaProtocol | NoCheck`, where the `OperatorLogin` sketch
  has two members: 2 families store protocols only in the login order, 2 store
  protocols and names, 4 a server or an object that stands for one, and each
  entry is reported in the form the device stores. `NO_CHECK` is the entry
  that admits without a check, documented on 3. P10: accounting is read and
  written per `AccountingScope`; 6 families account sessions and commands, 1
  sessions only, and 1 commands: its documentation lists the login among the
  accounted events, but start and stop messages for commands only, so the
  session scope is refused; 1 holds one server list for both scopes. P11: a remote-login line with a login order of its own reads
  `RemoteLoginAuthKind.OWN_ORDER`, on 2. P12: `AaaServerConfig.acct_secret`,
  on 2; a server held without a port reads the port the device uses. P13:
  `interfaces=()` is an export no interface feeds, `None` on a write sets the
  device's default, and the read gives the rate in effect. P14:
  `GatewayRedundancy` covers the IPv4 groups. P15: `BgpNeighbor`,
  `OspfInterfaceSettings` and `SnmpCommunity` state their keys, area IDs read
  dotted, and `DeviceLifecycle.reset` never saves.

- **2026-12-26 — delta: a probe's schedule, and a probe that runs once.** The
  probe-schedule proposal (`docs/proposals/2026-12-25-probe-schedule.md`, P1, P2;
  its `feat:` PR) replaces what §12 says of a probe's `enabled` ("starting now",
  2026-12-20) and the raise over every other start. `ProbeConfig.schedule`, a
  `ProbeSchedule`, holds the start (now, at a time, on a trigger), the lifetime,
  the daily repeat and the age-out, read on every family, each a documented
  per-value refusal where the family has no such setting: of the 8 router families
  4 hold a start time, 3 a trigger, 4 a lifetime, 3 an age-out and 2 a daily
  repeat, one of them with its period not stated in its documents. `interval_s`
  `None` is one run (4 of 8). `set_probe` writes the whole schedule. A start after
  a delay or at a random moment, and an end given as a time or as a delay, still
  raise (`GAPS.md`, 2026-12-26). A route whose probe the device or a caller
  deleted reads the name while the route's configuration holds it, and raises
  where only the binding is left. No row of §12 changes its placement.

- **2026-12-26 — delta: OSPF and BGP processes are listed and selected.** The
  routing-processes proposal (`docs/proposals/2026-12-25-routing-processes.md`,
  P1 to P5; its `feat:` PR) adds rows M118 to M120 and replaces what these
  records say of the default VRF for `Ospf` and `Bgp` (M42 stays for
  `RoutedInterfaces`), of `None` as "the device holds no process", of a router
  ID two protocols share (the deltas of 2026-12-13 and 2026-12-25) and of the
  device-wide router ID without a write (M105). Counts are of the eight router
  families, from the proposal and its delta of 2026-12-27: 7 take a non-`None`
  `vrf`, with every trigger family; 5 read the device-wide router ID and 4
  write it (the fifth refuses every change per value). On the 1 whose protocols
  hold no router ID of their own, the protocol members read none and refuse a
  value. The configured BGP router ID pair (M104) is so written on 7 of 8,
  still core. Writing an OSPFv3 configuration leaves a held OSPFv2 process
  alone. A process of a logical system on 1 family is no routing instance: no
  `vrf` names it, and the listing leaves it out (`GAPS.md`, 2026-12-26).

- **2026-12-26 — delta: filter and NAT rules.** The filter and NAT rules
  proposal (`docs/proposals/2026-12-25-filter-and-nat-rules.md`, P1 to P3, P5,
  P6, P8, P9, P11 and P12; its `feat:` PR) changes these records; the records
  above and their deltas stand as written, and where they say otherwise this
  delta replaces them. Counts are of the eight router families, from the
  proposal. P1, `AccessLists`: on the 2 families with one rule table, `get_acl`
  reports every rule that applies to the interface, whoever made it, and a rule
  that also filters other bindings carries `SwitchAclRule.beyond_binding`;
  `set_acl` replaces both kinds, so a shared rule the list leaves out is removed
  for every binding (the maintainer's decision of 2026-12-27; "Shared-object
  scope", step 2). The rules between two interfaces and the rules that hold a
  zone's default stay with `FirewallZones` and as held.
  `AccessLists.get_rule_table` (M121) returns the rules of that table that can
  match a binding's traffic, in the device's order, each with its `RuleSource` and with
  what it names on each side, an interface, an interface list or a zone
  (`RuleInterface`); the 6 families that bind lists refuse it. The driver adds no rule for replies: where
  the table judges every packet, a list that blocks also blocks replies unless
  the caller writes a rule with `SwitchAclRule.replies_only` ahead of the block.
  The driver-facing rule "One rule table" gives each rule its place: a block of
  an access list or a zone pair goes ahead of an allow of the other, save that
  an allow rule with `replies_only` stands ahead of a pair, or a rule of another
  binding, that blocks, `add_zone` and `set_zone_defaults` write a zone's
  default behind both, and an order that cannot give this is refused, naming the
  rules in the way. The lists of two bindings that the same traffic can match
  are never refused: the first match decides, and `get_rule_table` shows it. P2:
  the closing element denies IPv6 neighbour discovery too. P3:
  `unreported_matches` names the value of each condition and is part of the key
  of every rule that has a key. P5, `OutboundNatRule`: "one rule per uplink" and
  the ownership by a name mark are replaced: the list is every outbound rule in
  evaluation order, `uplink` `None` is every uplink, `destination_cidrs` limits
  the destinations, and `leaves_untranslated` states an exemption, also where
  the device holds it as a line of a translation rule's list. P6: a read gives
  `"any"` only where the device's own entry names no uplink. P8: `TrafficMatch`
  gains `DscpMatch`; a `PortMatch`, which 7 families hold for IPv4 packets only,
  reads without a word for the address family (`GAPS.md`, 2026-12-27). P9: `ShapingRule.limit_scope` says who shares a limit. P11:
  `ACCEPT` between two zones covers every protocol, or is refused. P12: a probe
  of a host name that does not resolve raises.

- **2026-12-27 — delta: syslog over TCP, TLS and BEEP, in a routing instance,
  and its switch.** The syslog-transport proposal
  (`docs/proposals/2026-12-25-syslog-transport.md`, P1 to P3; its `feat:` PR)
  adds row M122 and three fields to `SyslogServer`, the record of
  `SyslogConfig`, which the core composes; the records above stand as written,
  save the lines of §8 that say a TCP or TLS transport is not carried. Counts
  are of the eight router families, from the proposal and its Design delta. P1:
  a destination is identified by *host*, *port*, *transport* and *vrf*
  together; all eight write UDP and TLS, 6 write TCP, 2 write BEEP, and 7 write
  a *vrf*, the other 1 refusing it per value. P2: `tls_profile` names the
  object that verifies the server, on 6; the other 2 take no name. On 2
  families a TLS entry that prints no port makes the read raise until a page or
  a device shows the default. P3: `set_syslog_enabled` is one step on each of
  the 3 families that hold the switch, and stops their other logging too, which
  their drivers state; on the other 5 both members raise.
- **2026-12-27 — delta: one key twice in a request, and two functions for one
  setting.** One key twice in a request is the caller's error on every family:
  where the contract states the key of a list, a request with two entries of
  one key raises `ValueError`, naming the key, before anything is sent (the
  maintainer's decision of 2026-12-27). This replaces the per-value refusal
  the deltas above state for a DHCP option code, an NTP host, a syslog
  destination and the entries of the keyed rule lists. A list with no stated
  key keeps the per-value refusal, and so do two entries of two keys that a
  family's device can hold only as one. Two entries the device holds under one
  key keep the rules of the 2026-12-25 delta. The review of the settings that
  two functions reach, which that delta left to the contract review before
  0.14.0, is closed with both functions kept (`GAPS.md`, 2026-12-25, update of
  2026-12-27). Two of its rows were never one setting, and the 2026-12-25
  delta is corrected there: a zone's *masquerade* is the zone's own setting,
  read by `FirewallZones.get_zone_defaults` and left out by
  `NatRules.get_outbound_rules`, on the 1 family of the eight that writes
  both, so the two reads do not "agree afterwards"; and
  `AaaServerConfig.acct_port` is the port the device holds for the server,
  also while login accounting is off, where the switch is read by
  `OperatorLogin.get_accounting`. The change is made at once
  (`docs/proposals/README.md`, "Change at once"): the old `None` stood for two
  situations, accounting off and no port held, and 1 of the 8 families
  derived it from a switch for the whole device before this decision, so it
  was silently wrong there. No `testoperations` operation reads the field.

- **2026-12-27 — delta: every rule, route, probe and server of the router.**
  Four proposals (`docs/proposals/2026-12-27-every-rule-shown.md`, P1 to P3, P6
  and P7; `docs/proposals/2026-12-27-lan-and-routing-records.md`, P1 and P4 to
  P6; `docs/proposals/2026-12-27-probes-and-routes-shown.md`, P1, P2, P4 and P5;
  `docs/proposals/2026-12-27-servers-channels-bindings.md`, P1 to P5; their
  `feat:` PR) let a read name what it left out, and add rows M123 to M125. The
  records above and their deltas stand as written, and where they say otherwise
  this delta replaces them. Counts are of the eight router families, from the
  proposals.

  *Instances.* `vrf` `None` is the instance the driver works in by default, in
  place of "the main table", and `StaticRoutes.list_vrfs` lists the others. The
  rule lists take *vrf*, and every router family refuses all but `None` for now.
  *Rules.* 1 family holds a forward to the router itself
  (`PortForwardRule.lan_ip` `None`) and 2 let several shaping rules share one
  limit (`ShapingRule.limit_group`). `get_policy_routes` (M124) returns the
  policy routes of every hand; `list_interface_groups` (M125) every named
  interface list a rule can refer to, zones included.

  *Gateway groups.* A group is identified by *interface*, *group_id*, *kind* and
  *family*, so "covers the IPv4 groups" of 2026-12-26 ends. All eight hold VRRP
  groups, and 1 of them HSRP and GLBP groups too. *Routing.*
  `BgpConfig.advertisement_rules` is read on all eight, and all eight hold
  `neighbor_ranges`; 6 place interfaces in OSPF by network and name in
  `OspfConfig.unplaced_interfaces` those the configuration does not place.

  *Probes.* `list_probes` returns the keys of every ICMP-echo probe, whoever
  made it, and `get_probe` the record; "with the driver's tag" ends. 4 families
  name a probe by two parts, *owner* and *name*; 3 give it an identifier of the
  device's own, *probe_id*. 3 hold a source interface. 5 have a number of echoes
  per run (`echo_count`). *Static routes.* The delta of this date in
  `static-routes-protocol-design.md` holds the counts.

  *Servers.* Every AAA server is an entry, one without a name included; its
  *server_id* identifies it, and *held_in* names the entry or the group it
  exists only in. An NTP server is identified by *host* and *vrf* together; 7
  families take a *vrf*, and the other refuses one per value. A port channel
  without a port is listed, its *mode* `None` on the 2 that hold the mode on the
  ports. A syslog destination that receives other messages than those of a role,
  or none, is reported; 3 families hold such a selection.

- **2026-12-27 — delta: the burst of a rate limit** (the proposal's date; accepted 2026-12-28). The burst-size proposal
  (`docs/proposals/2026-12-27-burst-size.md`, P1 and P2; its `feat:` PR) lets
  a test read and set what a limit lets through above its rate. Counts are of the
  eight router families, from the proposal. P1: 7 hold a burst for a rule's
  limit (`ShapingRule.limit_burst`), all three trigger families among them; 6 of
  them hold amounts in bytes only, and 1 an amount and a higher rate for a time.
  The other refuses a burst per value. P2: 5 hold one for an uplink's limit, 4 of
  them in both directions and 1 for the downlink only; the other 3 refuse it per
  value. `set_uplink_bandwidth` takes *down_burst* and *up_burst*, and
  `BandwidthLimit` (M76) carries them. No row is added: no member is new.
- **2026-12-28 — delta: an SLA policy that says what the device judges a path
  by.** The SLA-policy proposal
  (`docs/proposals/2026-12-27-sla-policy-thresholds.md`, P1 and P2; its `feat!:`
  PR) changes `SLAPolicy` and `UplinkSelectionRule`, which `SdwanPolicyManager`
  brings to the tier `WanEdgeRouterDevice`. A tier driver builds the policy from
  probes and tracks (§6, "SD-WAN policy"). A measure the probe does not judge
  reads `None`. What its track judges beyond the fields goes to
  `SLAPolicy.unreported_conditions`. A field or a value the family has no form
  for is refused per value. No reviewed driver implements the capability on this
  tier, and no page was read for it. No row is added: no member is new.
- **2027-01-01 — delta: router state as found.** The router-state-as-found
  proposal (`docs/proposals/2027-01-01-router-state-as-found.md`, P1 to P12;
  its `feat!:` PR) lets a record state common settings a router is found with.
  The records above and their deltas stand as written, and where they say
  otherwise this delta replaces them. Counts are of the eight router families,
  from the proposal and its Outcome; "not found" means that the cited pages do not say.

  *Logins and servers.* P1: 6 families can limit an SNMP community to a MIB
  view (`SnmpCommunity.view`), 1 of them through the group the community
  names; the other 2 refuse one per value. 4 hold one source list per address
  family and 1 an IPv4 list only (`SourcesCover.OWN_ADDRESS_FAMILY`), and 3
  one list of both (`ALL_REQUESTS`). P2: `LoginSource` gains
  `DevicePassword.PRIVILEGED` (1 family) and `LocalAccounts` the members
  `ALSO_AFTER_REFUSAL` (1 by a word of its order, and 2 where a refusal goes
  on to the next entry) and `LOCAL_LOGINS_ONLY` (1).
  `OperatorLogin.get_login_after_refusal` reads `NEXT_ENTRY` on 2, of which 1
  has a setting that makes it `ENDS`; 5 read `ENDS`; on 1 it was not found and
  the member is refused. On the first 2, local accounts behind a server are
  `ALSO_AFTER_REFUSAL`, and `LOCAL_ACCOUNTS` is refused there per value. No
  member writes that setting (`GAPS.md`, 2027-01-01). P3: 5 can hold a server
  without a name; the orders (M109 and the three of `OperatorLogin`) give and
  take it as a `ServerById`, and no longer raise over it. P8: 4 have a form
  that takes a server's accounting port away (`NO_ACCOUNTING`), 1 of which
  refuses it where the accounting would go on at the default port; on 1 it was
  found for the older form of the entry only; on 1 every server has a port and
  the value is refused; 2 have no such setting per server.

  *Bindings, ports, peers, export, memory.* P4: 2 bind an access list to each
  range of remote-login lines (`ManagementBinding.line`), 5 to the whole
  device and 1 to an account; the 6 refuse a *line* per value. Lines of which
  some hold a list and others none count as different lists, so a read without
  a *line* raises, naming them. P5: with negotiation off and no speed or
  duplex, 2 document what the port runs at, 2 hold the form without saying it,
  2 cannot state it, the page of 1 asks for both values, and on 1 it was not
  found. P6: `BgpPeerStatus.remote_as` is `None` where the report gives no
  number; 1 documents that a disabled neighbour leaves the report
  (`bgp-protocol-design.md`, the delta of this date). P7: 3 name the source of
  a flow export by its interface only (`FlowExportConfig.source_interface`), 2
  take both forms, and 3 an address only. P10: 1 prints free and cached memory
  and an estimate, and nothing called shared; each figure is now reported by
  itself.

  *Capture and images.* P9: 4 end a capture after a time
  (`start_capture(duration_s=)`), and on 1 of them every capture ends by
  itself, so a call without a duration is refused there; 1 has a limit for its
  interactive form only, 2 have none, and on 1 it was not found. P11: on 1
  family, in one of its two modes, the activation restarts the device, which
  goes back to the old image unless the new one is committed within the time
  it gives (`commit_image`, the fifth staged member); 1 restarts by one of its
  two forms, 3 only by an option or another command, and 3 do not. No commit
  of a boot image was found on the other 7, which refuse `commit_image`.
  Where the only activation restarts the device, `upgrade_firmware` no longer
  has the order row M73 states (`SPLITS.md`, `DeviceLifecycle`, 2026-12-01).
  `finalize_boot` commits nothing.

  *Access lists.* P12, rows 16 and 17: a missing or empty list reads as an
  open part only where the family documents, or a device shows, that the
  traffic passes; 1 family admits every host by a missing list on one service
  and none on another, 1 is not restricted by an empty list, and 1 does not
  say. Writing back an open list sends nothing and leaves the open part as
  held.
  `set_acl` writes a non-empty list over such a slot also where the read
  raises (decided by the maintainer on 2027-01-01): a refusal would leave
  only the removal first, which opens the binding until the next write.
  *Zones* (row 13): 1 family holds its zones in a named container, which
  no member creates. Rows 4 to 12, 14, 15, 18 and 21 to 26 also change texts of
  members this archetype composes; the table of P12 and the proposal's
  "Outcome — the implementation" hold them. No row is added to §12:
  `get_login_after_refusal` and `commit_image` extend the protocols of rows M36
  and M26, and every other change is a field, a parameter, a value or a text of
  a placed member.

- **2027-01-02 — delta: router settings.** The router-settings proposal
  (`docs/proposals/2027-01-02-router-settings.md`, P1 to P6; its `feat:` PR)
  lets six records state a setting a router holds on the object. The records
  above and their deltas stand as written, and where they say otherwise this
  delta replaces them. Counts are of the eight router families, from the tables
  of the proposal; "not found" means that the cited pages do not say.

  *Interfaces and neighbours.* P1: `RoutedInterface.vrf` is stated on the
  interface on 5 and listed in the instance on 2; on 1 the instance is part of
  the interface's name. This ends the default-VRF scope for `RoutedInterfaces`,
  which the delta of 2026-12-26 kept, and closes `GAPS.md`, 2026-06-14, to which
  M42 points. A move to another instance takes the addresses away on 3, and on 1
  by an extract of the vendor's guide; on 1 they stay, and on 2 it was not
  found; on the 1 whose interface name holds the instance there is no move. The
  driver enters the addresses again, or refuses the move over a setting it
  cannot enter again. 6 hold one description on the interface, and 2 two texts,
  of which the field states one; 2 write a text by themselves where none is
  configured. P2: 7 hold a BGP password on the neighbour and on a group, 1 of
  them only from a later release, and 1 on the neighbour only.

  *Servers.* P3: 4 hold the source of the requests on the NTP server's entry, 3
  by an interface only and 1 in either form; the other 4 read `None` and refuse
  a value. P4: 5 hold a source on the syslog destination, and 7 a facility,
  which the line of 1 requires. P6: for RADIUS, 5 hold a source on the server
  and 1 on its scheme, and 5 hold a timeout on the server and 2 on a template or
  scheme; for TACACS+, 3 hold a source on the server and 2 on a template or
  scheme, and as many a timeout. `NO_OWN_SETTING` in `update_server` takes a
  held value away. A value held for the device, an instance, a group or several
  services reads `None` here (`GAPS.md`, 2027-01-02).

  *Hubs.* P5: 7 have hubs, and 3 of them hold the hub's tunnel address on its
  entry, of which 2 refuse the line without it; these 3 name a hub by the
  address or host name it is reached at. 4 print the tunnel address for a
  session.

  No row is added to §12: every change is a field, a parameter, a value or a
  text of a placed member.

### Exploration before the track (2026-08-20 to 2026-09-07)

**2026-09-07 — approval-team review against the three-family context.
Decision: accept-with-conditions; conditions applied in this revision.**

- Trigger restated as three families at public review-baseline generations;
  reviewed-family list ratified at eight; "market reference column" framing
  dropped (§1).
- Matrix re-run at eight columns with recounted denominators and per-cell
  sources; four Ekinops cells left ◐ pending verification (§2, §10).
- Cisco scoping recorded: autonomous mode only, controller mode is the
  appliance archetype, mode is an instance fact, classic IOS out, candidate
  datastore optional (§1, §8).
- Huawei scoping recorded: VRP5 reading of "5.17", VRP8 out pending
  confirmation, V200R0xx NETCONF caveat (§1, §11).
- Voice reframed from "deferred, low" to a fourth optional tier at priority
  medium (§4, §6, §12).
- Net-new list re-derived through the zero-contract-change test: core composes
  existing capabilities only; `ReachabilityProbe` and `FlowExport`
  GAPS-deferred; `InterfaceAdmin`, `StatefulFirewall`, `Qos`, `PacketFilterAcl`
  and `RouterNat` withdrawn as new protocols in favour of `RoutedInterfaces`
  (+ field), `FirewallZones`, `TrafficShaping`, `SwitchAcl` and `ApplianceNat`
  (§4, §5, §6).
- Management-plane and config-transaction notes rewritten (§2, §8).
- On-box packet capture moved from excluded to composed, with the traffic
  controller kept as the wire vantage of record (§6, §5) — a maintainer
  question at adoption ("why not support capture on these devices?") that
  the cross-vendor check answered in favour of inclusion.
- Sources section added (§10); open questions recorded (§11).

**2026-09-07 — appliance-overlap review (revision 3). Question put by the
maintainers: given the large functional overlap with the managed SD-WAN
appliance, and cloud management being an implementation aspect rather than a
protocol-shape aspect, are the shared capability protocols leveraged enough?
Answer: not yet; applied here.**

- §1 boundary restated by published operation set; management transport
  removed from the argument.
- `DhcpServer` (a CPE-provisioning server) replaced by `InterfaceDhcp`, which
  shares the appliance DHCP sub-models (§4, §5, §6).
- `WanEdgeRouterDevice` composes the appliance's WAN-edge surface: `uplinks`,
  `uplink_ports`, `l3_firewall` (derived as interface ACLs) and `sdwan_policy`
  (§4, §6).
- Second maintainer question — does the absence of a native SD-WAN policy
  object exclude implementing the surface for test purposes as a sequence of
  CLI steps? Answer: no; recorded as the general composition rule (§8) with
  its four conditions, applied to `sdwan_policy` (§6), verified by the
  composition-conformance test (§9).
- `SecuredRouterDevice` tier candidate reusing the appliance security bundles
  (§4, §6, §12); two matrix rows added with trigger-column sources (§2, §10).
- `ApplianceVlans` derivation note under LAN (§6); shared-with-appliance table
  (§5): all seventeen appliance members reused or derivable.

**2026-09-07 — two-level review (revision 4). Question put by the
maintainers: the appliance capabilities are aggregations of what a cloud
management layer executes, a subset of what console access allows; does it
have merit to design the shared functionality at the finer console
granularity as a white-box equivalent, letting a test suite select the
level? Answer: yes, in two of three forms; applied here.**

- The axis is intent versus mechanism, not cloud versus console; neither
  access path is a superset of the other, and the intent level is the
  intersection where tests port (§7).
- Two forms with merit, both under the existing `LEVELS.md` convention:
  raw-state reads that prove a composed write landed, and console-only levers
  (session reset, clear translations / security associations, forced track
  state). Mechanism-level configuration writes declined as protocols;
  cross-vendor-neutral primitives land at sea level on their own evidence.
- Level selection through the existing `isinstance` pin on the extension; no
  granularity flag; whole-list-replace stays black-box and console drivers
  diff.
- White-box candidate list recorded in §5 and §12 in the two kinds; §9
  composition conformance reads through the white-box reads once they land.

**2026-09-07 — mode-versus-levels correction (revision 5). Maintainer
observation: whether controller mode uses a controller and autonomous mode a
management plane is not relevant to the shape of the protocol; what is
relevant is the type of methods available to control the device, and that is
what the levels represent. Accepted; applied here.**

- Mode removed from the shape argument: the §1 class definition and the Cisco
  baseline no longer make mode an archetype boundary ("verified in autonomous
  mode" stays as provenance for the §2 cells); the core docstring and §1 drop
  the mode qualifier.
- The levels carry the type-of-methods distinction — sea-level intent writes
  and reads; white-box raw reads and exec levers. Which levels an instance
  offers is the set of extensions its driver satisfies; console availability,
  not mode, enables white box (§7).
- The residual per-instance fact is configuration ownership, published by
  `ConfigOwnership.manages_network`; write path and push latency are driver
  notes; a driver refuses local writes on a controller-owned box, never an
  archetype (§8).
- §11 question 2 now asks whether tests need writes on controller-owned boxes.
- Follow-up in the same review: the §1 device-class definition rewritten to
  define the class by the operations it publishes (interface administration,
  own-traffic capture, interface-bound filtering, on-box services), with the
  host-substrate exclusion stated by substrate and the review set separated
  from archetype membership; management transport moved out of the definition.
- Label sweep: "on-box-managed" dropped from the title and prose in favour of
  "managed router" (the registered name is already `managed_router`); the
  historical review records keep their wording.
- Maintainer observation: the §2 "management planes" paragraph described the
  implementation of an interface, not the methods the interfaces offer.
  Replaced by a note on what a matrix cell asserts (published operations,
  whichever plane); the transport facts and the OneOS6 licence flag folded
  into the §8 programmatic-transport bullet.
- `ApplianceUplinks` added to the de-brand-on-landing list beside
  `ApplianceNat`, with the rule stated: rename when the router composes the
  capability as its own surface; keep the name when it only derives a view
  (`ApplianceVlans`).
- Maintainer question: restructure `ApplianceVlans` onto `RoutedInterfaces` +
  `InterfaceDhcp`? Answer: yes as the end state, not now, never as an
  addition beside the folded record. Recorded in §12 as a SPLITS reshape
  candidate with its trigger and five prerequisites.
- Consistency pass over §6 against revisions 3–5: the chapter intro names the
  two later rules it now runs under; the interface-admin call records the
  consequences of a *configured* lever for controller-owned instances and
  act anchoring; the LAN side cross-references the reshape candidate; the
  WAN-edge surface counts `sdwan_policy` as its fourth member; the SD-WAN
  policy call drops the mode qualifier; the ACL call states that the tier's
  `L3Firewall` triad is a derivation, not a third shape; the capture call
  attributes the precedent to dashboard-only families, not the appliance
  class.
- Journey commentary removed from §6 (this section holds the record): each
  call now states its decision and, where one exists, the condition that
  would overturn it. The interface-admin pick is no longer "provisional":
  `RoutedInterfaces` + `enabled` is the decision, with the dynamic-addressing
  convention recorded and the §9 conformance run over four interface kinds
  as the overturn condition.
- Maintainer observation: "raw vendor text is allowed at the white-box level"
  conflicts with vendor-agnostic capability protocols. Traced to the
  `LEVELS.md` 2026-05-02 precedents (raw PHY dump, kernel filter dumps, raw
  conntrack table — opaque `str` on the Linux reference substrate) and
  restated precisely in §6 and §5: neutrality governs the contract at every
  level (verbs, return types, models, enums); a white-box payload is opaque
  substrate state and pins the test that reads it; structured operational
  state is preferred over CLI text where published.
- Consistency pass over §8: the overlay-name bullet generalised to "vendor
  and mechanism names never enter the contract, at either level"; the
  config-transaction bullet drops the mode qualifier, adds controller-owned
  writes as transactions and the list-replace-versus-diff note; a white-box
  bullet added for driver authors (satisfy or do not; console availability;
  opaque payload; structured state preferred).
- The on-box packet-capture call (§6) and the matching §5 paragraph rewritten
  to state the decision and its intent (device vantage beside the wire
  vantage of record) without the exclusion-and-reversal narrative.
- §5 restructured from "excluded host-substrate levers" into the boundary
  with the Linux twin, a two-way table mirroring the §5 appliance table; the
  white-box candidate list moved to §12 under `LEVELS.md`; §3 states the
  decision without the revision narrative; cross-references updated.

- **2026-09-27 — exploration: the charter operations and the pinned version
  lines.** Eighteen matrix rows added for the charter's class and deferred
  operations, and every column re-checked at its pinned version line, with a
  public source per cell (§2, §10). Maintainer decisions: the OneOS6 column
  cites official Ekinops material only — cells with no official
  command-level source are ◐¹ — and the OneOS6 floor stays the OneOS6
  generation.
