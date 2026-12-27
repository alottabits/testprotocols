# Proposal: the burst of a rate limit

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `burst-size` — maintainer-originated: a test sees and sets how much a rate limit lets through at once |
| Round | 1 |
| Status | `under review` |

## Summary

A limit of 10 Mbit/s can let 5 MB through at once before it holds traffic to its rate. A test of 10 seconds then
measures 14 Mbit/s. The read shows 10 Mbit/s, and nothing in the record says why (`packages/testprotocols/GAPS.md`,
2026-12-14; `TrafficShaping`, class docstring).

| Item | Subject | Mechanism |
| --- | --- | --- |
| P1 | `ShapingRule.limit_burst`: amounts in bytes and, apart from them, a higher rate for a time | defaulted field |
| P2 | The same for an uplink, in `BandwidthLimit` and `set_uplink_bandwidth` | extend |

The maintainer decided on 2026-12-27 that this need is met before 0.14.0. The form, the names and texts are proposed.

**Order.** This is built together with the four other proposals of 2026-12-27. It touches one of them,
`2026-12-27-every-rule-shown.md`: P6 (`ShapingRule.limit_group`), whose docstring gets one more word here, and P9
("`None` in a request"), whose rule this text uses. It merges after that one. It touches none of
`2026-12-27-lan-and-routing-records.md`, `2026-12-27-probes-and-routes-shown.md` and
`2026-12-27-servers-channels-bindings.md`.

Names in quotes such as "Reads back" are rules of `docs/archetypes/README.md`. The *reviewed families* are the 13 whose
archetype composes `TrafficShaping`: eight of the managed router and five of the SD-WAN appliance.

## Items

### P1 — model `ShapingRule`: the burst of a rule's limit

- **Item**: P1, model (`LimitBurst` and `BurstRate`, new; `ShapingRule`, one field), and the text of
  `TrafficShaping` that says a burst is not reported.
- **Need**: a test reads a rule with a limit of 10 Mbit/s, runs traffic for a few seconds and measures far more. It
  cannot tell a wrong limit from a burst. Nor can it set a burst, to test what a burst does to a call or a download.
  Checked: `bandwidth_limit_kbps` is the rate alone, *limit_scope* says who shares it, *unreported_matches* names match
  conditions, and `ClassCounters` counts drops.
