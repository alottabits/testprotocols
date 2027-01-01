"""Records of the managed-router capabilities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time
from enum import Enum, StrEnum

from testprotocols.models.networking import Secret
from testprotocols.models.sdwan_appliance import RuleProtocol
from testprotocols.models.switch import AclDirection, Duplex, ManagementService


@dataclass(frozen=True)
class OutboundNatRule:
    """An outbound source-NAT rule: inside hosts leave *uplink* sharing one address, or
    untranslated.

    A rule is identified by ``(uplink, source_cidrs, destination_cidrs, unreported_matches)``, the
    prefixes compared as sets and by value. ``None`` is an uplink value of its own: a rule for every
    uplink and a rule that names one are two rules. Several rules may share an uplink. The words of
    *unreported_matches* are compared as a set.

    *uplink* is the uplink name (``testprotocols.wan_uplinks``), or ``None``. *uplink* is ``None``
    where the device's own rule names no interface that the traffic leaves through, so it applies to
    every uplink. It is never derived from the uplinks a rule happens to cover. A family whose rules
    always name an interface refuses ``None`` per value (``NotSupportedError``). ``""`` and
    ``"any"`` are a caller error (``ValueError``). A device rule on several named uplinks reads as
    one rule for each of them.

    *source_cidrs* limits the inside sources the rule matches, the empty tuple meaning every inside
    source. *destination_cidrs* limits the destinations the rule matches, the empty tuple meaning
    every destination. A family that cannot match on a destination refuses a non-empty tuple per
    value.

    *translated_address* is the one address the sources share (a pool of one), ``None`` meaning the
    uplink's own address. Where a rule translates, ports are always rewritten (port overload).
    ``leaves_untranslated=True`` means that traffic the rule matches leaves with its own source
    address, and no later rule translates it. *translated_address* has no meaning there: it reads
    ``None``, and a request that gives both is a caller error (``ValueError``). Such a rule works
    only ahead of the rule it exempts from, so a request lists it first. A family that has no such
    rule refuses ``True`` per value. Neither field is part of the key: they are what the rule does,
    not what it matches.

    ``enabled`` is the entry's own administrative state. ``False`` means the device holds the
    entry switched off by the entry's own setting. ``True`` otherwise,
    also on a family whose entries have no such switch. It is not part of the key: an entry held
    off occupies its key, and a request of that key writes the state the request gives. A family
    whose entries have no switch refuses ``False`` per value. It is not whether the device
    translates by the entry (``NatRules.get_translations``).

    *unreported_matches* names each match condition that no field of the record states, in the
    device's own words, with its value (``dscp=46``, not ``dscp``). The words are sorted, so two
    reads of one rule are equal. The empty tuple means that the reported fields are the whole match.
    A protocol that ``RuleProtocol`` has no member for reads ``RuleProtocol.ANY``, with the protocol
    in this field. When a later release gives a condition a field of its own, its word also stays
    here for the deprecation period, 6 months, beside the new field. Where the member says so, a
    rule also names here another rule, of this list or another, that decides part of its traffic. On
    a write, a rule equal to a held one keeps that rule and its conditions; a rule that names a
    condition no held rule carries is refused per value (``NotSupportedError``), since the record
    cannot say what the condition is; a rule given without the held rule's conditions is another
    rule, written as asked, without them (``docs/archetypes/README.md``, "Read and write reach").
    """

    uplink: str | None  # the uplink traffic leaves through; None = every uplink
    source_cidrs: tuple[str, ...] = ()  # inside sources matched; () = every inside source
    translated_address: str | None = None  # None = the uplink's own, if translated
    enabled: bool = field(default=True, kw_only=True)  # the entry's own administrative state
    destination_cidrs: tuple[str, ...] = field(default=(), kw_only=True)  # () = every destination
    leaves_untranslated: bool = field(default=False, kw_only=True)  # exempt from translation
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


class UplinkTranslationState(StrEnum):
    """The outbound source translation of one uplink, as ``UplinkTranslation.state`` names it.

    ``OWN_ADDRESS``: traffic leaving by the uplink is translated to the uplink's own address.
    ``UNTRANSLATED``: it leaves untranslated. ``OTHER``: it is translated another way (to a
    pool or another address). ``UNKNOWN``: the device printed a translation word the driver
    does not recognise; it is reported, never raised and never mapped to another state.
    """

    OWN_ADDRESS = "own_address"  # translated to the uplink's own address
    UNTRANSLATED = "untranslated"  # leaves untranslated
    OTHER = "other"  # translated another way (to a pool or another address)
    UNKNOWN = "unknown"  # a translation word the driver does not recognise


@dataclass(frozen=True)
class UplinkTranslation:
    """The outbound source translation of one uplink, as ``NatRules.get_uplink_translation`` reads.

    *uplink* is the uplink traffic leaves through, the key: the uplink name
    (``testprotocols.wan_uplinks``).
    *state* is how traffic leaving by *uplink* is translated (``UplinkTranslationState``).
    ``None`` has one meaning: the device does not publish the translation state of this uplink.
    A translation word the driver does not recognise is ``UNKNOWN``, never ``None``.
    """

    uplink: str  # the uplink traffic leaves through; the key
    state: UplinkTranslationState | None  # None = the device does not publish it


class NatInterfaceRole(StrEnum):
    """Which side of the translation an interface is marked as."""

    INSIDE = "inside"  # traffic arriving here is translated when it leaves by an outside one
    OUTSIDE = "outside"  # traffic leaving here is translated


@dataclass(frozen=True)
class NatInterfaceMark:
    """One interface's NAT mark, as NatRules reads it."""

    interface: str  # the routed interface name, as RoutedInterfaces lists it; the key
    role: NatInterfaceRole


