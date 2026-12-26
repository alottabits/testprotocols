"""Own state per object (proposal 2026-12-18, P1 to P18)."""

from __future__ import annotations

import dataclasses
import inspect
import re
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]
M = dataclasses.MISSING


def _fields(cls: type) -> list[tuple[str, str, object]]:
    return [(f.name, str(f.type), f.default) for f in dataclasses.fields(cls)]


def _frozen(cls: type) -> bool:
    return bool(cls.__dataclass_params__.frozen)  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _flat(path: str) -> str:
    return " ".join((_ROOT / path).read_text().split())


def test_the_proposal_is_in_the_tree() -> None:
    assert (_ROOT / "docs/proposals/2026-12-18-own-state-per-object.md").is_file()


# --- P1: the Own state and Kinds of state rules; No side effects amended ---


def _rules_section() -> str:
    readme = _flat("docs/archetypes/README.md")
    start = readme.index("## Driver-facing rules")
    return readme[start : readme.index(" ## ", start + 4)]


def test_p1_rules_are_in_the_readme() -> None:
    readme = _flat("docs/archetypes/README.md")
    section = _rules_section()
    assert re.match(r"## Driver-facing rules Nineteen named rules", section)
    assert "Eighteen named rules" not in readme
    order = [
        section.index(f"- **{name}.**")
        for name in ("No side effects", "Own state", "Kinds of state")
    ]
    assert order == sorted(order)
    own = section[section.index("- **Own state.**") : section.index("- **Kinds of state.**")]
    for sentence in (
        "Every object a capability manages has its own state, read and written through its own"
        " member, and typed by the states the reviewed families' documents show: a `bool` for"
        " two states, an `Enum` for more that exclude each other, two fields for two independent"
        " settings, and, for objects that have no record of their own and are listed by"
        " identifier, a list of the identifiers held switched off beside the list of all (the"
        " rung-3 form).",
        "A read reports an object whatever its own state.",
        "A member concerns only its own object: its read and its write do not look at, depend"
        " on, promise anything about, or change any other object, whatever that object's state"
        " (the interface a route leaves by, the service an interface belongs to, the process a"
        " neighbour belongs to, a device-wide switch, the list a rule sits in).",
        "Whether an object takes effect depends on other settings of the device, which differ"
        " per family; the contract states an object's own state and nothing about its effect.",
        "A family that cannot hold a state reads the value every object has there and refuses a"
        " write of another per value (`NotSupportedError`) before anything is sent.",
        "Where a family keeps a statement in its configuration without applying it, an object so"
        " held reads as its own state off, and a setting so held inside an object reads as not"
        " set: the device itself treats a statement kept and not applied as absent from its"
        " active configuration.",
        "An entry inside an object that the record holds as a plain value, because fewer than two"
        " reviewed families document its switch, is one the record cannot state while it is held"
        ' switched off: the read raises naming it ("Ambiguous object"), and a write that would'
        ' change it raises the same error ("Which error").',
    ):
        assert sentence in own, sentence
    kinds = section[section.index("- **Kinds of state.**") :]
    for sentence in (
        "An administrative state is a setting someone configured: the device holds it until it"
        " is changed, and a member writes it.",
        "An operational state is what the device finds: it changes by itself, and no member"
        " writes it.",
        "A field, and an enum, holds one kind.",
        "Where a family gives one word for both (a port shown as disabled, with no link state"
        " beside it), the operational field reports the operational value that word implies (a"
        " port switched off has no link: `DOWN`), and the administrative field is filled from the"
        " configuration.",
    ):
        assert sentence in kinds, sentence
    # every other place that lists the rule names names the two
    listings = list(re.finditer(r'"Named statistic"', readme))
    assert len(listings) >= 2
    for hit in listings:
        assert '"Own state" and "Kinds of state"' in readme[hit.end() : hit.end() + 600]


def test_p1_no_side_effects_is_amended() -> None:
    section = _rules_section()
    start = section.index("- **No side effects.**")
    rule = section[start : section.index("- **Own state.**")]
    for sentence in (
        "A write is sent whatever the state of a setting it depends on.",
        "The driver never sets that setting itself.",
        "Where the device refuses the write, the call raises a rejection error.",
        "It binds what the driver sends: what the device itself does to another object when"
        " this one changes is that family's behaviour, and is not refused.",
    ):
        assert sentence in rule, sentence
    for gone in (
        "A write whose prerequisite is not met is refused before it starts",
        "The refusal of sentence 3 is a per-value refusal",
        "is not refused for an unmet prerequisite",
        "Where the family has no cited form for the setting's own write",
    ):
        assert gone not in rule, gone


def test_p1_reach_ambiguous_undo_sentences() -> None:
    section = _rules_section()

    def rule(name: str, following: str) -> str:
        return section[section.index(f"- **{name}.**") : section.index(f"- **{following}.**")]

    assert (
        "No object is left out of a read because the record cannot state it. An object's own"
        ' state is reported in its own field ("Own state").'
    ) in rule("Read and write reach", "Reads back")
    assert (
        "An object's own state is not the ambiguous part where its record has a field for it."
    ) in rule("Ambiguous object", "Unrecognised word")
    assert (
        "The loss meant is one inside the member's own object: what a family's device does to"
        ' other objects when this one changes is not stated on the member ("Own state").'
    ) in rule("Undo", "Secrets")


def test_p1_questions_8_and_12() -> None:
    questions = _flat("docs/proposals/README.md")
    assert "and the write is sent whatever that setting's state" in questions
    assert "refuses while that prerequisite is not met" not in questions
    assert "**Partial reads.**" not in questions
    start = questions.index("**Visibility.**")
    partial = questions[start : questions.index("**One device list.**", start)]
    assert "disabled" not in partial
    assert (
        "No read leaves an object out because the record cannot state it: the object is reported"
        " with the fields the record has" in partial
    )
    assert (
        "An object's own state has a field where at least two reviewed families document the"
        " form." in partial
    )
    check = questions[questions.index("**Kinds of state.**") :]
    assert check.startswith(
        "**Kinds of state.** No field and no enum holds both a setting the caller writes and a"
        " finding of the device. A value that says someone switched the object off sits in the"
        " object's configuration record; a status enum has no such value."
    )
    assert "a status enum has no such value" in check


# --- P2 and P3: a route's and an interface's own state ---


def test_p2_p3_layouts_unchanged() -> None:
    from testprotocols.models import InterfaceService, RoutedInterface, StaticRoute
    from testprotocols.routed_interfaces import RoutedInterfaces
    from testprotocols.static_routes import StaticRoutes

    assert _fields(StaticRoute) == [
        ("destination_cidr", "str", M),
        ("gateway", "str | None", M),
        ("interface", "str | None", M),
        ("vrf", "str | None", None),
        ("name", "str | None", None),
        ("probe", "str | None", None),
        ("distance", "int | None", None),
        ("tag", "int | None", None),
        ("enabled", "bool", True),
    ]
    assert _fields(RoutedInterface) == [
        ("name", "str", M),
        ("mode", "InterfaceMode", M),
        ("ip_address", "str", M),
        ("subnet", "str", M),
        ("vlan_id", "int | None", None),
        ("enabled", "bool", True),
        ("mtu", "int | None", None),
        ("secondary_addresses", "tuple[str, ...]", ()),
    ]
    assert _fields(InterfaceService) == [
        ("name", "str", M),
        ("enabled", "bool", M),
        ("interfaces", "tuple[str, ...]", M),
    ]
    assert _frozen(InterfaceService)
    assert not _frozen(RoutedInterface)
    assert list(inspect.signature(StaticRoutes.add_static_route).parameters) == ["self", "route"]
    assert list(inspect.signature(StaticRoutes.list_static_routes).parameters) == ["self"]
    assert list(inspect.signature(RoutedInterfaces.set_interface).parameters) == [
        "self",
        "interface",
    ]
    assert list(inspect.signature(RoutedInterfaces.set_interface_service_enabled).parameters) == [
        "self",
        "service",
        "enabled",
    ]


def test_p2_sentences() -> None:
    from testprotocols.models import StaticRoute
    from testprotocols.static_routes import StaticRoutes

    record = _doc(StaticRoute)
    assert "``enabled`` is the entry's own administrative state." in record
    assert "``enabled`` is the entry's administrative state" not in record
    assert (
        "Where a family can switch off both the route and a next hop's own statement, a record"
        " reads ``False`` where either is switched off." in record
    )
    assert "is one the read cannot state" not in record[record.index("``enabled`` is") :]
    assert "A block above the route switched off" not in record
    add = _doc(StaticRoutes.add_static_route)
    assert (
        "a write of a key whose entry takes its tag from a setting held above the route"
        " raises the error the read raises over it, naming that setting" in add
    )
    assert "its tag or its state" not in add
    listing = _doc(StaticRoutes.list_static_routes)
    assert (
        "A numeric route tag and the entry's own administrative state are reported"
        " (``StaticRoute.tag``, ``enabled``). A driver that does not yet state the tag raises over"
        " an entry that holds one, as does every driver over an entry that takes its tag from a"
        " setting held above the route, the error naming that setting." in listing
    )
    assert "its tag or its state" not in listing
    # D14: the two raises the static-route cycle added, named in both docstrings.
    for doc in (add, listing):
        assert (
            "a family whose reference prints no default for the entry's state raises over an entry"
            " that prints no state until the default is established" in doc
        )
        assert (
            "a family whose configuration groups can hold static-route statements raises over the"
            " routes of a static block where an applied group holds them, or where the driver"
            " cannot tell what an applied group holds" in doc
        )


def test_p3_sentences() -> None:
    from testprotocols.models import InterfaceService, RoutedInterface
    from testprotocols.routed_interfaces import RoutedInterfaces

    record = _doc(RoutedInterface)
    assert (
        "``enabled`` is the interface's own administrative state. ``False`` means the device"
        " holds the interface switched off by a setting of the interface itself; ``True``"
        " otherwise, also where the interface has no such setting. A sub-interface or logical"
        " unit reads its own setting, never the physical interface's. It is not whether the"
        " interface is up. An address the device holds in a row switched off by the row's own"
        ' setting cannot be stated by the record: the read raises naming it ("Ambiguous'
        ' object"), and a write that would change the row raises the same error. On a family'
        " that keeps a statement in its configuration without applying it, a switch-off"
        " statement or an address so held reads as not set: the device itself treats such a"
        " statement as absent from its active configuration." in record
    )
    assert "``enabled`` is the interface's administrative state" not in record
    assert "the interface's own state only" not in record
    assert "list_interface_services" not in record
    service = _doc(InterfaceService)
    assert "``enabled`` is the service's own administrative state." in service
    assert "which the interfaces it holds share" not in service
    write = _doc(RoutedInterfaces.set_interface)
    assert "while the interface's service is down" not in write
    assert "the interface write does not switch the service on" not in write
    assert "while the physical interface is disabled" not in write
    assert "sits on, which enables the physical interface's other" not in write
    assert (
        "On a family whose overlay is switched off on its tunnel interface, that setting is"
        " the overlay's own (``SiteToSiteVpnConfig.enabled``): the tunnel's record reports it"
        " as its ``enabled``, a write of ``enabled`` is sent,"
        " ``SiteToSiteVpn.get_vpn_config`` then reports the new state too, and the driver's"
        " docstring states the shared place" in write
    )
    assert "one administrative leaf for both" not in write
    enable = _doc(RoutedInterfaces.set_interface_service_enabled)
    assert "Write the own administrative state of the service *service*." in enable
    assert "and so of its interfaces" not in enable
    assert "both are readable" not in enable
    assert "Switching a service off while its interfaces are enabled" not in enable


