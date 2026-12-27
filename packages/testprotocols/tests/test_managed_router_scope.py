"""Managed-router scope completion (proposal 2026-12-04, P1 to P20)."""

from __future__ import annotations

import dataclasses
import importlib
import inspect

from _helpers import assert_str_value, protocol_attrs, protocol_mro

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
        ("enabled", "bool", True),  # own state per object, P12
        ("unreported_matches", "tuple[str, ...]", ()),  # driver rules, P4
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


def test_p1_p2_members_and_the_shared_translation_sentence() -> None:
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
        "get_uplink_translation",
        "set_uplink_translation",
        "get_translations",
        "get_nat_interface_marks",
        "set_nat_interface_marks",
        "get_one_to_one_uplink_states",
        "set_one_to_one_uplink_enabled",
    }
    zone = _doc(FirewallZones.set_zone_defaults)
    assert "``NatRules``" in zone
    # driver rules, P5: both members are sent, and the driver states the shared place.
    for doc in (
        _doc(NatRules.set_outbound_rules),
        _doc(NatRules.set_uplink_translation),
        zone,
    ):
        assert "one writer per device" not in doc
        assert "refuses ``masquerade=True``" not in doc
        assert "both reads agree afterwards" in doc
        assert '"Shared-object scope"' in doc
    table = _doc(NatRules.get_translations)
    assert "``RuleProtocol.ANY`` is never reported" in table
    assert "whichever side opened the flow" in table


def test_p1_p2_outbound_meaning_sentences() -> None:
    from testprotocols import nat_rules
    from testprotocols.models.router import OutboundNatRule
    from testprotocols.nat_rules import NatRules

    record = _doc(OutboundNatRule)
    assert "the empty tuple meaning every inside source" in record
    assert "``None`` meaning the uplink's own address" in record
    doc = _doc(NatRules.set_outbound_rules)
    for phrase in (
        "``None`` meaning the uplink's own",
        "Traffic from a source outside a non-empty ``source_cidrs`` is not translated by the rule",
        "A family refuses per value a non-empty ``source_cidrs`` it cannot narrow to",
        "or a ``None`` ``translated_address`` where it cannot use the uplink's own address",
        "A family with no source NAT on its plane refuses both members",
    ):
        assert phrase in doc, phrase
    for text in (_doc(nat_rules).split(".")[0], _doc(NatRules)):
        assert "outbound source NAT" in text, text
        assert "translation" in text, text


def test_p1_uplink_translation_record() -> None:
    from testprotocols.models import UplinkTranslation
    from testprotocols.models.router import UplinkTranslation as home

    assert UplinkTranslation is home and _frozen(home)
    assert _fields(home) == [("uplink", "str", M), ("state", "UplinkTranslationState | None", M)]
    lines = (inspect.getdoc(home) or "").splitlines()
    assert any(line.startswith("*uplink* ") for line in lines)
    assert any(line.startswith("*state* ") for line in lines)


def test_p1_uplink_translation_state() -> None:
    from testprotocols.models import UplinkTranslationState as exported
    from testprotocols.models.router import UplinkTranslation, UplinkTranslationState
    from testprotocols.nat_rules import NatRules

    # Maintainer decision 2026-12-05: an uplink's translation is a three-way value.
    assert exported is UplinkTranslationState
    assert [(m.name, m.value) for m in UplinkTranslationState] == [
        ("OWN_ADDRESS", "own_address"),
        ("UNTRANSLATED", "untranslated"),
        ("OTHER", "other"),
        ("UNKNOWN", "unknown"),
    ]
    for m in UplinkTranslationState:
        assert_str_value(m, m.value)
    enum_doc = _doc(UplinkTranslationState)
    for phrase in (
        "``OWN_ADDRESS``: traffic leaving by the uplink is translated to the uplink's own address",
        "``UNTRANSLATED``: it leaves untranslated",
        "``OTHER``: it is translated another way (to a pool or another address)",
        "``UNKNOWN``: the device printed a translation word the driver does not recognise; it is"
        " reported, never raised and never mapped to another state.",
    ):
        assert phrase in enum_doc, phrase
    none = (
        "``None`` has one meaning: the device does not publish the translation state of this"
        " uplink."
    )
    assert none in _doc(UplinkTranslation)
    # Maintainer decision 2026-12-06 (PR #115 review note N2): an unrecognised word is UNKNOWN.
    assert "the read raises for it" not in _doc(UplinkTranslation)
    read = _doc(NatRules.get_uplink_translation)
    for phrase in (
        none,
        "Every uplink the device holds is listed, each with its state: an uplink whose state is"
        " ``OTHER``, ``UNKNOWN`` or ``None`` does not make the read raise and is never left out.",
    ):
        assert phrase in read, phrase
    assert "raises rather than being left out" not in read
    write = _doc(NatRules.set_uplink_translation)
    for phrase in (
        "``enabled=True`` sets ``UplinkTranslationState.OWN_ADDRESS``; ``enabled=False`` sets"
        " ``UplinkTranslationState.UNTRANSLATED``.",
        "An uplink whose state is ``OTHER``, ``UNKNOWN`` or ``None`` is refused per value"
        " (``NotSupportedError``) before any write, naming the state: the member cannot restore"
        " what it would replace, and cannot confirm a write it cannot read.",
    ):
        assert phrase in write, phrase


def test_p1_uplink_translation_signatures() -> None:
    from testprotocols.nat_rules import NatRules

    sig = {
        name: str(inspect.signature(getattr(NatRules, name)))
        for name in (
            "get_uplink_translation",
            "set_uplink_translation",
            "set_outbound_rules",
            "get_outbound_rules",
        )
    }
    assert sig == {
        "get_uplink_translation": "(self) -> 'list[UplinkTranslation]'",
        "set_uplink_translation": "(self, uplink: 'str', enabled: 'bool') -> 'None'",
        "set_outbound_rules": "(self, rules: 'list[OutboundNatRule]') -> 'None'",
        "get_outbound_rules": "(self) -> 'list[OutboundNatRule]'",
    }


def test_p1_one_meaning_per_member() -> None:
    from testprotocols.nat_rules import NatRules

    table = "A device whose outbound source translation is a table of rules refuses both members"
    per_uplink = (
        "A device whose outbound source translation is a setting of each uplink refuses both "
        "members"
    )
    for name, refusal, sibling in (
        ("get_uplink_translation", table, "``set_uplink_translation``"),
        ("set_uplink_translation", table, "``get_uplink_translation``"),
        ("set_outbound_rules", per_uplink, "``get_outbound_rules``"),
        ("get_outbound_rules", per_uplink, "``set_outbound_rules``"),
    ):
        doc = _doc(getattr(NatRules, name))
        assert f"{refusal}, this one and {sibling}, with ``NotSupportedError``" in doc, name
    read = _doc(NatRules.get_uplink_translation)
    assert "Every uplink the device holds is listed" in read
    assert "a default the device holds included" in read
    write = _doc(NatRules.set_uplink_translation)
    for phrase in (
        "no other uplink changes",
        "Raises ``KeyError`` for an uplink the device does not hold",
        "refuses ``enabled=False`` per value",
        "Writing the state the uplink already reports sends no write",
    ):
        assert phrase in write, phrase
    for name in ("set_outbound_rules", "get_outbound_rules"):
        doc = _doc(getattr(NatRules, name))
        assert "holds no rule, not that nothing is translated" in doc, name
        assert "neither listed nor changed" in doc, name
        # The two-reading wording of the earlier text is gone: the per-uplink device appears
        # only in the refusal sentence.
        assert "rather than a table" not in doc, name
        assert doc.count("setting of each uplink") == 1, name
        assert "translates by default reads as a rule" not in doc, name
        # Maintainer decision 2026-12-05 (review I1): ownership rests on a mark, not authorship.
        for phrase in (
            "The list is the rules this member manages, the rules that carry the driver's name"
            " mark: a name the driver gives every rule it creates, stated by the driver.",
            "A rule without the mark is neither listed nor changed, whoever created it, and a"
            " rule with the mark is this member's, whoever created it",
            '(``docs/archetypes/README.md``, "Read and write reach")',
        ):
            assert phrase in doc, (name, phrase)
        assert "did not write" not in doc, name


