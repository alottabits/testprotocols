"""Pins of the change ``docs/proposals/2026-12-27-servers-channels-bindings.md``, P1 to P6.

The shape and the defaults of what each item adds, the rules its docstrings state, and the texts it
replaced.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
from enum import StrEnum
from pathlib import Path

import pytest
from testprotocols.aaa_client import AaaClient
from testprotocols.models.radius import AaaContainer, AaaContainerKind, AaaServerConfig
from testprotocols.models.switch import (
    AggregationMode,
    BindingSource,
    FhsBinding,
    LinkAggregationGroup,
    NtpServer,
)
from testprotocols.models.syslog import SyslogRole, SyslogServer
from testprotocols.syslog_config import SyslogConfig

_POSITIONAL = inspect.Parameter.POSITIONAL_OR_KEYWORD
_KEYWORD = inspect.Parameter.KEYWORD_ONLY


def _doc(module: str, qualname: str) -> str:
    obj: object = importlib.import_module(f"testprotocols.{module}")
    for part in qualname.split("."):
        obj = getattr(obj, part)
    return " ".join((inspect.getdoc(obj) or "").split())


def _parameter(member: object, name: str) -> tuple[object, object, object]:
    assert callable(member)
    found = inspect.signature(member).parameters[name]
    return found.annotation, found.default, found.kind


def _fields(cls: type) -> list[tuple[str, object, bool]]:
    assert dataclasses.is_dataclass(cls)
    return [(f.name, f.type, f.kw_only is True) for f in dataclasses.fields(cls)]


_SELECTORS = ("update_server", "remove_server", "get_server", "test_server_reachable")

#: item, module, object, a text its docstring states.
GAINED: list[tuple[str, str, str, str]] = [
    (
        "P1",
        "models.radius",
        "AaaServerConfig",
        "*server_id* is the device's own identifier of the server, as text, and the server's key; "
        "the driver's docstring states its form. It holds every part that makes the server unique, "
        "the protocol, the instance and *held_in* included. A read always fills it; it is ``None`` "
        "only on a record a caller builds. A caller never writes one, and a test compares it only "
        "within one device.",
    ),
    (
        "P1",
        "models.radius",
        "AaaServerConfig",
        "*name* is ``None`` where the server has no name of its own. A driver does not put the "
        "device's identifier there, except where ``add_server`` takes only that as the name.",
    ),
    (
        "P1",
        "models.radius",
        "AaaServerConfig",
        "*held_in* is the object this server is part of and exists only in: the named entry whose "
        "further server it is (``ENTRY``), or the group it is private to (``SERVER_GROUP``). The "
        "first server of a named entry carries the entry's *name*, and *held_in* ``None``. A group "
        "that only refers to a server is not *held_in*.",
    ),
    (
        "P1",
        "models.radius",
        "AaaServerConfig",
        "*vrf* is the routing instance of the server itself: the one it names, else the one its "
        "named entry names. ``None``: neither names one, or it is the default one, which has no "
        'other name here (``docs/archetypes/README.md``, "One meaning of `vrf`"). With '
        "*group_vrfs* ``()`` the server is reached there. *group_vrfs* is filled only where the "
        "server states no instance and the groups that use it decide: it holds each instance they "
        "give, ``None`` for the default one, without repeats, and the server is reached in those. "
        "A group whose instance has no effect on the server is not in it. Where a server and its "
        "group both state an instance and the family's documents do not say which counts, the read "
        "raises the no-acknowledgement error.",
    ),
    (
        "P1",
        "aaa_client",
        "AaaClient.list_servers",
        "Every server the device holds is reported, each as an entry of its own: one without a "
        "name, a further server of a named entry, and one private to a server group included "
        "(``AaaServerConfig.held_in``).",
    ),
    *(
        (
            "P1",
            "aaa_client",
            f"AaaClient.{member}",
            "Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). "
            "*server_id* is taken from ``list_servers``; one the device does not hold raises "
            "``KeyError``. *name* selects by the name alone, whatever the protocol and the "
            "instance. One that two held servers carry is refused per value, naming their "
            "*server_id*, and nothing is picked or removed.",
        )
        for member in _SELECTORS
    ),
    *(
        (
            "P1",
            "aaa_client",
            f"AaaClient.{member}",
            "A server with *held_in* is changed or removed by its *server_id* where the family "
            "documents that write, else refused per value. ``remove_server`` of a named entry also "
            "removes its further servers; ``update_server`` keeps them, and the instance: to "
            "change that, remove the server and add it again. A changed part of the identifier, "
            "such as an address, gives a new *server_id*.",
        )
        for member in ("update_server", "remove_server")
    ),
    (
        "P1",
        "aaa_client",
        "AaaClient.update_server",
        "``list_servers`` then lists *name* twice, and each is reached by its *server_id*.",
    ),
    (
        "P1",
        "aaa_client",
        "AaaClient.add_server",
        "*name* is already registered where any held server carries it, in either protocol and in "
        "any instance.",
    ),
    (
        "P1",
        "aaa_client",
        "AaaClient.add_server",
        "*vrf* is the instance the server is reached in; ``None`` names none "
        '(``docs/archetypes/README.md``, "One meaning of `vrf`"). A family whose server entry has '
        "no form for it, or none for this protocol or address family, refuses it per value.",
    ),
    (
        "P1",
        "aaa_client",
        "AaaClient.get_server_order",
        "A server with *held_in* has no place of its own in this order. Any other server of "
        "*protocol* without a name, and two that carry one name, make the read raise the "
        "no-acknowledgement error, naming their *server_id*.",
    ),
    (
        "P1",
        "aaa_client",
        "AaaClient.set_server_order",
        "Where ``get_server_order`` raises over a server without a name, or over two that carry "
        "one name, the request is refused per value, naming their *server_id*.",
    ),
    (
        "P2",
        "models.switch",
        "NtpServer",
        "*vrf* is the routing instance the server is reached in, by the rules of "
        "``SyslogServer.vrf``. A server is identified by *host* (an address by value, a name "
        'without regard to case) and *vrf* together (``docs/archetypes/README.md``, "Matched by '
        'key"). The same two twice in a request is a caller error (``ValueError``), naming them, '
        "whatever *prefer* says; another *prefer* on a held server edits that entry. A second "
        "instance of one host is refused per value on a family that identifies a server by its "
        "host alone.",
    ),
    *(
        (
            "P2",
            "ntp_config",
            f"NtpConfig.{member}",
            "The list is the whole list, in every routing instance.",
        )
        for member in ("get_ntp_servers", "set_ntp_servers")
    ),
    (
        "P2",
        "ntp_config",
        "NtpConfig.set_ntp_servers",
        "Where the family's removal names less than the key, and would also take a server the "
        "request keeps, the request is refused per value, naming both. A request that leaves both "
        "out is sent. Writing the list without both, and then with the one to keep, is the way "
        "out.",
    ),
    (
        "P2",
        "models.switch",
        "NtpSyncState",
        "Where the list holds *server* in several instances, this read does not say which one the "
        "clock follows.",
    ),
    (
        "P3",
        "models.switch",
        "LinkAggregationGroup",
        "*mode* ``None`` means that the group has no member port and the family holds the mode on "
        "the ports. A driver never returns ``None`` because it could not read the mode: that read "
        "raises.",
    ),
    (
        "P3",
        "models.switch",
        "LinkAggregationGroup",
        "A family that holds the mode on the ports gives *mode* to each listed port. With no port "
        "listed there is none to give it to: any *mode* is accepted, the group is written without "
        "a port, and it reads back ``None``. ``None`` with a member port is a ``ValueError``. A "
        "family that holds the mode on the group refuses ``None`` per value.",
    ),
    (
        "P3",
        "link_aggregation",
        "LinkAggregation.list_groups",
        "Return every aggregation group, one without a member port included.",
    ),
    (
        "P4",
        "syslog_config",
        "SyslogConfig.get_syslog_servers",
        "A destination of a segment is reported with the segment's name as *vrf*.",
    ),
    (
        "P4",
        "syslog_config",
        "SyslogConfig.set_syslog_servers",
        "The list is the whole list, in every routing instance or segment. One that the list does "
        "not name ends without a destination.",
    ),
    *(
        (
            "P4",
            "syslog_config",
            f"SyslogConfig.{member}",
            "Where the family holds one switch per routing instance or segment, *vrf* names the "
            'one read or written (``docs/archetypes/README.md``, "One meaning of `vrf`"). A family '
            "with one switch for the device refuses a *vrf* per value.",
        )
        for member in ("get_syslog_enabled", "set_syslog_enabled")
    ),
    (
        "P4",
        "models.syslog",
        "SyslogServer",
        "*vrf* is the routing instance the destination is reached in, by the rules of "
        '``docs/archetypes/README.md``, "One meaning of `vrf`". ``None`` is the same instance as '
        "for routes and BGP. A family with no form for one refuses a *vrf* per value; where one "
        "list holds for every instance of the device, the message says so.",
    ),
    (
        "P5",
        "models.syslog",
        "SyslogServer",
        "A role is listed only where the destination receives all of its messages. A lowest "
        "severity does not count against it: the role is listed, and the driver's docstring names "
        "the limit. *other_messages* names, sorted and in the device's own words, the messages the "
        "destination receives beside those roles, a part of a role among them; the driver's "
        "docstring says which role such a word belongs to. ``()`` means that there are none. "
        "``SyslogRole.NONE`` means that the destination receives no role in full: with "
        "*other_messages* it receives those alone, with ``()`` nothing. It stands alone, and never "
        'means "switched off" (*enabled*).',
    ),
    (
        "P5",
        "models.syslog",
        "SyslogServer",
        "On a write the destination receives what the record says and nothing else: a held one "
        "asked for with the same words keeps them, and one asked for without them loses them. A "
        "word is written where the family's form can state it, so that a removed destination can "
        "be put back; any other word that the held destination does not carry is refused per "
        "value. ``NONE`` beside another role is a ``ValueError``. A family with no selection per "
        "destination refuses ``NONE`` and any word per value, and a family that cannot hold a "
        "destination without a selection refuses a request for one.",
    ),
    (
        "P5",
        "syslog_config",
        "SyslogConfig.get_syslog_servers",
        "*roles* is never empty in a read.",
    ),
    (
        "P6",
        "models.switch",
        "BindingSource",
        "``UNKNOWN`` is for reads only: the entry is in the table, and the device does not say how "
        "it came in, or says it in a word the driver does not recognise. As a request it is a "
        "``ValueError``, before anything is sent.",
    ),
    (
        "P6",
        "models.switch",
        "FhsBinding",
        "A driver always sets *source* and never relies on the default. Static entries do not "
        "expire.",
    ),
    (
        "P6",
        "first_hop_security",
        "FirstHopSecurity.get_dhcp_bindings",
        "An entry whose source the device does not give is reported with "
        "``BindingSource.UNKNOWN``.",
    ),
    (
        "P6",
        "first_hop_security",
        "FirstHopSecurity.set_dai",
        "``binding_source=BindingSource.UNKNOWN`` is a ``ValueError``, before anything is sent.",
    ),
]

#: The same, for a text the change replaced.
GONE: list[tuple[str, str, str, str]] = [
    ("P1", "aaa_client", "AaaClient.list_servers", "left out of this read"),
    ("P1", "aaa_client", "AaaClient.update_server", "returns the first entry"),
    ("P1", "aaa_client", "AaaClient.update_server", "``remove_server`` removes both"),
    ("P2", "models.switch", "NtpServer", "One host twice in a request is refused per value"),
    ("P2", "ntp_config", "NtpConfig.set_ntp_servers", "one of another routing instance"),
    ("P2", "ntp_config", "NtpConfig.get_ntp_servers", "one of another routing instance"),
    ("P3", "link_aggregation", "LinkAggregation.list_groups", "left out of this read"),
    ("P4", "models.syslog", "SyslogServer", "main table"),
    ("P4", "syslog_config", "SyslogConfig.get_syslog_servers", "One case is left out by design"),
    ("P4", "syslog_config", "SyslogConfig.set_syslog_servers", "a part of the network"),
    ("P5", "syslog_config", "SyslogConfig.get_syslog_servers", "cannot be stated by the record"),
    ("P5", "syslog_config", "SyslogConfig.set_syslog_servers", "which the read does not report"),
    ("P6", "models.switch", "FhsBinding", "MUST set"),
]


@pytest.mark.parametrize(("item", "module", "qualname", "text"), GAINED)
def test_the_docstring_states_the_text(item: str, module: str, qualname: str, text: str) -> None:
    assert text in _doc(module, qualname), item


@pytest.mark.parametrize(("item", "module", "qualname", "text"), GONE)
def test_the_docstring_no_longer_states(item: str, module: str, qualname: str, text: str) -> None:
    assert text not in _doc(module, qualname), item


# --- P1: every AAA server ---


def test_p1_container() -> None:
    assert issubclass(AaaContainerKind, StrEnum)
    assert [(m.name, m.value) for m in AaaContainerKind] == [
        ("ENTRY", "entry"),
        ("SERVER_GROUP", "server_group"),
    ]
    assert _fields(AaaContainer) == [("kind", "AaaContainerKind", False), ("name", "str", False)]
    entry = AaaContainer(AaaContainerKind.ENTRY, "corp")
    with pytest.raises(dataclasses.FrozenInstanceError):
        entry.name = "other"  # type: ignore[misc]  # frozen is what is under test
    # One name for an entry and for a group: the kind keeps them apart.
    assert entry != AaaContainer(AaaContainerKind.SERVER_GROUP, "corp")


def test_p1_server_fields() -> None:
    fields = _fields(AaaServerConfig)
    assert fields[0] == ("name", "str | None", False)
    assert fields[-4:] == [
        ("server_id", "str | None", True),
        ("held_in", "AaaContainer | None", True),
        ("vrf", "str | None", True),
        ("group_vrfs", "tuple[str | None, ...]", True),
    ]
    released = AaaServerConfig("rad-1", "192.0.2.10", 1812, 1813)
    assert released.server_id is None
    assert released.held_in is None
    assert released.vrf is None
    assert released.group_vrfs == ()
    assert AaaServerConfig(None, "192.0.2.10", 1812, None, server_id="7").name is None


def test_p1_signatures() -> None:
    assert _parameter(AaaClient.add_server, "name") == ("str", inspect.Parameter.empty, _POSITIONAL)
    assert _parameter(AaaClient.add_server, "vrf") == ("str | None", None, _KEYWORD)
    for member in _SELECTORS:
        call = getattr(AaaClient, member)
        assert _parameter(call, "name") == ("str | None", None, _POSITIONAL), member
        assert _parameter(call, "server_id") == ("str | None", None, _KEYWORD), member
    assert "vrf" not in inspect.signature(AaaClient.update_server).parameters
    # A positional call of 0.13.0 keeps its meaning.
    bound = inspect.signature(AaaClient.test_server_reachable).bind(None, "rad-1", 2.0)
    assert bound.arguments == {"self": None, "name": "rad-1", "timeout": 2.0}


# --- P2: an NTP server of another routing instance ---


def test_p2_the_instance_is_part_of_the_key() -> None:
    assert _fields(NtpServer) == [
        ("host", "str", False),
        ("prefer", "bool", False),
        ("enabled", "bool", True),
        ("vrf", "str | None", True),
    ]
    assert NtpServer("192.0.2.20", True).vrf is None
    assert NtpServer("192.0.2.20") != NtpServer("192.0.2.20", vrf="mgmt")


# --- P3: a port channel without a port ---


def test_p3_the_mode_can_be_none_and_the_default_stays() -> None:
    assert _fields(LinkAggregationGroup)[2] == ("mode", "AggregationMode | None", False)
    assert LinkAggregationGroup("Port-channel5", []).mode is AggregationMode.LACP
    assert LinkAggregationGroup("Port-channel5", [], None, group_id="5").mode is None


# --- P4: the syslog switch of every segment ---


def test_p4_the_switch_pair_takes_the_instance() -> None:
    for member in (SyslogConfig.get_syslog_enabled, SyslogConfig.set_syslog_enabled):
        assert _parameter(member, "vrf") == ("str | None", None, _KEYWORD), member


# --- P5: a destination that receives other messages, or none ---


def test_p5_no_role_in_full_and_the_words_beside_it() -> None:
    assert [(m.name, m.value) for m in SyslogRole] == [
        ("EVENT_LOG", "event_log"),
        ("FLOWS", "flows"),
        ("SECURITY", "security"),
        ("URLS", "urls"),
        ("NONE", "none"),
    ]
    released = SyslogServer("192.0.2.40", 514, [SyslogRole.EVENT_LOG])
    assert released.other_messages == ()
    other = SyslogServer("192.0.2.40", roles=[SyslogRole.NONE], other_messages=("change",))
    assert other != dataclasses.replace(other, other_messages=())
    assert other.enabled is True


# --- P6: a binding whose source the device does not give ---


def test_p6_the_source_nobody_gives() -> None:
    assert [(m.name, m.value) for m in BindingSource] == [
        ("DYNAMIC_SNOOPING", "dynamic_snooping"),
        ("STATIC", "static"),
        ("UNKNOWN", "unknown"),
    ]
    # The released default stays; a driver sets the field.
    assert FhsBinding("aa", "192.0.2.50", 10, "1").source is BindingSource.DYNAMIC_SNOOPING


# --- The driver-facing rules (2026-12-27-every-rule-shown.md, P1 and P9, and the exceptions) ---


@pytest.mark.parametrize(
    ("path", "text"),
    [
        (
            "docs/archetypes/README.md",
            "- **One meaning of `vrf`.** `vrf` names the part of the device that has its own",
        ),
        (
            "docs/archetypes/README.md",
            "An instance the device does not hold raises `KeyError` before anything is sent.",
        ),
        (
            "docs/archetypes/README.md",
            "- **Which lists cover every instance.** A list member without a *vrf* argument whose "
            "record has a `vrf` field covers every instance",
        ),
        (
            "docs/archetypes/README.md",
            "- **`None` in a request.** It states what the field's docstring says `None` is.",
        ),
        (
            "docs/archetypes/README.md",
            "One stated exception: a route bound to a probe that no tracking object follows",
        ),
        (
            "docs/archetypes/README.md",
            "One exception: `LinkAggregationGroup.mode` of a group without a port",
        ),
        (
            "docs/proposals/README.md",
            "A field whose docstring says that `None` makes no statement is no missing entry",
        ),
    ],
)
def test_the_rules_stand_in_the_documents(path: str, text: str) -> None:
    root = Path(__file__).resolve().parents[3]
    assert text in " ".join((root / path).read_text(encoding="utf-8").split())


# --- The contract review of 2026-12-27 ---

_URL_IN_ANOTHER_INSTANCE = (
    "In an instance ``ContentFiltering`` does not reach, a marked rule is a firewall rule too: it"
    " is reported, its URL named in ``unreported_matches``."
)
_NO_NETWORK_WITHOUT_AN_ID = (
    "A family that holds no network without an id raises ``KeyError`` for every *name*: it holds"
    " none."
)


@pytest.mark.parametrize(
    ("module", "path", "sentence"),
    [
        (
            "reachability_probe",
            "ReachabilityProbe.remove_probe",
            "unless a route or another line names it. The driver's docstring states how it"
            " recognises one.",
        ),
        (
            "static_routes",
            "StaticRoutes.add_static_route",
            "A record equal to the held entry sends nothing, also where its probe is gone.",
        ),
        ("appliance_vlans", "ApplianceVlans.get_vlan", _NO_NETWORK_WITHOUT_AN_ID),
        ("appliance_vlans", "ApplianceVlans.get_vlan", "Where two in *vrf* have it, the read"),
        ("appliance_vlans", "ApplianceVlans.delete_vlan", _NO_NETWORK_WITHOUT_AN_ID),
        ("appliance_vlans", "ApplianceVlans.delete_vlan", "Where two in *vrf* have it, the call"),
        (
            "appliance_vlans",
            "ApplianceVlans.delete_vlan",
            "or the network without an id named *name*, in *vrf* and in no other instance.",
        ),
        (
            "bgp",
            "Bgp.get_device_router_id",
            "For ``None`` the setting is the device-wide one, where the family has one. A name is"
            " refused per value",
        ),
        ("models.syslog", "SyslogServer", "accepts any roles but ``SyslogRole.NONE`` and sends"),
        (
            "syslog_config",
            "SyslogConfig.set_syslog_servers",
            "A family that can select per destination, in whatever form, refuses, per value, a role"
            " it cannot map: the destination receives what the record says and nothing else.",
        ),
        ("l3_firewall", "L3Firewall.get_outbound_rules", _URL_IN_ANOTHER_INSTANCE),
        ("l7_firewall", "L7Firewall.get_rules", _URL_IN_ANOTHER_INSTANCE),
        (
            "l3_firewall",
            "L3Firewall.set_outbound_rules",
            "leaves those rules alone, in the instance ``ContentFiltering`` reaches;",
        ),
        (
            "l7_firewall",
            "L7Firewall.set_rules",
            "leaves those rules alone, in the instance ``ContentFiltering`` reaches;",
        ),
        (
            "models.switch_routing",
            "RedundancyKind",
            "Another role in a request for an anycast group is a caller error (``ValueError``),"
            " and so is ``ACTIVE_ACTIVE`` for a group of another kind.",
        ),
        (
            "models.router",
            "ProbeConfig",
            "A *source_interface* takes the place of a held *source* there.",
        ),
        (
            "site_to_site_vpn",
            "SiteToSiteVpn.get_policy_routes",
            "The entries of every routing instance are returned; an instance the entry itself"
            " names is a condition and stands in ``PolicyRoute.unreported_matches``",
        ),
    ],
)
def test_the_review_sentences(module: str, path: str, sentence: str) -> None:
    owner: object = importlib.import_module(f"testprotocols.{module}")
    for part in path.split("."):
        owner = getattr(owner, part)
    assert sentence in " ".join((inspect.getdoc(owner) or "").split())