# --- P4: SiteToSiteVpn, the overlay's own state ---


def test_p4_records() -> None:
    from testprotocols.models.sdwan_appliance import (
        SiteToSiteVpnConfig,
        VpnHub,
        VpnRole,
        VpnSubnet,
    )

    assert _fields(VpnHub) == [
        ("name", "str", M),
        ("use_default_route", "bool", False),
        ("default_route_enabled", "bool", True),
    ]
    assert dataclasses.fields(VpnHub)[2].kw_only is True
    assert _fields(SiteToSiteVpnConfig) == [
        ("role", "VpnRole", M),
        ("enabled", "bool", True),
        ("hubs", "list[VpnHub]", M),
        ("subnets", "list[VpnSubnet]", M),
    ]
    assert [f.kw_only for f in dataclasses.fields(SiteToSiteVpnConfig)] == [
        False,
        True,
        False,
        False,
    ]
    assert [(m.name, m.value) for m in VpnRole] == [
        ("DISABLED", "disabled"),
        ("HUB", "hub"),
        ("SPOKE", "spoke"),
    ]
    # the released positional constructions stay valid
    config = SiteToSiteVpnConfig(VpnRole.HUB, [], [])
    assert config.enabled is True
    assert VpnHub("h", True).default_route_enabled is True
    assert VpnSubnet("192.0.2.0/24").advertise is True


def test_p4_get_vpn_config_overloads() -> None:
    import ast
    import typing

    import testprotocols.site_to_site_vpn as module
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    read = inspect.signature(SiteToSiteVpn.get_vpn_config)
    assert list(read.parameters) == ["self", "form"]
    assert read.parameters["form"].default == "legacy"
    assert read.parameters["form"].annotation == "Literal['legacy', 'current']"
    assert read.return_annotation == "SiteToSiteVpnConfig | None"
    legacy, current = typing.get_overloads(SiteToSiteVpn.get_vpn_config)
    legacy_sig, current_sig = inspect.signature(legacy), inspect.signature(current)
    assert legacy_sig.parameters["form"].annotation == "Literal['legacy']"
    assert legacy_sig.parameters["form"].default == "legacy"
    assert legacy_sig.return_annotation == "SiteToSiteVpnConfig"
    assert current_sig.parameters["form"].annotation == "Literal['current']"
    assert current_sig.parameters["form"].default is inspect.Parameter.empty
    assert current_sig.return_annotation == "SiteToSiteVpnConfig | None"
    tree = ast.parse(Path(module.__file__).read_text("utf-8"))
    (cls,) = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "SiteToSiteVpn"]
    defs = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "get_vpn_config"]
    assert len(defs) == 3  # two overloads and the declaration that carries the docstring
    marked, plain, declared = defs
    assert [ast.unparse(d) for d in marked.decorator_list] == [
        "overload",
        "deprecated(\"pass form='current': the default becomes 'current' at the end of the"
        ' period", category=None)',
    ]
    assert [ast.unparse(d) for d in plain.decorator_list] == ["overload"]
    assert declared.decorator_list == []


def test_p4_set_vpn_config_accepts_none() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    sig = inspect.signature(SiteToSiteVpn.set_vpn_config)
    assert list(sig.parameters) == ["self", "config"]
    assert sig.parameters["config"].annotation == "SiteToSiteVpnConfig | None"
    assert sig.return_annotation == "None"


def test_p4_sentences() -> None:
    from testprotocols.models.sdwan_appliance import (
        SiteToSiteVpnConfig,
        VpnHub,
        VpnPeerStatus,
        VpnRole,
        VpnSubnet,
    )
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    role = _doc(VpnRole)
    assert (
        "Deprecated: ``DISABLED``. A device with no overlay participation is read as ``None`` by"
        ' ``SiteToSiteVpn.get_vpn_config(form="current")``; a participation switched off is'
        " ``SiteToSiteVpnConfig.enabled`` ``False`` with its role. Removal not before the first"
        " release 6 months after the release that deprecates it." in role
    )
    record = _doc(SiteToSiteVpnConfig)
    assert (
        "``enabled`` is the overlay participation's own administrative state. ``False``"
        " means the device holds the participation switched off by a setting of its own;"
        " ``True`` otherwise, also on a family with no such setting. The role and the hubs"
        " are reported whatever ``enabled`` holds. Where the family switches the overlay off"
        " on its tunnel interface, the setting is that interface's, and ``RoutedInterfaces``"
        " reports and writes it too, on the tunnel's record; where the overlay rides several"
        " tunnel interfaces held in different states, the read fails with the"
        " no-acknowledgement error, naming them. A family without the setting refuses"
        " ``False`` per value." in record
    )
    assert record.index("``subnets`` lists the local subnets") < record.index(
        "``enabled`` is the overlay participation's own"
    )
    write = _doc(SiteToSiteVpn.set_vpn_config)
    assert (
        "The participation's own administrative state is ``config.enabled``; on a family"
        " that switches the overlay off on its tunnel interface it is that interface's"
        " setting, which ``RoutedInterfaces.set_interface`` writes too: both reads report it,"
        " and the driver's docstring states the shared place." in write
    )
    assert "The administrative state of the overlay's tunnel is this write's" not in write
    assert "refuses an ``enabled`` that differs from it" not in write
    assert "A static route the device holds switched off" not in write
    assert "is not such a prefix: the device does not route it" not in write
    assert (
        "never a subset the driver picks, so the set is the same on every driver of the family."
        " A source's own state plays no part: a static route or an interface switched off is a"
        " source like any other." in write
    )
    assert (
        "``None`` removes the overlay participation (``get_vpn_config``, the current form): the"
        " role, the hub entries, and what a write of this member put inside the participation."
        " A removed entry goes whole, the settings no read reports included; a setting outside"
        " those entries stays as held. Writing back ``None`` where none is held sends nothing."
        " A family on which a device always holds a role refuses it"
        " per value." in write
    )
    assert "neither this capability's read nor another member's read reports" not in write
    assert "what else of the participation the family removes" not in write
    assert (
        "In a write, ``role=DISABLED`` keeps the 0.13.0 request of the family, which the driver's"
        " docstring states with its source: on a family that holds the overlay's switch it"
        " sends that switch's off form; on the others it"
        " removes the participation. ``enabled`` does not change what"
        " ``DISABLED`` requests, save that ``enabled=False`` is refused per value on a family"
        " without the switch." in write
    )
    read = _doc(SiteToSiteVpn.get_vpn_config)
    for fragment in (
        "*form* is the opt-in selector of the placement ladder's retype, declared by two overloads",
        '``form: Literal["legacy"] = "legacy"`` returning ``SiteToSiteVpnConfig``, marked'
        " ``deprecated(..., category=None)``",
        '``form: Literal["current"]`` returning ``SiteToSiteVpnConfig | None``',
        "a single legacy signature does not satisfy the protocol",
        "no participation: legacy ``role=DISABLED``, ``enabled=True``, no hubs, no subnets;"
        " current ``None``",
        "a participation switched on: the held role, ``enabled=True``, the hubs and subnets,"
        " in both forms",
        "a participation switched off by its own setting: legacy ``role=DISABLED``,"
        " ``enabled=False``, the held hubs and subnets; current the held role,"
        " ``enabled=False``, the held hubs and subnets",
        "The current form never returns ``DISABLED``",
        "``set(get())`` in the legacy form sends nothing",
        'A driver not yet updated returns the legacy form and refuses ``"current"`` per value'
        " (``NotSupportedError``, naming the migration: implement the current form)",
        'Deprecated: ``form="legacy"`` as the default; pass ``form="current"``.',
    ):
        assert fragment in read, fragment
    subnet = _doc(VpnSubnet)
    assert (
        "``advertise`` is the subnet's advertisement setting as configured: ``True`` where"
        " the device holds an advertisement for the subnet, ``False`` where it holds none, on"
        " every family. It is not whether the prefix is being advertised now. On a family"
        " whose advertisement object has a switch of its own, an object held switched off"
        ' cannot be stated by ``advertise``: the read raises naming it ("Ambiguous object"),'
        " and a write that would change it raises the same error. On a family that keeps a"
        " statement in its configuration without applying it, an advertisement so held reads"
        " as none held: the device itself treats such a statement as absent from its active"
        " configuration." in subnet
    )
    assert '``advertise=False`` is "not advertised" on every family' not in subnet
    hub = _doc(VpnHub)
    assert (
        "``use_default_route`` is ``True`` where the device holds the entry that points the"
        " spoke's default route into the overlay via this hub, whatever that entry's own state,"
        " which is ``default_route_enabled``." in hub
    )
    assert "points the spoke's default route into the overlay via this hub." not in hub
    assert (
        "``default_route_enabled`` is that entry's own administrative state: ``False`` where the"
        " device holds it switched off by its own setting, ``True`` otherwise, also on a family"
        " whose entry has no such setting and whenever ``use_default_route`` is ``False``. A"
        " request with ``use_default_route=False`` and ``default_route_enabled=False`` is"
        " malformed (``ValueError``) on every family. A family whose entry cannot be switched"
        " off refuses ``False`` per value." in hub
    )
    assert (
        "With ``use_default_route`` ``False``, ``default_route_enabled`` is ``True``: no entry is"
        ' held, so none is held switched off ("Own state").' in hub
    )
    peer = _doc(VpnPeerStatus)
    assert (
        "``state`` is the state the device prints for this session. It is operational only: that"
        " the overlay participation is switched off is ``SiteToSiteVpnConfig.enabled``, never a"
        " ``state``." in peer
    )


def test_p4_role_disabled_is_in_the_register() -> None:
    register = (_ROOT / "packages/testprotocols/DEPRECATIONS.md").read_text()
    assert any(
        "`testprotocols.models.sdwan_appliance:SiteToSiteVpnConfig.role`: `VpnRole.DISABLED`"
        in line
        and line.rstrip().endswith("| value | next release | next release + 6 months |")
        for line in register.splitlines()
    )
    assert any(
        '`testprotocols.site_to_site_vpn:SiteToSiteVpn.get_vpn_config(form="legacy")`' in line
        and "| parameter | next release | next release + 6 months |" in line
        for line in register.splitlines()
    )


# --- P5, P14: a VLAN's own state; a DHCP server or relay held switched off ---


def test_p5_p14_fields() -> None:
    from testprotocols.models.sdwan_appliance import DhcpMode, VlanConfig
    from testprotocols.models.switch_routing import InterfaceDhcpConfig

    assert _fields(VlanConfig)[-3:] == [
        ("interface", "str | None", None),
        ("enabled", "bool", True),
        ("dhcp_enabled", "bool", True),
    ]
    assert _fields(InterfaceDhcpConfig)[-1] == ("enabled", "bool", True)
    for cls, names in (
        (VlanConfig, ("enabled", "dhcp_enabled")),
        (InterfaceDhcpConfig, ("enabled",)),
    ):
        by_name = {f.name: f for f in dataclasses.fields(cls)}
        for name in names:
            assert by_name[name].kw_only is True, (cls, name)
    released = VlanConfig(10, "lan", "10.0.0.0/24", "10.0.0.1", DhcpMode.SERVER)
    assert released.enabled is True and released.dhcp_enabled is True
    positional = InterfaceDhcpConfig("Vlan10", DhcpMode.SERVER)
    assert positional.enabled is True