@dataclass(frozen=True)
class OneToOneUplinkState:
    """Whether one uplink applies the 1:1 mappings, as NatRules reads it."""

    uplink: str  # the uplink name (testprotocols.wan_uplinks); the key
    enabled: bool


@dataclass(frozen=True)
class NatTranslation:
    """One active address translation the device holds, as ``NatRules.get_translations`` reads.

    *inside_address* is always the host on the inside and *translated_address* what the outside
    sees for it, whichever side opened the flow. A port is ``None`` for a protocol without ports,
    and the ports and destination are ``None`` for a static mapping listed with no flow.
    """

    protocol: RuleProtocol | None  # None = an address-only entry
    inside_address: str  # the host on the inside, as it sends
    inside_port: int | None
    translated_address: str  # what the outside sees for it
    translated_port: int | None
    destination_address: str | None  # the remote end; None where the entry has none
    destination_port: int | None


@dataclass(frozen=True)
class ClassCounters:
    """One shaping class's counters in one direction, as ``TrafficShaping.get_class_counters``
    reads them.

    *class_name* is the ``ShapingRule.name``, as ``get_shaping_rules`` reports it.
    *direction* is ``INGRESS`` or ``EGRESS`` on the uplink: the type is ``AclDirection``,
    reused for its two values; its name is the access list's. Each counter is ``None`` where
    the family does not publish it.

    *matched* counts the class's own classified traffic, dropped traffic included, and nothing else;
    ``None`` where the family prints none for the class itself, as on a family that counts per
    queue. *dropped* is the family's printed total for the class itself (everything the class
    discarded), set only where the family prints such a total for the class; a driver never adds
    parts to make it, and it is ``None`` on a family that counts per queue. *limiter_dropped* is
    what the class's own rate limiter (policer) discarded, always the class's own. *queue_dropped*
    is what was discarded in the queue (tail, early and rate-limit drops of the queue): the class's
    own where *queue* is ``None``, shared otherwise. *queue_matched* is the traffic the queue
    received: the class's own where *queue* is ``None``, shared otherwise.

    *queue* names the queue the record's queue-level counters belong to where the family counts per
    queue: two records naming the same queue share those counters, and such a queue may also count
    traffic the device's own classifiers put there. ``None`` means every counter in the record is
    the class's own. A test that needs exact per-class figures requires *queue* to be ``None`` or
    uses *matched* and *limiter_dropped*.
    """

    class_name: str  # ShapingRule.name, as get_shaping_rules reports it
    direction: AclDirection  # INGRESS or EGRESS on the uplink
    matched_packets: int | None
    matched_bytes: int | None
    dropped_packets: int | None
    dropped_bytes: int | None
    queue: str | None = None  # the queue the queue-level counters are; None = the class's own
    limiter_dropped_packets: int | None = None  # discarded by the class's own rate limiter
    limiter_dropped_bytes: int | None = None
    queue_dropped_packets: int | None = None  # discarded in the queue (tail, early, rate-limit)
    queue_dropped_bytes: int | None = None
    queue_matched_packets: int | None = None  # the traffic the queue received
    queue_matched_bytes: int | None = None