- **Proposed design**:

  ```python
  @dataclass(frozen=True, kw_only=True)
  class BurstRate:                          # models/sdwan_appliance.py
      kbps: int
      threshold_kbps: int
      window_ms: int

  @dataclass(frozen=True, kw_only=True)
  class LimitBurst:                         # models/sdwan_appliance.py
      committed_bytes: int | None = None
      excess_bytes: int | None = None
      peak_bytes: int | None = None
      rate: BurstRate | None = None

  # ShapingRule, one field more
      limit_burst: LimitBurst | None = field(default=None, kw_only=True)
  ```

  *Docstring of `LimitBurst`*, **new**:

  > What a rate limit lets through above its rate, as the device's configuration states it. The three amounts are in
  > bytes. *committed_bytes* is the size of the first token bucket: so much passes at once after a pause.
  > *excess_bytes* is what may pass beyond that, from a second bucket. *peak_bytes* is the size of a second bucket that
  > counts all of the burst, the committed part included; it is never added to *committed_bytes*. *rate* is another
  > kind of burst: for a time, traffic may run at a higher rate (``BurstRate``). A family may hold an amount and a rate
  > at once. ``None`` in a field: the configuration states no such value. On a write, a negative amount and a record
  > with every field ``None`` are caller errors (``ValueError``). A family refuses per value a field it does not hold,
  > a value outside its documented range, one it could only hold rounded, and one amount without another that its form
  > needs beside it. A device that holds an amount in bits or as a share of the rate is read in whole bytes, a part of
  > a byte left out; the amount so read, written back with the same limit, is what the device holds. Where the hardware
  > uses another size than the one configured, the read gives the configured one, and the driver's docstring states
  > what its documentation says (``lossy:``).

  *Docstring of `BurstRate`*, **new**:

  > A higher rate a limit allows for a time. *kbps* is that rate. It is allowed while the average rate over the last
  > *window_ms* milliseconds is not above *threshold_kbps*. On a write, a *kbps* or *window_ms* below 1 and a negative
  > *threshold_kbps* are caller errors (``ValueError``).

  *Docstring of `ShapingRule`*, **added** after the paragraph on *limit_scope*:

  > *limit_burst* is what the limit lets through above its rate. ``None`` is "none stated", never "no burst": the
  > device then uses a burst of its own, which can be more than a second of traffic, and the driver's docstring gives
  > the size its documentation states. In a request, ``None`` asks for the device's own burst, and a held one is
  > removed (``docs/archetypes/README.md``, "``None`` in a request"). Some families then print a figure for the burst
  > the device chose, or cannot hold a limit without one; there the read gives the figure the device holds, and the
  > driver's docstring says so. A family whose form requires a burst and has no default gets the one its driver's
  > docstring states. A changed limit does not carry a burst along: the request states both. A burst without a limit is
  > a caller error (``ValueError``). With ``LimitScope.CLIENT`` each client has the burst for itself. It is not part of
  > the key and no condition of the match.

  *Docstring of `limit_group`* (`every-rule-shown`, P6): "The rules of a group state the same *bandwidth_limit_kbps*,
  *limit_scope* and priority." becomes "The rules of a group state the same *bandwidth_limit_kbps*, *limit_burst*,
  *limit_scope* and priority." The burst belongs to the shared object, as the limit does.

  *Docstring of `TrafficShaping`*: the paragraph "A burst size held with a rate limit does not make the limit
  unreadable" is **replaced** by:

  > A burst held with a rate limit is reported beside the rate (``ShapingRule.limit_burst``,
  > ``BandwidthLimit.down_burst``, ``up_burst``). A burst the record cannot state (in packets, or in milliseconds) does
  > not make the limit unreadable: the read reports the rate, and the driver's docstring names the setting.

  *What a caller meets.*

  | Held | Request | Result |
  | --- | --- | --- |
  | 10 Mbit/s, a stated burst of 5 MB | the rule as read | nothing is sent |
  | the same | the rule as read, the limit changed to 20 Mbit/s | 20 Mbit/s and 5 MB |
  | the same | a rule built without *limit_burst* | the device's own burst; the read had shown the 5 MB |
  | 10 Mbit/s, none stated | the rule as read | nothing is sent |
  | 10 Mbit/s, the device's own burst, printed | a rule built without *limit_burst* | nothing is sent |
  | the same | the rule as read, the limit changed to 20 Mbit/s | 20 Mbit/s and the old figure, now stated |

  So a caller who starts from the read loses nothing, and for any other the read shows what a write takes away. Today
  a changed limit keeps a held burst on six families and replaces it on two, and no read shows either.

  *Why this form.*
  - *`None` makes no statement* fails "Undo": a test that found no burst and set one could never take it away again.
  - *The computed default instead of `None`* fails where no page states the relation: `None` would then mean "none
    stated" on one family and "unknown" on another.
  - *One number in bytes* cannot say whether a second amount is added to the first or contains it, nor hold a rate.
  - *One tagged value, an amount or a rate*: one family holds both kinds on one queue, at the same time.
  - *A word in `unreported_matches`* would make the burst a condition of the match and part of the key.
- **Mechanism**: `defaulted field`
  Rungs 1 and 2 fail: no field can carry the value.
- **Placement**: **promote** to `testprotocols.models.sdwan_appliance`.
- **Affected**: the models and the exports of `testprotocols.models`; the class docstring of `TrafficShaping` and the
  tests that pin it; the `GAPS.md` entry of 2026-12-14. All 13 drivers compile unchanged: 8 fill the field, 5 refuse
  it. No helper of `testoperations` changes: `pairs.shaping_rule_match` reads the match alone, and `throughput.py`,
  `iperf_generator.py` and `path_placement.py` never read a device's limit. A test gains the fact for its margin.