def test_p5_sentences() -> None:
    from testprotocols.appliance_vlans import ApplianceVlans
    from testprotocols.models.sdwan_appliance import VlanConfig

    vlan = _doc(VlanConfig)
    assert (
        "``enabled`` is the VLAN's own administrative state. ``False`` means the device holds the"
        " VLAN in its configuration switched off by a setting of the VLAN itself; ``True``"
        " otherwise, also on a family with no such setting. It is not whether the segment is up."
        " A family without the setting refuses ``False`` per value." in vlan
    )
    assert vlan.index("``interface`` is the parent interface") < vlan.index(
        "``enabled`` is the VLAN's own"
    )
    assert (
        "A VLAN held switched off is reported, with ``VlanConfig.enabled`` ``False``; no VLAN is"
        " left out for its state." in _doc(ApplianceVlans.list_vlans)
    )


def test_p14_sentences() -> None:
    from testprotocols.interface_dhcp import InterfaceDhcp
    from testprotocols.models.sdwan_appliance import DhcpMode, VlanConfig
    from testprotocols.models.switch_routing import InterfaceDhcpConfig

    record = _doc(InterfaceDhcpConfig)
    assert (
        "``enabled`` is the administrative state of the server or relay *mode* names. ``False``"
        " means the device holds it in its configuration switched off, with the settings the"
        " record reports; ``True`` otherwise, also on a family whose server or relay has no such"
        " switch. ``DhcpMode.DISABLED`` means the interface holds no server or relay, and reads"
        " ``enabled=True``; ``DISABLED`` with ``enabled=False`` is invalid input,"
        " ``ValueError`` before any I/O. A family that cannot switch a server or relay off"
        " refuses ``False`` per value." in record
    )
    assert record.index("In relay mode") < record.index("``enabled`` is the administrative")
    assert (
        "``dhcp_enabled`` is the administrative state of the DHCP server or relay *dhcp_mode*"
        " names, as ``InterfaceDhcpConfig.enabled`` states it for an interface; it is not the"
        " VLAN's own state." in _doc(VlanConfig)
    )
    mode = _doc(DhcpMode)
    assert mode.startswith(
        "How a VLAN or an interface handles DHCP: the kind of DHCP object it holds. ``SERVER``"
        " and ``RELAY`` name a held server or relay, switched on or off"
        " (``InterfaceDhcpConfig.enabled``, ``VlanConfig.dhcp_enabled``). ``DISABLED``: it holds"
        " neither; on a write, the held server and relay are removed."
    )
    assert "How the appliance handles DHCP on a VLAN." not in mode
    write = _doc(InterfaceDhcp.set_interface_dhcp)
    assert (
        "A server or relay held switched off reads with its mode, its settings and"
        " ``enabled=False`` (``InterfaceDhcpConfig``); ``enabled`` on a write sends its own"
        " switch-off or switch-on form." in write
    )
    assert "is refused per value, naming ``set_dhcp_service_enabled``" not in write
    assert "The driver does not switch the device-wide DHCP service on" not in write
    # Round 2 (C2): the instance's switch plays no part in the write, read or not.
    assert "On a family with a DHCP switch per routing instance" not in write
    assert "naming the instance" not in write
    assert _doc(InterfaceDhcp.set_dhcp_service_enabled) == " ".join(
        (
            "Write the device-wide DHCP service switch. Raises ``NotSupportedError`` where the"
            " family has no such switch, and, on a family whose cited pages show no read of it,"
            " for both members (a fourth case beside the three ``get_dhcp_service_enabled``"
            " states: the switch shown, its read not). The switch-off form is sent only where the"
            " family's cited pages show it; until then a write of ``False`` is refused per value"
            " on that family. The member writes the switch only. A write rejected at any step"
            " raises naming the step; the driver puts nothing back. The state is then the as-found"
            " switch where the family commits atomically, otherwise the steps applied before the"
            " rejection."
        ).split()
    )
    flat = _doc(InterfaceDhcp.set_dhcp_service_enabled)
    for removed in (
        "Switching it off while interfaces hold a configuration is allowed: both are readable.",
        "On a family whose switch-off form also deletes",
        "does not switch the service on: while it is off",
    ):
        assert removed not in flat, removed
    first_paragraph = (inspect.getdoc(InterfaceDhcp.get_dhcp_service_enabled) or "").split("\n\n")[
        0
    ]
    assert " ".join(first_paragraph.split()).endswith("It reads the switch only.")


# --- P6, P7: a BGP neighbour's two switches; an OSPF interface's and area's own state ---


def test_p6_p7_fields() -> None:
    from testprotocols.models.sdwan_appliance import BgpNeighbor
    from testprotocols.models.switch_routing import OspfConfig, OspfInterfaceSettings

    assert _fields(BgpNeighbor) == [
        ("peer_ip", "str", M),
        ("remote_as", "int", M),
        ("enabled", "bool", True),
        ("ipv4_unicast", "bool", True),
    ]
    assert _fields(OspfInterfaceSettings) == [
        ("interface", "str", M),
        ("area", "str", M),
        ("cost", "int | None", None),
        ("passive", "bool", False),
        ("enabled", "bool", True),
    ]
    config = _fields(OspfConfig)
    assert [name for name, _, _ in config] == [
        "enabled",
        "router_id",
        "version",
        "areas",
        "interfaces",
        "disabled_areas",
    ]
    assert config[-1][1] == "list[str]"
    # Rule (g), round 2 (N4): every new state field is keyword-only; the released fields stay
    # positional.
    new_fields = {
        BgpNeighbor: {"enabled", "ipv4_unicast"},
        OspfInterfaceSettings: {"enabled"},
        OspfConfig: {"disabled_areas"},
    }
    for cls, new in new_fields.items():
        for f in dataclasses.fields(cls):
            assert f.kw_only is (f.name in new), (cls, f.name)
    assert OspfConfig(True, "192.0.2.1").disabled_areas == []
    neighbour = BgpNeighbor("10.0.0.1", 65001)
    assert neighbour.enabled is True and neighbour.ipv4_unicast is True
    held = BgpNeighbor("10.0.0.1", 65001, enabled=False, ipv4_unicast=False)
    assert (held.enabled, held.ipv4_unicast) == (False, False)
    assert OspfInterfaceSettings("vlan10", "0", None, False, enabled=False).enabled is False
    with pytest.raises(TypeError):
        BgpNeighbor("10.0.0.1", 65001, False)  # type: ignore[misc]  # the positional form under test
    with pytest.raises(TypeError):
        OspfInterfaceSettings("vlan10", "0", None, False, False)  # type: ignore[misc]  # as above


def test_p6_admin_stop_basis_is_gone() -> None:
    import testprotocols.models as models
    from testprotocols.models.sdwan_appliance import BgpPeerStatus

    assert not hasattr(models, "AdminStopBasis")
    assert "admin_stopped_basis" not in {f.name for f in dataclasses.fields(BgpPeerStatus)}
    assert "AdminStopBasis" not in models.__all__


def test_p6_sentences() -> None:
    from testprotocols.bgp import Bgp
    from testprotocols.models.sdwan_appliance import BgpNeighbor, BgpPeerStatus

    neighbour = _doc(BgpNeighbor)
    assert neighbour.startswith(
        "A configured BGP neighbor (minimal — timers/auth/multihop grow on evidence)."
    )
    assert (
        "``enabled`` is the neighbour's own session switch as configured: ``False`` means the"
        " device holds the neighbour with its session stopped by its own setting; ``True``"
        " otherwise, also on a family whose neighbour has no such setting. ``ipv4_unicast`` is"
        " whether the device holds the neighbour activated for the IPv4 unicast address family:"
        " ``False`` means it holds it not activated, by its own statement or because the family"
        " does not activate a neighbour that holds none; ``True`` otherwise. The two are"
        " independent settings. Neither is the session's state (``Bgp.get_bgp_neighbors``), and"
        " a stop or activation held on a peer group or on the process is not the neighbour's. A"
        " family without a switch refuses its ``False`` per value. Neither is part of what"
        " identifies the neighbour." in neighbour
    )
    assert (
        "Every neighbour the process holds is listed, whatever its own state"
        " (``BgpNeighbor.enabled``, ``ipv4_unicast``)." in _doc(Bgp.get_bgp_config)
    )
    assert "Every configured neighbour is listed, whatever its own state or the process's." in _doc(
        Bgp.get_bgp_neighbors
    )
    status = _doc(BgpPeerStatus)
    assert (
        "The driver fills it from the device's operational report for the session (a state word"
        " or a flag), never from a configured setting and never from the FSM state" in status
    )
    assert (
        "The neighbour's own administrative setting is ``BgpNeighbor.enabled``; neither is read"
        " from the other." in status
    )
    assert "never from the FSM state" in status
    assert "never from a configured setting and never from the FSM state" in status
    assert "the neighbour's shutdown setting" not in status
    assert "admin_stopped_basis" not in status
    assert "on the configuration basis" not in status


def test_p7_sentences() -> None:
    from testprotocols.models.switch_routing import OspfConfig, OspfInterfaceSettings
    from testprotocols.ospf import Ospf

    record = _doc(OspfInterfaceSettings)
    assert record.startswith("Per-interface OSPF participation.")
    assert (
        "``enabled`` is the interface statement's own switch as configured: ``False`` means the"
        " device holds the statement switched off by its own setting; ``True`` otherwise, also"
        " on a family whose statement has no such setting. It is not whether adjacencies form"
        " (``Ospf.get_ospf_neighbors``), and it is independent of ``passive``. A family without"
        " the switch refuses ``False`` per value. It is not part of what identifies the"
        " statement." in record
    )
    config = _doc(OspfConfig)
    assert (
        "*disabled_areas* lists the areas in *areas* that the device holds switched off by the"
        " area's own setting, in no particular order (compared as a set); ``[]`` means none, also"
        " on a family whose"
        " areas have no such setting. An area held switched off stays in *areas*. On a write, an"
        " ID not in *areas* is a caller error (``ValueError``); a family whose areas have no"
        " such setting, or that derives its areas from its interfaces, refuses a non-empty list"
        " per value." in config
    )
    assert "An area held switched off stays in *areas*." in config
    assert (
        "Every interface statement and every area the process holds is reported, whatever its"
        " own state." in _doc(Ospf.get_ospf_config)
    )
    write = _doc(Ospf.set_ospf_config)
    assert (
        "a device that derives areas from its interfaces reports an area for every area an"
        " interface names, whatever the interface statement's own state" in write
    )
    assert "whatever the interface statement's own state" in write
    assert "an area for every area an interface names." not in write


def test_p8_field() -> None:
    from testprotocols.models.switch_routing import RedundancyGroup

    fields = _fields(RedundancyGroup)
    assert [name for name, _, _ in fields][-1] == "enabled"
    assert fields[-1][1] == "bool"
    assert fields[-1][2] is True
    assert [default for _, _, default in fields[:7]] == [M] * 7
    assert RedundancyGroup.__dataclass_fields__["enabled"].kw_only is True
    for name in ("secondary_virtual_ips", "priority", "preempt"):
        assert RedundancyGroup.__dataclass_fields__[name].kw_only is True


