"""Reversible writes (proposal 2026-12-11, P1 to P14)."""

from __future__ import annotations

import dataclasses
import importlib
import inspect
import re
from pathlib import Path

import pytest
from _helpers import protocol_attrs

M = dataclasses.MISSING

_ROOT = Path(__file__).resolve().parents[3]


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _fields(cls: type) -> list[tuple[str, str, object]]:
    return [(f.name, str(f.type), f.default) for f in dataclasses.fields(cls)]


def _frozen(cls: type) -> bool:
    return bool(cls.__dataclass_params__.frozen)  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


def _flat(path: str) -> str:
    return " ".join((_ROOT / path).read_text().split())


# --- P1: the Undo, Secrets and No side effects rules ---


def test_p1_rules_are_in_the_readme() -> None:
    readme = _flat("docs/archetypes/README.md")
    start = readme.index("## Driver-facing rules")
    section = readme[start : readme.index(" ## ", start + 4)]
    assert re.match(r"## Driver-facing rules Seventeen named rules", section)
    assert "Twelve named rules" not in readme
    order = [
        section.index(f"- **{name}.**")
        for name in ("Named statistic", "Undo", "Secrets", "No side effects")
    ]
    assert order == sorted(order)
    for sentence in (
        "What a test creates, a member or a stated value removes",
        "valid for writing back to the device it was read from",
        "The driver never sets that setting itself",
        "can anything else on the device depend on it?",
        "A removal the reversible-writes proposal "
        "(`docs/proposals/2026-12-11-reversible-writes.md`) adds or changes",
    ):
        assert sentence in section
    assert "A removal this proposal" not in section
    assert (
        "An error may show a value the caller passed or the device returned, a secret among"
        " them: the contract does not ask a driver to keep secrets out of error text." in readme
    )
    assert (
        "What a test run keeps of its errors, its logs and its read results is the concern of"
        " the test execution (the maintainer's decisions of 2026-12-16 on quoting a held line"
        " and on secrets)." in readme
    )
    assert (
        'An error may carry a secret the caller passed or the device returned ("Error text");'
        " keeping it out of run logs that are shared is the concern of the test execution."
        in section
    )
    assert "No error holds a secret" not in readme
    assert "The secret stays out of `repr`. A write" in section
    assert "out of every error" not in readme
    assert (
        "A device-side error names the object by its key and the field; it may quote the line"
        " the device holds or the reply the device gave." in readme
    )
    assert "never quotes a whole line" not in readme
    wifi_bss = importlib.import_module("testprotocols.wifi_bss")
    create_bss = _doc(wifi_bss.WifiBss.create_bss)
    assert "The error names the parameter. With any other mode" in create_bss
    assert "never holds the passphrase" not in create_bss
    readme_rules = (
        'The exception is a removal whose member\'s docstring states a refusal under "Undo" (the'
        " maintainer's decisions of 2026-12-14, item 5, and 2026-12-15): there that refusal"
        " governs, and nothing is sent while the object holds state no read reports"
        " or state the read cannot state.",
        "Such an object is then neither read nor removed through the contract; there is no way"
        " out through the contract, and it is put right on the device by other means.",
        "a write that has to read an object holding such malformed text to keep or change it"
        " fails with the no-acknowledgement error, since the read it needs fails, while a removal"
        " of it is refused per value (`NotSupportedError`), since the driver could send it but"
        " could not put the object back.",
        'The class of a write that would keep or change an "Ambiguous object" is the one its'
        " member's docstring states.",
        'except where the removal\'s docstring states a refusal under "Undo"',
    )
    for sentence in readme_rules:
        assert sentence in readme, sentence
    assert "a write that has to read the object to keep or change it" not in readme
    whole_list = (
        "A whole-list write that would drop the object only by leaving it out is not such a"
        " removal: over an object holding such malformed text it fails as above, and over an"
        ' "Ambiguous object" its class is the one its member\'s docstring states.'
    )
    assert whole_list in readme
    assert "is not such a removal and fails as above" not in readme
    changelog = _flat("CHANGELOG.md")
    assert "leaving it out fails as above" not in changelog
    assert whole_list[0].lower() + whole_list[1:] in changelog
    assert (
        "Migration: raise the no-acknowledgement error on such an object's reads and writes"
        not in (changelog)
    )
    assert (
        "Migration: raise the no-acknowledgement error on such an object's reads, and on a write"
        " that would keep or change an object holding such malformed text; give a write that would"
        ' keep or change an "Ambiguous object" the class its member\'s docstring states;'
        in changelog
    )
    assert "a write that has to read the object to keep or change it" not in changelog
    assert (
        "a write that has to read an object holding such malformed text to keep or change it"
        " fails with the no-acknowledgement error; the class of a write that would keep or change"
        ' an "Ambiguous object" is the one its member\'s docstring states.' in changelog
    )
    from testprotocols.access_lists import AccessLists
    from testprotocols.bgp import Bgp
    from testprotocols.firewall_zones import FirewallZones
    from testprotocols.gateway_redundancy import GatewayRedundancy
    from testprotocols.interface_dhcp import InterfaceDhcp
    from testprotocols.ospf import Ospf
    from testprotocols.routed_interfaces import RoutedInterfaces
    from testprotocols.static_routes import StaticRoutes
    from testprotocols.traffic_shaping import TrafficShaping

    no_way = "there is no way out through the contract"
    # the phrase follows the refusal it closes
    for member, refusal in (
        (InterfaceDhcp.set_interface_dhcp, "or state the read cannot state; "),
        (TrafficShaping.set_shaping_rules, "or state the read cannot state; "),
        (
            StaticRoutes.remove_static_route,
            "(an entry the record cannot state), and nothing is removed; ",
        ),
        (RoutedInterfaces.remove_interface, "naming it, or state the read cannot state; "),
        (GatewayRedundancy.remove_group, "a name), naming it, or state the read cannot state; "),
        (Bgp.set_bgp_config, "included, or state the read cannot state; "),
        (Ospf.set_ospf_config, "included, or state the read cannot state; "),
        (FirewallZones.delete_zone, "naming the pair, or state the read cannot state; "),
        (FirewallZones.remove_forwarding, "or state the read cannot state; "),
    ):
        assert refusal + no_way in _doc(member), member
    bound = _doc(AccessLists.set_bound_list)
    assert '"No side effects"), or state the read cannot state.' in bound
    assert "as ``get_bound_list`` states. In both cases " + no_way in bound
    # every place that lists the rule names after "Named statistic" names the three
    listings = list(re.finditer(r'"Named statistic"', readme))
    assert len(listings) >= 2
    for hit in listings:
        assert '"Undo", "Secrets" and "No side effects"' in readme[hit.end() : hit.end() + 200]


def test_p1_question_8_carries_no_side_effects() -> None:
    questions = _flat("docs/proposals/README.md")
    assert (
        "no driver could ever show that it worked. A write changes nothing "
        "its paired read does not show"
    ) in questions


def test_p1_flow_export_takes_its_leftovers_away() -> None:
    from testprotocols.flow_export import FlowExport

    doc = _doc(FlowExport.set_flow_export)
    assert "``None`` takes away" in doc
    assert "the collector port and source address" in doc
    assert "returns them to the device's documented default" in doc


# --- P10: the tagged secret; SnmpCommunity, AaaServerConfig, the AaaClient server order ---


def test_p10_secret() -> None:
    from testprotocols.models import Secret, SecretForm
    from testprotocols.models import networking as home

    assert Secret is home.Secret and SecretForm is home.SecretForm
    assert {m.name: m.value for m in SecretForm} == {
        "CLEAR": "clear",
        "DEVICE_STORED": "device_stored",
        "UNREADABLE": "unreadable",
    }
    assert _frozen(Secret)
    assert _fields(Secret) == [("form", "SecretForm", M), ("text", "str | None", None)]
    assert "hunter2" not in repr(Secret(SecretForm.CLEAR, "hunter2"))
    assert "__post_init__" not in vars(Secret)
    assert Secret(SecretForm.UNREADABLE, "x").text == "x"
    assert "*text* is left out of ``repr``. A family" in _doc(Secret)
    assert "no error holds it" not in _doc(Secret)
    assert "malformed on a write (``ValueError``)" in _doc(Secret)


def test_p10_snmp_community_name_is_a_secret() -> None:
    from testprotocols.models import Secret, SecretForm, SnmpAccess, SnmpCommunity
    from testprotocols.snmp_agent import SnmpAgent

    assert _fields(SnmpCommunity)[0][:2] == ("name", "Secret")
    community = SnmpCommunity(Secret(SecretForm.CLEAR, "public-text"), SnmpAccess.READ_ONLY)
    assert "public-text" not in repr(community)
    for member in (SnmpAgent, SnmpAgent.set_communities, SnmpAgent.get_communities):
        doc = _doc(member)
        assert "without their names" not in doc
        assert "``name=None`` on every family" not in doc
    assert "malformed (``ValueError``" in _doc(SnmpAgent.set_communities)
    assert "in a ``lossy:`` line" in _doc(SnmpAgent.set_communities)


def test_p10_aaa_server_config_secret() -> None:
    from testprotocols.models import AaaServerConfig, RadiusServerConfig, Secret, SecretForm

    assert RadiusServerConfig is AaaServerConfig
    assert _fields(AaaServerConfig)[-2] == ("secret", "Secret", Secret(SecretForm.UNREADABLE))
    last = dataclasses.fields(AaaServerConfig)[-2]
    assert last.kw_only is True and last.repr is False
    released = AaaServerConfig("rad-1", "192.0.2.10", 1812, 1813)
    assert released == AaaServerConfig("rad-1", "192.0.2.10", 1812, 1813)
    assert released.secret == Secret(SecretForm.UNREADABLE)
    assert "intentionally absent" not in _doc(AaaServerConfig)


