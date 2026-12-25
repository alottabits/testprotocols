# Proposal: Wi-Fi values a device does not report

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `wifi-not-reported` — maintainer-originated: a test that reads a station or a Wi-Fi network can tell a value of the device from a value the device does not report, before 0.14.0 |
| Round | 2 |
| Status | `accepted with conditions` |

## Summary

`WifiStation` and `WifiBssConfig` have required fields that some devices do not report. A driver must still
fill them, so it returns `0`, the time of the read, or a usual value. A test cannot see the difference.

Nine fields become `… | None`. `None` means that there is no value of the device to give, and never a guess.

| Item | Record | Fields | In 0.13.0 | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `WifiStation` | `associated_since`, `tx_bytes`, `rx_bytes`, `tx_packets`, `rx_packets`, `tx_retries` | yes | deprecate, no period |
| P2 | `WifiBssConfig` | `mfp`, `dtim_period`, `captive_portal` | yes | deprecate, no period |

**All nine are released.** They change at once, under "The no-period exception" of
`docs/architecture/precise-types-design.md`. The driver rules (`docs/proposals/2026-12-24-driver-rules.md`,
P1, item 12, "Change at once") keep that exception as it is. It has two conditions, and each item proves them
per field. The same exception already covers `WifiRadioStats.tx_retries` and `tx_failed`.

**Order.** This change lands after the implementation of the driver rules.

**Evidence.** The list that governs is the five reviewed families of the CPE gateway
(`docs/architecture/cpe-gateway-protocol-design.md`). Only `CpeGatewayDevice` and its deprecated predecessor
`CpeDevice` compose `WifiStations` and `WifiBss`, the capabilities that return the two records. The Wi-Fi
list of `docs/architecture/precise-types-families.md` was made for the vocabularies shared with access
points and clients. It was not read for these fields, and it cannot reverse the change: one reviewed family
without a value is enough for the exception. An access-point archetype would check its own families. "Page"
means that the family's own document or source shows it. "Driver" means that only its reference driver does:
a claim, not evidence. "n.e." means not established.

## Items

### P1 — model `WifiStation`: the figures a device does not report for a station

- **Item**: P1, model (`WifiStation`).
- **Need**: today six fields must hold a number.
  - *A test of the association time*: three of the five drivers have no time to report. Two return `0.0`,
    which reads as 1970. One returns the time of the read, so a station that never left seems to reconnect
    at every read.
  - *A test of traffic*: one family reports no counters per station. A test that sends traffic and compares
    `tx_bytes` sees 0 before and after, and reports that nothing was sent.
  - *A test of retries*: `0` reads as a perfect link on three drivers that read no count.

  "Nothing derived" (`docs/archetypes/README.md`) forbids a `0` or a guess. It asks for `None` where the
  record allows it, and otherwise for a refusal. Without this change one missing figure would therefore make
  the whole station list unreadable. No other member gives these figures.