class ProbeStart(StrEnum):
    """How a held probe starts, as ``ProbeSchedule.start`` names it.

    ``NOW``: when the schedule is written. ``AT_TIME``: at ``ProbeSchedule.start_time``.
    ``ON_TRIGGER``: the probe is held ready, and an event or a command outside this record starts
    it; what that is, no member here reads or writes. The value is the setting the device holds: it
    stays the same after the time has passed or the trigger has fired.
    """

    NOW = "now"  # starts when the schedule is written
    AT_TIME = "at_time"  # starts at start_time
    ON_TRIGGER = "on_trigger"  # held ready; something outside this record starts it


@dataclass(frozen=True, kw_only=True)
class ProbeStartDate:
    """The date of a probe's start.

    *year* ``None`` means that the date names no year. On a write, a month outside 1 to 12, a day
    the month does not have and a year below 1 are caller errors (``ValueError``); 29 February
    without a year is a date. A family that needs a year, or holds none, refuses the other form per
    value.
    """

    month: int
    day: int
    year: int | None = None  # None = the date names no year


@dataclass(frozen=True, kw_only=True)
class ProbeSchedule:
    """When a probe runs, as ``ProbeConfig.schedule`` holds it.

    *start* says how it starts. *start_time* is a time of day on the device's own clock, set exactly
    with ``ProbeStart.AT_TIME``. *start_date* belongs to ``AT_TIME`` too; ``None`` means that no
    date is named, and a device that fills one in reads back with it. *lifetime_s* is how long the
    probe runs from its start; ``None`` means that no end is set. *daily* ``True`` means that it
    starts again every day: at *start_time* with ``AT_TIME``, and with another start at a time of
    day that is the device's own. *age_out_s* is how long the device keeps the probe while it does
    not run before deleting it; ``None`` means that it never does. After that deletion the probe is
    an unknown name, also where a static route follows it; ``StaticRoute.probe`` says what the route
    then reads.

    On a write these are caller errors (``ValueError``, before any request): ``AT_TIME`` without
    *start_time*; *start_time* or *start_date* with another start; a *start_time* with a time zone
    or a fraction of a second; a *lifetime_s* or *age_out_s* below 1.
    """

    start: ProbeStart = ProbeStart.NOW
    start_time: time | None = None  # set exactly with AT_TIME
    start_date: ProbeStartDate | None = None  # AT_TIME only; None = no date is named
    lifetime_s: int | None = None  # None = no end is set
    daily: bool = False  # True = starts again every day
    age_out_s: int | None = None  # None = the device never deletes the probe by itself


class EchoCount(Enum):  # request and result
    """The echoes per run of a probe that holds no number of its own (``ProbeConfig.echo_count``).

    ``UNSTATED``: the probe holds no number, and the family's documentation states no default. In a
    request it is that same state, no number of its own: the driver writes none and removes a held
    one. It never says that the caller cannot tell. A plain ``Enum``, not a ``StrEnum``, as
    ``LocalAccounts`` is.
    """

    UNSTATED = "unstated"  # the probe holds none and the documentation states no default


@dataclass(frozen=True, kw_only=True)
class ProbeKey:
    """The key of one probe, in the fields of ``ProbeConfig``.

    ``probe_id`` is ``None``, never a copy of the name, where the name is the key: select by
    ``probe_id`` where it is given, else by ``name`` and ``owner``.
    """

    name: str | None  # None = the device holds no name for the probe
    owner: str | None  # None = no owner other than the driver's is part of the key
    probe_id: str | None  # None = the name is the key


