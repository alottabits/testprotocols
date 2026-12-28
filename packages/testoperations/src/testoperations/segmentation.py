"""Spoke-to-spoke segmentation operations — role selection + VPN-firewall deny.

Pure, assertion-free helpers for a spoke-to-spoke segmentation test:

* :func:`select_roles` resolves the three roles the test needs — a *source*
  spoke of a requested appliance model, and a *destination* and *control* drawn
  **deterministically** from the remaining spokes in the same overlay domain
  (so all three share a hub and can peer). Nothing is tied to a specific spoke;
  the caller builds the candidate list from discovery and acts on the result.
* :func:`build_deny_rule` constructs the directional VPN-firewall ``L3Rule`` for
  a given rule *shape* (host ``/32`` vs subnet scope, and protocol), with the blocking
  form (``DENY`` or ``REJECT``) and the logging level the caller names.
* :func:`find_matching_deny` locates that rule in a read of the effective policy.
* :func:`derive_decoy_target` derives a provably-inert ("decoy") deny target
  from a reserved documentation range, with a fail-closed non-collision check
  against the in-use CIDRs the caller supplies.

The module imports only testprotocols models — no devices, no vendor SDKs.
"""

from __future__ import annotations

import ipaddress
import warnings
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import cast, overload, override

from testprotocols._compat import deprecated
from testprotocols.models import L3Rule, PortRange, RuleAction, RuleProtocol, TrafficLogging

from testoperations._compat import coerce_enum
from testoperations.pairs import (
    l3_rule_dst_cidrs,
    l3_rule_dst_ports,
    l3_rule_src_cidrs,
    l3_rule_src_ports,
)


class DenyScope(StrEnum):
    """How wide a deny rule built by :func:`build_deny_rule` matches."""

    HOST = "host"
    SUBNET = "subnet"


@dataclass(frozen=True, init=False)
class SpokeCandidate:
    """A spoke eligible to play a role in the test.

    *name* is the spoke's network identity, *model* its appliance model (joined from
    inventory), *hub* the overlay hub it homes to (the domain key: two spokes can peer only if
    they share a hub), and *subnet* its advertised overlay subnet.

    During the period the record keeps its released field, ``mx_model``, declared in the same
    position with the same type, so ``dataclasses.fields``, ``asdict``, ``repr``, equality,
    hashing and a ``dataclasses.replace`` that names the released field keep their released
    behaviour; ``model`` is a read-only property returning its value. The constructor takes
    ``model`` or the released keyword, exactly one (``ValueError`` naming both otherwise); a
    positional call is unchanged. The released keyword is marked for type checkers only and
    never warns at run time, since ``dataclasses.replace`` passes it on every call; for the same
    reason ``dataclasses.replace(c, model=...)`` raises ``ValueError`` during the period, and a
    caller replaces through the released field until the removal. At the removal ``model``
    becomes the field, in the same position, and the released name goes.

    Deprecated: use ``model``. Removal not before the first release 6 months after the release
    that deprecates it.
    """

    name: str
    mx_model: str  # declared as released: same position, same type
    hub: str
    subnet: str

    @overload
    def __init__(self, name: str, model: str, hub: str, subnet: str) -> None: ...
    @overload
    @deprecated("use model", category=None)  # type checkers only
    def __init__(self, name: str, *, mx_model: str, hub: str, subnet: str) -> None: ...
    def __init__(
        self,
        name: str,
        model: str | None = None,
        hub: str | None = None,
        subnet: str | None = None,
        *,
        mx_model: str | None = None,
    ) -> None:
        if (model is None) == (mx_model is None):
            raise ValueError("SpokeCandidate: pass model or mx_model, exactly one")
        if hub is None or subnet is None:
            raise TypeError("SpokeCandidate: hub and subnet are required")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "mx_model", model if model is not None else mx_model)
        object.__setattr__(self, "hub", hub)
        object.__setattr__(self, "subnet", subnet)

    @property
    def model(self) -> str:
        """The spoke's appliance model: the released field's value (read-only)."""
        return self.mx_model


@dataclass(frozen=True)
class RoleAssignment:
    """The resolved source / destination / control spokes for one scenario."""

    source: SpokeCandidate
    destination: SpokeCandidate
    control: SpokeCandidate


class NoEligibleSelectionError(Exception):
    """The discovered topology cannot satisfy the requested role selection."""