def test_access_lists_ownership_by_mark() -> None:
    import importlib

    from testprotocols.access_lists import AccessLists

    # Maintainer decision 2026-12-05 (review I1): ownership rests on a mark, not authorship.
    for doc in (
        _doc(importlib.import_module("testprotocols.access_lists")),
        _doc(AccessLists.set_acl),
    ):
        assert "did not write" not in doc and "it wrote" not in doc
        for phrase in (
            "the objects that carry the driver's name mark (a name the driver gives every object"
            " it creates, stated by the driver) are deleted, whoever created them; an object"
            " without the mark stays, whoever created it",
            '(``docs/archetypes/README.md``, "Read and write reach")',
        ):
            assert phrase in doc, phrase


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
        ("uptime_start", "UptimeStart | None", None),
    ]
    assert protocol_attrs(Ospf) == {
        "set_ospf_config",
        "get_ospf_config",
        "get_ospf_neighbors",
        "get_ospf_router_id",  # reversible writes P7
        "list_ospf_processes",  # routing processes P1
    }
    doc = _doc(Ospf.get_ospf_neighbors)
    assert "reports the state alone" in doc and "``None`` while it is not established" in doc
    assert "designated-router role" in doc
    assert "reached ``FULL``, or ``TWO_WAY`` where that is its final state" in doc
    assert "and where the family prints no such time" in doc
    assert "``address`` and ``interface`` are each ``None`` where the family does not" in doc
    assert "A family with no neighbour read refuses the member" in doc
    state = _doc(S)
    assert "RFC 2328" in state and "a printed state that maps to none" in state
    record = _doc(OspfNeighborStatus)
    assert "*state* is the neighbour state alone, without a designated-router role" in record
    assert "*uptime_seconds* is ``None`` while the adjacency is not established" in record
    assert "and where the family prints no such time" in record
    assert "*address* and *interface* are each ``None`` where the family does not print" in record


def test_p4_bgp_uptime() -> None:
    from testprotocols.models.sdwan_appliance import BgpPeerStatus, BgpSessionState

    # UM-P8 adds admin_stopped after them
    assert _fields(BgpPeerStatus)[-3:-1] == [
        ("uptime_seconds", "int | None", None),
        ("uptime_start", "UptimeStart | None", None),
    ]
    assert _fields(BgpPeerStatus)[-4][0] == "prefixes_received"
    peer = BgpPeerStatus("192.0.2.1", 64512, BgpSessionState.ESTABLISHED)
    assert (peer.uptime_seconds, peer.uptime_start) == (None, None)
    doc = _doc(BgpPeerStatus)
    assert "``None`` while it is not established" in doc
    assert "since the session last reached ``ESTABLISHED``" in doc
    assert "and where the family prints no such time" in doc
    assert "reported only for an established session" in doc


def test_p3_p4_uptime_start() -> None:
    from testprotocols.models import UptimeStart as reexported
    from testprotocols.models.sdwan_appliance import UptimeStart
    from testprotocols.models.switch_routing import UptimeStart as via_switch_routing

    assert reexported is UptimeStart and via_switch_routing is UptimeStart
    assert [m.name for m in UptimeStart] == ["ESTABLISHED", "EARLIER", "UNSTATED"]
    for m in UptimeStart:
        assert_str_value(m, m.name.lower())
    doc = _doc(UptimeStart)
    assert "What started the clock of an ``uptime_seconds`` value" in doc
    assert "``ESTABLISHED``: the adjacency last reached ``FULL`` (``TWO_WAY`` where that is" in doc
    assert "or the session last reached ``ESTABLISHED``" in doc
    assert 'compare against "up for at least N seconds"' in doc
    assert "``EARLIER``: an earlier stage of the same adjacency or session" in doc
    assert "never shorter than the ``ESTABLISHED`` time" in doc
    assert "restarts whenever the adjacency or session is lost" in doc
    assert "``UNSTATED``: the family prints an up time" in doc
    assert "its documentation does not say what starts it" in doc
    assert "reports this rather than inferring a start" in doc


def test_p3_p4_uptime_start_rule_on_both_records() -> None:
    from testprotocols.models.sdwan_appliance import BgpPeerStatus
    from testprotocols.models.switch_routing import OspfNeighborStatus
    from testprotocols.ospf import Ospf

    # Each record keeps its own field markup: emphasis on the OSPF record, literal on BGP.
    for record, mark in ((OspfNeighborStatus, "*"), (BgpPeerStatus, "``")):
        doc = _doc(record)
        name = record.__name__
        start, seconds = f"{mark}uptime_start{mark}", f"{mark}uptime_seconds{mark}"
        assert f"{start} is set exactly when {seconds} is set" in doc, name
        assert f"never fills {seconds} without it" in doc, name
        assert "never derives the time" in doc, name
        assert "``UptimeStart.ESTABLISHED`` only where the family's documentation" in doc, name
        assert "was it lost in between" in doc, name
        assert "holds for ``ESTABLISHED`` and ``EARLIER``" in doc, name
        assert "for ``UNSTATED`` it rests on the family restarting that clock" in doc, name
    # The strict reading (a time from another start leaves the field ``None``) is gone.
    for obj in (OspfNeighborStatus, BgpPeerStatus, Ospf.get_ospf_neighbors):
        doc = _doc(obj)
        assert "is not this time" not in doc, obj
        assert "the driver leaves the field ``None``" not in doc, obj
        assert "the driver leaves the field" not in doc, obj
    member = _doc(Ospf.get_ospf_neighbors)
    assert "``uptime_start`` says what started that clock" in member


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


def test_p6_p7_p12_defaulted_write_fields() -> None:
    from testprotocols.models.sdwan_appliance import StaticRoute
    from testprotocols.models.switch_routing import InterfaceMode, RoutedInterface

    assert _fields(RoutedInterface)[-2:] == [
        ("mtu", "int | None", None),
        ("secondary_addresses", "tuple[str, ...]", ()),
    ]
    # reversible writes P2 made the record keyword-only, one entry per next hop; the
    # static-route base fields (proposal 2026-12-17) follow ``distance``
    assert [(n, d) for n, _, d in _fields(StaticRoute)][3:7] == [
        ("vrf", None),
        ("name", None),
        ("probe", None),
        ("distance", None),
    ]
    assert StaticRoute(
        destination_cidr="198.51.100.0/24", gateway="192.0.2.1", interface=None
    ) == StaticRoute(
        destination_cidr="198.51.100.0/24",
        gateway="192.0.2.1",
        interface=None,
        vrf=None,
        probe=None,
    )
    iface = RoutedInterface("lo0", InterfaceMode.LOOPBACK, "192.0.2.1", "192.0.2.1/32")
    assert iface.secondary_addresses == ()
    route = _doc(StaticRoute)
    for phrase in (
        "``RouteEntry.vrf``",
        "this member does not create it",
        "A family that cannot write a route into an instance refuses a non-``None`` ``vrf``",
        "reports instance 0 as ``None``",
        "the name of a ``ReachabilityProbe`` probe the route follows",
        "withdrawn while that probe's verdict is ``ProbeVerdict.UNREACHABLE``",
        "read through ``RoutingRead``",
        "the field does not create it",
        "whether the route is installed is the family's; each driver records it in a"
        " ``lossy:`` line with its source",
        "a test waits for a verdict",
        "A family that cannot bind a route to a named probe refuses a non-``None`` ``probe``",
    ):
        assert phrase in route, phrase
    iface_doc = _doc(RoutedInterface)
    for phrase in (
        'each ``"address/prefix-length"``',
        "``ip_address`` and ``subnet`` stay the primary",
        "A write (``RoutedInterfaces.set_interface``) replaces the set",
        "the read reports it in no particular order",
        "A family or interface kind that cannot hold one refuses a non-empty tuple per value",
        "the driver's existing rule for the primary decides",
    ):
        assert phrase in iface_doc, phrase