@dataclass(frozen=True)
class ProbeConfig:
    """A probe the device holds, as ``ReachabilityProbe`` writes and reads it.

    On a family that names its probes the key is ``(owner, name)``. On a family that numbers them
    the key is ``probe_id``, and ``name`` is a label. ``name`` is ``None`` where the device holds no
    name for the probe.

    ``owner`` is the first part of a two-part name. ``None``: no owner other than the driver's is
    part of the key. It does not say who made the probe. The driver's docstring names its own owner;
    that name as a value is refused per value, the message pointing to ``None``. A family without
    such a part refuses every other value than ``None``. A free text that the device calls "owner"
    is not this field, and the driver's docstring says that it is not reported.

    ``probe_id`` is the identifier the device keeps the probe under, where that is not its name;
    ``None`` where the name is the key. A family without one refuses any other value.

    ``source_interface`` is the interface whose address the probe sends from. ``None``: the probe
    names none, on a read and on a write. It is not the egress interface that ``set_probe`` derives
    from the route to the target; that one is not read here. A family whose probe holds either
    ``source`` or ``source_interface``, but not both at once, refuses both together. A
    *source_interface* takes the place of a held *source* there.

    ``echo_count`` is the number of echoes in one run. A read gives the number held, or the default
    the family's documentation states; ``EchoCount.UNSTATED`` where the probe holds none and the
    documentation states no default; ``None`` only where the family, or the probe's type, has no
    such setting. ``None`` on a write makes no statement: a held probe keeps its number, and a new
    one gets the number the driver's docstring names. ``UNSTATED`` on a write leaves the probe
    without a number of its own, a held one included; a family whose read never gives it refuses it
    per value. A family without the setting refuses both.

    An *owner*, *probe_id* or *source_interface* that is empty, blank or contains a line break, an
    *owner* without a *name*, and an *echo_count* below 1 are caller errors (``ValueError``).

    *target* is an IP address the probe sends ICMP echoes to. *source* is a source address the
    device holds, in address form only. *interval_s* is the time between probe runs; ``None`` means
    that the probe runs once each time it is started. *timeout_ms* is how long a run waits for a
    reply, ``None`` the family's default. On a write these are caller errors (``ValueError``, before
    any request): a *name* that is empty, blank or contains a line break; a *target* or *source*
    that is not an address; a *source* of another address family than the *target*; a *source* of
    ``0.0.0.0`` or ``::``; a *vrf* given as the empty string; an *interval_s* below 1; a negative
    *timeout_ms*. A well-formed value a family cannot hold is refused per value
    (``NotSupportedError``) after these checks; a *timeout_ms* of 0 is a value, refused per value
    where the family cannot set it. *vrf* is the routing instance the probe runs in, in the
    vocabulary of ``RouteEntry.vrf``; ``None`` is the instance the driver works in by default, which
    its docstring names; it has no other name here (``docs/archetypes/README.md``, "One meaning of
    ``vrf``"). *enabled* is the caller's choice, read from the configuration: ``True`` means the
    device holds the probe scheduled, also while it waits for its start time or its trigger and
    after its lifetime has passed; ``False`` means it holds the probe not scheduled (no schedule, or
    its own switch off). *schedule* is the schedule the device holds for the probe. A probe not
    scheduled reads each setting the device still holds, and the default for every other. A delay
    after the probe or the device starts is not a start time: it is not reported, and a write keeps
    it as held. A delay the schedule holds as its start, in place of "now", is a start this record
    cannot state (``ReachabilityProbe.get_probe``). Whether the device is running the probe now, and
    what it found, are read through ``ReachabilityProbe.get_probe_state``.
    """

    name: str | None  # the key, or a label where probe_id is the key; None = the probe has none
    target: str  # an IP address; ICMP echo only
    source: str | None = None  # a source address the device holds
    interval_s: int | None = 60  # None = one run each time it is started
    timeout_ms: int | None = None
    vrf: str | None = None  # the routing instance; None = the driver's default
    enabled: bool = field(default=True, kw_only=True)  # True = held scheduled
    schedule: ProbeSchedule = field(default=ProbeSchedule(), kw_only=True)
    owner: str | None = field(default=None, kw_only=True)  # first part of a two-part name
    probe_id: str | None = field(default=None, kw_only=True)  # None = the name is the key
    source_interface: str | None = field(default=None, kw_only=True)  # None = names none
    echo_count: int | EchoCount | None = field(default=None, kw_only=True)  # per run, 1 or more