def test_p8_sentences() -> None:
    from testprotocols.gateway_redundancy import GatewayRedundancy
    from testprotocols.models.switch_routing import RedundancyGroup, RedundancyState

    record = _doc(RedundancyGroup)
    assert (
        "*enabled* is the group's own switch as configured: ``False`` means the device holds the"
        " group switched off by its own setting; ``True`` otherwise, also on a family whose group"
        " has no such setting. It is not the group's state in the redundancy protocol"
        " (``GatewayRedundancy.get_group_status``). A family without the switch refuses"
        " ``False`` per value. It is not part of the key." in record
    )
    assert record.index("*enabled* is the group's own switch") < record.index(
        "The three fields after *interface*"
    )
    assert "The three fields after *interface* are required and keyword-only" in record
    state = _doc(RedundancyState)
    assert (
        "``INIT``: the device reports this member neither active nor standby, starting or not"
        " taking part, and says nothing of why. It is filled from the device's status report"
        " only, never from a setting; the group's own administrative state is"
        " ``RedundancyGroup.enabled``." in state
    )
    source = " ".join(inspect.getsource(RedundancyState).split())
    assert 'INIT = "init" # neither active nor standby, as the device reports it' in source
    assert "any state before active or standby" not in source
    status = _doc(GatewayRedundancy.get_group_status)
    assert (
        "A group held switched off is not absent: its state is read, ``INIT`` where the device"
        " reports it neither active nor standby or lists no such running group." in status
    )
    assert (
        "No member forces a failover; a test uses the writes of the contract, and which of them"
        " makes a family's device fail over is that family's behaviour." in status
    )
    assert "or the group's interface set administratively down" not in status
    assert "``set_group`` with the roles changed" not in status
    assert "A group held switched off is listed, with ``enabled=False``." in _doc(
        GatewayRedundancy.list_groups
    )


# --- P9: ReachabilityProbe and FlowExport ---


def test_p9_fields() -> None:
    from testprotocols.models.router import FlowExportConfig, ProbeConfig

    probe = _fields(ProbeConfig)
    assert [name for name, _, _ in probe] == [
        "name",
        "target",
        "source",
        "interval_s",
        "timeout_ms",
        "vrf",
        "enabled",
    ]
    assert probe[-1][1] == "bool"
    assert probe[-1][2] is True
    assert _frozen(ProbeConfig)
    export = _fields(FlowExportConfig)
    assert [name for name, _, _ in export] == [
        "collector_address",
        "collector_port",
        "protocol",
        "interfaces",
        "source",
        "sampling_rate",
        "enabled",
    ]
    assert export[-1][1] == "bool"
    assert export[-1][2] is True
    assert _frozen(FlowExportConfig)
    assert ProbeConfig("p", "192.0.2.1").enabled is True
    # Rule (g), round 2 (N4): every new state field is keyword-only.
    assert ProbeConfig.__dataclass_fields__["enabled"].kw_only
    assert FlowExportConfig.__dataclass_fields__["enabled"].kw_only


def test_p9_verdict_values() -> None:
    from testprotocols.models.router import ProbeVerdict

    assert [(m.name, m.value) for m in ProbeVerdict] == [
        ("REACHABLE", "reachable"),
        ("UNREACHABLE", "unreachable"),
        ("NOT_REACHED", "not_reached"),
        ("NO_RESULT", "no_result"),
        ("UNKNOWN", "unknown"),
    ]
    assert not hasattr(ProbeVerdict, "PENDING")


def test_p9_sentences() -> None:
    import testprotocols.reachability_probe as probe_module
    from testprotocols.flow_export import FlowExport
    from testprotocols.models.router import (
        FlowExportConfig,
        ProbeConfig,
        ProbeState,
        ProbeVerdict,
    )
    from testprotocols.models.sdwan_appliance import StaticRoute
    from testprotocols.reachability_probe import ReachabilityProbe

    module = _doc(probe_module)
    assert (
        "Reachability probe template — a probe the device holds, scheduled to run or not, and its"
        " verdict." in module
    )
    assert (
        "In scope: an ICMP-echo probe the device configures and holds until it is removed,"
        " scheduled to run or not" in module
    )
    assert "keeps running" not in module
    set_probe = _doc(ReachabilityProbe.set_probe)
    assert (
        "The member creates or replaces the probe ``probe.name`` and schedules it to run, or"
        " holds it not scheduled, as ``probe.enabled`` says, until it is removed. It sets no"
        " start time or trigger, lifetime, single run or age-out. A family that cannot hold"
        " a probe not scheduled refuses ``enabled=False`` per value. A write to a held probe"
        ' whose schedule holds a start time or a trigger other than "now" raises the'
        " no-acknowledgement error the read raises over it, naming the probe, and nothing is"
        " sent. The write is not refused while a static route follows the probe." in set_probe
    )
    assert "leaves it running" not in set_probe
    # Round 3 (C1): a probe whose start is not "now" is one the boolean cannot state; the read
    # raises naming it, by configuration, whatever the time or the trigger.
    assert (
        "A probe held not scheduled to run is listed, with ``enabled=False``. A probe whose"
        ' schedule holds a start time or a trigger other than "now" cannot be stated by'
        " ``enabled``: the read raises naming it (``get_probe`` likewise), whether or not the"
        " time has passed or the trigger has fired. A delay after the probe or the device starts"
        " is not a start time: such a probe is listed, and the delay is not reported. A delay"
        ' the schedule holds as its start, in place of "now", is one: the read raises.'
        in _doc(ReachabilityProbe.list_probes)
    )
    for text in (_doc(ReachabilityProbe.list_probes), _doc(ProbeConfig), set_probe):
        assert "pending" not in text.lower()
    config = _doc(ProbeConfig)
    assert "A probe the device holds, as ``ReachabilityProbe`` writes and reads it." in config
    assert "keeps running" not in config
    assert (
        "*enabled* is the caller's choice, read from the configuration: ``True`` means the"
        " device holds the probe scheduled to run, starting now; ``False`` means it holds the"
        " probe not scheduled to run (no schedule, or its own switch off). A probe whose"
        ' schedule holds a start time or a trigger other than "now" cannot be stated by it:'
        " ``get_probe`` and ``list_probes`` raise naming it, and ``set_probe`` of that name"
        " raises the same error. A lifetime, a single run and an age-out are settings of"
        " their own, which this record does not report and ``ReachabilityProbe.set_probe``"
        " never sets; so is a delay after the probe or the device starts, which is not a"
        ' start time (a delay the schedule holds as its start, in place of "now", is one).'
        " Whether the device is running the probe now, and what it found, are read through"
        " ``ReachabilityProbe.get_probe_state``. It is not part of the key." in config
    )
    assert "no end of its own" not in config
    texts = (
        _doc(ProbeVerdict),
        _doc(ProbeState),
        _doc(ReachabilityProbe.get_probe_state),
        _doc(StaticRoute),
    )
    for text in texts:
        assert "PENDING" not in text
        assert "has produced no result yet" not in text
    verdict, state, get_state, route = texts
    no_result = (
        "``NO_RESULT``: the device reports no current result for the probe, whether it has not"
        " produced its first one or does not run (``ProbeConfig.enabled``)"
    )
    assert no_result in verdict
    assert "``ProbeVerdict.NO_RESULT`` while the device reports no result" in state
    assert "``ProbeVerdict.NO_RESULT`` while the device reports no result" in get_state
    for text in (verdict, state, get_state):
        assert "``NO_RESULT`` where that value shows none" in text
        assert "``UNREACHABLE`` means the probe ran and found the target unreachable;" in text
    assert 'and "no result"' in verdict
    assert "``ProbeVerdict.NO_RESULT`` or ``ProbeVerdict.UNKNOWN``" in route
    export = _doc(FlowExport.get_flow_export)
    assert (
        "An export held switched off is configured: it reads as its record with"
        " ``enabled=False``, never ``None``." in export
    )
    assert (
        "``enabled=False`` writes the export held switched off; a family whose export has no"
        " such switch refuses it per value." in _doc(FlowExport.set_flow_export)
    )
    assert (
        "*enabled* is the export's own switch as configured, that of the record's collector:"
        " ``False`` means the device holds the export to it switched off by its own setting;"
        " ``True`` otherwise, also on a family whose export has no such setting. A device-wide"
        " flow service is not the export's." in _doc(FlowExportConfig)
    )
    source_root = _ROOT / "packages/testprotocols/src"
    leftovers = [
        str(path)
        for path in source_root.rglob("*.py")
        if "``PENDING``" in path.read_text() or "ProbeVerdict.PENDING" in path.read_text()
    ]
    assert leftovers == []


# --- P10: AccessLists and SwitchAcl ---


# Fields other proposals put behind ``enabled``: driver rules, P4; filter and NAT rules, P5, P7, P9.
_LATER_FIELDS = {
    "unreported_matches",
    "src_cidrs",
    "dst_cidrs",
    "destination_cidrs",
    "leaves_untranslated",
    "limit_scope",
}


def test_p10_field() -> None:
    from testprotocols.models import RuleAction, RuleProtocol
    from testprotocols.models.switch import SwitchAclRule

    names = [name for name, _, _ in _fields(SwitchAclRule)]
    assert names == [
        "action",
        "protocol",
        "src_mac",
        "dst_mac",
        "vlan",
        "src_cidr",
        "dst_cidr",
        "src_port",
        "dst_port",
        "comment",
        "src_ports",
        "dst_ports",
        "enabled",
        "unreported_matches",  # driver rules, P4
        "beyond_binding",  # filter and NAT rules, P1
    ]
    enabled = SwitchAclRule.__dataclass_fields__["enabled"]
    assert enabled.kw_only
    assert enabled.default is True
    assert str(enabled.type) == "bool"
    assert not _frozen(SwitchAclRule)
    # A released positional construction still constructs.
    rule = SwitchAclRule(
        RuleAction.ALLOW, RuleProtocol.TCP, None, None, None, "any", "any", "any", "443", "c"
    )
    assert rule.enabled is True
    assert rule.comment == "c"


def test_p10_sentences() -> None:
    import testprotocols.access_lists as module_object
    from testprotocols.access_lists import AccessLists
    from testprotocols.models.switch import SwitchAclRule

    module = _doc(module_object)
    assert (
        "and the read strips that element while it is on, unless the lists the binding holds have"
        " no other rule." in module
    )
    assert (
        "A rule held switched off keeps its place and is reported there with its state; it"
        " neither opens nor closes the binding." in module
    )
    get = _doc(AccessLists.get_acl)
    for sentence in (
        "Every rule the list holds is returned in its place in the order,"
        " with its own state (``SwitchAclRule.enabled``); a rule that is off is returned, never"
        " left out.",
        "The driver's closing element is not returned while it is on, unless the lists the"
        " binding holds have no other rule: it is then returned as the deny-all rule it is, since"
        " the binding denies traffic and an empty read would say that it holds no filter.",
        "Held off, it is returned in its place as the deny-all rule it is, with ``enabled=False``.",
        "a list that no deny-all rule that is on closes where the device does not discard what"
        " reaches the end of a list,",
        "Only the rules that are on count for this: a rule that is off neither opens nor"
        " closes the binding, and no allow rule is appended because of it.",
        "A rule tied to a time range, or that matches on anything else the record has no"
        " field for, is returned with that condition named in"
        " ``SwitchAclRule.unreported_matches``",
        "A binding with no filter reads back empty.",
    ):
        assert sentence in get
    assert "a closing element that is not an active deny-all" not in get
    put = _doc(AccessLists.set_acl)
    for sentence in (
        "Each rule is written with its own state (``SwitchAclRule.enabled``) at its place in the"
        " order; the state is part of the rule's record, not of its key or its place.",
        "A family whose rules have no such switch refuses ``enabled=False`` per value"
        " (``NotSupportedError``) before anything is sent.",
        "The driver's closing element is always written on.",
        "a rule that is off is written back off, in its place, and opens nothing.",
        "a write that keeps the rule keeps its time range.",
    ):
        assert sentence in put
    rule = _doc(SwitchAclRule)
    assert (
        "``enabled`` is the rule's own administrative state. ``False`` means the device holds"
        " the rule in its list switched off: it keeps its place and matches nothing. ``True``"
        " otherwise, also on a family whose rules have no such switch. A read reports every rule"
        " with its state, a rule that is off in its place; a write of a list writes each rule's"
        " state as given (``AccessLists.set_acl``, and the deprecated ``SwitchAcl.set_acl``). A"
        " family whose rules have no switch refuses ``False`` per value. The state is not part"
        " of the rule's key, nor of its place in the order. It is not whether the rule takes"
        " effect." in rule
    )
    assert rule.index("``enabled`` is the rule's own") > rule.index("*action* is ``RuleAction``")


