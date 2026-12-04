"""Records of the managed-router capabilities."""

from __future__ import annotations

from dataclasses import dataclass

from testprotocols.models.sdwan_appliance import RuleProtocol
from testprotocols.models.switch import AclDirection


@dataclass(frozen=True)
class OutboundNatRule:
    """An outbound source-NAT rule: inside hosts leave *uplink* sharing one address.

    One rule per uplink, keyed by *uplink*; ports are always rewritten (port overload).
    *source_cidrs* limits the inside sources the rule translates, the empty tuple meaning every
    inside source. *translated_address* is the one address the sources share (a pool of one),
    ``None`` meaning the uplink's own address.
    """

    uplink: str  # the WAN interface traffic leaves through; the key
    source_cidrs: tuple[str, ...] = ()  # inside sources translated; () = every inside source
    translated_address: str | None = None  # None = the uplink's own address; else one address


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
    reused for its two values; its name is the access list's. *matched* counts the traffic
    classified into the class, dropped traffic included; *dropped* is everything the class
    discarded, by queue or by policer. Each counter is ``None`` where the family does not
    publish it.
    """

    class_name: str  # ShapingRule.name, as get_shaping_rules reports it
    direction: AclDirection  # INGRESS or EGRESS on the uplink
    matched_packets: int | None
    matched_bytes: int | None
    dropped_packets: int | None
    dropped_bytes: int | None


@dataclass(frozen=True)
class ProbeConfig:
    """A probe the device keeps running, as ``ReachabilityProbe`` writes and reads it.

    *name* is the key. *target* is an IP address the probe sends ICMP echoes to. *source* is a
    source address the device holds, in address form only. *interval_s* is the time between
    probe runs. *timeout_ms* is how long a run waits for a reply, ``None`` the family's default.
    *vrf* is the routing instance the probe runs in, in the vocabulary of ``RouteEntry.vrf``,
    ``None`` the default table.
    """

    name: str  # the key
    target: str  # an IP address; ICMP echo only
    source: str | None = None  # a source address the device holds
    interval_s: int = 60
    timeout_ms: int | None = None
    vrf: str | None = None  # the routing instance; None = the default table


@dataclass(frozen=True)
class ProbeState:
    """A probe's current result, as ``ReachabilityProbe.get_probe_state`` reads it.

    *reachable* is the plane's own current verdict for the probe; ``None`` = no result yet.
    *rtt_ms* and *loss_percent* are the figures the family prints for the probe (the latest
    echo or a mean; a round or a window), as the driver states; each is ``None`` where the
    family publishes none. The record does not reuse ``PathMetrics``: its ``jitter_ms`` and
    ``link_name`` are required, and an echo probe has neither.
    """

    reachable: bool | None  # the plane's own current verdict; None = no result yet
    rtt_ms: float | None
    loss_percent: float | None