def test_p10_aaa_client_members() -> None:
    from testprotocols.aaa_client import AaaClient
    from testprotocols.operator_login import OperatorLogin as O

    add = inspect.signature(AaaClient.add_server).parameters["secret"]
    upd = inspect.signature(AaaClient.update_server).parameters["secret"]
    assert str(add.annotation) == "str | Secret"
    assert str(upd.annotation) == "str | Secret | None" and upd.default is None
    assert {"get_server_order", "set_server_order"} <= protocol_attrs(AaaClient)
    get_sig = inspect.signature(AaaClient.get_server_order)
    set_sig = inspect.signature(AaaClient.set_server_order)
    assert list(get_sig.parameters) == ["self", "protocol"]
    assert str(get_sig.parameters["protocol"].annotation) == "AaaProtocol"
    assert get_sig.parameters["protocol"].default is inspect.Parameter.empty
    assert str(get_sig.return_annotation) == "list[str] | None"
    assert list(set_sig.parameters) == ["self", "protocol", "names"]
    assert str(set_sig.parameters["protocol"].annotation) == "AaaProtocol"
    assert str(set_sig.parameters["names"].annotation) == "list[str]"
    setter = _doc(AaaClient.set_server_order)
    assert "*names* holds every held server of *protocol* once" in setter
    assert "a held server of it left out is refused per value" in setter
    assert "a name given twice is malformed (``ValueError``)" in setter
    assert "a name the device does not hold raises ``KeyError``" in setter
    assert "a name held as a server of the other protocol" in setter
    assert "``OperatorLogin.set_login_order``" in setter
    assert "first writes a login order without those servers" in setter
    getter = _doc(AaaClient.get_server_order)
    assert "the family holds one order for this protocol" in getter
    assert "``[]`` where the family holds such an order and no server of this protocol" in getter
    assert (
        "``None`` where the family holds servers of this protocol but no order of its own"
        " across them"
    ) in getter
    assert "it has no client for the protocol" in getter
    assert "never reads ``None`` or ``[]`` for either" in getter
    assert "answers that protocol with its list and refuses the other" in getter
    assert "the other protocol's read and write are unaffected" in getter
    for member in (AaaClient.get_server_order, AaaClient.set_server_order):
        assert "device-wide" not in _doc(member)
        assert "for every service that uses them" not in _doc(member)
    for login_member in (O.get_login_order, O.set_login_order):
        assert "every service using them" not in _doc(login_member)
        assert "``AaaClient.get_server_order(protocol)``" in _doc(login_member)
    assert "accounting destination" in _doc(AaaClient.remove_server)

    class Released:
        def add_server(self) -> None: ...
        def update_server(self) -> None: ...
        def remove_server(self) -> None: ...
        def list_servers(self) -> None: ...
        def get_server(self) -> None: ...
        def test_server_reachable(self) -> None: ...

    assert not isinstance(Released(), AaaClient)


# --- P2: StaticRoute is one record per next hop; the key form of remove_static_route ---


def test_p2_record() -> None:
    from testprotocols.models import StaticRoute

    # the static-route base fields (proposal 2026-12-17) follow ``distance``
    assert _fields(StaticRoute)[:7] == [
        ("destination_cidr", "str", M),
        ("gateway", "str | None", M),
        ("interface", "str | None", M),
        ("vrf", "str | None", None),
        ("name", "str | None", None),
        ("probe", "str | None", None),
        ("distance", "int | None", None),
    ]
    assert all(f.kw_only for f in dataclasses.fields(StaticRoute))
    built: dict[str, object] = {
        "destination_cidr": "192.0.2.0/24",
        "gateway": "198.51.100.1",
        "interface": None,
    }
    route = StaticRoute(**built)  # type: ignore[arg-type]  # built from a dict on purpose
    assert (route.vrf, route.name, route.probe, route.distance) == (None, None, None, None)
    record = _doc(StaticRoute)
    assert (
        "``None`` means none is configured on the entry and the device default applies, or that"
        " the family's entry holds no distance; it never means that the value was not read or"
        " cannot be stated." in record
    )
    assert "it has no other meaning" not in record
    assert "keeps its released reading" not in record
    assert "is also read where only a per-route preference is held" not in record
    assert "On every family of that kind a held per-route preference is an entry the read" in record
    with pytest.raises(TypeError):
        StaticRoute("office", "192.0.2.0/24", "198.51.100.1")  # type: ignore[misc]  # released positional form
    with pytest.raises(TypeError):
        StaticRoute(destination_cidr="192.0.2.0/24", next_hop="198.51.100.1")  # type: ignore[call-arg]  # released field name
    with pytest.raises(TypeError):
        StaticRoute(destination_cidr="192.0.2.0/24", gateway="198.51.100.1")  # type: ignore[call-arg]  # interface omitted
    doc = _doc(StaticRoute)
    for phrase in (
        "one destination and one next hop",
        "both ``None`` is malformed (``ValueError``)",
        "a label, not a key",
        "in the family's own scale",
        "never scaled to a neutral range",
    ):
        assert phrase in doc, phrase
    assert "takes the destination prefix as the name" not in doc


def test_p2_remove_static_route_signature() -> None:
    from testprotocols.static_routes import StaticRoutes

    params = inspect.signature(StaticRoutes.remove_static_route).parameters
    assert list(params) == ["self", "name", "vrf", "destination_cidr", "gateway", "interface"]
    keyword_only = [p.name for p in params.values() if p.kind is inspect.Parameter.KEYWORD_ONLY]
    assert keyword_only == ["destination_cidr", "gateway", "interface"]
    defaults = [p.default for name, p in params.items() if name != "self"]
    assert defaults[:3] == [None, None, None]
    assert defaults[3] is Ellipsis and defaults[4] is Ellipsis


def test_p2_docstrings() -> None:
    from testprotocols.static_routes import StaticRoutes

    remove = _doc(StaticRoutes.remove_static_route)
    for phrase in (
        "omitting either in the key form is a ``ValueError``",
        "Exactly one of *name* and *destination_cidr*",
        "refused per value (``NotSupportedError``, naming the entries, nothing removed) where two"
        " or more answer",
        "Deprecated: *name*; pass the key (*destination_cidr*, *gateway*, *interface* and *vrf*)."
        " At removal *name* goes and the member takes the key alone, keyword-only. Removal not"
        " before the first release 6 months after the release that deprecates it.",
        "The key form is also refused per value (``NotSupportedError``), naming the entry, where"
        " ``list_static_routes`` would raise over the entry that answers",
        '("Nothing picked"), since a name is a label: the key form removes each of them by its'
        " key.",
        "The name form too is refused per value (``NotSupportedError``), naming the entry, where"
        " ``list_static_routes`` would raise over the entry that answers, and nothing is removed",
    ):
        assert phrase in remove, phrase
    add = _doc(StaticRoutes.add_static_route)
    assert "Changing a next hop is a removal and an add" in add
    assert "naming the siblings" in add
    listing = _doc(StaticRoutes.list_static_routes)
    assert "one record per next hop" in listing
    assert "several next hops" not in listing
    assert "share one ``(vrf, name)``" not in listing
    assert (
        "So does an entry holding a setting off its documented default that the record cannot"
        " state (a second ranking beside the distance, or a liveness check bound to the route,"
        " say), the error naming the entry and the setting (``GAPS.md``, 2026-12-15;"
        ' ``docs/archetypes/README.md``, "Error text");'
        ' such an entry is never left out of the read (the leaving out "Read and write reach"'
        " allows for a meaning-changing parameter does not apply here)." in listing
    )
    assert "never its value" not in listing
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert (
        "## 2026-12-15 — `StaticRoute`: the settings an entry holds that the record cannot" in gaps
    )
    assert "a white-box method on the static-routes capability" in gaps


# --- Static-route base fields (proposal 2026-12-17, P1 and P2), beside the pins of P2 ---


def test_static_route_base_fields_record_docstring() -> None:
    from testprotocols.models import StaticRoute

    doc = _doc(StaticRoute)
    tag = doc[doc.index("``tag`` is the numeric route tag") : doc.index("``enabled`` is the")]
    for phrase in (
        "the value routing policy and redistribution match on, ``1`` to ``4294967295``",
        "it never means that the tag was not read",
        "A read never reports ``0``: a family whose form states ``0`` for no tag reads ``None``",
        "``0`` or a value outside the range is malformed (``ValueError``) on every family",
        "A write of ``None`` removes a held tag",
        "A family whose entry holds no tag refuses any other value per value",
        "It is not part of the key",
        "a record holding both is one the read cannot state",
        "A tag held above the route",
        "a list of string labels are not this field",
    ):
        assert phrase in tag, phrase
    enabled = doc[doc.index("``enabled`` is the entry's own administrative state") :]
    for phrase in (
        "``False`` means the device holds the entry in its configuration switched off; ``True``"
        " otherwise, also on a family whose entry has no such setting",
        "It is not whether the route is installed (``RoutingRead``)",
        "or which a probe withdrew, reads ``True``",
        "A family that cannot switch an entry off refuses ``False`` per value",
        "Where a family holds the state per route, every record of the route reads it",
        "never ``enabled=False``",
        "The range of ``tag`` is checked by each driver, not by the record",
    ):
        assert phrase in enabled, phrase
    assert "__post_init__" not in vars(StaticRoute)


def test_static_route_base_fields_member_docstrings() -> None:
    from testprotocols.static_routes import StaticRoutes

    add = _doc(StaticRoutes.add_static_route)
    assert (
        "updates its non-key fields (``name``, ``probe``, ``distance``, ``tag``, ``enabled``) in"
        " place" in add
    )
    assert "(a name, a distance, a tag, the administrative state)" in add
    assert "(a name, a distance), a write" not in add
    assert (
        "A ``tag`` of ``0`` or outside ``1`` to ``4294967295`` is malformed (``ValueError``) on"
        " every family, before anything is sent." in add
    )
    assert (
        "A ``tag`` other than ``None``, or ``enabled=False``, on a family whose entry cannot hold"
        " it is refused per value (``NotSupportedError``) before anything is sent" in add
    )
    listing = _doc(StaticRoutes.list_static_routes)
    assert "(a route tag, or the entry switched off" not in listing
    assert (
        "(a second ranking beside the distance, or a liveness check bound to the route, say)"
        in listing
    )
    assert (
        "A numeric route tag and the entry's own administrative state are reported"
        " (``StaticRoute.tag``, ``enabled``). A driver that does not yet state the tag raises over"
        " an entry that holds one, as does every driver over an entry that takes its tag from a"
        " setting held above the route, the error naming that setting." in listing
    )
    remove = _doc(StaticRoutes.remove_static_route)
    assert (
        "The removal is refused per value (``NotSupportedError``) while the entry holds a setting"
        " the record does not report" in remove
    )


# --- P3: RoutedInterfaces: remove_interface, the empty address, the interface service state ---


def test_p3_interface_service() -> None:
    from testprotocols import models
    from testprotocols.models.switch_routing import InterfaceService

    assert models.InterfaceService is InterfaceService
    assert _frozen(InterfaceService)
    assert _fields(InterfaceService) == [
        ("name", "str", M),
        ("enabled", "bool", M),
        ("interfaces", "tuple[str, ...]", M),
    ]