- **Proposed design**: names, order and "required" stay. Only the types widen.

  ```python
  from dataclasses import dataclass

  @dataclass
  class WifiStation:  # the changed fields only
      associated_since: float | None  # Unix timestamp; None: see the docstring
      tx_bytes: int | None  # None: see the docstring, as for the four fields below
      rx_bytes: int | None
      tx_packets: int | None
      rx_packets: int | None
      tx_retries: int | None
  ```

  *Docstring of `WifiStation`*, **added** after the paragraph on the snapshots:

  > ``None`` in *associated_since*, in a byte or packet counter or in *tx_retries* means that the driver cannot
  > give the figure for a station: the device does not report it, or its form is not yet established. ``0`` is
  > never a stand-in, and neither is the time of the read. *tx_retries* is a count, never a share of recent
  > packets.

  This is the one meaning `admin_enabled: bool | None` already has (`precise-types-design.md`, "Added
  2026-12-20", item 2). A test does the same in both cases: it cannot judge the figure. A driver reads the
  figure where a page shows it. A `None` for want of evidence is listed with the driver as a check still to
  make.

  *Errors*: none new. A figure the device normally reports and prints in a form the driver cannot read raises
  the no-acknowledgement error, as today. It is not `None`.
- **Mechanism**: `deprecate`
  A retype of released fields under the no-period exception: no period and no register row. Its conditions:

  1. *A reviewed family reports no value.* The table under Neutrality evidence shows one from the family's own
     pages for each field, marked in bold. One family reports neither the four counters nor `tx_retries`.
     Another, in a build without the optional mesh controller, reports no `associated_since`.
  2. *No form of the released field can be kept.* All six are required. A second field beside each, or a new
     name for a period, leaves the released field required and still without a value to put in it.

  In addition, on every family where a value becomes `None`, the released value was invented.
- **Placement**: promote — `testprotocols.models.wifi`.
- **Affected**: `WifiStations.list_associated_stations` and `get_station`; no signature changes. No
  `testoperations` function reads the record.
- **Neutrality evidence**: what the device reports, and in brackets what the driver returns today.

  | Family | `associated_since` | Byte and packet counters | `tx_retries` |
  | --- | --- | --- | --- |
  | FRITZ!OS | n.e.: the mesh list has `last_connected`, "UNIX timestamp when this link was last connected" (page) [`0.0`] | **none** (page) [`0`] | **none** (page) [`0`] |
  | RDK-B | **none** in the station table (page). The mesh controller of an optional build names a `LastConnectTime`; its form is n.e. (page) [time of the read] | yes (page) | `Stats.RetransCount` (page) [another figure, see below] |
  | OpenWrt | n.e. [`0.0`] | yes (hostapd's `get_clients`, as checked in review 1) | yes: `iw dev wlan0 station dump` "adds retry/fail counts" (page, as cited in the gateway's design) [`0`] |
  | RouterOS | yes, from `uptime` (page, as cited there) | yes (page, as cited there) | none (driver) [`0`] |
  | prplOS | yes, `AssociationTime` and `ConnectionDuration` (page) | yes (page) | `Tx_Retransmissions` (page) [another figure, see below] |

  *FRITZ!OS.* Three documents were searched for a figure per station:
  - TR-064 WLANConfiguration, version 53, §2.20 to §2.23: a station has an address, a state, a speed, a signal
    strength and a channel width. The device list of §2.23 adds the channel and a guest mark. The packet
    totals of an access point (§2.27, §2.28) are "always “0”" since FRITZ!OS 8.10.
  - TR-064 Hosts, version 36, §2.10: a host entry has no counter and no association time.
  - The mesh topology schema 8.7 (path from TR-064 Hosts, §2.15): `node_links` has no counter. The only byte
    counters are those of the WAN (`wan_counters`).

  *RDK-B and prplOS.* Both drivers fill `tx_retries` from `Retransmissions`. That is a number from 0 to 100;
  prplOS calls it "the percentage of tx retransmissions vs actual transmissions". It is not the count since
  the association that the record promises. Both families publish a count, so both drivers are corrected and
  neither returns `None`.

  *Derived times.* prplOS publishes the timestamp itself, so its driver reads `AssociationTime` instead of
  subtracting `ConnectionDuration`. RouterOS gives a duration only. Its driver keeps the subtraction and cites
  the source for what `uptime` counts, as "Nothing derived" asks.

  *Documents*: OneWifi, `TR181-WiFi-USGv2.XML`; the RDK-B mesh controller, `tr_181.h`; prplOS `pwhm`,
  `wld_accesspoint.odl`; `docs/architecture/cpe-gateway-protocol-design.md`, source 26 of the OpenWrt and
  RouterOS lists.

  *Corpus impact*: all five families can implement the item.

### P2 — model `WifiBssConfig`: the settings a device does not report for a network

- **Item**: P2, model (`WifiBssConfig`), and one sentence each in `WifiBss.create_bss` and `set_security`.
- **Need**:
  - `dtim_period`: one family reports none. Its driver returns the constant 1.
  - `mfp`: the same family reports none. Its driver works it out from the security mode. A test that checks
    management-frame protection then passes or fails on the driver's table, not on the device.
  - `captive_portal`: four families report no portal for a network. Their drivers return "off". One of them
    has a portal function per interface, so "off" may even be false.
- **Proposed design**: names, order and "required" stay. Only the types widen.

  ```python
  from dataclasses import dataclass

  from testprotocols.models.wifi import MfpMode, WifiCaptiveConfig

  @dataclass
  class WifiBssConfig:  # the changed fields only
      mfp: MfpMode | str | None  # None: not reported, as for the two fields below
      dtim_period: int | None
      captive_portal: WifiCaptiveConfig | None
  ```

  *Docstring of `WifiBssConfig`*, **added** after the paragraph on ``enabled``:

  > ``None`` in *mfp*, *dtim_period* or *captive_portal* means that the device does not report the setting for
  > a BSS. It is never replaced by a usual value or by one worked out from *security_mode*. No member of
  > ``WifiBss`` takes ``None`` for these three: a caller that writes found values back leaves them out.
  >
  > *radius_server_name* is ``None`` when the mode is not an Enterprise one, and when the device does not name
  > the server of an Enterprise BSS; *security_mode* tells the two apart.

  The end of the comment on `radius_server_name`, "None when not Enterprise", becomes "None: see above".

  *Same docstring, the deprecation*, **replaced**: "each field narrows to its enum" becomes "each field narrows
  to its enum, *mfp* to ``MfpMode | None``".

  *Docstrings of `create_bss` and `set_security`*, **replaced**. Both say that, for a mode that requires
  protection, the paired read (``get_bss_config``) "reports ``REQUIRED``". Both become "reports ``REQUIRED``,
  or ``None`` where the device does not report the setting".

  **`None` in a request.** The record itself is never written: no member takes a `WifiBssConfig`. Its values go
  back one at a time, through `set_security(mfp=…)`, `set_dtim_period` and `set_captive_portal`, and these
  parameters do not accept `None`. That stays so. In a write, `None` has another meaning: it takes a setting
  away (`set_vlan`, `set_max_clients`), or stands for never-configured values (driver rules, P1, item 7). So
  "not reported" never enters a request, and a type checker reports the attempt. Nothing is lost: the family
  that reports no DTIM period cannot write one either, nor can the four write a portal.

  *Errors*: none new.
- **Mechanism**: `deprecate`
  A retype under the no-period exception, as P1. Its conditions:

  1. *A reviewed family reports no value.* One family reports none of the three, by its own pages (in bold).
  2. *No form of the released field can be kept.* All three are required, as in P1.

  In addition, on every family where a value becomes `None`, the released value was a constant or was worked
  out. For two security modes the worked-out `REQUIRED` agrees with the standard. It is still no report of
  what the device does.
- **Placement**: promote — `testprotocols.models.wifi`, `testprotocols.wifi_bss`.
- **Affected**: `WifiBss.list_bss` and `get_bss_config`. The register row of `WifiBssConfig.mfp` in
  `DEPRECATIONS.md` says that `None` stays when the text form goes. `testoperations.wifi_client.connect_wifi_client`
  is the one operation that reads the record. It reads `ssid` only and does not change.
- **Neutrality evidence**: what the device reports, and in brackets what the driver returns today.

  | Family | `mfp` | `dtim_period` | `captive_portal` |
  | --- | --- | --- | --- |
  | FRITZ!OS | **none** (page) [from the security mode] | **none** (page) [`1`] | **none** (page) [off] |
  | RDK-B | `MFPConfig` (page) | `X_CISCO_COM_DTIMInterval`, of the radio (page) | none (page) [off] |
  | OpenWrt | `ieee80211w` (driver) | `dtim_period` (page) | the `uspot` package (driver) |
  | RouterOS | `security.management-protection` (page) | `configuration.dtim-period` (page) | none on a network (page) [off] |
  | prplOS | `MFPConfig` (page) | `DTIMPeriod`, of the radio (driver) | none (page) [off] |

  *FRITZ!OS*: the three documents named in P1 have no word for any of the three settings. The settings of an
  access point are in TR-064 WLANConfiguration, §2.2, §2.13 and §2.17, and in its table of states, §3.

  *RouterOS* has HotSpot servers, and "One server runs on one interface". The Wi-Fi properties do not name
  one. `radius_server_name` is `None` there for an Enterprise network, since no network names its server
  (driver).

  *Documents*: as in P1; the RouterOS 7.26 CLI reference, `interface/wifi`, and the page of `ip/hotspot`;
  OpenWrt `mac80211.sh`.

  *Corpus impact*: all five families can implement the item.

## Out of scope

- **`rssi_dbm`, `tx_rate_mbps`, `rx_rate_mbps`.** One driver computes the first and copies one speed into the
  other two. The family's mesh list does report the signal in dBm and both rates (page), so the exception does
  not apply. This is work on the driver.
- **`vlan_id` and `max_clients`.** Their `None` means "untagged" or "no limit", and on some families also "not
  reported". A wider type does not separate the two. See open point 2.
- **The home-gateway records** (`proposal: home-gateway-records`, pull request #136, under review). That
  proposal leaves `WifiStation` and `WifiBssConfig` to this one. This one leaves it `WpsState`, its other
  records, and the Wi-Fi passphrase it lists as out of scope. No field is in both.

## Release and migration

- **In 0.14.0**, already a MINOR release. The changelog lists the fields under *Breaking for driver authors*.
- **Users of 0.13.0.** Code that builds either record keeps working. Code that reads one of the nine fields
  gets a type-check error until it handles `None`, and can receive `None` where it received an invented value:
  - `now - station.associated_since`: check for `None` first. A test for `0.0` tests for `None`.
  - `after.tx_bytes - before.tx_bytes`: where either is `None`, the test cannot judge the traffic from the
    station. It uses another observation or states that the family does not support the check.
  - `config.mfp == MfpMode.REQUIRED`: false for `None`. A test tells "not reported" from "not required".
  - `config.captive_portal.enabled`: check for `None` first.
  - `bss.set_dtim_period(name, config.dtim_period)`: skip the call for `None`.
- **Driver authors.** A driver that fills every field still conforms. A driver without a value returns `None`
  instead of a constant.
- **Consumer check.** The known consumers were searched. None reads either record, names one of the nine
  fields, or calls a member of `WifiStations` or `WifiBss`. One example device holds both capabilities as
  stubs that are not implemented.
- **Reference drivers.** All five implement both items before the `feat:` PR merges, in the plugin driver shape
  and with every call acknowledged (`docs/archetypes/README.md`, "The reference corpus"):
  - `None` where the tables show no value, never `0`, a constant or a value worked out from another field,
    unless the family's documentation states the relation, which the driver cites. Where a check below is open,
    its last column applies.
  - `tx_retries` from the count, not the 0 to 100 share, on the two families that publish both; from the
    station dump on the family that has one.
  - On that same family a station whose driver read failed has no figures. Its counters become `None`. Its
    signal and rates stay `0` until open point 3 is settled, and the driver lists that.
- **Documents the `feat:` PR updates**: `precise-types-design.md` (two more instances of the exception);
  `precise-types-families.md`, "Wi-Fi" (its sentence on "the one released field", which then says that the
  CPE gateway list evidences the new instances); `cpe-gateway-protocol-design.md` (a dated note); and
  `GAPS.md` (open points 2 and 3, and the two meanings of `radius_server_name`).

## Decisions reopened

None. "The no-period exception" is applied, not changed.

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** The exception and "Nothing derived" are applied as written.
2. **Vendor neutrality.** Each table lists all five gateway families. "Evidence" in the Summary says why that
   list governs.
3. **Placement ladder.** Rung 5. A driver alone cannot say "not reported" in a required `int`.
4. **Correct home.** `testprotocols`: the fields are there.
5. **Overlap with capability protocols.** None.
6. **Overlap with operations.** One operation reads `WifiBssConfig`, and only its `ssid`.
7. **One consumer, and why now.** Maintainer-originated; the evidence substitutes for a second consumer.
   0.14.0 is the first release with the gateway archetype whose drivers need the value.
8. **Every write verifiable.** No write changes. On the family that reports no `mfp`, its effect is not
   readable, and the read now says so (open point 4).
9. **Precise types.** An absent value is `X | None`.
10. **Proportionality.** Nine types and a few sentences. No new class and no runtime code.
11. **Method grain.** Not touched.
12. **Unambiguous members.** `None` has one meaning in each of the nine fields. In `radius_server_name` it has
    two, and *security_mode* tells them apart.

## Open points for the maintainer

Accepted by the maintainer as recommended, 2026-12-25.

1. **The proof for `associated_since`** rests on one family in a build without its optional mesh controller.
   *Recommendation*: accept it. The station table every build has shows no time, and a driver for it can
   only invent one. If not accepted, the field waits for the checks below and does not change in 0.14.0.
2. **The two meanings of `None` in `vlan_id` and `max_clients`.** *Recommendation*: a `GAPS.md` entry now, and
   a separate form after 0.14.0.
3. **Fields that can be missing for some stations or networks only.** `rssi_dbm`: one family documents a
   value for "unknown". `rssi_dbm` and the two rates: another gives none for a station whose driver read
   failed. `bssid`: three drivers return `""` where the device shows none. `capability_flags`:
   four drivers return an empty list without saying whether the device reports any. The first condition is not
   shown for any of them. *Recommendation*: the same `GAPS.md` entry. The exception can still be used later if
   a check proves the condition.
4. **`set_security(mfp=…)` on a family without the setting.** The driver ignores the argument today.
   *Recommendation*: it refuses `OFF`, and `REQUIRED` where the mode does not imply it, as the driver rules ask
   (P7: "This family cannot do this value"). It accepts `OPTIONAL` and sends nothing for it. That is a stated
   deviation (driver rules, P1, item 2), forced by the released default: it is in the driver's docstring and
   listed in the `feat:` PR. No contract text changes.

## Device checks

Each `None` in the last column is listed with its driver as a check still to make.

| Check | Item | Until then |
| --- | --- | --- |
| On the family with a mesh list: what `last_connected` means for a connected station: the start of the association or the last contact | P1 | `associated_since` is `None` |
| On the same family: whether the mesh list has every associated station, with its signal and rates | — | the driver's signal and rates stay marked as not verified |
| On the family with a station dump: whether it gives an association time | P1 | `associated_since` is `None` |
| On the same family: how the dump prints the retries | P1 | the count is read, marked in the driver as not verified |
| On the family with an optional mesh controller: what its `LastConnectTime` holds, and in which unit | P1 | `associated_since` is `None` in every build |
| On the family that reports an `uptime`: whether its station table prints a retry count | P1 | `tx_retries` is `None` |
| On the two families with a count of retransmissions: whether it starts with the association | P1 | the count is reported, marked in the driver as not verified |

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1, P2) | The second way. The CPE gateway list governs, since only the two CPE archetypes compose the capabilities that return these records. The `feat:` PR says so in the Wi-Fi section it edits. | Summary, "Evidence"; Release and migration |
| C2 (P1) | Both ways. A driver reads the figure where a page shows it, the retry count of the station dump included. For the cells that stay open, the docstring takes the review's wording, and each is listed as a check. | P1 *Proposed design*; Device checks |
| C3 (P1, P2) | Stated as asked, for all five drivers. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | `OPTIONAL` with nothing sent is named as a stated deviation. The default stays: removing it is a change of its own. | Open point 4 |
| N2 | A line in the same `GAPS.md` entry. | Release and migration |
| N3 | The case is named, and open point 3 covers it. | Release and migration; open point 3 |
| N4 | The published timestamp is read where there is one. The other family has a duration only. | P1 *Neutrality evidence*, "Derived times" |
| N5 | Cited by pull request #136, under review. | Out of scope |
| N6 | A section reference per claim. | P1 and P2 *Neutrality evidence* |

## Outcome

Decided by the maintainer on 2026-12-25, after the second review, which accepted both items with one condition
on the `feat:` PR. Each item is accepted with the condition its row binds.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-25 | condition C1 of the second review: every reference driver of the CPE gateway archetype (5 of 5) implements the item before merge (Release and migration, *Reference drivers*), with each `None` for want of evidence listed as a check (Device checks); the second review's note N1, folded in this revision |
| P2 | accepted with conditions | 2026-12-25 | condition C1 of the second review: every reference driver of the CPE gateway archetype (5 of 5) implements the item before merge (Release and migration, *Reference drivers*); the stated deviation of open point 4, listed in the PR |

The open points for the maintainer are accepted as recommended.

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Both conditions of the no-period exception hold per field and the ladder is walked; the docstring gives `None` one meaning while the planned driver values give it a second ("not yet established"), and the Wi-Fi domain's recorded family list was not used |
| P2 | accept with conditions | yes | Both conditions hold on one family's own pages, `None` never enters a request, and the paired writes are already refused where the read becomes `None`; the family-list point of P1 applies |

The diff is the one added file under `docs/proposals/`, as `KIND=proposal` expects. The reference corpus is `main` at 82152e3.

### 0. Neutrality

Met. Product, tool and document names (the five gateway families, TR-064, OneWifi, `iw`, `uspot`, `mac80211.sh`) appear only in the two Neutrality evidence blocks. The rest of the document says "one family", "the family with a mesh list" and so on. It contains no organisation, site, host, address, person or ticket identifier. The use-case id is allowed.

### 1. Recorded decisions

- **"The no-period exception"** (`docs/architecture/precise-types-design.md`, "The contract model") is applied, not reopened. Its first condition, "a reviewed family reports no value", is shown per field against the family's own pages:
  - `associated_since`: one family's station table. I checked the published OneWifi `TR181-WiFi-USGv2.XML` (develop): its `AccessPoint.{i}.AssociatedDevice.{i}` and `Stats` objects hold no association-time or duration parameter.
  - The four counters and `tx_retries`: the family whose station list holds address, state, speed, signal and width only. The design's own §8 per-family notes say the same for that column: "the association time, the byte, packet and retry counters are not published (0)".
  - `mfp`, `dtim_period`, `captive_portal`: the same family, by its pages. For `captive_portal`, three more families as well.

  The second condition (a twin field or a rename leaves the released field required and still unfillable) is argued. It matches the three recorded instances.
- **"Nothing derived"** (`docs/archetypes/README.md`) is cited correctly as the reason the released `0` and time-of-read values are defects.
- **Driver rules** (`docs/proposals/2026-12-24-driver-rules.md`, accepted): item 12 "Change at once" keeps the exception as it is, as the document says. The error terms used (the no-acknowledgement error; P7 "This family cannot do this value") are that proposal's.
- **"Decisions reopened: None"** is accurate.

### 2. Vendor and tool neutrality

The Wi-Fi domain has a recorded reviewed-family list: `docs/architecture/precise-types-families.md` §2 "Wi-Fi". It is standards first (Data Elements v3.0, EasyMesh v6.1, TR-181 Device:2.21) and holds five independent sources. The document says "this document records each list … so that the next change in the domain is checked against the same families", and "the next change in the domain counts them as five".

The proposal checks the five CPE gateway families instead. Reviewer question 2 says outright that the access-point families "were not read for these fields". That is stated, not silent, and it is a reasonable choice: `CpeDevice` and `CpeGatewayDevice` are the only archetypes that compose `WifiBss` and `WifiStations`, and the gateway list is ratified in `cpe-gateway-protocol-design.md`. But it departs from a recorded rule without saying which list governs or why. The `feat:` PR will also edit the Wi-Fi section of `precise-types-families.md` (its sentence on "the one released field") to cite instances that section's families never checked.

The first condition of the exception is already met by one gateway family, so the Wi-Fi list cannot reverse the widening. It can affect what `None` means (question 12), and the record has to be consistent. See C1.

The gateway evidence itself holds up against the public record. The bracketed "returns today" values match the design's §8 notes for each column:
- association time `0` on two columns and the time of the read on one;
- retries `0` on three;
- DTIM `1`, MFP derived from the security mode, and the portal "off" on the families named.

I also checked hostapd's `get_clients` reply at the openwrt-24.10 tag (`ubus.c`, `hostapd_bss_get_clients`): it holds `bytes`, `packets`, `rate`, `airtime` and `signal`, with no connected time and no retry field. That agrees with the proposal's "n.e." for `associated_since` there, and with `iw … station dump` being a different source for retries.

### 3. Placement ladder walked

Met. Rung 5 `deprecate`, under the no-period exception, for both items.
- Rung 1 fails: a driver cannot say "not reported" in a required `int`, `float` or record.
- Rung 3 (a defaulted twin) fails for the reason the exception records: the released field stays required.
- No cheaper rung fits.
- The named Mechanism matches the design: types widen in place, names, order and requiredness kept.

`testoperations` callers: `INDEX` lists `connect_wifi_client` and `scan_ssid` in `testoperations.wifi_client`. `connect_wifi_client` reads `get_bss_config(bss_name).ssid` only, which I verified in the source. No operation reads `WifiStation`. So no fallback is needed for the period.

### 4. Correct home

`testprotocols`: the fields are there. No logic is added.

### 5. Overlap with capability protocols

None. `WifiRadioStats` carries per-radio counters (a different scope, already widened under the same exception). `WifiMesh` carries links and nodes, not per-station counters. `HostTable` carries no Wi-Fi figures.

### 6. Overlap with operations

None. One operation reads `WifiBssConfig`, and only `ssid`.

### 7. One consumer, and why now

Accepted substitute: the neutrality evidence across the five ratified gateway families, plus the reference corpus. The trigger is 0.14.0, the first release with the gateway archetype whose drivers fill these records.

**Corpus impact**: `WifiStations` and `WifiBss` are reached by the CPE gateway archetype. A widening to `… | None` can be implemented by all 5 of its 5 reference families. That is above the core threshold, so the item may bind every reference driver before the `feat:` PR merges (C3).

### 8. Every write verifiable

Members judged, with `get_bss_config` as their paired read:
- **`set_security(mfp=…)`**
- **`create_bss(mfp=…, dtim_period=…)`**
- **`set_dtim_period`**
- **`set_captive_portal`**

Where the read now becomes `None`, the design's §9 table already records the matching write as refused:
- the family without the three settings raises `set_dtim_period`, `set_captive_portal` and `create_bss`;
- the portal raises on every column but one.

So no write loses a read it had, and the proposal's claim "nothing is lost" holds.

The one write whose effect becomes unreadable is `set_security(mfp=…)` on the family that reports no MFP setting. The document says so (reviewer question 8, open point 4), so this is not an unstated indirect confirmation. See N1 for the default value.

The two docstring sentences P2 replaces ("reports `REQUIRED`, or `None` where the device does not report the setting") promise the read, not the device state. That is correct.

### 9. Precise types

Met.
- `float | None` and `int | None`, with the absence meaning stated.
- `MfpMode | str | None` keeps the C4 period form and narrows to `MfpMode | None`, and the register row is named under Affected.
- `WifiCaptiveConfig | None` is a record, not a sentinel.

Existing imprecise members the item does not touch: `bssid`'s `""` and `capability_flags`' empty list, both listed as open point 3. They are notes, not conditions.

### 10. Proportionality

Yes, proportionate. Nine annotations and docstring sentences: no runtime code (C1, C5), no enum, no new member, no period.

What a type checker catches afterwards: a caller that does arithmetic or comparisons on a figure the device may not report (`now - associated_since`, `after.tx_bytes - before.tx_bytes`, `config.captive_portal.enabled`). A driver can now return the truth instead of `0`.

Cost: a `None` check in consumers that read these fields. The consumer check reports none today.

### 11. Method grain

No finding. No member is added or changes behaviour. `set_dtim_period` writes the radio's value on two families, so other networks on the radio are affected. That is a shared value under driver-rules item 5 (written, and the shared place stated), not a split.

### 12. Unambiguous members

The method, applied to each changed field.

(a) The values that can stand for "nothing":

- **P1, the six `WifiStation` fields.** The proposed docstring gives `None` one meaning: "the device does not report the figure for a station". The document's own plan produces `None` in a second situation, a figure whose form is not established or which a page shows and the driver does not read:
  - **Its table, OpenWrt `tx_retries`:** "yes … (page)". Yet its device-check table says that until the check, "both are `None`". "Release and migration" makes that last column bind the drivers.
  - **`associated_since`:** "n.e." on two families, `None` until checked.
  - **RouterOS `tx_retries`:** "none (driver)", which by the document's own legend is "a claim, not evidence".

  On those cells the docstring would be false. The test-side handling is the same (the test cannot judge), so a tag is not needed. The fix is the meaning the contract already uses for the same situation: `admin_enabled: bool | None`, "the family publishes no state for it, or its form is not yet established. It is never a guess" (`precise-types-design.md`, "Added 2026-12-20", item 2). Each not-established `None` is then listed with the driver as a check still to make, as "Nothing derived" asks for a refusal made for want of evidence. See C2.

  `0` now means a real zero.
- **P2, the three `WifiBssConfig` fields.** Every `None` cell in P2's table is backed by the family's pages. "Does not report the setting" is the one situation, so there is no finding.
- **`radius_server_name`.** The item restates its comment: `None` for "not Enterprise" and for "Enterprise, server not named", told apart by `security_mode`. That second situation already exists in the released driver of one column. Stating it is an improvement, and no test can misread it because the discriminator is in the same record. See N2.
- **`vlan_id` and `max_clients`.** These carry a second meaning of `None` in released fields the item does not change. Correctly left to `GAPS.md` (open point 2); correcting them is rung 5.

(b) No enum is filled from device words by this item.

(c) Defaults:
- `create_bss(mfp="optional", dtim_period=2)` and `set_security(mfp="optional")` are released defaults. `dtim_period` is moot where `create_bss` is refused whole.
- `mfp`'s default is a defaulted choice on the family that reports no MFP setting. It is in a released parameter the item does not retype, so it is a note naming rung 5 (N1).

(d) No key changes.

(e) One form per concern on every family: no finding.

(f) No complete-list write: no finding.

(g) No read leaves objects out: no finding.

(h) The DTIM period is one radio value read through several networks. Driver-rules item 5 covers it: no finding.

### Conditions

- **C1 (P1, P2):** Settle which reviewed-family list governs, so that the record is consistent. Do one of the following:
  - add the Wi-Fi domain's five sources (`precise-types-families.md` §2, standards first: TR-181 `AssociatedDevice` and the Data Elements STA object) to both tables, with "n.e." allowed per cell; or
  - state in the proposal why the CPE gateway list governs for these two records (they are composed only by the CPE archetypes).

  Either way, the `feat:` PR's edit to `precise-types-families.md` §2 must say which list evidences the new instances.
- **C2 (P1):** Make the `WifiStation` docstring sentence state the cannot-tell meaning the planned driver values have, following `admin_enabled`. For example: "``None`` … means that the driver cannot give the figure for a station: the device does not report it, or its form is not yet established. ``0`` is never a stand-in, and neither is the time of the read." Each `None` returned for want of evidence (the open device checks) must be listed with its driver as a check still to make. The alternative is for the driver to read the figure where a page shows it, OpenWrt's retry count included.
- **C3 (P1, P2):** Every reference driver of the CPE gateway archetype (5 of 5) implements both items before the `feat:` PR merges. Each driver must:
  - return `None` where the tables say so, never `0`, a constant or a value worked out from another field;
  - fill `tx_retries` from the count, not the 0–100 share, on the two families that publish both;
  - keep the plugin driver shape and acknowledge every call, as `docs/archetypes/README.md`, "The reference corpus", requires.

### Notes

- **N1 (P2):** Open point 4, `set_security(mfp=…)` on the family that reports no MFP setting. Refusing `OFF`, and `REQUIRED` where the mode does not imply it, matches driver-rules P7. Accepting `OPTIONAL` while sending nothing is a deviation, because the call then returns normally with no acknowledgement for that argument. It is forced by the released default `mfp="optional"`. List it as a stated deviation (driver-rules item 2) in the `feat:` PR. Removing the default would be the contract-level fix, at rung 5.
- **N2 (P2):** `radius_server_name` keeps two meanings of `None`, discriminated by `security_mode`. That is acceptable as stated. If a test ever needs the distinction without reading the mode, a tag is the rung 3 or 5 follow-up. Consider a line in the same `GAPS.md` entry.
- **N3 (P1):** Under *Reference drivers*, name the OpenWrt case where a station's driver read fails (design §8, column 2: "no signal or counters (0)"). Its counters become `None`. Its signal and rates stay `0` until open point 3 is settled.
- **N4 (P1):** `associated_since` is worked out as "now minus a duration" on two families. One of them publishes `AssociationTime` directly, by the proposal's own table. Reading the published timestamp avoids the subtraction that "Nothing derived" asks a driver to justify.
- **N5:** "Out of scope" cites `docs/proposals/2026-12-25-home-gateway-records.md`, which is not on public `main`. Cite its pull request, or mark it as under review, so the cross-reference resolves.
- **N6 (P1):** The FRITZ!OS TR-064 WLAN document could not be fetched for this review (the publisher's URL returns 404). The counter and retry claims were checked against the design's §8 column notes instead. A section reference per claim in the *FRITZ!OS* paragraph would make the evidence self-standing.

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 67e42ef; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C1 and C2 of the prior review are met: the governing list is stated and the docstring takes the cannot-tell meaning, with each open `None` listed as a device check; only the reference-driver condition remains, and only the `feat:` PR can discharge it |
| P2 | accept with conditions | yes | The governing-list statement covers P2 as well; the rest is carried from 67e42ef; the reference-driver condition is deferred to the `feat:` PR |

The delta changes only `docs/proposals/2026-12-25-wifi-not-reported.md`, which is the PR's one file. It answers the three prior conditions and the six notes, and appends the round-1 review response. It adds no member, signature, placement or recorded decision, so no item escalates.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-25-wifi-not-reported.md:29` (the CPE gateway list governs, and why), `:248` (the `feat:` PR's edit to `precise-types-families.md`, "Wi-Fi", says that list evidences the new instances), `:261` |
| C2 | met | `pr-head/docs/proposals/2026-12-25-wifi-not-reported.md:71` (the docstring's cannot-tell meaning), `:76` (tied to `admin_enabled`), `:298` and `:302`–`:307` (each open `None` listed as a check), `:244` (the OpenWrt retry count is read from the station dump) |
| C3 | deferred | `pr-head/docs/proposals/2026-12-25-wifi-not-reported.md:240`–`:247`. The document now states the condition in full for all five drivers. Only the `feat:` PR can discharge it, so it is repeated below as C1 |

### 0. Neutrality

Still met. The new family and document names (TR-064 section numbers, hostapd's `get_clients`, `AssociationTime`, `LastConnectTime`, `uptime`) all appear inside the two Neutrality evidence blocks. The new text under Summary, Release and migration and Device checks says "the family with a station dump", "the family that reports an `uptime`" and so on. The pull-request number #136 in "Out of scope" is a public cross-reference, not a ticket identifier.

### 1. Recorded decisions

Carried from 67e42ef. One check on the new "Derived times" paragraph: the RouterOS driver keeps `now − uptime` and cites what `uptime` counts. "Nothing derived" (`docs/archetypes/README.md`) allows that: "unless the family's documentation states the relation, which the driver then cites". The prplOS driver now reads `AssociationTime` directly, so it derives nothing.

### 2. Vendor and tool neutrality

C1 is answered with its second option. "Evidence" (line 29) names the CPE gateway's five reviewed families as the list that governs. It also says why: only `CpeGatewayDevice` and `CpeDevice` compose `WifiStations` and `WifiBss`. I confirmed this in `public-main` (`devices/cpe_gateway.py` and `devices/cpe.py` are the only archetypes that declare either capability). The proposal also notes that the Wi-Fi list of `precise-types-families.md` §2 cannot reverse the change. That list's own text binds "the next change in the domain" to its five sources. The proposal records the departure, gives the reason, and has the `feat:` PR write it into that section (line 248). So the record stays consistent.

The FRITZ!OS evidence now cites a section for each claim (TR-064 WLANConfiguration §2.20–§2.23, §2.27–§2.28; Hosts §2.10 and §2.15; settings §2.2, §2.13, §2.17 and §3). The verdict does not depend on those sections. The decisive claims were checked in round 1 against the design's §8 column notes.

### 3. Placement ladder walked

Carried from 67e42ef: rung 5 `deprecate` under the no-period exception. The delta changes no Mechanism.

### 4.–6. Correct home; overlap with capability protocols; overlap with operations

Carried from 67e42ef.

### 7. One consumer, and why now

Carried from 67e42ef. Corpus impact is unchanged: all 5 of the CPE gateway archetype's 5 reference families can implement both items. The reference-driver condition stays (C1 below).

### 8. Every write verifiable

Carried from 67e42ef. Open point 4 now states the `OPTIONAL`-with-nothing-sent case of `set_security(mfp=…)` as a stated deviation under driver rules P1 item 2. That deviation goes in the driver's docstring and in the `feat:` PR. This answers prior N1, and the contract text does not change.

### 9. Precise types

Carried from 67e42ef.

### 10. Proportionality

Carried from 67e42ef: yes. The delta changes docstring wording only.

### 11. Method grain

Carried from 67e42ef: no finding.

### 12. Unambiguous members

(a) **P1, the six `WifiStation` fields.** The new docstring sentence (line 71) gives `None` one meaning, the cannot-tell one: "the driver cannot give the figure for a station: the device does not report it, or its form is not yet established". The contract already uses this meaning for `admin_enabled`. Every `None` cell in the plan now falls under it:
- `associated_since` on the family with a mesh list, the family with a station dump, and the family with an optional mesh controller. All three are now `None` until a check, and each is listed (lines 302, 304, 306).
- `tx_retries` on the family that reports an `uptime`: a driver-only claim, listed (line 307).
- The counters and retries on the family with no per-station figures: backed by its pages.

The OpenWrt retry count is now read from the station dump, the page that shows it. Line 305 gives that driver's check, and `0` is no longer returned there. The Errors paragraph still separates a figure the driver cannot parse (the no-acknowledgement error) from a figure that is not reported (`None`). So `None` has no second meaning, and `0` means a real zero. No finding.

P2's three fields, `radius_server_name`, `vlan_id` and `max_clients` are carried from 67e42ef. The `radius_server_name` line is now planned for the `GAPS.md` entry (line 251).

(b)–(h) Carried from 67e42ef: no finding.

### Conditions

- **C1 [was C3] (P1, P2):** Before the `feat:` PR merges, every reference driver of the CPE gateway archetype (5 of 5) implements both items, as the document now states under *Reference drivers*. Each driver must:
  - return `None` where the tables show no value, or where a device check is open. It never returns `0`, a constant, or a value worked out from another field without a cited relation.
  - fill `tx_retries` from the count: not the 0–100 share on the two families that publish both, and from the station dump on the family that has one.
  - list each `None` returned for want of evidence as a check still to make.
  - keep the plugin driver shape and acknowledge every call (`docs/archetypes/README.md`, "The reference corpus").

### Notes

- **N1 (P1):** The first bullet under *Reference drivers* (line 242) says "never … a value worked out from another field". The RouterOS `associated_since` is exactly that, and it is allowed because "Derived times" cites the relation. Adding "unless the family's documentation states the relation, which the driver cites" to the bullet would stop the `feat:` reviewer from reading the two as a conflict.

---

## Review response (testprotocols review team, 2026-12-25)

Not a status refresh: the delta records the maintainer's Outcome, but that Outcome and the Status line mark both items `accepted`. The review they record decided both as accept with conditions. This raises a new condition (C2), so this review counts as a round, round 3 of the README's three.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | The design is carried from e28c1c1; the reference-driver condition stays deferred to the `feat:` PR (C1); the Outcome and Status must record the decision as accepted with conditions (C2) |
| P2 | accept with conditions | yes | Carried from e28c1c1; C1 deferred as for P1; C2 as for P1 |

The delta changes only `docs/proposals/2026-12-25-wifi-not-reported.md`, the PR's one file. It does five things: sets the Status to `accepted`, folds the prior note N1 into the *Reference drivers* bullet, records that the maintainer accepted the open points as recommended, adds an **Outcome** section, and appends the prior review. It adds no member, signature, placement or recorded decision, so no item escalates.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | `pr-head/docs/proposals/2026-12-25-wifi-not-reported.md:240`–`:247` (the condition as stated for all five drivers), `:337`–`:338` (the Outcome names it as what binds the `feat:` PR for each item). Only the `feat:` PR can discharge it, so it is repeated below as C1 |

### 0. Neutrality

Still met. The new text (lines 242–244, 280, 330–340) names only public terms: the CPE gateway archetype, its reference-driver count, the review's condition and note numbers, and the document's own sections. It names no family, organisation, host or person.

### 1. Recorded decisions

Carried from e28c1c1. The folded N1 wording (lines 242–243), "unless the family's documentation states the relation, which the driver cites", repeats the exception in "Nothing derived" (`docs/archetypes/README.md`). It does not widen that exception. The bullet and the "Derived times" paragraph now agree.

Line 280 accepts the open points as recommended. Each recommendation was already part of the reviewed design: open point 1, `associated_since` changes in 0.14.0; open points 2 and 3, the planned `GAPS.md` entry; open point 4, the stated deviation of `set_security(mfp=…)` with no contract change. So the acceptance reopens nothing and adds no design.

### 7. One consumer, and why now

Carried from e28c1c1. Corpus impact is unchanged: all 5 of the CPE gateway archetype's 5 reference families can implement both items. The reference-driver condition stays (C1 below).

### 8. Every write verifiable

Carried from e28c1c1. The stated deviation of open point 4 is now also named in the P2 Outcome row as binding the `feat:` PR (line 338). That matches what the prior review accepted.

### 9. Precise types

Carried from e28c1c1.

### 10. Proportionality

Carried from e28c1c1: yes.

### 11. Method grain

Carried from e28c1c1: no finding.

### 12. Unambiguous members

Carried from e28c1c1: no finding. The folded N1 wording keeps a derived `associated_since` tied to a cited relation, so `None` keeps its single cannot-tell meaning.

### Outcome

The Outcome gives every item a decision and a date (lines 337–338). Each row also names the prior review's C1 as what binds the `feat:` PR. The opening sentence (line 332) says the review "accepted both items with one condition".

But the Decision cells say `accepted`, and so does the Status line (line 8). The review being recorded decided both items as accept with conditions. The README offers `accepted with conditions` as a distinct Status (`docs/proposals/README.md`, the header table). Merged proposals keep the two apart:
- `2026-12-24-driver-rules.md` was accepted with no condition, and records `accepted`.
- `2026-12-17-static-route-base-fields.md` and `2026-12-11-reversible-writes.md` carried conditions, and record `accepted with conditions` in both the Status line and every Outcome row.

As it stands, the Status and Decision cells raise both items above their review decision. Someone reading the Status alone would take the proposal as unconditioned while a condition still binds the `feat:` PR. That is C2.

### Conditions

- **C1 [was C1] (P1, P2):** Before the `feat:` PR merges, every reference driver of the CPE gateway archetype (5 of 5) implements both items, as *Reference drivers* states. Each driver must:
  - return `None` where the tables show no value, or where a device check is open. It never returns `0`, a constant, or a value worked out from another field without a cited relation.
  - fill `tx_retries` from the count: not the 0–100 share on the two families that publish both, and from the station dump on the family that has one.
  - list each `None` returned for want of evidence as a check still to make.
  - keep the plugin driver shape and acknowledge every call (`docs/archetypes/README.md`, "The reference corpus").
- **C2 (P1, P2):** Record the decision the review gave. Change three things:
  - the Status at line 8 to `accepted with conditions`;
  - the Decision cells at lines 337 and 338 to `accepted with conditions`;
  - the sentence "Both items are accepted" at line 333 to say that each item is accepted with the condition its row binds.

  The Binds column already holds the right content and needs no change.

---

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 3886471; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C2 of the prior review is met: the Status, the Outcome sentence and the P1 Decision cell now say `accepted with conditions`; the reference-driver condition stays deferred to the `feat:` PR (C1) |
| P2 | accept with conditions | yes | C2 met as for P1 (the P2 Decision cell); C1 deferred as for P1; the rest carried from 3886471 |

The delta changes only `docs/proposals/2026-12-25-wifi-not-reported.md`, the PR's one file, in four lines: the Status (line 8), the second sentence of the Outcome (line 333), and the two Decision cells (lines 337 and 338). These are the three changes C2 listed, and nothing else. The Binds column, the item text and the open points are unchanged. It adds no member, signature, placement or recorded decision, so no item escalates and no new condition arises.

### Prior conditions

| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | deferred | `pr-head/docs/proposals/2026-12-25-wifi-not-reported.md:240`–`:247` (the condition as stated for all five drivers), `:337`–`:338` (the Outcome names it as what binds the `feat:` PR for each item). Only the `feat:` PR can discharge it, so it is repeated below as C1 |
| C2 | met | `pr-head/docs/proposals/2026-12-25-wifi-not-reported.md:8` (Status `accepted with conditions`), `:333` ("Each item is accepted with the condition its row binds."), `:337` and `:338` (Decision `accepted with conditions` for P1 and P2) |

### 0. Neutrality

Still met. The changed lines contain only status words and the document's own wording. They name no family, organisation, host or person.

### 1. Recorded decisions

Carried from 3886471. The Status and the Outcome now record what the second review decided, accept with conditions for both items. That matches the README's header-table vocabulary (`docs/proposals/README.md`) and the merged precedents `2026-12-17-static-route-base-fields.md` and `2026-12-11-reversible-writes.md`. No item is now recorded above its review decision.

### 7. One consumer, and why now

Carried from 3886471. Corpus impact is unchanged: all 5 of the CPE gateway archetype's 5 reference families can implement both items. The reference-driver condition stays (C1 below).

### 8. Every write verifiable

Carried from 3886471.

### 9. Precise types

Carried from 3886471.

### 10. Proportionality

Carried from 3886471: yes. The delta changes no type.

### 11. Method grain

Carried from 3886471: no finding.

### 12. Unambiguous members

Carried from 3886471: no finding.

### Outcome

The Outcome now gives each item a decision that matches the review table (`accepted with conditions` for P1 and P2) and a date (2026-12-25). Each row names the condition that binds the `feat:` PR. The opening sentence and the Status line agree with the rows.

### Conditions

- **C1 [was C1] (P1, P2):** Before the `feat:` PR merges, every reference driver of the CPE gateway archetype (5 of 5) implements both items, as *Reference drivers* states. Each driver must:
  - return `None` where the tables show no value, or where a device check is open. It never returns `0`, a constant, or a value worked out from another field without a cited relation.
  - fill `tx_retries` from the count: not the 0–100 share on the two families that publish both, and from the station dump on the family that has one.
  - list each `None` returned for want of evidence as a check still to make.
  - keep the plugin driver shape and acknowledge every call (`docs/archetypes/README.md`, "The reference corpus").

### Notes

- **N1:** The review response of 3886471, the one that raised the Status point, is not yet in the document. The two earlier responses are appended (lines 342 and 505). `docs/proposals/README.md` ("The review response") asks for each block to be appended verbatim, and the document is the record. Append that response and this one before merge. Doing so changes only the record.
