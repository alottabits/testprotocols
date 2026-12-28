# Proposal: the burst of a rate limit

| Field | Value |
| --- | --- |
| Date | 2026-12-27 |
| Use case | `burst-size` — maintainer-originated: a test sees and sets how much a rate limit lets through at once |
| Round | 2 |
| Status | `accepted` |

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
("`None` in a request"), whose rule this text uses. It merges after that one. It adds one sentence to "Reads back"
beside the one of `2026-12-27-servers-channels-bindings.md`, P3. It touches neither
`2026-12-27-lan-and-routing-records.md` nor `2026-12-27-probes-and-routes-shown.md`.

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
  > *excess_bytes* is what may pass beyond that, from a second bucket. *peak_bytes* is the size of a second bucket
  > that counts all of the burst, the committed part included; it is never added to *committed_bytes*. *rate* is
  > another kind of burst: for a time, traffic may run at a higher rate (``BurstRate``). A family may hold an amount
  > and a rate at once. ``None`` in a field: the configuration states no such value, or one the record cannot state
  > (``ShapingRule.limit_burst``). On a write, a negative amount and a record with every field ``None`` are caller
  > errors (``ValueError``). A family refuses per value a field it does not hold, a value it could only hold rounded,
  > and one amount without another that its form needs beside it. A value outside the documented range is sent: the
  > device decides. A device that holds an amount in bits or as a share of the rate is read in whole bytes, a part of
  > a byte left out; the amount so read, written back with the same limit, is what the device holds. Where the
  > hardware uses another size than the one configured, the read gives the configured one, and the driver's docstring
  > states what its documentation says (``lossy:``).

  *Docstring of `BurstRate`*, **new**:

  > A higher rate a limit allows for a time. *kbps* is that rate. It is allowed while the average rate over the last
  > *window_ms* milliseconds is not above *threshold_kbps*. A held rate that is no whole number of kbit/s, or a time
  > that is no whole number of milliseconds, is not rounded: it is a burst the record cannot state
  > (``ShapingRule.limit_burst``). On a write, a *kbps* or *window_ms* below 1 and a negative *threshold_kbps* are
  > caller errors (``ValueError``).

  *Docstring of `ShapingRule`*, **added** after the paragraph on *limit_scope*:

  > *limit_burst* is what the limit lets through above its rate. On a read, ``None`` is "none stated", never "no
  > burst": the device then uses a burst of its own, which can be more than a second of traffic, and the driver's
  > docstring gives the size its documentation states, or says that it documents none. In a request, ``None`` asks for
  > the device's own burst, and one the read reported is removed (``docs/archetypes/README.md``, "``None`` in a
  > request"). Some families then print a figure for the burst the device chose; there the read gives that figure, and
  > the driver's docstring says so. A family whose form requires a burst, and which documents none of its own, gets
  > the figure its driver's docstring states: it is written and read back as a stated burst, and it is not the
  > device's own. That is so until a device is shown to take the limit without a burst. A changed limit does not carry
  > a reported burst along: the request states both.
  >
  > A held burst, or a part of one, that the record cannot state does not make the read raise: the field gives the
  > part it can state, or ``None``, and the driver's docstring names the setting (``lossy:``). A write that keeps the
  > rule keeps that setting, also with another limit, where *limit_burst* is as read or ``None``. With ``None`` it
  > goes only where the family's form cannot hold it without the part that is removed. Any other *limit_burst*
  > replaces the held burst whole. The setting goes with the limit or the rule.
  >
  > A burst without a limit is a caller error (``ValueError``). With ``LimitScope.CLIENT`` each client has the burst
  > for itself. The burst is not part of the key and no condition of the match.

  *Docstring of `limit_group`* (`every-rule-shown`, P6): the sentence on what the rules of a group share becomes "The
  rules of a group state the same *bandwidth_limit_kbps*, *limit_burst* and *limit_scope*." The burst belongs to the
  shared object, as the limit does. The priority is not named: P6 as built lets rules of one group have different
  priorities, except where one object holds both the limit and the priority.

  *Docstring of `TrafficShaping`*: the paragraph "A burst size held with a rate limit does not make the limit
  unreadable" is **replaced** by:

  > A burst held with a rate limit is reported beside the rate (``ShapingRule.limit_burst``,
  > ``BandwidthLimit.down_burst``, ``up_burst``). A burst the record cannot state does not make a limit unreadable
  > whose rate it can state: the read reports the rate, the driver's docstring names the setting, and a write treats
  > it as ``ShapingRule.limit_burst`` says. A limit whose rate is held in percent or in packets stays unreadable,
  > whatever the form of its burst.

  *Rule "Reads back"* (`docs/archetypes/README.md`): it gets one exception beside the one P3 of
  `2026-12-27-servers-channels-bindings.md` adds: "A second: a request with a burst of `None` may read back as the
  figure the device holds, on the families the docstring of `ShapingRule.limit_burst` describes."

  *Rule "Nothing picked"* (the same document), **added** at its end: "One stated exception: on a family whose form
  requires a burst with a rate limit, and which documents none of its own, the driver writes the figure its docstring
  states where the request gives none (`ShapingRule.limit_burst`)."

  *What a caller meets.*

  | Held | Request | Result |
  | --- | --- | --- |
  | 10 Mbit/s, a stated burst of 5 MB | the rule as read | nothing is sent |
  | the same | the rule as read, the limit changed to 20 Mbit/s | 20 Mbit/s and 5 MB |
  | the same | a rule built without *limit_burst* | the device's own burst; the read had shown the 5 MB |
  | 10 Mbit/s, none stated | the rule as read | nothing is sent |
  | 10 Mbit/s, the device's own burst, printed | a rule built without *limit_burst* | nothing is sent |
  | the same | the rule as read, the limit changed to 20 Mbit/s | 20 Mbit/s and the old figure, now stated |
  | 10 Mbit/s, a burst the record cannot state | the rule as read | nothing is sent; the burst stays |
  | the same | the rule as read, the limit changed to 20 Mbit/s | 20 Mbit/s; the burst setting stays |
  | the same | the rule as read, with a *limit_burst* of 5 MB | 10 Mbit/s and 5 MB, in place of the held burst |
  | No rule, on a family whose form requires a burst | a rule of 10 Mbit/s without *limit_burst* | 10 Mbit/s and the driver's figure, which the read gives as a stated burst |
  | the same rule, now held | the rule built again without *limit_burst* | nothing is sent |

  So a caller who starts from the read loses nothing, and for any other the read shows what a write takes away. Today
  a changed limit keeps a held burst on six families and replaces it on two, and no read shows either.

  *What this overturns.* The design note of `GAPS.md`, 2026-12-14, says: "The burst field defaults to 'not stated' so
  that released records and hand-built ones keep their meaning." The first half stays for a read. The second half
  ends: a rule built by hand without *limit_burst* now removes a held burst. The ground stands under "Release and
  migration", and the `feat:` PR corrects the note.

  *Why a burst the record cannot state is kept.* `None` on a read has to be safe to write back ("Read and write
  reach": a write that keeps the object keeps its other settings). So `None` removes only what the read had reported.
  A test that wants such a burst gone states a burst of its own, or removes the rule.

  *Why the driver may choose a figure on two families: a stated deviation from "Nothing picked".* Their documented
  form takes the limit with a burst, and no page gives a default or shows that the device takes the limit without one.
  Refusing `None` there would refuse every limit without a burst, also in calls that work today, for a doubt that only
  a device can settle. That costs the caller more than a figure that the driver's docstring states and the read shows.
  The figure is never presented as the device's own. The deviation ends for a family once its device check shows that
  the form without a burst is accepted: `None` then writes no burst.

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
  tests that pin it; the rules "Reads back" and "Nothing picked" in `docs/archetypes/README.md`; the `GAPS.md` entry
  of 2026-12-14, its design note included. All 13 drivers compile unchanged: 8 fill the field, 5 refuse it. No helper
  of `testoperations` changes: `pairs.shaping_rule_match` reads the match alone, and `throughput.py`,
  `iperf_generator.py` and `path_placement.py` never read a device's limit. A test gains the fact for its margin.
- **Neutrality evidence**: 8 of the 13 reviewed families document a burst for a rule's limit, every trigger family of
  the managed router among them. Seven hold amounts only; one holds an amount and a rate.

  | Family | Holds, on a rule's limit | Unit and range | Own burst when none is stated |
  | --- | --- | --- | --- |
  | IOS XE | `bc`; `be`, an excess, or a peak beside a `pir` | bytes, 1000 to 2000000000 | not stated for this family |
  | Junos OS | `burst-size-limit` | bytes, 1500 to 100000000000 | none; the driver writes 5 ms of the rate, at least 1500 |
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
    [ be ] [burst-bytes] ]]"; "Specifies in bytes the allowed (conforming) burst size"; "Specifies in bytes the
    allowed excess burst size". The driver fills *committed_bytes* from `bc`. A second bucket passes nothing while the
    `exceed-action` drops, as on a limit the driver writes. So `be` fills *excess_bytes* only where that action sends
    the packet on. Otherwise it is a burst the record cannot state: a `lossy:` line names it, the write of the rule as
    read keeps it, and a request for an excess on a limit that drops is refused. Beside a `pir` (`police`, two rates)
    `be` is *peak_bytes*. The same reference, `police (two rates)`, "Marking Traffic", takes a packet that conforms from
    both buckets, "Tp(t) = Tp(t) - B" and "Tc(t) = Tc(t) - B", so the second one counts the committed part. It is
    written only where the held limit has a `pir`. Elsewhere it is refused, a field that limit does not hold: `be` is an
    excess there, and no member writes a `pir`.
  - *Juniper Junos OS.* CLI Reference, "burst-size-limit (Policer)": "configure the burst size as a number of bytes";
    "Range: 1500 through 100,000,000,000"; "Default: None". On two hardware lines the minimum is 1 ms of the rate, and
    "Junos OS overrides the configuration and applies the actual minimum": a `lossy:` line. `None` writes the driver's
    figure, the larger of 5 ms of the rate and 1500 bytes, and the read gives it as a stated burst (the deviation
    above).
  - *Nokia SR OS.* MD-CLI Command Reference 25.3, `ip-filter … rate-limit mbs`: "Range 0 to 268435456", "Units bytes",
    "Default auto". Router Configuration Guide: "Rate limit policers are configured with the maximum burst size (MBS)
    equals the committed burst size (CBS) equals 10 ms of the rate". So `mbs` is *committed_bytes*; `auto` reads `None`.
  - *H3C Comware 7.* QoS Command Reference, `car`: "cir committed-information-rate [ cbs committed-burst-size [ ebs
    excess-burst-size ] ]"; "The default value for this argument is the product of 62.5 and the CIR." QoS Configuration
    Guide: "The size of E bucket is the sum of the CBS and EBS", so `ebs` is *excess_bytes*. It needs `cbs` beside it.
    What exceeds the first bucket passes: "yellow … The default setting is pass."
  - *Huawei VRP.* Command Reference (Issue 15), `car`: "[ cbs cbs-value pbs pbs-value ]"; "the CBS is 188 times the
    CIR", "the PBS is 313 times the CIR"; `pbs` is "the instantaneous peak burst traffic that can pass". The form
    takes both or neither: one alone is refused. The guide enters `car cir 256`, and its configuration file prints
    `car cir 256 cbs 48128 pbs 80128`: here the read gives the figures the device chose.
    `pbs` is *peak_bytes*. The QoS Configuration Guide ("Token Bucket") describes two mechanisms. The one with a
    single rate has the buckets C and E; its second size is the "Excess burst size (EBS)", and a packet takes its
    tokens from one bucket only. The one with two rates has the buckets P and C; `pbs` is "the capacity of bucket P,
    that is, the maximum volume of burst traffic that bucket P allows", and "If B is less than or equal to Tp and B is
    less than or equal to Tc, the packet is colored green, and Tp and Tc decrease by B". So bucket P counts the
    committed part. The guide gives the second mechanism with a PIR greater than the CIR, and **no saved page says
    which mechanism a `car` without `pir` uses**. Two passages speak for bucket P there: the default sizes are given
    for "the PIR is not set or the PIR and CIR are the same" as one case, and "you are advised to set the PBS to be
    larger than the CBS", so that the device can tell the packet colours, which an additive bucket would not need.
    This is a device check, below.
  - *Ekinops OneOS6.* Data Book, "Configure the Traffic-Policy Meter Parameters": "police { cir <cir> | cir-percent
    <percent> } [<cbs>]"; "the maximum number of bytes that can be kept in the token bucket". Range: the device's YANG
    module `oneos-qos`. A held `police pir … [<pbs>]` states a second rate and makes the read raise, as now.
  - *MikroTik RouterOS.* CLI Reference, `/queue/tree`: `burst-limit` "Highest rate that the queue allows while burst
    is active"; `burst-threshold` "Average rate up to which burst is allowed"; `burst-time` "Time over which the
    average rate for burst is calculated"; `bucket-size` "Size of the HTB token bucket as a multiple of max-limit",
    "Default: 0.1". RouterOS Manual, "HTB": "Bucket capacity = bucket-size * max-limit"; with 10 at 10 Mbit/s "the
    next 100 Mb of traffic passes through the queue at an unrestricted speed". So this family holds both kinds. The
    driver fills *committed_bytes* by the relation the manual states, always, since a queue always holds a bucket;
    *rate* is `None` while `burst-limit` is 0. A size of more than 10 seconds of the rate is sent. `burst-limit`
    and `burst-threshold` are in bit/s: where one of them is no whole number of kbit/s, *rate* reads `None`,
    *committed_bytes* is reported as before, and a `lossy:` line names the setting. It is not rounded ("Nothing
    derived").
  - *Cisco Catalyst SD-WAN.* SD-WAN Command Reference, `policer`: "burst is the maximum traffic burst size. bytes can
    be a value from 15000 to 10000000." The Manager API carries it as `burst` of a policer entry. `None` writes the
    driver's figure, 15000, and the read gives it as a stated burst (the deviation above).
  - *Fortinet FortiOS and FortiGate.* CLI Reference 7.4.0, `config firewall shaper traffic-shaper`: its fields hold
    three bandwidths (`guaranteed-bandwidth`, `maximum-bandwidth`, `exceed-bandwidth`) and `overhead`, no burst.
    `exceed-bandwidth` is "used for DSCP/VLAN CoS multi-stage marking". The drivers refuse a burst and read `None`.
    `config firewall shaper per-ip-shaper`, which holds a limit per client, lists none either.
  - *Cisco Meraki MX.* Dashboard API v1: a limit is `limitUp` and `limitDown`, no burst: as FortiOS. *Arista VeloCloud,
    Palo Alto Prisma SD-WAN.* The drivers refuse a limit in kbit/s per value already.

  *Device checks.* None blocks the proposal. Until a check is made, a figure the device prints is reported.
  - IOS XE, Comware 7, OneOS6: does the configuration print a burst that was not entered, and which size is used?
  - Junos OS, Catalyst SD-WAN: is a policer accepted without a burst? Until then the driver writes its own. If it is
    accepted, the driver stops doing so, and `None` reads back `None`.
  - VRP: does a `car` without `pir` count the committed part in bucket P? A burst after a pause shows it: about 313 x
    CIR passes if it does, about 501 x CIR if the bucket is additive. If it is additive, `pbs` moves to
    *excess_bytes*; *peak_bytes* stays, since IOS XE fills it too. After the release that is a change of what a
    released field holds, so it takes the placement ladder: a deprecation, or a stated "Change at once" ground ("the old
    result was silently wrong").
  - RouterOS: how many decimals does `bucket-size` keep? The range of a sibling property, up to 10000, suggests three;
    an exact size that needs more is sent, and one that no decimal states is refused as rounded. How long does a burst
    rate last? The page "Queue Burst" is not saved.
  - VRP: on the boards where "the value 16777215 is used", does the configuration print the entered `cbs` or 16777215?
    The page does not say. The read gives what the configuration prints. If that is 16777215, the driver refuses a
    `cbs` above 16777215 per value on those boards ("Reads back": it would not read back), naming the way out, a size up
    to 16777215. If it prints the entered value, the `lossy:` line of the VRP evidence below covers it. The driver's
    docstring says which of the two the check found.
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

  *Docstring of `set_uplink_bandwidth`*, **added** after the paragraphs on ``0``:

  > *down_burst* and *up_burst* set the burst of each limit, as ``ShapingRule.limit_burst`` does: ``None`` asks for
  > the device's own burst and removes one the read reported, also where the rate stays the same. To keep a held
  > burst, pass the one ``get_uplink_limits`` returned; a burst the record cannot state is then kept too. A family
  > whose form requires a burst writes its driver's figure for ``None``, as stated there. A burst for a direction
  > whose rate is ``0`` is a caller error (``ValueError``). A family that holds a burst in one direction only refuses
  > the other per value.

  *Docstring of `get_uplink_limits`*, **added**: "The burst of each direction is reported with its rate." The write of
  what this read returned names each burst, so it restores the found state.

  *The per-client limit.* `get_global_client_limit` returns the same record, and `set_global_client_bandwidth` gets no
  argument, since no saved page shows a burst for that limit. *Docstring of `get_global_client_limit`*, **added**:

  > *down_burst* and *up_burst* both read ``None``: no reviewed family documents a burst for this limit.

  *The deprecated reads.* `get_uplink_bandwidth` and `get_global_client_bandwidth` return a tuple of two rates. "The
  fields of" the newer read becomes "the rates of" it in both docstrings, since the tuple carries no burst.
- **Mechanism**: `extend`
  A field on the record alone (rung 3) would show a burst that no call can write back.
- **Placement**: **promote** to `testprotocols.traffic_shaping` and `testprotocols.models.sdwan_appliance`.
- **Affected**: the two members and the record, and the docstrings of `get_global_client_limit` and the two deprecated
  reads; all 13 drivers take the arguments. Five write a burst, five refuse it per value, and three refuse the member
  whole already. No operation of `testoperations` calls the member.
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

- **A burst in milliseconds or packets.** On the reviewed families it stands only beside a rate in percent or in
  packets. No record holds such a rate, so that limit is unreadable today and stays so, whatever its burst. A burst
  the record cannot state beside a rate it can state is covered by P1.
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

**Change at once.** `set_shaping_rules` and `set_uplink_bandwidth` are released, and what they do with a held burst
changes without a period. The ground is the first one of `docs/proposals/README.md`, "Change at once": the old and the
new behaviour cannot stand side by side with one meaning, since a request without a burst cannot mean both "keep the
held one" and "the device's own burst". On two of the eight families it already meant the second, and no read showed
either. Consumer check: no operation of `testoperations` calls either member, or reads a limit of the device.

**Consumer action.** Every 0.13.0 call still runs.

| Call | What is different |
| --- | --- |
| `set_shaping_rules`, a rule built without *limit_burst* | a burst the read reports is removed; start from the read to keep it |
| `set_uplink_bandwidth(uplink, down, up)` | the same, also with unchanged rates; pass the burst that was read |
| `==` between a rule read and one built by hand | unequal where the read gives a burst; compare the fields you test |

A driver author adds *down_burst* and *up_burst* to `set_uplink_bandwidth`. A driver of a family without a burst raises
`NotSupportedError` for any value but `None`, there and in *limit_burst*.

`GAPS.md`: the burst part of the entry of 2026-12-14 closes, and its design note on hand-built records is corrected. A
line stays for a limit whose rate and burst are in percent, milliseconds or packets.
The device checks stand with their families, under Neutrality evidence of P1 and P2.

## Open choices for the maintainer

None.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 | The design note is quoted as overturned in its second half; the ground is the first one of "Change at once"; no `testoperations` operation calls the two members. The `feat:` PR corrects the note | P1 *What this overturns*; Release and migration |
| C2 | Outcome (a): `None` removes only what the read reported. A burst the record cannot state is kept by a write that keeps the rule, also with another limit, and a burst in the request replaces it. "Out of scope" now says that milliseconds and packets come with a rate no record holds, and `TrafficShaping` says the same | P1; P2; Out of scope |
| C3 | Outcome (b): a stated deviation from "Nothing picked", with its reason and its end. The figure is written and read back as a stated burst, never as the device's own | P1; P2; the table |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken: the PR body makes no claim of acceptance | PR body |
| N2 | The merge order stands. P6 of #146 as built names no priority in the sentence on groups, so this text does not either | P1 |
| N3 | The guide's passage is quoted: bucket P counts the committed part. No saved page says that `car` without `pir` uses it, so that is a device check, with what follows if it does not | P1 Neutrality evidence |
| N4 | Taken, in the docstring; the two deprecated reads are reworded too | P2 |
| N5 | Not rounded: it is a burst the record cannot state, so *rate* reads `None` and the read does not raise | P1, `BurstRate` |
| N6 | Taken | P1, `ShapingRule` |

## Status refresh after round 2 — response to notes

| Note | Resolution | Where |
| --- | --- | --- |
| N1 (P1) | Taken: the figure is the larger of 5 ms of the rate and 1500 bytes | P1 Neutrality evidence |
| N2 (P1) | Said at the device check: after the release, a move of the figure takes the placement ladder | P1 *Device checks* |
| N3 (P1) | No change. The merge order covers both texts; if either changes in its own review, this text follows | — |
| N4 (P1) | Taken: "Nothing picked" gets a matching sentence | P1, before *What a caller meets* |

After these notes the maintainer decided on 2026-12-28 that a burst outside the documented range is sent and the
device decides, as for the port of a login server: a test may want to see the device refuse it, and a driver's check
would refuse to write back a held burst outside the range. "Refusal grounds" names no such ground. `LimitBurst` says
so, and the RouterOS lines follow. Building the drivers showed two more facts, both in the evidence of P1: IOS XE
holds a peak burst beside a second rate, and the client shaper of FortiOS lists no burst.

The review of that text (the status refresh of 2026-12-28, 669910a) approved it with four notes. N1 is taken as a device check for VRP. N2:
the two formulas are printed in the command reference itself; the text now names the command and the heading. N3 is
taken in the evidence of IOS XE. N4: the line is wrapped.

The review of 21a72f6 (2026-12-28) approved it with one condition and one note. C1 is taken: where the configuration
prints a smaller size than the one entered, the driver refuses the greater one per value, by "Reads back"; the device
check for VRP says so. The decision above stands beside it: a size the device itself refuses is still sent. N1: the
review of 669910a is named as the status refresh it was.

## Outcome

Decided by the maintainer on 2026-12-28, after the last review, which approved both items without a condition. The
document was merged on that day without this section; the `feat:` PR adds it.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-28 | every reference driver it reaches implemented before merge |
| P2 | accepted | 2026-12-28 | the same; the driver's docstring says what the device check on a size above 16777215 finds, once it is made |

## Review response (testprotocols review team, 2026-12-28)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound, well-evidenced field. Three problems in the write text: it changes a released write with no "Change at once" ground (C1); `None` removes a burst the read could not state, so writing back what was read is not a no-op (C2); on two families `None` writes a burst the driver chose (C3) |
| P2 | accept with conditions | yes | Correct rung (`extend`, a keyword on a released member, as with `DeviceLifecycle`'s `replace`). It carries the same three problems through `set_uplink_bandwidth` (C1, C2, C3) |

The diff matches `KIND=proposal`: one added file under `docs/proposals/`, with no other path touched. The contract-surface report shows no change, as expected for a document-only PR.

### 0. Neutrality
Met. There are no organisation, customer, site, host, address, person or ticket identifiers. Vendor and product names appear only under Neutrality evidence and *Device checks*. The use case is maintainer-originated and named by its slug.

The PR body says the maintainer "has read and accepted this text. No choice is open." That sentence is not evidence, and this review does not rely on it. The document itself says correctly that "the form, the names and texts are proposed". See N1.

### 1. Recorded decisions
- **`GAPS.md`, 2026-12-14, "A burst size on a rate limit".** Its trigger includes "the visibility review before 0.14.0". The maintainer's decision of 2026-12-27 meets it, so picking the work up now is in line with the record.
- **The same entry's design note** says: "The burst field defaults to 'not stated' so that released records and hand-built ones keep their meaning." P1 keeps the first half: on a read, `None` is "none stated". It departs from the second half. A hand-built rule without *limit_burst*, sent to `set_shaping_rules`, now removes a held burst. Today the same rule is equal to the read and keeps the burst ("Read and write reach": "a rule equal to a held one keeps that rule"). P2 does the same to `set_uplink_bandwidth(uplink, down, up)` "also with unchanged rates". The proposal argues the change under *Why this form*: "*`None` makes no statement* fails 'Undo'". That argument is sound. But it never cites the design note it overturns, and it does not name the ground that lets a released function change without a period. That makes this a condition, not a silent reopening (C1). The same precedent applies as condition C7 of `2026-12-24-driver-rules.md`.
- **`2026-12-24-driver-rules.md` P4** (a burst no longer makes the read raise). The replaced `TrafficShaping` paragraph keeps this for a burst the record cannot state. The interaction with the new `None` rule is the subject of C2.
- **`SPLITS.md` 2026-12-07** (the limit pair vs the declared-capacity pair). P2 puts the burst on the limit pair only, and the declared pair is untouched. No conflict.
- **The rule "`None` in a request"** (P9 of `2026-12-27-every-rule-shown.md`, #146) is not yet in `PUBLIC_MAIN/docs/archetypes/README.md`. The proposal states that it merges after #146 (N2).

### 2. Vendor and tool neutrality
The proposal uses the recorded lists:
- the managed router's ratified eight (`managed-router-protocol-design.md` §1: IOS-XE, VRP and OneOS6 as trigger families, plus Junos OS, SR OS, Comware 7, FortiOS and RouterOS);
- the SD-WAN appliance's five (Meraki MX, FortiGate, Catalyst SD-WAN, VeloCloud, Prisma SD-WAN).

These are the 13 families whose archetypes compose `TrafficShaping`, and every one has a row and a cited source. Absences are stated with their source: FortiOS `traffic-shaper` fields, Meraki `limitUp`/`limitDown`, and VeloCloud and Prisma already refusing a kbit/s rule limit. The FortiOS per-IP shaper is marked `unverified:`. Each open question is listed under *Device checks*, which is the right place.

The VRP mapping of `pbs` to *peak_bytes* (inclusive) rather than *excess_bytes* (additive) is the one entry whose answer could move a figure from one field to the other. I could not fetch the Huawei page to confirm it (N3).

### 3. Placement ladder walked
- **P1: rung 3, a defaulted field.** Rungs 1 and 2 fail: no field carries the value, and a plugin-local model would not serve 8 families. The field defaults to `None`, so the 13 drivers compile unchanged. The rung fits for the record. The behaviour change to the released `set_shaping_rules` still needs the "Change at once" ground (C1).
- **P2: rung 5, `extend`.** Optional keywords on `set_uplink_bandwidth` break structural conformance for implementers. The managed-router design records the same shape as `extend` (`DeviceLifecycle`, the import's `replace` keyword; `SPLITS.md` 2026-12-01). A rung-3 field on `BandwidthLimit` alone would fail "Undo", as the item says. `BandwidthLimit` is new in the Unreleased section of `CHANGELOG.md`, so its two new fields cost nothing.
- I found no cheaper rung for either item.

### 4. Correct home
`testprotocols` for both items: models and a protocol member, with no logic. The throughput helper is out of scope as a future `testoperations` operation, which is the correct home for it.

### 5. Overlap with capability protocols
None:
- `ClassCounters` counts drops.
- `UplinkCapacity`/`DeclaredCapacity` are declarations.
- `unreported_matches` is about match conditions, and the item correctly refuses to put the burst there (it would join the key).
- `PacketStorm` in `models/impairment.py` is a loss burst, an unrelated meaning.

### 6. Overlap with operations
None. No `testoperations` source reads `bandwidth_limit_kbps`, `get_shaping_rules`, `get_uplink_limits` or `BandwidthLimit`, and none calls `set_uplink_bandwidth`. I checked this with a search of `packages/testoperations/src`, which confirms the item's consumer statement.

### 7. One consumer, and why now
- **Substitute accepted:** neutrality evidence across the reviewed-family list. It also meets the evidence bar for a new field or parameter, which is two reviewed families that document it.
- **P1:** 8 of 13 families document it.
- **P2:** 5 of 13 families document it.
- **Why now:** the 2026-12-14 trigger above.

Corpus impact, against the reference corpus (commit db7ad31):
- **Managed router, P1:** 7 of its 8 reference families can fill it, all three trigger families among them. That meets the core threshold.
- **Managed router, P2:** 5 of 8 can fill it. OneOS6, a trigger family, cannot. That is below the core threshold, which is acceptable for an optional keyword refused per value.
- **SD-WAN appliance:** 1 of 5 for P1. For P2, none: 2 refuse it per value, and 3 already refuse the member whole.

The *Release and migration* section already requires every reference driver to implement both items before the `feat:` PR merges, in the plugin driver shape: check the immediate response, raise on a rejection, require a published positive acknowledgement, and read nothing back. That is the required condition, already stated.

### 8. Every write verifiable
- **`set_shaping_rules`:** the paired read `get_shaping_rules` returns *limit_burst*. Met.
- **`set_uplink_bandwidth`:** the paired read `get_uplink_limits` returns *down_burst* and *up_burst*. Met.
- **`set_global_client_bandwidth`:** unchanged. `get_global_client_limit` always reads both bursts as `None` (N4).
- **Errors.** The caller errors follow "Which error", question 1: a negative amount, an all-`None` `LimitBurst`, a burst without a limit, a burst on a direction at `0`, and the `BurstRate` lower bounds. The per-value refusals follow question 2 and "Refusal grounds": a field the family does not hold, a value outside its documented range, a value it could only hold rounded, and an amount whose form needs a companion.
- **Normalisations.** The figure a device prints for a burst it chose (VRP) is stated in the docstring, with the driver's docstring naming it. That meets the normalisation rule.
- **Two findings:**
  - *Reads back / Undo* (C2): a held burst that the read does not put in a field is removed when what was read is written back.
  - *Reads back / Nothing picked* (C3): on a family whose form requires a burst and states no default, a request with `None` writes a figure the driver chose, which then reads back as a stated burst.
- **No other findings.** No multi-step write is added: on every cited form the burst goes in the same command or object as the rate. No member promises the resulting state.

### 9. Precise types
Met:
- `LimitBurst` and `BurstRate` are records, with `int` fields of stated units.
- `X | None` carries a stated absence meaning.
- No `Any`, `object`, `dict` or bare `tuple`.
- No closed set typed as `str`.

### 10. Proportionality
`yes` for both items:
- **C5:** two plain frozen `kw_only` dataclasses with no `__post_init__`. The caller-error checks are stated in the docstrings and made by the driver.
- **C1:** no runtime code in `testprotocols`.
- **No enum** to keep current.

**What a type checker now catches:**
- a driver returning a bare number, or a burst in the wrong place, for a rule's or an uplink's limit;
- a driver whose `set_uplink_bandwidth` lacks the two keywords.

**Cost:**
- one field on a released record;
- two fields on an unreleased record;
- two keywords on one member, paid by implementers at adoption.

The three amount fields are justified by one meaning per field. An additive second bucket (IOS XE `be`, Comware `ebs`) and an inclusive one (VRP `pbs`) cannot share a field without one of them meaning something else, and *rate* is held beside an amount on RouterOS. So the record is not heavier than it needs to be.

### 11. Method grain
- **`set_shaping_rules` (with *limit_burst*) and `set_uplink_bandwidth` (with the bursts):** no finding.
  - *Orthogonal:* no other member of the composing archetypes writes a burst. It belongs to the limit object, and the item gives the shared group object (`limit_group`, #146) the same burst.
  - *Atomic:* the burst goes with the rate in one command or object on every cited form.
  - *Granularity:* the limit object is the unit, and it keeps one writer per scope.
  - *Orchestration:* a throughput expectation is correctly left to a later operation.
- **`get_global_client_limit`:** no write, no finding.

### 12. Unambiguous members
(a) **"Nothing" values.**
- `ShapingRule.limit_burst` `None` means "the configuration states none", on read and in a request:
  - SR OS `auto`;
  - IOS XE, Comware 7 and OneOS6 where nothing is printed;
  - FortiOS and Meraki MX, which hold no burst.
- The `LimitBurst` fields: `None` in a field means "no such value stated", with one meaning each. RouterOS *rate* is `None` while `burst-limit` is 0.
- `BandwidthLimit.down_burst`/`up_burst`: `None` covers a direction at `0` and a limit with no stated burst. The rate field tells them apart, and the request makes a burst on a `0` direction a caller error, so this is no finding.
- **Finding (C2):** two cases also read `None` while the device holds a burst:
  - a burst the record cannot state, which the replaced `TrafficShaping` paragraph explicitly allows to read with its rate;
  - an IOS XE `be` under a dropping exceed-action, which "is a `lossy:` line".

  `None` there is not "none stated", and the request rule then removes the held value.

(b) **Enums:** none added.

(c) **Defaults:** *down_burst*/*up_burst* default to `None`, the record's "none stated". That is a value, not a choice between quantities, so there is no Q12 finding. Its effect on released callers is C1.

(d) **Keys:** the burst is stated to be outside the key and the match. `limit_group` gains it as a shared value. No finding.

(e) **Forms:** amounts and a rate are separate fields, because RouterOS holds both on one queue. Bursts in packets or milliseconds are out of scope. No finding.

(f) **Complete-list writes:** `set_shaping_rules` gives an omitted *limit_burst* the meaning of the request rule in #146, not a meaning of its own. No finding beyond C2.

(g) **Reads:** see (a). The VRP printed figures are reported. The FortiOS per-IP limit is `unverified:`.

(h) **One device list:** unchanged by this item.

(i) **Kinds of state:** `LimitBurst` holds configuration only. No finding.

### Conditions
- **C1 (P1, P2): name the overturned note and the "Change at once" ground.**
  - **What to cite.** Under *Why this form* (or *Release and migration*), cite the design note of `GAPS.md` 2026-12-14 ("defaults to 'not stated' so that released records and hand-built ones keep their meaning") as the text this proposal overturns. Name the ground of `docs/proposals/README.md` "Change at once" on which the released `set_shaping_rules` and `set_uplink_bandwidth` change without a period. The likely ground is that `None` cannot mean both "keep" and "the device's own burst". State the consumer check result: no `testoperations` caller, as Q6 confirms.
  - **What to update.** Have the `feat:` PR update that `GAPS.md` design note, not only close the burst line.
- **C2 (P1, P2): don't let writing back what was read remove a held burst.**
  - **The problem.** The new `TrafficShaping` paragraph keeps a limit readable while its burst is in a form the record cannot state. Under P1, IOS XE `be` under a dropping exceed-action is left out of *excess_bytes* as a `lossy:` line. In both cases the read gives `None` (or a `LimitBurst` without that amount). The request rule ("`None` … a held one is removed") then removes the burst when the rule is written back as read. That breaks "Read and write reach" and "Undo", and makes the reported `None` false.
  - **Choose one outcome and state it in the docstrings:**
    - **(a)** `None` in a request removes only a burst the read reported (stated or device-printed). A burst setting the read cannot state is kept by a write that keeps the rule, and named in the driver's `lossy:` line. Add the case to the *What a caller meets* table.
    - **(b)** The read raises over such a limit ("Ambiguous object", a reported field would be false). Cite the part of `2026-12-24-driver-rules.md` P4 this reopens.
  - **Also reconcile.** *Out of scope* says a burst in milliseconds or packets comes with a rate in percent or packets, which no record holds. That would make the limit unreadable anyway, which contradicts the replaced paragraph. Make the two say the same.
- **C3 (P1, P2): resolve the driver-chosen burst on Junos OS and Catalyst SD-WAN.**
  - **The problem.** "A family whose form requires a burst and has no default gets the one its driver's docstring states" makes the public contract tell the driver to pick a value where no parameter designates one ("Nothing picked"). The request `None` then reads back as a stated `LimitBurst` ("Reads back"). The *What a caller meets* rows that say "the device's own burst" and "nothing is sent" for "none stated" do not hold on these two families.
  - **Choose one, in the `ShapingRule`, `BandwidthLimit` and `set_uplink_bandwidth` texts:**
    - **(a)** Those families refuse `None` per value on a rule or direction with a limit, naming the way out (state a burst).
    - **(b)** Argue the exception in the item ("Stated deviations": why a refusal costs the caller more). Say that the driver's figure is written and read back as a stated burst, not as "the device's own", and add the row to the table.

### Notes
- **N1 (all):** the PR body's statement that the text is accepted and that "no choice is open" binds no reviewer. Keep acceptance claims in the record (the Outcome of a later round), not in the PR body.
- **N2 (P1, P2):** the docstrings cite `docs/archetypes/README.md`, "`None` in a request" and `ShapingRule.limit_scope`, `limit_group` and `LimitScope.CLIENT`. None of these is on `main` yet; all come from #146. The stated merge order covers this. If #146 changes P9 in its review, revise this item to match.
- **N3 (P1, P2):** VRP `car` without `pir` is a single-rate form. In RFC 2697's single-rate marker, the second bucket is additive (excess), while RFC 2698's peak bucket is inclusive. Cite the passage of the VRP QoS Configuration Guide that says bucket P counts the committed part on the single-rate `car`. My fetch of the Huawei page returned no content, so this review has not verified it. If the bucket is additive, `pbs` belongs in *excess_bytes*.
- **N4 (P2):** state in the `get_global_client_limit` docstring itself that *down_burst* and *up_burst* are always `None` there, not only in the item's prose.
- **N5 (P1):** RouterOS `burst-limit` and `burst-threshold` are in bit/s, while `BurstRate` is in whole kbit/s. Say what a read does with a value that is not a whole kbit/s: raise, or report it per "Nothing derived".
- **N6 (P1):** "the driver's docstring gives the size its documentation states" could add "or states that it documents none". FortiOS and Meraki MX have no figure to give.

## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on 3df23fa; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1, C2 and C3 are met. `None` now removes only a burst the read reported. A burst the record cannot state is kept by a write that keeps the rule. The driver's figure on two families is argued as a stated deviation, and it reads back as a stated burst. The overturned `GAPS.md` note and the "Change at once" ground are named. The remaining findings are notes |
| P2 | accept | yes | `set_uplink_bandwidth` and `BandwidthLimit` carry the same three answers through "as `ShapingRule.limit_burst` does". The `get_global_client_limit` docstring now states its `None` bursts. The remaining findings are notes |

This review covers the delta from 3df23fa to bd4d8c5, which changes one file: `docs/proposals/2026-12-27-burst-size.md`. The PR is still one added file under `docs/proposals/`, which matches `KIND=proposal`. The contract-surface report shows no change.

**Scope: a refresh, not a round.** Each changed hunk does one of these:
- answers a prior condition;
- follows from one, for example the new "Reads back" exception that the C3 outcome (b) needs;
- takes up a prior note (the `get_global_client_limit` docstring, the VRP passage, the RouterOS bit/s case, the `limit_group` sentence).

No protocol member, signature or placement changes beyond what the conditions asked, so no item escalates to a full review.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-27-burst-size.md:144` (*What this overturns* quotes the 2026-12-14 design note and says which half ends; the `feat:` PR corrects it, also `:171`, `:369`). `:352` (**Change at once**: first ground of `docs/proposals/README.md`, consumer check stated) |
| C2 | met | `pr-head/docs/proposals/2026-12-27-burst-size.md:90` (`None` removes "one the read reported"). `:98`–`:102` (a burst the record cannot state is kept, also with another limit; any other *limit_burst* replaces it whole). `:135`–`:137` (table rows). `:149` (reason). `:198` (IOS XE `be` under a dropping action). `:81` (`BurstRate` values that are not whole). `:116` (`TrafficShaping`) and `:336` (*Out of scope*) now say the same. `:288` (P2) |
| C3 | met | Outcome (b). `pr-head/docs/proposals/2026-12-27-burst-size.md:93`–`:95` (the figure is written and read back as a stated burst, not as the device's own). `:153` (the deviation argued, with its end). `:121` ("Reads back" exception). `:138`–`:139` (table rows). `:181`, `:187`, `:203`, `:240` (the figures per family). `:289` (P2) |

### 0. Neutrality
Met, and the delta does not change this. The new vendor passages (VRP "Token Bucket", Junos and Catalyst SD-WAN figures) sit under Neutrality evidence and *Device checks*. The PR body no longer claims acceptance.

### 1. Recorded decisions
- The `GAPS.md` 2026-12-14 design note is now cited as overturned (`:144`), with its ground (`:352`). This is no longer a silent reopening.
- `2026-12-24-driver-rules.md` P4 (a burst does not make the read raise) is kept and extended. The read reports the part it can state (`:98`).
- The new "Reads back" exception (`:121`) is placed beside P3 of `2026-12-27-servers-channels-bindings.md`, which is not on `main` yet. The stated merge order covers it (`:25`), as it covers #146 (see N3).

### 2. Vendor and tool neutrality
The delta changes no family row except to state the driver's figure on Junos OS (5 ms of the rate) and Catalyst SD-WAN (15000, the documented minimum).

The VRP mapping of `pbs` to *peak_bytes* now cites the QoS Configuration Guide's two-rate passage: bucket P counts the committed part (`:215`–`:224`). It also states that no saved page settles the single-rate `car`, and makes that a device check with a measurable outcome (`:252`). That is the right place for an open question. See N2 for what follows if the answer is "additive".

### 3. Placement ladder walked
Unchanged: P1 is rung 3 and P2 is rung 5 `extend`, both carried from 3df23fa. The behaviour change to the two released writes now names its "Change at once" ground and consumer check (`:352`–`:356`), so a period is not required.

### 7. One consumer, and why now
Carried from 3df23fa. The delta changes no count.

### 8. Every write verifiable
- **`set_shaping_rules`.** Writing back what was read is now a no-op for every held burst, reported or not (`:135`), so "Undo" and "Read and write reach" hold.
  - The one remaining read-back difference is a request of `None` that reads back as a figure. It is limited to the families the docstring names, it is recorded as an exception to "Reads back" (`:121`), and the table shows it (`:138`).
  - The "Nothing picked" deviation is argued under "Stated deviations": a refusal would refuse every limit without a burst. It also states its end condition.
- **`set_uplink_bandwidth`.** The same rules hold through "as `ShapingRule.limit_burst` does" (`:286`–`:291`).
- **`set_global_client_bandwidth`.** Unchanged. Its read now states in its docstring that both bursts are `None` (`:299`).
- No new multi-step write, and no member promises the resulting state.

### 9. Precise types
Carried from 3df23fa: met. The delta adds no field or type.

### 10. Proportionality
Carried from 3df23fa: `yes` for both items. The delta adds docstring text only, with no runtime code (C1, C5).

### 11. Method grain
- **The `limit_group` sentence** (`:107`–`:110`) now names the limit, the burst and the scope as shared, and no longer names the priority. The burst stays on the shared object with the limit, so this is still one writer per object, as before. No finding.
- No other change.

### 12. Unambiguous members
- **(a) "Nothing" values.**
  - On a read, `None` in *limit_burst* now has one meaning: no burst the record can state is reported. Any held setting the record cannot state is named by a `lossy:` line (`:98`).
  - In a request, `None` removes exactly what the read reported, and nothing else (`:90`, `:100`).
  - The same holds for `LimitBurst` fields (`:69`) and `BurstRate` values that are not whole (`:81`).
  - The prior finding (C2) is closed.
- **(f) Complete-list writes.** An omitted *limit_burst* has the meaning of the request rule, applied only to what the read reported. No finding.
- **(g) Reads.** A limit that holds a burst the record cannot state is still reported, with the setting named. No finding.
- The checks the delta does not touch are carried from 3df23fa.

### Conditions
None.

### Notes
- **N1 (P1): the Junos OS figure can fall below the documented range.** The driver's figure of 5 ms of the rate (`:181`, `:203`) is below the documented minimum of 1500 bytes for any rate under 2.4 Mbit/s. State the figure as the larger of 5 ms of the rate and 1500 bytes. Otherwise, a request of `None` on a slow limit writes a value the device rejects.
- **N2 (P1): the VRP check could remove a released field.** The VRP device check (`:252`–`:254`) says that if bucket P is additive, `pbs` moves to *excess_bytes* and *peak_bytes* is removed. *Device checks* says none of them blocks the proposal, so this may happen after 0.14.0. Once released, moving a figure to another field and removing *peak_bytes* is a change to a released record. It then needs rung 5 `deprecate`, or a stated "Change at once" ground ("the old result was silently wrong"). Either run the check before the `feat:` PR merges, or say that the follow-up takes the ladder.
- **N3 (P1): two cited texts are not on `main` yet.** The `limit_group` sentence now leaves out the priority because "P6 as built" allows different priorities (`:109`). The "Reads back" exception sits beside a sentence from `2026-12-27-servers-channels-bindings.md` P3. Neither is on `main`, so this review could not check them. The stated merge order covers both. If either proposal changes in its own review, revise this text to match.
- **N4 (P1): "Nothing picked" gets no exception text of its own.** "Reads back" gets a written exception (`:121`), but "Nothing picked" does not, although the deviation is argued (`:153`). The public `ShapingRule` docstring binds either way. Adding a matching sentence to "Nothing picked" would keep that rule's text true on its own.

## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve review on bd4d8c5; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | The delta takes up the prior notes. It sends a burst outside the documented range, as "Refusal grounds" requires, and adds IOS XE as a second family for *peak_bytes*. No member, signature or placement is added. The new findings are notes |
| P2 | accept | yes | Carried from bd4d8c5. The delta does not touch P2's text. P2 inherits the `LimitBurst` change through "as `ShapingRule.limit_burst` does", with no finding |

This review covers the delta from bd4d8c5 to 669910a, which changes one file: `docs/proposals/2026-12-27-burst-size.md`. The PR is still one added file under `docs/proposals/`, which matches `KIND=proposal`. The contract-surface report shows no change.

**Scope: still a refresh.** Most hunks take up the four notes of the prior review (N1, N2 and N4 are taken; N3 is answered with no change, `:409`). Two hunks go beyond the notes, so P1 escalates for them, and both are reviewed in full below:
- **`LimitBurst` (`:71`–`:73`).** A value outside the documented range is now sent and the device decides, instead of being refused per value. This is the maintainer's decision of 2026-12-28 (`:412`–`:416`). RouterOS follows it (`:241`, `:264`–`:265`).
- **IOS XE (`:184`, `:203`–`:205`).** Beside a `pir`, `be` now fills *peak_bytes*. FortiOS's per-IP shaper is also cited as holding no burst (`:251`).

Neither hunk adds a member, a field, a signature or a placement. The first removes a refusal that "Refusal grounds" does not give. The second maps a family onto a field the design already has. Neither raises a condition, so this stays a refresh.

### Prior conditions
The prior review (bd4d8c5) set no conditions. Nothing is carried.

### 0. Neutrality
Met. The new vendor text (IOS XE two-rate `police`, FortiOS `per-ip-shaper`) sits under Neutrality evidence and *Device checks*. The maintainer's paragraph (`:412`–`:416`) names no organisation, site or person.

### 1. Recorded decisions
- **Out-of-range values.** Sending a value outside the documented range is in line with "Refusal grounds" (`public-main/docs/archetypes/README.md:504`–`:517`). A refusal there needs one of these grounds: not exact, no round trip, no way back, no documented form, or no such object. A value outside a published range is none of these. Round 1's text (`:483`) listed it as a per-value refusal. The new text corrects that, and the paragraph at `:412`–`:416` records the decision and its reason (a held burst outside the range must still write back). No recorded decision is reopened.
- **"Nothing picked".** The rule now gets a written exception (`:125`–`:127`), beside the one for "Reads back" (`:121`–`:123`). The "Affected" line names both rules (`:175`). This matches the argued deviation (`:157`–`:162`).
- **VRP device check.** It now says that a later move of `pbs` is a change of a released field and takes the placement ladder (`:259`–`:263`). That is the record's rule, and it is stated where the follow-up will look for it.

### 2. Vendor and tool neutrality
- **IOS XE two-rate policer.** Verified against Cisco's IOS XE "Two-Rate Policing" configuration guide. The syntax is `police cir cir [bc conform-burst] pir pir [be peak-burst]`: in the two-rate form, `be` is the *peak* burst. The guide cites RFC 2698 for the algorithm. In RFC 2698, a green packet takes B from both Tp and Tc, so the peak bucket counts the committed part. That matches the *peak_bytes* docstring ("never added to *committed_bytes*"). With this, *peak_bytes* has two families (VRP and IOS XE), and the device check no longer proposes to remove it (`:261`).
- **Single-rate `be` on IOS XE.** Unchanged. It is an excess only where the exceed action sends the packet on; otherwise it is a `lossy:` setting that is kept (`:200`–`:203`).
- **FortiOS.** The per-IP shaper is now cited, replacing an `unverified:` line (`:251`). The neutrality count does not change: 8 of 13 families for a rule's limit.
- **Junos OS.** The driver's figure is now the larger of 5 ms of the rate and 1500 bytes (`:185`, `:209`), so it stays inside the documented range on slow limits.

### 3. Placement ladder walked
Carried from bd4d8c5: P1 is rung 3 and P2 is rung 5 `extend`. The delta changes no mechanism. The VRP follow-up now names the ladder (`:262`–`:263`).

### 7. One consumer, and why now
Carried from bd4d8c5. The counts do not change: 8 of 13 families for a rule's limit, 5 for an uplink's limit.

### 8. Every write verifiable
- **`set_shaping_rules` and `set_uplink_bandwidth`, out-of-range values.** A value outside the documented range is now sent:
  - if the device rejects it, the write raises the rejection error ("Acknowledged calls");
  - if the device accepts it, the read shows what is held.

  This removes a refusal on a ground the rules do not give, which is the direction question 8 asks for. One gap remains: a device that takes such a value and stores a different one (see N1).
- **RouterOS `bucket-size`.** An exact size that needs more decimals than the device may keep is sent, and the decimal count is a device check (`:264`–`:265`). That follows "Refusal grounds": "a documented form whose effect is not documented is sent, and the open question is listed". A size that no decimal states exactly is still refused as rounded, on the *exact* ground. No finding.
- **IOS XE *peak_bytes*.** It is written only where the held limit has a `pir` (`:205`). Without a `pir`, `be` is an excess, so writing a peak there would not be *exact*, and the refusal stands on a named ground. See N3 for its wording.
- No new multi-step write. No member text promises the resulting state.

### 9. Precise types
Carried from bd4d8c5: met. The delta adds no field or type.

### 10. Proportionality
Carried from bd4d8c5: `yes` for both items. The delta changes docstring text only and adds no runtime code (C1, C5).

### 11. Method grain
No change since bd4d8c5. The delta touches no member's transition, and the `limit_group` sentence is unchanged.

### 12. Unambiguous members
- **(a) *peak_bytes* on two families.** On VRP and on IOS XE it is the size of a second bucket that a conforming packet also draws from, so it has one meaning. The bucket fills at the peak rate: on IOS XE that is the held `pir`, which the record does not state; on VRP it is the CIR, unless the device check finds otherwise. Fill rate is not part of the field's stated meaning, so this is no finding.
- **(e) One form per field.** On IOS XE, `be` fills *excess_bytes* or *peak_bytes* according to whether a `pir` is held. The driver does not have to guess: the configuration line shows the form. No finding.
- **(g) Reads.** A held `pir` on IOS XE is a setting the record cannot state, and it is kept, as on `main`. This is on unchanged lines, and the prior reviews did not raise it. It is not Critical, so it is out of scope here.
- The checks the delta does not touch are carried from bd4d8c5.

### Conditions
None.

### Notes
- **N1 (P1): say what a read gives where the device stores a value other than the one sent.** `LimitBurst` now sends a value outside the documented range. It covers a size the hardware uses in place of the configured one (`:75`–`:76`). It does not cover a device that accepts the value and stores a clamped one in its configuration, which then does not read back. One candidate is VRP's "the value 16777215 is used" on some boards (`:338`–`:340`), if that is a configuration value rather than a hardware one. Either state that case as a normalisation in the driver's docstring, or record that the cited families clamp only in hardware.
- **N2 (P1): give the full source of the two-rate formulas.** The IOS XE passage quotes "Tp(t) = Tp(t) - B" and "Tc(t) = Tc(t) - B" (`:204`–`:205`). Cisco's two-rate policing guide does not print these. It cites RFC 2698, which does. Name RFC 2698 (section 4) as the source beside the `police` reference.
- **N3 (P1): name the refusal for a peak without a `pir`.** "It is written only where the held limit has a `pir`" (`:205`) implies a per-value refusal everywhere else. `LimitBurst` lists "a field it does not hold" and "one amount without another that its form needs", but a `pir` is not an amount. The IOS XE driver's docstring should name the ground (*exact*: without a `pir`, `be` is an excess) and say that no way out exists through the contract, since no member writes a `pir`.
- **N4 (P1): wrap one line.** The RouterOS device check (`:265`) runs past the document's line width. The text does not mislead anyone.

<!-- reviewer: reviewing-change-proposals sha: 21a72f690355bc9f448ebc5a9c019ed153216c12 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Not a status refresh: the VRP device check added to answer the prior N1 (`:269`–`:271`) would let a write substitute a value, which breaks "Reads back". That raises C1, so this review counts as a round. N1 of the prior review suggested this route itself, so the error is the review team's. The fix is small.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | The delta takes up the prior N2, N3 and N4. The IOS XE formula citation is checked and correct, and the peak refusal names a ground "Refusal grounds" gives. No new finding |
| P2 | accept with conditions | yes | The new VRP device check says that a `qos gts` `cbs` the configuration prints as 16777215 is sent and stated as a normalisation. "Reads back" requires a per-value refusal there (C1) |

This review covers the delta from 669910a to 21a72f6. The delta changes one file, `docs/proposals/2026-12-27-burst-size.md`. The PR is still one added file under `docs/proposals/`, which matches `KIND=proposal`. The contract-surface report shows no change. The delta does four things:
- it rewords the IOS XE passage (`:203`–`:207`);
- it adds a VRP device check (`:269`–`:271`);
- it wraps a line (`:266`–`:268`);
- it adds a paragraph answering the prior notes (`:424`–`:426`), and appends the prior review.

It adds no member, field, signature or placement.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| — | none set by the prior review (669910a) | — |

### 0. Neutrality
Met. The new text names vendors only under Neutrality evidence and *Device checks*: IOS XE `police (two rates)` at `:204`, and VRP at `:269`. The answer paragraph (`:424`–`:426`) names no organisation, site or person.

### 1. Recorded decisions
- **IOS XE peak refusal (`:206`–`:207`).** A *peak_bytes* on a limit with no `pir` is refused as "a field that limit does not hold". The reason given is that `be` is an excess there and no member writes a `pir`. This fits "Refusal grounds" (`public-main/docs/archetypes/README.md:505`–`:518`): a single-rate `police` has no documented form for a peak, and the text states that the contract gives no way out. The text needs no *exact* wording; the prior N3 only asked for a named ground.
- **VRP clamp (`:269`–`:271`).** This conflicts with "Reads back" (`public-main/docs/archetypes/README.md:725`–`:727`): "A write never accepts a value it cannot make read back: such a value is refused per value … never dropped, rounded or substituted." See question 8 and C1.

### 2. Vendor and tool neutrality
- **IOS XE two-rate formulas.** The prior review was wrong on this point, and the contributor is right. Checked against Cisco's IOS QoS Command Reference, chapter "N through P" (`qos-cr-book/qos-n1.html`). Its entry `police (two rates)` has, under Usage Guidelines → "Marking Traffic", the lines "Tp(t) = Tp(t) - B" and "Tc(t) = Tc(t) - B" for a conforming packet. The same entry's "Updating Token Buckets" caps Tp at Be, which confirms that `be` is the size of the peak bucket in the two-rate form. The citation at `:204`–`:205` (command and heading) is correct as written, so no RFC 2698 reference is needed.
- The family counts do not change: 8 of 13 for a rule's limit, 5 of 13 for an uplink's limit.

### 3. Placement ladder walked
Carried from 669910a: P1 is rung 3 and P2 is rung 5 `extend`. The delta changes no mechanism.

### 7. One consumer, and why now
Carried from 669910a. No count changes.

### 8. Every write verifiable
- **`set_uplink_bandwidth`, VRP `qos gts` `cbs` (P2).** The evidence says that on some boards "If the configured value of cbs-value is greater than 16777215, the value 16777215 is used" (`:344`–`:346`). The new device check (`:269`–`:271`) has two outcomes:
  - **The configuration prints the value entered.** The clamp is in hardware. The `lossy:` line of `:346` and `LimitBurst`'s "the read gives the configured one" (`:75`–`:76`) already cover it. No finding.
  - **The configuration prints 16777215.** The text says the device "normalises the value, and the driver's docstring says so". In that case the driver knows from the documentation that the value will not read back. "Reads back" forbids accepting it and "Refusal grounds" gives the *round trip* ground. A clamp also differs from the normalisations question 8 lets a docstring state (ordering, a filled default, a forced mode): it replaces the very value the caller asked for. The maintainer's decision of 2026-12-28 (`:418`–`:420`) does not cover this. It sends a value outside the documented range so that the device can refuse it. Here the device does not refuse; it stores another value, and the documentation says so beforehand. See C1.
- **IOS XE *peak_bytes*.** The refusal on a limit without a `pir` now names its ground and says that no way out exists through the contract (`:206`–`:207`). No finding.
- No new multi-step write. No member text promises the resulting state.

### 9. Precise types
Carried from 669910a: met. The delta adds no field or type.

### 10. Proportionality
Carried from 669910a: `yes` for both items. The delta changes text only and adds no runtime code (C1, C5).

### 11. Method grain
No change since 669910a. The delta touches no member's transition.

### 12. Unambiguous members
- **(a) *committed_bytes* on VRP `qos gts`.** The two outcomes give one meaning: what the configuration holds, which reads back. That holds once C1 is met, because a value that would not read back is never written.
- **(e) IOS XE `be`.** Unchanged from 669910a. Whether `be` is *excess_bytes* or *peak_bytes* depends on whether the configuration line holds a `pir`, and the line shows it. No finding.
- The checks the delta does not touch are carried from 669910a.

### Conditions
- **C1 (P2): refuse a VRP `qos gts` `cbs` above 16777215 where the configuration prints the clamp; do not state it as a normalisation.** Rewrite the VRP device check (`:269`–`:271`): "If that is 16777215, the driver refuses a `cbs` above 16777215 per value on those boards ('Reads back': it would not read back), naming the way out, a size up to 16777215." The other outcome stays as written: if the configuration prints the value entered, the `lossy:` line of `:346` covers it. The `feat:` PR's VRP driver docstring says which outcome the device check found. Prior N1 is withdrawn: its suggestion to "state that case as a normalisation in the driver's docstring" was wrong.

### Notes
- **N1 (P1): `:424` calls the review on 669910a "round 3".** That review said "Status refresh … not a round" (`:669`). So far the round-1 response at `:428` is the only round, and this review is the next one. Write "the status refresh of 2026-12-28 (669910a)" instead, so that no later reader takes the cap as spent.

<!-- reviewer: reviewing-change-proposals sha: 0cb1a07e6bc3505fd47571b96e0dd5a1a310ba34 kind: proposal -->
## Review response (testprotocols review team, 2026-12-28)

Status refresh after the approve-with-conditions review on 21a72f6; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | Carried from 21a72f6: the delta does not touch P1's design. The answer paragraph (`:430`–`:433`) is response prose only |
| P2 | accept | yes | Prior C1 is met. The VRP device check (`:269`–`:273`) now refuses a `cbs` above 16777215 per value where the configuration prints the clamp, on the "Reads back" ground, and names the way out. No new finding |

This review covers the delta from 21a72f6 to 0cb1a07. The delta changes one file, `docs/proposals/2026-12-27-burst-size.md`. The PR is still one added file under `docs/proposals/`, which matches `KIND=proposal`. The contract-surface report shows no change. The delta does three things:
- it rewrites the VRP device check (`:269`–`:273`), which answers C1;
- it renames the 669910a review "the status refresh" (`:426`), which answers the prior N1;
- it adds a paragraph answering the 21a72f6 review (`:430`–`:433`).

It adds no member, field, signature, placement or recorded decision. Nothing escalates.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-27-burst-size.md:269`–`:273`: "If that is 16777215, the driver refuses a `cbs` above 16777215 per value on those boards ("Reads back": it would not read back), naming the way out, a size up to 16777215. If it prints the entered value, the `lossy:` line of the VRP evidence below covers it. The driver's docstring says which of the two the check found." This is the wording C1 asked for. Both outcomes are covered, and the "normalisation" route is gone. `:430`–`:432` records it |

### 0. Neutrality
Met. The changed text names a vendor only under *Device checks* (VRP, `:269`). The answer paragraph (`:430`–`:433`) names no organisation, site, host, person or ticket. It cites the prior reviews by commit and date only.

### 1. Recorded decisions
- **VRP refusal (`:270`–`:272`).** This is in line with "Reads back" (`public-main/docs/archetypes/README.md:725`–`:727`). It uses the *round trip* ground of "Refusal grounds" (`:505`–`:511`), and it names both the ground and the way out, as that rule requires.
- **The maintainer's decision of 2026-12-28 (`:420`–`:422`).** The new paragraph keeps it: "a size the device itself refuses is still sent" (`:432`). That is right. The decision covers a value the device refuses. The new refusal covers a value the documentation says the device replaces. The two do not overlap, so nothing is reopened.

### 3. Placement ladder walked
Carried from 21a72f6: P1 is rung 3 and P2 is rung 5 `extend`. The delta changes no mechanism.

### 7. One consumer, and why now
Carried from 21a72f6. No count changes.

### 8. Every write verifiable
- **`set_uplink_bandwidth`, VRP `qos gts` `cbs` (P2).** The device check now has two outcomes.
  - **The configuration prints the clamp.** A value that would not read back is refused per value. No member text states it as a normalisation.
  - **The configuration prints the value entered.** The hardware-size `lossy:` line (`:346`–`:348`) and `LimitBurst`'s "the read gives the configured one" (`:75`–`:76`) cover this case.

  In both outcomes the paired read `get_uplink_limits` shows what was written. No finding.
- No other write is touched.

### 9. Precise types
Carried from 21a72f6: met. The delta adds no field or type.

### 10. Proportionality
Carried from 21a72f6: `yes` for both items. The delta changes text only and adds no runtime code.

### 11. Method grain
No change since 21a72f6. The delta touches no member's transition.

### 12. Unambiguous members
- **(a) *committed_bytes* on VRP `qos gts`.** It now has one meaning in both outcomes: the size the configuration holds, which reads back. No finding.
- The checks the delta does not touch are carried from 21a72f6.

### Conditions
None.

### Notes
- **N1 (P1): `:426` runs past the document's wrap width.** It is the only prose line that does; the others wrap near 120 columns. Rewrapping it with the paragraph keeps the source diff-friendly, as the prior wrap note asked elsewhere.