def test_p3_members() -> None:
    from testprotocols.routed_interfaces import RoutedInterfaces

    names = {"remove_interface", "list_interface_services", "set_interface_service_enabled"}
    assert names <= protocol_attrs(RoutedInterfaces)
    hints = inspect.signature(RoutedInterfaces.list_interface_services).return_annotation
    assert str(hints) == "list[InterfaceService] | None"
    assert str(inspect.signature(RoutedInterfaces.remove_interface).return_annotation) == "None"
    assert list(inspect.signature(RoutedInterfaces.remove_interface).parameters) == ["self", "name"]
    assert list(inspect.signature(RoutedInterfaces.set_interface_service_enabled).parameters) == [
        "self",
        "service",
        "enabled",
    ]

    class Released:
        def list_interfaces(self) -> None: ...
        def get_interface(self) -> None: ...
        def set_interface(self) -> None: ...

    assert not isinstance(Released(), RoutedInterfaces)


def test_p3_docstrings() -> None:
    from testprotocols.models import RoutedInterface
    from testprotocols.routed_interfaces import RoutedInterfaces

    write = _doc(RoutedInterfaces.set_interface)
    for phrase in (
        "holds no primary address, and the driver removes a held one",
        "One of the two empty and the other not is malformed (``ValueError``)",
        "does not stop the client",
        "a form that removes every address of the interface at once is not used",
    ):
        assert phrase in write, phrase
    remove = _doc(RoutedInterfaces.remove_interface)
    for phrase in (
        "A physical port",
        "naming that member",
        "the driver puts nothing back",
        "a physical port is not removed through the contract, and its way back is the found record"
        " written back with ``set_interface``",
        "Where the family builds an aggregate interface through ``LinkAggregation``, its removal"
        " is ``LinkAggregation.remove_group``'s: a family that refuses it here names that member."
        " A family may also remove an aggregate interface here.",
    ):
        assert phrase in remove, phrase
    assert (
        "A port the device holds in layer-2 (switching) mode is no routed interface. A write naming"
        " such a port is refused per value (``NotSupportedError``), naming the port, and nothing is"
        " sent. Where the archetype composes ``SwitchPorts``, a routed port is asked for with"
        ' ``SwitchPorts.set_port`` and ``PortMode.ROUTED`` (a routed / "no-switchport" physical'
        " port), where the family writes that mode. A family that cannot return a routed port to"
        " a layer-2 mode through the contract refuses that mode per value, and on it a routed port"
        " cannot be asked for through the contract." in write
    )
    from testprotocols.models.switch import PortMode

    port_mode = _doc(PortMode)
    assert (
        "``ACCESS`` and ``TRUNK`` are universal — all managed-switch drivers must support them,"
        " save the per-value refusal below over a port held routed." in port_mode
    )
    assert (
        "A layer-3 family that cannot return a routed port to a layer-2 mode through the contract"
        " refuses ``ROUTED`` per value (``NotSupportedError``) over a port held in layer-2 mode; a"
        " port the device already holds routed reads ``ROUTED``, and ``ACCESS`` or ``TRUNK`` over"
        " it is refused per value." in port_mode
    )
    assert "no member of the contract changes a port's mode" not in write
    assert "An aggregate interface is ``LinkAggregation``'s object" not in remove
    changelog = _flat("CHANGELOG.md")
    assert "on a family on which no member changes a port's mode" not in changelog
    assert "family that refuses an aggregate interface here, the refusal names" not in changelog
    assert (
        "where the family builds an aggregate interface through `LinkAggregation`, a refusal here"
        " names `LinkAggregation.remove_group`, and a family may also remove it here;" in changelog
    )
    assert (
        "a write naming it is refused per value, and nothing is sent; where the archetype composes"
        " `SwitchPorts`, a routed port is asked for with `SwitchPorts.set_port` and"
        " `PortMode.ROUTED`, where the family writes that mode; a family that cannot return a"
        " routed port to a layer-2 mode through the contract refuses that mode per value, and"
        " `ACCESS` or `TRUNK` over a port the device holds routed." in changelog
    )
    services = _doc(RoutedInterfaces.list_interface_services)
    for phrase in (
        "``None`` means the family holds its routed interfaces in no service with a state of "
        "its own",
        'never reads ``None`` for "not read"',
    ):
        assert phrase in services, phrase
    assert "the interface's own state only" not in _doc(RoutedInterface)


# --- P4: GatewayRedundancy: remove_group; virtual addresses, priority, preemption ---


def test_p4_record() -> None:
    from testprotocols.models import RedundancyGroup, RedundancyRole

    flds = dataclasses.fields(RedundancyGroup)
    assert [f.name for f in flds] == [
        "group_id",
        "virtual_ip",
        "role",
        "interface",
        "secondary_virtual_ips",
        "priority",
        "preempt",
        "enabled",  # own state per object, P8
    ]
    assert [str(f.type) for f in flds[4:7]] == ["tuple[str, ...]", "int | None", "bool | None"]
    for f in flds[4:7]:
        assert f.default is M and f.default_factory is M
        assert f.kw_only
    assert not any(f.kw_only for f in flds[:4])
    with pytest.raises(TypeError):
        RedundancyGroup(1, "192.0.2.1", RedundancyRole.PRIMARY, "vlan10")  # type: ignore[call-arg]  # released form
    group = RedundancyGroup(
        1,
        "192.0.2.1",
        RedundancyRole.PRIMARY,
        "vlan10",
        secondary_virtual_ips=(),
        priority=None,
        preempt=None,
    )
    assert group.secondary_virtual_ips == ()


def test_p4_members() -> None:
    from testprotocols.gateway_redundancy import GatewayRedundancy

    assert "remove_group" in protocol_attrs(GatewayRedundancy)
    sig = inspect.signature(GatewayRedundancy.remove_group)
    assert list(sig.parameters) == ["self", "group_id", "interface"]
    assert str(sig.parameters["interface"].annotation) == "str | None"
    assert sig.parameters["interface"].default is inspect.Parameter.empty
    assert str(sig.return_annotation) == "None"


def test_p4_docstrings() -> None:
    from testprotocols.gateway_redundancy import GatewayRedundancy
    from testprotocols.models import RedundancyGroup, RedundancyGroupStatus

    record = _doc(RedundancyGroup)
    for phrase in (
        '``()`` means the group holds no further address, never "not read"',
        "refused per value (``NotSupportedError``, naming the number and the role)",
        "a written value always reads back as written",
        "``None`` means the same for ``priority`` and ``preempt``",
    ):
        assert phrase in record, phrase
    cls = _doc(GatewayRedundancy)
    assert "reads back with its first" not in cls
    assert "``RedundancyGroup.priority``" in _doc(RedundancyGroupStatus)
    assert "priority and preemption" in _doc(RedundancyGroupStatus)
    assert "sets neither" not in _doc(GatewayRedundancy.get_group_status)
    remove = _doc(GatewayRedundancy.remove_group)
    assert "the full key" in remove
    assert "(authentication, timers, a tracked object, a name)" in remove


def test_p4_a_group_no_member_removes_is_not_created() -> None:
    # The maintainer's decision of 2026-12-17: where a family refuses remove_group, set_group
    # refuses to create a group, and a group the device holds stays writable.
    from testprotocols.gateway_redundancy import GatewayRedundancy

    write = _doc(GatewayRedundancy.set_group)
    for phrase in (
        "A family that refuses the ``remove_group`` member refuses a write that would create a"
        " group (``NotSupportedError``, naming the group; nothing is sent)",
        "The create is refused where the next paragraph says.",
        '"Undo" (``docs/archetypes/README.md``) refuses the write before it starts rather than'
        " state the loss",
        "A write onto a group the device already holds is not refused for this",
    ):
        assert phrase in write, phrase
    remove = _doc(GatewayRedundancy.remove_group)
    assert "its ``set_group`` refuses to create a group" in remove
    assert "so that no group is created that no member removes" in remove
    assert "both refusals lift together" in remove
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert 'a stated gap against "Undo", lifted with the refusal' not in gaps
    assert "no family can create a group that no member of the contract removes" in gaps
    proposal = _flat("docs/proposals/2026-12-11-reversible-writes.md")
    note = proposal[proposal.index("*Note (2026-12-17), to item P4 above:*") :]
    assert "the maintainer's decision" in note
    assert "`remove_group` is refused on 1 of 8 router families" in note
    same_os = '"each form taken from the same operating system on another release or platform"'
    assert same_os.strip('"') in _flat_section(proposal, "## Device checks")
    for text in (note, gaps):
        assert same_os in text
        assert "stay open within device check 4 on that family" in text
        assert "administratively down" in text
    assert "note N3 of that review" in note
    assert "built on 3 of 7 (2 before) and refused on 4 of 7 (5 before)" in note
    assert "and on 4 of the 7 switch families: on 3 whose cited pages show no" in gaps
    assert "check 4 reads 19 yes, 0 no, 10 open, 29 rows" in proposal
    assert "all checks 86 yes, 27 no, 145 open, 258 rows" in proposal
    switch = _flat("docs/architecture/l3-switch-protocol-design.md")
    assert "`remove_group` is built on 3 of 7" in switch and "refused on 4 of 7" in switch
    assert same_os in switch
    m99 = next(r for r in _manifest_rows() if r[0] == "M99")
    assert m99[4].startswith(
        "documented per-method unsupported case (7 of 8 router families; 2 of 3 trigger families"
    )
    assert "6 of 8 and 1 of 3 before" in m99[4]
    assert "amended 2026-12-17" in m99[6]
    design = _flat("docs/architecture/managed-router-protocol-design.md")
    paragraph = design[design.index("**2026-12-17 — the group removal.**") :]
    paragraph = paragraph[: paragraph.index("## Review record")]
    assert "Row M99 counts 7 of 8 router families and 2 of 3 trigger families" in paragraph
    assert "its placement stands" in paragraph
    changelog = _flat("CHANGELOG.md")
    package = changelog.index("### testprotocols ", changelog.index("## [Unreleased]"))
    start = changelog.index("#### Breaking for driver authors", package)
    breaking = changelog[start : changelog.index(" #### ", start + 5)]
    row = breaking[
        breaking.index(
            "- **protocol member** `testprotocols.gateway_redundancy:GatewayRedundancy.set_group`"
        ) :
    ]
    row = row[: row.index(" - **")]
    assert "a write that would create a group is refused" in row
    assert "P4; PR #127." in row