def select_roles(
    candidates: Sequence[SpokeCandidate],
    source_model: str | None = None,
    *,
    source_mx_model: str | None = None,
) -> RoleAssignment:
    """Resolve (source, destination, control) over *candidates*.

    The source is the first spoke (ordered by name, for determinism) whose ``model`` equals
    *source_model*; the destination and control are the next two spokes (by name) sharing the
    source's hub. Raises :class:`NoEligibleSelectionError` when no spoke of the model exists, or
    when fewer than two further same-domain spokes are available.

    *source_model* keeps the released parameter's position, so a positional call is unchanged.
    During the period the released keyword, ``source_mx_model``, is kept, keyword-only: exactly
    one of the two is given (``ValueError`` otherwise), and the released keyword warns
    (``DeprecationWarning``, attributed to the caller's line). At the removal *source_model* is
    required and the released keyword goes.

    Deprecated: use ``source_model``. Removal not before the first release 6 months after the
    release that deprecates it.
    """
    if (source_model is None) == (source_mx_model is None):
        raise ValueError("select_roles: pass source_model or source_mx_model, exactly one")
    if source_mx_model is not None:
        warnings.warn(
            "select_roles(source_mx_model) is deprecated; pass source_model",
            DeprecationWarning,
            stacklevel=2,
        )
        source_model = source_mx_model
    ordered = sorted(candidates, key=lambda c: c.name)

    source = next((c for c in ordered if c.model == source_model), None)
    if source is None:
        available = sorted({c.model for c in ordered})
        raise NoEligibleSelectionError(
            f"no spoke with appliance model {source_model!r}; available models: {available}"
        )

    peers = [c for c in ordered if c is not source and c.hub == source.hub]
    if len(peers) < 2:
        raise NoEligibleSelectionError(
            f"need 2 further reachable spokes sharing hub {source.hub!r} for the "
            f"destination and control roles, found {len(peers)}: "
            f"{[p.name for p in peers]}"
        )

    return RoleAssignment(source=source, destination=peers[0], control=peers[1])


class _Omitted:
    """The private sentinel the two operations below detect an omitted *action* with."""

    @override
    def __repr__(self) -> str:
        return "<omitted>"


# Typed as the keyword's own type, so the public signature reads ``action: RuleAction``; the
# operations compare by identity and never pass it on.
_ACTION_OMITTED: RuleAction = cast("RuleAction", _Omitted())


def _blocking(action: RuleAction, op: str) -> RuleAction:
    """The blocking form the caller named, ``DENY`` (with a warning) where it named none."""
    if action is _ACTION_OMITTED:
        warnings.warn(
            f"{op}() without action is deprecated; pass action", DeprecationWarning, stacklevel=3
        )
        return RuleAction.DENY
    if action not in (RuleAction.DENY, RuleAction.REJECT):
        raise ValueError(
            f"{op}: action must be RuleAction.DENY or RuleAction.REJECT, not {action!r}"
        )
    return action


def _as_tuple(cidr: str) -> tuple[str, ...]:
    """The tuple form of one released address text (``"any"`` is any address)."""
    return () if cidr == "any" else (cidr,)