def test_p10_switch_acl_text_unchanged() -> None:
    import importlib

    # By name, so that the deprecated class is not a typed reference.
    switch_acl = importlib.import_module("testprotocols.switch_acl").SwitchAcl

    assert _doc(switch_acl.set_acl) == (
        "Replace the ordered ACL bound to *binding* (a port or ``vlan:<id>``) in *direction*."
        " A write rejected at any step raises naming the step; the driver puts nothing back."
        " The state is then the as-found ACL bound to *binding* in *direction* where the family"
        " commits atomically, otherwise the steps applied before the rejection."
    )
    assert _doc(switch_acl.get_acl) == "Return the ordered ACL for *binding* / *direction*."


# --- P11: the firewalls ---


def test_p11_fields() -> None:
    from testprotocols.models import FirewallRule, L3Rule, Zone, ZonePolicy
    from testprotocols.models.cpe_gateway import HostBlock
    from testprotocols.models.firewall import PortMapping
    from testprotocols.models.sdwan_appliance import L7Rule

    for record, after in (
        (L3Rule, "traffic_logging"),
        (FirewallRule, "dst_ports"),
        (Zone, "mss_clamping"),
        (ZonePolicy, "action"),
    ):
        names = [name for name, _, _ in _fields(record) if name not in _LATER_FIELDS]
        assert names[names.index(after) + 1 :] == ["enabled"], record
        enabled = record.__dataclass_fields__["enabled"]
        assert enabled.kw_only, record
        assert enabled.default is True, record
        assert str(enabled.type) == "bool", record
    # The records the proposal leaves as they are.
    assert "enabled" not in [name for name, _, _ in _fields(L7Rule)]
    assert [name for name, _, _ in _fields(PortMapping)][-2:] == [
        "enabled",
        "unreported_matches",  # filter and NAT rules, P3
    ]
    assert [name for name, _, _ in _fields(HostBlock)] == ["mac", "schedule", "enabled"]
    assert not HostBlock.__dataclass_fields__["enabled"].kw_only
    # A released construction still constructs, on.
    assert Zone("lan").enabled is True
    assert ZonePolicy("lan", "wan", "drop").enabled is True


def test_p11_sentences() -> None:
    import importlib

    from testprotocols.firewall_zones import FirewallZones
    from testprotocols.models import FirewallRule, L3Rule, Zone, ZonePolicy
    from testprotocols.models.cpe_gateway import HostBlock
    from testprotocols.packet_filter import PacketFilter

    # By name, so that the deprecated member is not a typed reference.
    create_zone = _doc(
        importlib.import_module("testprotocols.firewall_zones").FirewallZones.create_zone
    )
    assert "is refused per value" not in create_zone
    assert "no member writes a zone's state" not in create_zone
    assert (
        "A driver implements it by delegating: ``add_zone`` with the zone's three default"
        " actions; then ``set_zone_enabled(zone.name, False)`` where the zone's ``enabled`` is"
        " ``False``, before any interface or network is added, so the zone is never on with"
        " members;"
        " ``add_zone_interface`` for each interface, ``add_zone_network`` for each network,"
        " then ``set_zone_defaults`` for masquerade and MSS clamping where the zone sets them."
        in create_zone
    )
    gone = (
        "On a family that has a device-wide zone firewall switch, it is refused per value while"
        " the switch is off, naming ``set_zone_firewall_enabled``; it does not switch it on."
    )
    for member in (
        FirewallZones.add_zone,
        FirewallZones.set_zone_defaults,
        FirewallZones.set_forwarding,
    ):
        assert gone not in _doc(member), member
        assert "while the switch is off" not in _doc(member), member
    switch = _doc(FirewallZones.set_zone_firewall_enabled)
    assert (
        "It writes the switch alone; no other member of this capability reads it or depends on it"
        ' (``docs/archetypes/README.md``, "Own state").' in switch
    )
    assert "both are readable" not in switch
    assert "do not switch it on" not in switch
    assert "prerequisite refusal" not in switch
    assert "a device-side step" not in switch
    assert "No member creates the profile, and the driver never picks one." in switch
    assert "(a pair switched off, say)" not in _doc(FirewallZones.remove_forwarding)
    assert "or state the read cannot state;" not in _doc(FirewallZones.remove_forwarding)
    assert "a rule that is off included" in _doc(PacketFilter.add_rule)
    assert (
        "*position* counts every rule ``list_rules`` reports, a rule that is off included."
        in _doc(PacketFilter.add_rule)
    )
    listed = _doc(PacketFilter.list_rules)
    assert (
        "Return all rules currently installed in *chain*, in evaluation order. Each rule is"
        " returned with its own state (``FirewallRule.enabled``); a rule held switched off is"
        " returned in its place." in listed
    )
    assert _doc(L3Rule).count("``enabled`` is the rule's own administrative state.") == 1
    assert (
        "``enabled`` is the rule's own administrative state. ``False`` means the device holds"
        " the rule in its list switched off: it keeps its place and matches nothing. ``True``"
        " otherwise, also on a family whose rules have no such switch. A read reports every rule"
        " in its place with its state; a write of a list writes each rule's state as given, and a"
        " family whose rules have no switch refuses ``False`` per value. The state is not part"
        " of the rule's place in the order. It is not whether the rule takes effect."
        in _doc(L3Rule)
    )
    assert _doc(L3Rule).index("``enabled`` is the rule's own") > _doc(L3Rule).index(
        "A family whose logging is set per list"
    )
    firewall_rule = _doc(FirewallRule)
    assert (
        "``enabled`` is the rule's own administrative state. ``False`` means the device holds"
        " the rule in its chain switched off: it keeps its place in the evaluation order and"
        " matches nothing. ``True`` otherwise, also on a family whose rules have no such switch."
        " ``add_rule`` writes it, and ``PacketFilter.set_rule_enabled`` switches a held rule; a"
        " family whose rules have no switch refuses ``False`` per value. It is not part of the"
        " rule's key, its name in the chain." in firewall_rule
    )
    assert _doc(Zone).endswith(
        "``enabled`` is the zone's own administrative state. ``False`` means the device holds"
        " the zone switched off, with its members and defaults; ``True`` otherwise, also on a"
        " family whose zones have no such switch. ``list_zones`` and ``get_zone`` report it;"
        " ``FirewallZones.set_zone_enabled`` writes it. ``add_zone`` creates a zone that is on,"
        " and every other write keeps the zone's state. It is not the device-wide zone firewall"
        " switch (``FirewallZones.get_zone_firewall_enabled``)."
    )
    assert _doc(ZonePolicy).endswith(
        "``enabled`` is the pair's own administrative state. ``False`` means the device holds"
        " the pair's policy switched off; ``True`` otherwise, also on a family whose pairs have"
        " no such switch. ``list_forwarding`` reports it; ``FirewallZones.set_forwarding`` writes"
        " it with the pair's action."
        " On a family that holds one switch for both directions of a pair, both directions read"
        " the same value."
    )
    assert (
        "``enabled`` is the block's own administrative state: ``False`` means the device holds"
        " the block switched off; ``True`` otherwise. ``block_host`` writes it; a family whose"
        " blocks have no such switch reads ``True`` and refuses ``False`` per value."
        in _doc(HostBlock)
    )
    leftovers = [
        str(path)
        for path in (_ROOT / "packages/testprotocols/src/testprotocols").rglob("*.py")
        if "the zone writes' prerequisite refusal" in " ".join(path.read_text().split())
    ]
    assert leftovers == []


def test_p11_writes() -> None:
    """Round 2 (C1, N5): every state field of P11 has a writer."""
    import typing

    from testprotocols.firewall_zones import FirewallZones
    from testprotocols.models import Chain, DefaultAction
    from testprotocols.packet_filter import PacketFilter

    rule = inspect.signature(PacketFilter.set_rule_enabled)
    assert list(rule.parameters) == ["self", "chain", "name", "enabled"]
    assert all(p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD for p in rule.parameters.values())
    assert all(p.default is inspect.Parameter.empty for p in rule.parameters.values())
    assert typing.get_type_hints(PacketFilter.set_rule_enabled) == {
        "chain": Chain,
        "name": str,
        "enabled": bool,
        "return": type(None),
    }
    zone = inspect.signature(FirewallZones.set_zone_enabled)
    assert list(zone.parameters) == ["self", "name", "enabled"]
    assert all(p.default is inspect.Parameter.empty for p in zone.parameters.values())
    assert typing.get_type_hints(FirewallZones.set_zone_enabled) == {
        "name": str,
        "enabled": bool,
        "return": type(None),
    }
    forwarding = inspect.signature(FirewallZones.set_forwarding)
    assert list(forwarding.parameters) == ["self", "src_zone", "dst_zone", "action", "enabled"]
    enabled = forwarding.parameters["enabled"]
    assert enabled.kind is inspect.Parameter.KEYWORD_ONLY
    assert enabled.default is True
    hints = typing.get_type_hints(FirewallZones.set_forwarding)
    assert hints["enabled"] is bool
    assert hints["action"] == DefaultAction | str

    assert _doc(PacketFilter.set_rule_enabled) == (
        "Switch the rule *name* in *chain* on or off in place, without removing it: it keeps its"
        " place in the evaluation order and its other values. Paired read:"
        " ``get_rule(chain, name).enabled``. Raises ``KeyError`` if no rule with that name exists"
        " in *chain*. A family whose rules have no switch refuses ``False`` per value"
        " (``NotSupportedError``) before anything is sent; ``True`` there sends nothing. Where the"
        " family changes a rule's state only by removing the rule and adding it again, the driver"
        " carries the rule's other values and its place across and states the window in its"
        " ``lossy:`` line. A write rejected at any step raises naming the step; the driver puts"
        " nothing back. The state is then the as-found rule where the family commits atomically,"
        " otherwise the steps applied before the rejection."
    )
    assert (
        "every other *chain* parameter here is the same, except ``get_rule_counter_values`` and"
        " ``set_rule_enabled``, which take the bare enum." in _doc(PacketFilter.add_rule)
    )
    assert _doc(FirewallZones.set_zone_enabled) == (
        "Switch the zone *name* on or off, keeping its members and defaults; the member writes"
        " the zone's own switch only. Paired read: ``get_zone(name).enabled``. Raises"
        " ``KeyError`` if no zone with that name exists. A family whose zones have no switch"
        " refuses ``False`` per value (``NotSupportedError``) before anything is sent; ``True``"
        " there sends nothing. A write rejected at any step raises naming the step; the driver"
        " puts nothing back. The state is then the as-found zone where the family commits"
        " atomically, otherwise the steps applied before the rejection."
    )
    assert (
        "*enabled* is the pair's own switch (``ZonePolicy.enabled``): ``False`` writes the pair"
        " held switched off, ``True`` writes it on. A family whose pairs have no switch refuses"
        " ``False`` per value. On a family that holds one switch for both directions of a pair,"
        " the write sets that one switch, which both directions read."
        in _doc(FirewallZones.set_forwarding)
    )