def _flat_section(text: str, heading: str) -> str:
    start = text.index(heading)
    return text[start : text.index(" ## ", start + len(heading))]


# --- P5: FirewallZones: remove_forwarding, the zone firewall switch ---


def test_p5_members() -> None:
    from testprotocols.firewall_zones import FirewallZones

    attrs = protocol_attrs(FirewallZones)
    for name in ("remove_forwarding", "get_zone_firewall_enabled", "set_zone_firewall_enabled"):
        assert name in attrs, name
    sig = inspect.signature(FirewallZones.remove_forwarding)
    assert list(sig.parameters) == ["self", "src_zone", "dst_zone"]
    assert [str(sig.parameters[n].annotation) for n in ("src_zone", "dst_zone")] == ["str", "str"]
    assert str(sig.return_annotation) == "None"
    assert str(inspect.signature(FirewallZones.get_zone_firewall_enabled).return_annotation) == (
        "bool | None"
    )
    sig = inspect.signature(FirewallZones.set_zone_firewall_enabled)
    assert list(sig.parameters) == ["self", "enabled"]
    assert str(sig.parameters["enabled"].annotation) == "bool"
    assert str(sig.return_annotation) == "None"


# The three cases of a device-wide switch read (the maintainer's decision 2 of 2026-12-14).
_SWITCH_READ_CASES = (
    "where the family holds the switch, the read returns its state",
    "where the family's cited pages establish that it has no such switch, the read returns"
    " ``None`` and the write refuses",
    "where the cited pages neither show the switch nor establish its absence, both members"
    " raise ``NotSupportedError``",
)


def test_p5_docstrings() -> None:
    from testprotocols.firewall_zones import FirewallZones

    remove = _doc(FirewallZones.remove_forwarding)
    for phrase in (
        "``KeyError``",
        "the device's default for traffic between zones with no policy applies",
        "naming the other direction",
    ):
        assert phrase in remove, phrase
    forwarding = _doc(FirewallZones.set_forwarding)
    assert "names ``remove_forwarding``" in forwarding
    assert "also writes the other direction's action" in forwarding
    assert (
        "refused per value while a pair naming the zone holds a policy the read does not report"
        in _doc(FirewallZones.delete_zone)
    )
    read = _doc(FirewallZones.get_zone_firewall_enabled)
    assert "never raises for want of a switch" not in read
    assert "where they do not establish it" not in read
    for phrase in (
        *_SWITCH_READ_CASES,
        "raises naming the profiles",
        "only where exactly one held profile holds them",
    ):
        assert phrase in read, phrase
    # P11 of the own-state proposal ended the refusal over the zone firewall switch.
    for name in ("add_zone", "set_zone_defaults", "set_forwarding"):
        assert "set_zone_firewall_enabled" not in _doc(getattr(FirewallZones, name)), name
    defaults = _doc(FirewallZones.set_zone_defaults)
    assert "``masquerade=False``" in defaults
    assert "``NatRules.set_outbound_rules``" in defaults


# --- P6: InterfaceDhcp: the DHCP service switch, reserved ranges and DISABLED ---


def test_p6_members() -> None:
    from testprotocols.interface_dhcp import InterfaceDhcp

    attrs = protocol_attrs(InterfaceDhcp)
    for name in ("get_dhcp_service_enabled", "set_dhcp_service_enabled"):
        assert name in attrs, name
    assert str(inspect.signature(InterfaceDhcp.get_dhcp_service_enabled).return_annotation) == (
        "bool | None"
    )
    sig = inspect.signature(InterfaceDhcp.set_dhcp_service_enabled)
    assert list(sig.parameters) == ["self", "enabled"]
    assert str(sig.parameters["enabled"].annotation) == "bool"
    assert str(sig.return_annotation) == "None"


def test_p6_docstrings() -> None:
    from testprotocols.interface_dhcp import InterfaceDhcp
    from testprotocols.models.switch_routing import InterfaceDhcpConfig

    write = _doc(InterfaceDhcp.set_interface_dhcp)
    for phrase in (
        "removes the interface's server and relay configuration, its reported reserved "
        "ranges included",
        "The driver adds no range of its own",
        "then each global excluded range inside the pool's subnet",
    ):
        assert phrase in write, phrase
    assert (
        "The pool's removal is refused per value, nothing sent, naming the pool and the setting,"
        " while the pool holds a setting no read reports or state the read cannot state" in write
    )
    assert "wherever the family keeps it" in _doc(InterfaceDhcpConfig)
    assert "refused per value while the device holds any, naming what is held" not in _doc(
        InterfaceDhcp.set_dhcp_service_enabled
    )
    assert "naming ``set_dhcp_service_enabled``" not in write
    dhcp_read = _doc(InterfaceDhcp.get_dhcp_service_enabled)
    assert "``None`` where the family has no such switch" in dhcp_read
    assert "never raises for want of a switch" not in dhcp_read
    assert "where they do not establish it" not in dhcp_read
    for phrase in _SWITCH_READ_CASES:
        assert phrase in dhcp_read, phrase
    for withdrawn in (
        "by construction",
        "A switch per routing instance, per server or per pool is not this switch",
    ):
        assert withdrawn not in dhcp_read, withdrawn
    assert "naming ``set_dhcp_service_enabled(False)``" not in write
    assert "by construction" not in _flat("CHANGELOG.md")


def test_the_switch_reads_state_three_cases_in_the_records() -> None:
    for path in (
        "CHANGELOG.md",
        "packages/testprotocols/GAPS.md",
        "docs/proposals/2026-12-11-reversible-writes.md",
    ):
        text = _flat(path)
        assert "where they do not establish it" not in text, path
        assert "a family whose cited pages do not establish it refuses the member" not in text, path
    for path, times in (("CHANGELOG.md", 2), ("docs/proposals/2026-12-11-reversible-writes.md", 1)):
        text = _flat(path)
        assert text.count("neither show the switch nor establish its absence") >= times, path
    assert "neither show the setting nor establish its absence" in _flat(
        "packages/testprotocols/GAPS.md"
    )
    for path in ("CHANGELOG.md", "docs/proposals/2026-12-11-reversible-writes.md"):
        text = _flat(path)
        assert "the family holds the switch" in text, path
        assert "pages establish that it has no such switch" in text, path
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "where the family holds the setting, the read returns it" in gaps
    assert (
        "where the family's cited pages establish that it holds no such setting, the read returns"
        " `None` and the write refuses" in gaps
    )
    from testprotocols.interface_dhcp import InterfaceDhcp

    assert "a fourth case beside the three ``get_dhcp_service_enabled`` states" in _doc(
        InterfaceDhcp.set_dhcp_service_enabled
    )


# --- P7: Bgp and Ospf: no process is None; enabled=False; the router IDs ---


def test_p7_the_released_removal_form_is_named_by_version() -> None:
    from testprotocols.bgp import Bgp
    from testprotocols.ospf import Ospf

    for member in (Bgp.set_bgp_config, Ospf.set_ospf_config):
        doc = _doc(member)
        assert (
            "A driver that removed the process on ``enabled=False`` in 0.13.0 and earlier sends"
            " that same form on ``None``" in doc
        ), member
        assert "before this release" not in doc, member
    assert "before this release" not in _flat("CHANGELOG.md")


def test_p7_signatures() -> None:
    from testprotocols.bgp import Bgp
    from testprotocols.ospf import Ospf

    def sig(owner: type, name: str) -> tuple[list[str], list[str], str]:
        s = inspect.signature(getattr(owner, name))
        params = [p for p in s.parameters if p != "self"]
        return params, [str(s.parameters[p].annotation) for p in params], str(s.return_annotation)

    assert sig(Bgp, "get_bgp_config") == ([], [], "BgpConfig | None")
    assert sig(Bgp, "set_bgp_config") == (["config"], ["BgpConfig | None"], "None")
    assert sig(Bgp, "get_bgp_router_id") == ([], [], "str | None")
    assert sig(Bgp, "get_configured_bgp_router_id") == ([], [], "str | None")
    assert sig(Bgp, "set_configured_bgp_router_id") == (["router_id"], ["str | None"], "None")
    assert sig(Bgp, "get_device_router_id") == ([], [], "str | None")
    assert sig(Ospf, "get_ospf_config") == ([], [], "OspfConfig | None")
    assert sig(Ospf, "set_ospf_config") == (["config"], ["OspfConfig | None"], "None")
    assert sig(Ospf, "get_ospf_router_id") == ([], [], "str | None")
    new = {
        "get_bgp_router_id",
        "get_configured_bgp_router_id",
        "set_configured_bgp_router_id",
        "get_device_router_id",
    }
    assert new <= protocol_attrs(Bgp)
    assert "get_ospf_router_id" in protocol_attrs(Ospf)


def _whole(owner: type) -> str:
    """The class docstring and every member's, read as one text."""
    return " ".join(
        [_doc(owner)] + [_doc(getattr(owner, name)) for name in sorted(protocol_attrs(owner))]
    )