class ProbeVerdict(StrEnum):
    """The plane's own verdict for a configured probe, as ``ProbeState.verdict`` carries it.

    ``REACHABLE``: the probe's target answers. ``UNREACHABLE``: it does not. ``NOT_REACHED``: the
    family reports the target as not reached and its word covers both "the probe ran and found it
    unreachable" and "no result"; the driver cannot tell which. ``NO_RESULT``: the device reports no
    current result for the probe, whether it has not produced its first one or does not run
    (``ProbeConfig.enabled``, ``ProbeConfig.schedule``).

    ``UNREACHABLE`` means the probe ran and found the target unreachable; ``NO_RESULT``: the device
    reports no current result for the probe, whether it has not produced its first one or does not
    run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``). A family whose own verdict word covers
    both reports ``UNREACHABLE`` only where a second documented value of the same read shows a
    result exists, ``NO_RESULT`` where that value shows none, and ``NOT_REACHED`` where it cannot
    tell the two apart; never ``UNREACHABLE`` for a probe that may not have run, and never ``None``
    (it does publish a verdict). A test that needs "the probe ran and failed" requires
    ``UNREACHABLE``.

    ``UNKNOWN``: a word the driver does not recognise, and nothing else
    (``docs/archetypes/README.md``, "Unrecognised word").
    """

    REACHABLE = "reachable"
    UNREACHABLE = "unreachable"  # the probe ran and found the target unreachable
    NOT_REACHED = "not_reached"  # the family's word covers unreachable and no result
    NO_RESULT = "no_result"  # the device reports no current result for the probe
    UNKNOWN = "unknown"  # a word the driver does not recognise


class ProbeSpan(StrEnum):
    """What a probe's figures cover, as ``ProbeState.figures_span`` names it.

    ``LATEST_ECHO``: the latest single echo. ``LAST_ROUND``: the last completed round or test.
    ``CURRENT_ROUND``: the round in progress. ``WINDOW``: a window of several rounds.
    ``UNSTATED``: the family prints figures without stating what they cover.
    """

    LATEST_ECHO = "latest_echo"  # the latest single echo
    LAST_ROUND = "last_round"  # the last completed round or test
    CURRENT_ROUND = "current_round"  # the round in progress
    WINDOW = "window"  # a window of several rounds
    UNSTATED = "unstated"  # the family prints figures without stating what they cover


@dataclass(frozen=True)
class ProbeState:
    """A probe's current result, as ``ReachabilityProbe.get_probe_state`` reads it.

    *verdict* is the plane's own current verdict for the probe (``ProbeVerdict.NO_RESULT`` while the
    device reports no result, where the family's read shows that; see
    ``ProbeVerdict.NOT_REACHED``). ``None`` has one meaning: the family publishes no verdict of its
    own for this probe; the driver never derives one (not from loss, a threshold or any other
    field). A family that prints figures but no verdict returns them with ``verdict=None``, so a
    test that needs a verdict fails at once instead of waiting.

    ``UNREACHABLE`` means the probe ran and found the target unreachable; ``NO_RESULT``: the device
    reports no current result for the probe, whether it has not produced its first one or does not
    run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``). A family whose own verdict word covers
    both reports ``UNREACHABLE`` only where a second documented value of the same read shows a
    result exists, ``NO_RESULT`` where that value shows none, and ``NOT_REACHED`` where it cannot
    tell the two apart; never ``UNREACHABLE`` for a probe that may not have run, and never ``None``
    (it does publish a verdict). A test that needs "the probe ran and failed" requires
    ``UNREACHABLE``.

    *rtt_ms* and *loss_percent* are the figures the family prints for the probe; each is
    ``None`` where the family publishes none.
    *figures_span* is the span the figures cover, a ``ProbeSpan``. It is set exactly when at
    least one figure is set, and ``None`` when neither is. Both figures of one read cover the same
    span: where a family prints the two over different spans, the driver reports the one whose
    span it can state and leaves the other ``None``.

    The record does not reuse ``PathMetrics``: its ``jitter_ms`` and ``link_name`` are
    required, and an echo probe has neither.
    """

    verdict: ProbeVerdict | None  # the plane's own verdict; None = the family publishes none
    rtt_ms: float | None
    loss_percent: float | None
    figures_span: ProbeSpan | None = None  # set exactly when rtt_ms or loss_percent is set