# --- P12 and P13: NAT entries, shaping rules and QoS rules ---


def test_p12_p13_fields() -> None:
    from testprotocols.models import OneToManyNatRule, OneToOneNatRule, PortForwardRule
    from testprotocols.models.router import OutboundNatRule
    from testprotocols.models.sdwan_appliance import ShapingRule
    from testprotocols.models.switch import QosRule

    for record, after in (
        (PortForwardRule, "local_ports"),
        (OneToOneNatRule, "allowed_inbound"),
        (OutboundNatRule, "translated_address"),
        (ShapingRule, "priority_level"),
        (QosRule, "classifier"),
    ):
        names = [name for name, _, _ in _fields(record) if name not in _LATER_FIELDS]
        assert names[names.index(after) + 1 :] == ["enabled"], record
        enabled = record.__dataclass_fields__["enabled"]
        assert enabled.kw_only, record
        assert enabled.default is True, record
        assert str(enabled.type) == "bool", record
    assert [name for name, _, _ in _fields(OneToManyNatRule)] == [
        "public_ip",
        "uplink",
        "port_forwards",
        "unreported_matches",  # driver rules, P4
    ]
    assert _frozen(OutboundNatRule)
    assert OutboundNatRule("wan1").enabled is True
    assert ShapingRule("r", None, None).enabled is True
    assert QosRule("q", "").enabled is True


def test_p12_sentences() -> None:
    from testprotocols.models import OneToManyNatRule, OneToOneNatRule, PortForwardRule
    from testprotocols.models.router import OutboundNatRule
    from testprotocols.nat_rules import NatRules

    paragraph = (
        "``enabled`` is the entry's own administrative state. ``False`` means the device holds"
        " the entry switched off by the entry's own setting. ``True``"
        " otherwise, also on a family whose entries have no such switch. It is not part of the"
        " key: an entry held off occupies its key, and a request of that key writes the state"
        " the request gives. A family whose entries have no switch refuses ``False`` per value."
    )
    forwards = " A forward of ``OneToManyNatRule.port_forwards`` states its own."
    tail = " It is not whether the device translates by the entry (``NatRules.get_translations``)."
    assert paragraph + forwards + tail in _doc(PortForwardRule)
    for record in (OneToOneNatRule, OutboundNatRule):
        assert paragraph + tail in _doc(record), record
        assert "``OneToManyNatRule.port_forwards``" not in _doc(record).split("``enabled`` is")[1]
    assert (
        "The mapping has no state of its own in this record: each forward states its own"
        " (``PortForwardRule.enabled``)." in _doc(OneToManyNatRule)
    )
    assert (
        "Each list reports every entry the device holds, with its own state (``enabled``); an"
        " entry held off is never left out. The state is not part of an entry's key."
        in _doc(NatRules)
    )
    gone = "while the rule's uplink does not hold the ``OUTSIDE`` mark"
    for name in (
        "set_one_to_one_rules",
        "set_one_to_many_rules",
        "set_port_forwarding_rules",
        "set_outbound_rules",
    ):
        doc = _doc(getattr(NatRules, name))
        assert gone not in doc, name
        assert "Where the family holds NAT marks" not in doc, name
        assert (
            "A mark the rule needs is a setting of its own, ``set_nat_interface_marks``; this"
            " member never sets it." in doc
        ), name
        if name != "set_outbound_rules":
            assert (
                "Which interfaces the device needs marked for a static translation is a device"
                " check." in doc
            ), name
    one_to_one = _doc(NatRules.set_one_to_one_rules)
    assert "while a rule's uplink reads ``enabled=False``" not in one_to_one
    assert "get_one_to_one_uplink_states``, naming the uplink" not in one_to_one
    assert (
        "The per-uplink 1:1 switch is a setting of its own, ``set_one_to_one_uplink_enabled``;"
        " this member never sets it." in one_to_one
    )
    uplink = _doc(NatRules.set_one_to_one_uplink_enabled)
    assert "Switching an uplink off is allowed whatever rules are held; it changes no rule." in (
        uplink
    )
    assert "while rules that need it are held" not in uplink
    marks = _doc(NatRules.set_nat_interface_marks)
    assert "Removing a mark is allowed whatever rules are held; it changes no rule." in marks
    assert "while rules that need it are held" not in marks


def test_p13_sentences() -> None:
    from testprotocols.models.sdwan_appliance import ShapingRule
    from testprotocols.models.switch import QosRule
    from testprotocols.switch_qos import SwitchQos
    from testprotocols.traffic_shaping import TrafficShaping

    def paragraph(where: str) -> str:
        return (
            "``enabled`` is the rule's own administrative state. ``False`` means the device"
            " holds the rule in its list switched off: it keeps its place and matches nothing."
            " ``True`` otherwise, also on a family whose rules have no such switch. A read"
            " reports every rule in its place with its state; a write writes each rule's state"
            " as given, and a family whose rules have no switch refuses ``False`` per value."
            " The state is not part of the key, nor of the position. It is not whether the rule"
            f" shapes traffic on {where}."
        )

    assert paragraph("an uplink") in _doc(ShapingRule)
    assert paragraph("a port") in _doc(QosRule)
    assert (
        "Return the shaping rules in evaluation order. Each rule is returned with its own state"
        " (``ShapingRule.enabled``); a rule held switched off is returned in its place."
        in _doc(TrafficShaping.get_shaping_rules)
    )
    assert (
        "Return the QoS classification rules. Each rule is returned with its own state"
        " (``QosRule.enabled``); a rule held switched off is returned in its place."
        in _doc(SwitchQos.get_rules)
    )
    rules = _doc(SwitchQos.set_rules)
    assert (
        "A port the switch does not have is a ``KeyError``, before any write. An empty port list"
        " with a non-empty rule list holds the rules bound to no port; a family that cannot"
        " hold rules so refuses it per value (``NotSupportedError``), before any write." in rules
    )
    assert "is a ``ValueError``, and a port" not in rules
    assert "``ValueError``" not in rules
    ports = _doc(SwitchQos.get_rule_ports)
    assert "or ``[]``: the rules are bound to no port, whether or not rules are held." in ports
    assert "when no rules are held" not in ports
    assert "always sends a call the member accepts" in ports


# --- P15: management servers held switched off; the NTP client's own switch ---


def test_p15_fields() -> None:
    from testprotocols.models import AaaServerConfig, NtpServer, SnmpCommunity, SyslogServer

    for cls in (SyslogServer, NtpServer, AaaServerConfig, SnmpCommunity):
        name, annotation, default = _fields(cls)[-1]
        assert (name, annotation, default) == ("enabled", "bool", True), cls
        assert cls.__dataclass_fields__["enabled"].kw_only, cls
    assert [name for name, _, _ in _fields(AaaServerConfig)] == [
        "name",
        "address",
        "port",
        "acct_port",
        "protocol",
        "secret",
        "enabled",
    ]
    assert _frozen(SnmpCommunity)
    assert not _frozen(SyslogServer)
    assert SyslogServer("192.0.2.1").enabled is True
    assert NtpServer("192.0.2.1").enabled is True


def test_p15_aaa_client_parameters() -> None:
    from testprotocols.aaa_client import AaaClient

    add = inspect.signature(AaaClient.add_server).parameters
    assert list(add) == [
        "self",
        "name",
        "address",
        "secret",
        "port",
        "acct_port",
        "protocol",
        "enabled",
    ]
    assert add["enabled"].kind is inspect.Parameter.KEYWORD_ONLY
    assert add["enabled"].default is True
    assert str(add["enabled"].annotation) == "bool"
    update = inspect.signature(AaaClient.update_server).parameters
    assert list(update)[-1] == "enabled"
    assert update["enabled"].kind is inspect.Parameter.KEYWORD_ONLY
    assert update["enabled"].default is None
    assert str(update["enabled"].annotation) == "bool | None"


def test_p15_ntp_members() -> None:
    from _helpers import protocol_attrs
    from testprotocols.ntp_config import NtpConfig

    assert protocol_attrs(NtpConfig) == {
        "set_ntp_servers",
        "get_ntp_servers",
        "get_sync_state",
        "get_ntp_enabled",
        "set_ntp_enabled",
    }
    assert str(inspect.signature(NtpConfig.get_ntp_enabled).return_annotation) == "bool | None"
    set_sig = inspect.signature(NtpConfig.set_ntp_enabled)
    assert str(set_sig.parameters["enabled"].annotation) == "bool"
    assert str(set_sig.return_annotation) == "None"

    class Released:
        def set_ntp_servers(self) -> None: ...
        def get_ntp_servers(self) -> None: ...
        def get_sync_state(self) -> None: ...

    assert not isinstance(Released(), NtpConfig)


def test_p15_sync_status_values() -> None:
    from testprotocols.models.switch import NtpSyncStatus

    assert NtpSyncStatus.NOT_RUNNING.value == "not_running"
    assert [m.name for m in NtpSyncStatus] == [
        "SYNCHRONISED",
        "UNSYNCHRONISED",
        "NOT_RUNNING",
        "UNKNOWN",
    ]
    assert not hasattr(NtpSyncStatus, "DISABLED")
    assert "disabled" not in [m.value for m in NtpSyncStatus]