def test_p7_docstrings() -> None:
    from testprotocols.bgp import Bgp
    from testprotocols.models.switch_routing import OspfConfig
    from testprotocols.ospf import Ospf

    for write in (Bgp.set_bgp_config, Ospf.set_ospf_config):
        doc = _doc(write)
        assert "on a device that holds none it sends nothing" in doc, write
        assert "the process is held and switched off" in doc, write
    for write, name, read in (
        (Bgp.set_bgp_config, "set_bgp_config", Bgp.get_bgp_config),
        (Ospf.set_ospf_config, "set_ospf_config", Ospf.get_ospf_config),
    ):
        doc = _doc(write)
        assert (
            "whose never-configured state is on no cited page, ``" + name + "(None)`` is refused"
            " per value (``NotSupportedError``)" in doc
        ), name
        assert "the family's driver states the gap, naming the page or device check" in doc
        assert "shared beyond the managed object is read and never written" in doc, name
        assert "a write whose value differs from the held one is refused per value" in doc, name
        assert "A write equal to the held state sends nothing" in doc, name
        assert "the read never returns ``None``" in _doc(read), name
    assert "on every family" not in _doc(Bgp.get_bgp_config)
    bgp_write = _doc(Bgp.set_bgp_config)
    assert (
        "On a family whose only off state carries AS 0, ``enabled=False`` is accepted with AS 0"
        in bgp_write
    )
    assert "refused per value with any other AS" in bgp_write
    assert "no operation removes the process" not in _doc(Ospf.set_ospf_config)
    assert "inherited profile" not in _doc(Ospf.set_ospf_config)
    assert (
        "On a family on which no operation removes the BGP process (its pages describe an omitted"
        " part as following an inherited profile), ``set_bgp_config(None)`` is refused per value"
        in bgp_write
    )
    assert "no operation removes the OSPF process" not in _flat("CHANGELOG.md")
    assert "on which no operation removes the BGP process" in _flat("CHANGELOG.md")
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert (
        "on 1 appliance `Bgp` family and the 1 switch `Ospf` family the never-configured state"
        in gaps
    )
    assert "on 1 appliance `Bgp` family no operation removes the section" in gaps
    proposal = _flat("docs/proposals/2026-12-11-reversible-writes.md")
    assert (
        "the refusal of `None` because no operation removes the section is that of 1 appliance"
        " `Bgp` family" in proposal
    )
    assert "a record with AS 0 that holds neighbours or networks reads switched off" in _doc(
        Bgp.get_bgp_config
    )
    changelog = _flat("CHANGELOG.md")
    assert "`None` where the device holds no process, on every family" not in changelog
    assert "whose never-configured state is on no cited page, the read never returns" in changelog
    assert "`enabled=False` is accepted only with AS 0 and refused per value with any other AS" in (
        changelog
    )
    assert "a device that removes a disabled" not in _whole(Bgp)
    assert "``enabled=False``, AS 0 and no neighbours or networks" not in _whole(Bgp)
    assert "a device that chooses a router ID reports it" not in _whole(Ospf)
    assert "with no router ID, areas or interfaces" not in _whole(Ospf)
    record = _doc(OspfConfig)
    assert "the configured router ID only" in record
    assert "``get_device_router_id``" in record
    assert "a device that chooses a router ID reports it" not in record
    assert "configured or chosen by the device; ``None`` where no OSPF process runs" in _doc(
        Ospf.get_ospf_router_id
    )
    configured = _doc(Bgp.set_configured_bgp_router_id)
    assert "naming ``set_bgp_config``" in configured
    assert "refused per value while the other protocol's process is held" in configured
    device = _doc(Bgp.get_device_router_id)
    assert "outside any one protocol's context" in device
    assert "is stated on ``OspfConfig``" in device
    assert "on every family, so this member" not in device
    assert "No write is added" not in device


def test_p7_register_row() -> None:
    register = (_ROOT / "packages/testprotocols/DEPRECATIONS.md").read_text("utf-8")
    rows = [line for line in register.splitlines() if line.startswith("| `")]
    for name in (
        "| `RoutedInterface.ip_address` ",
        "| `RoutedInterface.subnet` ",
        "| `testprotocols.static_routes:StaticRoutes.remove_static_route(name)` ",
    ):
        assert len([r for r in rows if r.startswith(name)]) == 1, name
    (row,) = [r for r in rows if r.startswith("| `OspfConfig.router_id`")]
    assert "`None` none configured (announced)" in row
    assert "chooses or publishes" not in row


# --- P8: OperatorLogin per level, nothing configured, the AAA model, the remote-login lines ---


def test_p8_signatures() -> None:
    import typing

    from testprotocols.models.router import RemoteLoginAuth, RemoteLoginLine
    from testprotocols.operator_login import OperatorLogin as O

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
    for name in (
        "get_command_authorization",
        "set_command_authorization",
        "get_accounting",
        "set_accounting",
    ):
        level = inspect.signature(getattr(O, name)).parameters["level"]
        assert level.kind is inspect.Parameter.KEYWORD_ONLY, name
        assert level.default is inspect.Parameter.empty, name
        assert str(level.annotation) == "int | None", name
    for name in ("get_login_order", "set_login_order"):
        assert "level" not in inspect.signature(getattr(O, name)).parameters
    returns = {
        "get_login_order": "list[LoginSource] | None",
        "get_command_authorization": "list[LoginSource] | None",
        "get_accounting": "list[str]",
        "get_aaa_model_enabled": "bool | None",
        "get_remote_login_auth": "list[RemoteLoginLine] | None",
    }
    for name, annotation in returns.items():
        assert str(inspect.signature(getattr(O, name)).return_annotation) == annotation, name
    assert str(inspect.signature(O.set_login_order).parameters["order"].annotation) == (
        "list[LoginSource] | None"
    )
    assert str(inspect.signature(O.set_command_authorization).parameters["order"].annotation) == (
        "list[LoginSource] | None"
    )
    assert str(inspect.signature(O.set_accounting).parameters["servers"].annotation) == (
        "list[str]"
    )
    assert str(inspect.signature(O.set_aaa_model_enabled).parameters["enabled"].annotation) == (
        "bool"
    )
    assert str(inspect.signature(O.set_remote_login_auth).parameters["modes"].annotation) == (
        "dict[str, RemoteLoginAuth]"
    )
    hints = typing.get_type_hints(O.set_remote_login_auth)
    assert hints["modes"] == dict[str, RemoteLoginAuth]
    assert typing.get_type_hints(O.get_remote_login_auth)["return"] == (
        list[RemoteLoginLine] | None
    )


def test_p8_enums() -> None:
    import testprotocols.models as models
    from testprotocols.models import router
    from testprotocols.models.router import RemoteLoginAuth, RemoteLoginAuthKind, RemoteLoginLine
    from testprotocols.operator_login import OperatorLogin as O

    assert [(m.name, m.value) for m in RemoteLoginAuth] == [
        ("LOGIN_ORDER", "login_order"),
        ("PASSWORD", "password"),
        ("LOCAL_ACCOUNTS", "local_accounts"),
        ("NONE", "none"),
        ("AS_HELD", "as_held"),
    ]
    assert [(m.name, m.value) for m in RemoteLoginAuthKind] == [
        ("LOGIN_ORDER", "login_order"),
        ("PASSWORD", "password"),
        ("LOCAL_ACCOUNTS", "local_accounts"),
        ("NONE", "none"),
        ("UNKNOWN", "unknown"),
    ]
    for enum in (RemoteLoginAuth, RemoteLoginAuthKind):
        doc = _doc(enum)
        for phrase in (
            "``LOCAL_ACCOUNTS``: the line itself checks the device's local user table, whatever"
            " the login order holds",
            "``LOGIN_ORDER``: the line follows the device's login order, which may itself name"
            " the local accounts",
        ):
            assert phrase in doc, (enum.__name__, phrase)
    assert "refuses the value per value" not in _doc(RemoteLoginAuth)
    assert "have no such mode refuses ``LOCAL_ACCOUNTS`` per value" in _doc(RemoteLoginAuth)
    for enum in (RemoteLoginAuth, RemoteLoginAuthKind):
        assert (
            "``LOCAL_ACCOUNTS`` here is not the login source ``operator_login.LOCAL_ACCOUNTS``"
            in _doc(enum)
        ), enum
    import testprotocols.operator_login as operator_login

    assert "``RemoteLoginAuth.LOCAL_ACCOUNTS``" in _doc(operator_login)
    assert _frozen(RemoteLoginLine)
    assert _fields(RemoteLoginLine) == [("line", "str", M), ("auth", "RemoteLoginAuthKind", M)]
    for name in ("RemoteLoginAuth", "RemoteLoginAuthKind", "RemoteLoginLine"):
        assert getattr(models, name) is getattr(router, name)
        assert name in models.__all__
    for member in protocol_attrs(O):
        sig = inspect.signature(getattr(O, member))
        for param in sig.parameters.values():
            assert "RemoteLoginAuthKind" not in str(param.annotation), member
        assert "RemoteLoginAuth]" not in str(sig.return_annotation), member
        assert not str(sig.return_annotation).endswith("RemoteLoginAuth"), member


def test_p8_docstrings() -> None:
    from testprotocols import operator_login
    from testprotocols.operator_login import OperatorLogin as O

    assert "top privilege level" not in _flat(
        "packages/testprotocols/src/testprotocols/operator_login.py"
    )
    for read in (O.get_command_authorization, O.get_accounting):
        assert "raises naming the levels" in _doc(read)
    assert "naming the levels" in _doc(O)
    orders = (O.set_login_order, O.set_command_authorization)
    for write in orders:
        assert "``[]`` stays a ``ValueError``" in _doc(write)
    remote = _doc(O.set_remote_login_auth)
    assert "a held object left out is refused per value" in remote
    assert "sends nothing for that line" in remote
    login = _doc(O.set_login_order)
    assert "naming ``AaaClient.set_server_order``" in login
    assert "takes them away from that server" in login
    assert "first writes a login order without those servers" in login
    # The own-state proposal, round 2 (C2): the remote-login-lines refusal went.
    assert "naming the lines and ``set_remote_login_auth``" not in login
    assert "The write does not switch the remote-login lines." in login
    assert "audit flags" in _doc(O.set_accounting)
    assert "documented default" in _doc(O.set_accounting)
    model = _doc(O.get_aaa_model_enabled)
    assert "``None`` where the family has no such switch" in model
    assert "never raises for want of one" not in model
    for phrase in _SWITCH_READ_CASES:
        assert phrase in model, phrase
    assert (
        "where the cited pages neither show the switch nor establish its absence"
        " (``get_aaa_model_enabled``)" in _doc(O.set_aaa_model_enabled)
    )
    readme = _flat("docs/archetypes/README.md")
    assert (
        "For the device-wide switch reads that state three cases"
        " (`OperatorLogin.get_aaa_model_enabled`, `FirewallZones.get_zone_firewall_enabled`,"
        " `InterfaceDhcp.get_dhcp_service_enabled`), only a complete command reference, command"
        " tree, or complete reference of the feature's whole configuration tree, of the family's"
        " own operating system, that shows no such switch establishes its absence" in readme
    )
    assert "gives `None` to a family that holds no such setting" not in readme
    assert (
        "A procedure, one cited section or the listing of one hierarchy does not establish an"
        " absence" in readme
    )
    for member in (O.set_login_order, O.set_command_authorization, O.set_accounting):
        assert "no longer" not in _doc(member), member
    assert operator_login.OperatorLogin is O


# --- P9 and P12: sentences only ---