def build_deny_rule(
    *,
    scope: DenyScope | str,
    proto: RuleProtocol | str,
    source_subnet: str,
    source_host: str,
    dest_subnet: str,
    dest_host: str,
    comment: str = "",
    syslog_enabled: bool | None = None,
    traffic_logging: TrafficLogging | None = None,
    action: RuleAction = _ACTION_OMITTED,
) -> L3Rule:
    """Build the directional source->destination blocking rule for a rule shape.

    *scope* is a :class:`DenyScope` and selects the match width: ``HOST`` denies a
    single ``/32`` host pair (built from *source_host* / *dest_host*); ``SUBNET``
    denies the whole *source_subnet* -> *dest_subnet*. *proto* is a
    ``RuleProtocol``. A plain string naming a member (``"host"``, ``"icmp"``) is
    deprecated: it warns and is converted; any other string raises ``ValueError``
    listing the legal values. The rule matches every port and fills both port
    forms (the released text ``"any"`` and the empty tuple) and both address forms (the
    released text and the tuple), so a driver reading either form sees the same rule.

    *action* takes ``RuleAction.DENY`` or ``RuleAction.REJECT`` (``ALLOW`` is a caller error,
    ``ValueError``), so the caller names the blocking form its family holds; it is typed
    ``RuleAction``, the type of ``L3Rule.action`` it fills. Omitted, it is ``DENY``, which
    builds the released rule, and the call warns (``DeprecationWarning``, at the caller), since
    *action* becomes required at the end of the period.

    The logging comes from the caller: *traffic_logging* when given; else *syslog_enabled* when
    given, which warns and gives ``TrafficLogging.ALL`` for ``True`` and ``TrafficLogging.OFF``
    for ``False``; with neither, ``ALL``, as the released default ``True`` built, and the call
    warns, since *traffic_logging* becomes required; both given raise ``ValueError``. The rule
    carries both forms (``syslog_enabled`` is ``traffic_logging is not OFF``), so a driver not
    yet updated reads the released field.

    The operation reads no tagged value (it builds a rule, nothing is read), and *action* and
    the logging are the caller's and pass into the rule unchanged.

    Deprecated: *syslog_enabled*, and the call with neither logging keyword; pass
    *traffic_logging*. Deprecated: the call without *action*; pass it. At removal
    *traffic_logging* and *action* are required and *syslog_enabled* goes. Removal not before
    the first release 6 months after the release that deprecates it.
    """
    width = coerce_enum(DenyScope, scope, what="scope")
    protocol = coerce_enum(RuleProtocol, proto, what="proto")
    if syslog_enabled is not None and traffic_logging is not None:
        raise ValueError("build_deny_rule: pass traffic_logging or syslog_enabled, not both")
    blocking = _blocking(action, "build_deny_rule")
    if traffic_logging is not None:
        level = traffic_logging
    elif syslog_enabled is not None:
        warnings.warn(
            "build_deny_rule(syslog_enabled) is deprecated; pass traffic_logging",
            DeprecationWarning,
            stacklevel=2,
        )
        level = TrafficLogging.ALL if syslog_enabled else TrafficLogging.OFF
    else:
        warnings.warn(
            "build_deny_rule() without traffic_logging is deprecated; pass traffic_logging",
            DeprecationWarning,
            stacklevel=2,
        )
        level = TrafficLogging.ALL
    if width is DenyScope.HOST:
        src_cidr, dst_cidr = f"{source_host}/32", f"{dest_host}/32"
    else:
        src_cidr, dst_cidr = source_subnet, dest_subnet

    return L3Rule(
        action=blocking,
        protocol=protocol,
        src_cidr=src_cidr,
        src_port="any",
        dst_cidr=dst_cidr,
        dst_port="any",
        comment=comment,
        syslog_enabled=level is not TrafficLogging.OFF,
        src_ports=(),
        dst_ports=(),
        traffic_logging=level,
        src_cidrs=_as_tuple(src_cidr),
        dst_cidrs=_as_tuple(dst_cidr),
    )


