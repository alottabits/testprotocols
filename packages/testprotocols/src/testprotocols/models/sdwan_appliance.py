"""Data models for the vendor-neutral SD-WAN **appliance** capabilities.

These back the managed-appliance capability protocols composed by
``devices.sdwan.SdwanApplianceDevice`` (distinct from the Linux digital twin's
``SdwanRouterDevice``).

**Vendor neutrality is part of the contract.** Field value-vocabularies are
*normalized* and owned here as ``StrEnum`` types: members are plain strings (so
serialization to a vendor's REST/JSON API is trivial), constructing from a value
validates it (``RuleAction("x")`` raises ``ValueError``), and the types give
static checking at every driver/test call site. A testbed plugin maps its
product's representation to/from these neutral values; no vendor identifier, raw
payload, or vendor-specific vocabulary ever appears in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum

from testprotocols.models.networking import Secret
from testprotocols.models.ports import PortRange

# Syslog destinations: defined in ``testprotocols.models.syslog``, re-exported here unchanged
# so every released import keeps working (``SPLITS.md``).
from testprotocols.models.syslog import SyslogRole as SyslogRole
from testprotocols.models.syslog import SyslogServer as SyslogServer


class RuleAction(StrEnum):
    """Action a rule takes on a match: what the rule says.

    ``ALLOW``: the rule passes the traffic. ``DENY``: the rule discards the traffic. ``REJECT``: the
    rule itself is configured to answer the sender, with whichever answer the device's reject sends
    (an ICMP unreachable, a TCP reset); the form of the answer is not modelled. Whether the device
    answers a discard because of an interface or device-wide setting is outside the rule record:
    these members neither read nor write it. ``DENY`` makes no claim that a discard goes unanswered.

    Per family: a family whose rules have one discarding action and no option to answer reports
    ``DENY`` and refuses ``REJECT`` per value; a family with a separate reject action, or whose deny
    carries an explicit option to answer, reports ``REJECT`` for a rule with that action or that
    option set, and ``DENY`` for the others. The same holds in an access-list rule
    (``SwitchAclRule``): an interface's unreachables setting is outside the record. ``REJECT`` has
    the meaning ``FirewallRuleAction.REJECT`` already has on the packet-filter record (the rule
    answers the sender); the two enums stay separate (``FirewallRuleAction`` also holds actions
    these rule lists do not have). An unrecognised action word makes the read raise, naming the rule
    (``docs/archetypes/README.md``, "Unrecognised word": the enum has no ``UNKNOWN`` member).

    *The period.* The narrowed meaning of ``DENY`` takes effect at the end of the deprecation period
    of its released meaning, not at once. During the period a driver not yet updated may still
    report ``DENY`` with its released meaning (the rule blocks, whether or not it is set to answer),
    and writes it as it did. An updated driver reports ``REJECT`` where its family's form is that
    and accepts it on a write; on a family that holds both forms it writes ``DENY`` as the discard,
    the narrowed meaning, never a pick between the two ("Nothing picked"), and on a family with one
    blocking form it writes that form. After the period ``DENY`` has the narrowed meaning only.

    Deprecated: ``DENY`` in its released meaning (the rule blocks, whether or not it is set to
    answer); ``DENY`` for a discard, ``REJECT`` for a rule set to answer. Removal not before the
    first release 6 months after the release that deprecates it.
    """

    ALLOW = "allow"
    DENY = "deny"  # the rule discards the traffic (after the period: and is not set to answer)
    REJECT = "reject"  # the rule discards the traffic and is itself set to answer the sender


class TrafficLogging(StrEnum):
    """How much a rule logs (``L3Rule.traffic_logging``); a request and result enum.

    A family without the security-only setting refuses ``SECURITY_EVENTS`` per value
    (``docs/archetypes/README.md``, "Reads back"). An unrecognised logging word makes the read
    raise, naming the rule ("Unrecognised word": the enum has no ``UNKNOWN`` member).
    """

    OFF = "off"
    SECURITY_EVENTS = "security_events"  # only sessions a security function acted on
    ALL = "all"


class RuleProtocol(StrEnum):
    """Transport a rule matches. ``ANY`` leaves the protocol unconstrained."""

    TCP = "tcp"
    UDP = "udp"
    ICMP = "icmp"
    ICMP6 = "icmp6"
    ANY = "any"


@dataclass
class L3Rule:
    """A single ordered L3 firewall rule — 5-tuple match plus an action.

    A managed appliance evaluates its L3 policy as a flat, ordered list of these (not as netfilter
    INPUT/OUTPUT/FORWARD chains).

    The addresses have two forms each: ``src_cidrs`` and ``dst_cidrs``, tuples of prefixes (the
    empty tuple is any address), and ``src_cidr`` and ``dst_cidr``, the released texts (``"any"``,
    one prefix, or several joined by commas). A driver fills both. ``None`` in a text reads as any
    address, as announced, so a side that holds prefixes never has it. Read the addresses with
    ``testoperations.pairs.l3_rule_src_cidrs`` and ``l3_rule_dst_cidrs``; a rule built for a write
    member fills both forms. The order of the prefixes has no meaning: two sides are equal where
    they hold the same prefixes, compared by value. A family that holds one address per side refuses
    several per value. A side that names something other than an address (a domain name) reads
    ``()``, with that condition in ``unreported_matches``.

    Deprecated: *src_cidr* and *dst_cidr*; use *src_cidrs* and *dst_cidrs*, which default to ``()``
    at removal. Removal not before the first release 6 months after the release that deprecates it.

    The ports have two forms each: ``src_ports`` and ``dst_ports``, tuples of
    :class:`PortRange` (the empty tuple is any port), and ``src_port`` and ``dst_port``, the
    released texts (``"any"``, a port, a range such as ``"8000-8100"``, or a comma list). A
    driver fills either form or both; a text keeps its released default ``"any"``, or is
    ``None`` where only the typed form is filled. Read the ports with
    ``testoperations.pairs.l3_rule_src_ports`` and ``l3_rule_dst_ports``; a rule built for a
    write member (the ``L3Firewall.set_*_rules`` members) fills both forms.

    Deprecated: *src_port* and *dst_port*, the released text forms; use *src_ports* and
    *dst_ports*. Removal not before the first release 6 months after the release that
    deprecates it.

    *traffic_logging* is the rule's logging level, the typed form beside the released
    *syslog_enabled*, by the text/typed pair pattern (widen, then narrow): an updated driver fills
    both on a read (``syslog_enabled`` is ``traffic_logging is not OFF``). On a write it takes
    *traffic_logging* when filled; with it ``None``, ``syslog_enabled=False`` writes ``OFF``, and on
    a family that holds more than one logging level a rule with ``traffic_logging`` ``None`` and
    ``syslog_enabled=True`` is refused per value, naming the rule and asking for
    ``traffic_logging``; on a family with one level, ``True`` writes it ("Nothing picked"). A family
    without the security-only setting refuses ``SECURITY_EVENTS`` per value. Read the level with
    ``testoperations.pairs.l3_rule_traffic_logging``, whose ``None`` means "the record states only
    that the rule logs". An unrecognised logging or action word makes the read raise, naming the
    rule.

    A family whose logging is set per list or per segment, not per rule, writes a request whose
    rules agree on the logging level as that list's setting, and reads each rule with it; a request
    whose rules differ is refused per value, naming the rules (``docs/archetypes/README.md``, "Reads
    back").

    ``enabled`` is the rule's own administrative state. ``False`` means the device holds the rule
    in its list switched off: it keeps its place and matches nothing. ``True`` otherwise, also on
    a family whose rules have no such switch. A read reports every rule in its place with its
    state; a write of a list writes each rule's state as given, and a family whose rules have no
    switch refuses ``False`` per value. The state is not part of the rule's place in the order.
    It is not whether the rule takes effect.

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

    Deprecated: *syslog_enabled*; use *traffic_logging*, read through
    ``testoperations.pairs.l3_rule_traffic_logging``. After the period *syslog_enabled* goes and
    *traffic_logging* defaults to ``TrafficLogging.OFF``, the typed form of the released default
    ``False`` (rule C3 of ``docs/architecture/precise-types-design.md``). Removal not before the
    first release 6 months after the release that deprecates it.

    Deprecated: ``RuleAction.DENY`` in its released meaning in *action* (the rule blocks, whether or
    not it is set to answer); ``DENY`` for a discard, ``REJECT`` for a rule set to answer, as
    ``RuleAction`` states the period. Removal not before the first release 6 months after the
    release that deprecates it.
    """

    action: RuleAction
    protocol: RuleProtocol = RuleProtocol.ANY
    src_cidr: str | None = "any"  # deprecated: use src_cidrs
    src_port: str | None = "any"
    dst_cidr: str | None = "any"  # deprecated: use dst_cidrs
    dst_port: str | None = "any"
    comment: str = ""
    syslog_enabled: bool = False  # deprecated: use traffic_logging
    src_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    dst_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    traffic_logging: TrafficLogging | None = field(default=None, kw_only=True)
    enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
    src_cidrs: tuple[str, ...] | None = field(default=None, kw_only=True)
    dst_cidrs: tuple[str, ...] | None = field(default=None, kw_only=True)
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


class L7MatchType(StrEnum):
    """How an L7 (application-aware) firewall rule selects traffic."""

    APPLICATION = "application"
    APPLICATION_CATEGORY = "application_category"
    HOST = "host"
    PORT = "port"
    IP_RANGE = "ip_range"


@dataclass
class L7Rule:
    """A single application-aware (L7) firewall rule.

    The match has two forms: *match*, a :data:`TrafficMatch`, and *match_type* / *value*,
    the released pair. A driver fills either form or both; the pair stays required, ``None``
    for both where only *match* is filled. Read the match with
    ``testoperations.pairs.l7_rule_match``; a rule built for a write member
    (``L7Firewall.set_rules``) fills both forms.

    In the released pair, ``match_type`` selects the dimension; ``value`` carries the
    matched item. For ``HOST`` / ``PORT`` / ``IP_RANGE`` the value is a free string. For
    ``APPLICATION_CATEGORY`` the value is an ``ApplicationCategory`` member. For
    ``APPLICATION`` (an individual app) the value is a vendor-mapped string — a
    normalized ``Application`` registry is not seeded yet (grow on evidence). The
    driver maps the match to its product's identifier in all cases. A category match
    whose ``ApplicationCategory`` the family has no counterpart for is refused per value
    (``docs/archetypes/README.md``, "Per-value refusal").

    A ``DscpMatch`` has no spelling in the released pair, and every family refuses it per value
    until a page shows an L7 firewall rule on DSCP. A rule with several conditions that a match kind
    could each state has *match* ``None`` and names every one of them there: no driver picks one. On
    a read, *match* and the released pair are all ``None`` where the rule's only conditions are in
    ``unreported_matches``. In a write, a rule with no match and no such word is a caller error
    (``ValueError``).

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

    Deprecated: *match_type* and *value*, the released pair; use *match*. At removal the
    pair goes and *match* becomes required. Removal not before the first release 6 months
    after the release that deprecates it.

    Deprecated: ``RuleAction.DENY`` in its released meaning in *action* (the rule blocks, whether or
    not it is set to answer); ``DENY`` for a discard, ``REJECT`` for a rule set to answer, as
    ``RuleAction`` states the period. Removal not before the first release 6 months after the
    release that deprecates it.
    """

    action: RuleAction
    match_type: L7MatchType | None
    value: str | None
    comment: str = ""
    match: TrafficMatch | None = field(default=None, kw_only=True)
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


class ContentCategory(StrEnum):
    """Normalized URL / content-filtering categories owned by commons.

    A balanced **standard** set drawn from the common-denominator categories
    across managed SD-WAN appliances' URL-filter taxonomies — broad enough to
    cover the likely need without mirroring any one vendor's full list. The
    plugin maps each to its product's category id; add members on evidence.
    A category the family has no counterpart for is refused per value
    (``docs/archetypes/README.md``, "Per-value refusal").
    """

    ADULT = "adult"
    ADVERTISING = "advertising"
    ALCOHOL_AND_TOBACCO = "alcohol_and_tobacco"
    BUSINESS = "business"
    DATING = "dating"
    DRUGS = "drugs"
    EDUCATION = "education"
    FILE_SHARING = "file_sharing"
    FINANCE = "finance"
    GAMBLING = "gambling"
    GAMES = "games"
    GOVERNMENT = "government"
    HACKING = "hacking"
    HEALTH = "health"
    ILLEGAL_CONTENT = "illegal_content"
    JOB_SEARCH = "job_search"
    MALWARE_SITES = "malware_sites"
    NEWS = "news"
    PEER_TO_PEER = "peer_to_peer"
    PHISHING = "phishing"
    RELIGION = "religion"
    SEARCH_ENGINES = "search_engines"
    SHOPPING = "shopping"
    SOCIAL_NETWORKING = "social_networking"
    SPORTS = "sports"
    STREAMING_MEDIA = "streaming_media"
    TRAVEL = "travel"
    VIOLENCE = "violence"
    WEAPONS = "weapons"
    WEB_BASED_EMAIL = "web_based_email"


@dataclass(frozen=True)
class UrlRules:
    """A content filter's explicit URL-pattern lists: *allowed* and *blocked*.

    Patterns are free strings (host or glob patterns), as the appliance holds them.
    """

    allowed: tuple[str, ...] = ()
    blocked: tuple[str, ...] = ()


class WebAction(StrEnum):  # request and result
    """The action of one URL pattern (``UrlPattern``): the URL list's verdict, or none.

    ``ALLOW``, ``BLOCK`` and ``ALERT`` are the URL list's own verdict, which a category action
    does not change: ``ALLOW`` is not blocked by the URL list or by a category, whatever its
    category's action, ``BLOCK`` is denied whatever its category's action, and ``ALERT`` is as
    ``ALLOW``, the visit logged. ``DEFER`` gives no verdict for a matching URL: the filters after
    the list decide (its use is an exception carved out of a broader entry of the same ordered
    list), and ``DEFER_LOGGED`` is as ``DEFER``, the visit logged. ``ALERT`` and
    ``DEFER_LOGGED`` are both logged and are two members because their verdicts differ, not
    their logging: an ``ALERT`` pattern is reachable, a ``DEFER_LOGGED`` one is reachable only if
    the filters after the list allow it. ``ALLOW`` and ``ALERT`` differ by logging only:
    ``ALERT`` is logged as an alert, ``ALLOW`` is not. This is the precedence of each member over
    a category action on the same URL.

    A family reports the members it holds and refuses the others per value
    (``NotSupportedError``; a family with allow and block lists only holds ``ALLOW`` and
    ``BLOCK``). A family whose documentation does not state whether its allow list overrides a
    category block refuses ``ALLOW`` per value, and its read raises on a held allow entry
    (``docs/archetypes/README.md``, "Ambiguous object"), until a device check settles it: the
    meaning is never guessed.

    A pattern held under an action the family has and this enum does not name (a warning page the
    user may pass, and its password-gated variant, are such actions) makes the read raise, naming
    the pattern (``ContentFiltering.get_url_patterns``), as does a pattern under an action word the
    driver does not recognise: the enum is passed and returned, so it has no cannot-tell member, and
    "Ambiguous object" applies. No ``OTHER`` member.
    """

    ALLOW = "allow"  # the list's verdict: not blocked by the URL list or by a category;
    #                  not logged as an alert
    BLOCK = "block"  # the list's verdict: denied whatever its category's action
    ALERT = "alert"  # as ALLOW, and the visit is logged
    DEFER = "defer"  # no verdict: the filters after the list decide
    DEFER_LOGGED = "defer_logged"  # as DEFER, and the visit is logged


class UrlMatch(StrEnum):  # request and result: how one pattern matches
    """How one URL pattern matches (``UrlPattern.match``).

    Where the family holds the match per pattern, it is the caller's choice, asked per pattern;
    where the family fixes one match for every pattern, ``UrlPatternList.match_kind`` names it and
    no pattern carries one. The driver never picks a match (``docs/archetypes/README.md``, "Nothing
    picked"). A pattern the device holds with a match the family has and this enum does not name
    makes the read raise, naming the pattern (``ContentFiltering.get_url_patterns``). A test that
    compares match results across families requires the same match on both. No ``OTHER`` member.
    """

    EXACT_HOST = "exact_host"  # the URL's host equals the pattern's; a path in it is a prefix
    DOMAIN = "domain"  # the host equals the pattern's or is a subdomain of it; a path
    #                    in the pattern is a prefix of the URL's path
    SUBSTRING = "substring"  # the URL contains the pattern
    WILDCARD = "wildcard"  # the URL matches the pattern, "*" standing for any characters


class UrlMatchKind(StrEnum):  # result tag on the list, fixed by the family
    """How the patterns of a URL list match (``UrlPatternList.match_kind``): a result tag the
    family fixes.

    ``PER_PATTERN``: each pattern carries its own ``UrlMatch``, the caller's choice, or the match
    that follows from the pattern's text where the family matches by it. ``EXACT_HOST``,
    ``DOMAIN``, ``SUBSTRING`` and ``WILDCARD``: the family matches every pattern that way, as the
    ``UrlMatch`` member of the same name states. ``UNSTATED``: the family's documentation does
    not say how a pattern matches (a family whose patterns are regular expressions, with what
    they are matched against not stated, reads ``UNSTATED``); the cannot-tell member, never a
    guess at one of the others. ``PER_PATTERN`` and ``UNSTATED`` are values only a device
    reports, so the request side of the match is ``UrlMatch``.
    """

    PER_PATTERN = "per_pattern"  # each pattern carries its own UrlMatch, the caller's choice
    EXACT_HOST = "exact_host"  # the family matches every pattern this way
    DOMAIN = "domain"
    SUBSTRING = "substring"
    WILDCARD = "wildcard"
    UNSTATED = "unstated"  # the family does not state how a pattern matches


@dataclass(frozen=True)
class UrlPattern:
    """One URL pattern of the URL list ``ContentFiltering`` manages, with its action.

    *pattern* is the text as the device holds it; *action* the ``WebAction``; *match* the
    pattern's own ``UrlMatch`` where the family holds the match per pattern, ``None`` where the
    family fixes one match for every pattern (``UrlPatternList.match_kind`` names it).

    A pattern's key is its text where the family fixes the match, its text and match where the
    family holds the match per pattern, and, on a family that can hold one text in several
    action lists, its action besides (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key").
    """

    pattern: str
    action: WebAction
    match: UrlMatch | None = None  # the pattern's own match; None = the family's fixed one


@dataclass(frozen=True)
class UrlPatternList:
    """The URL patterns ``ContentFiltering.get_url_patterns`` reports, with the family's tag.

    *patterns* is in evaluation order: the first reported pattern a URL matches gives its
    verdict. A family that evaluates by action precedence rather than by a held order (an
    allowed pattern winning over a blocked one; or the strictest action of the patterns a URL
    matches applying, ``BLOCK`` before ``ALERT`` before ``ALLOW``) reports the patterns in that
    precedence, so that the order stated here is still the evaluation order. Patterns of one
    action have no order among them there; they are reported sorted by key and compared as a
    set. *match_kind* tags how the patterns match (``UrlMatchKind``).
    """

    patterns: tuple[UrlPattern, ...]  # in evaluation order
    match_kind: UrlMatchKind


class ApplicationCategory(StrEnum):
    """Normalized application categories for L7 (application-aware) policy.

    A balanced **standard** set drawn from the common-denominator app-control
    categories across managed SD-WAN appliances — the dimensions a test is
    likely to steer or block on. The plugin maps each to its product's
    application-category id; add members on evidence. (Individual application
    identifiers — a far larger, more divergent catalog — are deliberately not
    seeded here; add an ``Application`` registry if/when a test needs one.)

    ``AppFlow.category`` is the product's own word as text, so a flow whose
    category this set does not list is still reported.
    """

    ADVERTISING = "advertising"
    BUSINESS_AND_PRODUCTIVITY = "business_and_productivity"
    CLOUD_SERVICES = "cloud_services"
    COLLABORATION = "collaboration"
    DATABASE = "database"
    EMAIL = "email"
    FILE_SHARING = "file_sharing"
    GAMING = "gaming"
    INSTANT_MESSAGING = "instant_messaging"
    MUSIC_STREAMING = "music_streaming"
    NETWORK_SERVICES = "network_services"
    NEWS = "news"
    PEER_TO_PEER = "peer_to_peer"
    REMOTE_ACCESS = "remote_access"
    SOCIAL_NETWORKING = "social_networking"
    SOFTWARE_UPDATES = "software_updates"
    SPORTS = "sports"
    VIDEO_STREAMING = "video_streaming"
    VOIP_AND_VIDEO_CONFERENCING = "voip_and_video_conferencing"
    VPN_AND_PROXY = "vpn_and_proxy"
    WEB_FILE_TRANSFER = "web_file_transfer"


# --- Traffic matches (L7 firewall and traffic shaping) ---


@dataclass(frozen=True)
class ApplicationMatch:
    """Traffic of one application, by its vendor-mapped name (an open name: a
    normalized application registry is not seeded; grow on evidence). The name is not
    empty."""

    name: str


@dataclass(frozen=True)
class CategoryMatch:
    """Traffic of one application category."""

    category: ApplicationCategory


@dataclass(frozen=True)
class HostMatch:
    """Traffic to one host, by name. The name is not empty."""

    host: str


@dataclass(frozen=True)
class PortMatch:
    """Traffic to the given ports. At least one range; the released port text ``"any"``
    is every port, ``PortRange(1, 65535)``."""

    ports: tuple[PortRange, ...]


@dataclass(frozen=True)
class IpRangeMatch:
    """Traffic to or from an address range: an address prefix
    (``198.51.100.0/24``) or a first-last range (``198.51.100.10-198.51.100.20``).
    A product that matches prefixes only refuses a first-last range per value.
    The range is not empty."""

    cidr: str


@dataclass(frozen=True)
class DscpMatch:
    """Traffic that arrives with one of these DSCP values, each 0 to 63; at least one."""

    dscp: frozenset[int]


TrafficMatch = ApplicationMatch | CategoryMatch | HostMatch | PortMatch | IpRangeMatch | DscpMatch
"""What an L7 or shaping rule selects: one of the six match kinds."""


# --- Traffic shaping ---


class ShapingPriority(StrEnum):
    """Relative scheduling priority a shaping rule assigns to matched traffic."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


@dataclass(frozen=True, kw_only=True)
class BurstRate:
    """A higher rate a limit allows for a time.

    *kbps* is that rate. It is allowed while the average rate over the last *window_ms* milliseconds
    is not above *threshold_kbps*. A held rate that is no whole number of kbit/s, or a time that is
    no whole number of milliseconds, is not rounded: it is a burst the record cannot state
    (``ShapingRule.limit_burst``). On a write, a *kbps* or *window_ms* below 1 and a negative
    *threshold_kbps* are caller errors (``ValueError``).
    """

    kbps: int
    threshold_kbps: int
    window_ms: int


@dataclass(frozen=True, kw_only=True)
class LimitBurst:
    """What a rate limit lets through above its rate, as the device's configuration states it.

    The three amounts are in bytes. *committed_bytes* is the size of the first token bucket: so much
    passes at once after a pause. *excess_bytes* is what may pass beyond that, from a second bucket.
    *peak_bytes* is the size of a second bucket that counts all of the burst, the committed part
    included; it is never added to *committed_bytes*. *rate* is another kind of burst: for a time,
    traffic may run at a higher rate (``BurstRate``). A family may hold an amount and a rate at
    once. ``None`` in a field: the configuration states no such value, or one the record cannot
    state (``ShapingRule.limit_burst``). On a write, a negative amount and a record with every field
    ``None`` are caller errors (``ValueError``). A family refuses per value a field it does not
    hold, a value it could only hold rounded, and one amount without another that its form needs
    beside it. A value outside the documented range is sent: the device decides. A device that holds
    an amount in bits or as a share of the rate is read in whole bytes, a part of a byte left out;
    the amount so read, written back with the same limit, is what the device holds. Where the
    hardware uses another size than the one configured, the read gives the configured one, and the
    driver's docstring states what its documentation says (``lossy:``).
    """

    committed_bytes: int | None = None
    excess_bytes: int | None = None
    peak_bytes: int | None = None
    rate: BurstRate | None = None


@dataclass(frozen=True)
class BandwidthLimit:
    """A down/up bandwidth limit in kbps; ``0`` means unlimited in that direction.

    A limit the device enforces, never a declared or measured capacity (a declared capacity is
    an ``UplinkCapacity``). Neither value is negative (a driver refuses a negative one).

    *down_burst* and *up_burst* are what the limit of that direction lets through above its rate,
    with the meaning of ``ShapingRule.limit_burst``, ``None`` included. A direction without a limit
    has none.
    """

    down_kbps: int
    up_kbps: int
    down_burst: LimitBurst | None = field(default=None, kw_only=True)
    up_burst: LimitBurst | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class UplinkCapacity:
    """The capacity the operator declared for an uplink, per direction: the figure the device
    schedules or steers against. Whether it also caps traffic is
    ``DeclaredCapacity.enforcement``. A value given is positive (zero or a negative value is a
    ``ValueError``); None in a direction = the operator declared nothing for it."""

    down_kbps: int | None
    up_kbps: int | None


class CapacityEnforcement(StrEnum):
    """Whether a declared capacity also caps the uplink's traffic: a result tag, fixed by the
    device per uplink (``DeclaredCapacity.enforcement``), never a field of the write.

    The tag is the family's documented behaviour, per uplink where the family sets it per
    uplink; the driver's docstring cites the source. ``INFORMATIONAL`` needs a source that
    states the figure caps nothing; ``ENFORCED`` one that states the device shapes to it;
    anything less reads ``UNSTATED``. ``UNSTATED`` is the cannot-tell member of a result enum,
    read wherever no source states the behaviour, never a guess at ``INFORMATIONAL``.
    """

    INFORMATIONAL = "informational"  # the device schedules or steers against it; it caps no traffic
    ENFORCED = "enforced"  # the device also shapes the uplink's traffic to it
    UNSTATED = "unstated"  # the family does not state whether it caps traffic


@dataclass(frozen=True)
class DeclaredCapacity:
    """One uplink's declared capacity, as ``TrafficShaping.get_uplink_declared_capacities``
    reads it: *capacity*, the figure the operator entered, and *enforcement*, whether the device
    also caps the uplink's traffic to it (``CapacityEnforcement``). A write takes *capacity*
    only (``set_uplink_declared_capacity``); the device fixes *enforcement*."""

    capacity: UplinkCapacity
    enforcement: CapacityEnforcement


class LimitScope(StrEnum):
    """What one ``ShapingRule.bandwidth_limit_kbps`` is shared by."""

    CLASS = "class"  # all traffic the rule matches, together
    CLIENT = "client"  # each client on its own


@dataclass
class ShapingRule:
    """A traffic-shaping rule — match a traffic class, then limit / mark / prioritize.

    The match has two forms: *match*, a :data:`TrafficMatch`, and *match_type* / *value*, the
    released pair. A driver fills either form or both; the pair stays required, ``None`` for both
    where only *match* is filled. Read the match with ``testoperations.pairs.shaping_rule_match``; a
    rule built for a write member (``TrafficShaping.set_shaping_rules``) fills both forms. Both
    forms use the L7 match vocabulary (by application, application category, host, port, or IP
    range), and *match* also takes a ``DscpMatch``, for which the released pair has no spelling:
    both are ``None``.

    ``DscpMatch`` states a rule whose only condition is the DSCP value. A rule that also matches one
    address family only names that condition in ``unreported_matches``. A rule with several
    conditions that a match kind could each state has *match* ``None`` and names every one of them
    there: no driver picks one. On a read, *match* and the released pair are all ``None`` where the
    rule's only conditions are in ``unreported_matches``. In a write, a rule with no match and no
    such word is a caller error (``ValueError``).

    Deprecated: *match_type* and *value*, the released pair; use *match*. At removal the
    pair goes and *match* becomes required. Removal not before the first release 6 months
    after the release that deprecates it.

    ``bandwidth_limit_kbps`` caps the traffic the rule matches (``None`` = uncapped), and
    *limit_scope* says whether all of it shares the limit (``LimitScope.CLASS``) or each client has
    the limit for itself (``LimitScope.CLIENT``). A family refuses per value a limit with a scope it
    does not hold. Without a limit the scope reads ``CLASS``, and ``CLIENT`` in a request is a
    caller error (``ValueError``). A held rule with a limit of each scope makes the read raise.

    *limit_burst* is what the limit lets through above its rate. On a read, ``None`` is "none
    stated", never "no burst": the device then uses a burst of its own, which can be more than a
    second of traffic, and the driver's docstring gives the size its documentation states, or says
    that it documents none. In a request, ``None`` asks for the device's own burst, and one the read
    reported is removed (``docs/archetypes/README.md``, "``None`` in a request"). Some families then
    print a figure for the burst the device chose; there the read gives that figure, and the
    driver's docstring says so. A family whose form requires a burst, and which documents none of
    its own, gets the figure its driver's docstring states: it is written and read back as a stated
    burst, and it is not the device's own. That is so until a device is shown to take the limit
    without a burst. A changed limit does not carry a reported burst along: the request states both.

    A held burst, or a part of one, that the record cannot state does not make the read raise: the
    field gives the part it can state, or ``None``, and the driver's docstring names the setting
    (``lossy:``). A write that keeps the rule keeps that setting, also with another limit, where
    *limit_burst* is as read or ``None``. With ``None`` it goes only where the family's form cannot
    hold it without the part that is removed. Any other *limit_burst* replaces the held burst whole.
    The setting goes with the limit or the rule.

    A burst without a limit is a caller error (``ValueError``). With ``LimitScope.CLIENT`` each
    client has the burst for itself. The burst is not part of the key and no condition of the match.

    *limit_group* names the limit this rule shares with other rules of this list, by the device's
    own name of the object that holds it (a queue, a shaper). The rules of one group have the limit
    together. ``None``: the rule shares its limit with no other rule of this list, or has none. The
    rules of a group state the same *bandwidth_limit_kbps*, *limit_burst* and *limit_scope*. A
    request in which they differ, in which one rule alone names a group, or in which a rule names a
    group and no limit is a caller error (``ValueError``). Where the object that holds the limit
    also holds the priority, rules of one group with different priorities are refused per value. It
    is not part of the key. Each driver makes these checks, not the record. A family whose rules
    cannot share a limit refuses a group per value.

    ``dscp_tag`` applies a DSCP marking (``None`` = leave unmarked); ``priority`` and
    ``priority_level`` set relative scheduling. A ``bandwidth_limit_kbps`` the family cannot express
    is refused per value (``docs/archetypes/README.md``, "Per-value refusal"; "Reads back").

    *priority* is the neutral level and *priority_level* the device's own priority value on the
    family's documented scale, which the driver's docstring states. A rule states at least one of
    them: both ``None`` is malformed (``ValueError``) in every family. Both default to ``None``, so
    a caller states the one it means.

    On a read, a family whose levels are the three neutral ones reports *priority*, with
    *priority_level* ``None``. A family with more levels reports *priority_level*, and *priority*
    is the neutral level the family documents for that value, or ``None`` where it documents none:
    a driver never reports a picked neutral level for a device value ("Nothing derived").

    On a family where "no priority" is the device's default scheduling, a write of ``NORMAL``
    (with *priority_level* ``None``) to a rule that holds a priority removes it, so the rule reads
    back ``NORMAL``: the two are one device state there. On a family whose rule with a limit holds
    ``NORMAL`` as a level of its own on its scale, ``NORMAL`` is written as that level, which the
    driver's docstring states with its source; a family that documents no value for ``NORMAL``
    where the rule has a limit refuses it per value ("Nothing picked").

    A rule the device holds with no priority reads ``ShapingPriority.NORMAL`` with
    *priority_level* ``None``: the device's default scheduling is ``NORMAL`` by definition, not a
    derived value. A write of ``NORMAL`` to such a family or rule sends no priority command. A
    family whose rules hold no priority reads ``NORMAL`` and refuses every other level, and any
    *priority_level*, per value.

    On a write, a given *priority_level* is written as given, with *priority* ``None`` or the
    neutral level the family documents for that value. It is refused per value
    (``NotSupportedError``, another family accepting the combination) where *priority* is any
    other level, where the value is outside the family's scale, or where the family has no
    numbered scale. With *priority_level* ``None``, *priority* is written (``NORMAL`` to a rule
    or family that holds no priority sends nothing, above), and refused per value where the
    family documents no single value for that neutral level ("Nothing picked"). ``set(get())``
    is then exact. *priority_level* is an ``int``, the device's own number; a family whose
    levels are words, not numbers, refuses a given *priority_level* per value and raises on a
    read of a rule whose level it cannot state, until a proposal retypes the field to the
    device's word.

    Its key is its match and *unreported_matches*: the match as
    ``testoperations.pairs.shaping_rule_match`` reads it, the words compared as a set. Where a field
    has a text and a typed form, the key compares the value the ``testoperations.pairs`` reader
    gives, never the raw fields (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key"). Its position is its place in the evaluation
    order and not part of its key, so a write pairs requested entries with held ones by the key
    ("Matched by key"). *name* is a label: no member addresses a rule by it, and two rules may share
    it.

    ``enabled`` is the rule's own administrative state. ``False`` means the device holds the
    rule in its list switched off: it keeps its place and matches nothing. ``True`` otherwise,
    also on a family whose rules have no such switch. A read reports every rule in its place with
    its state; a write writes each rule's state as given, and a family whose rules have no switch
    refuses ``False`` per value. The state is not part of the key, nor of the position. It is not
    whether the rule shapes traffic on an uplink.

    Where the plane stores no rule name, the read reports *name* ``""``, and a write refuses a
    non-empty *name* per value.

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

    One exception to the empty tuple: a family that holds every ``PortMatch`` for IPv4 packets only
    accepts one and reads it without a word for the address family. Such a rule takes no IPv6
    packet, and its empty tuple does not say so; the driver's docstring does (``lossy:``). The limit
    holds for every rule on a port there, so it is a fact of the family and not of one rule, and a
    word would make a released request read back differently (``docs/archetypes/README.md``, "Read
    and write reach"; ``GAPS.md``, 2026-12-27).
    """

    name: str
    match_type: L7MatchType | None
    value: str | None
    bandwidth_limit_kbps: int | None = None
    dscp_tag: int | None = None
    priority: ShapingPriority | None = None
    match: TrafficMatch | None = field(default=None, kw_only=True)
    priority_level: int | None = field(default=None, kw_only=True)  # the device's own value
    enabled: bool = field(default=True, kw_only=True)  # the rule's own administrative state
    limit_scope: LimitScope = field(default=LimitScope.CLASS, kw_only=True)
    limit_group: str | None = field(default=None, kw_only=True)  # the limit shared with other rules
    limit_burst: LimitBurst | None = field(default=None, kw_only=True)  # None = none stated
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


# --- NAT (1:1 / 1:Many / port-forwarding) ---


@dataclass
class NatInboundAllow:
    """An inbound allowance attached to a 1:1 NAT mapping.

    It has no *unreported_matches*: a held allowance of a protocol that ``RuleProtocol`` has no
    member for makes the read raise, naming the rule (``GAPS.md``, 2026-12-26).

    Deprecated: ``["any"]`` as "any remote address" in *allowed_remote_cidrs*; the
    field's default narrows to an empty list, meaning any remote address, and ``["any"]``
    means any remote address until then. Removal not before the first release 6 months
    after the release that deprecates it.
    """

    protocol: RuleProtocol = RuleProtocol.ANY
    ports: str = "any"
    allowed_remote_cidrs: list[str] = field(default_factory=lambda: ["any"])


@dataclass
class PortForwardRule:
    """A port-forwarding (DNAT) rule — public port → internal host:port.

    The ports have two forms each: *public_ports* and *local_ports*, tuples of
    :class:`PortRange`, and *public_port* and *local_port*, the released texts (a port, a
    range such as ``"8000-8100"``, or a comma list). A driver fills either form or both; the
    texts stay required, ``None`` where only the typed form is filled. Read the ports with
    ``testoperations.pairs.port_forward_rule_public_ports`` and
    ``port_forward_rule_local_ports``; a rule built for a write member
    (``NatRules.set_port_forwarding_rules``, and ``NatRules.set_one_to_many_rules`` through
    ``OneToManyNatRule.port_forwards``) fills both forms. ``""`` and ``()`` mean no port
    given; a family that forwards one port or one range refuses other values per value.

    *lan_ip* is the inside host the traffic is sent to. ``None`` means the device itself, on the
    port *local_ports* states, or the port the traffic came for where none is stated. It never means
    that the device gave no address. With ``None`` the rule takes the matching traffic whatever
    address it was sent to; a held rule that takes only traffic for the device's own addresses names
    that in *unreported_matches*. *uplink* is then the interface the traffic arrives on, a LAN
    interface too, by the device's own interface name, which can differ from the uplink name a
    forward has there (``testprotocols.wan_uplinks``); ``"any"``, ``None`` after the narrowing, is
    every interface. *lan_ip* is not part of the key: a held rule and a requested one that differ
    only in it are one rule, changed in place (``docs/archetypes/README.md``, "Matched by key"). A
    family that holds no such rule refuses ``None`` per value.

    ``"any"`` in *uplink* is every uplink. A read reports ``"any"`` only where the device's own
    entry names no uplink and so applies to every one. It is never derived from the uplinks an entry
    happens to cover. An entry that names several uplinks reads as one rule for each of them; a
    request that holds all of these keeps the entry, and one that holds some of them narrows it to
    those. A named *uplink* is the uplink name (``testprotocols.wan_uplinks``). A family that binds
    this kind of rule to no uplink refuses a named *uplink* per value, and a family that binds it to
    exactly one uplink refuses ``"any"`` per value (``docs/archetypes/README.md``, "Per-value
    refusal").

    A rule is identified by ``(protocol, public ports, uplink, unreported_matches)``, the public
    ports as ``testoperations.pairs.port_forward_rule_public_ports`` reads them and the words
    compared as a set; *name* is a label (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key").

    Each forward of ``OneToManyNatRule.port_forwards`` is identified by the parent's key and its own
    ``(protocol, public ports, unreported_matches)``: a nested forward takes the parent's uplink,
    and its own *uplink* field takes no part in it. The read fills a nested forward's *uplink* with
    the parent's; on a request the field is the parent's value or left at its default ``"any"``,
    which reads "the parent's uplink" there, and any other value is a caller error (``ValueError``,
    before any read): no family holds a forward on another uplink than its parent's.

    ``enabled`` is the entry's own administrative state. ``False`` means the device holds the
    entry switched off by the entry's own setting. ``True`` otherwise,
    also on a family whose entries have no such switch. It is not part of the key: an entry held
    off occupies its key, and a request of that key writes the state the request gives. A family
    whose entries have no switch refuses ``False`` per value. A forward of
    ``OneToManyNatRule.port_forwards`` states its own. It is not whether the device translates by
    the entry (``NatRules.get_translations``).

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

    Deprecated: *public_port* and *local_port*, the released text forms; use
    *public_ports* and *local_ports*. At removal, the text fields go and the typed fields
    become required. Removal not before the first release 6 months after the release that
    deprecates it.

    Deprecated: ``"any"`` as "any uplink" in *uplink*, and ``["any"]`` as "any remote
    address" in *allowed_remote_cidrs*; *uplink* narrows to ``str | None``, with ``None``
    meaning any uplink, and the default of *allowed_remote_cidrs* narrows to an empty
    list, meaning any remote address. Until then ``"any"`` and ``["any"]`` keep those
    meanings. Removal not before the first release 6 months after the release that
    deprecates it.
    """

    name: str
    protocol: RuleProtocol
    public_port: str | None
    lan_ip: str | None  # the inside host; None = the device itself
    local_port: str | None
    uplink: str = "any"
    allowed_remote_cidrs: list[str] = field(default_factory=lambda: ["any"])
    public_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    local_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    enabled: bool = field(default=True, kw_only=True)  # the entry's own administrative state
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass
class OneToOneNatRule:
    """A 1:1 NAT mapping between a public IP and an internal IP.

    An empty *allowed_inbound* states no inbound allowance of the rule's own: whether inbound
    traffic passes is then the device's own firewall policy, and a test that needs inbound
    traffic admitted states an allowance. A family that cannot hold an allowance refuses a
    non-empty list per value (``docs/archetypes/README.md``, "Per-value refusal"); it is
    never dropped. A family whose plane requires an allowance on every rule refuses an empty list
    per value.

    ``"any"`` in *uplink* is every uplink. A read reports ``"any"`` only where the device's own
    entry names no uplink and so applies to every one. It is never derived from the uplinks an entry
    happens to cover. An entry that names several uplinks reads as one rule for each of them; a
    request that holds all of these keeps the entry, and one that holds some of them narrows it to
    those. A named *uplink* is the uplink name (``testprotocols.wan_uplinks``). A family that binds
    this kind of rule to no uplink refuses a named *uplink* per value, and a family that binds it to
    exactly one uplink refuses ``"any"`` per value (``docs/archetypes/README.md``, "Per-value
    refusal").

    A rule is identified by ``(public_ip, uplink, unreported_matches)``, the words compared as a
    set; *name* is a label (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key").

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

    Deprecated: ``"any"`` as "any uplink" in *uplink*; the field narrows to
    ``str | None``, with ``None`` meaning any uplink, and ``"any"`` means any uplink until
    then. Removal not before the first release 6 months after the release that deprecates
    it.
    """

    name: str
    public_ip: str
    lan_ip: str
    uplink: str = "any"
    allowed_inbound: list[NatInboundAllow] = field(default_factory=list[NatInboundAllow])
    enabled: bool = field(default=True, kw_only=True)
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


@dataclass
class OneToManyNatRule:
    """A 1:many (PAT) mapping — one public IP, many port-based forwards.

    ``"any"`` in *uplink* is every uplink. A read reports ``"any"`` only where the device's own
    entry names no uplink and so applies to every one. It is never derived from the uplinks an entry
    happens to cover. An entry that names several uplinks reads as one rule for each of them; a
    request that holds all of these keeps the entry, and one that holds some of them narrows it to
    those. A named *uplink* is the uplink name (``testprotocols.wan_uplinks``). A family that binds
    this kind of rule to no uplink refuses a named *uplink* per value, and a family that binds it to
    exactly one uplink refuses ``"any"`` per value (``docs/archetypes/README.md``, "Per-value
    refusal").

    It carries no name: it is identified by ``(public_ip, uplink, unreported_matches)``, the words
    compared as a set (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key"). Each of its forwards is identified by the
    parent's key and its own ``(protocol, public ports, unreported_matches)``; the nested forward's
    own *uplink* takes no part in it (``PortForwardRule``). A forward with *lan_ip* ``None`` is a
    caller error (``ValueError``) here: these forwards lead to inside hosts.

    The mapping has no state of its own in this record: each forward states its own
    (``PortForwardRule.enabled``).

    A rule with no forwards is written where the family holds the rule as an object of its
    own. Where the rule exists on the device only through its forwards, a rule with none
    cannot read back and is refused per value (``docs/archetypes/README.md``, "Reads back").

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

    Deprecated: ``"any"`` as "any uplink" in *uplink*; the field narrows to
    ``str | None``, with ``None`` meaning any uplink, and ``"any"`` means any uplink until
    then. Removal not before the first release 6 months after the release that deprecates
    it.
    """

    public_ip: str
    uplink: str = "any"
    port_forwards: list[PortForwardRule] = field(default_factory=list[PortForwardRule])
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


# --- WAN uplinks ---


class UplinkState(StrEnum):
    """Whether a WAN uplink is usable; its role is ``UplinkStatus.carrying_traffic``.

    The state says only whether the uplink is usable. ``UP``: it can forward, whether or not it
    carries traffic now. ``DEGRADED``: it forwards but is impaired, and nothing else.
    ``CONNECTING``: it is coming up and does not forward yet. ``DOWN`` and ``NOT_CONNECTED``
    keep their meanings. No member names an uplink's own setting; it is
    ``UplinkStatus.admin_enabled``. ``UNKNOWN``: the driver cannot say whether the uplink is usable,
    because the product says it cannot determine it, because it printed a word the driver
    does not map, or because the product's own indicators for this uplink disagree (two
    health checks that measure it report different states). A driver never picks one
    indicator ("Nothing picked"); the record's ``state_basis`` names the basis the
    indicators share. ``UNKNOWN`` keeps one meaning: the driver cannot say. An unrecognised
    word reads ``UNKNOWN`` and never fails the list (``docs/archetypes/README.md``,
    "Unrecognised word"; ``UNKNOWN`` is a cannot-tell member, never an ``OTHER``). What the
    state reflects is ``UplinkStatus.state_basis``.

    Deprecated: ``STANDBY`` (usable, held in reserve); an updated driver reports ``UP`` with
    ``UplinkStatus.carrying_traffic`` ``False``. Removal not before the first release 6 months
    after the release that deprecates it.
    """

    UP = "up"  # usable: the uplink can forward, whatever its role
    DEGRADED = "degraded"  # forwarding, but impaired; nothing else
    CONNECTING = "connecting"  # coming up, not yet forwarding
    DOWN = "down"
    STANDBY = "standby"  # deprecated: UP with carrying_traffic=False
    NOT_CONNECTED = "not_connected"
    UNKNOWN = "unknown"  # the driver cannot say: undetermined, unmapped word, indicators disagree


class UplinkStateBasis(StrEnum):
    """What ``UplinkStatus.state`` reflects, as ``UplinkStatus.state_basis`` reports it.

    ``HEALTH_CHECK``: an active probe of the path (a health or SLA check). ``INTERFACE``: the
    WAN interface's operational flag. ``CONTROL_CONNECTION``: the state of the uplink's control
    session to its controller, not a check of the data path. ``COMPOSITE``: strictly a status
    the family mixes from inputs it does not separate. ``UNSTATED``: the family does not state
    what its status reflects.
    """

    HEALTH_CHECK = "health_check"  # an active probe of the path (a health or SLA check)
    INTERFACE = "interface"  # the WAN interface's operational flag
    CONTROL_CONNECTION = "control_connection"  # the uplink's control session to its controller
    COMPOSITE = "composite"  # mixed from inputs the family does not separate
    UNSTATED = "unstated"  # the family does not state what its status reflects


@dataclass
class UplinkStatus:
    """Current status of a single WAN uplink (read-only observation).

    *state* says only whether the uplink is usable (``UplinkState``). An unrecognised word
    reads ``UplinkState.UNKNOWN`` and never fails the list.

    *carrying_traffic* is the role: ``True`` where the family reports the uplink as carrying
    traffic; ``False`` where the family reports it as not carrying traffic, with no reason
    implied (held in reserve, failed, disconnected or still coming up alike; *state* says
    which); ``None`` where no role is known: the family publishes none, or the driver does not
    recognise the uplink's status word (the *state* beside it reads ``UNKNOWN``). ``None``
    never counts as either role, carrying traffic or not. On a role-publishing family every
    uplink therefore has a value, save one whose word the driver does not recognise. A failed,
    disconnected or coming-up uplink reads ``False`` beside its *state*. An ``UNKNOWN`` state
    leaves the role as it is: a family that publishes a role
    reports the role it publishes beside an ``UNKNOWN`` state, and a family that publishes none
    reads ``None``.

    *Ambiguous object* (``docs/archetypes/README.md``, "Ambiguous object"): of the record's
    fields only *state* has a cannot-tell value, ``UNKNOWN``, so an uplink whose state is
    ambiguous is reported with *state* ``UNKNOWN``, and *carrying_traffic* as the family
    publishes it. *transport* ``None`` means "it has none" and the address fields' empty values
    mean "not reported", so neither says "not known": where the ambiguous part is *transport*,
    an address field or the uplink's name, the read fails with the no-acknowledgement error,
    naming the uplink by the device's own identifier. The uplink reads name no uplink they leave
    out, so an ambiguous uplink is reported or named in a raise, never left out.

    *name* is the uplink name (``testprotocols.wan_uplinks``). *transport* is the family's
    transport label or colour, ``None`` where it has none; it is readable, never a key: two
    uplinks may share it.

    *state_basis* is set with *state* and says what the state reflects (``UplinkStateBasis``);
    a driver never derives the state from another basis. The basis is per record: where the
    family's usual basis has no value for an uplink (no health check measures it), the driver
    reports the basis it does read for that uplink (the interface flag, ``INTERFACE``), or
    ``UNKNOWN`` with the usual basis where it reads none. The field defaults to ``UNSTATED``:
    a driver not yet updated leaves it, which is true of it.

    *admin_enabled* is the uplink's administrative state: ``False`` when the uplink is
    switched off by its own setting (``WanLinkAdmin.bring_wan_down``); ``True`` otherwise,
    also on a family whose uplink has no such setting; ``None`` where the driver cannot tell.
    *state* stays the uplink's usability: an uplink switched off reads the state the family
    prints for it.

    ``ip``, ``gateway``, ``public_ip`` and ``primary_dns`` are ``""`` when the
    product does not report them.

    Deprecated: ``""`` as "not reported" in those fields; they become ``str | None``, with
    ``None`` meaning not reported, and ``""`` means not reported until then. Removal not
    before the first release 6 months after the release that deprecates it.

    Deprecated: ``UplinkState.STANDBY`` in *state*. During the period a driver may still report
    it, with its released meaning (usable, held in reserve) and ``carrying_traffic=False``
    beside it; an updated driver reports ``UP`` with ``carrying_traffic=False``. A reader that
    tested ``STANDBY`` tests ``state is UplinkState.UP and carrying_traffic is False``
    (``carrying_traffic is False`` alone also matches an uplink that is down). Removal not
    before the first release 6 months after the release that deprecates it.
    """

    name: str
    state: UplinkState
    ip: str = ""
    gateway: str = ""
    public_ip: str = ""
    primary_dns: str = ""
    carrying_traffic: bool | None = None  # None = no role known
    state_basis: UplinkStateBasis = UplinkStateBasis.UNSTATED  # what state reflects
    transport: str | None = None  # the family's transport label or colour; None = it has none
    admin_enabled: bool | None = field(default=None, kw_only=True)  # the uplink's own setting


# --- Threat prevention (IDS / IPS + malware) ---


class IntrusionMode(StrEnum):
    """IDS/IPS operating mode.

    A mode the family cannot set is refused per value (``docs/archetypes/README.md``,
    "Per-value refusal").
    """

    DISABLED = "disabled"
    DETECTION = "detection"
    PREVENTION = "prevention"


class IntrusionSensitivity(StrEnum):
    """Normalized IPS ruleset sensitivity (vendor ruleset names map onto this)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MalwareMode(StrEnum):
    """Anti-malware operating mode.

    ``DISABLED``: off. ``ENABLED``: detects and blocks (the narrowed meaning, after the period).
    ``DETECTION``: detects and logs, does not block. After the period a family with an on/off switch
    only holds ``ENABLED`` and refuses ``DETECTION`` per value; a family whose only "on" monitors
    reads ``DETECTION`` and refuses ``ENABLED``. A family that sets the mode per protocol reads the
    mode its protocols share; where they differ, the configuration has no one mode, and under
    "Ambiguous object" the read raises, naming the protocols (``MalwareMode`` has no cannot-tell
    member); a write sets every protocol the family scans to the requested mode.

    *The period* (as ``RuleAction``'s). The narrowed meaning of ``ENABLED`` takes effect at the end
    of the deprecation period of its released meaning, not at once. During the period a driver not
    yet updated may still report ``ENABLED`` with its released meaning (anti-malware is on, whether
    it blocks or only detects), and writes it as it did. An updated driver reports ``DETECTION``
    where its family's form is that and accepts it on a write; on a family that holds both forms it
    writes ``ENABLED`` as blocking, never a pick between the two ("Nothing picked"), and on a family
    with one "on" it writes that form. After the period ``ENABLED`` has the narrowed meaning only.

    Deprecated: ``ENABLED`` in its released meaning (anti-malware is on, whether it blocks or only
    detects); ``ENABLED`` for blocking, ``DETECTION`` for detect-only. Removal not before the first
    release 6 months after the release that deprecates it.
    """

    DISABLED = "disabled"
    ENABLED = "enabled"  # narrowed after the period: detects and blocks
    DETECTION = "detection"  # detects and logs, does not block


class SecurityAction(StrEnum):
    """What the appliance did about a security event."""

    ALLOWED = "allowed"
    BLOCKED = "blocked"
    DETECTED = "detected"


class ThreatCategory(StrEnum):
    """Normalized class of a security event."""

    MALWARE = "malware"
    INTRUSION = "intrusion"
    EXPLOIT = "exploit"
    SCAN = "scan"
    BOTNET = "botnet"
    PHISHING = "phishing"
    POLICY_VIOLATION = "policy_violation"


@dataclass
class IntrusionConfig:
    """IDS/IPS configuration state."""

    mode: IntrusionMode
    sensitivity: IntrusionSensitivity | None = None


@dataclass
class MalwareConfig:
    """Anti-malware configuration state.

    Deprecated: ``MalwareMode.ENABLED`` in its released meaning in *mode* (anti-malware is on,
    whether it blocks or only detects); ``ENABLED`` for blocking, ``DETECTION`` for detect-only, as
    ``MalwareMode`` states the period. Removal not before the first release 6 months after the
    release that deprecates it.
    """

    mode: MalwareMode


@dataclass
class SecurityEvent:
    """A normalized security event (the deferred-API-augmentation surface).

    Carries only normalized fields for portable assertions — vendor signature
    ids and raw payloads are deliberately not modelled.

    The time of the event has two forms: ``timestamp``, a :class:`~datetime.datetime`
    (``None`` when the product reports no time; a timezone-naive value stays naive), and
    ``ts``, the released text, an ISO-8601 string (``""`` for none). A driver fills either
    form or both; ``ts`` stays required, ``None`` where only ``timestamp`` is filled. Read
    the time with ``testoperations.pairs.security_event_timestamp``.

    Deprecated: *ts*, the released text form; use *timestamp*. Removal not before the first
    release 6 months after the release that deprecates it.
    """

    ts: str | None
    src_ip: str
    dst_ip: str
    protocol: RuleProtocol
    action: SecurityAction
    category: ThreatCategory
    description: str = ""
    timestamp: datetime | None = field(default=None, kw_only=True)


# --- LAN VLANs + DHCP ---


class DhcpMode(StrEnum):
    """How a VLAN or an interface handles DHCP: the kind of DHCP object it holds.

    ``SERVER`` and ``RELAY`` name a held server or relay, switched on or off
    (``InterfaceDhcpConfig.enabled``, ``VlanConfig.dhcp_enabled``). ``DISABLED``: it holds
    neither; on a write, the held server and relay are removed.
    """

    SERVER = "server"
    RELAY = "relay"
    DISABLED = "disabled"


class DhcpOptionType(StrEnum):
    """Value type of a DHCP option."""

    TEXT = "text"
    IP = "ip"
    INTEGER = "integer"
    HEX = "hex"


@dataclass
class DhcpOption:
    """A custom DHCP option served on a VLAN.

    An ``INTEGER`` value's width is fixed by its option code (RFC 2132 and the code's own
    definition); a driver refuses a value its device cannot carry.

    *code* is 1 to 254 (a DHCPv4 option code is one byte; 0 is padding and 255 ends the
    options): any other code is a caller error in every family (``ValueError`` before any
    device I/O). A code in that range that the family's server sets itself or cannot serve
    is refused per value.

    An option is identified by *code* within its list. The same code twice in one request is a
    caller error (``ValueError``), naming the code, and nothing is sent. A code that a field of the
    carrying record states is not an option of this list: where the record has the field, the subnet
    mask (1), the default gateway (3), the DNS servers (6) and the lease time (51) are written
    through it, and such a code in the list is a caller error in every family (``ValueError`` before
    any device I/O). A read reports what the device holds under such a code through the field and
    never in the list as well; where the device holds both and they differ, the read fails
    (``docs/archetypes/README.md``, "Ambiguous object"). A code the record has no field for is an
    option of the list like any other.

    ``enabled`` is the option's own switch as configured: ``False`` means the device holds the
    option switched off by its own setting; ``True`` otherwise, also on a family whose options have
    no such setting. A family without the switch refuses ``False`` per value. It is not part of the
    key.
    """

    code: int
    type: DhcpOptionType
    value: str
    enabled: bool = field(default=True, kw_only=True)  # own switch; False = held switched off


@dataclass
class DhcpReservation:
    """A fixed IP assignment for a known MAC.

    A reservation is identified by *mac* within its VLAN (within its interface's DHCP scope on
    ``InterfaceDhcpConfig``); *name* is a label. The key: ``docs/proposals/README.md``, question
    12, *Identity*; ``docs/archetypes/README.md``, "Matched by key".

    *name*: a family that requires a name refuses an empty one per value; a family that holds
    none refuses a non-empty one per value (``docs/archetypes/README.md``, "Reads back").

    ``enabled`` is the reservation's own switch as configured: ``False`` means the device holds the
    reservation switched off by its own setting; ``True`` otherwise, also on a family whose
    reservations have no such setting. A family without the switch refuses ``False`` per value. It
    is not part of the key.
    """

    mac: str
    ip: str
    name: str = ""
    enabled: bool = field(default=True, kw_only=True)  # own switch; False = held switched off


@dataclass
class ReservedRange:
    """An address range excluded from a DHCP pool.

    ``comment`` is the free-text label some platforms keep with the range: a family that holds
    no label refuses a non-empty comment per value; a family whose plane requires a label
    refuses an empty one per value (``docs/archetypes/README.md``, "Reads back").
    """

    start: str
    end: str
    comment: str = ""


@dataclass
class VlanConfig:
    """A LAN VLAN and its DHCP configuration.

    *vrf* is the routing instance the VLAN is in, ``None`` the default one
    (``docs/archetypes/README.md``, "One meaning of ``vrf``"). It is part of the key.

    *vlan_id* ``None`` is a LAN network the device holds without a VLAN id: untagged, or not
    attached to a port. It is identified by ``(vrf, name)``; with an id, *name* is a label. ``None``
    never means that the id was not read.

    ``dhcp_lease_seconds`` normalizes lease time to seconds (vendors express it
    variously). ``dns_servers`` empty means "use the appliance / upstream
    default". ``reserved_ranges`` are :class:`ReservedRange` records excluded
    from the dynamic pool, each carrying its optional label.

    ``relay_targets`` are the relay server addresses, as in
    ``InterfaceDhcpConfig.relay_targets``. ``DhcpMode.RELAY`` with an empty list is a
    caller error, ``ValueError`` before any write (``docs/archetypes/README.md``, "Caller
    error").

    *dns_servers* is ordered, the first preferred. *relay_targets* and *reserved_ranges* are sets:
    their order has no meaning.

    ``interface`` is the parent interface the VLAN is bound to, where the plane binds one.
    On a write, ``None`` is the driver's default LAN interface, which the driver states; an
    interface the family cannot bind is refused per value (``docs/archetypes/README.md``,
    "Per-value refusal"). On a read, it is the name of the interface the plane binds, the
    default one included, and ``None`` only where the plane binds none: a VLAN written with
    ``interface=None`` reads back with the default interface's name.

    ``enabled`` is the VLAN's own administrative state. ``False`` means the device holds the
    VLAN in its configuration switched off by a setting of the VLAN itself; ``True`` otherwise,
    also on a family with no such setting. It is not whether the segment is up. A family
    without the setting refuses ``False`` per value.

    ``dhcp_enabled`` is the administrative state of the DHCP server or relay *dhcp_mode*
    names, as ``InterfaceDhcpConfig.enabled`` states it for an interface; it is not the VLAN's
    own state.
    """

    vlan_id: int | None  # None = a LAN network the device holds without a VLAN id
    name: str
    subnet: str
    appliance_ip: str
    dhcp_mode: DhcpMode = DhcpMode.SERVER
    dhcp_lease_seconds: int = 86400
    dns_servers: list[str] = field(default_factory=list[str])
    dhcp_options: list[DhcpOption] = field(default_factory=list[DhcpOption])
    reservations: list[DhcpReservation] = field(default_factory=list[DhcpReservation])
    reserved_ranges: list[ReservedRange] = field(default_factory=list[ReservedRange])
    relay_targets: list[str] = field(default_factory=list[str])
    interface: str | None = None
    enabled: bool = field(default=True, kw_only=True)  # the VLAN's own state; False = held off
    dhcp_enabled: bool = field(default=True, kw_only=True)  # the DHCP server's or relay's own state
    vrf: str | None = field(default=None, kw_only=True)  # the routing instance; None = the default


class LeaseVrf(Enum):
    """What ``DhcpLease.vrf`` says where the device does not tell the instance of a lease.

    A plain ``Enum``, not a ``StrEnum``: it never compares equal to the name of an instance.
    """

    NOT_REPORTED = "not_reported"  # the device does not say which instance the lease is in


@dataclass
class DhcpLease:
    """An observed DHCP lease (read-only).

    *vrf* is the routing instance of the lease's network, ``None`` the default one. A driver takes
    it from the lease, or from the network the lease names. Where neither tells, it is
    ``LeaseVrf.NOT_REPORTED``, which never means the default instance. *network_name* is
    ``VlanConfig.name`` of a network without a VLAN id, and ``None`` where the lease names no such
    network. *vlan_id* keeps its meaning: "not reported" says that the lease shows no VLAN id.

    Deprecated: ``""`` as "not reported" in *hostname*, and ``0`` as "not reported" in
    *vlan_id*; the fields narrow to ``str | None`` and ``int | None``, with ``None``
    meaning not reported. Until then ``""`` and ``0`` mean not reported. Removal not before
    the first release 6 months after the release that deprecates it.
    """

    mac: str
    ip: str
    hostname: str = ""
    vlan_id: int = 0
    vrf: str | LeaseVrf | None = field(default=LeaseVrf.NOT_REPORTED, kw_only=True)
    network_name: str | None = field(default=None, kw_only=True)  # a network without a VLAN id


# --- Site-to-site VPN overlay ---


class VpnRole(StrEnum):
    """Role a device plays in the site-to-site VPN overlay.

    Deprecated: ``DISABLED``. A device with no overlay participation is read as ``None`` by
    ``SiteToSiteVpn.get_vpn_config(form="current")``; a participation switched off is
    ``SiteToSiteVpnConfig.enabled`` ``False`` with its role. Removal not before the first
    release 6 months after the release that deprecates it.
    """

    DISABLED = "disabled"  # deprecated: no participation is None; switched off is enabled=False
    HUB = "hub"
    SPOKE = "spoke"


class VpnPeerState(StrEnum):
    """Reachability of a site-to-site VPN peer.

    ``UNKNOWN``: the driver cannot tell whether the peer is reachable: the device says it
    cannot tell, or printed a word the driver's mapping does not hold
    (``docs/archetypes/README.md``, "Unrecognised word").
    """

    REACHABLE = "reachable"
    UNREACHABLE = "unreachable"
    UNKNOWN = "unknown"


@dataclass
class VpnHub:
    """A hub a spoke connects to.

    ``name`` is the testbed-level hub identifier; the plugin maps it to the vendor's id, except as
    stated for *tunnel_address*. ``name`` is the name ``VpnPeerStatus.name`` reports for the same
    site, on a record of kind ``VpnPeerKind.SITE``: one namespace per family. ``use_default_route``
    is ``True`` where the device holds the entry that points the spoke's default route into the
    overlay via this hub, whatever that entry's own state, which is ``default_route_enabled``.

    ``default_route_enabled`` is that entry's own administrative state: ``False`` where the
    device holds it switched off by its own setting, ``True`` otherwise, also on a family
    whose entry has no such setting and whenever ``use_default_route`` is ``False``. A request
    with ``use_default_route=False`` and ``default_route_enabled=False`` is malformed
    (``ValueError``) on every family. A family whose entry cannot be switched off refuses
    ``False`` per value. With ``use_default_route`` ``False``, ``default_route_enabled`` is
    ``True``: no entry is held, so none is held switched off ("Own state").

    *tunnel_address* is the hub's own address inside the overlay, where the hub's entry on this
    device holds one beside the address it is reached at. ``None`` on a read: the entry holds none.
    It is an address; anything else is a ``ValueError``.

    On a family whose entry holds a tunnel address, *name* is always the address or host name the
    hub is reached at, as the entry holds it, never a name of the test bed: the two fields are the
    whole entry, and a hub needs no other source. On every other family *name* is as before. The
    driver's docstring says which.

    ``None`` in a request asks for an entry that holds none, as on a read. A family that requires
    one refuses it per value, naming this field; a family whose entry has no such address refuses a
    value per value.

    *name* and *tunnel_address* together identify a hub, ``None`` included: one hub address reached
    at two outer addresses is two entries, and so is one outer address with two tunnel addresses.
    The same two twice in a request is a ``ValueError``. A request that gives a held hub another
    tunnel address, or ``None``, takes the held entry away and makes the one it names.
    """

    name: str
    use_default_route: bool = False
    default_route_enabled: bool = field(default=True, kw_only=True)  # the entry's own state
    # the hub's address inside the overlay; None = the entry holds none
    tunnel_address: str | None = field(default=None, kw_only=True)


@dataclass
class VpnSubnet:
    """A local subnet and whether it is advertised into the overlay.

    ``advertise`` is the subnet's advertisement setting as configured: ``True`` where the device
    holds an advertisement for the subnet, ``False`` where it holds none, on every family. It is not
    whether the prefix is being advertised now. On a family whose advertisement object has a switch
    of its own, an object held switched off cannot be stated by ``advertise``: the read raises
    naming it ("Ambiguous object"), and a write that would change it raises the same error. On a
    family that keeps a statement in its configuration without applying it, an advertisement so held
    reads as none held: the device itself treats such a statement as absent from its active
    configuration. A request states each subnet's flag, and ``advertise=False`` is the only
    withdrawal (``SiteToSiteVpn.set_vpn_config``).

    Deprecated: the default ``True`` of *advertise*; pass ``advertise`` explicitly. At removal
    the field is required. Removal not before the first release 6 months after the release that
    deprecates it.
    """

    subnet: str
    advertise: bool = True


@dataclass
class SiteToSiteVpnConfig:
    """Complete overlay-participation config, read and written as one record.

    ``SiteToSiteVpn.set_vpn_config`` writes the fields ``get_vpn_config`` reports
    (``docs/archetypes/README.md``, "Read and write reach").

    ``hubs`` lists the hubs the device holds entries for, under any role; under
    ``VpnRole.SPOKE`` it is ordered by priority. ``subnets`` lists the local subnets the family
    can advertise into the overlay, each with whether it is advertised. The read reports every
    such subnet, advertised or not; the write sets each flag and neither creates nor removes a
    subnet, an omitted reported subnet and an unreported requested one being refused per value
    (``SiteToSiteVpn.set_vpn_config``, which states the prefix-list form and the subnets shared
    with ``Bgp.set_bgp_config``).

    ``enabled`` is the overlay participation's own administrative state. ``False`` means the device
    holds the participation switched off by a setting of its own; ``True`` otherwise, also on a
    family with no such setting. The role and the hubs are reported whatever ``enabled`` holds.
    Where the family switches the overlay off on its tunnel interface, the setting is that
    interface's, and ``RoutedInterfaces`` reports and writes it too, on the tunnel's record; where
    the overlay rides several tunnel interfaces held in different states, the read fails with the
    no-acknowledgement error, naming them. A family without the setting refuses ``False`` per value.

    Deprecated: ``VpnRole.DISABLED`` in *role*. During the period ``get_vpn_config()`` still
    reads it, with its released meaning (no participation, or one switched off); a reader
    opts into ``get_vpn_config(form="current")`` and reads ``None`` or *enabled*. Removal not
    before the first release 6 months after the release that deprecates it.
    """

    role: VpnRole
    enabled: bool = field(default=True, kw_only=True)  # the participation's own state
    hubs: list[VpnHub] = field(default_factory=list[VpnHub])
    subnets: list[VpnSubnet] = field(default_factory=list[VpnSubnet])


class VpnPeerKind(StrEnum):
    """What the far end of a site-to-site VPN session is, and which namespace
    ``VpnPeerStatus.name`` is in.

    A result enum only (``docs/architecture/precise-types-design.md``, "The cannot-tell
    member", rule 2); ``UNKNOWN`` is its cannot-tell member.

    - ``SITE``: a site of the overlay; ``name`` is the name ``VpnHub.name`` takes for it, one
      namespace per family.
    - ``GATEWAY``: an endpoint that is not a site of the overlay, as the family documents it
      (a gateway the overlay provides, a VPN endpoint configured on the device outside the
      overlay); ``name`` is the device's own name for it; no hub write takes it.
    - ``UNKNOWN``: the driver cannot tell whether the far end is a site: the device prints an
      identifier the driver cannot place, or a kind word the driver does not recognise
      (``docs/archetypes/README.md``, "Unrecognised word"). ``name`` is the device's own
      identifier.
    """

    SITE = "site"  # a site of the overlay: name is the name VpnHub.name takes for it
    GATEWAY = "gateway"  # an endpoint that is not a site of the overlay: name is the device's own
    UNKNOWN = "unknown"  # the driver cannot tell whether the far end is a site


@dataclass
class VpnPeerStatus:
    """Observed status of one site-to-site VPN session (read-only).

    ``get_vpn_peers`` reports every tunnel the device holds, one record per session, whatever
    the far end is. ``kind`` says what the far end is, and which namespace ``name`` is in
    (``VpnPeerKind``): on a ``VpnPeerKind.SITE`` record ``name`` is the name ``VpnHub.name``
    takes for the same site, one namespace per family; on a ``VpnPeerKind.GATEWAY`` record it
    is the device's own name for an endpoint that is not a site of the overlay, which no hub
    write takes; on a ``VpnPeerKind.UNKNOWN`` record it is the device's own identifier, where
    the driver cannot tell whether the far end is a site. A tunnel whose far end the driver
    cannot place is reported with ``VpnPeerKind.UNKNOWN``, not left out
    (``docs/archetypes/README.md``, "Ambiguous object"). A driver refuses ``get_vpn_peers``
    (``NotSupportedError``) where it cannot name a peer at all (the device prints no identifier
    for it). Where it cannot state the key (below), the read fails with the no-acknowledgement
    error, naming the peer: the device holds sessions the record cannot tell apart, which is
    neither a caller error nor a per-value refusal ("Ambiguous object"). ``state`` is the
    state the device prints for this session. It is operational only: that the overlay
    participation is switched off is ``SiteToSiteVpnConfig.enabled``, never a ``state``.
    ``uplink`` names the local uplink carrying the
    session when the product reports it, else ``""``; a name is the uplink name
    (``testprotocols.wan_uplinks``).

    The record's key is the device's own key for the session, complete: ``(kind, name, uplink,
    remote_device, remote_transport, tunnel_address)`` is unique; a gateway and a site may carry the
    same name on a family. A family that builds one session per pair of local uplink and remote
    transport, or per remote device of a site, reports one record per session, each with the state
    the device prints for that session: nothing folded, nothing repeated, and no record whose state
    stands for several sessions. *remote_transport* is the peer's transport the session runs to, as
    the device names it; it is not an uplink of this device, so it is not named ``uplink``.
    *remote_device* is the device's own identifier for the far-end device (a system address), filled
    where the peer name is a site that may hold more than one device. Each ``None`` has one meaning:
    on *remote_transport*, the record names no remote transport; on *remote_device*, the record
    names no remote device. Where the family does not report the local uplink, the record's
    ``uplink`` is not reported and there is one record per peer (and remote part and tunnel address,
    where reported). A family that holds sessions per remote transport but cannot name the remote
    transport in its read reports one record per ``(name, uplink, tunnel_address)``, the last
    ``None`` where the device prints none, with the state the device itself prints for those, or
    refuses ``get_vpn_peers`` where the device prints only per-session states: a driver never
    derives that state from the states of the sessions (``docs/archetypes/README.md``, "Nothing
    derived"). Disagreeing sessions are never reported as ``VpnPeerState.UNKNOWN``, which keeps its
    cannot-tell meaning (``docs/archetypes/README.md``, "Unrecognised word").

    *tunnel_address* is the far end's address inside the overlay, as the device prints it for the
    session; ``None``: the record names none. It joins the record's key: ``(kind, name, uplink,
    remote_device, remote_transport, tunnel_address)``. On a ``VpnPeerKind.SITE`` record *name* and
    *tunnel_address* are those of the hub's entry, where that holds the address; the driver finds
    the entry by the addresses the device prints, so a hub held by host name keeps that name here.
    Where two held entries answer to one session, the read raises the no-acknowledgement error,
    naming them ("Ambiguous object"). Two sessions that differ in this address are two records, also
    where they differ in address family.

    Where the hub's entry holds no tunnel address, the session still carries the one the device
    prints: the session then belongs to the hub of its *name*, and the address is the session's
    alone.

    *Address family.* Two sessions with one peer over one uplink that differ only in address family
    are two records only where the device's own identifier of the tunnel includes the address
    family; the remote transport the device names then differs between them, and
    ``remote_transport`` carries the device's word as printed. Where it does not, and the two carry
    the same *tunnel_address* or none, the two sessions share every key part the device prints, the
    key cannot be stated, and ``get_vpn_peers`` fails with the no-acknowledgement error, naming the
    peer, on a unit that holds both sessions ("Ambiguous object"). A family that prints the address
    family in a field of its own beside the tunnel (a path type), not in the remote transport's
    word, fails the same way on such a dual-stack unit: the record has no field for it, and only
    another *tunnel_address* keeps the two apart.

    *kind* defaults to ``VpnPeerKind.SITE``: a driver that maps every peer to the name its hub
    write takes, refusing the read where it cannot, returns site peers only; a driver that
    listed tunnels to endpoints outside the overlay among its peers reads them ``SITE`` until
    it is updated.

    *uptime_seconds* is the up time the family prints for the association with the peer that a
    tunnel reset tears down (the key-exchange association), whether or not the family offers
    ``reset_tunnel``; where the family offers ``reset_tunnel``, the read confirms it on every
    such family: the reset tears down that association, so *uptime_seconds* restarts where the
    family prints it (``SiteToSiteVpnWhiteBox``). The uptime fields are per record: a reset is
    confirmed on each record of the peer. *uptime_start* says what started that clock:
    ``UptimeStart.ESTABLISHED`` where the family's documentation states the printed time belongs
    to that association and starts at its establishment; ``UptimeStart.UNSTATED`` where the
    family prints a peer up time without stating which association it belongs to or what starts
    it. ``UptimeStart.EARLIER`` is not used on this record. *uptime_start* is set exactly when
    *uptime_seconds* is set and is ``None`` together with it; a driver never fills
    *uptime_seconds* without it. Both are ``None`` where the family prints no time for that
    association (none at all; a time known to belong to another association (one replaced at
    every rekey), a remaining lifetime, or a time of day only): a driver never computes an
    uptime.

    Deprecated: ``""`` as "not reported" in *uplink*; the field narrows to
    ``str | None``, with ``None`` meaning not reported, and ``""`` means not reported
    until then. Removal not before the first release 6 months after the release that
    deprecates it.
    """

    name: str
    state: VpnPeerState
    uplink: str = ""
    uptime_seconds: int | None = None  # seconds on the clock uptime_start names
    uptime_start: UptimeStart | None = None
    remote_device: str | None = None  # None: the record names no remote device
    remote_transport: str | None = None  # None: the record names no remote transport
    kind: VpnPeerKind = VpnPeerKind.SITE  # what the far end is; a key part
    # the far end's address inside the overlay; None: the record names none; a key part
    tunnel_address: str | None = field(default=None, kw_only=True)


class VpnMetricsSpan(StrEnum):
    """What the figures of a ``VpnSessionMetrics`` record cover, fixed by the device.

    A result enum only; ``UNSTATED`` is its cannot-tell member. A probe the driver runs for the
    window reads ``REQUESTED_WINDOW``.
    """

    # the figures cover the window the caller asked (timespan_s)
    REQUESTED_WINDOW = "requested_window"
    # the figures cover a window the device fixes, not the one asked
    DEVICE_WINDOW = "device_window"
    # a current value; no window
    CURRENT = "current"
    # the family does not state what the figures cover
    UNSTATED = "unstated"


@dataclass(frozen=True)
class VpnSessionMetrics:
    """Overlay path quality as the device measures it over the window, at the grain the
    family publishes.

    *The key.* Every record has the identifying parts of the peer record (``VpnPeerStatus``) but
    *tunnel_address*, which no metrics record resolves: ``(kind, name, uplink, remote_device,
    remote_transport)``, each part with the meaning ``VpnPeerStatus`` gives it, ``uplink`` being the
    uplink name (``testprotocols.wan_uplinks``), and each part the figures are not attributed to is
    ``None`` with one meaning, **not resolved**: the device does not attribute the figures to one
    value of that part. A figure per local uplink has ``kind`` and ``name`` ``None`` (it covers
    every peer the uplink carries); a figure per tunnel on a family whose metrics name no local
    uplink has ``uplink`` ``None``; a figure per pair of local uplink and remote site has the remote
    parts ``None``. ``kind`` is ``None`` exactly when ``name`` is. All records of one read resolve
    the same parts (one grain per family), and the key is unique in the list.

    *Several grains.* A family that publishes figures at more than one grain reports one,
    fixed for the family and recorded in the archetype's matrix: the grain whose resolved parts
    include the resolved parts of every other grain the family publishes. Where no grain it
    publishes includes the others (one resolves the remote site and not the uplink, another
    the uplink and not the remote site), the family refuses the member (``NotSupportedError``,
    naming the grains) until a later proposal names which one is reported; a driver never picks
    between grains (``docs/archetypes/README.md``, "Nothing picked").

    *The admission rule.* "Named statistic" (``docs/archetypes/README.md``) admits a figure
    whose recorded source names its statistic; the record adds one condition of its own: the
    source also names the side that measures it (which end, over which tunnel or uplink). A
    figure that fails either is ``None`` ("Nothing derived"). Each figure is the one the device
    publishes over the window: a driver never computes one, whether from the samples of one
    session or across sessions (``docs/archetypes/README.md``, "Nothing derived").

    *figures_span* is the span tag "Named statistic" names (``VpnMetricsSpan``), and it states
    what the source says the figures cover: ``DEVICE_WINDOW`` where it names a window the
    device fixes, ``UNSTATED`` where it names none, ``REQUESTED_WINDOW`` and ``CURRENT`` as
    ``VpnMetricsSpan`` defines them. The record has one tag: where the documentation states a
    window for some of the record's figures and not for others, the record reads ``UNSTATED``.
    Where it states a window the device fixes for every figure, of different lengths per
    figure, the record reads ``DEVICE_WINDOW``, and the driver's docstring states each figure's
    window. A window the documentation states for something else (a threshold check evaluated
    over the last probes) is not a window of the published figure.
    """

    kind: VpnPeerKind | None  # as VpnPeerStatus.kind; None = not resolved to a peer
    name: str | None  # as VpnPeerStatus.name; None = not resolved to a peer
    uplink: str | None  # the local uplink; None = not resolved to one local uplink
    remote_device: str | None  # None = not resolved to one remote device
    remote_transport: str | None  # None = not resolved to one remote transport
    latency_ms: float | None  # None = no admitted figure
    jitter_ms: float | None
    loss_percent: float | None
    mos: float | None
    figures_span: VpnMetricsSpan  # what the source says the figures cover


# --- Path steering (uplink selection) ---


class SteeringScope(StrEnum):
    """Traffic domain an uplink-selection rule steers.

    Deliberately no ``ANY`` member — the test author states the intent, and
    products with split steering surfaces need it to route the write.
    """

    INTERNET = "internet"
    OVERLAY = "overlay"


@dataclass
class FlowMatch:
    """5-tuple traffic match for steering rules (match only — no action).

    Field semantics mirror ``L3Rule``'s match half: ``"any"`` when
    unconstrained; ports may be a single port, a range (``"8000-8100"``),
    or a comma list.

    It has no *unreported_matches*: a condition it does not state, a protocol that ``RuleProtocol``
    has no member for included, is named on the ``VpnExclusion`` or ``UplinkSelectionRule`` around
    it.

    The ports have two forms each: ``src_ports`` and ``dst_ports``, tuples of :class:`PortRange`
    (the empty tuple is any port), and ``src_port`` and ``dst_port``, the released texts. A driver
    fills either form or both; a text keeps its released default ``"any"``, or is ``None`` where
    only the typed form is filled. Read the ports with ``testoperations.pairs.flow_match_src_ports``
    and ``flow_match_dst_ports``; a match built for a write member
    (``SiteToSiteVpn.set_vpn_exclusions``, and ``SdwanPolicyManager.set_uplink_selection`` through
    ``UplinkSelectionRule.match``) fills both forms.

    Deprecated: *src_port* and *dst_port*, the released text forms; use *src_ports* and
    *dst_ports*. Removal not before the first release 6 months after the release that
    deprecates it.

    Deprecated: ``"any"`` as "unconstrained" in *src_cidr* and *dst_cidr*; the fields
    narrow to ``str | None``, with ``None`` meaning any address, and ``"any"`` means any
    address until then. Removal not before the first release 6 months after the release
    that deprecates it.
    """

    protocol: RuleProtocol = RuleProtocol.ANY
    src_cidr: str = "any"
    src_port: str | None = "any"
    dst_cidr: str = "any"
    dst_port: str | None = "any"
    src_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)
    dst_ports: tuple[PortRange, ...] | None = field(default=None, kw_only=True)


class ExclusionExit(Enum):
    """The exit of an overlay exclusion that names no uplink and no class (request and result).

    A plain ``Enum``, not a ``StrEnum``: it never compares equal to an uplink name, so the
    union ``str | UplinkClass | ExclusionExit`` of ``VpnExclusion.exit`` stays distinct from
    ``str``, as ``LocalAccounts`` keeps ``LoginSource`` distinct from a server name.

    - ``DEVICE_CHOICE``: breakout by the device's own selection among the uplinks the family
      breaks out to the internet by (a set the family fixes; the driver states it, with its
      source). It is the caller's explicit choice, never a default.

    ``ExclusionExit`` has no cannot-tell member (``docs/architecture/precise-types-design.md``,
    "The cannot-tell member", rule 2): an exclusion whose exit the driver cannot state falls
    under "Ambiguous object" (``docs/archetypes/README.md``), and the read raises naming it.
    """

    DEVICE_CHOICE = "device_choice"  # breakout by the device's own selection (the family's set)


@dataclass(frozen=True)
class UplinkClass:
    """A class of uplinks as the exit of an overlay exclusion (request and result).

    "The uplinks whose ``UplinkStatus.transport`` reads one of *transports*, the device
    choosing among them": one meaning, whatever the number of labels; a one-label class,
    ``UplinkClass(frozenset({"label"}))``, is the common case. The labels are in the namespace
    of ``UplinkStatus.transport``, never a key of an uplink, since two uplinks may share it.
    *transports* is non-empty: a driver refuses an empty class per value
    (``NotSupportedError``). The labels have no order and none occurs twice, so two classes
    holding the same labels are equal and hash alike.

    Here the labels are the device's own keys of the exit, not a list of uplinks: the read
    reports ``UplinkClass(labels)`` where the device holds the exit as a class, whatever the
    number of uplinks that carry the labels on the unit today, and never resolves them to
    uplink names; a class that one uplink carries today is still the class, and is reported as
    the uplink only where the device itself holds the uplink. A caller that needs the uplinks
    reads ``get_uplinks()`` and selects by ``transport``. A label no uplink of the unit carries
    is accepted where the family's label form admits it: the device holds the exit as written
    and its read reports it back. A label outside the family's label form is refused per value
    (``NotSupportedError``, naming the form). A wildcard is never a label of an
    ``UplinkClass``, since no ``UplinkStatus.transport`` reads it: a class holding one is
    refused per value. A family whose class vocabulary is not shown to be the one its
    ``UplinkStatus.transport`` reads refuses an ``UplinkClass`` per value, and its read raises
    on a class exit ("Ambiguous object", ``docs/archetypes/README.md``).
    """

    transports: frozenset[str]  # labels UplinkStatus.transport reads; non-empty


@dataclass(frozen=True)
class VpnExclusion:
    """One overlay exclusion: the flows it matches and the exit they leave by.

    The key is ``(match, unreported_matches)``, the words compared as a set; ``exit`` is required:
    an uplink name (``testprotocols.wan_uplinks``), the uplink the excluded traffic leaves by; an
    ``UplinkClass``, the class of uplinks it leaves by; or ``ExclusionExit.DEVICE_CHOICE``, breakout
    by the device's own selection among the uplinks the family breaks out to the internet by.
    ``FlowMatch`` stays a match only; the exit is a field of the exclusion, the one record that has
    an action. Two exclusions are the same exclusion where their keys are the same, as
    ``SiteToSiteVpn.set_vpn_exclusions`` states. The word by which two overlapping exclusions name
    each other is not part of the key (``SiteToSiteVpn.get_vpn_exclusions``).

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

    The record compares by field and does not hash: its ``match`` is a ``FlowMatch``, a record
    that does not hash.
    """

    match: FlowMatch  # with unreported_matches, the key
    exit: str | UplinkClass | ExclusionExit  # an uplink name, a class of uplinks, or DEVICE_CHOICE
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none


class UnmetPolicyAction(StrEnum):  # request and result
    """What a rule asks the device to do with its traffic while no path meets the rule's SLA policy.

    ``DROP``: drop it. ``BEST_PATH``: use the path that the policy's *best_path_fallback* picks
    (``SLAPolicy``).
    """

    DROP = "drop"
    BEST_PATH = "best-path"


@dataclass
class UplinkSelectionRule:
    """One ordered uplink-steering rule.

    With ``performance_class`` set (the *name* of an ``SLAPolicy`` configured
    via ``configure_sla_policy``), traffic matching ``match`` is steered to
    ``preferred_uplink`` while the class is met and fails over when it is
    breached. With ``performance_class=None`` the preference is static —
    failover occurs only on uplink loss. ``preferred_uplink`` is the uplink name
    (``testprotocols.wan_uplinks``).

    A match, a preferred uplink or a performance class the family cannot express is refused
    per value (``docs/archetypes/README.md``, "Per-value refusal").

    Its key is ``(scope, match, unreported_matches)``, the words compared as a set and the
    ``FlowMatch`` as ``SiteToSiteVpn.set_vpn_exclusions`` states (``"any"`` and ``None`` alike in
    the addresses; the ports as ``testoperations.pairs.flow_match_src_ports`` and
    ``flow_match_dst_ports`` read them). A family with split steering surfaces holds one match in
    both scopes, and both rules are live (``docs/proposals/README.md``, question 12, *Identity*;
    ``docs/archetypes/README.md``, "Matched by key"). Its position is its place in the evaluation
    order and not part of its key, so a write pairs requested entries with held ones by the key
    ("Matched by key"). *name* is a label: no member addresses a rule by it, and two rules may share
    it.

    ``performance_class`` pairs by the SLA policy's key, its *name* (``SLAPolicy``: one policy
    per name).

    Where the plane stores no rule name, the read reports *name* ``""``, and a write refuses a
    non-empty *name* per value.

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

    *when_no_path_meets* says what happens to the traffic where no path meets the policy
    *performance_class* names. ``None``: the rule holds no such setting, and the device does what it
    does without one; the driver's docstring names that where a document of the family states it. In
    a request ``None`` takes a held value away: it never means "leave as it is" ("``None`` in a
    request", ``docs/archetypes/README.md``). A value without a *performance_class* is a caller
    error (``ValueError``). A family that has no such setting refuses every value per value and
    reads ``None``. The field is no part of the key.

    ``BEST_PATH`` for a policy without a *best_path_fallback* is sent: the fallback is a setting of
    another object, and the driver neither adds it nor refuses in the device's place. A device that
    refuses the pair makes the call raise a rejection error. The same holds for
    ``configure_sla_policy`` where it takes the fallback away from a policy that a rule with
    ``BEST_PATH`` uses.
    """

    name: str
    scope: SteeringScope
    match: FlowMatch
    preferred_uplink: str
    performance_class: str | None = None
    unreported_matches: tuple[str, ...] = field(default=(), kw_only=True)  # () = none
    when_no_path_meets: UnmetPolicyAction | None = field(default=None, kw_only=True)


@dataclass(frozen=True)
class UplinkSelectionSettings:
    """The scalar half of the uplink-selection surface (read-only snapshot).

    The network-wide settings that frame the ordered rule list: the designated
    primary uplink, whether load balancing across uplinks is on, and whether the
    overlay runs tunnels over all active uplinks concurrently (``active_active_vpn``
    — a prerequisite on some products for performance-class steering to evaluate
    at all). Frozen: a captured snapshot is a restore target, so it must not
    mutate after capture.

    ``default_uplink`` is the uplink the family designates as primary, by the uplink name
    (``testprotocols.wan_uplinks``). It carries all default-routed traffic that no
    uplink-selection rule steers elsewhere only while ``load_balancing_enabled`` is not
    ``True``; with load balancing on, default-routed traffic is shared and the primary keeps
    its designation. ``""`` means the family holds no primary; a driver never names one by
    position or by inference from a cost or priority. A designation is a setting the family
    documents as the default or primary uplink; a cost, priority, weight or position is not
    one ("Nothing picked"). A family that holds no such setting reads ``""`` (``None`` after
    the period) on every unit, accepts ``set_default_uplink(None)`` as a write that changes
    nothing, and refuses a named uplink (``NotSupportedError``, nothing sent).

    ``load_balancing_enabled`` has one definition: default-routed internet traffic is shared
    across more than one uplink. ``None`` where the family publishes no such setting; a
    quantity of the overlay alone (a multipath limit) is not reported here.

    ``active_active_vpn`` is the setting ``SdwanPolicyManager.set_active_active_vpn``
    writes; ``None`` where the family has no such setting (its tunnels are concurrent, or
    not, by design), never a constant.

    Deprecated: ``""`` as "no primary" in *default_uplink*; the field becomes
    ``str | None``, with ``None`` where the family holds no primary, and ``""`` means that
    until then. Removal not before the first release 6 months after the release that
    deprecates it.
    """

    default_uplink: str
    load_balancing_enabled: bool | None
    active_active_vpn: bool | None


# --- Static routes ---


class DiscardNotice(StrEnum):  # request and result
    """Whether the device tells the sender that a discard route dropped its packet. ``SENT``: it is
    set to send an ICMP unreachable message; it may limit their rate. ``SILENT``: it sends none.
    ``UNSTATED``: the record does not say which.
    """

    SENT = "sent"
    SILENT = "silent"
    UNSTATED = "unstated"


class GatewayVrf(Enum):  # request and result
    """Where the next hop of a static route is looked up, when no instance is named
    (``StaticRoute.gateway_vrf``).

    A plain ``Enum``, not a ``StrEnum``: it never compares equal to the name of an instance, as
    ``LocalAccounts`` and ``ExclusionExit``.
    """

    SAME_AS_ROUTE = "same_as_route"  # the next hop is looked up in the route's own instance


@dataclass(kw_only=True)
class StaticRoute:
    """One static route entry: a destination and one next hop, or none, for a discard route.

    A ``StaticRoute`` is one entry of the static routes the device holds: one destination and one
    next hop, or none, for a discard route. Every static route the record describes is listed and
    managed, whoever created it (``docs/archetypes/README.md``, "Read and write reach").

    The next hop is an address (``gateway``), an interface (``interface``), or both, the address
    then reached through that interface. ``gateway`` is an address of the destination's address
    family (another family is a ``ValueError``). Both fields are required, with no default: the
    caller states both parts of the next hop, ``None`` included. The record is keyword-only.
    ``interface`` is reported wherever the entry holds one, also where the family stores the
    interface the gateway lies behind. A family whose entry always names an exit interface reads it
    on every entry with a next hop and, for such an entry, refuses ``interface=None`` per value: the
    entry could not read back without one.

    ``gateway_learned=True`` is a configured route whose next hop is the gateway that the address
    protocol of an interface of this device gives, DHCP or PPP. ``gateway`` is then ``None``: the
    address in use is no part of the configuration and is read through ``RoutingRead``.
    ``interface`` is the interface whose protocol gives the gateway, which is also the exit
    interface, or ``None`` where the entry names none. ``gateway`` or ``discard=True`` beside it is
    malformed (``ValueError``) in every family. A family whose entry must name the interface refuses
    ``None`` per value, and one whose entry cannot name it refuses an interface per value. A family
    without such a route refuses ``True`` per value. The driver's docstring names the protocols its
    form covers, and ``True`` says that the entry holds that form. It reads so over an interface
    with another protocol too, where the entry gives no gateway. A default route that a DHCP or PPP
    client installs by itself is no static entry and is not listed.

    ``gateway_vrf`` is the instance the next hop is looked up in, in the vocabulary of ``vrf``: a
    name, or ``None`` for the instance ``vrf=None`` stands for. ``GatewayVrf.SAME_AS_ROUTE``, the
    default, is the route's own instance, and a read gives it wherever the device looks there. The
    value of ``vrf`` itself is malformed here (``ValueError``, the message naming
    ``SAME_AS_ROUTE``), so one route has one key. The instance must exist when the route is written
    (``KeyError``). With another instance, ``gateway`` and ``interface`` may both be ``None``: the
    entry names the instance alone, and the destination is looked up there. Another instance beside
    ``discard=True`` is malformed (``ValueError``). A family refuses per value every combination
    that its entry cannot hold.

    ``discard=True`` is a route with no next hop: the device drops the traffic. ``gateway`` and
    ``interface`` are then both ``None``; one given with ``discard=True`` is malformed
    (``ValueError``) in every family. So are both ``None`` with ``discard=False``, unless
    ``gateway_learned`` is ``True`` or ``gateway_vrf`` names another instance. A family that writes
    the route as a next hop through a null interface reads it as ``discard=True`` and refuses that
    interface's name in ``interface`` per value, naming ``discard``. A family that has no such route
    refuses ``True`` per value.

    ``discard_notice`` says whether the sender is told. It is given exactly when ``discard`` is
    ``True``: ``None`` means that the entry is no discard route, and any other combination is
    malformed (``ValueError``) in every family. It is not part of the key.

    A read gives ``UNSTATED`` only where neither the held configuration nor the family's
    documentation shows which applies; the driver's docstring says so and names the open question.
    In a request ``UNSTATED`` has the same meaning: the caller makes no statement. The driver writes
    the route and touches no setting that decides the notice. A family takes exactly the values its
    read can give for such a route and refuses the others per value, so every entry a read returned
    can be written again and reads the same.

    *Identity.* An entry is identified by ``(vrf, destination_cidr, gateway, interface,
    gateway_learned, gateway_vrf)`` (``docs/proposals/README.md``, question 12, *Identity*),
    addresses and prefixes compared by value (``docs/archetypes/README.md``, "Reads back"). On a
    family that holds one device entry per next hop it is that entry's key; on a family that holds
    one route object with a list of next hops it is the next hop's key within the route. Every next
    hop the device holds is one record. Where the device holds two entries of one key (a family
    whose own key is a number it assigns), the read raises naming them ("Ambiguous object"), and a
    removal by the key removes every one ("Where two or more held objects answer to the key
    itself"). Nothing else of the entry is a key. The discard route of a destination is the entry
    whose ``gateway`` and ``interface`` are both ``None``, whose ``gateway_learned`` is ``False``
    and whose ``gateway_vrf`` is ``GatewayVrf.SAME_AS_ROUTE``; no other entry has that key, so
    ``discard`` adds no argument to a removal.

    ``name`` is a label, not a key. ``None`` means the entry holds no name: the family's name,
    description or comment field is empty, or the family has none. A family with no such field
    reads ``None`` and refuses a non-``None`` name per value (``docs/archetypes/README.md``,
    "Per-value refusal"). An empty field reads ``None``, and a write of ``None`` leaves the field
    empty.

    ``distance`` is the administrative distance configured on the entry, in the family's own scale
    as its documentation states it (the driver's docstring names the scale and the source). ``None``
    means none is configured on the entry and the device default applies, or that the family's entry
    holds no distance; it never means that the value was not read or cannot be stated. It is never
    scaled to a neutral range. A family whose entry holds no distance reads ``None`` and refuses a
    non-``None`` one per value. Where a family holds two such settings (a distance and a priority,
    or a cost and a preference flag), ``distance`` is the one its documentation names the
    administrative distance; the other is a ``GAPS.md`` entry for that family. Where a family holds
    a preference per route and one per next hop, both named so by its documentation, ``distance`` is
    the per-next-hop one, the only one a record per next hop states: the driver never picks between
    them. On every family of that kind a held per-route preference is an entry the read cannot
    state, so the read raises naming it (``StaticRoutes.list_static_routes``) and a write onto that
    route raises the same error; the write never writes one.

    ``vrf`` is the routing instance the route is in, in the vocabulary of ``RouteEntry.vrf``;
    ``None`` is the instance the driver works in by default, which its docstring names; it has no
    other name here (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The instance must
    exist: this member does not create it. A family that cannot write a route into an instance
    refuses a non-``None`` ``vrf`` per value. A family that numbers its instances reports instance 0
    as ``None``, unless ``None`` is another instance there; instance 0 then reads ``"0"``, and is
    written so.

    ``probe``, ``probe_owner`` and ``probe_id`` are the ``name``, ``owner`` and ``probe_id`` of the
    ``ProbeConfig`` the route follows, the probe this next hop, or this discard route, follows, and
    a read fills all that the family has. The route follows no probe where ``probe`` and
    ``probe_id`` are both ``None``. Where the probe is gone and the configuration still holds its
    number, the read gives ``probe_id`` with ``probe`` ``None``. ``probe_owner`` without ``probe``
    is a caller error (``ValueError``). On a write the two identify the probe as in
    ``ReachabilityProbe.set_probe``. The route is withdrawn while that probe's verdict is
    ``ProbeVerdict.UNREACHABLE`` or ``ProbeVerdict.NOT_REACHED``, and installed while it is
    ``ProbeVerdict.REACHABLE``; the effect is read through ``RoutingRead``. On a write the probe
    must exist: the field does not create it. The device may delete the probe later
    (``ProbeSchedule.age_out_s``), and so may a caller (``ReachabilityProbe.remove_probe``). The
    read then reports the name where the route's configuration still holds it. Where the device
    still holds the binding and neither the name nor the identifier can be read any more, the read
    raises the no-acknowledgement error, naming the route; it never reports ``None`` for a binding
    the device holds. Whether the route is then installed is the family's, recorded in the same
    ``lossy:`` line. While the verdict is ``ProbeVerdict.NO_RESULT`` or ``ProbeVerdict.UNKNOWN``, or
    where the family publishes no verdict (``None``), whether the route is installed is the
    family's; each driver records it in a ``lossy:`` line with its source, and a test waits for a
    verdict before it asserts on the route. A family that cannot bind a route to a named probe
    refuses a non-``None`` ``probe``, ``probe_owner`` or ``probe_id`` per value.

    Where a tracking object stands between the route and the probe, ``probe`` names the probe, never
    the object. The read follows the object the route names, whoever made it. An object that
    combines several others, inverts one, or follows the probe by another criterion than its
    reachability is no such object: a route that names it is one the read cannot state, so the read
    raises naming the route, and never fills ``probe``. A write that names the probe the route
    already follows keeps that object. A new binding uses the one object that follows the probe;
    where there are several it is refused per value, naming them; where there is none the driver
    creates one (``docs/archetypes/README.md``, "No side effects", 4, the stated exception). A
    family that would have to change the probe itself for that refuses per value. No write moves a
    route to another object without the caller naming another probe.

    ``tag`` is the numeric route tag configured for this next hop, the value routing policy and
    redistribution match on, ``1`` to ``4294967295``. ``None`` means the entry carries none: none is
    configured, or the family's entry holds no tag; it never means that the tag was not read. A read
    never reports ``0``: a family whose form states ``0`` for no tag reads ``None``. ``0`` or a
    value outside the range is malformed (``ValueError``) on every family. A write of ``None``
    removes a held tag. A family whose entry holds no tag refuses any other value per value. It is
    not part of the key. Where a family holds the tag per route, every record of the route reads it;
    where a family can hold one per route and one per next hop, a record holding both is one the
    read cannot state. A tag held above the route (a default for every static route below it) is no
    property of the entry: the read raises over the entries it applies to, naming it, and a write of
    such an entry's key raises the same error. A second tag on the entry and a tag with a type
    qualifier are not this field: an entry holding one is an entry the read cannot state. A list of
    string labels is another setting: the entry is reported without it.

    ``enabled`` is the entry's own administrative state. ``False`` means the device holds the entry
    in its configuration switched off; ``True`` otherwise, also on a family whose entry has no such
    setting. It is not whether the route is installed (``RoutingRead``): an entry whose next hop or
    interface is down, or which a probe withdrew, reads ``True``. A family that cannot switch an
    entry off refuses ``False`` per value. Where a family holds the state per route, every record of
    the route reads it. A setting that keeps the entry when its interface goes down, one that holds
    the entry back from the forwarding table, and a passive or active option are settings of their
    own, never ``enabled=False``: an entry holding one is reported with its fields, and the driver's
    docstring states that the setting is not (``StaticRoutes.list_static_routes``). Where a family
    can switch off both the route and a next hop's own statement, a record reads ``False`` where
    either is switched off.

    Where a family changes ``tag`` or ``enabled`` of a held entry only by removing the entry and
    adding it again, the driver carries the entry's other values across and states the window in
    a ``lossy:`` line with its source, as for ``name`` and ``distance``
    (``StaticRoutes.add_static_route`` states the failure outcome). The range of ``tag`` is
    checked by each driver, not by the record.
    """

    destination_cidr: str
    gateway: str | None  # the next-hop address; None = the entry names none
    interface: str | None  # the exit interface; None = the entry names none
    vrf: str | None = None  # the routing instance; None = the driver's default one
    name: str | None = None  # a label; None = the entry holds none
    probe: str | None = None  # the name of the ReachabilityProbe probe this next hop follows
    probe_owner: str | None = None  # that probe's owner; never without probe
    probe_id: str | None = None  # that probe's identifier; follows none: probe and probe_id None
    distance: int | None = None  # the device's own scale; None = none configured
    tag: int | None = None  # the numeric route tag, 1 to 4294967295; None = the entry carries none
    enabled: bool = True  # the entry's own administrative state; False = held switched off
    discard: bool = False  # True = no next hop: the device drops the traffic
    discard_notice: DiscardNotice | None = None  # given exactly when discard is True
    gateway_learned: bool = False  # True = the gateway that DHCP or PPP gives the device
    gateway_vrf: str | GatewayVrf | None = GatewayVrf.SAME_AS_ROUTE  # where it is looked up


# --- BGP ---


class BgpSessionState(StrEnum):
    """BGP FSM state of a neighbor session.

    The RFC 4271 state vocabulary — protocol-standard, not vendor-specific,
    so the full set is seeded (the grow-on-evidence rule applies to vendor
    taxonomies, not to standardized protocol states). The enum holds the states, not their
    causes.

    A word the family prints that names no FSM state maps to the FSM state the family documents the
    session to be in: an administratively stopped session is ``IDLE`` (RFC 4271 has no
    administrative state; a stopped session stays in Idle), and ``BgpPeerStatus.admin_stopped`` says
    whether the family reports the stop. ``UNKNOWN``: the driver cannot tell which FSM state
    applies: the device printed a word the driver's mapping does not hold, or a word for which the
    family documents no FSM state (a session being cleared or removed), or says it cannot tell, or
    its report leaves the configured neighbour out (``docs/archetypes/README.md``, "Unrecognised
    word").
    """

    IDLE = "idle"
    CONNECT = "connect"
    ACTIVE = "active"
    OPEN_SENT = "open_sent"
    OPEN_CONFIRM = "open_confirm"
    ESTABLISHED = "established"
    UNKNOWN = "unknown"


class PeerGroupKind(StrEnum):
    """What a ``PeerGroupKey`` names: a group neighbours are members of, or a template."""

    GROUP = "group"
    TEMPLATE = "template"


@dataclass(frozen=True, kw_only=True)
class PeerGroupKey:
    """The device's key of a peer group within one BGP process. ``GROUP``: an object neighbours are
    members of. ``TEMPLATE``: a named set of settings that neighbours take over, on a family that
    has such an object, also beside its groups. The two are named apart because one device can hold
    a group and a template of the same name. A kind of template that can hold none of the settings
    of ``BgpPeerGroup`` is not listed, on the neighbour either; the driver's docstring names it
    (``lossy:``).
    """

    kind: PeerGroupKind
    name: str


class PeerAs(StrEnum):
    """What a device states in place of an AS number. ``INTERNAL``: the device's own number,
    whatever it is. ``EXTERNAL``: any number but the device's own; a member states its own.
    """

    INTERNAL = "internal"
    EXTERNAL = "external"


class BgpSetting(StrEnum):
    """A setting of a ``BgpNeighbor`` that a peer group can also hold."""

    REMOTE_AS = "remote_as"
    ENABLED = "enabled"
    IPV4_UNICAST = "ipv4_unicast"
    PASSWORD = "password"
    DESCRIPTION = "description"


@dataclass(frozen=True, kw_only=True)
class AsRange:
    """AS numbers from *first* to *last*, both included."""

    first: int
    last: int  # equal to first for one number


@dataclass(frozen=True, kw_only=True)
class BgpPeerGroup:
    """A peer group the device holds, and the settings the group itself holds. ``None`` in
    *remote_as*, *accepted_as*, *enabled*, *ipv4_unicast*, *password* or *description*: the group
    holds no such setting. It never means "off". What a member then does follows from its own
    settings, its groups and the process, by the device's rules, which this contract does not work
    out: the driver's docstring cites them where they are documented, and ``Bgp.get_bgp_neighbors``
    reports the sessions.

    *remote_as* is the AS number the group assigns: a member without an AS of its own has it.
    ``PeerAs``: the group assigns no number, only that its members are internal or external, and so
    it follows the device's own number when that changes. A group that holds both reads the number,
    and a write of another number changes the word with it where the two would contradict. A family
    on which every group is one of the two refuses ``None`` per value.

    *accepted_as* is the set of AS numbers (``AsRange``) the group lets a member have, the assigned
    one included. ``()`` is a caller error (``ValueError``). A family that holds no such list on a
    group reads ``None`` and refuses a value per value, naming ``BgpNeighborRange.accepted_as``
    where the list stands on the range. A family that holds the list only beside an assigned number
    refuses it per value without one, or where the set lacks that number.

    *follows* names the groups this group takes settings from itself, as a set
    (``BgpNeighbor.groups``). *interfaces* names the interfaces on which the device accepts
    neighbours for this group without an address or a range configured, as a set.

    *password* and *description* are the group's own. *description* is by the rules of
    ``RoutedInterface.description``. What *password* ``None``, ``UNREADABLE`` and ``DEVICE_STORED``
    say of a neighbour (``BgpNeighbor``) holds for a group in the same words.

    A setting of the group that no field states does not make the read raise. A write that keeps the
    group keeps it, and the driver's docstring names it (``lossy:``).
    """

    key: PeerGroupKey
    remote_as: int | PeerAs | None = None  # None = the group assigns none
    accepted_as: tuple[AsRange, ...] | None = None  # None = it holds no list
    enabled: bool | None = None  # None = it holds no switch; False = held off
    ipv4_unicast: bool | None = None  # as enabled
    follows: tuple[PeerGroupKey, ...] = ()
    interfaces: tuple[str, ...] = ()
    password: Secret | None = field(default=None, repr=False)  # None = it holds none
    description: str | None = None  # None = it holds none


@dataclass
class BgpNeighbor:
    """A configured BGP neighbor (minimal — timers/multihop grow on evidence).

    *remote_as*, *enabled* and *ipv4_unicast* are the settings the neighbour holds itself. ``None``:
    it holds none, and what its groups, the process (``BgpConfig.ipv4_unicast_default``) or the
    device's default gives applies. No field states what applies in the end (``BgpPeerGroup``).
    *enabled* is the session switch, *ipv4_unicast* the switch of the exchange of IPv4 unicast
    routes; ``False`` is held off, ``True`` is held on by the neighbour's own statement. The two are
    independent. ``PeerAs`` in *remote_as*: the neighbour states no number, only that it is internal
    or external. A neighbour that holds both reads the number, and a write of another number changes
    the word with it where the two would contradict. A family without the word on a neighbour
    refuses it per value. A new neighbour with ``None`` in *ipv4_unicast* exchanges IPv4 unicast
    routes only where its group, the process or the device's default switches the exchange on; a
    caller that needs it states ``True``. Neither is the session's state
    (``Bgp.get_bgp_neighbors``), and a switch-off of the whole process is ``BgpConfig.enabled``, not
    the neighbour's. No setting is part of what identifies the neighbour.

    *groups* names the peer groups and templates the neighbour is in, as a set: the order has no
    documented meaning on any reviewed family, so a request that differs only in order sends
    nothing. A read always gives a tuple.

    *maybe_inherited* names the settings for which the device does not show, or its documentation
    does not say, whether the value read is the neighbour's own: a value that may come from its
    group, the process or the device's default, also where the device writes that line itself when
    the neighbour is made, or a ``None`` beside which the neighbour may hold one (never in
    *password*, which then reads ``UNREADABLE``). On a write it makes no statement.

    On a write, each setting ends as stated: a value becomes the neighbour's own, also where its
    group holds the same, and ``None`` takes the neighbour's own away, so that it follows its group
    again. The value the read gives changes nothing. Refused per value, naming the setting: a value
    the neighbour could not hold as its own; ``None`` for a held setting where no documented form
    takes it away, or where that form would also take away a setting that no read reports and that
    the neighbour would not then have from its group or the process; and ``None`` in *remote_as*
    where the device cannot hold the neighbour without a number of its own. A family without such a
    setting reads ``None``.

    One exception to "Reads back". Some families store only the "off", or have no switch at all.
    There ``True`` on a neighbour that is in no group is accepted, since nothing above it can switch
    it off: its own "off" is taken away, and ``None`` reads back. In a group ``True`` is refused per
    value, and ``None`` is the way to follow the group. The mirror holds for *ipv4_unicast* on a
    family that stores only the "on": ``False`` on a neighbour that is in no group is accepted where
    the exchange is off without a statement, by the device's default or by the process's own as the
    request leaves it. The neighbour's own "on" is taken away, and ``None`` reads back: it holds no
    "off" of its own, so the process's switch, turned on later, can reach it. It is refused per
    value where no documented form takes a held "on" away, where the exchange would still run, and
    in a group.

    For a setting that the held neighbour's *maybe_inherited* names: ``None`` sends the documented
    form that takes the neighbour's own away, and is refused per value, naming the setting, where
    there is none. One case sends nothing, beside that of *description* below: the family's
    documentation gives the rule for what applies without a statement of the neighbour's own, which
    the driver's docstring cites, and the value held is that one. The read may then still give the
    value and name the setting (a stated exception to "Reads back"). A driver without such a rule
    never judges it. The value left as read is not written for a neighbour that stays, also where
    its group changes in the same request: what the neighbour then holds is the device's, and the
    next read shows it. For a neighbour made anew, a value the request states is written as its own;
    ``None`` has it follow its group.

    In *groups*, ``None`` and the held value make no statement. Another value moves the neighbour:
    into the groups stated, ``()`` out of every one. ``()`` is refused per value where the family
    requires a group, and so are more groups than the family allows. Where the family can move a
    neighbour only by making it anew, the driver does so in the one call and enters again what the
    neighbour held, also what no read reports; where it cannot, the move is refused per value. A
    setting the neighbour had only from the group it leaves, that the device keeps on it and the
    request does not state, is taken away again. What the move does to the session is the device's
    reaction. A new neighbour without a statement is in no group, or, where the family requires one,
    in the group the driver's docstring names, which the driver makes where it is not held, also
    beside a stated *peer_groups*; the read then lists it, and a later request that states the set
    names it (a stated exception to "Nothing picked" and "Reads back"). Where the family can change
    *remote_as* only by moving the neighbour, the held *groups* does not stand in the way; the
    driver's docstring names the group it ends in (the same exception). The same request sent again
    leaves it there.

    *password* is the shared secret of the TCP MD5 signature (RFC 2385) that the neighbour holds
    itself, in the form the family gives it (``Secret``). *description* is its free text, by the
    rules of ``RoutedInterface.description``. Both are settings like the three above: ``None`` is
    "it holds none of its own", a group or the process may give one, and *maybe_inherited* names one
    the device does not show to be the neighbour's own.

    A read gives ``None`` in *password* only where the device shows that the neighbour holds none of
    its own. ``UNREADABLE`` says only that the read gives no form a write can take. It does not say
    that a password is held: a device that leaves the password out of its reply without a word reads
    ``UNREADABLE`` too. ``None`` in a request takes the neighbour's own away. ``None`` in
    *description* sends nothing where the held neighbour's *maybe_inherited* names it and the read
    gave ``None``.

    Two held states the record cannot state: a statement of the neighbour that it has no password
    although its group has one, and a password that a field beside it holds switched off. The read
    raises the no-acknowledgement error, naming the neighbour ("Own state", "Ambiguous object"), and
    so does a write that would keep or change that neighbour. It can still be removed.

    ``None`` in *password* does not say that the session is unprotected: a key chain or TCP-AO has
    no field here, and the driver's docstring names it (``lossy:``). Where writing a password would
    take the place of such a statement, the write is refused per value, naming it. Elsewhere it is
    sent, and the device answers.

    ``UNREADABLE`` in *password* is a stated exception to "Secrets". For a held neighbour whose
    password reads ``UNREADABLE`` it asks for the password as held, and nothing is sent for it.
    Where the family can carry out another change in the request only by entering the password
    again, that change is refused per value, naming the password. For any other neighbour it is a
    ``ValueError``: the caller supplies the password.

    ``DEVICE_STORED`` text can be bound to the neighbour or the group it was read from; the driver's
    docstring says so. A ``CLEAR`` password is written in the family's form that leaves it clear,
    where it has one, so that it reads back as written; elsewhere the device stores it in its own
    form and the read gives that. A clear password that the driver cannot compare with the stored
    one is sent again, which can restart the session. Whether a new password takes effect at once is
    the device's, and a session that stays up does not show that it did.

    A neighbour is identified by *peer_ip* within the configuration, compared by value. The same
    address twice in one request is a caller error (``ValueError``).
    """

    peer_ip: str
    remote_as: int | PeerAs | None  # its own; None = it holds none
    enabled: bool | None = field(default=None, kw_only=True)  # its own; False = held off
    ipv4_unicast: bool | None = field(default=None, kw_only=True)  # its own; False = held off
    # None in a request = no statement; () = in no group. A read always gives a tuple.
    groups: tuple[PeerGroupKey, ...] | None = field(default=None, kw_only=True)
    # the settings that may not be the neighbour's own; ignored on a write
    maybe_inherited: tuple[BgpSetting, ...] = field(default=(), kw_only=True)
    password: Secret | None = field(default=None, repr=False, kw_only=True)  # None = it holds none
    description: str | None = field(default=None, kw_only=True)  # its own; None = it holds none


@dataclass(frozen=True, kw_only=True)
class BgpProcess:
    """One BGP process the device holds, or one instance's section of a shared one, identified by
    ``vrf``. ``None`` is the instance the driver works in by default, which its docstring names; it
    has no other name here (``docs/archetypes/README.md``, "One meaning of ``vrf``").

    ``device_id`` is the ID or name the device tells its processes apart by, as the device writes
    it: a label for messages and reports, the AS number where the device uses that. A section
    carries the shared process's. ``None`` means that the family gives its processes none.
    """

    vrf: str | None  # the routing instance; None = the driver's default one
    device_id: str | None  # a label, never an argument; None = the family gives none


@dataclass(frozen=True, kw_only=True)
class PrefixRange:
    """Every route inside *prefix* whose prefix length is from *min_length* to *max_length*."""

    prefix: str
    min_length: int
    max_length: int


@dataclass(frozen=True, kw_only=True)
class AdvertisementRule:
    """A rule that decides which networks the process advertises, beside the single networks of
    ``BgpConfig.advertised_networks``.

    With a *match*, the rule accepts every route inside *prefix* whose prefix length is from
    *min_length* to *max_length*, without a further condition. A rule for ``203.0.113.0/24`` and
    every longer prefix reads 24 to 32. One network that an acceptance without a condition announces
    by itself is never a rule: it stands in ``advertised_networks`` only. Where the device announces
    a network only by a statement of its own, such an acceptance is a rule like any other. Every
    other rule has ``None``, and *words* alone states
    it: a rejection, a rule with a further condition, a match that is no range of lengths, a
    redistribution of another protocol's routes, an aggregate, a policy the driver cannot follow.
    """

    match: PrefixRange | None  # None: the rule is not one prefix with a range of lengths
    words: str  # the rule in the device's own words, with the name of its policy


@dataclass(frozen=True, kw_only=True)
class BgpNeighborRange:
    """An address range the device accepts neighbours from, identified by ``(groups, prefix)``,
    *groups* compared as a set. The same key twice in a request is a caller error (``ValueError``);
    two held ranges of one key are both reported ("Matched by key"). *groups* names the peer groups
    and templates the range is tied to, ``()`` where there is none.

    *accepted_as*, *enabled* and *ipv4_unicast* are what the range holds itself. ``None``: it holds
    none, and what its groups, the process or the device gives applies (``BgpPeerGroup``).
    *accepted_as* holds the AS numbers a neighbour may have, as a set: the numbers that remain where
    the device also rejects some; or ``PeerAs``, where the range states only that its neighbours are
    internal or external. A range that states "any number" holds ``1`` to ``4294967295``. What the
    device does where neither the range nor its group names a number is in the driver's docstring.
    ``()``: the range holds a filter that accepts none; a family with no form for that refuses it
    per value, unless the range holds it already. A family whose range has no such setting refuses a
    value per value, naming the group's field; ``enabled=True`` and ``ipv4_unicast=False`` follow
    the rules of ``BgpNeighbor``.
    """

    prefix: str
    groups: tuple[PeerGroupKey, ...] = ()
    accepted_as: tuple[AsRange, ...] | PeerAs | None = None  # None = the range names none
    enabled: bool | None = None  # its own; None = it holds none
    ipv4_unicast: bool | None = None  # as enabled


@dataclass
class BgpConfig:
    """Complete BGP configuration, read and written as one record.

    ``enabled`` / ``as_number`` / ``neighbors`` are semantically coupled,
    and most reviewed management planes expose BGP as one object, so the
    surface is one configuration write (idempotent), not per-neighbor CRUD;
    ``Bgp.set_bgp_config`` writes the fields ``get_bgp_config`` reports
    (``docs/archetypes/README.md``, "Read and write reach").
    ``advertised_networks`` lists CIDRs announced to peers; products that
    auto-advertise their overlay subnets and offer no per-network control
    raise unsupported-capability when it is non-empty. On a plane with no form that
    switches BGP off, ``enabled=False`` is refused per value
    (``docs/archetypes/README.md``, "Per-value refusal").

    ``enabled=False`` is a process held and switched off, on every family.
    ``Bgp.get_bgp_config`` reads ``None`` where the device holds no process of the instance
    selected, and ``Bgp.set_bgp_config(None)`` removes one. The instance is an argument of
    both, not a field. The configured BGP router ID is not a field of the record: it is read
    and written by ``Bgp.get_configured_bgp_router_id`` and
    ``Bgp.set_configured_bgp_router_id``. The router ID configured outside any protocol is read
    and written by ``Bgp.get_device_router_id`` and ``Bgp.set_device_router_id``.

    *advertised_networks* is a set, compared by value.

    *advertisement_rules* covers every policy the neighbours of the process export and every such
    statement of the process, whoever wrote it. So does ``advertised_networks``, for a single
    network that an acceptance without a condition announces by itself. The statements of the
    process come first, then the
    policies in the order the configuration first names them, each once, with its rules in its own
    order. Where one has no *match*, the others alone do not tell what is sent. A plain filter on
    one neighbour (a prefix or access list set there without a policy) is not in the list, nor which
    neighbours a rule serves. A read always gives a tuple.
    On a write, ``None`` makes no statement, and the value the read gives changes nothing. Any other
    value is refused per value (``NotSupportedError``): a rule taken away could not be put back
    through this contract.

    *neighbor_ranges* are the ranges the process accepts neighbours from, as a set; a read always
    gives a tuple. On a write, ``None`` makes no statement and keeps what is held
    (``docs/archetypes/README.md``, "``None`` in a request"); a tuple states the whole set, ``()``
    none. A filter of AS numbers that a range needs and the device does not hold is refused per
    value. Where the range's own command creates and removes its group, a new range may name a group
    that is not held, also with *peer_groups* ``None``, and the group goes with its last range. A
    stated *peer_groups* that keeps such a group without a range, or leaves it out beside one, is
    refused per value, naming the range.

    *peer_groups* holds the peer groups of the process, also one without a member, as a set paired
    by key. A read always gives a tuple, ``()`` where there is none or the family has no groups.
    Where the device holds its groups for all processes together, each process reports them all, and
    the driver's docstring says so ("Shared-object scope").

    On a write, ``None`` makes no statement and keeps what is held. A tuple states the whole set: a
    group not held is created, a held one is changed in place, and one left out is removed. The
    write changes what the group gives to every member, range and group that follows it, also those
    the request does not name. A removed group takes with it what no field states. The removal is
    refused per value, naming them, while a neighbour, a range or a group that stays is still in it
    when the rest of the request is written: state the groups those shall have. So no removal
    deletes a neighbour the request keeps. Refused per value too: a value the family cannot hold on
    a group; ``None`` for a setting the group holds, where no documented form takes it away; and
    every group on a family without groups. ``enabled=True`` follows the rule of ``BgpNeighbor`` for
    a family that stores only the "off".

    In one request, a key named twice, and a key that a neighbour, a range or a group names and a
    stated *peer_groups* lacks, are caller errors (``ValueError``). With *peer_groups* ``None``, a
    key the device does not hold is a ``KeyError``. Excepted from both is a key the same object
    holds already: a device can hold the name of a group that does not exist, and the read reports
    it.

    *ipv4_unicast_default* is the switch the process holds for the exchange of IPv4 unicast routes
    where neither a neighbour nor its group states one. A read gives ``True`` or ``False`` on a
    family with the setting, also where it stands at the device's default, and ``None`` on a family
    without it, whose fixed default the driver's docstring names. On a write, ``None`` makes no
    statement. A family without the setting refuses a value per value. Where the switch counts only
    for neighbours made after it, the driver's docstring says so.
    """

    enabled: bool
    as_number: int
    neighbors: list[BgpNeighbor] = field(default_factory=list[BgpNeighbor])
    advertised_networks: list[str] = field(default_factory=list[str])
    # None in a request = no statement: what is held stays. A read always gives a tuple.
    advertisement_rules: tuple[AdvertisementRule, ...] | None = field(default=None, kw_only=True)
    neighbor_ranges: tuple[BgpNeighborRange, ...] | None = field(default=None, kw_only=True)
    peer_groups: tuple[BgpPeerGroup, ...] | None = field(default=None, kw_only=True)
    # a read gives None only on a family without the setting
    ipv4_unicast_default: bool | None = field(default=None, kw_only=True)


class UptimeStart(StrEnum):
    """What started the clock of an ``uptime_seconds`` value.

    ``ESTABLISHED``: the adjacency last reached ``FULL`` (``TWO_WAY`` where that is its
    final state), or the session last reached ``ESTABLISHED`` — the time a test may compare
    against "up for at least N seconds". ``EARLIER``: an earlier stage of the same adjacency
    or session (for example two-way for an OSPF neighbour, or the transport connection a BGP
    session runs on); it is never shorter than the ``ESTABLISHED`` time and restarts
    whenever the adjacency or session is lost. ``UNSTATED``: the family prints an up time
    and its documentation does not say what starts it; a driver reports this rather than
    inferring a start. On ``VpnPeerStatus`` the clock is that of the key-exchange association
    with the peer: ``ESTABLISHED`` where the family's documentation states the time starts at
    that association's establishment, ``UNSTATED`` where it does not state which association
    the time belongs to or what starts it, and ``EARLIER`` is not used.
    """

    ESTABLISHED = "established"
    EARLIER = "earlier"
    UNSTATED = "unstated"


@dataclass
class BgpPeerStatus:
    """Observed status of one BGP neighbor session (read-only).

    ``prefixes_received`` is ``None`` when the product does not report a
    count.

    ``uptime_seconds`` is the up time the family prints for the session: ``None`` while it
    is not established, and where the family prints no such time. ``uptime_start`` says
    what started its clock; with ``UptimeStart.ESTABLISHED`` it is the time since the
    session last reached ``ESTABLISHED``. A family whose column also runs while the
    session is down is reported only for an established session. ``uptime_start`` is set
    exactly when ``uptime_seconds`` is set and is ``None`` together with it; a driver never
    fills ``uptime_seconds`` without it, never derives the time, and reports
    ``UptimeStart.ESTABLISHED`` only where the family's documentation states that start. A
    comparison of two reads of the same peer for "was it lost in between" holds for
    ``ESTABLISHED`` and ``EARLIER``; for ``UNSTATED`` it rests on the family restarting
    that clock on a loss, which the documentation does not state.

    ``admin_stopped`` is ``True`` where the family reports the session stopped by configuration (the
    neighbour shut down), and ``False`` where it reports that it is not. The driver fills it from
    the device's operational report for the session (a state word or a flag), never from a
    configured setting and never from the FSM state (``docs/archetypes/README.md``, "Nothing
    derived"). A test that needs "shut, not failing" requires ``state is IDLE`` and ``admin_stopped
    is True``. The neighbour's own administrative setting is ``BgpNeighbor.enabled``; neither is
    read from the other.

    *remote_as* is the number the device reports for the session, ``None`` where its report gives
    none. The configured number is ``BgpNeighbor.remote_as``, or the group's; neither is read from
    the other.

    *admin_stopped* is ``None`` where the report gives no value for this session: the family does
    not publish it, or the report leaves the neighbour out.
    """

    peer_ip: str
    remote_as: int | None  # as reported; None = the report gives none
    state: BgpSessionState
    prefixes_received: int | None = None
    uptime_seconds: int | None = None  # seconds on the clock uptime_start names
    uptime_start: UptimeStart | None = None
    admin_stopped: bool | None = None  # None = not published, or the report omits it