def test_p9_sentences() -> None:
    from testprotocols import site_to_site_vpn
    from testprotocols.models.sdwan_appliance import SiteToSiteVpnConfig
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    module = _doc(site_to_site_vpn)
    assert (
        "role and hubs are semantically coupled (a spoke's hubs on every family; under another"
        " role, the entries for other hubs a device in that role holds, where the family holds"
        " them)" in module
    )
    assert "(hubs are only meaningful for a spoke)" not in module
    assert (
        "the hubs a spoke connects to (and a hub's entries for other hubs, where the family"
        " holds them)" in module
    )
    assert "the hubs a spoke connects to (including" not in module

    write = _doc(SiteToSiteVpn.set_vpn_config)
    assert (
        "role, hubs (a spoke's in priority order; a hub's entries for other hubs where the"
        " family holds them and its hub-role write form is cited)," in write
    )
    assert "hubs (spoke only, priority order)" not in write
    assert (
        "reports the hubs the device holds entries for, under any role. A write carrying hubs is"
        " accepted under ``VpnRole.SPOKE``, and under ``VpnRole.HUB`` on a family whose hub-role"
        " form for an entry for another hub is cited; otherwise it is refused per value"
        " (``NotSupportedError``, naming the role). An empty hub list is accepted under every"
        " role." in write
    )
    assert "reports no hubs for any role but" not in write
    assert "whatever hubs were written" not in write
    assert "is refused per value, naming the entry, where a later held entry" in write
    assert "could not be undone" in write

    record = _doc(SiteToSiteVpnConfig)
    assert (
        "``hubs`` lists the hubs the device holds entries for, under any role; under"
        " ``VpnRole.SPOKE`` it is ordered by priority." in record
    )
    assert "is only meaningful for ``VpnRole.SPOKE``" not in record


def test_p12_sentences() -> None:
    from testprotocols.models.sdwan_appliance import ShapingRule
    from testprotocols.traffic_shaping import TrafficShaping

    rule = _doc(ShapingRule)
    assert "removes it, so the rule reads back ``NORMAL``" in rule
    assert "written as that level" in rule

    limit = _doc(TrafficShaping.set_uplink_bandwidth)
    assert "takes away what the limit write put on the uplink for that direction" in limit
    assert "removed when neither holds anything that needs it" in limit
    assert "the direction's rates and then the unbind" in limit

    rules = _doc(TrafficShaping.set_shaping_rules)
    assert "removed when neither holds anything that needs it" in rules
    assert "``set_uplink_bandwidth``" in rules
    assert (
        "``set_shaping_rules([])`` is refused per value, nothing sent, naming the rule and the"
        " setting, while what it would remove holds a setting no read reports or state the read"
        " cannot state" in rules
    )


def test_p9_p12_signatures_unchanged() -> None:
    from testprotocols.models.sdwan_appliance import ShapingRule, SiteToSiteVpnConfig
    from testprotocols.site_to_site_vpn import SiteToSiteVpn
    from testprotocols.traffic_shaping import TrafficShaping

    # the signatures at main (90ad7bb), pinned as text
    # own state per object, P4: the overlay pair's signatures moved (test_own_state.py)
    assert str(inspect.signature(SiteToSiteVpn.set_vpn_config)) == (
        "(self, config: 'SiteToSiteVpnConfig | None') -> 'None'"
    )
    assert list(inspect.signature(SiteToSiteVpn.get_vpn_config).parameters) == ["self", "form"]
    assert str(inspect.signature(TrafficShaping.set_uplink_bandwidth)) == (
        "(self, uplink: 'str', down_kbps: 'int', up_kbps: 'int') -> 'None'"
    )
    assert str(inspect.signature(TrafficShaping.set_shaping_rules)) == (
        "(self, rules: 'list[ShapingRule]') -> 'None'"
    )
    assert _fields(SiteToSiteVpnConfig) == [
        ("role", "VpnRole", M),
        ("enabled", "bool", True),  # own state per object, P4
        ("hubs", "list[VpnHub]", M),
        ("subnets", "list[VpnSubnet]", M),
    ]
    assert _fields(ShapingRule) == [
        ("name", "str", M),
        ("match_type", "L7MatchType | None", M),
        ("value", "str | None", M),
        ("bandwidth_limit_kbps", "int | None", None),
        ("dscp_tag", "int | None", None),
        ("priority", "ShapingPriority | None", None),
        ("match", "TrafficMatch | None", None),
        ("priority_level", "int | None", None),
        ("enabled", "bool", True),  # own state per object, P13
    ]


# --- P11: DeviceLifecycle.remove_image; the way back after an upgrade or a reset ---


def test_p11_member() -> None:
    from testprotocols.device_lifecycle import DeviceLifecycle

    assert "remove_image" in protocol_attrs(DeviceLifecycle)
    sig = inspect.signature(DeviceLifecycle.remove_image)
    assert list(sig.parameters) == ["self", "image_id"]
    assert sig.parameters["image_id"].annotation == "str"
    assert sig.parameters["image_id"].default is inspect.Parameter.empty
    assert sig.return_annotation == "None"


def test_p11_docstrings() -> None:
    from testprotocols.device_lifecycle import DeviceLifecycle

    remove = _doc(DeviceLifecycle.remove_image)
    assert (
        "The image the device runs and the image set to boot next are refused per value" in remove
    )
    assert "before any write" in remove
    assert "needs the caller's own copy of it" in remove
    assert "``KeyError``" in remove
    assert "``activate_image`` with the previously running image, then ``reset``" in _doc(
        DeviceLifecycle.upgrade_firmware
    )
    assert (
        "``import_configuration`` of an archive ``export_configuration`` returned before"
        in _doc(DeviceLifecycle.factory_reset)
    )
    for member in (DeviceLifecycle.activate_image, DeviceLifecycle.rollback_image):
        assert "also saves every pending configuration change" in _doc(member), member


# --- P14: NatRules, the NAT interface marks and the 1:1 uplinks ---


def test_p14_types() -> None:
    from testprotocols.models import NatInterfaceMark, NatInterfaceRole, OneToOneUplinkState

    assert [(m.name, m.value) for m in NatInterfaceRole] == [
        ("INSIDE", "inside"),
        ("OUTSIDE", "outside"),
    ]
    assert _fields(NatInterfaceMark) == [
        ("interface", "str", M),
        ("role", "NatInterfaceRole", M),
    ]
    assert _fields(OneToOneUplinkState) == [("uplink", "str", M), ("enabled", "bool", M)]
    assert _frozen(NatInterfaceMark) and _frozen(OneToOneUplinkState)


def test_p14_members() -> None:
    from testprotocols.nat_rules import NatRules

    names = {
        "get_nat_interface_marks",
        "set_nat_interface_marks",
        "get_one_to_one_uplink_states",
        "set_one_to_one_uplink_enabled",
    }
    assert names <= protocol_attrs(NatRules)
    assert str(inspect.signature(NatRules.get_nat_interface_marks)) == (
        "(self) -> 'list[NatInterfaceMark] | None'"
    )
    assert str(inspect.signature(NatRules.set_nat_interface_marks)) == (
        "(self, marks: 'list[NatInterfaceMark]') -> 'None'"
    )
    assert str(inspect.signature(NatRules.get_one_to_one_uplink_states)) == (
        "(self) -> 'list[OneToOneUplinkState] | None'"
    )
    assert str(inspect.signature(NatRules.set_one_to_one_uplink_enabled)) == (
        "(self, uplink: 'str', enabled: 'bool') -> 'None'"
    )


def test_p14_docstrings() -> None:
    from testprotocols.nat_rules import NatRules

    marks = _doc(NatRules.set_nat_interface_marks)
    assert "a held mark not listed is removed" in marks
    assert "Two entries of one interface are malformed (``ValueError``)" in marks
    assert "one entry for every uplink the device holds" in _doc(
        NatRules.get_one_to_one_uplink_states
    )
    assert "no other uplink changes" in _doc(NatRules.set_one_to_one_uplink_enabled)
    for name in (
        "set_outbound_rules",
        "set_one_to_one_rules",
        "set_one_to_many_rules",
        "set_port_forwarding_rules",
    ):
        assert "``set_nat_interface_marks``" in _doc(getattr(NatRules, name)), name
        assert "never sets it" in _doc(getattr(NatRules, name)), name
    assert "``set_one_to_one_uplink_enabled``" in _doc(NatRules.set_one_to_one_rules)
    for name in ("get_nat_interface_marks", "get_one_to_one_uplink_states"):
        assert 'never reads ``None`` for "not read"' in _doc(getattr(NatRules, name)), name


# --- P13: AccessLists, the bound list of a binding ---


def test_p13_members() -> None:
    from testprotocols.access_lists import AccessLists

    assert {"get_bound_list", "set_bound_list"} <= protocol_attrs(AccessLists)
    assert str(inspect.signature(AccessLists.get_bound_list)) == (
        "(self, binding: 'AclBinding', direction: 'AclDirection', family: 'IpFamily | None')"
        " -> 'str | None'"
    )
    assert str(inspect.signature(AccessLists.set_bound_list)) == (
        "(self, binding: 'AclBinding', direction: 'AclDirection', family: 'IpFamily | None',"
        " list_name: 'str | None') -> 'None'"
    )