def _by_value(cidr: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network | str:
    """The prefix, so that two spellings of one compare equal; other text as it is."""
    try:
        return ipaddress.ip_network(cidr)
    except ValueError:
        return cidr


def _covers(cidrs: tuple[str, ...], asked: str) -> bool:
    """Whether a side that holds *cidrs* names *asked*; ``"any"`` asks for the unrestricted side."""
    if asked == "any":
        return cidrs == ()
    return _by_value(asked) in {_by_value(cidr) for cidr in cidrs}


_LAST_PORT = 65535


def _every_port(ports: tuple[PortRange, ...]) -> bool:
    """Whether a side that holds *ports* is unrestricted: ``()``, or ranges that cover them all."""
    if ports == ():
        return True
    reached = 0
    for held in sorted(ports, key=lambda held: held.first):
        if held.first > reached + 1:
            return False
        reached = max(reached, held.last)
    return reached >= _LAST_PORT


def _blocks_port(rule: L3Rule, dst_port: int | None) -> bool:
    """Whether *rule*'s ports block *dst_port* from every source port; ``None`` asks for all."""
    if not _every_port(l3_rule_src_ports(rule)):
        return False
    ports = l3_rule_dst_ports(rule)
    if _every_port(ports):
        return True
    return dst_port is not None and any(held.first <= dst_port <= held.last for held in ports)


def find_matching_deny(
    rules: Sequence[L3Rule],
    *,
    protocol: RuleProtocol,
    src_cidr: str,
    dst_cidr: str,
    dst_port: int | None = None,
    action: RuleAction = _ACTION_OMITTED,
) -> L3Rule | None:
    """Return the first rule matching *protocol*, *src_cidr*, *dst_cidr* and *dst_port* whose
    action equals *action*, or ``None``.

    Used to confirm an applied blocking rule is present in a read of the effective policy.
    *action* takes ``RuleAction.DENY`` or ``RuleAction.REJECT`` (``ALLOW`` is a caller error,
    ``ValueError``) and is compared exactly: a ``REJECT`` rule is not found for ``DENY``, nor
    the reverse. A rule whose ``enabled`` is ``False`` is not a match: it is held and matches
    nothing. A rule with several addresses on a side matches where *src_cidr* and *dst_cidr* are
    each among them: it blocks that pair as well. The addresses compare by value, as
    ``testoperations.pairs.l3_rule_src_cidrs`` and ``l3_rule_dst_cidrs`` read them, and ``"any"``
    asks for the side with no address. A rule whose ``unreported_matches`` is not empty is
    skipped, since it blocks a part of the traffic only.

    *dst_port* is the destination port whose block is asked for. With *dst_port* ``None``, only a
    rule that blocks every port is a match; a rule for some ports is skipped. With a port given, a
    rule that blocks that port or every port is a match. A rule limited by its source port is never
    a match: the same traffic from another source port passes it. Each rule is judged alone, so two
    rules that block every port only together are not found. The ports are read with
    ``testoperations.pairs.l3_rule_src_ports`` and ``l3_rule_dst_ports``, whose ``ValueError`` on a
    malformed port text passes through for a rule whose other conditions match; ranges that together
    cover 1 to 65535 are every port.
    *dst_port* requires *protocol* ``TCP`` or ``UDP`` and a port number from 1 to 65535
    (``ValueError`` otherwise).

    *action* omitted, it is ``DENY``, which finds the released rule, and the call warns
    (``DeprecationWarning``, at the caller), since *action* becomes required at the end of the
    period.

    Deprecated: the call without *action*; pass it. At removal *action* is required. Removal
    not before the first release 6 months after the release that deprecates it.
    """
    blocking = _blocking(action, "find_matching_deny")
    if dst_port is not None:
        if protocol not in (RuleProtocol.TCP, RuleProtocol.UDP):
            raise ValueError(
                f"find_matching_deny: dst_port requires protocol TCP or UDP, not {protocol!r}"
            )
        if type(dst_port) is not int or not 1 <= dst_port <= _LAST_PORT:
            raise ValueError(f"find_matching_deny: dst_port {dst_port!r} is no port 1-{_LAST_PORT}")
    for rule in rules:
        if (
            rule.enabled
            and not rule.unreported_matches
            and rule.action == blocking
            and rule.protocol == protocol
            and _covers(l3_rule_src_cidrs(rule), src_cidr)
            and _covers(l3_rule_dst_cidrs(rule), dst_cidr)
            and _blocks_port(rule, dst_port)
        ):
            return rule
    return None


# RFC 5737 TEST-NET-2 — reserved for documentation, never routable in a
# production overlay by assignment: a deny scoped to it can never become a
# real block, including when a failed run leaks it. A single fixed range,
# hard fail-closed on occupancy (an occupied documentation range warrants a
# human decision, not a silent fallback; a candidate-list evolution across
# the documentation ranges is the recorded alternative if a consumer needs
# one).
DECOY_RANGE = "198.51.100.0/24"


@dataclass(frozen=True)
class DecoyDerivation:
    """A derived decoy deny-target plus its non-collision check result."""

    subnet: str  # the decoy range (subnet-scoped rules)
    host: str  # its first host address /32 (host-scoped rules)
    collisions: tuple[str, ...]  # in-use CIDRs overlapping the range; empty = safe


def derive_decoy_target(in_use: Iterable[str]) -> DecoyDerivation:
    """Derive a provably-inert deny-target and check it against *in_use* CIDRs.

    An org-wide firewall rule set demands an org-wide safety fact: a deny
    scoped to the decoy must overlap nothing in use anywhere, so the caller
    feeds every live-advertised and selected subnet it can see and judges the
    returned ``collisions`` (fail-closed on any hit). Deterministic by
    construction (a fixed reserved range). Overlap is judged with
    ``ipaddress`` network overlap — containment either way counts, not just
    equality. Mixed address families: *in_use* entries of another address
    family than the decoy are skipped, never compared — they cannot collide,
    and a cross-family comparison raises ``TypeError``. Skipping is strictly
    scoped to *valid* other-family networks: a malformed entry raises
    (``ValueError`` from ``ipaddress``), never skipped — the check must not
    go fail-open. Assertion-free: returns facts; pass/fail lives with the
    caller.
    """
    decoy = ipaddress.IPv4Network(DECOY_RANGE)
    collisions: dict[str, None] = {}  # insertion-ordered de-dup
    for raw in in_use:
        net = ipaddress.ip_network(str(raw).strip(), strict=False)
        if isinstance(net, ipaddress.IPv6Network):
            continue  # valid other-family: cannot collide with the v4 decoy
        if net.overlaps(decoy):
            collisions.setdefault(str(net), None)
    return DecoyDerivation(
        subnet=str(decoy),
        host=f"{decoy[1]}/32",
        collisions=tuple(collisions),
    )