def test_p15_sentences() -> None:
    from testprotocols.aaa_client import AaaClient
    from testprotocols.models import AaaServerConfig, NtpServer, SnmpCommunity, SyslogServer
    from testprotocols.models.switch import NtpSyncStatus
    from testprotocols.ntp_config import NtpConfig
    from testprotocols.operator_login import OperatorLogin
    from testprotocols.syslog_config import SyslogConfig

    assert (
        "``enabled`` is the destination's administrative state. ``False`` means the device holds"
        " the destination in its configuration switched off; ``True`` otherwise, also on a family"
        " whose destination has no such switch. A family that cannot switch a destination off"
        " refuses ``False`` per value. A destination slot switched off that holds a host is a"
        " destination with ``enabled=False``; a slot that holds no host is none."
        in _doc(SyslogServer)
    )
    get = _doc(SyslogConfig.get_syslog_servers)
    assert (
        "Every destination the device holds is reported, one switched off with ``enabled=False``."
        " An empty *roles* list means every message of the roles the family can map, never none:"
        " a destination the device holds that no rule of the family selects any message for, or"
        " only messages no ``SyslogRole`` names, cannot be stated by the record and is not"
        " reported." in get
    )
    assert "receives no messages is not reported" not in get
    put = _doc(SyslogConfig.set_syslog_servers)
    assert (
        "So is a held destination that no rule of the family selects any message for, or only"
        " messages no ``SyslogRole`` names, which"
        " the read does not report."
    ) in put
    assert "receives no messages" not in put
    assert (
        "``enabled`` is the server entry's administrative state, as ``SyslogServer.enabled``"
        " states it for a destination. The NTP client's own switch is"
        " ``NtpConfig.get_ntp_enabled``." in _doc(NtpServer)
    )
    servers = _doc(NtpConfig.get_ntp_servers)
    assert servers.startswith(
        "Return every NTP server the device holds, one switched off with ``enabled=False``."
    )
    assert "Return the configured NTP servers" not in servers
    assert (
        "Return whether the device's NTP client is switched on. ``True``, ``False``, or ``None``"
        " where the family has no such switch. Three cases: where the family holds the switch,"
        " the read returns its state; where the family's cited pages establish that it has no"
        " such switch, the read returns ``None`` and the write refuses; where the cited pages"
        " neither show the switch nor establish its absence, both members raise"
        " ``NotSupportedError``." in _doc(NtpConfig.get_ntp_enabled)
    )
    write = _doc(NtpConfig.set_ntp_enabled)
    assert (
        "Write the switch of the device's NTP client; the member writes the switch only. Raises"
        " ``NotSupportedError`` where the family has no such switch, and where the cited pages"
        " neither show the switch nor establish its absence (``get_ntp_enabled``). A write"
        " rejected at any step raises naming the step; the driver puts nothing back. The state is"
        " then the as-found switch where the family commits atomically, otherwise the steps"
        " applied before the rejection." in write
    )
    status = _doc(NtpSyncStatus)
    assert (
        "``NOT_RUNNING``: synchronisation does not run on the device: its NTP client is switched"
        " off, or it holds no server. Which of the two is read from"
        ' ``NtpConfig.get_ntp_enabled`` and ``get_ntp_servers``. It never means "running, but'
        ' following none yet" (``UNSYNCHRONISED``).' in status
    )
    assert "``DISABLED``" not in status
    assert (
        "``enabled`` is the registered server's administrative state, as ``SyslogServer.enabled``"
        " states it for a destination; ``acct_port`` is its accounting part only."
        in _doc(AaaServerConfig)
    )
    assert (
        "*enabled* ``False`` registers the server switched off; a family that cannot switch a"
        " server off refuses it per value." in _doc(AaaClient.add_server)
    )
    assert "*enabled* switches the server on or off; ``None`` changes nothing." in _doc(
        AaaClient.update_server
    )
    assert (
        "``enabled`` is the community's administrative state, as ``SyslogServer.enabled`` states"
        " it for a destination." in _doc(SnmpCommunity)
    )
    # the three OperatorLogin sentences are gone; the remote-login-lines refusal went in round 2
    # (C2); the server-order refusal stays
    login = _doc(OperatorLogin.set_login_order)
    assert "The write does not switch the AAA model on" not in login
    assert "while the switch is off, naming ``set_aaa_model_enabled``" not in login
    for member in (OperatorLogin.set_command_authorization, OperatorLogin.set_accounting):
        text = _doc(member)
        assert "does not switch it on" not in text
        assert "naming ``set_aaa_model_enabled``" not in text
    assert "naming the lines and ``set_remote_login_auth``" not in login  # round 2, C2
    assert "Refused (``NotSupportedError``) where the family has none" in _doc(
        OperatorLogin.set_aaa_model_enabled
    )


def test_p15_operator_login_refusals_round_2() -> None:
    """Round 2 (C2): the refusals over another object go; the own undo stays."""
    from testprotocols.operator_login import OperatorLogin

    login = _doc(OperatorLogin.set_login_order)
    assert "while a line does not authenticate by the login order" not in login
    assert "The write does not switch the remote-login lines." in login
    model = _doc(OperatorLogin.set_aaa_model_enabled)
    assert (
        "Switching it off is allowed whatever orders are held, where the family's cited pages"
        " show the form. Where they document switching back on as unsupported, a write of"
        ' ``False`` is refused per value: switching back is this member\'s own undo ("Undo"),'
        " not another object's state." in model
    )
    assert "do not state what it does to the held orders" not in model
    assert "show the form and its effect" not in model


# --- P16, P17: a port's and an uplink's own setting, apart from its link ---


def test_p16_p17_fields() -> None:
    from testprotocols.models import (
        PoePortStatus,
        PortStatusEntry,
        UplinkStatus,
        WanConnectionState,
    )

    for cls in (PortStatusEntry, PoePortStatus, UplinkStatus, WanConnectionState):
        name, annotation, default = _fields(cls)[-1]
        assert (name, annotation, default) == ("admin_enabled", "bool | None", None), cls
        assert cls.__dataclass_fields__["admin_enabled"].kw_only, cls
    assert _frozen(WanConnectionState)
    assert not _frozen(PortStatusEntry)
    assert PortStatusEntry("p1", link_state=None).admin_enabled is None  # type: ignore[arg-type]


def test_p16_set_port_enabled() -> None:
    from testprotocols.port_link import PortLink

    member = PortLink.set_port_enabled
    sig = inspect.signature(member)
    assert list(sig.parameters) == ["self", "port", "enabled"]
    assert sig.parameters["port"].annotation == "str"
    assert sig.parameters["enabled"].annotation == "bool"
    assert sig.return_annotation == "None"
    text = _doc(member)
    assert "so the setting keeps one writer" not in text  # driver rules, P5
    assert "the write is sent, every read reports the new state" in text
    assert "Paired read: ``PortStatus.get_port_status(port).admin_enabled``." in text
    assert "raises ``KeyError`` for a port ``PortStatus`` does not list" in text
    assert (
        "the configured speed, duplex and negotiation of a physical port, and its administrative"
        " state" in _flat("packages/testprotocols/src/testprotocols/port_link.py")
    )


def test_p16_cpe_gateway_composes_port_link() -> None:
    from testprotocols.devices.cpe_gateway import CpeGatewayDevice
    from testprotocols.port_link import PortLink

    assert CpeGatewayDevice.__annotations__["port_link"] in ("PortLink", PortLink)


def test_p16_sentences() -> None:
    from testprotocols.models import PoePortStatus, PoeStatus, PortStatusEntry, SwitchPort
    from testprotocols.port_poe import PortPoe

    entry = _doc(PortStatusEntry)
    assert entry.startswith("Per-port state and counters, as the device reports them (read-only).")
    assert "Observed per-port link state and counters (read-only)." not in entry
    assert (
        "*admin_enabled* is the port's administrative state: ``False`` when the port is switched"
        " off by its own setting, ``True`` otherwise, also on a family whose port has no such"
        " setting; ``None`` where the family publishes no read of the setting. *link_state* is"
        " the port's link as the device finds it. On an archetype that composes ``SwitchPorts``"
        " the setting is the one ``SwitchPort.enabled`` writes; on a family whose routed"
        " interface on a physical port is the port itself, the one ``RoutedInterface.enabled``"
        " writes." in entry
    )
    assert (
        "``enabled`` is the port's administrative state: ``False`` when the port is switched off"
        " by its own setting; ``True`` otherwise. ``PortStatusEntry.admin_enabled`` reads the"
        " same setting." in _doc(SwitchPort)
    )
    assert (
        "*admin_enabled* is the port's PoE switch, the setting ``PortPoe.set_enabled`` writes,"
        " with the meanings of ``PortStatusEntry.admin_enabled``." in _doc(PoePortStatus)
    )
    assert "Paired read: ``get_status(port).admin_enabled``." in _doc(PortPoe.set_enabled)
    assert (
        "``OFF``: the port delivers no power and is neither searching nor at fault, its PoE"
        " switched off included (``PoePortStatus.admin_enabled``)." in _doc(PoeStatus)
    )


def test_p16_deprecations() -> None:
    import importlib

    from testprotocols.models import LinkState, PoeStatus

    assert (
        "Deprecated: ``DISABLED`` (the port switched off, whatever its link); an updated driver"
        " reports the link, ``DOWN`` where the family prints no link for a port switched off,"
        " with ``admin_enabled=False``. A reader that tested ``link_state is DISABLED`` tests"
        " ``admin_enabled is False``. Removal not before the first release 6 months after the"
        " release that deprecates it." in _doc(LinkState)
    )
    assert _doc(LinkState).startswith("The port's link as the device finds it.")
    assert "Observed per-port link state." not in _doc(LinkState)
    assert (
        "Deprecated: ``DISABLED`` (PoE switched off); an updated driver reports ``OFF`` with"
        " ``admin_enabled=False``. Removal not before the first release 6 months after the"
        " release that deprecates it." in _doc(PoeStatus)
    )
    # By name, so that the deprecated class is not a typed reference.
    admin_state = importlib.import_module("testprotocols.models.switch").PortAdminState
    # The marker is the standard one: its message is the docstring sentence below (checked by
    # ``deprecation_parity.py``), and ``category=None`` so that nothing warns at run time.
    assert "category=None, ) class PortAdminState(StrEnum):" in _flat(
        "packages/testprotocols/src/testprotocols/models/switch.py"
    )
    assert (
        "Deprecated, with no successor: an administrative state is a ``bool``"
        " (``SwitchPort.enabled``, ``PortStatusEntry.admin_enabled``). Removal not before the"
        " first release 6 months after the release that deprecates it." in _doc(admin_state)
    )
    assert (
        "A switch port's administrative state is ``SwitchPort.enabled``; a host interface is"
        " set ``up`` or ``down``, and the released words are those."
        in _flat("packages/testprotocols/src/testprotocols/models/networking.py")
    )
    assert "Not :class:" not in _flat(
        "packages/testprotocols/src/testprotocols/models/networking.py"
    )
    register = (_ROOT / "packages/testprotocols/DEPRECATIONS.md").read_text().splitlines()
    for item, replacement_start in (
        (
            "`testprotocols.models.switch:PortStatusEntry.link_state`: `LinkState.DISABLED`",
            "`LinkState.DOWN`",
        ),
        (
            "`testprotocols.models.switch:PoePortStatus.status`: `PoeStatus.DISABLED`",
            "`PoeStatus.OFF`",
        ),
        ("`testprotocols.models:PortAdminState`", "none (no successor)"),
    ):
        rows = [line for line in register if item in line]
        assert len(rows) == 1, item
        assert replacement_start in rows[0], item
        assert rows[0].endswith("| next release | next release + 6 months |"), item
    changelog = _flat("CHANGELOG.md")
    for subject in (
        "`testprotocols.models.switch:PortStatusEntry.link_state`: `LinkState.DISABLED`"
        " — deprecated.",
        "`testprotocols.models.switch:PoePortStatus.status`: `PoeStatus.DISABLED` — deprecated.",
        "`testprotocols.models:PortAdminState` — deprecated.",
    ):
        assert subject in changelog, subject