def test_p13_docstrings() -> None:
    from testprotocols.access_lists import AccessLists

    get = _doc(AccessLists.get_bound_list)
    # the file-transfer slot beside SSH is out of reach, stated where the member is read
    assert (
        "``ManagementBinding(service=ManagementService.SSH)`` names the SSH slot alone: a list"
        " bound to the file-transfer slot is not reported, and no write of this capability"
        " changes it (``GAPS.md``, 2026-12-15)." in get
    )
    # one call, one slot; each None means "not divided along this axis", never "all of them"
    assert (
        "One call names exactly one slot of the device: *binding* (a ``ManagementBinding`` with"
        " its ``service``), *direction* and the address family *family*." in get
    )
    assert "*family* ``None`` means that on this family the slot is not divided by address" in get
    assert "``ManagementBinding(service=X)`` names the slot that filters service X" in get
    assert (
        "where several services share that slot, any one of them names it: the read through"
        " either returns the same list, and the write through one changes the filter of every"
        " service sharing the slot" in get
    )
    assert (
        "``ManagementBinding()`` names the slot only where one filter covers every management"
        " service; where the family holds several management slots it is refused per value"
        " (``NotSupportedError``), the message saying how the slots are divided" in get
    )
    assert (
        "*family* given where the slot is not divided by address family, or ``None`` where it"
        " is, is refused per value (``NotSupportedError``), the message saying how the family"
        " divides its slots" in get
    )
    assert "a test learns the division from the refusal" in get
    assert (
        "``set_acl`` differs: it refuses a single-service binding on a shared slot, since its"
        " rules select a service by protocol and port, so filtering the other services would"
        " be a side effect of a rule the caller did not write; this pair binds a whole"
        " existing list to a slot and writes no rule" in get
    )
    assert "by the same rule" not in get
    assert "The name is that of the list the slot holds, whoever bound it" in get
    assert "``None`` where the slot holds no list" in get
    assert "Lists in different slots of one binding are separate answers" in get
    assert "Two slots that return one name share that list" in get
    assert "two services may address one slot" in get
    assert "Two bindings that return one name" not in get
    assert (
        "Where the slot holds more than one list in *direction*, the read raises the"
        " no-acknowledgement error naming them" in get
    )
    assert "``set_bound_list`` refuses the slot per value" in get
    assert (
        "``set_bound_list`` refuses the slot per value (``NotSupportedError``), naming them." in get
    )
    assert "a write onto" not in get
    assert "an exception to that rule's sentence" not in get

    put = _doc(AccessLists.set_bound_list)
    assert "Make one slot of *binding* hold the list *list_name* in *direction*." in put
    assert (
        "The slot is named by *binding*, *direction* and *family*, as ``get_bound_list`` states;"
        " a call that names a slot the family does not hold so is refused per value the same"
        " way, before any write." in put
    )
    assert (
        "Through a service of a shared management slot the write changes the filter of every"
        " service sharing the slot" in put
    )
    assert "``KeyError`` where it holds none of that name" in put
    assert "every other slot of the binding is untouched" in put
    assert (
        "After the write, ``get_bound_list`` of the same slot returns *list_name*, or ``None``"
        " for ``None``." in put
    )
    assert "The found name written back sends nothing." in put
    assert "a list without the mark is never deleted" in put
    assert "deletes it only where it carries the driver's mark and no binding names it" in put
    assert (
        "Where the driver's own lists of a binding come in an address-family pair, as"
        " ``set_acl`` writes them, each is the list of its own slot." in put
    )
    assert (
        "A test restores what it changed by reading each slot before the change and writing each"
        " found name back to its own slot." in put
    )
    assert "The member writes no rule" in put
    assert (
        "While the slot holds more than one list in *direction*, the member is refused per value"
        " (``NotSupportedError``), naming them" in put
    )
    assert "the as-found list of the slot where the family commits atomically" in put

    acl = _doc(AccessLists.set_acl)
    assert "naming the list and ``set_bound_list(binding, direction, family, None)``" in acl
    assert "``set_bound_list(binding, direction, family, found_name)``" in acl
    assert "set_bound_list(binding, direction, None)" not in acl
    assert "followed by an allow-any rule" in acl
    module = _doc(importlib.import_module("testprotocols.access_lists"))
    assert "Which device list each slot of a binding holds" in module


def test_p13_slot_records() -> None:
    changelog = _flat("CHANGELOG.md")
    for old in (
        "`set_bound_list(binding, direction, None)`",
        "`set_bound_list(binding, direction, found_name)`",
    ):
        assert old not in changelog, old
    assert "`set_bound_list(binding, direction, family, None)`" in changelog
    row = changelog[changelog.index("`testprotocols.access_lists:AccessLists.get_bound_list`") :]
    row = row[: row.index(" - **")]
    assert "`get_bound_list(binding, direction, family)`" in row
    assert "`set_bound_list(binding, direction, family, list_name)`" in row
    assert "one call names exactly one slot" in row
    m113 = next(r for r in _manifest_rows() if r[0] == "M113")
    assert "the caller names the slot" in m113[2]
    design = _flat("docs/architecture/managed-router-protocol-design.md")
    assert "`set_bound_list(binding, direction, found_name)`" not in design
    assert "`set_bound_list(binding, direction, family, found_name)`" in design
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "stay single-name" not in gaps and "single-name pair" not in gaps
    assert "**The bound list, several lists in one slot.**" in gaps
    proposal = _flat("docs/proposals/2026-12-11-reversible-writes.md")
    note = proposal[proposal.index("*Note (2026-12-15), to item P13 above:*") :]
    assert "the maintainer's decision" in note
    assert (
        "`get_bound_list(self, binding: AclBinding, direction: AclDirection, family: IpFamily |"
        " None) -> str | None`" in note
    )
    assert "a restore by name could bind more slots than were found" in note
    assert "*Note (2026-12-15, a further note), to item P13 above:*" in proposal
    note2 = proposal[proposal.index("*Note (2026-12-15, a further note), to item P13 above:*") :]
    assert "any one service of a shared management slot names it" in note2
    assert "the write through one changes the filter of every service sharing the slot" in note2
    assert "writes no rule" in note2
    assert "names a part of one slot" not in changelog and "names a part of one" not in changelog
    assert "any one of them names it" in row
    assert "any one of them names it" in design
    assert "any one of them names it" in gaps
    netw = _doc(importlib.import_module("testprotocols.models.networking").IpFamily)
    assert "address family of a slot" in netw
    mb = _doc(importlib.import_module("testprotocols.models.switch").ManagementBinding)
    assert "For ``set_acl``, a device that filters several services" in mb
    assert "``get_bound_list`` and ``set_bound_list``" in mb


# --- Records: the landing manifest places the new members (Release and migration) ---

_DPMUC = "documented per-method unsupported case"

# (capability, member, item, placement), one entry per member of the proposal's placement
# table.
_MANIFEST_PLACEMENTS: list[tuple[str, str, str, str]] = [
    ("StaticRoutes", "remove_static_route", "P2", "core"),
    ("RoutedInterfaces", "remove_interface", "P3", _DPMUC),
    ("RoutedInterfaces", "list_interface_services", "P3", _DPMUC),
    ("RoutedInterfaces", "set_interface_service_enabled", "P3", _DPMUC),
    ("GatewayRedundancy", "remove_group", "P4", _DPMUC),
    ("FirewallZones", "remove_forwarding", "P5", "core"),
    ("FirewallZones", "get_zone_firewall_enabled", "P5", _DPMUC),
    ("FirewallZones", "set_zone_firewall_enabled", "P5", _DPMUC),
    ("InterfaceDhcp", "get_dhcp_service_enabled", "P6", _DPMUC),
    ("InterfaceDhcp", "set_dhcp_service_enabled", "P6", _DPMUC),
    ("Bgp", "get_bgp_router_id", "P7", "core"),
    ("Bgp", "get_configured_bgp_router_id", "P7", "core"),
    ("Bgp", "set_configured_bgp_router_id", "P7", "core"),
    ("Bgp", "get_device_router_id", "P7", _DPMUC),
    ("Ospf", "get_ospf_router_id", "P7", "core"),
    ("OperatorLogin", "get_aaa_model_enabled", "P8", _DPMUC),
    ("OperatorLogin", "set_aaa_model_enabled", "P8", _DPMUC),
    ("OperatorLogin", "get_remote_login_auth", "P8", _DPMUC),
    ("OperatorLogin", "set_remote_login_auth", "P8", _DPMUC),
    ("AaaClient", "get_server_order", "P10", _DPMUC),
    ("AaaClient", "set_server_order", "P10", _DPMUC),
    ("DeviceLifecycle", "remove_image", "P11", _DPMUC),
    ("NatRules", "get_nat_interface_marks", "P14", _DPMUC),
    ("NatRules", "set_nat_interface_marks", "P14", _DPMUC),
    ("NatRules", "get_one_to_one_uplink_states", "P14", _DPMUC),
    ("NatRules", "set_one_to_one_uplink_enabled", "P14", _DPMUC),
    ("AccessLists", "get_bound_list", "P13", "core"),
    ("AccessLists", "set_bound_list", "P13", "core"),
]


def _manifest_rows() -> list[list[str]]:
    text = (_ROOT / "docs/architecture/managed-router-protocol-design.md").read_text()
    start = text.index("## 12. Landing manifest")
    section = text[start : text.index("\n## ", start + 4)]
    rows: list[list[str]] = []
    for line in section.splitlines():
        if re.match(r"\| M\d+ \|", line):
            rows.append([cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]])
    return rows


@pytest.mark.parametrize(("cls", "member", "item", "placement"), _MANIFEST_PLACEMENTS)
def test_manifest_places_the_new_members(cls: str, member: str, item: str, placement: str) -> None:
    # columns: Id, Kind, Symbol, Mechanism, Placement, Breaking, Outcome
    rows = [
        row
        for row in _manifest_rows()
        if f"testprotocols:{cls}." in row[2]
        and re.search(rf"\b{member}\b", row[2])
        and re.search(rf"proposal 2026-12-11 {item}\b", row[6])
    ]
    assert len(rows) == 1, (cls, member, [row[0] for row in rows])
    assert rows[0][4].startswith(placement), (rows[0][0], rows[0][4])


# (field, item, placement) of the static-route base fields proposal (2026-12-17).
_SRF_PLACEMENTS: list[tuple[str, str, str]] = [
    ("tag", "P1", "core (6 of 8 router families; 3 of 3 trigger families)"),
    (
        "enabled",
        "P2",
        "read on 8 of 8; `False` a documented per-value unsupported case (4 of 8 router"
        " families; 0 of 3 trigger families)",
    ),
]


@pytest.mark.parametrize(("field", "item", "placement"), _SRF_PLACEMENTS)
def test_manifest_places_the_static_route_base_fields(
    field: str, item: str, placement: str
) -> None:
    # columns: Id, Kind, Symbol, Mechanism, Placement, Breaking, Outcome
    rows = [
        row
        for row in _manifest_rows()
        if f"testprotocols.models:StaticRoute.{field}`" in row[2]
        and re.search(rf"proposal 2026-12-17 {item}\b", row[6])
    ]
    assert len(rows) == 1, (field, [row[0] for row in rows])
    row = rows[0]
    assert (row[1], row[3], row[4], row[5]) == ("new field", "defaulted field", placement, "no")