- **Neutrality evidence**: 8 of the 13 reviewed families document a burst for a rule's limit, every trigger family of
  the managed router among them. Seven hold amounts only; one holds an amount and a rate.

  | Family | Holds, on a rule's limit | Unit and range | Own burst when none is stated |
  | --- | --- | --- | --- |
  | IOS XE | `bc`; `be` | bytes, 1000 to 2000000000 | not stated for this family |
  | Junos OS | `burst-size-limit` | bytes, 1500 to 100000000000 | none; the driver writes 5 ms of the rate |
  | SR OS | `mbs` | bytes, 0 to 268435456, or `auto` | `auto`: 10 ms of the rate |
  | Comware 7 | `cbs`; `ebs` | bytes, 1000 to 1000000000; `ebs` from 0 | `cbs` 62.5 x CIR |
  | VRP | `cbs` with `pbs` | bytes, 1500 to 4294967295 | 188 x CIR and 313 x CIR |
  | OneOS6 | `cbs` | bytes, 100 to 51200000 | depends on CIR and interface |
  | RouterOS | `bucket-size`; a burst rate | a multiple of `max-limit`, 0 to 10; bit/s, a time | 0.1; no burst rate |
  | Catalyst SD-WAN | `burst` | bytes, 15000 to 10000000 | none found; the driver writes 15000 |
  | FortiOS, FortiGate, Meraki MX | none found | — | — |
  | VeloCloud, Prisma SD-WAN | no limit in kbit/s on a rule, so no burst | — | — |

  At 10 Mbit/s the device's own burst is 12,500 bytes on SR OS, 125,000 on RouterOS, 625,000 on Comware, and 1,880,000
  committed and 3,130,000 peak on VRP. That is why `None` must not read as "no burst".

  - *Cisco IOS XE.* QoS Command Reference, `police`: "police cir bps [ [bc] normal-burst-bytes [ maximum-burst-bytes |
    [ be ] [burst-bytes] ]]"; "Specifies in bytes the allowed (conforming) burst size"; "Specifies in bytes the allowed
    excess burst size". The driver fills *committed_bytes* from `bc`. A second bucket passes nothing while the
    `exceed-action` drops, as on a limit the driver writes. So `be` fills *excess_bytes* only where that action sends
    the packet on, and is a `lossy:` line otherwise; a request for it on a limit that drops is refused.
  - *Juniper Junos OS.* CLI Reference, "burst-size-limit (Policer)": "configure the burst size as a number of bytes";
    "Range: 1500 through 100,000,000,000"; "Default: None". On two hardware lines the minimum is 1 ms of the rate, and
    "Junos OS overrides the configuration and applies the actual minimum": a `lossy:` line. `None` writes the driver's
    burst, and the read then gives it.
  - *Nokia SR OS.* MD-CLI Command Reference 25.3, `ip-filter … rate-limit mbs`: "Range 0 to 268435456", "Units bytes",
    "Default auto". Router Configuration Guide: "Rate limit policers are configured with the maximum burst size (MBS)
    equals the committed burst size (CBS) equals 10 ms of the rate". So `mbs` is *committed_bytes*; `auto` reads `None`.
  - *H3C Comware 7.* QoS Command Reference, `car`: "cir committed-information-rate [ cbs committed-burst-size [ ebs
    excess-burst-size ] ]"; "The default value for this argument is the product of 62.5 and the CIR." QoS Configuration
    Guide: "The size of E bucket is the sum of the CBS and EBS", so `ebs` is *excess_bytes*. It needs `cbs` beside it.
    What exceeds the first bucket passes: "yellow … The default setting is pass."
  - *Huawei VRP.* Command Reference (Issue 15), `car`: "[ cbs cbs-value pbs pbs-value ]"; "the CBS is 188 times the
    CIR", "the PBS is 313 times the CIR". `pbs` is "the instantaneous peak burst traffic that can pass"; the QoS
    Configuration Guide calls it "the maximum volume of burst traffic that bucket P allows". So it is *peak_bytes*. The
    form takes both or neither: one alone is refused. The guide enters `car cir 256`, and its configuration file prints
    `car cir 256 cbs 48128 pbs 80128`: here the read gives the figures the device chose.
  - *Ekinops OneOS6.* Data Book, "Configure the Traffic-Policy Meter Parameters": "police { cir <cir> | cir-percent
    <percent> } [<cbs>]"; "the maximum number of bytes that can be kept in the token bucket". Range: the device's YANG
    module `oneos-qos`. A held `police pir … [<pbs>]` states a second rate and makes the read raise, as now.
  - *MikroTik RouterOS.* CLI Reference, `/queue/tree`: `burst-limit` "Highest rate that the queue allows while burst is
    active"; `burst-threshold` "Average rate up to which burst is allowed"; `burst-time` "Time over which the average
    rate for burst is calculated"; `bucket-size` "Size of the HTB token bucket as a multiple of max-limit", "Default:
    0.1". RouterOS Manual, "HTB": "Bucket capacity = bucket-size * max-limit"; with 10 at 10 Mbit/s "the next 100 Mb of
    traffic passes through the queue at an unrestricted speed". So this family holds both kinds. The driver fills
    *committed_bytes* by the relation the manual states, always, since a queue always holds a bucket; *rate* is `None`
    while `burst-limit` is 0. A size of more than 10 seconds of the rate is refused.
  - *Cisco Catalyst SD-WAN.* SD-WAN Command Reference, `policer`: "burst is the maximum traffic burst size. bytes can be
    a value from 15000 to 10000000." The Manager API carries it as `burst` of a policer entry.
  - *Fortinet FortiOS and FortiGate.* CLI Reference 7.4.0, `config firewall shaper traffic-shaper`: its fields hold
    three bandwidths (`guaranteed-bandwidth`, `maximum-bandwidth`, `exceed-bandwidth`) and `overhead`, no burst.
    `exceed-bandwidth` is "used for DSCP/VLAN CoS multi-stage marking". The drivers refuse a burst and read `None`.
    The page of the per-IP shaper, which holds a limit per client, is not saved: the same there is `unverified:`.
  - *Cisco Meraki MX.* Dashboard API v1: a limit is `limitUp` and `limitDown`, no burst: as FortiOS. *Arista VeloCloud,
    Palo Alto Prisma SD-WAN.* The drivers refuse a limit in kbit/s per value already.

  *Device checks.* None blocks the proposal. Until a check is made, a figure the device prints is reported.
  - IOS XE, Comware 7, OneOS6: does the configuration print a burst that was not entered, and which size is used?
  - Junos OS, Catalyst SD-WAN: is a policer accepted without a burst? Until then the driver writes its own. If it is
    accepted, the driver stops doing so, and `None` reads back `None`.
  - RouterOS: how many decimals does `bucket-size` keep? The range of a sibling property, up to 10000, suggests three;
    a size that needs more is refused. How long does a burst rate last? The page "Queue Burst" is not saved.
  - Junos OS, for P2: does `shaping-rate` take a burst? Until a page shows it, a held one raises as today.
  - SR OS: does the hardware round `mbs`? No saved page says so; the configured size is reported.