def test_p17_sentences() -> None:
    import importlib

    from testprotocols.models import UplinkState, UplinkStatus, WanConnectionState
    from testprotocols.wan_link_admin import WanLinkAdmin

    assert (
        "``DOWN`` and ``NOT_CONNECTED`` keep their meanings. No member names an uplink's own"
        " setting; it is ``UplinkStatus.admin_enabled``." in _doc(UplinkState)
    )
    assert (
        "*admin_enabled* is the uplink's administrative state: ``False`` when the uplink is"
        " switched off by its own setting (``WanLinkAdmin.bring_wan_down``); ``True`` otherwise,"
        " also on a family whose uplink has no such setting; ``None`` where the driver cannot"
        " tell. *state* stays the uplink's usability: an uplink switched off reads the state the"
        " family prints for it." in _doc(UplinkStatus)
    )
    assert (
        "*admin_enabled* is the connection's administrative state, the setting"
        " ``WanLinkAdmin.bring_wan_down`` writes, with the meanings of"
        " ``UplinkStatus.admin_enabled``. *status* stays the session's state."
        in _doc(WanConnectionState)
    )
    module = _doc(importlib.import_module("testprotocols.wan_link_admin"))
    assert (
        "An SD-WAN appliance composes it where its management plane holds a setting that"
        " switches an uplink off (the uplink name, ``UplinkStatus.admin_enabled`` as the paired"
        " read); link impairment stays the traffic controller's job" in module
    )
    assert "An API-managed appliance generally cannot" not in module
    for member in (WanLinkAdmin.bring_wan_down, WanLinkAdmin.bring_wan_up):
        text = _doc(member)
        assert (
            "The setting is read back by ``WanSession.get_wan_state(uplink).admin_enabled`` on"
            " the gateway, ``WanUplinks.get_uplink(uplink).admin_enabled`` on the appliance, and"
            " ``Router.get_wan_interface_status`` on the twin." in text
        )
        assert "The state is confirmed by" not in text
    from testprotocols.devices.sdwan import SdwanApplianceDevice

    appliance = _doc(SdwanApplianceDevice)
    assert (
        "``wan_admin`` switches an uplink's own setting off and on where the family holds one;"
        " ``routing`` stays the read-only surface." in appliance
    )
    assert "cannot admin-down its own uplink" not in appliance


def test_p17_appliance_composes_wan_admin() -> None:
    """Round 2 (C7): every SD-WAN appliance driver composes ``wan_admin``."""
    import typing

    from _helpers import protocol_attrs
    from testprotocols.devices.sdwan import SdwanApplianceDevice
    from testprotocols.wan_link_admin import WanLinkAdmin

    assert "wan_admin" in protocol_attrs(SdwanApplianceDevice)
    assert typing.get_type_hints(SdwanApplianceDevice)["wan_admin"] is WanLinkAdmin


def test_p17_staging_is_gone() -> None:
    import testprotocols.wan_link_admin as wan_link_admin
    from testprotocols.devices.sdwan import SdwanApplianceDevice

    for text in (_doc(SdwanApplianceDevice), _doc(wan_link_admin)):
        flat = " ".join(text.split())
        assert "does not compose the member yet" not in flat
        assert "staged in a family's own plugin" not in flat
    assert (
        "An SD-WAN appliance composes it where its management plane holds a setting that"
        " switches an uplink off" in _doc(wan_link_admin)
    )
    splits = _flat("packages/testprotocols/SPLITS.md")
    start = splits.index("## 2026-06-12 — `bring_wan_down` / `bring_wan_up` moved")
    entry = splits[start : splits.index(" --- ", start)]
    assert "**Update (2026-12-22, the own-state proposal, P17, round 2): reversed for the" in entry
    assert "`SdwanApplianceDevice` composes `wan_admin: WanLinkAdmin`" in entry
    assert "does not compose `wan_admin` yet" not in entry


# --- P18: Wi-Fi and CPE gateway switches ---


def test_p18_fields() -> None:
    from testprotocols.models.tr069 import AcsConfig
    from testprotocols.models.wifi import WifiBssConfig, WifiMeshStatus

    bss = {name: (ann, default) for name, ann, default in _fields(WifiBssConfig)}
    assert list(bss)[-1] == "access_point_enabled"
    assert bss["access_point_enabled"] == ("bool", True)
    field = {f.name: f for f in dataclasses.fields(WifiBssConfig)}["access_point_enabled"]
    assert field.kw_only is True
    mesh = {name: (ann, default) for name, ann, default in _fields(WifiMeshStatus)}
    assert list(mesh)[-1] == "meshed"
    assert mesh["meshed"] == ("bool | None", None)
    field = {f.name: f for f in dataclasses.fields(WifiMeshStatus)}["meshed"]
    assert field.kw_only is True
    assert mesh["enabled"] == ("bool", M)
    acs = {name: (ann, default) for name, ann, default in _fields(AcsConfig)}
    assert acs["enabled"] == ("AcsClientSwitchKind", M)
    assert next(iter(acs)) == "enabled"
    assert _frozen(AcsConfig)


def test_p18_acs_client_switch() -> None:
    """Round 2 (C8): the ACS client switch as a request enum and a result enum."""
    import enum
    import typing

    import testprotocols.models as models
    from testprotocols.models.tr069 import AcsClientSwitch, AcsClientSwitchKind, AcsConfig
    from testprotocols.tr069_client import Tr069Client

    assert issubclass(AcsClientSwitch, enum.StrEnum)
    assert issubclass(AcsClientSwitchKind, enum.StrEnum)
    assert {m.name: m.value for m in AcsClientSwitch} == {
        "ON": "on",
        "OFF": "off",
        "AS_HELD": "as_held",
    }
    assert {m.name: m.value for m in AcsClientSwitchKind} == {
        "ON": "on",
        "OFF": "off",
        "UNKNOWN": "unknown",
    }
    assert models.AcsClientSwitch is AcsClientSwitch
    assert models.AcsClientSwitchKind is AcsClientSwitchKind
    assert {"AcsClientSwitch", "AcsClientSwitchKind"} <= set(models.__all__)
    assert typing.get_type_hints(AcsConfig)["enabled"] is AcsClientSwitchKind

    sig = inspect.signature(Tr069Client.set_acs)
    assert list(sig.parameters) == ["self", "config", "enabled"]
    enabled = sig.parameters["enabled"]
    assert enabled.kind is inspect.Parameter.KEYWORD_ONLY
    assert enabled.default is inspect.Parameter.empty
    hints = typing.get_type_hints(Tr069Client.set_acs)
    assert hints["enabled"] is AcsClientSwitch
    assert hints["config"] is AcsConfig

    assert _doc(AcsClientSwitch) == (
        "The ACS client switch to write: the request enum. ``AS_HELD`` keeps the switch as held;"
        " nothing is sent for it."
    )
    assert _doc(AcsClientSwitchKind) == (
        "The ACS client switch, as read: the result enum. ``UNKNOWN``: the family publishes the"
        " switch's write and no read of it."
    )
    acs = _doc(AcsConfig)
    assert (
        "``enabled`` is the ACS client's switch, as read (``AcsClientSwitchKind``): ``UNKNOWN``"
        " only where the family publishes the switch's write and no read of it."
        " ``Tr069Client.set_acs`` does not write it; it writes the switch its *enabled* names."
        in acs
    )
    assert "``None``" not in acs.split("``enabled`` is the ACS client's switch", 1)[1]
    write = _doc(Tr069Client.set_acs)
    assert (
        "*enabled* is the client's switch: ``ON`` or ``OFF`` writes it, ``AS_HELD`` sends"
        " nothing for it. ``config.enabled`` is not read on a write, whichever value it holds;"
        " it is not written. Paired read: ``get_acs().enabled``; where it reads ``UNKNOWN`` the"
        " client is confirmed by ``is_tr069_connected``." in write
    )


def test_p18_access_point_switch() -> None:
    """Round 2 (C1): the serving access point's switch has its write."""
    import typing

    from _helpers import protocol_attrs
    from testprotocols.wifi_bss import WifiBss

    assert "set_access_point_enabled" in protocol_attrs(WifiBss)
    sig = inspect.signature(WifiBss.set_access_point_enabled)
    assert list(sig.parameters) == ["self", "name", "enabled"]
    assert all(p.default is inspect.Parameter.empty for p in sig.parameters.values())
    assert typing.get_type_hints(WifiBss.set_access_point_enabled) == {
        "name": str,
        "enabled": bool,
        "return": type(None),
    }
    assert _doc(WifiBss.set_access_point_enabled) == (
        "Switch the access point that serves the network name *name* on or off, keeping the"
        " BSS's other settings and its own switch (``set_enabled``). Paired read:"
        " ``get_bss_config(name).access_point_enabled``. Raises ``KeyError`` if no BSS with that"
        " name exists. A family with one switch per BSS refuses ``False`` per value"
        " (``NotSupportedError``) before anything is sent; ``True`` there sends nothing."
    )


def test_p18_fhs_reads() -> None:
    from _helpers import protocol_attrs
    from testprotocols.first_hop_security import FirstHopSecurity

    assert {"get_dhcp_snooping", "get_dai"} <= protocol_attrs(FirstHopSecurity)
    for name in ("get_dhcp_snooping", "get_dai"):
        sig = inspect.signature(getattr(FirstHopSecurity, name))
        assert list(sig.parameters) == ["self", "scope", "vlan"]
        assert str(sig.parameters["scope"].annotation) == "FhsScope"
        assert str(sig.parameters["vlan"].annotation) == "int | None"
        assert sig.parameters["vlan"].default is None
        assert str(sig.return_annotation) == "bool"

    class Released:
        def set_dhcp_snooping(self) -> None: ...
        def set_dhcp_snooping_trust(self) -> None: ...
        def get_dhcp_bindings(self) -> None: ...
        def set_dai(self) -> None: ...
        def set_arp_trust(self) -> None: ...

    assert not isinstance(Released(), FirstHopSecurity)
    assert "Paired read: ``get_dhcp_snooping``" in _doc(FirstHopSecurity.set_dhcp_snooping)
    assert "Paired read: ``get_dai``" in _doc(FirstHopSecurity.set_dai)


def test_p18_sentences() -> None:
    from testprotocols.auto_port_mapping import AutoPortMapping
    from testprotocols.first_hop_security import FirstHopSecurity
    from testprotocols.models.tr069 import AcsConfig
    from testprotocols.models.wifi import WifiBssConfig, WifiMeshStatus
    from testprotocols.wifi_mesh import WifiMesh

    assert (
        "``enabled`` is the BSS's administrative state, the switch ``WifiBss.set_enabled``"
        " writes. On a family whose BSS holds a second switch of its own, for the point that"
        " serves the network name, ``access_point_enabled`` reads it; ``True`` on a family"
        " without one. Neither field states the radio's switch (``WifiRadio.get_enabled``)."
        in _doc(WifiBssConfig)
    )
    assert (
        "``enabled`` is the participation switch ``WifiMesh.set_enabled`` writes; ``True`` on a"
        " family with no such switch. ``meshed`` is whether the device is part of a mesh now, as"
        " the device reports it; ``None`` where the family does not." in _doc(WifiMeshStatus)
    )
    mesh = _doc(WifiMesh.set_enabled)
    assert "A family with no such switch refuses ``False`` per value." in mesh
    assert "Paired read: ``get_mesh_status().enabled``." in mesh
    assert "On a write ``None`` keeps the switch as held." not in _doc(AcsConfig)
    read = _doc(AutoPortMapping.get_enabled)
    assert "Return whether *protocol*'s own switch is on;" in read
    assert "A device switch above every protocol is not part of the read." in read
    assert "Return whether *protocol* is enabled;" not in read
    for name, write in (("get_dhcp_snooping", "set_dhcp_snooping"), ("get_dai", "set_dai")):
        text = _doc(getattr(FirstHopSecurity, name))
        assert "paired read of ``" + write + "``" in text
        assert "``FhsScope.PER_VLAN`` with ``vlan=None`` is a caller error." in text
        assert "A family that publishes no read raises ``NotSupportedError``." in text
