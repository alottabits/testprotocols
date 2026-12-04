"""Managed-router scope completion (proposal 2026-12-04, P1 to P20)."""

from __future__ import annotations

import dataclasses
import inspect

from _helpers import assert_str_value, protocol_attrs

M = dataclasses.MISSING


def _fields(cls: type) -> list[tuple[str, str, object]]:
    return [(f.name, str(f.type), f.default) for f in dataclasses.fields(cls)]


def _frozen(cls: type) -> bool:
    return bool(cls.__dataclass_params__.frozen)  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def test_p1_outbound_nat_rule() -> None:
    from testprotocols.models import OutboundNatRule
    from testprotocols.models.router import OutboundNatRule as home

    assert OutboundNatRule is home and _frozen(home)
    assert _fields(home) == [
        ("uplink", "str", M),
        ("source_cidrs", "tuple[str, ...]", ()),
        ("translated_address", "str | None", None),
    ]


def test_p2_nat_translation() -> None:
    from testprotocols.models.router import NatTranslation

    assert _frozen(NatTranslation)
    assert _fields(NatTranslation) == [
        ("protocol", "RuleProtocol | None", M),
        ("inside_address", "str", M),
        ("inside_port", "int | None", M),
        ("translated_address", "str", M),
        ("translated_port", "int | None", M),
        ("destination_address", "str | None", M),
        ("destination_port", "int | None", M),
    ]


def test_p1_p2_members_and_the_one_writer_sentence() -> None:
    from testprotocols.firewall_zones import FirewallZones
    from testprotocols.nat_rules import NatRules

    assert protocol_attrs(NatRules) == {
        "set_one_to_one_rules",
        "get_one_to_one_rules",
        "set_one_to_many_rules",
        "get_one_to_many_rules",
        "set_port_forwarding_rules",
        "get_port_forwarding_rules",
        "set_outbound_rules",
        "get_outbound_rules",
        "get_translations",
    }
    assert "refuses ``masquerade=True`` per value" in _doc(NatRules.set_outbound_rules)
    zone = _doc(FirewallZones.set_zone_defaults)
    assert "``NatRules``" in zone and "refuses ``masquerade=True`` per value" in zone
    table = _doc(NatRules.get_translations)
    assert "``RuleProtocol.ANY`` is never reported" in table
    assert "whichever side opened the flow" in table


def test_p3_ospf_neighbours() -> None:
    from testprotocols.models import OspfNeighborState as reexported_state
    from testprotocols.models import OspfNeighborStatus as reexported_status
    from testprotocols.models.switch_routing import OspfNeighborState as S
    from testprotocols.models.switch_routing import OspfNeighborStatus
    from testprotocols.ospf import Ospf

    assert reexported_state is S and reexported_status is OspfNeighborStatus
    assert [m.name for m in S] == [
        "DOWN",
        "ATTEMPT",
        "INIT",
        "TWO_WAY",
        "EXSTART",
        "EXCHANGE",
        "LOADING",
        "FULL",
        "UNKNOWN",
    ]
    for m in S:
        assert_str_value(m, m.name.lower())
    assert _frozen(OspfNeighborStatus) and _fields(OspfNeighborStatus) == [
        ("router_id", "str", M),
        ("address", "str | None", M),
        ("interface", "str | None", M),
        ("state", "OspfNeighborState", M),
        ("uptime_seconds", "int | None", M),
    ]
    assert protocol_attrs(Ospf) == {"set_ospf_config", "get_ospf_config", "get_ospf_neighbors"}
    doc = _doc(Ospf.get_ospf_neighbors)
    assert "reports the state alone" in doc and "``None`` while it is not established" in doc
    assert "designated-router role" in doc
    assert "reached ``FULL``, or ``TWO_WAY`` where that is its final state" in doc
    assert "and where the family prints no such time" in doc
    assert "``address`` and ``interface`` are each ``None`` where the family does not" in doc
    assert "A family with no neighbour read refuses the member" in doc
    state = _doc(S)
    assert "RFC 2328" in state and "a printed state that maps to none" in state


def test_p4_bgp_uptime() -> None:
    from testprotocols.models.sdwan_appliance import BgpPeerStatus, BgpSessionState

    assert _fields(BgpPeerStatus)[-1] == ("uptime_seconds", "int | None", None)
    assert _fields(BgpPeerStatus)[-2][0] == "prefixes_received"
    assert BgpPeerStatus("192.0.2.1", 64512, BgpSessionState.ESTABLISHED).uptime_seconds is None
    doc = _doc(BgpPeerStatus)
    assert "``None`` while it is not established" in doc
    assert "since the session last reached ``ESTABLISHED``" in doc
    assert "and where the family prints no such time" in doc
    assert "reported only for an established session" in doc


def test_p5_ping_inputs() -> None:
    from testprotocols.network_probe import NetworkProbe

    p = inspect.signature(NetworkProbe.icmp_can_reach).parameters
    assert list(p) == ["self", "host", "count", "timeout", "size", "source", "vrf", "dont_fragment"]
    assert all(
        p[n].kind is inspect.Parameter.KEYWORD_ONLY
        for n in ("size", "source", "vrf", "dont_fragment")
    )
    assert all(
        p[n].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD for n in ("host", "count", "timeout")
    )
    defaults = [
        p[n].default for n in ("count", "timeout", "size", "source", "vrf", "dont_fragment")
    ]
    assert defaults == [1, 5, None, None, None, False]

    class Released:
        def tcp_can_connect(self, host: str, port: int, timeout: int = 5) -> bool:
            return True

        def icmp_can_reach(self, host: str, count: int = 1, timeout: int = 5) -> bool:
            return True

        def udp_can_reach(self, host: str, port: int, timeout: int = 5) -> bool:
            return True

    assert isinstance(Released(), NetworkProbe)  # a released driver still passes isinstance
    doc = _doc(NetworkProbe.icmp_can_reach)
    # The released first paragraph stays.
    assert "Returns ``True`` if at least one of *count* echo requests is answered" in doc
    for phrase in (
        "the length of the IP packet",
        "header included",
        "``size`` has one meaning",
        "marks the conversion ``inferred:`` where the vendor does not state",
        "A family whose reference states the size two ways refuses ``size``",
        "a source address the device holds, in address form only",
        "it never selects the egress interface",
        "passes that interface's address from ``RoutedInterfaces.get_interface``",
        "the routing instance the echo is sent in",
        "in the vocabulary of ``RouteEntry.vrf``",
        "``None`` leaves each to the family's default",
        "refuses per value",
        "a ``size`` it cannot convert exactly",
        "a non-``None`` ``vrf`` where it has no instance option",
        "``dont_fragment=True`` where it has no such option",
        "``NotSupportedError``",
    ):
        assert phrase in doc, phrase