def test_static_route_base_fields_records() -> None:
    gaps = _flat("packages/testprotocols/GAPS.md")
    entry = gaps[gaps.index("## 2026-12-15 — `StaticRoute`: the settings an entry holds") :]
    entry = entry[: entry.index(" --- ")]
    router = entry[entry.index("**Router families") : entry.index("- **Switch families")]
    assert "a numeric route tag" not in router and "an entry switched off" not in router
    update = entry[entry.index("**Update (2026-12-17, the static-route base fields proposal") :]
    for phrase in (
        "the administrative state is `enabled: bool = True`, not an optional field",
        "Two new raises. First, on the 1 router family whose reference prints no default for the"
        " administrative state, the list read raises over every entry that prints no state and a"
        " write of its key is refused per value, until device check 5",
        "then an entry at the default reads the value the default gives",
        "Second, on 1 router family and 1 switch family, the list read raises over the routes of"
        " a static block where an applied configuration group holds static-route statements",
        "or device check 7 of that proposal on the router family",
        "a second tag, a tag with a type qualifier and a backup tag (2 families); a tag or a"
        " switch-off held above the route (1 family); and a switched-off statement of another"
        " kind inside the route",
    ):
        assert phrase in update, phrase
    assert "One new raise" not in update
    groups = gaps[gaps.index("## 2026-12-17 — configuration groups not expanded") :]
    assert "On 1 router family and 2 switch families" in groups
    assert "**Trigger to act:** after 0.14.0" in groups
    new = gaps[gaps.index("## 2026-12-17 — `StaticRoute.tag` and `enabled`") :]
    assert (
        "On the 2 router families that hold no numeric tag and the 4 that hold no switch for an"
        " entry, the refusal is a documented unsupported case and stays." in new
    )
    assert (
        "On 1 switch family the read also raises where it did not before: over the routes below a"
        " default tag held above the route, and over the routes of a static block where an"
        " applied configuration group holds static-route statements" in new
    )
    design = _flat("docs/architecture/static-routes-protocol-design.md")
    delta = design[design.index("**2026-12-17 — the route tag and the administrative state.**") :]
    for phrase in (
        "a preference held there is reported as the `distance` of each next hop that holds none"
        " of its own, the effective-value form, while a tag held there, or a switched-off block,"
        " makes the read raise",
        "`distance` is defined as the setting configured on the entry",
        "the unclear case raising until device check 2",
        "not as a tier, since a field of a core record cannot be a tier",
    ):
        assert phrase in delta, phrase
    changelog = _flat("CHANGELOG.md")
    assert "**fields** `testprotocols.models:StaticRoute.tag` (`int | None = None`)" in changelog
    assert (
        "Two new raises. First, on the 1 router family whose reference prints no default for the"
        " administrative state" in changelog
    )
    assert "a write of an affected key or into that block is refused per value" in changelog
    assert (
        "Migration: a driver that does not implement a field refuses a non-default value per"
        " value (`NotSupportedError`) and keeps raising over an entry that holds the setting;"
        " none may ignore it." in changelog
    )
    proposal = _flat("docs/proposals/2026-12-17-static-route-base-fields.md")
    note = proposal[proposal.index("*Note (2026-12-17), to device check 5 above:*") :]
    assert "a write of such an entry's key is refused per value" in note
    assert "note N1 of the status refresh comment of 2026-12-17 on PR #126" in note
    vpn = _flat("docs/architecture/site-to-site-vpn-protocol-design.md")
    assert "**2026-12-17 — a static route held switched off is not a local subnet.**" in vpn
    assert "by the maintainer's decision of 2026-12-17" in vpn.lower()
    rows = {r[0]: r for r in _manifest_rows()}
    assert rows["M114"][6].startswith("accepted with conditions (C1, C3), 2026-12-17")
    assert rows["M115"][6].startswith("accepted with conditions (C2, C3), 2026-12-17")
    checks = proposal[proposal.index("*Note (2026-12-17), to device checks 1 and 3 above:*") :]
    for phrase in (
        "on 1 of the 2 router families it concerns and device check 3 on 1 of the 3",
        "the same family for both",
        "the lower bound is `1`",
        "the upper bound was not observed and stays open there",
        "a removal form without the tag removes an entry that holds one",
        "an IPv4 route to the null interface in the global table: a discard route, which the"
        " record cannot state",
        "whether a removal without the tag removes an entry that holds one was not observed",
        "keeps the interim of device check 3 on those kinds and sends the removal with the held"
        " tag",
        "a device check of its own is open for those kinds",
        "On the other families of each check the check stays open",
        "with a device check of its own left open",
    ):
        assert phrase in checks, phrase
    correction = proposal[
        proposal.index(
            "*Note (2026-12-17), to P1 Affected, its Neutrality evidence and device check 3 above:*"
        ) :
    ]
    for phrase in (
        "the family's manual does state the range, `1` to `4294967295`",
        "The count is unchanged: 4 router families state the range, 2 state none",
        "so on 3 router families, not 2",
    ):
        assert phrase in correction, phrase


def test_p10_server_order_records_are_per_protocol() -> None:
    changelog = _flat("CHANGELOG.md")
    row = changelog[changelog.index("`testprotocols.aaa_client:AaaClient.get_server_order`") :]
    row = row[: row.index(" - **")]
    assert "the order in which the device tries its held servers of one protocol" in row
    assert "`get_server_order(protocol)`" in row and "`set_server_order(protocol, names)`" in row
    assert "device-wide" not in row and "for every service that uses them" not in row
    m109 = next(r for r in _manifest_rows() if r[0] == "M109")
    assert "the server order per protocol" in m109[2]
    assert "device-wide" not in m109[2]
    assert "4 of 8 router families" in m109[4]
    gaps = _flat("packages/testprotocols/GAPS.md")
    design = _flat("docs/architecture/managed-router-protocol-design.md")
    for text in (gaps, design):
        assert "per-protocol form in its own change" not in text
        assert "per-protocol form following in its own change" not in text
    assert "no device-wide order" not in gaps
    proposal = _flat("docs/proposals/2026-12-11-reversible-writes.md")
    note = proposal[proposal.index("*Note (2026-12-15), to item P10 above:*") :]
    assert "the maintainer's decision" in note
    assert "`get_server_order(protocol: AaaProtocol) -> list[str] | None`" in note
    assert "4 of 8 router families" in note


# --- Records and docstrings: wording that states the present rule ---


def test_wording_states_the_present_rule() -> None:
    from testprotocols.routed_interfaces import RoutedInterfaces
    from testprotocols.static_routes import StaticRoutes
    from testprotocols.traffic_shaping import TrafficShaping

    routes = _doc(StaticRoutes.list_static_routes)
    assert "A driver that does not parse the value yet parses it" not in routes
    assert "A driver whose parse does not yet carry the value adds it from the output" in routes
    assert (
        "Where no output the read fetches carries the value, the read raises the"
        " no-acknowledgement error naming the entry and the field" in routes
    )
    assert (
        "A route the device installs itself, with no configured entry behind it (a route a DHCP"
        " client installs, say), is no static entry: it is not listed, and no write of this"
        " capability touches it" in routes
    )
    assert (
        "a held per-route preference is such an entry (``StaticRoute.distance``), on a released"
        " switch family as on the router family. The two raises named above do not extend to"
        " ``distance`` or the interface next hop; no other released read newly raises for them,"
        " save in the one case the next paragraph states." in routes
    )
    assert "No other released read newly raises for the new fields" not in routes
    from testprotocols.models.switch_routing import RedundancyGroup

    group = _doc(RedundancyGroup)
    assert (
        "Where no output the read fetches carries the value, the read raises the"
        " no-acknowledgement error naming the group and the field" in group
    )
    assert "no released read newly raises for it, save in the one case below" in group
    assert "whose page for the setting is not yet saved" not in _flat(
        "docs/architecture/l3-switch-protocol-design.md"
    )
    assert "no longer" not in _doc(RoutedInterfaces.set_interface)
    shaping = _doc(TrafficShaping)
    assert "with a burst size other than its documented default" in shaping
    assert "the read that reports it raises naming it" in shaping
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "and a write that would change it is refused per value, since the record" not in gaps
    assert "count the 7 switch reference families that compose the routing capabilities" in gaps
    assert "`remove_static_route(self," not in _flat("CHANGELOG.md")
    design = (_ROOT / "docs/architecture/managed-router-protocol-design.md").read_text()
    assert "The other rows' counts are as built.\n## Review record" not in design
    precise = _flat("docs/architecture/precise-types-design.md")
    assert "(`LOGIN_ORDER`, `PASSWORD`, `LOCAL_ACCOUNTS`, `NONE`, and `AS_HELD`," in precise
    assert "`RemoteLoginAuthKind` (the same four and `UNKNOWN`," in precise


# --- The widened protocols: a driver without the new members no longer passes isinstance ---

# Each protocol the changelog widens with new mandatory members (P3 to P8, P10, P11, P13, P14),
# and those members. OperatorLogin and AccessLists are unreleased: their new members are new to
# their unreleased rows.
_WIDENED = {
    "access_lists:AccessLists": ("get_bound_list", "set_bound_list"),
    "aaa_client:AaaClient": ("get_server_order", "set_server_order"),
    "routed_interfaces:RoutedInterfaces": (
        "remove_interface",
        "list_interface_services",
        "set_interface_service_enabled",
    ),
    "gateway_redundancy:GatewayRedundancy": ("remove_group",),
    "firewall_zones:FirewallZones": (
        "remove_forwarding",
        "get_zone_firewall_enabled",
        "set_zone_firewall_enabled",
    ),
    "interface_dhcp:InterfaceDhcp": ("get_dhcp_service_enabled", "set_dhcp_service_enabled"),
    "bgp:Bgp": (
        "get_bgp_router_id",
        "get_configured_bgp_router_id",
        "set_configured_bgp_router_id",
        "get_device_router_id",
    ),
    "ospf:Ospf": ("get_ospf_router_id",),
    "device_lifecycle:DeviceLifecycle": ("remove_image",),
    "nat_rules:NatRules": (
        "get_nat_interface_marks",
        "set_nat_interface_marks",
        "get_one_to_one_uplink_states",
        "set_one_to_one_uplink_enabled",
    ),
    "operator_login:OperatorLogin": (
        "get_aaa_model_enabled",
        "set_aaa_model_enabled",
        "get_remote_login_auth",
        "set_remote_login_auth",
    ),
}


def _stub(*_args: object, **_kwargs: object) -> None:
    return None


@pytest.mark.parametrize(("path", "new"), list(_WIDENED.items()), ids=list(_WIDENED))
def test_a_driver_without_the_new_members_is_not_an_instance(
    path: str, new: tuple[str, ...]
) -> None:
    module, name = path.split(":")
    protocol: type = getattr(importlib.import_module(f"testprotocols.{module}"), name)
    members = protocol_attrs(protocol)
    assert set(new) <= members
    whole = type("Whole", (), dict.fromkeys(members, _stub))
    assert isinstance(whole(), protocol)
    before = type("Before", (), dict.fromkeys(members - set(new), _stub))
    assert not isinstance(before(), protocol)
    for member in new:
        one_short = type("OneShort", (), dict.fromkeys(members - {member}, _stub))
        assert not isinstance(one_short(), protocol), member
