# Proposal: Wi-Fi values a device does not report

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `wifi-not-reported` — maintainer-originated: a test that reads a station or a Wi-Fi network can tell a value of the device from a value the device does not report, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

## Summary

`WifiStation` and `WifiBssConfig` have required fields that some devices do not report. A driver must still
fill them, so it returns `0`, the time of the read, or a usual value. A test cannot see the difference.

Nine fields become `… | None`, where `None` means "the device does not report it".

| Item | Record | Fields | In 0.13.0 | Mechanism |
| --- | --- | --- | --- | --- |
| P1 | `WifiStation` | `associated_since`, `tx_bytes`, `rx_bytes`, `tx_packets`, `rx_packets`, `tx_retries` | yes | deprecate, no period |
| P2 | `WifiBssConfig` | `mfp`, `dtim_period`, `captive_portal` | yes | deprecate, no period |

**All nine are released.** They change at once, under "The no-period exception" of
`docs/architecture/precise-types-design.md`. The driver rules (`docs/proposals/2026-12-24-driver-rules.md`,
P1, item 12, "Change at once") keep that exception as it is. It has two conditions, and each item proves them
per field. The same exception already covers `WifiRadioStats.tx_retries` and `tx_failed`.

**Order.** This change lands after the implementation of the driver rules.

**Evidence.** The families are the five reviewed families of the CPE gateway, the archetype whose reference
drivers fill these records. "Page" means that the family's own document or source shows it. "Driver" means
that only its reference driver does: a claim, not evidence. "n.e." means not established.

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
      associated_since: float | None  # Unix timestamp; None: not reported
      tx_bytes: int | None  # None: not reported, as for the four fields below
      rx_bytes: int | None
      tx_packets: int | None
      rx_packets: int | None
      tx_retries: int | None
  ```

  *Docstring of `WifiStation`*, **added** after the paragraph on the snapshots:

  > ``None`` in *associated_since*, in a byte or packet counter or in *tx_retries* means that the device does
  > not report the figure for a station. ``0`` is never a stand-in, and neither is the time of the read.
  > *tx_retries* is a count, never a share of recent packets.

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
  | RDK-B | **none** in the station table (page). The mesh controller of an optional build has `LastConnectTime` (page) [time of the read] | yes (page) | `Stats.RetransCount` (page) [another figure, see below] |
  | OpenWrt | n.e. [`0.0`] | yes (driver) | yes: `iw dev wlan0 station dump` "adds retry/fail counts" (page, as cited in the gateway's design) [`0`] |
  | RouterOS | yes, from `uptime` (page, as cited there) | yes (page, as cited there) | none (driver) [`0`] |
  | prplOS | yes, `AssociationTime` and `ConnectionDuration` (page) | yes (page) | `Tx_Retransmissions` (page) [another figure, see below] |

  *FRITZ!OS.* Three documents were searched for a figure per station: TR-064 WLANConfiguration (version 53),
  TR-064 Hosts (version 36) and the mesh topology schema 8.7. A station has an address, a state, a speed, a
  signal strength and a channel width. The packet totals of an access point are "always “0”" since FRITZ!OS
  8.10. The only byte counters in the schema are those of the WAN.

  *RDK-B and prplOS.* Both drivers fill `tx_retries` from `Retransmissions`. That is a number from 0 to 100;
  prplOS calls it "the percentage of tx retransmissions vs actual transmissions". It is not the count since
  the association that the record promises. Both families publish a count, so both drivers are corrected and
  neither returns `None`.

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

  *FRITZ!OS*: the three documents named in P1 have no word for any of the three settings.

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
- **The home-gateway records** (`docs/proposals/2026-12-25-home-gateway-records.md`). That proposal leaves
  `WifiStation` and `WifiBssConfig` to this one. This one leaves it `WpsState`, its other records, and the
  Wi-Fi passphrase it lists as out of scope. No field is in both.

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
- **Reference drivers.** All five follow before the `feat:` PR merges. The `None` values are those marked in
  the tables; where a check below is open, its last column applies.
- **Documents the `feat:` PR updates**: `precise-types-design.md` (two more instances of the exception),
  `precise-types-families.md` (its sentence on "the one released field"), `cpe-gateway-protocol-design.md`
  (a dated note) and `GAPS.md` (open points 2 and 3).

## Decisions reopened

None. "The no-period exception" is applied, not changed.

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** The exception and "Nothing derived" are applied as written.
2. **Vendor neutrality.** Each table lists all five gateway families. The access-point families of
   `precise-types-families.md` were not read for these fields.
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

1. **The proof for `associated_since`** rests on one family in a build without its optional mesh controller. *Recommendation*:
   accept it. The station table every build has shows no time, and a driver for it can only invent one. If not
   accepted, the field waits for the checks below and does not change in 0.14.0.
2. **The two meanings of `None` in `vlan_id` and `max_clients`.** *Recommendation*: a `GAPS.md` entry now, and
   a separate form after 0.14.0.
3. **Three fields that can be missing for some stations or networks only.** `rssi_dbm`: one family documents a
   value for "unknown". `bssid`: three drivers return `""` where the device shows none. `capability_flags`:
   four drivers return an empty list without saying whether the device reports any. The first condition is not
   shown for any of them. *Recommendation*: the same `GAPS.md` entry. The exception can still be used later if
   a check proves the condition.
4. **`set_security(mfp=…)` on a family without the setting.** The driver ignores the argument today.
   *Recommendation*: it refuses `OFF`, and `REQUIRED` where the mode does not imply it, as the driver rules ask
   (P7: "This family cannot do this value"). It accepts `OPTIONAL`, the default, and its docstring says that
   nothing is sent for it. No contract text changes.

## Device checks

| Check | Item | Until then |
| --- | --- | --- |
| On the family with a mesh list: what `last_connected` means for a connected station: the start of the association or the last contact | P1 | `associated_since` is `None` |
| On the same family: whether the mesh list has every associated station, with its signal and rates | — | the driver's signal and rates stay marked as not verified |
| On the family with a station dump: whether it gives an association time, and how it prints the retries | P1 | both are `None`, marked in the driver as not verified |
| On the family that reports an `uptime`: whether its station table prints a retry count | P1 | `tx_retries` is `None` |
| On the two families with a count of retransmissions: whether it starts with the association | P1 | the count is reported, marked in the driver as not verified |
