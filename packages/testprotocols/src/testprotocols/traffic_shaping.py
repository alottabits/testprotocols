"""Traffic-shaping template — managed SD-WAN appliance.

Defines the abstract contract for an appliance's bandwidth and QoS shaping:
per-uplink bandwidth caps, a global per-client cap, and an ordered set of
shaping rules that match a traffic class and limit / DSCP-mark / prioritize it.

In scope: uplink bandwidth, global per-client bandwidth, and the shaping-rule
list (which also carries DSCP marking).

Support note: per-uplink caps, shaping rules, and DSCP marking are universal
across reviewed appliance families; the **global per-client cap is not** —
several families expose no per-client/per-host primitive, and their drivers
raise unsupported-capability on the per-client methods (a coverage gap, not
a contract leak).

Out of scope: SD-WAN path selection / SLA steering (see ``sdwan_policy_manager``),
firewall rules (see ``l3_firewall`` / ``l7_firewall``), and link impairment
(``netem`` lives on the traffic-controller device, not the appliance).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.router import ClassCounters
from testprotocols.models.sdwan_appliance import BandwidthLimit, ShapingRule


@runtime_checkable
class TrafficShaping(Protocol):
    """Abstract contract for an appliance's bandwidth / QoS shaping."""

    def set_uplink_bandwidth(self, uplink: str, down_kbps: int, up_kbps: int) -> None:
        """Set the down/up bandwidth limit (kbps) for the named WAN *uplink*.

        *down_kbps* and *up_kbps* are not negative; a driver refuses a negative value before
        any device I/O. ``0`` means no limit in that direction, as in ``BandwidthLimit``: the
        driver removes that direction's limit and never writes a zero rate.

        A family that marks a packet once for both a rule's limit and an uplink's downlink
        limit (one packet mark per packet) refuses per value a rule limit beside a held
        downlink limit, and a downlink limit beside a held rule limit.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found limits on *uplink* where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_uplink_limits(self) -> dict[str, BandwidthLimit]:
        """Return ``{uplink: BandwidthLimit}`` for every uplink; an uplink without a limit reads
        ``BandwidthLimit(0, 0)`` (unlimited)."""
        ...

    @deprecated(
        "Deprecated: use get_uplink_limits. Removal not before the first release 6 months after "
        "the release that deprecates it.",
        category=None,
    )
    def get_uplink_bandwidth(self) -> dict[str, tuple[int, int]]:
        """Return ``{uplink: (down_kbps, up_kbps)}`` for every uplink: the fields of
        ``get_uplink_limits()``.

        Deprecated: use :meth:`get_uplink_limits`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    def set_global_client_bandwidth(self, down_kbps: int, up_kbps: int) -> None:
        """Set the global per-client down/up bandwidth limit (kbps).

        ``0`` means no limit in that direction, as in ``BandwidthLimit``: the driver removes
        that direction's limit and never writes a zero rate.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found per-client limits where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_global_client_limit(self) -> BandwidthLimit:
        """Return the global per-client limit."""
        ...

    @deprecated(
        "Deprecated: use get_global_client_limit. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def get_global_client_bandwidth(self) -> tuple[int, int]:
        """Return the global per-client ``(down_kbps, up_kbps)`` limit: the fields of
        ``get_global_client_limit()``.

        Deprecated: use :meth:`get_global_client_limit`. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...

    def set_shaping_rules(self, rules: list[ShapingRule]) -> None:
        """Replace the ordered shaping-rule list with *rules*.

        Each rule's traffic class is its *match* when filled, else its released
        *match_type* / *value*; a match kind the product cannot classify on is refused per
        value, before any change.

        A family that marks a packet once for both a rule's limit and an uplink's downlink
        limit (one packet mark per packet) refuses per value a rule limit beside a held
        downlink limit, and a downlink limit beside a held rule limit.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found shaping-rule list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_shaping_rules(self) -> list[ShapingRule]:
        """Return the shaping rules in evaluation order."""
        ...

    def get_class_counters(self, uplink: str) -> list[ClassCounters]:
        """Return the per-class counters on the named WAN *uplink*.

        One record per class and direction the family counts; the family's default class is
        not reported. *matched* counts the traffic classified into the class, dropped traffic
        included; *dropped* is everything the class discarded, by queue or by policer. A
        counter the family does not publish is ``None``; a record that is mostly ``None`` is
        accepted, and a test that needs the missing counter skips there.

        A family that counts per queue reports the queue's counters under the class the queue
        serves, and its driver states that. No member clears the counters: a test reads twice
        and subtracts. A family with no per-class counter refuses the member
        (``NotSupportedError``).
        """
        ...