### P2 — capability protocol `TrafficShaping` and model `BandwidthLimit`: the burst of an uplink's limit

- **Item**: P2, model (`BandwidthLimit`, new in 0.14.0) and capability protocol (`TrafficShaping`:
  `set_uplink_bandwidth`, `get_uplink_limits`, `get_global_client_limit`).
- **Need**: the same test against the limit of a whole uplink. The two directions are two device settings, often of two
  kinds, a shaper out and a policer in, each with a burst of its own. Checked: P1 covers a rule only.
- **Proposed design**:

  ```python
  # BandwidthLimit, two fields more
      down_burst: LimitBurst | None = field(default=None, kw_only=True)
      up_burst: LimitBurst | None = field(default=None, kw_only=True)

  def set_uplink_bandwidth(
      self, uplink: str, down_kbps: int, up_kbps: int, *,
      down_burst: LimitBurst | None = None, up_burst: LimitBurst | None = None,
  ) -> None: ...
  ```

  *Docstring of `BandwidthLimit`*, **added**:

  > *down_burst* and *up_burst* are what the limit of that direction lets through above its rate, with the meaning of
  > ``ShapingRule.limit_burst``, ``None`` included. A direction without a limit has none.

  *Docstring of `set_uplink_bandwidth`*, **added** after the paragraph on ``0``:

  > *down_burst* and *up_burst* set the burst of each limit, as ``ShapingRule.limit_burst`` does: ``None`` asks for the
  > device's own burst and removes a held one, also where the rate stays the same. To keep a held burst, pass the one
  > ``get_uplink_limits`` returned. A burst for a direction whose rate is ``0`` is a caller error (``ValueError``). A
  > family that holds a burst in one direction only refuses the other per value.

  *Docstring of `get_uplink_limits`*, **added**: "The burst of each direction is reported with its rate." The write of
  what this read returned names each burst, so it restores the found state.

  *The per-client limit.* `get_global_client_limit` returns the same record. No saved page shows a burst for that
  limit, so the two fields read `None`, and `set_global_client_bandwidth` gets no argument.