class FlowExportProtocol(StrEnum):
    """The export format of flow records, as ``FlowExportConfig.protocol`` names it."""

    NETFLOW_V5 = "netflow_v5"
    NETFLOW_V9 = "netflow_v9"
    IPFIX = "ipfix"


@dataclass(frozen=True)
class FlowExportConfig:
    """The export of flow records to one collector, as ``FlowExport`` writes and reads it.

    *collector_address* and *collector_port* name the collector; the port is required, as the class
    has no single standard port. *protocol* is the export format, a field because the test decodes
    what it captures and the families export different versions. *interfaces* are the interfaces
    whose received (ingress) traffic is exported. *source* is the source address of export packets,
    an address the device holds, in address form only. *sampling_rate* is one packet in N, 1 meaning
    every packet. ``interfaces=()`` means that the export is held and no interface feeds it, never
    "every interface". A family that cannot hold such an export refuses it per value. Removal is
    ``set_flow_export(None)``. A *collector_port* of 0 is a caller error (``ValueError``). *enabled*
    is the export's own switch as configured, that of the record's collector: ``False`` means the
    device holds the export to it switched off by its own setting; ``True`` otherwise, also on a
    family whose export has no such setting. A device-wide flow service is not the export's.

    *source_interface* is the interface whose address the export packets carry. ``None``: the export
    names none, on a read and on a write. A family that holds either an address or an interface
    refuses both together, and refuses the form it does not have per value, naming the other. A read
    gives the form the device holds and derives neither from the other.
    """

    collector_address: str
    collector_port: int  # required: the class has no single standard port
    protocol: FlowExportProtocol
    interfaces: tuple[str, ...]  # interfaces whose received traffic is exported
    source: str | None = None  # the source address of export packets
    sampling_rate: int | None = None  # one packet in N; 1 = every packet
    enabled: bool = field(default=True, kw_only=True)  # the export's own switch
    source_interface: str | None = field(default=None, kw_only=True)  # None = names none


@dataclass(frozen=True)
class PortLinkConfig:
    """The configured speed, duplex and negotiation of a physical port, as ``PortLink`` holds it.

    *speeds_mbps* are speeds in Mbit/s, a set without an order. With ``auto_negotiate=True`` they
    are the speeds the port advertises, an empty set meaning no restriction, and *duplex* is the
    only duplex mode advertised, ``None`` meaning no restriction. ``auto_negotiate=False``: the
    configuration switches negotiation off. *speeds_mbps* then holds the one speed it sets (two or
    more are a ``ValueError``), and *duplex* the mode it sets; an empty set or ``None`` means that
    it sets none. The record states what is configured. What the port does with it is the device's,
    also whether it negotiates after all, and ``PortStatus`` reports the result. A family that
    cannot hold the port without a speed, or without a duplex mode, refuses that per value, naming
    the one it needs. ``Duplex.AUTO`` is not a value of this record (``ValueError``): *duplex* is
    ``Duplex.FULL``, ``Duplex.HALF`` or ``None``.
    """

    auto_negotiate: bool
    speeds_mbps: frozenset[int] = frozenset()  # empty = not restricted, or none set
    duplex: Duplex | None = None  # FULL or HALF (AUTO is refused); None = not restricted or set


@dataclass(frozen=True)
class ControlPlaneClassCounters:
    """One control-plane class's counters, as ``ControlPlaneProtection`` reads them.

    *class_name* is the family's own class, protocol or policer name, the device's own word: the
    classes are fixed packet types on some families and user-defined on others. A counter the
    family does not publish is ``None``.
    """

    class_name: str  # the family's own class, protocol or policer name
    passed_packets: int | None  # None = not published
    dropped_packets: int | None  # None = not published


