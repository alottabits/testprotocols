"""Settings a router holds on an object the contract already states.

Proposal: ``docs/proposals/2027-01-02-router-settings.md`` (P1 to P6). The records hold no code,
so the caller errors the docstrings name (``ValueError``) are the driver's to raise.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
from enum import Enum, StrEnum
from pathlib import Path

import pytest
import testprotocols
import testprotocols.site_to_site_vpn as vpn_module
from testprotocols.aaa_client import NO_OWN_SETTING, AaaClient, NoOwnSetting
from testprotocols.models.networking import Secret, SecretForm
from testprotocols.models.radius import AaaServerConfig
from testprotocols.models.sdwan_appliance import (
    BgpNeighbor,
    BgpPeerGroup,
    BgpSetting,
    PeerGroupKey,
    PeerGroupKind,
    VpnHub,
    VpnPeerState,
    VpnPeerStatus,
    VpnSessionMetrics,
)
from testprotocols.models.switch import LinkAggregationGroup, NtpServer, SwitchPort
from testprotocols.models.switch_routing import InterfaceMode, RoutedInterface
from testprotocols.models.syslog import SyslogServer
from testprotocols.routed_interfaces import RoutedInterfaces
from testprotocols.site_to_site_vpn import SiteToSiteVpn, SiteToSiteVpnWhiteBox
from testprotocols.syslog_config import SyslogConfig

_PEER_KEY = "``(kind, name, uplink, remote_device, remote_transport, tunnel_address)``"


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _holds(obj: object, *fragments: str) -> None:
    doc = _doc(obj)
    for fragment in fragments:
        assert fragment in doc, fragment


_INTERFACE = RoutedInterface("Vlan10", InterfaceMode.SVI, "192.0.2.1", "192.0.2.0/24")
_GROUP = BgpPeerGroup(key=PeerGroupKey(kind=PeerGroupKind.GROUP, name="edge"))
_SECRET = Secret(SecretForm.CLEAR, "s3cret-value")

# The record, the fields it gains with their annotations, and another value for each.
_NEW_FIELDS: list[tuple[object, str, str, object]] = [
    (_INTERFACE, "vrf", "str | None", "mgmt"),
    (_INTERFACE, "description", "str | None", "to the lab"),
    (BgpNeighbor("192.0.2.2", 64512), "password", "Secret | None", _SECRET),
    (BgpNeighbor("192.0.2.2", 64512), "description", "str | None", "transit"),
    (_GROUP, "password", "Secret | None", _SECRET),
    (_GROUP, "description", "str | None", "transit"),
    (NtpServer("192.0.2.20"), "source", "str | None", "192.0.2.1"),
    (NtpServer("192.0.2.20"), "source_interface", "str | None", "Loopback0"),
    (SyslogServer("192.0.2.30"), "source", "str | None", "192.0.2.1"),
    (SyslogServer("192.0.2.30"), "source_interface", "str | None", "Loopback0"),
    (SyslogServer("192.0.2.30"), "facility", "int | None", 23),
    (VpnHub("203.0.113.1"), "tunnel_address", "str | None", "192.0.2.254"),
    (
        VpnPeerStatus("203.0.113.1", VpnPeerState.REACHABLE),
        "tunnel_address",
        "str | None",
        "192.0.2.254",
    ),
    (AaaServerConfig("rad", "192.0.2.10", 1812, None), "source", "str | None", "192.0.2.1"),
    (
        AaaServerConfig("rad", "192.0.2.10", 1812, None),
        "source_interface",
        "str | None",
        "Loopback0",
    ),
    (AaaServerConfig("rad", "192.0.2.10", 1812, None), "timeout_ms", "int | None", 1100),
]


@pytest.mark.parametrize(
    ("record", "name", "annotation", "value"),
    _NEW_FIELDS,
    ids=[f"{type(record).__name__}.{name}" for record, name, _, _ in _NEW_FIELDS],
)
def test_a_new_field_is_keyword_only_and_absent_by_default(
    record: object, name: str, annotation: str, value: object
) -> None:
    assert dataclasses.is_dataclass(record) and not isinstance(record, type)
    (found,) = [f for f in dataclasses.fields(record) if f.name == name]
    assert (str(found.type), found.default, found.kw_only) == (annotation, None, True)
    assert found.compare is True
    # A record built as before equals one with the default given, and differs with a value.
    assert dataclasses.replace(record, **{name: None}) == record
    assert dataclasses.replace(record, **{name: value}) != record


@pytest.mark.parametrize("record", [BgpNeighbor("192.0.2.2", 64512), _GROUP], ids=["peer", "group"])
def test_p2_the_password_is_left_out_of_repr(record: BgpNeighbor | BgpPeerGroup) -> None:
    (found,) = [f for f in dataclasses.fields(record) if f.name == "password"]
    assert found.repr is False
    shown = repr(dataclasses.replace(record, password=_SECRET, description="transit"))
    assert "password" not in shown and "s3cret-value" not in shown
    assert "description='transit'" in shown


# --- P1 --------------------------------------------------------------------------------


def test_p1_the_interface_states_its_instance_and_its_text() -> None:
    _holds(
        RoutedInterface,
        "*vrf* is the routing instance the interface is in",
        "It is no part of the key, which stays *name*.",
        "both reads give the same membership, also after a move",
        "Elsewhere the instance must exist; no write here creates one.",
        '``""`` is malformed (``ValueError``)',
        "the routing instance, the administrative state, the MTU and the description",
        "A text the device writes by itself where none is configured reads ``None`` where the "
        "family's pages give its form",
    )


def test_p1_a_move_keeps_what_the_interface_held_or_is_refused() -> None:
    _holds(
        RoutedInterfaces.set_interface,
        "A *vrf* other than the held one moves the interface.",
        "it reads them before the move",
        "the move is refused per value, naming the setting, before anything is sent",
        "*description* ``None`` takes a held text away.",
        "(``SwitchPort.description``, ``LinkAggregationGroup.name`` on some families)",
    )
    _holds(
        RoutedInterfaces.remove_interface,
        "The removal takes the interface's place in its routing instance with it, also where the "
        "instance lists its interfaces.",
        "the instance and the description: ``RoutedInterfaces.set_interface`` with *vrf* or "
        "*description* ``None``",
    )


def test_p1_the_lists_cover_every_instance() -> None:
    _holds(RoutedInterfaces, "The lists cover every routing instance.")
    module = importlib.import_module("testprotocols.models.switch_routing")
    for doc in (_doc(RoutedInterfaces), _doc(module)):
        assert "GAPS.md" not in doc
        assert "does not name a VRF" not in doc


# --- P2 --------------------------------------------------------------------------------


def test_p2_the_settings_a_group_can_hold_gain_two() -> None:
    assert [(m.name, m.value) for m in BgpSetting] == [
        ("REMOTE_AS", "remote_as"),
        ("ENABLED", "enabled"),
        ("IPV4_UNICAST", "ipv4_unicast"),
        ("PASSWORD", "password"),
        ("DESCRIPTION", "description"),
    ]
    assert issubclass(BgpSetting, StrEnum)


def test_p2_the_neighbour_states_its_password() -> None:
    doc = _doc(BgpNeighbor)
    assert doc.startswith("A configured BGP neighbor (minimal — timers/multihop grow on evidence).")
    _holds(
        BgpNeighbor,
        "the TCP MD5 signature (RFC 2385) that the neighbour holds itself",
        "``UNREADABLE`` says only that the read gives no form a write can take. It does not say "
        "that a password is held",
        "``None`` in *description* sends nothing where the held neighbour's *maybe_inherited* "
        "names it and the read gave ``None``.",
        "One case sends nothing, beside that of *description* below:",
        "Two held states the record cannot state",
        "It can still be removed.",
        "it asks for the password as held, and nothing is sent for it",
        "For any other neighbour it is a ``ValueError``: the caller supplies the password.",
        "``None`` in *password* does not say that the session is unprotected",
        "``DEVICE_STORED`` text can be bound to the neighbour or the group it was read from",
        "A ``CLEAR`` password is written in the family's form that leaves it clear, where it has "
        "one",
        "or a ``None`` beside which the neighbour may hold one (never in *password*, which then "
        "reads ``UNREADABLE``). On a write it makes no statement.",
        "No setting is part of what identifies the neighbour.",
    )


def test_p2_the_group_says_the_same_in_the_same_words() -> None:
    _holds(
        BgpPeerGroup,
        "``None`` in *remote_as*, *accepted_as*, *enabled*, *ipv4_unicast*, *password* or "
        "*description*: the group holds no such setting.",
        "*password* and *description* are the group's own. *description* is by the rules of "
        "``RoutedInterface.description``.",
        "What *password* ``None``, ``UNREADABLE`` and ``DEVICE_STORED`` say of a neighbour "
        "(``BgpNeighbor``) holds for a group in the same words.",
    )


def test_p2_the_secret_states_its_exception_and_the_device_check() -> None:
    _holds(
        Secret,
        "is malformed on a write (``ValueError``) in every family, except where a field's "
        "docstring lets it stand for the secret as held (``BgpNeighbor.password``, "
        "``BgpPeerGroup.password``).",
        "has an input form for stored text, or where a device check showed that the device takes "
        "its printed line back as stored text: the line entered again prints unchanged and "
        "still holds the first secret. The driver's ``source:`` line names the check and the "
        "release.",
        "has no input form and no device check showed one",
        "A form marked ``unverified:`` is never read so.",
    )


# --- P3, P4 ----------------------------------------------------------------------------


def test_p3_the_source_is_what_the_entry_names() -> None:
    _holds(
        NtpServer,
        "the source the server entry itself names for its requests",
        "It is not the interface they leave by.",
        "Another source on a held server edits that entry.",
        "*source_interface* is the interface's name as ``RoutedInterfaces`` lists it, on a read "
        "and in a request, also where the device spells it otherwise in this entry.",
        "In a request it is a ``ValueError``, and so is an empty or blank *source_interface*.",
    )


def test_p4_the_facility_selects_nothing() -> None:
    _holds(
        SyslogServer,
        "*source* and *source_interface* are by the rules of ``NtpServer``, for the messages to "
        "this destination.",
        "*facility* is the facility number (RFC 5424, 0 to 23)",
        "a number outside the range is a ``ValueError``, and one the family has no word for is "
        "refused per value.",
        "It selects nothing: which messages go is *roles* and *other_messages*.",
        "A held word that neither settles makes the read raise the no-acknowledgement error",
        "``None``: the entry, as the device shows it, states none.",
        "``None`` in a request leaves the entry without a statement of its own.",
    )


def test_p4_a_kept_destination_keeps_what_no_field_states() -> None:
    _holds(
        SyslogConfig.set_syslog_servers,
        "keeps the settings the record has no field for: its severity and message format.",
    )
    assert "facility" not in _doc(SyslogConfig.set_syslog_servers)


# --- P5 --------------------------------------------------------------------------------


def test_p5_name_and_tunnel_address_identify_a_hub() -> None:
    _holds(
        VpnHub,
        "the plugin maps it to the vendor's id, except as stated for *tunnel_address*.",
        "never a name of the test bed",
        "``None`` in a request asks for an entry that holds none, as on a read.",
        "*name* and *tunnel_address* together identify a hub, ``None`` included",
        "It is an address; anything else is a ``ValueError``.",
        "A family that requires one refuses it per value, naming this field",
        "The same two twice in a request is a ``ValueError``.",
    )
    _holds(
        SiteToSiteVpnWhiteBox.reset_tunnel,
        "A name that several hubs carry resets the sessions of each of them.",
    )


def test_p5_the_key_of_a_session_is_one_everywhere() -> None:
    released = "remote_device, remote_transport)``"
    for holder in (VpnPeerStatus, SiteToSiteVpn.get_vpn_peers):
        doc = _doc(holder)
        assert _PEER_KEY in doc
        assert released not in doc
    _holds(
        VpnPeerStatus,
        f"{_PEER_KEY} is unique",
        "It joins the record's key:",
        "Two sessions that differ in this address are two records, also where they differ in "
        "address family.",
        "Where it does not, and the two carry the same *tunnel_address* or none, the two sessions "
        "share every key part",
        "and only another *tunnel_address* keeps the two apart",
        "one record per peer (and remote part and tunnel address, where reported)",
        "the address is the session's alone",
        "Where two held entries answer to one session, the read raises the no-acknowledgement "
        "error, naming them",
    )
    for holder in (VpnPeerStatus, SiteToSiteVpn.get_vpn_peers):
        _holds(
            holder,
            "reports one record per ``(name, uplink, tunnel_address)``, the last ``None`` where "
            "the device prints none, with the state the device itself prints for those",
        )
    _holds(SiteToSiteVpn.get_vpn_peers, "and the two do not differ in *tunnel_address*")


def test_p5_no_metrics_record_resolves_the_tunnel_address() -> None:
    assert "tunnel_address" not in {f.name for f in dataclasses.fields(VpnSessionMetrics)}
    for holder in (VpnSessionMetrics, SiteToSiteVpn.get_vpn_session_metrics, vpn_module):
        assert "*tunnel_address*, which no metrics record resolves" in _doc(holder)


# --- P6 --------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["NO_OWN_SETTING", "NoOwnSetting"])
def test_p6_the_request_is_exported_at_the_top_level(name: str) -> None:
    assert name in testprotocols.__all__
    assert hasattr(testprotocols, name)


def test_p6_the_request_is_no_value() -> None:
    assert [(m.name, m.value) for m in NoOwnSetting] == [("NO_OWN_SETTING", "no_own_setting")]
    assert NO_OWN_SETTING is NoOwnSetting.NO_OWN_SETTING
    assert issubclass(NoOwnSetting, Enum) and not issubclass(NoOwnSetting, str)
    asked: object = NO_OWN_SETTING
    assert asked != "no_own_setting"


@pytest.mark.parametrize(
    ("name", "held"), [("source", "str"), ("source_interface", "str"), ("timeout_ms", "int")]
)
def test_p6_both_members_take_the_setting_by_keyword(name: str, held: str) -> None:
    for member, annotation in (
        (AaaClient.add_server, f"{held} | None"),
        (AaaClient.update_server, f"{held} | NoOwnSetting | None"),
    ):
        parameter = inspect.signature(member).parameters[name]
        assert parameter.annotation == annotation
        assert parameter.default is None
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY


def test_p6_the_texts() -> None:
    _holds(
        AaaServerConfig,
        "are settings of the server's own entry, or of the named object it is kept in",
        "There they are shared: a write changes the other servers too",
        "*source* and *source_interface* are by the rules of ``NtpServer``, for authentication",
        "in milliseconds",
    )
    _holds(
        AaaClient.add_server,
        "with ``None`` the driver sends none, and never a default of its own",
        "A family that counts whole seconds refuses another timeout per value.",
        "0 or less is a ``ValueError``.",
    )
    _holds(
        AaaClient.update_server,
        "``NO_OWN_SETTING`` takes the server's own value away",
        "except the ports on a protocol change and a held source that the other form replaces",
        "On a *protocol* change the source and the timeout are carried into the new entry.",
    )


# --- the rules and the tracking files --------------------------------------------------

_ROOT = Path(__file__).resolve().parents[3]


def _rule(name: str) -> str:
    """One of the "Driver-facing rules" (the bullet *name* opens), its whitespace collapsed."""
    text = (_ROOT / "docs" / "archetypes" / "README.md").read_text("utf-8")
    start = text.index(f"\n- **{name}.**") + 1
    return " ".join(text[start : text.index("\n- **", start)].split())


@pytest.mark.parametrize(
    ("rule", "text"),
    [
        (
            "Shared-object scope",
            "A field whose docstring says that it states only what the entry itself holds is not a "
            "shared setting where the device holds the value on another object: a value is refused "
            "per value, naming where the device holds it. *Why:* a family can hold both, and the "
            "entry would else read a value it does not hold.",
        ),
        (
            "Secrets",
            "or where a device check showed that the device takes its printed line back as stored "
            "text: the line entered again prints unchanged and still holds the first secret. The "
            "driver's `source:` line names the check and the release.",
        ),
        (
            "Secrets",
            "is malformed on a write (`ValueError`) in every family, except where a field's "
            "docstring lets it stand for the secret as held (`BgpNeighbor.password`, "
            "`BgpPeerGroup.password`).",
        ),
        (
            "Reads back",
            "`None` in `SyslogServer.facility` or `AaaServerConfig.timeout_ms` may read back as "
            "the value the device shows on every entry",
        ),
        (
            "Reads back",
            "`None` in `RoutedInterface.description` may read back as a text the device writes by "
            "itself",
        ),
    ],
)
def test_the_driver_facing_rules(rule: str, text: str) -> None:
    assert text in _rule(rule)


def test_p1_the_members_that_share_the_description_say_so() -> None:
    _holds(
        SwitchPort,
        "On some families *description* is the text ``RoutedInterface.description`` reports for a "
        "routed port, and a write through either changes both (``docs/archetypes/README.md``, "
        '"Shared-object scope").',
    )
    _holds(
        LinkAggregationGroup,
        "On some families *name* is the text ``RoutedInterface.description`` reports for the "
        "aggregate, and a write through either changes both (``docs/archetypes/README.md``, "
        '"Shared-object scope").',
    )


def test_what_was_left_out_has_an_entry() -> None:
    gaps = (_ROOT / "packages" / "testprotocols" / "GAPS.md").read_text("utf-8")
    assert "## 2026-06-14 — `Vrf` / multi-VRF awareness [closed 2027-01-02]" in gaps
    headings = [line for line in gaps.splitlines() if line.startswith("## 2027-01-02 — ")]
    assert len(headings) == 9
