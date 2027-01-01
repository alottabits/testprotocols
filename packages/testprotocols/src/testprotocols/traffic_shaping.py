"""Traffic-shaping template — managed SD-WAN appliance.

Defines the abstract contract for an appliance's bandwidth and QoS shaping:
per-uplink bandwidth caps, the capacity the operator declared for an uplink, a
global per-client cap, and an ordered set of shaping rules that match a traffic
class and limit / DSCP-mark / prioritize it.

In scope: uplink bandwidth limits, the uplink's declared capacity, global
per-client bandwidth, and the shaping-rule list (which also carries DSCP
marking).

Support note: shaping rules and DSCP marking are universal across reviewed
appliance families; the per-uplink limit and the declared capacity are not —
a family whose uplink setting is only a declared capacity refuses the limit
pair, and a family with no declared capacity refuses the declared pair; nor is
the **global per-client cap** — several families expose no per-client/per-host
primitive, and their drivers raise unsupported-capability on the per-client
methods (a coverage gap, not a contract leak).

Out of scope: SD-WAN path selection / SLA steering (see ``sdwan_policy_manager``),
firewall rules (see ``l3_firewall`` / ``l7_firewall``), and link impairment
(``netem`` lives on the traffic-controller device, not the appliance).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.router import ClassCounters
from testprotocols.models.sdwan_appliance import (
    BandwidthLimit,
    DeclaredCapacity,
    LimitBurst,
    ShapingRule,
    UplinkCapacity,
)


@runtime_checkable
class TrafficShaping(Protocol):
    """Abstract contract for an appliance's bandwidth / QoS shaping.

    A burst held with a rate limit is reported beside the rate (``ShapingRule.limit_burst``,
    ``BandwidthLimit.down_burst``, ``up_burst``). A burst the record cannot state does not make a
    limit unreadable whose rate it can state: the read reports the rate, the driver's docstring
    names the setting, and a write treats it as ``ShapingRule.limit_burst`` says. A limit whose rate
    is held in percent or in packets stays unreadable, whatever the form of its burst.
    """

    def set_uplink_bandwidth(
        self,
        uplink: str,
        down_kbps: int,
        up_kbps: int,
        *,
        down_burst: LimitBurst | None = None,
        up_burst: LimitBurst | None = None,
    ) -> None:
        """Set the down/up bandwidth limit (kbps) for the named WAN *uplink*: a limit the device
        enforces on the uplink's traffic (a shaper or policer caps it). *uplink* is the uplink
        name (``testprotocols.wan_uplinks``).

        *down_kbps* and *up_kbps* are not negative; a driver refuses a negative value before any
        device I/O. ``0`` means no limit in that direction, as in ``BandwidthLimit``: the driver
        removes that direction's limit and never writes a zero rate. An *uplink* the device does not
        hold raises ``KeyError``, from the driver's own read before any write. A limit asked over a
        held policy of the kind this member writes that states no limit (one that drops everything,
        say) raises the no-acknowledgement error: its content cannot be told as a limit. ``0`` in
        that direction is sent there, as the removal it is. A policy of another function in the slot
        is refused per value, naming it (``docs/archetypes/README.md``, "Shared-object scope").

        A ``0`` in a direction takes away what the limit write put on the uplink for that
        direction. The policy or filter the driver binds to the uplink belongs to the shaping
        rules and the limit together: it is removed when neither holds anything that needs it,
        that is, after a limit of ``0`` while no shaping rule is held and no other direction's
        limit needs it, and after ``set_shaping_rules([])`` while no limit is held. While one of
        them still needs it, it stays, and the driver's docstring states that. The unbind is sent
        where the family's cited pages show its form; elsewhere the write sends what it sends
        today, the binding stays, and the driver states that in a ``lossy:`` line. Where the
        unbind is sent, a limit of ``0`` takes two steps, the direction's rates and then the
        unbind (and the removal of the policy or filter, where the family holds it as an object
        of its own); a step rejected raises naming it, the driver puts nothing back, and the
        state is the steps applied before it.

        *down_burst* and *up_burst* set the burst of each limit, as ``ShapingRule.limit_burst``
        does: ``None`` asks for the device's own burst and removes one the read reported, also where
        the rate stays the same. To keep a held burst, pass the one ``get_uplink_limits`` returned;
        a burst the record cannot state is then kept too. A family whose form requires a burst
        writes its driver's figure for ``None``, as stated there. A burst for a direction whose rate
        is ``0`` is a caller error (``ValueError``). A family that holds a burst in one direction
        only refuses the other per value.

        The pair (this write and ``get_uplink_limits``) holds enforced limits only; a capacity
        the operator declares is ``set_uplink_declared_capacity``'s, whether or not the device
        also shapes to it; ``get_uplink_limits`` does not report a declaration the declared read
        tags ``ENFORCED``. A family whose uplink setting is only a declared capacity refuses
        both members whole (``NotSupportedError``). A family that enforces a limit in one
        direction and not in the other refuses per value a non-zero limit in the direction it
        cannot enforce; ``0`` stays "no limit in that direction". A setting that is a
        declaration stays on the declared pair whether or not the device also enforces it; the
        limit pair keeps the settings that are only limits; one device setting has one writer,
        and a family with two separate settings implements both pairs. A family whose enforced
        limit is also its
        load-balancing weight states in a ``lossy:`` line that this write also moves the uplink's
        share of load-balanced traffic.

        A family that marks a packet once for both a rule's limit and an uplink's downlink
        limit (one packet mark per packet) refuses per value a rule limit beside a held
        downlink limit, and a downlink limit beside a held rule limit.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found limits on *uplink* where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_uplink_limits(self) -> dict[str, BandwidthLimit]:
        """Return ``{uplink: BandwidthLimit}`` for every uplink: a limit the device enforces on the
        uplink's traffic. Keyed by the uplink name (``testprotocols.wan_uplinks``). The burst of
        each direction is reported with its rate. A family that marks no uplinks reports every
        routed interface.

        An uplink without a limit reads ``BandwidthLimit(0, 0)`` (unlimited); ``(0, 0)`` is never
        a measured or a declared capacity (a declared capacity is read by
        ``get_uplink_declared_capacities``). A family whose uplink setting is only a declared
        capacity refuses the member (``NotSupportedError``), as it refuses
        ``set_uplink_bandwidth``.
        """
        ...

    def set_uplink_declared_capacity(self, uplink: str, capacity: UplinkCapacity) -> None:
        """Declare the capacity of the named WAN *uplink*: the figure the operator entered, which
        the device schedules or steers against; whether it also caps traffic is the declared
        read's tag (``UplinkCapacity``; ``DeclaredCapacity.enforcement``). *uplink* is the
        uplink name (``testprotocols.wan_uplinks``).

        A value given is positive: zero or a negative value is a caller error (``ValueError``),
        raised before any device I/O. An *uplink* the device does not hold raises ``KeyError``,
        from the driver's own read before any write. ``None`` in a direction has one meaning, in
        the write and in the read: the operator declared nothing for that direction. *capacity*
        declares the capacity of *uplink*; a record with both directions ``None`` removes the
        declaration, which leaves the link in the family's automatic mode. What the device uses
        where nothing is declared is not this pair's business.

        A family that can only declare both directions together refuses per value a record with
        one direction ``None``; a family with no automatic mode refuses per value the record with
        both ``None``. A record with one direction declared and the other ``None`` is refused per
        value by every family until a device shows the family accepts it; the driver then
        follows the device.

        A write to an uplink the read tags ``ENFORCED`` also caps its traffic: a test reads the
        tag first. A setting that is a declaration stays on the declared pair whether or not the
        device also enforces it; the limit pair keeps the settings that are only limits; one
        device setting has one writer, and a family with two separate settings implements both
        pairs. A family with no declared capacity refuses this pair (``NotSupportedError``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found declaration on *uplink* where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def get_uplink_declared_capacities(self) -> dict[str, DeclaredCapacity]:
        """Return ``{uplink: DeclaredCapacity}``: the capacity the operator declared for each
        uplink, with whether the device also caps traffic to it
        (``DeclaredCapacity.enforcement``). Keyed by the uplink name
        (``testprotocols.wan_uplinks``).

        The tag is the family's documented behaviour, per uplink where the family sets it per
        uplink, and the driver's docstring cites the source (``CapacityEnforcement``); where no
        source states it, it reads ``UNSTATED``. ``set(get())`` writes ``capacity``: the paired
        write takes the record's *capacity* only.

        The read lists every uplink and always returns a record: a link whose capacity the device
        measures itself reads both directions ``None``. ``None`` in a direction means the operator
        declared nothing for it. What the device uses where nothing is declared is not this
        pair's business. A family with no declared capacity refuses the member
        (``NotSupportedError``).
        """
        ...

    @deprecated(
        "Deprecated: use get_uplink_limits. Removal not before the first release 6 months after "
        "the release that deprecates it.",
        category=None,
    )
    def get_uplink_bandwidth(self) -> dict[str, tuple[int, int]]:
        """Return ``{uplink: (down_kbps, up_kbps)}`` for every uplink: the rates of
        ``get_uplink_limits()``, enforced limits only; it refuses where that member refuses.
        Keyed by the uplink name (``testprotocols.wan_uplinks``).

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
        """Return the global per-client limit.

        *down_burst* and *up_burst* both read ``None``: no reviewed family documents a burst for
        this limit.
        """
        ...

    @deprecated(
        "Deprecated: use get_global_client_limit. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def get_global_client_bandwidth(self) -> tuple[int, int]:
        """Return the global per-client ``(down_kbps, up_kbps)`` limit: the rates of
        ``get_global_client_limit()``.

        Deprecated: use :meth:`get_global_client_limit`. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...

    def set_shaping_rules(self, rules: list[ShapingRule], *, vrf: str | None = None) -> None:
        """Replace the ordered shaping-rule list with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        Each rule's traffic class is its *match* when filled, else its released *match_type* /
        *value*; a match kind the product cannot classify on is refused per value, before any
        change. Where a family's rules act only beside a limit, the driver's docstring says so.

        A ``DscpMatch`` with no value, or with one outside 0 to 63, is a caller error
        (``ValueError``), before anything is sent. A family that matches one DSCP value per rule
        refuses several per value, and one that matches by a value and a mask refuses a set the mask
        cannot express.

        A family that marks a packet once for both a rule's limit and an uplink's downlink
        limit (one packet mark per packet) refuses per value a rule limit beside a held
        downlink limit, and a downlink limit beside a held rule limit.

        The rules of one ``ShapingRule.limit_group`` are held in one place: a changed limit changes
        it for every rule of the group, and the object that holds it goes with the last rule that
        uses it. A rule of a group given with *limit_group* ``None`` gets a limit of its own.

        The policy or filter the driver binds to the uplink belongs to the shaping rules and the
        limit together (``set_uplink_bandwidth``): after ``set_shaping_rules([])`` it is removed
        when neither holds anything that needs it, that is, while no limit is held, and while a
        limit still needs it, it stays, as the driver's docstring states. ``set_shaping_rules([])``
        is sent whatever the rules hold: the removal takes each rule whole, settings no read reports
        included. It is refused only where the family cannot remove the rules, or where the result
        would not read back.

        Requested entries are paired with held ones by the key, the rule's match and
        *unreported_matches* (``ShapingRule``) (``docs/archetypes/README.md``, "Matched by key";
        ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a label, and
        no selector is resolved by a pick ("Nothing picked"): two entries of one request that share
        a label are accepted where the family holds the name as a label; where the family's device
        keys the entry by that name (it refuses a second entry of one name), a request holding two
        entries of one name is refused per value (``NotSupportedError``, naming the name), nothing
        sent.

        Where the device holds two entries of one key, the read reports both. A write whose list
        leaves that key out is sent and removes both, the empty list included. A write whose list
        keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing
        is sent, since the driver cannot tell which of the two to keep; writing the list without
        that key first is the way out. What a cut-off write of the same function left, two entries
        of one key or one object the record cannot state, is completed instead
        (``docs/archetypes/README.md``, "Matched by key"). A request holding two entries of one key
        is a caller error (``ValueError``), naming the key, and nothing is sent.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found shaping-rule list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_shaping_rules(self, *, vrf: str | None = None) -> list[ShapingRule]:
        """Return the shaping rules in evaluation order.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Each rule is returned with its own state (``ShapingRule.enabled``); a rule held switched off
        is returned in its place. Every rule is reported but those named below; a match condition
        the record has no field for is named in the rule's ``unreported_matches``.

        A family that limits by packet marks and queues returns one rule for each marking rule and
        each queue that takes its mark, whoever wrote them. A condition without a field is named in
        ``unreported_matches``: a connection mark, the place where the packet is marked, the
        interface a queue is bound to. A rule is on where its mark and its queue are.

        One condition can be missing there: on a family that holds every ``PortMatch`` for IPv4
        packets only, a rule on a port reads without a word for the address family, and the driver's
        docstring says that the rule takes no IPv6 packet (``ShapingRule``).

        On a family that ``GAPS.md`` (2026-12-26, "rules without the driver's mark that no function
        reports") counts for this member, a rule in a policy container of another name than the
        driver's is reported by no function, for now; the driver's docstring says so and names the
        container.
        """
        ...

    def get_class_counters(self, uplink: str) -> list[ClassCounters]:
        """Return the per-class counters on the named WAN *uplink*, the uplink name
        (``testprotocols.wan_uplinks``). Raises ``KeyError`` for an uplink the device does not
        hold.

        One record per class and direction the family counts; the family's default class is
        not reported. A counter the family does not publish is ``None``; a record that is mostly
        ``None`` is accepted, and a test that needs the missing counter skips there.

        *matched* counts the class's own classified traffic, dropped traffic included, and nothing
        else; ``None`` where the family prints none for the class itself, as on a family that counts
        per queue. *dropped* is the family's printed total for the class itself (everything the
        class discarded), set only where the family prints such a total for the class; a driver
        never adds parts to make it, and it is ``None`` on a family that counts per queue.
        *limiter_dropped* is what the class's own rate limiter (policer) discarded, always the
        class's own. *queue_dropped* is what was discarded in the queue (tail, early and rate-limit
        drops of the queue): the class's own where *queue* is ``None``, shared otherwise.
        *queue_matched* is the traffic the queue received: the class's own where *queue* is
        ``None``, shared otherwise.

        A family that counts per queue reports each class the queue serves, and the record says so
        through *queue*. *queue* names the queue the record's queue-level counters belong to where
        the family counts per queue: two records naming the same queue share those counters, and
        such a queue may also count traffic the device's own classifiers put there. ``None`` means
        every counter in the record is the class's own. A test that needs exact per-class figures
        requires *queue* to be ``None`` or uses *matched* and *limiter_dropped*.

        No member clears the counters: a test reads twice and subtracts. A family with no
        per-class counter refuses the member (``NotSupportedError``).
        """
        ...
