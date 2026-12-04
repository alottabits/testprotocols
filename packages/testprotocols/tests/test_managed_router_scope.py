"""Managed-router scope completion (proposal 2026-12-04, P1 to P20)."""

from __future__ import annotations

import dataclasses
import inspect

from _helpers import protocol_attrs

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