@dataclass(frozen=True)
class ManagementServiceState:
    """Whether the device accepts one management service, as ``ManagementServices`` reads it.

    *enabled* is ``True`` when the device accepts the service on at least one interface or line,
    an access filter aside; ``None`` where the family has the service but publishes no state for
    it.
    """

    service: ManagementService
    enabled: bool | None  # None = the family publishes no state for the service


class SnmpAccess(StrEnum):
    """The access level of an SNMP community, as ``SnmpCommunity.access`` names it."""

    READ_ONLY = "read_only"
    READ_WRITE = "read_write"


class SourcesCover(StrEnum):
    """Which requests the sources of a community decide (``SnmpCommunity.sources_cover``)."""

    ALL_REQUESTS = "all_requests"
    OWN_ADDRESS_FAMILY = "own_address_family"


@dataclass(frozen=True)
class SnmpCommunity:
    """One SNMP community, as ``SnmpAgent`` writes and reads it.

    *name* is the community string as a ``Secret``: on a read in the form the family gives it
    (``CLEAR``, ``DEVICE_STORED`` or ``UNREADABLE``), on a write ``CLEAR`` or ``DEVICE_STORED``; it
    is left out of ``repr``. *allowed_sources* are the CIDRs of both address families that may use
    the community. ``()``: the device holds no list for it.

    *view* names the MIB view the community is limited to. ``None``: it is limited to none, and the
    family's own rule applies, which the driver's docstring gives. A family that cannot limit a
    community to a view refuses a value per value. The view itself is another object: a write that
    names one the device does not hold is sent, and the device decides.

    On a family where the community names a group and the group names the view, *view* is the one
    the group gives for the community's *access*. A held community whose *view* and *access* stay
    the same keeps its group, also when its sources change. Any other community with *view* ``None``
    names no group, a new one included. Any other with a view names the held group that gives that
    view; where none does, or several do, it is refused per value, naming them. No write changes or
    creates a group, since others can use it.

    *sources_cover* says which requests *allowed_sources* decides; the family's form fixes it, and
    every read with sources states it. ``ALL_REQUESTS``: one list decides all requests, so a request
    from an address family without a source is refused. ``OWN_ADDRESS_FAMILY``: a list decides the
    requests of its own address family alone. Where the sources name one address family, the device
    holds no list for the other, and they say nothing of its requests. ``None``: there are no
    sources or, in a request, the caller asks for neither form and takes the family's. A request
    that states the other one is refused per value, so a test that needs one of the two asks for it.

    ``enabled`` is the community's administrative state, as ``SyslogServer.enabled`` states it
    for a destination.

    A community is identified by its string. The same string twice in one request is a caller error
    (``ValueError``). Two ``DEVICE_STORED`` forms of one string may differ, and the driver's
    docstring says whether it can tell; where it cannot, the device decides.
    """

    name: Secret = field(repr=False)  # the community string, in the form the family gives it
    access: SnmpAccess
    allowed_sources: tuple[str, ...] = ()  # CIDRs that may use it; () = no list held
    enabled: bool = field(default=True, kw_only=True)  # the community's own state
    view: str | None = field(default=None, kw_only=True)  # the MIB view; None = limited to none
    sources_cover: SourcesCover | None = field(default=None, kw_only=True)  # by the family's form


class CellularTechnology(StrEnum):
    """The radio technology of a cellular data session, one member per generation.

    ``NR`` is any 5G connection, standalone or not; ``CellularState.nr_standalone`` tells the two
    apart. ``UNKNOWN``: a word the driver does not recognise, and nothing else
    (``docs/archetypes/README.md``, "Unrecognised word").
    """

    GSM = "gsm"
    UMTS = "umts"
    LTE = "lte"
    NR = "nr"
    UNKNOWN = "unknown"  # a word the driver does not recognise