def test_p6_p7_p12_member_sentences() -> None:
    from testprotocols.routed_interfaces import RoutedInterfaces
    from testprotocols.static_routes import StaticRoutes

    set_iface = _doc(RoutedInterfaces.set_interface)
    for phrase in (
        "``secondary_addresses`` replaces the interface's set of secondary addresses",
        "secondary addresses in no particular order",
        "cannot hold a secondary address refuses a non-empty ``secondary_addresses`` per value",
    ):
        assert phrase in set_iface, phrase
    add = _doc(StaticRoutes.add_static_route)
    for phrase in (
        "A non-``None`` ``vrf`` or ``probe`` the family cannot write is refused per value",
        "``NotSupportedError``",
    ):
        assert phrase in add, phrase


def test_static_route_is_identified_within_its_instance() -> None:
    from testprotocols.models.sdwan_appliance import StaticRoute
    from testprotocols.static_routes import StaticRoutes

    # Maintainer decision 2026-12-05: a route is identified within its routing instance; since
    # reversible writes P2 by its key ``(vrf, destination_cidr, gateway, interface)``, the name
    # a label.
    sig = inspect.signature(StaticRoutes.remove_static_route)
    assert list(sig.parameters)[:3] == ["self", "name", "vrf"]
    assert sig.parameters["vrf"].default is None
    assert sig.parameters["vrf"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert sig.parameters["vrf"].annotation == "str | None"
    assert sig.return_annotation == "None"
    add = _doc(StaticRoutes.add_static_route)
    for phrase in (
        "where the entry of ``route``'s key ``(vrf, destination_cidr, gateway, interface)`` is"
        " held (``StaticRoute``, *Identity*; ``route.vrf`` ``None`` = the main table).",
        "An entry of another key, in this instance or another, is not touched.",
        "the same destination and next hop in two instances is two entries.",
    ):
        assert phrase in add, phrase
    for gone in (
        "one handle across instances",
        "held in another instance",
        "remove it first",
        "cannot exist in two instances",
    ):
        assert gone not in add, gone
        assert gone not in _doc(StaticRoute), gone
    remove = _doc(StaticRoutes.remove_static_route)
    for phrase in (
        "the entry whose ``name`` is *name* in *vrf*",
        "``vrf=None`` is the main table",
        "the family's own name or number for it is refused per value (``NotSupportedError``)",
        "A ``vrf`` the device does not hold raises ``KeyError``",
        "Raises ``KeyError`` where no entry answers.",
        "Entries in other instances are not touched.",
    ):
        assert phrase in remove, phrase
    listing = _doc(StaticRoutes.list_static_routes)
    assert (
        "every entry the device holds but those named below, of every instance, each with its"
        " ``vrf``" in listing
    )
    assert "``(vrf, name)``" not in listing
    record = _doc(StaticRoute)
    assert "An entry is identified by ``(vrf, destination_cidr, gateway, interface)``" in record
    assert "``(vrf, name)`` identifies the route" not in record


def test_vrf_main_table_is_none_only() -> None:
    from testprotocols.models.router import ProbeConfig
    from testprotocols.models.sdwan_appliance import StaticRoute
    from testprotocols.models.wan_edge import RouteEntry
    from testprotocols.network_probe import NetworkProbe

    # Maintainer decision 2026-12-05: the main routing table has no name in this contract.
    named = "``None`` means no instance is named — the device's main table"
    no_name = "The main table has no name in this contract"
    read = "a read reports the main table as ``None``, never by a name"
    writes = {
        "StaticRoute": (_doc(StaticRoute), "before any write"),
        "ProbeConfig": (_doc(ProbeConfig), "before any write"),
        "icmp_can_reach": (_doc(NetworkProbe.icmp_can_reach), "before any request"),
    }
    for name, (doc, before) in writes.items():
        refusal = (
            "a driver refuses the family's own name or number for it per value"
            f" (``NotSupportedError``) {before}, the message pointing to ``None``"
        )
        for phrase in (named, no_name, refusal):
            assert phrase in doc, (name, phrase)
    reads = {
        "StaticRoute": _doc(StaticRoute),
        "ProbeConfig": _doc(ProbeConfig),
        "RouteEntry": _doc(RouteEntry),
    }
    for name, doc in reads.items():
        assert read in doc, name
    assert named in reads["RouteEntry"] and no_name in reads["RouteEntry"]
    for name, doc in [*((n, d) for n, (d, _) in writes.items()), *reads.items()]:
        assert "default table" not in doc and "global table" not in doc, name


def test_instance_or_probe_the_device_does_not_hold_is_key_error() -> None:
    from testprotocols.network_probe import NetworkProbe
    from testprotocols.reachability_probe import ReachabilityProbe
    from testprotocols.static_routes import StaticRoutes

    # Maintainer decision 2026-12-05: a well-formed name the device does not hold is KeyError.
    add = _doc(StaticRoutes.add_static_route)
    assert (
        "A ``vrf`` or ``probe`` that is well-formed but that the device does not hold raises"
        " ``KeyError``, from the driver's own read before any write" in add
    )
    assert (
        "A ``vrf`` that is well-formed but that the device does not hold raises ``KeyError``,"
        " from the driver's own read before any write" in _doc(ReachabilityProbe.set_probe)
    )
    assert (
        "A ``vrf`` that is well-formed but that the device does not hold raises ``KeyError``,"
        " from the driver's own read before any request" in _doc(NetworkProbe.icmp_can_reach)
    )


def test_probe_and_flow_export_caller_errors() -> None:
    from testprotocols.flow_export import FlowExport
    from testprotocols.models.router import FlowExportConfig, ProbeConfig
    from testprotocols.reachability_probe import ReachabilityProbe

    # Maintainer decision 2026-12-05: the caller errors are stated in the contract.
    probe = _doc(ProbeConfig)
    for phrase in (
        "On a write these are caller errors (``ValueError``, before any request): a *name* that"
        " is empty, blank or contains a line break; a *target* or *source* that is not an"
        " address; a *source* of another address family than the *target*; a *source* of"
        " ``0.0.0.0`` or ``::``; a *vrf* given as the empty string; an *interval_s* below 1;"
        " a negative *timeout_ms*.",
        "A well-formed value a family cannot hold is refused per value (``NotSupportedError``)"
        " after these checks",
    ):
        assert phrase in probe, phrase
    assert (
        "The caller errors ``ProbeConfig`` states raise ``ValueError`` before any request; a"
        " well-formed value the family cannot hold is refused per value after them."
        in _doc(ReachabilityProbe.set_probe)
    )
    record = _doc(FlowExportConfig)
    member = _doc(FlowExport.set_flow_export)
    for doc in (record, member):
        for phrase in (
            "An empty *interfaces* is a caller error (``ValueError``): it does not mean every"
            " interface, unlike the empty tuples elsewhere in the contract that mean any;"
            " removal is ``set_flow_export(None)``.",
            "A *collector_port* of 0 is a caller error (``ValueError``).",
        ):
            assert phrase in doc, phrase
    assert (
        "An interface name the device does not hold raises ``KeyError``, from the driver's own"
        " read before any write." in member
    )


def test_p8_group_status() -> None:
    from testprotocols.gateway_redundancy import GatewayRedundancy
    from testprotocols.models import RedundancyGroupStatus as status_export
    from testprotocols.models import RedundancyState as state_export
    from testprotocols.models.switch_routing import RedundancyGroupStatus, RedundancyState

    assert state_export is RedundancyState and status_export is RedundancyGroupStatus
    assert [(m.name, m.value) for m in RedundancyState] == [
        ("ACTIVE", "active"),
        ("STANDBY", "standby"),
        ("INIT", "init"),
        ("UNKNOWN", "unknown"),
    ]
    for member in RedundancyState:
        assert_str_value(member, member.value)
    assert _frozen(RedundancyGroupStatus) and _fields(RedundancyGroupStatus) == [
        ("state", "RedundancyState", M),
        ("active_address", "str | None", M),
    ]
    assert protocol_attrs(GatewayRedundancy) == {
        "list_groups",
        "get_group",
        "set_group",
        "remove_group",
        "get_group_status",
    }
    sig = inspect.signature(GatewayRedundancy.get_group_status)
    assert list(sig.parameters) == ["self", "group_id", "interface"]  # addendum P7: full key
    assert sig.return_annotation == "RedundancyGroupStatus"
    doc = _doc(GatewayRedundancy.get_group_status)
    for phrase in (
        "Keyed as ``get_group``",
        "Raises ``KeyError`` if the group is absent",
        "the interface address of the member that is active now",
        "this member's own when it is the active one",
        "``None`` where the family does not print it",
        "The priority and preemption in use are not read",
        "No member forces a failover",
        "which of them makes a family's device fail over is that family's behaviour",
    ):
        assert phrase in doc, phrase
    status_doc = _doc(RedundancyGroupStatus)
    for phrase in (
        "Observed state of one redundancy group",
        "*state* is this member's state in the group",
        "``None`` where the family does not print it",
    ):
        assert phrase in status_doc, phrase


def test_p9_class_counters() -> None:
    from testprotocols.models import ClassCounters as export
    from testprotocols.models.router import ClassCounters
    from testprotocols.traffic_shaping import TrafficShaping

    assert export is ClassCounters
    assert _frozen(ClassCounters) and _fields(ClassCounters) == [
        ("class_name", "str", M),
        ("direction", "AclDirection", M),
        ("matched_packets", "int | None", M),
        ("matched_bytes", "int | None", M),
        ("dropped_packets", "int | None", M),
        ("dropped_bytes", "int | None", M),
        ("queue", "str | None", None),
        ("limiter_dropped_packets", "int | None", None),
        ("limiter_dropped_bytes", "int | None", None),
        ("queue_dropped_packets", "int | None", None),
        ("queue_dropped_bytes", "int | None", None),
        ("queue_matched_packets", "int | None", None),
        ("queue_matched_bytes", "int | None", None),
    ]
    assert "get_class_counters" in protocol_attrs(TrafficShaping)
    sig = inspect.signature(TrafficShaping.get_class_counters)
    assert list(sig.parameters) == ["self", "uplink"]
    assert sig.return_annotation == "list[ClassCounters]"
    doc = _doc(TrafficShaping.get_class_counters)
    for phrase in (
        "One record per class and direction the family counts",
        "the family's default class is not reported",
        "the class's own classified traffic, dropped traffic included",
        "A counter the family does not publish is ``None``",
        "No member clears the counters: a test reads twice and subtracts",
        "A family with no per-class counter refuses the member",
    ):
        assert phrase in doc, phrase
    record = _doc(ClassCounters)
    assert "``AclDirection``" in record  # note N4
    for phrase in (
        "*class_name* is the ``ShapingRule.name``",
        "*direction* is ``INGRESS`` or ``EGRESS`` on the uplink",
        "``None`` where the family does not publish it",
    ):
        assert phrase in record, phrase


def test_p9_class_counters_queue_and_drop_origin() -> None:
    from testprotocols.models.router import ClassCounters
    from testprotocols.traffic_shaping import TrafficShaping

    # Maintainer decision 2026-12-05: a shared queue count is visible, and drops say where
    # they happened.
    record = _doc(ClassCounters)
    doc = _doc(TrafficShaping.get_class_counters)
    for text in (record, doc):
        for phrase in (
            "*queue* names the queue the record's queue-level counters belong to where the family"
            " counts per queue: two records naming the same queue share those counters, and such"
            " a queue may also count traffic the device's own classifiers put there. ``None``"
            " means every counter in the record is the class's own.",
            "*matched* counts the class's own classified traffic, dropped traffic included, and"
            " nothing else; ``None`` where the family prints none for the class itself, as on a"
            " family that counts per queue.",
            "*queue_matched* is the traffic the queue received: the class's own where *queue* is"
            " ``None``, shared otherwise.",
            "*dropped* is the family's printed total for the class itself (everything the class"
            " discarded), set only where the family prints such a total for the class; a driver"
            " never adds parts to make it, and it is ``None`` on a family that counts per queue.",
            "*limiter_dropped* is what the class's own rate limiter (policer) discarded, always"
            " the class's own.",
            "*queue_dropped* is what was discarded in the queue (tail, early and rate-limit drops"
            " of the queue): the class's own where *queue* is ``None``, shared otherwise.",
            "A test that needs exact per-class figures requires *queue* to be ``None`` or uses"
            " *matched* and *limiter_dropped*.",
        ):
            assert phrase in text, phrase
        assert "by queue or by policer" not in text
    assert "and its driver states that" not in doc
    assert "the record says so through *queue*" in doc


def test_p10_tunnel_reset_and_uptime() -> None:
    import testprotocols
    from testprotocols.models.sdwan_appliance import UptimeStart, VpnPeerState, VpnPeerStatus
    from testprotocols.site_to_site_vpn import SiteToSiteVpn, SiteToSiteVpnWhiteBox

    assert SiteToSiteVpn in protocol_mro(SiteToSiteVpnWhiteBox)
    assert protocol_attrs(SiteToSiteVpnWhiteBox) == protocol_attrs(SiteToSiteVpn) | {"reset_tunnel"}
    assert "reset_tunnel" not in protocol_attrs(SiteToSiteVpn)
    assert "SiteToSiteVpnWhiteBox" in testprotocols.__all__
    assert testprotocols.SiteToSiteVpnWhiteBox is SiteToSiteVpnWhiteBox
    # P6 of the unambiguous-members proposal appends remote_device and remote_transport.
    assert _fields(VpnPeerStatus)[3:5] == [
        ("uptime_seconds", "int | None", None),
        ("uptime_start", "UptimeStart | None", None),
    ]
    assert _fields(VpnPeerStatus)[2][0] == "uplink"
    sig = inspect.signature(SiteToSiteVpnWhiteBox.reset_tunnel)
    assert list(sig.parameters) == ["self", "peer"]
    assert sig.parameters["peer"].annotation == "str"
    assert sig.return_annotation == "None"
    record, lever = _doc(VpnPeerStatus), _doc(SiteToSiteVpnWhiteBox.reset_tunnel)
    assert "The tunnel is torn down and it re-establishes on its own." in lever  # review M7
    assert "a driver never computes an uptime" in record
    assert "the tunnel was last established" not in record
    assert "``None`` where the family prints no time for that association" in record
    # Maintainer decision 2026-12-05: the uptime is defined by the association, not the lever.
    for phrase in (
        "the association with the peer that a tunnel reset tears down (the key-exchange"
        " association), whether or not the family offers ``reset_tunnel``",
        "where the family offers ``reset_tunnel``, the read confirms it",
        "``UptimeStart.ESTABLISHED`` where the family's documentation states the printed time"
        " belongs to that association and starts at its establishment",
        "``UptimeStart.UNSTATED`` where the family prints a peer up time without stating which"
        " association it belongs to or what starts it",
        "``UptimeStart.EARLIER`` is not used on this record",
        "*uptime_start* is set exactly when *uptime_seconds* is set",
        "never fills *uptime_seconds* without it",
        "a time known to belong to another association (one replaced at every rekey)",
        "a remaining lifetime",
        "a time of day",
    ):
        assert phrase in record, phrase
    assert "the association that ``reset_tunnel`` tears down" not in record
    assert "so the read confirms the lever" not in record
    peer = VpnPeerStatus("hub", VpnPeerState.REACHABLE)
    assert (peer.uptime_seconds, peer.uptime_start) == (None, None)
    start_doc = _doc(UptimeStart)
    assert "On ``VpnPeerStatus`` the clock is that of the key-exchange association" in start_doc
    assert (
        "``UNSTATED`` where it does not state which association the time belongs to or what"
        " starts it" in start_doc
    )
    assert "KeyError" in lever and "can only reset every peer at once refuses" in lever
    for phrase in (
        "its name as ``get_vpn_peers`` reports it",
        # Maintainer decision 2026-12-05 (review I1): the reset has one meaning.
        "The member tears down the key-exchange association with the peer, and with it"
        " everything negotiated under it, so the tunnel is re-established from the key"
        " exchange.",
        "A family that can only clear the data associations of a peer refuses the member"
        " (``NotSupportedError``, nothing sent).",
        "The reset is confirmed by the peer's ``uptime_seconds`` restarting (``VpnPeerStatus``)"
        " where the family prints it, otherwise by a capture of the new key exchange.",
    ):
        assert phrase in lever, phrase
    assert "is the family's" not in lever and "data associations, or both" not in lever
    assert (
        "where the family offers ``reset_tunnel``, the read confirms it on every such family:"
        " the reset tears down that association, so *uptime_seconds* restarts where the family"
        " prints it" in record
    )


OPERATOR_LOGIN_ORDER_SENTENCE = (
    "The order applies to operators of every privilege level the family authorises separately; "
    "the member sets where commands are authorised, never which level, class or profile an "
    "operator holds."
)


def test_p11_operator_login_sentences() -> None:
    from testprotocols.operator_login import OperatorLogin as O

    assert OPERATOR_LOGIN_ORDER_SENTENCE in _doc(O.set_command_authorization)
    assert "every privilege level the family accounts separately" in _doc(O.set_accounting)
    for read in (O.get_command_authorization, O.get_accounting):
        doc = _doc(read)
        assert "the read reports that of the top privilege level" not in doc
        assert "written by other means" not in doc
        assert "raises naming the levels" in doc
    assert "top privilege level" not in _doc(O)
    assert protocol_attrs(O) == {
        "get_login_order",
        "set_login_order",
        "get_command_authorization",
        "set_command_authorization",
        "get_accounting",
        "set_accounting",
        "get_aaa_model_enabled",
        "set_aaa_model_enabled",
        "get_remote_login_auth",
        "set_remote_login_auth",
    }


def test_p12_reachability_probe() -> None:
    import testprotocols
    from testprotocols.models import ProbeConfig as exported_config
    from testprotocols.models import ProbeState as exported_state
    from testprotocols.models.router import ProbeConfig, ProbeSchedule, ProbeState
    from testprotocols.reachability_probe import ReachabilityProbe as P

    assert exported_config is ProbeConfig and exported_state is ProbeState
    assert testprotocols.ReachabilityProbe is P and "ReachabilityProbe" in testprotocols.__all__
    assert _frozen(ProbeConfig) and _fields(ProbeConfig) == [
        ("name", "str", M),
        ("target", "str", M),
        ("source", "str | None", None),
        ("interval_s", "int | None", 60),
        ("timeout_ms", "int | None", None),
        ("vrf", "str | None", None),
        ("enabled", "bool", True),
        ("schedule", "ProbeSchedule", ProbeSchedule()),
    ]
    assert _frozen(ProbeState) and _fields(ProbeState) == [
        ("verdict", "ProbeVerdict | None", M),
        ("rtt_ms", "float | None", M),
        ("loss_percent", "float | None", M),
        ("figures_span", "ProbeSpan | None", None),
    ]
    assert protocol_attrs(P) == {
        "set_probe",
        "get_probe",
        "list_probes",
        "remove_probe",
        "get_probe_state",
    }
    removal = _doc(P.remove_probe)
    assert "``ValueError``" not in removal  # driver rules, P2: the removal is sent
    assert "A static route that follows the probe (``StaticRoute.probe``) does not block it" in (
        removal
    )
    for member in (P.get_probe, P.remove_probe, P.get_probe_state):
        assert "KeyError" in _doc(member)
    write = _doc(P.set_probe)
    for phrase in (
        "creates or replaces the probe",
        "schedules it to run, or holds it not scheduled, as ``probe.enabled`` says, until it is"
        " removed",
        "the as-found probe",
        "records, in a ``lossy:`` line with its source, the window",
        "in address form only",
        "derives it from its route to *target*",
        "reads back as the value the device holds",
        "keeps the name in the probe's free label, and the driver allocates the number",
        "is refused per value",
    ):
        assert phrase in write, phrase
    assert "ICMP-echo probes only" in _doc(P.list_probes)
    state = _doc(P.get_probe_state) + " " + _doc(ProbeState)
    for phrase in (
        "the plane's own current verdict",
        "is the family's and is not set by this member",
        "a ``testoperations`` concern",
        "``None`` where the family publishes none",
        "does not reuse ``PathMetrics``",
    ):
        assert phrase in state, phrase
    module = _doc(importlib.import_module("testprotocols.reachability_probe"))
    for phrase in (
        "the general track object",
        "``NetworkProbe``",
        "the time a probe's state last changed",
    ):
        assert phrase in module, phrase


def test_probe_verdict_says_what_it_means() -> None:
    from testprotocols.models import ProbeVerdict as exported
    from testprotocols.models.router import ProbeState, ProbeVerdict
    from testprotocols.models.sdwan_appliance import StaticRoute
    from testprotocols.reachability_probe import ReachabilityProbe as P

    # Maintainer decision 2026-12-05: the verdict carries its meaning; None means one thing.
    assert exported is ProbeVerdict
    assert [(m.name, m.value) for m in ProbeVerdict] == [
        ("REACHABLE", "reachable"),
        ("UNREACHABLE", "unreachable"),
        ("NOT_REACHED", "not_reached"),
        ("NO_RESULT", "no_result"),
        ("UNKNOWN", "unknown"),
    ]
    for m in ProbeVerdict:
        assert_str_value(m, m.value)
    assert _fields(ProbeState)[0] == ("verdict", "ProbeVerdict | None", M)
    assert (
        "``NO_RESULT``: the device reports no current result for the probe, whether it has not"
        " produced its first one or does not run (``ProbeConfig.enabled``,"
        " ``ProbeConfig.schedule``)"
    ) in _doc(ProbeVerdict)
    for doc in (_doc(ProbeState), _doc(P.get_probe_state)):
        for phrase in (
            "``None`` has one meaning: the family publishes no verdict of its own for this"
            " probe; the driver never derives one (not from loss, a threshold or any other"
            " field).",
            "A family that prints figures but no verdict returns them with ``verdict=None``, so"
            " a test that needs a verdict fails at once instead of waiting.",
        ):
            assert phrase in doc, phrase
        assert "no result yet" not in doc
        assert "*reachable*" not in doc and "``reachable``" not in doc
    route = _doc(StaticRoute)
    # Review I3: NOT_REACHED is carried into the route binding.
    assert (
        "The route is withdrawn while that probe's verdict is ``ProbeVerdict.UNREACHABLE`` or"
        " ``ProbeVerdict.NOT_REACHED``, and installed while it is ``ProbeVerdict.REACHABLE``"
    ) in route
    assert (
        "While the verdict is ``ProbeVerdict.NO_RESULT`` or ``ProbeVerdict.UNKNOWN``, or where the"
        " family publishes no verdict (``None``), whether the route is installed is the family's;"
        " each driver records it in a ``lossy:`` line with its source"
    ) in route
    assert "unreachable, and installed otherwise" not in route
    for doc in (_doc(ProbeState), _doc(P.get_probe_state)):
        assert (
            "(``ProbeVerdict.NO_RESULT`` while the device reports no result, where the"
            " family's read shows that; see ``ProbeVerdict.NOT_REACHED``)"
        ) in doc


def test_probe_figures_span_and_no_result_never_unreachable() -> None:
    from testprotocols.models import ProbeSpan as exported
    from testprotocols.models.router import ProbeSpan, ProbeState, ProbeVerdict
    from testprotocols.reachability_probe import ReachabilityProbe as P

    # Maintainer decision 2026-12-05: the figures say what they cover, and "no result yet" is
    # never reported as unreachable.
    assert exported is ProbeSpan
    assert [(m.name, m.value) for m in ProbeSpan] == [
        ("LATEST_ECHO", "latest_echo"),
        ("LAST_ROUND", "last_round"),
        ("CURRENT_ROUND", "current_round"),
        ("WINDOW", "window"),
        ("UNSTATED", "unstated"),
    ]
    for m in ProbeSpan:
        assert_str_value(m, m.value)
    assert _fields(ProbeState)[-1] == ("figures_span", "ProbeSpan | None", None)
    span_doc = _doc(ProbeSpan)
    for phrase in (
        "``LATEST_ECHO``: the latest single echo.",
        "``LAST_ROUND``: the last completed round or test.",
        "``CURRENT_ROUND``: the round in progress.",
        "``WINDOW``: a window of several rounds.",
        "``UNSTATED``: the family prints figures without stating what they cover.",
    ):
        assert phrase in span_doc, phrase
    verdict_rule = (
        "``UNREACHABLE`` means the probe ran and found the target unreachable; ``NO_RESULT``: the"
        " device reports no current result for the probe, whether it has not produced its first"
        " one or does not run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``). A family whose"
        " own verdict word covers both reports ``UNREACHABLE`` only where a second documented"
        " value of the same read shows a result exists, ``NO_RESULT`` where that value shows none,"
        " and"
        " ``NOT_REACHED`` where it cannot tell the two apart; never ``UNREACHABLE`` for a"
        " probe that may not have run, and never ``None`` (it does publish a verdict). A test"
        ' that needs "the probe ran and failed" requires ``UNREACHABLE``.'
    )
    assert (
        "``NOT_REACHED``: the family reports the target as not reached and its word covers both"
        ' "the probe ran and found it unreachable" and "no result"; the driver cannot tell'
        " which." in _doc(ProbeVerdict)
    )
    for doc in (_doc(ProbeState), _doc(P.get_probe_state)):
        assert "that the driver can report as a ``ProbeVerdict``" not in doc
    for doc in (_doc(ProbeVerdict), _doc(ProbeState), _doc(P.get_probe_state)):
        assert verdict_rule in doc
    for doc in (_doc(ProbeState), _doc(P.get_probe_state)):
        for phrase in (
            "``figures_span`` is the span the figures cover, a ``ProbeSpan``",
            "It is set exactly when at least one figure is set, and ``None`` when neither is.",
            "Both figures of one read cover the same span: where a family prints the two over"
            " different spans, the driver reports the one whose span it can state and leaves"
            " the other ``None``.",
        ):
            assert phrase in doc.replace("*figures_span*", "``figures_span``"), phrase
        assert "the latest echo or a mean" not in doc
        assert "as the driver states" not in doc


def test_p13_flow_export() -> None:
    from testprotocols.flow_export import FlowExport
    from testprotocols.models.router import FlowExportConfig, FlowExportProtocol

    assert [(m.name, m.value) for m in FlowExportProtocol] == [
        ("NETFLOW_V5", "netflow_v5"),
        ("NETFLOW_V9", "netflow_v9"),
        ("IPFIX", "ipfix"),
    ]
    assert _frozen(FlowExportConfig) and _fields(FlowExportConfig) == [
        ("collector_address", "str", M),
        ("collector_port", "int", M),
        ("protocol", "FlowExportProtocol", M),
        ("interfaces", "tuple[str, ...]", M),
        ("source", "str | None", None),
        ("sampling_rate", "int | None", None),
        ("enabled", "bool", True),
    ]
    assert protocol_attrs(FlowExport) == {"set_flow_export", "get_flow_export"}
    config = inspect.signature(FlowExport.set_flow_export).parameters["config"]
    assert str(config.annotation) == "FlowExportConfig | None"
    doc = _doc(FlowExport.set_flow_export)
    assert "``None``" in doc and "received (ingress) traffic" in doc and "sFlow" in _doc(FlowExport)
    for phrase in (
        "One collector",
        "``set_flow_export(None)`` removes the export",
        "the as-found export",
        "in address form only",
        "cannot set it in that form refuses a non-``None`` value",
        "reads back as the value the device holds",
        "refuses the others per value",
        "a sampling rate it cannot set",
        "a subset of interfaces where it exports for all",
        "source and destination address and port, protocol, input interface, packets and bytes",
    ):
        assert phrase in doc, phrase
    assert "``None`` when none is configured" in _doc(FlowExport.get_flow_export)
    module = _doc(FlowExport)
    for phrase in ("not flow records", "No flow-cache read"):
        assert phrase in module, phrase


def test_p14_port_link() -> None:
    from testprotocols.models.router import PortLinkConfig
    from testprotocols.port_link import PortLink

    assert _frozen(PortLinkConfig) and _fields(PortLinkConfig) == [
        ("auto_negotiate", "bool", M),
        ("speed_mbps", "int | None", None),
        ("duplex", "Duplex | None", None),
    ]
    assert protocol_attrs(PortLink) == {"set_port_link", "get_port_link", "set_port_enabled"}
    doc = _doc(PortLinkConfig)
    for phrase in (
        "``Duplex.AUTO`` is not a value of this record",
        "``ValueError``",
        "the only one advertised",
        "both are then required",
        "negotiates freely",
        "forces the port to the speed and duplex given",
    ):
        assert phrase in doc, phrase
    read = _doc(PortLink.get_port_link)
    assert "the negotiated result stays on ``PortStatus``" in read
    assert "reads ``auto_negotiate=True`` with both values ``None``" in read
    write = _doc(PortLink.set_port_link)
    for phrase in (
        "as ``PortStatus`` lists it",
        "``KeyError``",
        "is refused per value",
        "the as-found link setting of *port*",
    ):
        assert phrase in write, phrase
    assert "``KeyError``" in read


def test_p15_control_plane_counters() -> None:
    from testprotocols.control_plane_protection import ControlPlaneProtection
    from testprotocols.models import ControlPlaneClassCounters
    from testprotocols.models.router import ControlPlaneClassCounters as home

    assert ControlPlaneClassCounters is home
    assert _frozen(home) and _fields(home) == [
        ("class_name", "str", M),
        ("passed_packets", "int | None", M),
        ("dropped_packets", "int | None", M),
    ]
    assert protocol_attrs(ControlPlaneProtection) == {"get_control_plane_counters"}
    read = _doc(ControlPlaneProtection.get_control_plane_counters)
    for phrase in (
        "returns ``[]``",
        "the device's own word",
        "A counter the family does not publish is ``None``",
        "a family with no control-plane counter refuses the member",
        "states in its driver which one it reads",
    ):
        assert phrase in read, phrase
    cls = _doc(ControlPlaneProtection)
    assert "No write" in cls and "provisioned on the test bed" in cls
    record = _doc(home)
    assert "the family's own class, protocol or policer name" in record


def test_p16_management_services() -> None:
    from testprotocols.management_services import ManagementServices
    from testprotocols.models import ManagementServiceState
    from testprotocols.models.router import ManagementServiceState as home
    from testprotocols.models.switch import ManagementService

    assert ManagementServiceState is home and _frozen(home)
    assert [(m.name, m.value) for m in ManagementService] == [
        ("SSH", "ssh"),
        ("TELNET", "telnet"),
        ("HTTP", "http"),
        ("HTTPS", "https"),
        ("NETCONF", "netconf"),
        ("RESTCONF", "restconf"),
        ("SNMP", "snmp"),
        ("FTP", "ftp"),
        ("TFTP", "tftp"),
    ]
    enum_doc = _doc(ManagementService)
    assert "FTP and TFTP are file services" in enum_doc
    assert "refuses that ``ManagementBinding`` per value" in enum_doc
    assert _fields(home) == [
        ("service", "ManagementService", M),
        ("enabled", "bool | None", M),
    ]
    assert protocol_attrs(ManagementServices) == {"list_services"}
    doc = _doc(ManagementServices.list_services)
    for phrase in (
        "Every service the family has is listed",
        "on at least one interface or line, an access filter aside",
        "publishes no state for it",
        "A service the family lacks is omitted",
    ):
        assert phrase in doc, phrase
    cls = _doc(ManagementServices)
    assert "No write" in cls and "``AccessLists``" in cls
    for phrase in (
        "This read says what the device is configured to accept",
        "sees only what is reachable from that host's side through the management filters",
        "enabled but filtered, or enabled on another interface or in another routing instance, "
        "reads as closed",
        "A UDP service that answers nothing to an unauthenticated request cannot be told from "
        "a closed port",
        "the scan only infers the configured state",
        "The scan stays the complementary check of what a host can actually reach",
    ):
        assert phrase in cls, phrase


def test_p17_snmp_agent() -> None:
    from testprotocols.models import SnmpAccess, SnmpCommunity
    from testprotocols.models.router import SnmpCommunity as home
    from testprotocols.snmp_agent import SnmpAgent

    assert SnmpCommunity is home
    assert [(m.name, m.value) for m in SnmpAccess] == [
        ("READ_ONLY", "read_only"),
        ("READ_WRITE", "read_write"),
    ]
    assert_str_value(SnmpAccess.READ_WRITE, "read_write")
    assert _frozen(home) and _fields(home) == [
        ("name", "Secret", M),
        ("access", "SnmpAccess", M),
        ("allowed_sources", "tuple[str, ...]", ()),
        ("enabled", "bool", True),
    ]
    assert protocol_attrs(SnmpAgent) == {"set_communities", "get_communities"}
    cls = _doc(SnmpAgent)
    for phrase in (
        "The source restriction lives on the community",
        "neither member writes the other's object",
        "communities only; version 3 users follow with a version 3 form of ``SnmpClient``",
    ):
        assert phrase in cls, phrase
    write = _doc(SnmpAgent.set_communities)
    for phrase in (
        "Replace the device's SNMP communities",
        "``name`` is a ``Secret``, ``CLEAR`` or ``DEVICE_STORED`` on a write",
        "reports ``READ_ONLY`` and refuses ``READ_WRITE`` per value",
        "An access level, a source list or a number of communities the family cannot hold is "
        "refused per value",
        "the as-found community list",
    ):
        assert phrase in write, phrase
    read = _doc(SnmpAgent.get_communities)
    for phrase in (
        "the community string as a ``Secret`` in the form the family gives it",
        "in no particular order",
        "by using it (``SnmpClient``)",
    ):
        assert phrase in read, phrase


# The two moved members' signatures, recorded from ``main`` before the split (P20).
_P20_SIGNATURES = {
    "get_wan_state": "(self, name: 'str') -> 'WanConnectionState'",
    "reset_session": "(self, name: 'str') -> 'None'",
}


def test_p20_wan_session_split() -> None:
    from testprotocols.wan_connection import WanConnection
    from testprotocols.wan_session import WanSession

    assert protocol_attrs(WanSession) == {"get_wan_state", "reset_session"}
    assert WanSession in protocol_mro(WanConnection)
    assert protocol_attrs(WanConnection) == {
        "set_wan_connection",
        "remove_wan_connection",
        "get_wan_connection",
        "list_wan_connections",
        "get_wan_state",
        "reset_session",
    }
    assert "get_wan_state" not in vars(WanConnection)
    assert "reset_session" not in vars(WanConnection)
    for member, expected in _P20_SIGNATURES.items():
        assert str(inspect.signature(getattr(WanSession, member))) == expected, member
        assert str(inspect.signature(getattr(WanConnection, member))) == expected, member

    class SessionOnly:
        def get_wan_state(self, name: str) -> object:
            return None

        def reset_session(self, name: str) -> None:
            return None

    assert isinstance(SessionOnly(), WanSession)
    assert not isinstance(SessionOnly(), WanConnection)

    state = _doc(WanSession.get_wan_state)
    for phrase in (
        "On a gateway *name* is the connection's name",
        "on a router it is the PPP-negotiated interface as ``RoutedInterfaces`` lists it",
        "A status the family prints in its own words is mapped onto ``WanStatus``",
        "Where the session read prints no address, the driver fills ``ipv4_address`` from the "
        "interface's own address read",
        "not the forwarder's configured upstreams",
        "the list is empty where the family prints none",
        "``uptime_s`` is ``None`` where the family prints no session uptime",
        "Raises ``KeyError``",
        # Maintainer decision 2026-12-05: an unrecognised word is reported, on every archetype.
        "A printed status word the driver does not recognise is reported as"
        " ``WanStatus.UNKNOWN``: the driver never raises for it and never reports it as"
        " another status. A reply that carries no status at all raises.",
        "On a router, a session that is up while its interface holds no address yet reads"
        " ``CONNECTING``",
    ):
        assert phrase in state, phrase
    assert "On a router, a printed status" not in state
    assert "cannot map raises" not in state
    lever = _doc(WanSession.reset_session)
    for phrase in (
        "Terminate and redial the session *name*",
        "confirmed by ``get_wan_state`` showing the status leave ``CONNECTED`` and return",
        "A family with no documented session reset raises ``NotSupportedError``",
        "On a gateway connection in ``DHCP`` or ``STATIC`` mode raises ``NotSupportedError``",
        "use ``dhcp_client`` (release and renew) for the lease and ``wan_admin``",
        "Raises ``KeyError``",
    ):
        assert phrase in lever, phrase


def test_reset_session_is_a_documented_session_reset_only() -> None:
    import importlib

    from testprotocols.devices import router as r
    from testprotocols.wan_session import WanSession

    # Maintainer decisions 2026-12-05: one meaning; the administrative toggle is the existing
    # lever of each archetype, and a router's interface state keeps one writer.
    lever = _doc(WanSession.reset_session)
    for phrase in (
        "The member has one meaning, on a gateway as on a router: the family's documented"
        " session reset.",
        "A family whose only way to make the session redial is an administrative down and up"
        " refuses the member (``NotSupportedError``, nothing sent): that lever is, on a"
        " gateway, ``wan_admin`` (``WanLinkAdmin``: ``bring_wan_down``, then"
        " ``bring_wan_up``), and on a router the interface's administrative state"
        " (``RoutedInterface.enabled``, written by ``RoutedInterfaces.set_interface``).",
    ):
        assert phrase in lever, phrase
    assert "wan_admin" not in protocol_attrs(r.ManagedRouterDevice)
    assert "WanLinkAdmin" not in r.ManagedRouterDevice.__annotations__.values()
    module = _doc(importlib.import_module("testprotocols.wan_link_admin"))
    assert "The managed router composes it" not in module
    assert "the CPE gateway archetype composes it as ``wan_admin``" in module


def test_p20_wan_connection_state_serves_both_archetypes() -> None:
    from testprotocols.models import WanConnectionState
    from testprotocols.models.cpe_gateway import WanConnectionState as home

    assert WanConnectionState is home
    record = _doc(home)
    for phrase in (
        "a gateway's connection or a router's PPP-negotiated interface",
        "*status* is the family's printed status mapped onto ``WanStatus``",
        "An address is ``None`` only while its address family is not provisioned or *status* "
        "is anything but ``CONNECTED``",
        "on a router from the interface's own address read where the session read prints none",
        "*provisioning_mode* follows the addresses filled",
        "``None`` only while neither family of addresses is up",
        "(a lease's or ``StaticAddressing.dns_servers``), not the forwarder's configured "
        "upstreams, and empty where the family prints none",
        "*uptime_s* is ``None`` where the family prints no session uptime",
    ):
        assert phrase in record, phrase


CORE_ADDED = {
    "probes",
    "flow_export",
    "port_link",
    "control_plane",
    "management_services",
    "snmp_agent",
}


def test_p18_p19_records() -> None:
    from testprotocols.models import CellularState as exported_state
    from testprotocols.models import DslLineState as exported_line
    from testprotocols.models.router import (
        CellularState,
        CellularTechnology,
        DslLineState,
        DslLineStatus,
    )

    assert exported_state is CellularState and exported_line is DslLineState
    assert _frozen(CellularState) and _frozen(DslLineState)
    assert [(m.name, m.value) for m in CellularTechnology] == [
        ("GSM", "gsm"),
        ("UMTS", "umts"),
        ("LTE", "lte"),
        ("NR", "nr"),
        ("UNKNOWN", "unknown"),
    ]
    assert_str_value(CellularTechnology.NR, "nr")
    assert [f[0] for f in _fields(CellularState)] == [
        "registered",
        "operator",
        "plmn",
        "technology",
        "nr_standalone",
        "rssi_dbm",
        "rsrp_dbm",
        "rsrq_db",
        "sinr_db",
        "apn",
        "ip_address",
        "session_up",
    ]
    assert all(f[2] is M for f in _fields(CellularState))
    assert dict((f[0], f[1]) for f in _fields(CellularState)) == {
        "registered": "bool | None",
        "operator": "str | None",
        "plmn": "str | None",
        "technology": "CellularTechnology | None",
        "nr_standalone": "bool | None",
        "rssi_dbm": "float | None",
        "rsrp_dbm": "float | None",
        "rsrq_db": "float | None",
        "sinr_db": "float | None",
        "apn": "str | None",
        "ip_address": "str | None",
        "session_up": "bool | None",
    }
    assert [(m.name, m.value) for m in DslLineStatus] == [
        ("UP", "up"),
        ("TRAINING", "training"),
        ("DOWN", "down"),
        ("UNKNOWN", "unknown"),
    ]
    assert_str_value(DslLineStatus.TRAINING, "training")
    assert _fields(DslLineState) == [
        ("state", "DslLineStatus", M),
        ("mode", "str | None", M),
        ("downstream_kbps", "int | None", M),
        ("upstream_kbps", "int | None", M),
        ("snr_margin_down_db", "float | None", M),
        ("snr_margin_up_db", "float | None", M),
    ]
    assert "one member per generation" in _doc(CellularTechnology)
    assert "``NR`` is any 5G connection, standalone or not" in _doc(CellularTechnology)
    cell = _doc(CellularState)
    for phrase in (
        "Every field is ``None`` where the family, or the technology in use, reports none",
        "*operator* is the network's name, ``None`` where the family prints digits only",
        "*plmn* is the network's MCC and MNC digits, ``None`` where it prints a name only",
        "*technology* is that of the data session",
        "*nr_standalone* is ``True`` for 5G standalone and ``False`` for 5G non-standalone "
        "(an LTE anchor with NR data)",
        "it is ``None`` where *technology* is not ``NR``, and where the family does not publish "
        "the mode in a read",
        "A configured mode setting is not a read of the mode: "
        "the driver does not derive the field from it",
        "*sinr_db* is what some families label SNR",
        "*apn* is that of the profile the session uses",
    ):
        assert phrase in cell, phrase
    assert "*state* ``UP`` means synchronised and carrying data" in _doc(DslLineStatus)
    line = _doc(DslLineState)
    for phrase in (
        "*mode* is the trained standard in the family's own word, an open value",
        "Every optional field is ``None`` where the family does not print it",
        "the rates are ``None`` unless the line is up",
    ):
        assert phrase in line, phrase


def test_p18_p19_capabilities() -> None:
    from testprotocols.cellular_wan import CellularWan
    from testprotocols.dsl_wan import DslWan

    assert protocol_attrs(CellularWan) == {"get_cellular_state"}
    assert protocol_attrs(DslWan) == {"get_dsl_state"}
    assert str(inspect.signature(CellularWan.get_cellular_state)) == (
        "(self, interface: 'str') -> 'CellularState'"
    )
    assert str(inspect.signature(DslWan.get_dsl_state)) == "(self, line: 'str') -> 'DslLineState'"
    cell = _doc(CellularWan.get_cellular_state)
    for phrase in (
        "*interface* is the cellular data interface as the family names it, the one "
        "``RoutedInterfaces`` lists; the driver finds its modem",
        "Raises ``KeyError`` if no such interface exists",
        "Every field is ``None`` where the family, or the technology in use, reports none",
        "``technology`` is that of the data session",
        "``NR`` is any 5G connection, standalone or not",
        "``nr_standalone`` is ``None`` where the family does not publish the mode in a read",
        "No write: disabling the interface is ``RoutedInterfaces.set_interface``",
    ):
        assert phrase in cell, phrase
    dsl = _doc(DslWan.get_dsl_state)
    for phrase in (
        "*line* is the family's own name for the line (an interface on most families, a "
        "controller on one)",
        "Raises ``KeyError`` if no such line exists",
        "``mode`` is an open value",
        "Every optional field is ``None`` where the family does not print it",
        "the rates are ``None`` unless the line is up",
        "No write",
    ):
        assert phrase in dsl, phrase


def _fake_with(members: frozenset[str]) -> object:
    return type("Fake", (), dict.fromkeys(members))()


def test_router_core_and_tiers() -> None:
    import testprotocols
    from testprotocols.devices import all_device_types
    from testprotocols.devices import router as r

    core = protocol_attrs(r.ManagedRouterDevice)
    assert CORE_ADDED <= core and not {"cellular_wan", "dsl_wan", "wan_session"} & core
    tiers = (
        (r.CellularRouterDevice, "cellular_wan"),
        (r.DslRouterDevice, "dsl_wan"),
        (r.PppRouterDevice, "wan_session"),
    )
    only_core = _fake_with(core)
    assert isinstance(only_core, r.ManagedRouterDevice)
    assert not any(isinstance(only_core, tier) for tier, _ in tiers)
    for tier, member in tiers:
        assert r.ManagedRouterDevice in protocol_mro(tier)
        assert protocol_attrs(tier) == core | {member}
        assert all(spec.protocol is not tier for spec in all_device_types().values())
        assert tier.__name__ in testprotocols.__all__
        assert getattr(testprotocols, tier.__name__) is tier
        assert "Not registered: a test pins against it with ``isinstance``" in _doc(tier)
        assert isinstance(_fake_with(core | {member}), tier)
    for name in ("CellularWan", "DslWan"):
        assert name in testprotocols.__all__
    assert r.CellularRouterDevice.__annotations__ == {"cellular_wan": "CellularWan"}
    assert r.DslRouterDevice.__annotations__ == {"dsl_wan": "DslWan"}
    assert r.PppRouterDevice.__annotations__ == {"wan_session": "WanSession"}
    module = _doc(r)
    for name in ("CellularRouterDevice", "DslRouterDevice", "PppRouterDevice"):
        assert f"``{name}``" in module, name
    for member in CORE_ADDED:
        assert member in r.ManagedRouterDevice.__annotations__, member
    ppp = _doc(r.PppRouterDevice)
    assert "No session configuration on the router" in ppp
    assert "the PPP-negotiated interface" in ppp


def test_reach_rule_states_whom_it_binds() -> None:
    """Maintainer decision 2026-12-06 (PR #115 review, proposal C3)."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    readme = " ".join((root / "docs" / "archetypes" / "README.md").read_text("utf-8").split())
    for phrase in (
        "**Whom the rule binds.** It binds the members the release that adds it adds and the"
        " members not yet released.",
        "A released member is brought under it by the released-members proposal announced in"
        " PR #115, not by this rule; until then it keeps the behaviour its docstring states.",
    ):
        assert phrase in readme, phrase
    changelog = " ".join((root / "CHANGELOG.md").read_text("utf-8").split())
    start = changelog.index("**behaviour** the driver-facing rule `Read and write reach`")
    row = changelog[start : changelog.index("- **", start + 5)]
    assert "Text only; no signature changes." not in row
    assert "released members are brought under it by the released-members proposal" in row