- **Mechanism**: `extend`
  A field on the record alone (rung 3) would show a burst that no call can write back.
- **Placement**: **promote** to `testprotocols.traffic_shaping` and `testprotocols.models.sdwan_appliance`.
- **Affected**: the two members and the record; all 13 drivers take the arguments. Five write a burst, five refuse it
  per value, and three refuse the member whole already. No operation of `testoperations` calls the member.
- **Neutrality evidence**: 5 of the 13 reviewed families document a burst for an uplink's limit.

  | Family | Up | Down |
  | --- | --- | --- |
  | IOS XE | `shape average`: `burst-size`, `excess-burst-size` | `police cir`: as in P1 |
  | Junos OS | refused: no saved page shows one for `shaping-rate` | the policer, as in P1 |
  | Comware 7 | `qos gts`: `cbs`, `ebs` | `qos car inbound`: `cbs`, `ebs` |
  | VRP | `qos gts`: `cbs` | `qos car inbound`: `cbs` with `pbs` |
  | RouterOS | the queue of the direction, as in P1 | the same |
  | SR OS | refused: port `egress rate` shows none | refused: port `ingress rate` shows none |
  | OneOS6 | refused: `bandwidth <kbps>` takes none | refuses the limit itself |
  | FortiOS, FortiGate | refused: `outbandwidth` shows none | refused: `inbandwidth` shows none |
  | Meraki MX | refused: `limitUp` | refused: `limitDown` |
  | Catalyst SD-WAN, VeloCloud, Prisma SD-WAN | the member is refused whole | the same |

  - *Cisco IOS XE.* QoS Command Reference, `shape (policy-map class)`: "The number of bits in a measurement interval
    (Bc). Valid values are 256 to 154400000."; the excess "0 to 154400000". These are bits: the driver divides by 8.
    The driver takes the rate from its place in the line, not from the last word, which is a burst where one is held.
  - *H3C Comware 7.* QoS Command Reference, `qos gts`: `cbs` from "1000 to 100000000"; "The default CBS is the product
    of 62.5 and the CIR"; `ebs` is "the traffic exceeding CBS when two token buckets are used".
  - *Huawei VRP.* Command Reference (Issue 15), `qos gts`: "By default, the CBS is 25 times the CIR", at least 1500; on
    some boards "If the configured value of cbs-value is greater than 16777215, the value 16777215 is used": a `lossy:`
    line. The guide's configuration file prints `qos gts cir 8000` without a burst, so `None` reads back here.
  - *Ekinops OneOS6.* Data Book: "bandwidth <kbps>" shapes with "a single rate token bucket mechanism" and no size.

## Out of scope

- **A burst in milliseconds or packets.** Those forms state the rate in percent or packets, which no record holds.
- **The size a device chose and does not print.** One family shows it in a status command. A field for it waits for a
  test that needs it.
- **Port limits of switches, and home gateways.** No contract member holds a rate limit there. At least two reviewed
  switch families document a burst beside a policer; it belongs to a proposal for that limit.
- **A helper that expects a throughput from a limit.** It combines the limit, the burst and the length of the test: a
  `testoperations` operation, when two tests need it.

## Release and migration

All of it ships in 0.14.0. The reference drivers named under "Affected" implement both items before the `feat:` PR
merges, in the plugin driver shape: they check the immediate response, raise on a rejection, require a published
positive acknowledgement, and read nothing back after a write (`docs/archetypes/README.md`, "The reference corpus").

**Consumer action.** Every 0.13.0 call still runs.

| Call | What is different |
| --- | --- |
| `set_shaping_rules`, a rule built without *limit_burst* | a held burst is removed; start from the read to keep it |
| `set_uplink_bandwidth(uplink, down, up)` | the same, also with unchanged rates; pass the burst that was read |
| `==` between a rule read and one built by hand | unequal where the read gives a burst; compare the fields you test |

A driver author adds *down_burst* and *up_burst* to `set_uplink_bandwidth`. A driver of a family without a burst raises
`NotSupportedError` for any value but `None`, there and in *limit_burst*.

`GAPS.md`: the burst part of the entry of 2026-12-14 closes. A line stays for the burst in milliseconds or packets.
The device checks stand with their families, under Neutrality evidence of P1 and P2.

## Open choices for the maintainer

None.