@dataclass(frozen=True)
class CellularState:
    """The state of a cellular data link, as ``CellularWan.get_cellular_state`` reads it.

    Every field is ``None`` where the family, or the technology in use, reports none. *operator*
    is the network's name, ``None`` where the family prints digits only; *plmn* is the network's
    MCC and MNC digits, ``None`` where it prints a name only. *plmn* is the MCC followed by the
    MNC, digits only with no separator. *technology* is that of the data session; an
    unrecognised technology word reads ``UNKNOWN``.
    *nr_standalone* is ``True`` for 5G standalone and ``False`` for 5G non-standalone
    (an LTE anchor with NR data); it is ``None`` where *technology* is not ``NR``, and where the
    family does not publish the mode in a read. A configured mode setting is not a read of the
    mode: the driver does not derive the field from it. *sinr_db* is what some families label
    SNR. *apn* is that of the profile the session uses.

    A status the device prints as not registered is ``False``. *plmn* is ``None`` where the printed
    digits do not show their number. Where several sessions are active, the one of the interface
    asked for is reported.
    """

    registered: bool | None
    operator: str | None  # the network's name
    plmn: str | None  # the network's MCC and MNC digits
    technology: CellularTechnology | None
    nr_standalone: bool | None  # True = 5G standalone; False = non-standalone; else None
    rssi_dbm: float | None
    rsrp_dbm: float | None
    rsrq_db: float | None
    sinr_db: float | None  # what some families label SNR
    apn: str | None  # of the profile the session uses
    ip_address: str | None
    session_up: bool | None


class DslLineStatus(StrEnum):
    """The training state of an xDSL line, as ``DslLineState.state`` names it.

    *state* ``UP`` means synchronised and carrying data. ``UNKNOWN``: the driver cannot tell
    which state applies: the device printed a word the driver's mapping does not hold, or says
    it cannot tell (``docs/archetypes/README.md``, "Unrecognised word").
    """

    UP = "up"
    TRAINING = "training"
    DOWN = "down"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class DslLineState:
    """The state of an xDSL line, as ``DslWan.get_dsl_state`` reads it.

    *mode* is the trained standard in the family's own word, an open value. Every optional field
    is ``None`` where the family does not print it, and the rates are ``None`` unless the line is
    up.
    """

    state: DslLineStatus  # UP = synchronised, carrying data
    mode: str | None  # the trained standard, in the family's own word
    downstream_kbps: int | None
    upstream_kbps: int | None
    snr_margin_down_db: float | None
    snr_margin_up_db: float | None


class RemoteLoginAuth(StrEnum):
    """How a remote-login line is to authenticate: the request enum.

    ``LOGIN_ORDER``: the line follows the device's login order, which may itself name the local
    accounts (``OperatorLogin.get_login_order``). ``LOCAL_ACCOUNTS``: the line itself checks the
    device's local user table, whatever the login order holds. A family whose lines have no such
    mode refuses ``LOCAL_ACCOUNTS`` per value. ``LOCAL_ACCOUNTS`` here is not the login source
    ``operator_login.LOCAL_ACCOUNTS``, which names the local accounts in an order.
    """

    LOGIN_ORDER = "login_order"  # by the login order (get_login_order)
    PASSWORD = "password"  # by a password of the line's own
    LOCAL_ACCOUNTS = "local_accounts"  # by the device's own local user table
    NONE = "none"  # no authentication
    AS_HELD = "as_held"  # keep the mode the line holds, whatever it is


class RemoteLoginAuthKind(StrEnum):
    """How a remote-login line authenticates, as read: the result enum.

    ``LOGIN_ORDER``: the line follows the device's login order, which may itself name the local
    accounts. ``LOCAL_ACCOUNTS``: the line itself checks the device's local user table, whatever
    the login order holds. ``LOCAL_ACCOUNTS`` here is not the login source
    ``operator_login.LOCAL_ACCOUNTS``, which names the local accounts in an order.

    ``OWN_ORDER``: the line uses a login order of its own, which ``get_login_order`` does not
    report. The request enum has no such member, since the contract does not write that order.
    """

    LOGIN_ORDER = "login_order"
    PASSWORD = "password"
    LOCAL_ACCOUNTS = "local_accounts"
    NONE = "none"
    OWN_ORDER = "own_order"  # by a login order of the line's own
    UNKNOWN = "unknown"  # a mode word the driver does not recognise


@dataclass(frozen=True)
class RemoteLoginLine:
    """One remote-login line's authentication mode, as OperatorLogin reads it."""

    line: str  # the device's own name of the line, line range or line class; the key
    auth: RemoteLoginAuthKind
