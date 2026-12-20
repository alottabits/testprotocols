"""Unambiguous members (proposal 2026-12-05, P1 to P11)."""

from __future__ import annotations

import dataclasses
import inspect
import re
from enum import StrEnum
from typing import Any

import pytest
from _helpers import assert_str_value, protocol_attrs

M = dataclasses.MISSING


def _fields(cls: type) -> list[tuple[str, str, object]]:
    return [(f.name, str(f.type), f.default) for f in dataclasses.fields(cls)]


def _frozen(cls: type) -> bool:
    return bool(cls.__dataclass_params__.frozen)  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


# --- P1: the uplink limit pair and the declared-capacity pair ---


def test_p1_uplink_capacity() -> None:
    from testprotocols.models import UplinkCapacity
    from testprotocols.models.sdwan_appliance import UplinkCapacity as home

    assert UplinkCapacity is home and _frozen(home)
    assert _fields(home) == [("down_kbps", "int | None", M), ("up_kbps", "int | None", M)]
    no_defaults: Any = home
    with pytest.raises(TypeError):
        no_defaults()
    doc = _doc(home)
    # addendum P12: the clause "it limits no traffic" is removed; whether it caps is the tag
    assert "it limits no traffic" not in doc
    assert "the figure the device schedules or steers against" in doc
    assert "the operator declared nothing for it" in doc


def test_p1_declared_pair_members() -> None:
    from testprotocols.traffic_shaping import TrafficShaping

    new = {"set_uplink_declared_capacity", "get_uplink_declared_capacities"}
    attrs = protocol_attrs(TrafficShaping)
    assert new <= attrs
    write = inspect.signature(TrafficShaping.set_uplink_declared_capacity)
    read = inspect.signature(TrafficShaping.get_uplink_declared_capacities)
    assert list(write.parameters) == ["self", "uplink", "capacity"]
    assert list(read.parameters) == ["self"]
    assert read.return_annotation == "dict[str, DeclaredCapacity]"  # addendum P12

    def _stub(self: object, *args: object) -> None:
        return None

    released_only = type("ReleasedOnly", (), dict.fromkeys(attrs - new, _stub))
    assert not isinstance(released_only(), TrafficShaping)
    complete = type("Complete", (), dict.fromkeys(attrs, _stub))
    assert isinstance(complete(), TrafficShaping)


def test_p1_docstrings() -> None:
    from testprotocols.traffic_shaping import TrafficShaping

    declare = _doc(TrafficShaping.set_uplink_declared_capacity)
    for sentence in (
        "a record with both directions ``None`` removes the declaration",
        "refuses per value a record with one direction ``None``",
        "a family with no automatic mode refuses per value the record with both ``None``",
        "one device setting has one writer",  # addendum P12: inside the declaration sentence
    ):
        assert sentence in declare
    declared = _doc(TrafficShaping.get_uplink_declared_capacities)
    assert "lists every uplink and always returns a record" in declared
    assert "reads both directions ``None``" in declared
    limit = _doc(TrafficShaping.set_uplink_bandwidth)
    for doc in (limit, _doc(TrafficShaping.get_uplink_limits)):
        assert "a limit the device enforces on the uplink's traffic" in doc
    assert "refuses both members whole (``NotSupportedError``)" in limit
    assert "refuses per value a non-zero limit in the direction it cannot enforce" in limit
    # addendum P12 replaces UM-P1's capping sentence
    assert "A family whose declaration is shown to cap traffic implements this pair" not in limit
    assert (
        "A family whose enforced limit is also its load-balancing weight states in a ``lossy:``"
        " line that this write also moves the uplink's share of load-balanced traffic"
    ) in limit
    assert (
        "``None`` in a direction has one meaning, in the write and in the read: the operator"
        " declared nothing for that direction"
    ) in declare
    for doc in (declare, declared):
        assert "not this pair's business" in doc
    tuples = _doc(TrafficShaping.get_uplink_bandwidth)  # type: ignore[deprecated]  # the released member under test
    assert "the fields of ``get_uplink_limits()``" in tuples


# An uplink the device does not hold (the maintainer's decision of 2026-12-10)
def test_traffic_shaping_uplink_not_held_raises_key_error() -> None:
    from testprotocols.traffic_shaping import TrafficShaping

    write = (
        "An *uplink* the device does not hold raises ``KeyError``, from the driver's own read"
        " before any write."
    )
    assert write in _doc(TrafficShaping.set_uplink_declared_capacity)
    assert write in _doc(TrafficShaping.set_uplink_bandwidth)
    assert "Raises ``KeyError`` for an uplink the device does not hold." in _doc(
        TrafficShaping.get_class_counters
    )


# --- P2: uplink state is usability; role and basis beside it ---


def test_p2_uplink_state() -> None:
    from testprotocols.models import UplinkState
    from testprotocols.models.sdwan_appliance import UplinkState as home

    assert UplinkState is home
    assert [(m.name, m.value) for m in home] == [
        ("UP", "up"),
        ("DEGRADED", "degraded"),
        ("CONNECTING", "connecting"),
        ("DOWN", "down"),
        ("STANDBY", "standby"),
        ("NOT_CONNECTED", "not_connected"),
        ("UNKNOWN", "unknown"),
    ]
    for member in home:
        assert_str_value(member, member.value)
    doc = _doc(home)
    for fragment in (
        "never fails the list",
        "a cannot-tell member, never an ``OTHER``",
        "it is coming up and does not forward yet",
    ):
        assert fragment in doc
    assert "unstable / lossy / connecting" not in doc


def test_p2_basis_and_fields() -> None:
    from testprotocols.models import UplinkState, UplinkStateBasis, UplinkStatus
    from testprotocols.models.sdwan_appliance import UplinkStateBasis as home

    assert UplinkStateBasis is home
    assert [(m.name, m.value) for m in home] == [
        ("HEALTH_CHECK", "health_check"),
        ("INTERFACE", "interface"),
        ("CONTROL_CONNECTION", "control_connection"),
        ("COMPOSITE", "composite"),
        ("UNSTATED", "unstated"),
    ]
    for member in home:
        assert_str_value(member, member.value)
    basis_doc = _doc(home)
    assert "not a check of the data path" in basis_doc
    assert _fields(UplinkStatus)[:6] == [
        ("name", "str", M),
        ("state", "UplinkState", M),
        ("ip", "str", ""),
        ("gateway", "str", ""),
        ("public_ip", "str", ""),
        ("primary_dns", "str", ""),
    ]
    assert _fields(UplinkStatus)[6:8] == [
        ("carrying_traffic", "bool | None", None),
        ("state_basis", "UplinkStateBasis", home.UNSTATED),
    ]
    released = UplinkStatus("wan1", UplinkState.UP)
    assert released.ip == released.gateway == released.public_ip == released.primary_dns == ""
    assert released.carrying_traffic is None
    assert released.state_basis is home.UNSTATED
    doc = _doc(UplinkStatus)
    for fragment in (
        "with no reason implied",
        "On a role-publishing family every uplink therefore has a value",
        "a driver never derives the state from another basis",
        "The basis is per record",
        "``state is UplinkState.UP and carrying_traffic is False``",
        # the widened ``None`` sentence: the proposal's Design delta (2026-12-07)
        "no role is known: the family publishes none, or the driver does not recognise the"
        " uplink's status word",
        "save one whose word the driver does not recognise. A failed, disconnected or coming-up"
        " uplink reads ``False``",
    ):
        assert fragment in doc


def test_p2_standby_is_stated_deprecated_on_the_three_fields() -> None:
    from testprotocols.models import LinkHealthReport, LinkStatus, UplinkState, UplinkStatus

    docs = {cls.__name__: _doc(cls) for cls in (UplinkStatus, LinkStatus, LinkHealthReport)}
    for doc in docs.values():
        assert "Deprecated: ``UplinkState.STANDBY``" in doc
        # the member stays for the period: stated deprecated, never removed now
        assert "the first release 6 months after the release that deprecates it" in doc
        for removed_now in ("is removed", "has been removed", "no longer"):
            assert removed_now not in doc
    for name in ("LinkStatus", "LinkHealthReport"):
        assert "the role is read from ``UplinkStatus.carrying_traffic``" in docs[name]
    assert "carrying_traffic=False``" in docs["UplinkStatus"]
    assert UplinkState("standby") is UplinkState.STANDBY


# --- P3: the uplink name; UplinkStatus.transport; Router.get_link_health(uplink) ---

_POINTER = "the uplink name (``testprotocols.wan_uplinks``)"

# P3, "The members the rule binds", in the item's order: (module, owner, member or None).
BOUND: list[tuple[str, str, str | None]] = [
    ("testprotocols.wan_uplinks", "WanUplinks", "get_uplinks"),
    ("testprotocols.wan_uplinks", "WanUplinks", "get_uplink"),
    ("testprotocols.traffic_shaping", "TrafficShaping", "set_uplink_bandwidth"),
    ("testprotocols.traffic_shaping", "TrafficShaping", "get_uplink_limits"),
    ("testprotocols.traffic_shaping", "TrafficShaping", "get_uplink_bandwidth"),
    ("testprotocols.traffic_shaping", "TrafficShaping", "get_class_counters"),
    ("testprotocols.traffic_shaping", "TrafficShaping", "set_uplink_declared_capacity"),
    ("testprotocols.traffic_shaping", "TrafficShaping", "get_uplink_declared_capacities"),
    ("testprotocols.site_to_site_vpn", "SiteToSiteVpn", "get_vpn_path_metrics"),
    ("testprotocols.models.wan_edge", "PathMetrics", None),
    ("testprotocols.models.sdwan_appliance", "VpnPeerStatus", None),
    ("testprotocols.site_to_site_vpn", "SiteToSiteVpn", "get_vpn_session_metrics"),
    ("testprotocols.models.sdwan_appliance", "VpnSessionMetrics", None),
    ("testprotocols.models.sdwan_appliance", "UplinkSelectionRule", None),
    ("testprotocols.models.sdwan_appliance", "UplinkSelectionSettings", None),
    ("testprotocols.sdwan_policy_manager", "SdwanPolicyManager", "get_default_uplink"),
    ("testprotocols.sdwan_policy_manager", "SdwanPolicyManager", "set_default_uplink"),
    ("testprotocols.nat_rules", "NatRules", "get_uplink_translation"),
    ("testprotocols.nat_rules", "NatRules", "set_uplink_translation"),
    ("testprotocols.models.router", "UplinkTranslation", None),
    ("testprotocols.models.router", "OutboundNatRule", None),
    ("testprotocols.models.sdwan_appliance", "PortForwardRule", None),
    ("testprotocols.models.sdwan_appliance", "OneToOneNatRule", None),
    ("testprotocols.models.sdwan_appliance", "OneToManyNatRule", None),
    ("testprotocols.router", "Router", "get_wan_path_metrics"),
    ("testprotocols.router", "Router", "get_link_health"),
]


def test_p3_the_rule_sentence() -> None:
    from testprotocols import wan_uplinks

    doc = _doc(wan_uplinks)
    for fragment in (
        "the uplink name is the name ``get_uplinks()`` reports for the uplink, the device's own"
        " key for the WAN interface",
        "the driver translates between that key and the uplink name",
        "a write is refused per value (``NotSupportedError`` naming the uplink and the label)",
        "a read fails with the no-acknowledgement error naming the label rather than reporting"
        " an uplink it cannot name, since the record's key cannot be stated",
        "and every member that takes or returns an uplink uses that name",
    ):
        assert fragment in doc
    # I1 (A): the justification of NotSupportedError for an untranslatable label is gone
    assert "a read raises ``NotSupportedError`` naming the label" not in doc
    assert "so that a test tells an untranslatable label from a device failure" not in doc


@pytest.mark.parametrize(("module", "owner", "member"), BOUND)
def test_p3_every_bound_member_points_to_the_rule(
    module: str, owner: str, member: str | None
) -> None:
    import importlib

    target: object = getattr(importlib.import_module(module), owner)
    if member is not None:
        target = getattr(target, member)
    assert _POINTER in _doc(target)


def test_p3_transport() -> None:
    from testprotocols.models import UplinkState, UplinkStatus

    assert _fields(UplinkStatus)[8] == ("transport", "str | None", None)
    assert len(_fields(UplinkStatus)) == 9
    assert UplinkStatus("wan1", UplinkState.UP).transport is None
    assert "readable, never a key: two uplinks may share it" in _doc(UplinkStatus)


def test_p3_link_health_period_signature() -> None:
    from testprotocols.models import LinkHealthReport
    from testprotocols.router import Router

    sig = inspect.signature(Router.get_link_health)
    assert list(sig.parameters) == ["self", "uplink", "wan_label"]
    uplink, wan_label = sig.parameters["uplink"], sig.parameters["wan_label"]
    assert uplink.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD and uplink.default is None
    assert wan_label.kind is inspect.Parameter.KEYWORD_ONLY and wan_label.default is None
    assert uplink.annotation == wan_label.annotation == "str | None"

    def _stub(self: object, *args: object, **kwargs: object) -> None:
        return None

    attrs = protocol_attrs(Router)

    def released_get_link_health(self: object, wan_label: str) -> LinkHealthReport:
        raise NotImplementedError

    released = type(
        "Released",
        (),
        {**dict.fromkeys(attrs, _stub), "get_link_health": released_get_link_health},
    )
    assert isinstance(released(), Router)
    missing = type("Missing", (), dict.fromkeys(attrs - {"get_link_health"}, _stub))
    assert not isinstance(missing(), Router)

    doc = _doc(Router.get_link_health)
    for fragment in (
        "raises ``ValueError`` when both or neither is given",
        "warns (``DeprecationWarning``) when *wan_label* is used",
        "A positional caller is unaffected",
        "the migrated call never warns",
        "``stacklevel=2`` from the member",
        "nothing in ``testprotocols`` warns",
        "Deprecated: *wan_label*",
    ):
        assert fragment in doc


# --- P4: UplinkSelectionSettings and the default uplink ---


def test_p4_settings_record() -> None:
    from testprotocols.models.sdwan_appliance import UplinkSelectionSettings as home

    assert _frozen(home)
    assert _fields(home) == [
        ("default_uplink", "str", M),
        ("load_balancing_enabled", "bool | None", M),
        ("active_active_vpn", "bool | None", M),
    ]
    named = home("wan1", True, False)
    assert (named.default_uplink, named.load_balancing_enabled, named.active_active_vpn) == (
        "wan1",
        True,
        False,
    )
    none = home("", None, None)
    assert none.default_uplink == ""
    assert none.load_balancing_enabled is None and none.active_active_vpn is None
    doc = _doc(home)
    for fragment in (
        "the uplink the family designates as primary",
        "only while ``load_balancing_enabled`` is not ``True``",
        "a driver never names one by position or by inference from a cost or priority",
        "default-routed internet traffic is shared across more than one uplink",
        "a quantity of the overlay alone (a multipath limit) is not reported here",
        "never a constant",
    ):
        assert fragment in doc


def test_p4_default_uplink_members() -> None:
    from testprotocols.sdwan_policy_manager import SdwanPolicyManager

    read = inspect.signature(SdwanPolicyManager.get_default_uplink)
    write = inspect.signature(SdwanPolicyManager.set_default_uplink)
    assert read.return_annotation == "str"
    assert list(write.parameters) == ["self", "uplink"]
    uplink = write.parameters["uplink"]
    assert uplink.annotation == "str | None"
    assert uplink.default is inspect.Parameter.empty
    get_doc = _doc(SdwanPolicyManager.get_default_uplink)
    set_doc = _doc(SdwanPolicyManager.set_default_uplink)
    for fragment in (
        "the uplink the family designates as primary",
        "only while ``load_balancing_enabled`` is not ``True``",
        "a driver never names one by position or by inference from a cost or priority",
    ):
        assert fragment in get_doc
    assert '``""``' in get_doc and "no single default" in get_doc
    assert 'Deprecated: ``""`` as "no single default"' in get_doc
    assert "the return type becomes ``str | None``" in get_doc
    assert "``set_default_uplink(None)`` removes the primary" in set_doc
    assert "a family that always holds one refuses ``None`` per value" in set_doc
    # the released paragraph on a preference several uplinks share stays
    assert "the other uplinks sharing it are moved below *uplink*" in set_doc
    # the released sentences are replaced; each replacement is pinned as the positive control
    assert "The default uplink carries all default-routed traffic" not in get_doc
    assert "It carries all default-routed traffic that no uplink-selection rule" in get_doc
    assert "Changes only which uplink carries default-routed traffic" not in set_doc
    assert "Changes only which uplink the family designates as primary" in set_doc
    assert set_doc.startswith(
        "Set the network's default (primary) uplink, or remove it with ``None``."
    )


# --- P5: SwitchQos rule scope; trust mode alone ---


def test_p5_port_scope() -> None:
    from testprotocols.models import PortScope
    from testprotocols.models.switch import PortScope as home

    assert PortScope is home
    assert [(m.name, m.value) for m in home] == [("ALL", "all")]
    for member in home:
        assert_str_value(member, member.value)
    assert "every port of this switch" in _doc(home)


def test_p5_signatures() -> None:
    from testprotocols.switch_qos import SwitchQos

    write = inspect.signature(SwitchQos.set_rules)
    assert list(write.parameters) == ["self", "rules", "ports"]
    ports = write.parameters["ports"]
    assert ports.annotation == "PortScope | list[str] | None"
    assert ports.default is None
    attrs = protocol_attrs(SwitchQos)
    assert "get_rule_ports" in attrs
    read = inspect.signature(SwitchQos.get_rule_ports)
    assert list(read.parameters) == ["self"]
    assert read.return_annotation == "PortScope | list[str]"
    trust = inspect.signature(SwitchQos.set_trust_mode)
    assert list(trust.parameters) == ["self", "port", "mode"]

    def _stub(self: object, *args: object) -> None:
        return None

    complete = type("Complete", (), dict.fromkeys(attrs, _stub))
    assert isinstance(complete(), SwitchQos)
    missing = type("Missing", (), dict.fromkeys(attrs - {"get_rule_ports"}, _stub))
    assert not isinstance(missing(), SwitchQos)


def test_p5_docstrings() -> None:
    from testprotocols.switch_qos import SwitchQos

    rules = _doc(SwitchQos.set_rules)
    for fragment in (
        "replaces the list and the scope together",
        "on the ports named and on no other",
        "An empty port list with a non-empty rule list is a ``ValueError``",
        "a port the switch does not have a ``KeyError``, both before any write",
        "``set_rules([], ...)`` is accepted with any scope",
        "acts as ``PortScope.ALL``",
        '"Shared-object scope"',
        "refuses a port list per value",
        "the driver uses it",
        "warns (``DeprecationWarning``)",
        "``stacklevel=2`` from the member",
        "nothing in ``testprotocols`` warns",
        "the migrated call never warns",
        "Deprecated: a call without *ports*",
    ):
        assert fragment in rules, fragment
    failure = (
        "A write rejected at any step raises naming the step; the driver puts nothing back. "
        "The state is then the as-found rule list where the family commits atomically, "
        "otherwise the steps applied before the rejection; the sentence covers the scope."
    )
    assert failure in rules
    ports = _doc(SwitchQos.get_rule_ports)
    assert "``[]`` when no rules are held" in ports
    assert "always sends a call the member accepts" in ports
    trust = _doc(SwitchQos.set_trust_mode)
    assert "changes only the trust mode of the port; the rules' attachment does not follow it" in (
        trust
    )
    docs = [_doc(SwitchQos)] + [_doc(getattr(SwitchQos, m)) for m in protocol_attrs(SwitchQos)]
    assert all(docs) and "replaces the list and the scope together" in " ".join(docs)
    for doc in docs:
        assert "where the family's convention attaches them" not in doc


# --- P6: the peer name and the session key (protocol side) ---


def test_p6_peer_record() -> None:
    from testprotocols.models.sdwan_appliance import VpnPeerState, VpnPeerStatus

    assert _fields(VpnPeerStatus)[:3] == [
        ("name", "str", M),
        ("state", "VpnPeerState", M),
        ("uplink", "str", ""),
    ]
    # addendum P1 appends kind after the two remote parts
    assert _fields(VpnPeerStatus)[5:7] == [
        ("remote_device", "str | None", None),
        ("remote_transport", "str | None", None),
    ]
    assert [f[0] for f in _fields(VpnPeerStatus)][3:5] == ["uptime_seconds", "uptime_start"]
    assert len(_fields(VpnPeerStatus)) == 8
    peer = VpnPeerStatus("hub-a", VpnPeerState.REACHABLE)
    assert (peer.name, peer.state, peer.uplink) == ("hub-a", VpnPeerState.REACHABLE, "")
    assert (peer.remote_device, peer.remote_transport) == (None, None)
    doc = _doc(VpnPeerStatus)
    for fragment in (
        # addendum P1: the namespace per kind, the five-part key, the narrowed refusal
        "``name`` is the name ``VpnHub.name`` takes for the same site, one namespace per family",
        "A driver refuses ``get_vpn_peers`` (``NotSupportedError``) where it cannot name a"
        " peer at all",
        "The record's key is the device's own key for the session, complete:"
        " ``(kind, name, uplink, remote_device, remote_transport)`` is unique",
        "A family that builds one session per pair of local uplink and remote transport, or per"
        " remote device of a site, reports one record per session, each with the state the"
        " device prints for that session: nothing folded, nothing repeated, and no record whose"
        " state stands for several sessions",
        "*remote_transport* is the peer's transport the session runs to, as the device names it;"
        " it is not an uplink of this device, so it is not named ``uplink``",
        "*remote_device* is the device's own identifier for the far-end device (a system"
        " address), filled where the peer name is a site that may hold more than one device",
        "the record names no remote transport",
        "the record names no remote device",
        "Where the family does not report the local uplink, the record's ``uplink`` is not"
        " reported and there is one record per peer (and remote part, where reported)",
        "A family that holds sessions per remote transport but cannot name the remote transport"
        " in its read reports one record per ``(name, uplink)`` with the state the device itself"
        " prints for that pair, or refuses ``get_vpn_peers`` where the device prints only"
        " per-session states",
        "a driver never derives a pair's state from its sessions' states",
        '"Nothing derived"',
        "Disagreeing sessions are never reported as ``VpnPeerState.UNKNOWN``, which keeps its"
        " cannot-tell meaning",
        "The uptime fields are per record",
        "the uplink name (``testprotocols.wan_uplinks``)",
    ):
        assert fragment in doc, fragment
    assert "the plugin maps the vendor's peer identifier" not in doc
    assert "testbed-level site name" not in doc


def test_p6_members() -> None:
    from testprotocols.models.sdwan_appliance import VpnHub
    from testprotocols.site_to_site_vpn import SiteToSiteVpn, SiteToSiteVpnWhiteBox

    peers = _doc(SiteToSiteVpn.get_vpn_peers)
    for fragment in (
        "one record per session",
        "the name ``VpnHub.name`` takes for the same site",
        "refuses ``get_vpn_peers`` (``NotSupportedError``) where it cannot name a peer at all",
        "Where it cannot state the key, the read fails with the no-acknowledgement error, naming"
        " the peer",
        "never reported as ``VpnPeerState.UNKNOWN``",
        "Empty list when the device participates in no overlay.",
    ):
        assert fragment in peers, fragment
    sig = inspect.signature(SiteToSiteVpn.get_vpn_peers)
    assert list(sig.parameters) == ["self"]
    assert sig.return_annotation == "list[VpnPeerStatus]"
    reset = _doc(SiteToSiteVpnWhiteBox.reset_tunnel)
    for fragment in (
        "over every session",
        "confirmed on each record of the peer",
        "its name as ``get_vpn_peers`` reports it",
    ):
        assert fragment in reset, fragment
    assert list(inspect.signature(SiteToSiteVpnWhiteBox.reset_tunnel).parameters) == [
        "self",
        "peer",
    ]
    hub = _doc(VpnHub)
    assert "``name`` is the name ``VpnPeerStatus.name`` reports for the same site" in hub
    assert _fields(VpnHub) == [
        ("name", "str", M),
        ("use_default_route", "bool", False),
        ("default_route_enabled", "bool", True),  # own state per object, P4
    ]


# --- P11: overlay metrics per session; the per-uplink read deprecated ---


def test_p11_record_and_span() -> None:
    from testprotocols.models import VpnMetricsSpan, VpnSessionMetrics
    from testprotocols.models.sdwan_appliance import VpnMetricsSpan as span_home
    from testprotocols.models.sdwan_appliance import VpnSessionMetrics as home

    assert VpnSessionMetrics is home and VpnMetricsSpan is span_home and _frozen(home)
    # addendum P2: kind added first, name widened to str | None
    assert _fields(home) == [
        ("kind", "VpnPeerKind | None", M),
        ("name", "str | None", M),
        ("uplink", "str | None", M),
        ("remote_device", "str | None", M),
        ("remote_transport", "str | None", M),
        ("latency_ms", "float | None", M),
        ("jitter_ms", "float | None", M),
        ("loss_percent", "float | None", M),
        ("mos", "float | None", M),
        ("figures_span", "VpnMetricsSpan", M),
    ]
    from testprotocols.models.sdwan_appliance import VpnPeerKind

    full = (
        VpnPeerKind.SITE,
        "hub-a",
        "wan1",
        None,
        None,
        12.5,
        1.0,
        0.0,
        None,
        VpnMetricsSpan.REQUESTED_WINDOW,
    )
    record = home(*full)
    assert dataclasses.astuple(record) == full
    no_defaults: Any = home
    with pytest.raises(TypeError):
        no_defaults(*full[:-1])
    assert [(m.name, m.value) for m in VpnMetricsSpan] == [
        ("REQUESTED_WINDOW", "requested_window"),
        ("DEVICE_WINDOW", "device_window"),
        ("CURRENT", "current"),
        ("UNSTATED", "unstated"),
    ]
    for member in VpnMetricsSpan:
        assert_str_value(member, member.value)
    doc = _doc(home)
    for fragment in (  # addendum P2 restates the key with "not resolved" parts
        "Overlay path quality as the device measures it over the window, at the grain the"
        " family publishes.",
        "``(kind, name, uplink, remote_device, remote_transport)``",
        "a figure per pair of local uplink and remote site has the remote parts ``None``",
        '"Nothing derived"',
    ):
        assert fragment in doc, fragment
    span = _doc(VpnMetricsSpan)
    assert "``UNSTATED`` is its cannot-tell member" in span
    assert "A probe the driver runs for the window reads ``REQUESTED_WINDOW``" in span


def test_p11_session_read() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    attrs = protocol_attrs(SiteToSiteVpn)
    assert "get_vpn_session_metrics" in attrs
    sig = inspect.signature(SiteToSiteVpn.get_vpn_session_metrics)
    assert list(sig.parameters) == ["self", "timespan_s"]
    assert sig.parameters["timespan_s"].annotation == "int"
    assert sig.return_annotation == "list[VpnSessionMetrics]"
    doc = _doc(SiteToSiteVpn.get_vpn_session_metrics)
    for fragment in (
        "One record per key the family's grain resolves",  # addendum P2
        "nothing is aggregated across sessions, peers or uplinks",
        "the key is unique in the list",
        "never computes one from others",
        "whether from the samples of one session or across sessions",
        "An empty list means that nothing had a measurement in the window",  # addendum P2
        "reads ``get_vpn_peers``",
        "requires the same span on both",
        "refuses the member (``NotSupportedError``, naming the grains)",  # addendum P2
        "the caller selects by any key part",
    ):
        assert fragment in doc, fragment

    def _stub(self: object, *args: object) -> None:
        return None

    released = attrs - {"get_vpn_session_metrics"}
    released_only = type("ReleasedOnly", (), dict.fromkeys(released, _stub))
    complete = type("Complete", (), dict.fromkeys(attrs, _stub))
    assert not isinstance(released_only(), SiteToSiteVpn)
    assert isinstance(complete(), SiteToSiteVpn)


_PATH_METRICS_MARKER = (
    "Deprecated: use get_vpn_session_metrics. Removal not before the first release 6 months "
    "after the release that deprecates it."
)


def test_p11_path_metrics_is_deprecated() -> None:
    from pathlib import Path

    from contract_surface import read_surface
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    root = Path(__file__).resolve().parents[3]
    (vpn,) = [
        s for s in read_surface(root).by_name("SiteToSiteVpn") if s.package == "testprotocols"
    ]
    path = vpn.members["get_vpn_path_metrics"]
    assert path.deprecated and path.marker == _PATH_METRICS_MARKER
    assert not vpn.members["get_vpn_session_metrics"].deprecated
    sig = inspect.signature(SiteToSiteVpn.get_vpn_path_metrics)  # type: ignore[deprecated]  # the released member under test
    assert list(sig.parameters) == ["self", "timespan_s", "peer"]
    assert sig.parameters["peer"].default is None
    assert sig.return_annotation == "dict[str, PathMetrics]"
    doc = _doc(SiteToSiteVpn.get_vpn_path_metrics)  # type: ignore[deprecated]  # the released member under test
    for fragment in (
        "the device's own per-uplink figure",
        "*peer* is refused per value (``NotSupportedError``)",
        "``lossy:`` line, or refuses the read",
        "a driver that would have to average or otherwise combine sessions refuses the member",
        "the name ``VpnHub.name`` takes for the same site",
    ):
        assert fragment in doc, fragment
    for gone in ("aggregated over every overlay peer", "a windowed aggregate", "testbed-level"):
        assert gone not in doc, gone


# --- P7: the released paired reads and writes under "Read and write reach" ---

_REACH_POINTER = '(``docs/archetypes/README.md``, "Read and write reach")'

_UPDATE = (
    "Create the object, or update in place the parameters the record holds; every other"
    " parameter keeps its value; a family that can only recreate carries the other values"
    " across or refuses"
)
_CONFIG = (
    "reported fields are written; an object in the record is created or updated in place, one"
    " absent is removed only if the read reports it; unreported parameters keep their values"
)
_LIST = (
    "replaces and removes only what its read reports; an unreported entry is left alone, and a"
    " write that would have to remove it is refused per value"
)
_HELD = "a held destination that receives no messages is left alone"

# P7's table, rows 1 to 5, in the item's order: (module, class, write member, fragments).
REACH: list[tuple[str, str, str, tuple[str, ...]]] = [
    ("testprotocols.appliance_vlans", "ApplianceVlans", "set_vlan", (_UPDATE,)),
    ("testprotocols.gateway_redundancy", "GatewayRedundancy", "set_group", (_UPDATE,)),
    ("testprotocols.interface_dhcp", "InterfaceDhcp", "set_interface_dhcp", (_UPDATE,)),
    ("testprotocols.link_aggregation", "LinkAggregation", "set_group", (_UPDATE,)),
    ("testprotocols.routed_interfaces", "RoutedInterfaces", "set_interface", (_UPDATE,)),
    ("testprotocols.switch_ports", "SwitchPorts", "set_port", (_UPDATE,)),
    ("testprotocols.port_security", "PortSecurity", "set_access_policy", (_UPDATE,)),
    ("testprotocols.storm_control", "StormControl", "set_config", (_UPDATE,)),
    ("testprotocols.spanning_tree", "SpanningTree", "set_port_config", (_UPDATE,)),
    ("testprotocols.bgp", "Bgp", "set_bgp_config", (_CONFIG,)),
    ("testprotocols.ospf", "Ospf", "set_ospf_config", (_CONFIG,)),
    ("testprotocols.site_to_site_vpn", "SiteToSiteVpn", "set_vpn_config", (_CONFIG,)),
    ("testprotocols.l3_firewall", "L3Firewall", "set_outbound_rules", (_LIST,)),
    ("testprotocols.l3_firewall", "L3Firewall", "set_inbound_rules", (_LIST,)),
    ("testprotocols.l3_firewall", "L3Firewall", "set_vpn_rules", (_LIST,)),
    ("testprotocols.l7_firewall", "L7Firewall", "set_rules", (_LIST,)),
    ("testprotocols.nat_rules", "NatRules", "set_one_to_one_rules", (_LIST,)),
    ("testprotocols.nat_rules", "NatRules", "set_one_to_many_rules", (_LIST,)),
    ("testprotocols.nat_rules", "NatRules", "set_port_forwarding_rules", (_LIST,)),
    ("testprotocols.traffic_shaping", "TrafficShaping", "set_shaping_rules", (_LIST,)),
    ("testprotocols.sdwan_policy_manager", "SdwanPolicyManager", "set_uplink_selection", (_LIST,)),
    ("testprotocols.content_filtering", "ContentFiltering", "set_blocked_categories", (_LIST,)),
    ("testprotocols.content_filtering", "ContentFiltering", "set_url_rules", (_LIST,)),
    ("testprotocols.ntp_config", "NtpConfig", "set_ntp_servers", (_LIST,)),
    ("testprotocols.syslog_config", "SyslogConfig", "set_syslog_servers", (_LIST, _HELD)),
]


def _target(module: str, owner: str | None, member: str | None) -> object:
    import importlib

    target: object = importlib.import_module(module)
    for name in (owner, member):
        if name is not None:
            target = getattr(target, name)
    return target


def test_p7_the_table_has_twenty_five_writes() -> None:
    assert len(REACH) == 25
    assert len({(m, c, w) for m, c, w, _ in REACH}) == 25


@pytest.mark.parametrize(("module", "owner", "member", "fragments"), REACH)
def test_p7_every_listed_write_cites_the_reach_rule(
    module: str, owner: str, member: str, fragments: tuple[str, ...]
) -> None:
    doc = _doc(_target(module, owner, member))
    assert _REACH_POINTER in doc
    for fragment in fragments:
        assert fragment in doc, fragment


# The phrases P7 removes, with a phrase that stays in the same docstring as the positive
# control: (module, owner or None, member or None, gone, kept).
GONE: list[tuple[str, str | None, str | None, str, str]] = [
    ("testprotocols.appliance_vlans", "ApplianceVlans", "set_vlan", "Create or replace", _UPDATE),
    (
        "testprotocols.gateway_redundancy",
        "GatewayRedundancy",
        "set_group",
        "Create or replace",
        "the as-found group ``(group.interface, group.group_id)``",  # addendum P7: the full key
    ),
    (
        "testprotocols.interface_dhcp",
        "InterfaceDhcp",
        "set_interface_dhcp",
        "Create or replace",
        "In server mode the pool is the config's *network* and *gateway*",
    ),
    (
        "testprotocols.link_aggregation",
        "LinkAggregation",
        "set_group",
        "Create or replace",
        "reports its member ports in no particular order",
    ),
    (
        "testprotocols.routed_interfaces",
        "RoutedInterfaces",
        "set_interface",
        "Create or replace",
        "``enabled`` follows the interface's nature",
    ),
    ("testprotocols.switch_ports", "SwitchPorts", "set_port", "Create or replace", _UPDATE),
    (
        "testprotocols.site_to_site_vpn",
        None,
        None,
        "read and replaced whole",
        "role and hubs are semantically coupled",
    ),
    (
        "testprotocols.models.sdwan_appliance",
        "SiteToSiteVpnConfig",
        None,
        "read and replaced whole",
        "lists the hubs the device holds entries for, under any role",
    ),
    (
        "testprotocols.models.sdwan_appliance",
        "BgpConfig",
        None,
        "read and replaced whole",
        "lists CIDRs announced to peers",
    ),
    (
        "testprotocols.models.sdwan_appliance",
        "BgpConfig",
        None,
        "whole-config replace",
        "lists CIDRs announced to peers",
    ),
    (
        "testprotocols.site_to_site_vpn",
        "SiteToSiteVpn",
        "set_vpn_config",
        "replaces the previous state whole",
        "reports the hubs the device holds entries for, under any role",
    ),
    ("testprotocols.bgp", None, None, "whole-replace", "neighbor session status"),
    (
        "testprotocols.bgp",
        "Bgp",
        "set_bgp_config",
        "Replace the BGP configuration",
        "reports the neighbours and the advertised networks in no particular order",
    ),
    ("testprotocols.ospf", None, None, "whole-config replace", "OSPF dynamic-routing"),
    (
        "testprotocols.ospf",
        "Ospf",
        "set_ospf_config",
        "Replace the OSPF configuration",
        "reports areas and interfaces in no particular order",
    ),
    (
        "testprotocols.l3_firewall",
        "L3Firewall",
        "set_outbound_rules",
        "wholesale",
        "The list is the complete policy in evaluation order",
    ),
    (
        "testprotocols.l3_firewall",
        "L3Firewall",
        "set_inbound_rules",
        "wholesale",
        "Conformance note",
    ),
    (
        "testprotocols.nat_rules",
        "NatRules",
        None,
        "replaced whole",
        "and the read of the translations the device holds",
    ),
    (
        "testprotocols.syslog_config",
        "SyslogConfig",
        "set_syslog_servers",
        "and so also removes a held destination that receives no messages (the one"
        " ``get_syslog_servers`` does not report)",
        "refuses a longer list per value",
    ),
    ("testprotocols.static_routes", None, None, "testbed-managed", "per-entry CRUD"),
    (
        "testprotocols.static_routes",
        "StaticRoutes",
        None,
        "testbed-managed",
        "the static routes the device holds",
    ),
    (
        "testprotocols.models.sdwan_appliance",
        "StaticRoute",
        None,
        "A testbed-owned static route",
        "``name`` is a label, not a key",
    ),
    (
        "testprotocols.models.sdwan_appliance",
        "StaticRoute",
        None,
        "testbed-owned",
        "``name`` is a label, not a key",
    ),
    (
        "testprotocols.models.switch_routing",
        "OspfConfig",
        None,
        "Whole-config-replace",
        "refuses it per value",
    ),
    (
        "testprotocols.site_to_site_vpn",
        "SiteToSiteVpn",
        "set_vpn_config",
        "Replace the appliance's overlay participation",
        "Write the appliance's overlay participation *config*",
    ),
    ("testprotocols.l3_firewall", None, None, "read and replaced as a whole", "add/remove"),
    ("testprotocols.l7_firewall", None, None, "read and replaced as a whole", "In scope"),
    ("testprotocols.nat_rules", None, None, "read and replaced as a whole", "add/remove by"),
]


@pytest.mark.parametrize(("module", "owner", "member", "gone", "kept"), GONE)
def test_p7_the_contrary_sentences_are_gone(
    module: str, owner: str | None, member: str | None, gone: str, kept: str
) -> None:
    doc = _doc(_target(module, owner, member))
    assert kept in doc  # positive control: the same docstring, read whole
    assert gone not in doc


def test_p7_static_routes_are_the_routes_the_device_holds() -> None:
    from testprotocols import static_routes
    from testprotocols.models import StaticRoute
    from testprotocols.static_routes import StaticRoutes

    for obj in (StaticRoutes, StaticRoute, static_routes):
        doc = _doc(obj)
        assert "the static routes the device holds" in doc, obj
    for obj in (StaticRoutes, StaticRoute):
        doc = _doc(obj)
        assert (
            "every static route the record describes is listed and managed, whoever created it"
            in doc.lower()
        ), obj
        assert _REACH_POINTER in doc, obj


def test_p7_conforming_members_are_not_touched() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn
    from testprotocols.switch_qos import SwitchQos
    from testprotocols.traffic_shaping import TrafficShaping

    assert _REACH_POINTER in _doc(SiteToSiteVpn.set_vpn_config)  # positive control
    for member in (  # addendum P4 brings set_vpn_exclusions under the rule; it left this list
        SwitchQos.set_dscp_cos_map,
        TrafficShaping.set_uplink_bandwidth,
    ):
        doc = _doc(member)
        assert doc  # read whole
        assert '"Read and write reach"' not in doc, member


# The qualifiers the fix round adds: (module, owner or None, member or None, present).
QUALIFIED: list[tuple[str, str | None, str | None, str]] = [
    ("testprotocols.models.switch_routing", "OspfConfig", None, _REACH_POINTER),
    (
        "testprotocols.l3_firewall",
        None,
        None,
        "read as a whole and replaced within its read's reach",
    ),
    (
        "testprotocols.l7_firewall",
        None,
        None,
        "read as a whole list and replaced within its read's reach",
    ),
    ("testprotocols.nat_rules", None, None, "read as a whole and replaced within its read's reach"),
    (
        "testprotocols.l3_firewall",
        "L3Firewall",
        "set_outbound_rules",
        "evaluation order, as the read reports it",
    ),
    (
        "testprotocols.l3_firewall",
        "L3Firewall",
        "set_inbound_rules",
        "evaluation order, as the read reports it",
    ),
    (
        "testprotocols.l3_firewall",
        "L3Firewall",
        "set_vpn_rules",
        "in evaluation order, as the read reports it",
    ),
    (
        "testprotocols.l7_firewall",
        "L7Firewall",
        "set_rules",
        "(complete, in order, as the read reports it)",
    ),
    (
        "testprotocols.sdwan_policy_manager",
        "SdwanPolicyManager",
        "set_uplink_selection",
        "evaluation order, as the read reports it",
    ),
]


@pytest.mark.parametrize(("module", "owner", "member", "present"), QUALIFIED)
def test_p7_complete_lists_are_qualified_by_the_read(
    module: str, owner: str | None, member: str | None, present: str
) -> None:
    assert present in _doc(_target(module, owner, member))


# --- P8: the administrative stop and the cannot-tell member of released result enums ---


def test_p8_admin_stopped() -> None:
    from testprotocols.models.sdwan_appliance import BgpPeerStatus, BgpSessionState

    # addendum P13 adds admin_stopped_basis after it
    assert _fields(BgpPeerStatus)[-2] == ("admin_stopped", "bool | None", None)
    assert _fields(BgpPeerStatus)[-3][0] == "uptime_start"
    released = BgpPeerStatus("192.0.2.1", 64512, BgpSessionState.IDLE, 3)
    assert released.admin_stopped is None
    stopped = BgpPeerStatus("192.0.2.1", 64512, BgpSessionState.IDLE, admin_stopped=True)
    assert stopped.admin_stopped is True
    doc = _doc(BgpPeerStatus)
    for sentence in (
        "``admin_stopped`` is ``True`` where the family reports the session stopped by"
        " configuration (the neighbour shut down), ``False`` where it reports that it is not,"
        " and ``None`` where the family does not publish it",
        "from what the family publishes for the session (a state word, a flag, the neighbour's"
        " shutdown setting)",
        "never from the FSM state",
        "``state is IDLE`` and ``admin_stopped is True``",
    ):
        assert sentence in doc, sentence
    names = [m.name for m in BgpSessionState]
    assert names == [
        "IDLE",
        "CONNECT",
        "ACTIVE",
        "OPEN_SENT",
        "OPEN_CONFIRM",
        "ESTABLISHED",
        "UNKNOWN",
    ]
    assert "IDLE" in names and "ADMIN_DOWN" not in names


def test_p8_cannot_tell_sentences() -> None:
    from testprotocols.models.cpe_gateway import BridgeConfig
    from testprotocols.models.l2_common import StpMode
    from testprotocols.models.router import DslLineStatus
    from testprotocols.models.sdwan_appliance import BgpSessionState, VpnPeerState
    from testprotocols.models.switch_routing import RedundancyState
    from testprotocols.spanning_tree import SpanningTree

    bgp = _doc(BgpSessionState)
    for sentence in (
        "the driver cannot tell which FSM state applies",
        "an administratively stopped session is ``IDLE``",
        "a word for which the family documents no FSM state (a session being cleared or removed)",
        "The enum holds the states, not their causes",
    ):
        assert sentence in bgp, sentence
    assert "absorbs vendor representations" not in bgp
    assert "the driver cannot tell whether the peer is reachable" in _doc(VpnPeerState)
    for enum in (RedundancyState, DslLineStatus):
        assert "the driver cannot tell" in _doc(enum)
        assert '"Unrecognised word"' in _doc(enum)
    caller_error = "``StpMode.UNKNOWN`` is a caller error (``ValueError``), raised before any write"
    assert caller_error in _doc(SpanningTree.set_mode)
    bridge = _doc(BridgeConfig)
    assert caller_error in bridge
    assert "on a read it is the cannot-tell member" in bridge
    assert '``None`` keeps "not reported"' in bridge
    assert [(m.name, m.value) for m in StpMode] == [
        ("STP", "stp"),
        ("RSTP", "rstp"),
        ("MSTP", "mstp"),
        ("UNKNOWN", "unknown"),
        ("OFF", "off"),
    ]


# --- P9: a member for every printed origin ---

ROUTE_ORIGINS_ON_MAIN = [
    "unknown",
    "static",
    "connected",
    "ospf",
    "bgp",
    "local",
    "isis",
    "rip",
    "aggregate",
]
ROUTE_ORIGINS_ADDED = ["eigrp", "kernel", "subscriber", "dhcp", "ppp", "vpn", "cellular"]
ROUTE_ORIGINS_ADDENDUM = ["omp", "nhrp", "odr", "lisp"]  # addendum P9


def test_p9_route_origin() -> None:
    from testprotocols.models import RouteOrigin as exported
    from testprotocols.models.wan_edge import RouteEntry, RouteOrigin

    assert exported is RouteOrigin
    assert [m.value for m in RouteOrigin] == (
        ROUTE_ORIGINS_ON_MAIN + ROUTE_ORIGINS_ADDED + ROUTE_ORIGINS_ADDENDUM
    )
    for m in RouteOrigin:
        assert_str_value(m, m.name.lower())
    doc = _doc(RouteOrigin)
    for sentence in (
        "a member is admitted for every origin a reviewed family prints",
        "named for the protocol or the route kind, never for a vendor's word",
        "``UNKNOWN`` means the origin is not known",
        "the producer does not classify the route, or the driver does not recognise the printed"
        " word",
    ):
        assert sentence in doc, sentence
    assert "families of at least two vendors" not in doc
    assert "back-compat default" not in doc
    assert "admitted" in doc  # positive control for the negative checks
    entry = RouteEntry("198.51.100.0/24", "192.0.2.254", "ge1", 20)
    assert entry.origin is RouteOrigin.UNKNOWN
    assert _fields(RouteEntry)[4] == ("origin", "RouteOrigin", RouteOrigin.UNKNOWN)


# --- P10: UNKNOWN on the result-only enums new in this release ---


def _result_only_enums() -> list[tuple[type[StrEnum], list[tuple[str, str]]]]:
    from testprotocols.models.cpe_gateway import HostAttachment
    from testprotocols.models.router import CellularTechnology, ProbeVerdict
    from testprotocols.models.wifi import WpsSessionState

    return [
        (
            ProbeVerdict,
            [
                ("REACHABLE", "reachable"),
                ("UNREACHABLE", "unreachable"),
                ("NOT_REACHED", "not_reached"),
                ("PENDING", "pending"),
            ],
        ),
        (
            WpsSessionState,
            [
                ("IDLE", "idle"),
                ("ACTIVE", "active"),
                ("SUCCESS", "success"),
                ("FAILED", "failed"),
                ("TIMEOUT", "timeout"),
            ],
        ),
        (CellularTechnology, [("GSM", "gsm"), ("UMTS", "umts"), ("LTE", "lte"), ("NR", "nr")]),
        (
            HostAttachment,
            [
                ("ETHERNET", "ethernet"),
                ("WIFI", "wifi"),
                # addendum P9
                ("POWERLINE", "powerline"),
                ("MOCA", "moca"),
                ("HPNA", "hpna"),
                ("G_HN", "g_hn"),
                ("USB", "usb"),
                ("XPON", "xpon"),
                ("THREAD", "thread"),
                ("OTHER", "other"),
            ],
        ),
    ]


def _protocol_parameter_annotations() -> list[str]:
    import importlib
    import pkgutil

    import testprotocols

    annotations: list[str] = []
    for info in pkgutil.walk_packages(testprotocols.__path__, "testprotocols."):
        module = importlib.import_module(info.name)
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ != module.__name__ or not getattr(cls, "_is_protocol", False):
                continue
            for _, member in inspect.getmembers(cls, inspect.isfunction):
                for parameter in inspect.signature(member).parameters.values():
                    annotations.append(str(parameter.annotation))
    return annotations


def test_p10_unknown_on_the_four_result_enums() -> None:
    import re

    from testprotocols.models.cpe_gateway import LanHost
    from testprotocols.models.router import CellularState
    from testprotocols.models.sdwan_appliance import StaticRoute

    annotations = _protocol_parameter_annotations()
    # positive control: the walk sees protocol parameters typed by a model enum
    assert any(re.search(r"\bStpMode\b", a) for a in annotations)
    for enum, earlier in _result_only_enums():
        members = [(m.name, m.value) for m in enum]
        assert members == [*earlier, ("UNKNOWN", "unknown")], enum.__name__
        assert "``UNKNOWN``: a word the driver does not recognise, and nothing else" in _doc(enum)
        pattern = re.compile(rf"\b{enum.__name__}\b")
        assert not [a for a in annotations if pattern.search(a)], enum.__name__
    from testprotocols.host_table import HostTable
    from testprotocols.models.cpe_gateway import HostAttachment
    from testprotocols.models.router import ProbeVerdict

    for doc in (_doc(HostAttachment), _doc(LanHost), _doc(HostTable.list_hosts)):
        # addendum P9: None per host
        assert "the gateway does not state how this host attaches" in doc  # positive control
        assert "the family does not publish how the host attaches" not in doc
        assert "the medium is outside the set" not in doc
        assert "medium is outside" not in doc
        assert "a host on a medium the set lacks reads ``None``" not in doc
    for doc in (_doc(LanHost), _doc(HostTable.list_hosts)):
        assert "``HostAttachment.UNKNOWN`` for a medium word the driver does not recognise" in doc
    assert "a word the driver does not recognise" in _doc(HostAttachment)  # positive control
    assert "an unrecognised technology word reads ``UNKNOWN``" in _doc(CellularState)
    verdict = _doc(ProbeVerdict)
    assert "``PENDING``: the probe is held and has produced no result yet" in verdict
    assert '"the probe has produced no result yet"; the driver cannot tell which' in verdict
    assert (
        "``ProbeVerdict.PENDING`` or ``ProbeVerdict.UNKNOWN``, or where the family publishes no"
        " verdict (``None``)"
    ) in _doc(StaticRoute)


def test_device_health_white_box_host_sentence() -> None:
    from testprotocols.device_health import DeviceHealthWhiteBox

    doc = _doc(DeviceHealthWhiteBox)
    assert "a host that hides the load-average figure refuses ``read_load_average``" in doc
    assert "through ``DeviceManagement``" in doc
    assert "a host always has the figure" not in doc
    assert "the host protocol ``DeviceManagement`` extends it" in doc  # positive control
    # One statement across the class and the member: who carries the extension, and what a
    # host driver does when the host hides the figure.
    assert "Every host driver carries it" in doc
    assert (
        "A router or gateway driver whose family publishes none satisfies the base"
        " ``DeviceHealth`` alone" in doc
    )
    assert "Drivers whose family publishes a kernel load average satisfy it; a driver" not in doc
    member = _doc(DeviceHealthWhiteBox.read_load_average)
    assert (
        "A router or gateway driver whose family publishes no load average does not carry the"
        " extension; a host driver carries it through ``DeviceManagement`` and refuses the read"
        " (``NotSupportedError``) where the host hides the figure" in member
    )
    assert "A driver whose family publishes no load average does not carry" not in member
    assert "load average" in member  # positive control


# --- addendum P1: the peer kind (docs/proposals/2026-12-07-unambiguous-members-addendum.md) ---


def test_addendum_p1_peer_kind_enum_and_field() -> None:
    from testprotocols.models import VpnPeerKind
    from testprotocols.models.sdwan_appliance import VpnPeerKind as home
    from testprotocols.models.sdwan_appliance import VpnPeerState, VpnPeerStatus

    assert VpnPeerKind is home
    assert [(m.name, m.value) for m in home] == [
        ("SITE", "site"),
        ("GATEWAY", "gateway"),
        ("UNKNOWN", "unknown"),
    ]
    for member in home:
        assert_str_value(member, member.value)
    assert _fields(VpnPeerStatus)[-1] == ("kind", "VpnPeerKind", home.SITE)
    assert len(_fields(VpnPeerStatus)) == 8
    peer = VpnPeerStatus("hub-a", VpnPeerState.REACHABLE, "wan1")
    assert peer.kind is home.SITE  # released positional construction keeps working
    gateway = VpnPeerStatus("gw-1", VpnPeerState.UNREACHABLE, kind=home.GATEWAY)
    assert gateway.kind is home.GATEWAY
    kind_doc = _doc(home)
    for fragment in (
        "A result enum only",
        "``SITE``: a site of the overlay; ``name`` is the name ``VpnHub.name`` takes for it",
        "``GATEWAY``: an endpoint that is not a site of the overlay, as the family documents it"
        " (a gateway the overlay provides, a VPN endpoint configured on the device outside the"
        " overlay); ``name`` is the device's own name for it; no hub write takes it",
        "``UNKNOWN``: the driver cannot tell whether the far end is a site: the device prints an"
        " identifier the driver cannot place, or a kind word the driver does not recognise",
        '"Unrecognised word"',
        "``name`` is the device's own identifier",
    ):
        assert fragment in kind_doc, fragment


def test_addendum_p1_peer_record_sentences() -> None:
    from testprotocols.models.sdwan_appliance import VpnPeerStatus

    doc = _doc(VpnPeerStatus)
    for fragment in (
        "``get_vpn_peers`` reports every tunnel the device holds, one record per session,"
        " whatever the far end is",
        "``kind`` says what the far end is, and which namespace ``name`` is in",
        "on a ``VpnPeerKind.SITE`` record ``name`` is the name ``VpnHub.name`` takes for the"
        " same site, one namespace per family",
        "The record's key is the device's own key for the session, complete:"
        " ``(kind, name, uplink, remote_device, remote_transport)`` is unique",
        "a gateway and a site may carry the same name on a family",
        "A driver refuses ``get_vpn_peers`` (``NotSupportedError``) where it cannot name a"
        " peer at all (the device prints no identifier for it). Where it cannot state the key"
        " (below), the read fails with the no-acknowledgement error, naming the peer",
        "A tunnel whose far end the driver cannot place is reported with ``VpnPeerKind.UNKNOWN``,"
        " not left out",
        '"Ambiguous object"',
        "Two sessions with one peer over one uplink that differ only in address family are two"
        " records only where the device's own identifier of the tunnel includes the address"
        " family",
        "``remote_transport`` carries the device's word as printed",
        "the key cannot be stated, and ``get_vpn_peers`` fails with the no-acknowledgement"
        " error, naming the peer, on a unit that holds both sessions",
        "A family that prints the address family in a field of its own beside the tunnel (a path"
        " type), not in the remote transport's word, fails the same way on such a dual-stack"
        " unit: the record has no field for it",
        "*kind* defaults to ``VpnPeerKind.SITE``",
    ):
        assert fragment in doc, fragment
    for gone in (
        "``(name, uplink, remote_device, remote_transport)`` is unique",
        "rather than report a name no hub write can take",
    ):
        assert gone not in doc, gone


def test_addendum_p1_members_and_module() -> None:
    from testprotocols import site_to_site_vpn
    from testprotocols.site_to_site_vpn import SiteToSiteVpn, SiteToSiteVpnWhiteBox

    peers = _doc(SiteToSiteVpn.get_vpn_peers)
    for fragment in (
        "Return the observed status of every tunnel the device holds, one record per session,"
        " whatever the far end is",
        "``VpnPeerStatus.kind`` says what the far end is",
        "``(kind, name, uplink, remote_device, remote_transport)``",
        "refuses ``get_vpn_peers`` (``NotSupportedError``) where it cannot name a peer at all",
        "on a unit that holds an IPv4 and an IPv6 session to one peer over one uplink",
    ):
        assert fragment in peers, fragment
    assert "A driver that cannot map the peer's identifier to that name refuses" not in peers
    reset = _doc(SiteToSiteVpnWhiteBox.reset_tunnel)
    assert (
        "*peer* is the name of a ``VpnPeerKind.SITE`` record; a name that only"
        " ``VpnPeerKind.GATEWAY`` or ``VpnPeerKind.UNKNOWN`` records carry is refused"
        " (``NotSupportedError``, naming the peer), nothing sent" in reset
    )
    module = _doc(site_to_site_vpn)
    assert "third-party / non-overlay tunnels" not in module
    assert "VPN-scoped firewall rules" in module  # positive control: the out-of-scope list
    assert "reported by ``get_vpn_peers`` with ``VpnPeerKind.GATEWAY``" in module


# --- addendum P2: VpnSessionMetrics, one stated key, the join and the admission rule ---


def test_addendum_p2_record_key_and_admission() -> None:
    from testprotocols.models.sdwan_appliance import (
        VpnMetricsSpan,
        VpnPeerKind,
        VpnSessionMetrics,
    )

    per_uplink = VpnSessionMetrics(
        None, None, "wan1", None, None, 20.0, None, None, None, VpnMetricsSpan.CURRENT
    )
    assert (per_uplink.kind, per_uplink.name) == (None, None)
    per_tunnel = VpnSessionMetrics(
        VpnPeerKind.SITE, "hub-a", None, "192.0.2.1", "wan1", None, None, None, None,
        VpnMetricsSpan.DEVICE_WINDOW,
    )  # fmt: skip
    assert per_tunnel.uplink is None
    doc = _doc(VpnSessionMetrics)
    for fragment in (
        "Every record has the identifying parts of the peer record (``VpnPeerStatus``)",
        "each part the figures are not attributed to is ``None`` with one meaning, **not"
        " resolved**: the device does not attribute the figures to one value of that part",
        "A figure per local uplink has ``kind`` and ``name`` ``None`` (it covers every peer the"
        " uplink carries)",
        "a figure per tunnel on a family whose metrics name no local uplink has ``uplink``"
        " ``None``",
        "``kind`` is ``None`` exactly when ``name`` is",
        "All records of one read resolve the same parts (one grain per family), and the key is"
        " unique in the list",
        "the grain whose resolved parts include the resolved parts of every other grain the"
        " family publishes",
        "the family refuses the member (``NotSupportedError``, naming the grains)",
        "a driver never picks between grains",
        '"Nothing picked"',
        '"Named statistic"',
        "the source also names the side that measures it (which end, over which tunnel or uplink)",
        "A figure that fails either is ``None``",
        "``DEVICE_WINDOW`` where it names a window the device fixes, ``UNSTATED`` where it names"
        " none",
        "where the documentation states a window for some of the record's figures and not for"
        " others, the record reads ``UNSTATED``",
        "of different lengths per figure, the record reads ``DEVICE_WINDOW``, and the driver's"
        " docstring states each figure's window",
        "A window the documentation states for something else (a threshold check evaluated over"
        " the last probes) is not a window of the published figure",
    ):
        assert fragment in doc, fragment
    for gone in ("``None`` where the family does not report it", "of one session, as"):
        assert gone not in doc, gone


def test_addendum_p2_session_read_and_join() -> None:
    from testprotocols import site_to_site_vpn
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    read = _doc(SiteToSiteVpn.get_vpn_session_metrics)
    for fragment in (
        "An optional member",
        "a family without a figure the rules below admit refuses it (``NotSupportedError``,"
        " citing the source of the absence)",
        "a family that publishes an overlay figure at any of the grains ``VpnSessionMetrics``"
        " states implements the member; one that publishes none refuses it",
        "The two reads join as the module docstring states (*The join*)",
        "A family whose documentation names no statistic or no measuring side for any figure"
        " refuses the member",
    ):
        assert fragment in read, fragment
    for gone in (
        "A family that publishes no per-session figure refuses the member",
        "a test that joins the two treats them alike",
    ):
        assert gone not in read, gone
    assert "The two reads join as the module docstring states (*The join*)" in _doc(
        SiteToSiteVpn.get_vpn_peers
    )
    module = _doc(site_to_site_vpn)
    for fragment in (
        "*The join.* A ``VpnSessionMetrics`` record and a ``VpnPeerStatus`` record join where"
        " every part the metrics record resolves equals the peer record's part",
        "A part the metrics record does not resolve matches any value; a part the peer record"
        ' does not report (``uplink`` ``""`` during the period, ``None`` after it) joins only a'
        " metrics record that does not resolve it",
        "Since one read has one grain, a peer record joins at most one metrics record; a metrics"
        " record that resolves fewer parts joins every peer record its parts match",
        "*One grain per family.*",
    ):
        assert fragment in module, fragment


# --- addendum P3: the subnet list states the advertisement of local subnets ---


def test_addendum_p3_set_vpn_config_subnet_sentences() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    doc = _doc(SiteToSiteVpn.set_vpn_config)
    for fragment in (
        "``subnets`` lists the local subnets the family can advertise into the overlay, each"
        " with whether it is advertised. The read reports every such subnet, advertised or not."
        " The write sets the flag of each; it neither creates nor removes a subnet: a subnet is"
        " local through the member that owns the local network (``ApplianceVlans``,"
        " ``RoutedInterfaces``, ``StaticRoutes``).",
        "on a router that is every such prefix ``RoutedInterfaces`` and ``StaticRoutes`` report,"
        " never a subset the driver picks, so the set is the same on every driver of the family",
        "A source's own state plays no part: a static route or an interface switched off is a"
        " source like any other.",  # own state per object, P4: the unreleased sentence is replaced
        'An omitted subnet is refused per value (proposal question 12, "Omission"), and so is'
        " a requested subnet the read does not report (``NotSupportedError``, naming the"
        " subnet), before any write. To stop advertising a subnet, list it with"
        " ``advertise=False``.",
        "a subnet's flag is that list's evaluation of the subnet's exact prefix: ``True`` where"
        " the list admits it, ``False`` otherwise",
        "it removes, moves or rewrites no other entry",
        "On a list evaluated in order, the admitting entry is added after every held entry (the"
        " next position the family numbers), and a family with no free position there refuses"
        " per value",
        "An entry for a prefix that is not a local subnet (an aggregate, a prefix no local"
        " network holds) is not reported and is left alone.",
        "``set_bgp_config`` owns that object, since its record states the whole list:"
        " ``set_vpn_config`` refuses per value a flag change that would change what"
        " ``get_bgp_config`` reports (``NotSupportedError``, naming the object and"
        " ``Bgp.set_bgp_config``), and its read still reports the flags.",
        "A requested subnet the read does not report is a per-value refusal and not a ``KeyError``",
        "its ``set_vpn_config`` refuses per value every flag change on a family that advertises"
        " from a prefix list and composes ``Bgp``",
        "The sentence that removes an absent reported object holds for ``hubs``",
    ):
        assert fragment in doc, fragment


def test_addendum_p3_config_and_subnet_records() -> None:
    from testprotocols.models.sdwan_appliance import SiteToSiteVpnConfig, VpnSubnet

    config = _doc(SiteToSiteVpnConfig)
    for fragment in (
        "``subnets`` lists the local subnets the family can advertise into the overlay, each"
        " with whether it is advertised",
        "The read reports every such subnet, advertised or not",
        "``SiteToSiteVpn.set_vpn_config``",
    ):
        assert fragment in config, fragment
    assert _fields(VpnSubnet) == [("subnet", "str", M), ("advertise", "bool", True)]
    subnet = _doc(VpnSubnet)
    assert (
        "Deprecated: the default ``True`` of *advertise*; pass ``advertise`` explicitly. At"
        " removal the field is required. Removal not before the first release 6 months after"
        " the release that deprecates it." in subnet
    )
    assert "``advertise=False`` is the only withdrawal" in subnet


# --- addendum P4: VpnExclusion, an exclusion with its exit; the exclusion pair retyped ---


def test_addendum_p4_records_and_enum() -> None:
    from enum import Enum

    from testprotocols.models import ExclusionExit, UplinkClass, VpnExclusion
    from testprotocols.models.sdwan_appliance import ExclusionExit as exit_home
    from testprotocols.models.sdwan_appliance import FlowMatch
    from testprotocols.models.sdwan_appliance import UplinkClass as class_home
    from testprotocols.models.sdwan_appliance import VpnExclusion as exclusion_home

    assert (ExclusionExit, UplinkClass, VpnExclusion) == (exit_home, class_home, exclusion_home)
    # a plain Enum, so the exit union stays distinct from str
    assert issubclass(exit_home, Enum) and not issubclass(exit_home, str)
    assert [(m.name, m.value) for m in exit_home] == [("DEVICE_CHOICE", "device_choice")]
    member: object = exit_home.DEVICE_CHOICE
    assert member != "device_choice"  # never equal to an uplink name

    assert _frozen(class_home)
    assert _fields(class_home) == [("transports", "frozenset[str]", M)]
    one, same = (
        class_home(frozenset({"label-a", "label-b"})),
        class_home(frozenset({"label-b", "label-a"})),
    )
    assert one == same and hash(one) == hash(same)
    assert class_home(frozenset({"label-a"})) != one

    assert _frozen(exclusion_home)
    assert _fields(exclusion_home) == [
        ("match", "FlowMatch", M),
        ("exit", "str | UplinkClass | ExclusionExit", M),
    ]
    no_defaults: Any = exclusion_home
    with pytest.raises(TypeError):
        no_defaults(FlowMatch())
    a = exclusion_home(FlowMatch(dst_cidr="198.51.100.0/24"), "wan1")
    assert a == exclusion_home(FlowMatch(dst_cidr="198.51.100.0/24"), "wan1")  # by field
    assert a != exclusion_home(FlowMatch(dst_cidr="198.51.100.0/24"), exit_home.DEVICE_CHOICE)
    with pytest.raises(TypeError):
        hash(a)  # compares by field, does not hash: FlowMatch does not hash

    exit_doc = _doc(exit_home)
    for fragment in (
        "breakout by the device's own selection among the uplinks the family breaks out to the"
        " internet by",
        "a set the family fixes; the driver states it",
        "the caller's explicit choice, never a default",
        "no cannot-tell member",
    ):
        assert fragment in exit_doc, fragment
    class_doc = _doc(class_home)
    for fragment in (
        "The uplinks whose ``UplinkStatus.transport`` reads one of *transports*, the device"
        " choosing among them",
        "non-empty",
        "the labels are the device's own keys of the exit, not a list of uplinks",
        "never resolves them to uplink names",
        "A caller that needs the uplinks reads ``get_uplinks()`` and selects by ``transport``",
        "A wildcard is never a label of an ``UplinkClass``",
    ):
        assert fragment in class_doc, fragment
    exclusion_doc = _doc(exclusion_home)
    for fragment in (
        "``match`` is the key; ``exit`` is required",
        "an uplink name (``testprotocols.wan_uplinks``)",
        "``ExclusionExit.DEVICE_CHOICE``",
        "compares by field and does not hash",
    ):
        assert fragment in exclusion_doc, fragment


def test_addendum_p4_exclusion_pair_signatures() -> None:
    import typing

    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    write = inspect.signature(SiteToSiteVpn.set_vpn_exclusions)
    assert list(write.parameters) == ["self", "rules"]
    assert write.parameters["rules"].annotation == "Sequence[FlowMatch | VpnExclusion]"
    read = inspect.signature(SiteToSiteVpn.get_vpn_exclusions)
    assert list(read.parameters) == ["self", "form"]
    assert read.parameters["form"].default == "legacy"
    assert read.parameters["form"].annotation == "Literal['legacy', 'current']"
    legacy, current = typing.get_overloads(SiteToSiteVpn.get_vpn_exclusions)
    legacy_sig, current_sig = inspect.signature(legacy), inspect.signature(current)
    assert legacy_sig.parameters["form"].annotation == "Literal['legacy']"
    assert legacy_sig.parameters["form"].default == "legacy"
    assert legacy_sig.return_annotation == "list[FlowMatch]"
    assert current_sig.parameters["form"].annotation == "Literal['current']"
    assert current_sig.parameters["form"].default is inspect.Parameter.empty
    assert current_sig.return_annotation == "list[VpnExclusion]"


def test_addendum_p4_legacy_overload_is_marked_for_type_checkers_only() -> None:
    import ast
    from pathlib import Path

    import testprotocols.site_to_site_vpn as module

    tree = ast.parse(Path(module.__file__).read_text("utf-8"))
    (cls,) = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "SiteToSiteVpn"]
    defs = [
        n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "get_vpn_exclusions"
    ]
    assert len(defs) == 3  # two overloads and the declaration that carries the docstring
    legacy, current, declared = defs
    assert [ast.unparse(d) for d in legacy.decorator_list] == [
        "overload",
        "deprecated(\"pass form='current': the default becomes 'current' at the end of the"
        ' period", category=None)',
    ]
    assert [ast.unparse(d) for d in current.decorator_list] == ["overload"]
    assert declared.decorator_list == []


def test_addendum_p4_exclusion_pair_docstrings() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    write = _doc(SiteToSiteVpn.set_vpn_exclusions)
    for fragment in (
        "an uplink name (``testprotocols.wan_uplinks``), the uplink the excluded traffic leaves"
        " by; an ``UplinkClass``, the class of uplinks it leaves by; or"
        " ``ExclusionExit.DEVICE_CHOICE``",
        "never a default",
        "A family refuses per value each form it does not hold",
        '"Reads back"',
        '"Shared-object scope"',
        "An exclusion is identified by its match, and its exit is not part of the key",
        "``testoperations.pairs.flow_match_src_ports`` and ``flow_match_dst_ports``",
        "``set(get())`` included",
        "a request holding two entries of one match is refused per value"
        " (``NotSupportedError``, naming the match), whatever their exits",
        "an entry whose match the device already holds keeps that exclusion's exit, so"
        " ``set_vpn_exclusions(get_vpn_exclusions())`` sends no write on every family",
        "asking for a ``VpnExclusion``",
        "a released call that adds an exclusion fails",
        '"Matched by key"',
        '"Read and write reach"',
        "a rule without the mark is a steering rule, which this member neither reports nor writes",
        "Where the family's rules cannot carry the mark, the member refuses"
        " (``NotSupportedError``, naming the rule)",
        "a label no uplink of the unit carries is accepted where the family's label form admits it",
        "Deprecated: ``FlowMatch`` entries in *rules*; pass ``VpnExclusion`` entries. At"
        " removal *rules* narrows to ``Sequence[VpnExclusion]``. Removal not before the first"
        " release 6 months after the release that deprecates it.",
    ):
        assert fragment in write, fragment
    read = _doc(SiteToSiteVpn.get_vpn_exclusions)
    for fragment in (
        '``form="current"`` returns one ``VpnExclusion`` per held exclusion',
        '``form="legacy"`` returns each exclusion\'s ``FlowMatch``, its exit not stated',
        '"Ambiguous object"',
        "never resolved to uplink names",
        "Each implementer adds the *form* parameter and declares both overloads",
        "its legacy overload marked with the same ``deprecated(..., category=None)``",
        "a single legacy signature does not satisfy the protocol",
        'A driver not yet updated returns the legacy form and refuses ``"current"`` per value'
        " (``NotSupportedError``, naming the migration: implement the current form)",
        'Deprecated: ``form="legacy"`` as the default; pass ``form="current"``.',
    ):
        assert fragment in read, fragment


def test_addendum_p4_steering_members_leave_the_marked_exclusions_out() -> None:
    from testprotocols.sdwan_policy_manager import SdwanPolicyManager

    read = _doc(SdwanPolicyManager.get_uplink_selection)
    write = _doc(SdwanPolicyManager.set_uplink_selection)
    for doc in (read, write):
        assert "a rule carrying the exclusion members' mark" in doc
        assert "Where the family's rules cannot carry the mark" in doc
    assert "is neither reported nor written" in write
    assert (
        "a request whose steering rules' position relative to a held marked exclusion is not"
        " determined by the request is refused per value, naming the rule" in write
    )
    assert "is not reported" in read


# --- addendum P5: the uplink reads; UplinkState.UNKNOWN; the undesignated default ---

_P5_DESIGNATION = (
    "A designation is a setting the family documents as the default or primary uplink; a cost,"
    ' priority, weight or position is not one ("Nothing picked"). A family that holds no such'
    ' setting reads ``""`` (``None`` after the period) on every unit, accepts'
    " ``set_default_uplink(None)`` as a write that changes nothing, and refuses a named uplink"
    " (``NotSupportedError``, nothing sent)."
)


def test_addendum_p5_unknown_third_reason() -> None:
    from testprotocols.models.sdwan_appliance import UplinkState

    assert [m.name for m in UplinkState][-1] == "UNKNOWN"  # no new member (Mechanism)
    doc = _doc(UplinkState)
    for fragment in (
        "because the product says it cannot determine it, because it printed a word the driver"
        " does not map, or because the product's own indicators for this uplink disagree (two"
        " health checks that measure it report different states)",
        'A driver never picks one indicator ("Nothing picked")',
        "the record's ``state_basis`` names the basis the indicators share",
        "``UNKNOWN`` keeps one meaning: the driver cannot say",
    ):
        assert fragment in doc, fragment
    # the released two-reason sentence is replaced; the replacement above is its control
    assert "or because the product printed a word the driver does not map;" not in doc


def test_addendum_p5_uplink_reads_under_ambiguous_object() -> None:
    from testprotocols.models.sdwan_appliance import UplinkStatus
    from testprotocols.wan_uplinks import WanUplinks

    record = _doc(UplinkStatus)
    read = _doc(WanUplinks.get_uplinks)
    for doc in (record, read):
        assert '"Ambiguous object"' in doc
        assert (
            "an uplink whose state is ambiguous is reported with *state* ``UNKNOWN``, and"
            " *carrying_traffic* as the family publishes it" in doc
        ), doc
        assert (
            "where the ambiguous part is *transport*, an address field or the uplink's name,"
            " the read fails with the no-acknowledgement error, naming the uplink by the device's"
            " own identifier" in doc
        ), doc
        assert "an ambiguous uplink is reported or named in a raise, never left out" in doc
    assert (
        "a family that publishes a role reports the role it publishes beside an ``UNKNOWN``"
        " state" in record
    )
    assert '"Ambiguous object"' in _doc(WanUplinks.get_uplink)


def test_addendum_p5_the_undesignated_default() -> None:
    from testprotocols.models.sdwan_appliance import UplinkSelectionSettings
    from testprotocols.sdwan_policy_manager import SdwanPolicyManager

    for obj in (
        SdwanPolicyManager.get_default_uplink,
        SdwanPolicyManager.set_default_uplink,
        UplinkSelectionSettings,
    ):
        assert _P5_DESIGNATION in _doc(obj), obj
    # the released "removes the primary" sentence stays, for a family that holds a designation
    assert "``set_default_uplink(None)`` removes the primary" in _doc(
        SdwanPolicyManager.set_default_uplink
    )


# --- addendum P6: Router.get_active_wan_interface deprecated ---


def _decorators(module: object, owner: str, member: str) -> list[list[str]]:
    import ast
    from pathlib import Path

    tree = ast.parse(Path(module.__file__).read_text("utf-8"))  # type: ignore[attr-defined]  # a module object
    (cls,) = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner]
    return [
        [ast.unparse(d) for d in n.decorator_list]
        for n in cls.body
        if isinstance(n, ast.FunctionDef) and n.name == member
    ]


def test_addendum_p6_active_wan_interface_period_and_marker() -> None:
    import testprotocols.router as module
    from testprotocols.router import Router

    sig = inspect.signature(Router.get_active_wan_interface)  # type: ignore[deprecated]  # the deprecated member under test
    assert list(sig.parameters) == ["self", "flow_dst"]
    assert sig.parameters["flow_dst"].default is None
    assert sig.return_annotation == "str | None"
    ((marker,),) = _decorators(module, "Router", "get_active_wan_interface")
    assert marker.startswith("deprecated(") and marker.endswith("category=None)")
    doc = _doc(Router.get_active_wan_interface)  # type: ignore[deprecated]  # the deprecated member under test
    for fragment in (
        "one uplink carrying traffic, its name; none, ``None``; several, ``NotSupportedError``"
        ' naming them; never a pick by position or table order ("Nothing picked")',
        '"Carrying traffic" is the role the family reports (``UplinkStatus.carrying_traffic``),'
        " never inferred from an operational or health state; a family that publishes no role"
        " refuses the member",
        "*flow_dst* is answered only where the device itself reports the path for a"
        " destination, and refused per value otherwise",
        "applies the period behaviour from the role its own source reports, which the driver"
        " states, and refuses where it has none",
        "Deprecated: use ``WanUplinks.get_uplinks`` and ``UplinkStatus.carrying_traffic``, read"
        " through ``testoperations.sdwan.carrying_uplinks``",
    ):
        assert fragment in doc, fragment
    assert "Return the name of the active WAN interface" not in doc


# --- addendum P8: SdwanPolicyManager.remove_policy deprecated; WanLinkAdmin takes the uplink ---


def test_addendum_p8_remove_policy_period_and_marker() -> None:
    import testprotocols.sdwan_policy_manager as module
    from testprotocols.sdwan_policy_manager import SdwanPolicyManager

    sig = inspect.signature(SdwanPolicyManager.remove_policy)  # type: ignore[deprecated]  # the deprecated member under test
    assert [(p.name, p.annotation) for p in sig.parameters.values()] == [
        ("self", inspect.Parameter.empty),
        ("name", "str"),
    ]
    ((marker,),) = _decorators(module, "SdwanPolicyManager", "remove_policy")
    assert marker.startswith("deprecated(") and marker.endswith("category=None)")
    doc = _doc(SdwanPolicyManager.remove_policy)  # type: ignore[deprecated]  # the deprecated member under test
    for fragment in (
        "During the period this member removes the SD-WAN policy object of the kind"
        " ``apply_policy`` writes (the driver's docstring names the kind per family, with its"
        " source) whose name is *name*, where exactly one is held, and refuses per value"
        " (``NotSupportedError``, naming *name*), nothing sent, where none of that kind or"
        " several answer. Who created the object plays no part. On a family whose policy object"
        " is a kind another member of this capability writes (an uplink-selection rule, which"
        " ``set_uplink_selection`` owns; an SLA policy, which ``configure_sla_policy`` and"
        " ``remove_sla_policy`` own), the member is refused whole (``NotSupportedError``).",
        "The member selects nothing by a label",
        "Deprecated, with no successor, as for ``apply_policy``: a rule is removed by writing"
        " ``set_uplink_selection`` without it, an SLA policy by ``remove_sla_policy``.",
    ):
        assert fragment in doc, fragment
    assert "Remove the SD-WAN policy with the given name." not in doc


def test_addendum_p8_wan_link_admin_takes_the_uplink() -> None:
    from testprotocols import wan_link_admin
    from testprotocols.wan_link_admin import WanLinkAdmin

    for member in (WanLinkAdmin.bring_wan_down, WanLinkAdmin.bring_wan_up):
        sig = inspect.signature(member)
        assert [(p.name, p.kind.name, p.default, p.annotation) for p in sig.parameters.values()][
            1:
        ] == [
            ("uplink", "POSITIONAL_OR_KEYWORD", None, "str | None"),
            ("label", "KEYWORD_ONLY", None, "str | None"),
        ]
        assert sig.return_annotation == "None"
        doc = _doc(member)
        for fragment in (
            "*uplink* is the uplink name: on a WAN edge that composes ``WanUplinks``, the name"
            " ``get_uplinks()`` reports (``testprotocols.wan_uplinks``); on the Linux twin, which"
            " composes no ``WanUplinks``, a key of ``Router.get_wan_interface_status()``, the"
            " twin's read of its WAN interfaces; on a gateway, the connection's name"
            " (``WanConnectionConfig.name``)",
            "a driver reads whichever of *uplink* and *label* is given, raises ``ValueError`` when"
            " both or neither is given, and warns (``DeprecationWarning``, attributed to the"
            " caller's line) when *label* is used; a positional caller is unaffected; nothing in"
            " ``testprotocols`` warns",
            "Deprecated: *label*; use *uplink*, which takes the uplink name. At removal *uplink*"
            " becomes required and *label* goes.",
        ):
            assert fragment in doc, fragment
    module = _doc(wan_link_admin)
    assert "identified by its uplink name" in module
    assert "by label" not in module


# --- addendum P12: the declared capacity's enforcement tag ---


def test_addendum_p12_enforcement_tag_and_record() -> None:
    from testprotocols.models import CapacityEnforcement, DeclaredCapacity, UplinkCapacity
    from testprotocols.models.sdwan_appliance import CapacityEnforcement as enum_home
    from testprotocols.models.sdwan_appliance import DeclaredCapacity as home

    assert CapacityEnforcement is enum_home and DeclaredCapacity is home
    assert issubclass(enum_home, StrEnum)
    assert [(m.name, m.value) for m in enum_home] == [
        ("INFORMATIONAL", "informational"),
        ("ENFORCED", "enforced"),
        ("UNSTATED", "unstated"),
    ]
    for member in enum_home:
        assert_str_value(member, member.value)
    assert _frozen(home)
    assert _fields(home) == [
        ("capacity", "UplinkCapacity", M),
        ("enforcement", "CapacityEnforcement", M),
    ]
    record = home(UplinkCapacity(100_000, 20_000), enum_home.ENFORCED)
    assert record.capacity.down_kbps == 100_000 and record.enforcement is enum_home.ENFORCED
    doc = _doc(enum_home)
    for fragment in (
        "``INFORMATIONAL`` needs a source that states the figure caps nothing",
        "``ENFORCED`` one that states the device shapes to it",
        "anything less reads ``UNSTATED``",
        "never a guess at ``INFORMATIONAL``",
        "per uplink where the family sets it per uplink",
    ):
        assert fragment in doc, fragment


def test_addendum_p12_declared_pair_texts() -> None:
    from testprotocols.traffic_shaping import TrafficShaping

    limit = _doc(TrafficShaping.set_uplink_bandwidth)
    declare = _doc(TrafficShaping.set_uplink_declared_capacity)
    declared = _doc(TrafficShaping.get_uplink_declared_capacities)
    assert (
        "a capacity the operator declares is ``set_uplink_declared_capacity``'s, whether or not"
        " the device also shapes to it; ``get_uplink_limits`` does not report a declaration the"
        " declared read tags ``ENFORCED``" in limit
    )
    assert (
        "the figure the operator entered, which the device schedules or steers against; whether"
        " it also caps traffic is the declared read's tag" in declare
    )
    assert "A write to an uplink the read tags ``ENFORCED`` also caps its traffic" in declare
    assert (
        "the capacity the operator declared for each uplink, with whether the device also caps"
        " traffic to it (``DeclaredCapacity.enforcement``)" in declared
    )
    assert "``set(get())`` writes ``capacity``" in declared
    for doc in (limit, declare, declared):
        assert "limits no traffic" not in doc
        assert "shown to cap traffic" not in doc
    for doc in (limit, declare):
        assert (
            "A setting that is a declaration stays on the declared pair whether or not the device"
            " also enforces it; the limit pair keeps the settings that are only limits; one device"
            " setting has one writer" in doc
        )


# --- addendum P7: the key of every name-selected member and name-carrying list record ---


def test_addendum_p7_redundancy_group_rekeyed_by_interface() -> None:
    from testprotocols.gateway_redundancy import GatewayRedundancy

    sig = inspect.signature(GatewayRedundancy.get_group)
    assert [(p.name, p.kind.name, p.default, p.annotation) for p in sig.parameters.values()][
        1:
    ] == [
        ("group_id", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty, "int"),
        ("interface", "POSITIONAL_OR_KEYWORD", ..., "str | None"),
    ]
    assert sig.return_annotation == "RedundancyGroup"
    status = inspect.signature(GatewayRedundancy.get_group_status)
    assert [(p.name, p.default, p.annotation) for p in status.parameters.values()][1:] == [
        ("group_id", inspect.Parameter.empty, "int"),
        ("interface", inspect.Parameter.empty, "str | None"),
    ]
    assert status.return_annotation == "RedundancyGroupStatus"
    doc = _doc(GatewayRedundancy.get_group)
    for fragment in (
        "A group is identified by ``(interface, group_id)``, the parts ``RedundancyGroup``"
        " already carries; the same id on another interface is another group.",
        '*interface* ``None`` states "the group holds no interface" (a pair of appliances),'
        " the meaning ``RedundancyGroup.interface`` ``None`` takes at the end of that field's"
        ' announced narrowing (``""`` until then, which a driver reads alike); it never means'
        ' "omitted".',
        "During the period *interface* may be omitted: the protocol declares a default"
        " (``...``) and holds no sentinel object",
        "each implementer detects the omission with a private sentinel default of its own",
        "Omitted, ``get_group`` is the released form, selecting by id alone: it returns the group"
        " *group_id* where one group holds that id, raises ``KeyError`` where none does, and"
        " refuses per value (``NotSupportedError``, naming the interfaces) where two do; the"
        " driver warns (``DeprecationWarning``, attributed to the caller's line), and nothing in"
        " ``testprotocols`` warns.",
        "Positional callers keep their order: the new parameter comes last, and nothing shifts"
        " at removal.",
        "Deprecated: *group_id* without *interface*",
    ):
        assert fragment in doc, fragment
    write = _doc(GatewayRedundancy.set_group)
    assert (
        "writes the group ``(group.interface, group.group_id)`` and leaves a group of that id on"
        " another interface alone" in write
    )
    status_doc = _doc(GatewayRedundancy.get_group_status)
    assert "takes the full key" in status_doc and "Keyed as ``get_group``" in status_doc
    assert '"Matched by key"' in _doc(GatewayRedundancy)


def test_addendum_p7_aggregation_group_keyed_by_the_device_identifier() -> None:
    from testprotocols.link_aggregation import LinkAggregation
    from testprotocols.models import AggregationMode
    from testprotocols.models.switch import LinkAggregationGroup

    fields = dataclasses.fields(LinkAggregationGroup)
    assert [(f.name, str(f.type), f.default, f.kw_only) for f in fields] == [
        ("name", "str", M, False),
        ("member_ports", "list[str]", M, False),
        ("mode", "AggregationMode", AggregationMode.LACP, False),
        ("group_id", "str | None", None, True),
    ]
    released = LinkAggregationGroup("uplinks", ["1", "2"])
    assert released.group_id is None
    keyed = LinkAggregationGroup("uplinks", ["1", "2"], group_id="7")
    assert keyed.group_id == "7"
    with pytest.raises(TypeError):
        LinkAggregationGroup("uplinks", ["1"], AggregationMode.LACP, "7")  # type: ignore[misc]  # group_id is keyword-only
    doc = _doc(LinkAggregationGroup)
    for fragment in (
        "*group_id* is the device's own identifier of the group, as the family writes it (a group"
        " number, or the aggregate interface's name); the read fills it on every record.",
        "During the period *name* keeps its released reading, the group's selector, as each"
        " family's released driver read it: the family's group identifier, or the group's"
        " description where that driver selected by description; the driver's docstring states"
        " which, with its source, and the read fills *name* the same way.",
        "On a write, a given *group_id* selects the group: it is updated in place, or created"
        " under that identifier where the family lets the caller choose identifiers; where the"
        " plane assigns them, an identifier no group holds is refused per value.",
        "where it is the identifier, a *name* other than *group_id* is refused per value; where"
        " it is the description, it is written as the description",
        "*group_id* ``None`` is the released form: *name* selects, the one group it names is"
        " updated, two answering is refused per value",
        "(a driver never chooses a number)",
        'After the period *name* is the group\'s description only (``""`` where the group holds'
        " none), *group_id* selects, and ``None`` creates a group only where the plane assigns"
        " identifiers and is refused per value elsewhere.",
        # addendum P11's sentence, which replaces the loss of the name
        "After the period of *name*'s released reading, a family whose groups hold no"
        ' description reads *name* ``""`` and refuses a non-empty one per value',
        "Deprecated: *name* as the group's selector",
        "Deprecated: *group_id* ``None`` on a write",
    ):
        assert fragment in doc, fragment
    for gone in ("free name", "states the loss of the name", "the driver choosing its number"):
        assert gone not in doc, gone

    sig = inspect.signature(LinkAggregation.remove_group)
    assert [(p.name, p.kind.name, p.default, p.annotation) for p in sig.parameters.values()][
        1:
    ] == [
        ("name", "POSITIONAL_OR_KEYWORD", None, "str | None"),
        ("group_id", "KEYWORD_ONLY", None, "str | None"),
    ]
    remove = _doc(LinkAggregation.remove_group)
    for fragment in (
        "exactly one is given (``ValueError`` otherwise), and the driver warns"
        " (``DeprecationWarning``, attributed to the caller's line) when *name* is used",
        "nothing in ``testprotocols`` warns",
        "``remove_group(*, group_id: str)``",
        "the released first position goes with *name* rather than change its meaning, so a"
        " positional call fails loudly",
        "Deprecated: *name*",
    ):
        assert fragment in remove, fragment
    write = _doc(LinkAggregation.set_group)
    assert "Write the group ``group.group_id``" in write
    assert "the as-found group ``group.group_id``" in write
    assert '"Matched by key"' in write and '"Nothing picked"' in write


def test_addendum_p7_sip_server_two_namespaces_in_two_members() -> None:
    from testprotocols.sip_server import SipServer

    assert "remove_registration" in protocol_attrs(SipServer)
    for member in (SipServer.remove_registration, SipServer.remove_endpoint):
        assert inspect.signature(member).return_annotation == "None"
    assert [
        (p.name, p.annotation)
        for p in inspect.signature(SipServer.remove_registration).parameters.values()
    ][1:] == [("aor", "str")]
    assert [
        (p.name, p.annotation)
        for p in inspect.signature(SipServer.remove_endpoint).parameters.values()
    ][1:] == [("endpoint", "str")]
    registration = _doc(SipServer.remove_registration)
    for fragment in (
        "removes the registration of the device under the address of record *aor*: every"
        " contact registered for that address of record, the account left in place; one contact"
        " of several is not a selector this member has",
        "It raises ``KeyError`` where none answers.",
        "A family that holds no administrative removal of an inbound registration refuses the"
        " member (``NotSupportedError``, citing its source)",
        "``get_online_users`` confirms the removal",
    ):
        assert fragment in registration, fragment
    endpoint = _doc(SipServer.remove_endpoint)
    for fragment in (
        "removes the user account *endpoint*, a name ``add_user`` took, and raises ``KeyError``"
        " where none answers",
        "During the period *endpoint* keeps its released reading, a user or a device: it removes"
        " the user where a user of that name is held and no registration answers to it; where"
        " only a registration answers, it removes the registration and the driver warns"
        " (``DeprecationWarning``, attributed to the caller's line), and on a family that refuses"
        " ``remove_registration`` it is refused per value instead (``NotSupportedError``, naming"
        " the absence of a registration removal there); where both answer, it is refused per"
        " value, naming both.",
        "After the period *endpoint* names a user only.",
        "No syntactic rule makes the two value spaces disjoint",
        "a registration attempt of the removed user, which the server refuses",
        "Deprecated: *endpoint* as an address of record",
    ):
        assert fragment in endpoint, fragment
    assert "(user or device)" not in endpoint


def test_addendum_p7_delete_route_keeps_its_key_and_removes_every_route() -> None:
    from pathlib import Path

    from testprotocols.ip_routing import IpRouting

    sig = inspect.signature(IpRouting.delete_route)
    assert [(p.name, p.annotation) for p in sig.parameters.values()][1:] == [("destination", "str")]
    doc = _doc(IpRouting.delete_route)
    for fragment in (
        "Delete the static route to *destination*; ``KeyError`` where the host holds none."
        " Where the host holds two or more static routes to *destination*, the call is sent and"
        " removes every route held under the key, so one call can remove several routes",
        "the observation that confirms a deletion is a reachability probe toward *destination*"
        " from the host (the route's traffic no longer takes the deleted route)",
        "``GAPS.md``",
    ):
        assert fragment in doc, fragment
    gaps = (Path(__file__).parents[1] / "GAPS.md").read_text()
    assert "## 2026-12-07 — a static-route read on the archetypes that compose `IpRouting`" in gaps


_P7_DUPLICATES = (
    "Where the device holds two entries of one key, the read reports both, and every write of"
    " the list is refused per value (``NotSupportedError``, naming them), ``set(get())``"
    " included: the list cannot be written through this member until the device holds one"
    " entry per key. A request holding two entries of one key is refused per value"
    " (``NotSupportedError``, naming the key), before any write."
)
_P7_SELECTION = (
    "two entries of one request that share a label are accepted where the family holds the"
    " name as a label; where the family's device keys the entry by that name (it refuses a"
    " second entry of one name), a request holding two entries of one name is refused per value"
    " (``NotSupportedError``, naming the name), nothing sent"
)
_P7_LIST_WRITES = [
    ("testprotocols.traffic_shaping", "TrafficShaping", "set_shaping_rules"),
    ("testprotocols.sdwan_policy_manager", "SdwanPolicyManager", "set_uplink_selection"),
    ("testprotocols.switch_qos", "SwitchQos", "set_rules"),
    ("testprotocols.nat_rules", "NatRules", "set_one_to_one_rules"),
    ("testprotocols.nat_rules", "NatRules", "set_one_to_many_rules"),
    ("testprotocols.nat_rules", "NatRules", "set_port_forwarding_rules"),
    ("testprotocols.appliance_vlans", "ApplianceVlans", "set_vlan"),
    ("testprotocols.interface_dhcp", "InterfaceDhcp", "set_interface_dhcp"),
]


@pytest.mark.parametrize(("module", "owner", "member"), _P7_LIST_WRITES)
def test_addendum_p7_every_keyed_list_write_states_duplicates_and_selection(
    module: str, owner: str, member: str
) -> None:
    import importlib

    doc = _doc(getattr(getattr(importlib.import_module(module), owner), member))
    assert _P7_DUPLICATES in doc
    assert _P7_SELECTION in doc
    assert '"Matched by key"' in doc


_P7_ORDERED = (
    "Its position is its place in the evaluation order and not part of its key, so a write"
    ' pairs requested entries with held ones by the key ("Matched by key"). *name* is a'
    " label: no member addresses a rule by it, and two rules may share it."
)
_P7_NO_NAME = (
    'Where the plane stores no rule name, the read reports *name* ``""``, and a write refuses'
    " a non-empty *name* per value."
)


def test_addendum_p7_ordered_list_records_state_their_key() -> None:
    from testprotocols.models.sdwan_appliance import ShapingRule, UplinkSelectionRule
    from testprotocols.models.switch import QosRule

    keys = {
        ShapingRule: "Its key is its match, as ``testoperations.pairs.shaping_rule_match`` reads"
        " it.",
        UplinkSelectionRule: "Its key is ``(scope, match)``, the ``FlowMatch`` compared as"
        ' ``SiteToSiteVpn.set_vpn_exclusions`` states (``"any"`` and ``None`` alike in the'
        " addresses; the ports as ``testoperations.pairs.flow_match_src_ports`` and"
        " ``flow_match_dst_ports`` read them). A family with split steering surfaces holds one"
        " match in both scopes, and both rules are live",
        QosRule: "Its key is its selection, as ``testoperations.pairs.qos_rule_classifier`` reads"
        " it; where that reads ``None`` (every frame, or a selection a classifier cannot"
        ' express), the ``match`` text is a key part as well (``None`` read as ``""``), so an'
        " every-frame rule and an inexpressible selection are two keys.",
    }
    for record, key in keys.items():
        doc = _doc(record)
        assert key in doc, record
        assert _P7_ORDERED in doc, record
        assert _P7_NO_NAME in doc, record
        assert "the read names each rule by its position" not in doc, record
        assert "never the raw fields" in doc or record is UplinkSelectionRule


def test_addendum_p7_nat_and_dhcp_records_state_their_key() -> None:
    from testprotocols.models.sdwan_appliance import (
        DhcpReservation,
        OneToManyNatRule,
        OneToOneNatRule,
        PortForwardRule,
    )

    forward = _doc(PortForwardRule)
    for fragment in (
        "A rule is identified by ``(protocol, public ports, uplink)``, the public ports as"
        " ``testoperations.pairs.port_forward_rule_public_ports`` reads them; *name* is a label",
        "Each forward of ``OneToManyNatRule.port_forwards`` is identified by the parent's key and"
        " its own ``(protocol, public ports)``: a nested forward takes the parent's uplink, and"
        " its own *uplink* field takes no part in it.",
        "The read fills a nested forward's *uplink* with the parent's; on a request the field is"
        ' the parent\'s value or left at its default ``"any"``, which reads "the parent\'s'
        ' uplink" there, and any other value is a caller error (``ValueError``, before any'
        " read): no family holds a forward on another uplink than its parent's.",
    ):
        assert fragment in forward, fragment
    assert "A rule is identified by ``(public_ip, uplink)``; *name* is a label" in _doc(
        OneToOneNatRule
    )
    many = _doc(OneToManyNatRule)
    assert "It carries no name: it is identified by ``(public_ip, uplink)``" in many
    assert "identified by the parent's key and its own ``(protocol, public ports)``" in many
    reservation = _doc(DhcpReservation)
    assert (
        "A reservation is identified by *mac* within its VLAN (within its interface's DHCP"
        " scope on ``InterfaceDhcpConfig``); *name* is a label." in reservation
    )


def test_addendum_p7_released_selectors_narrowed() -> None:
    from testprotocols.appliance_vlans import ApplianceVlans
    from testprotocols.models.sdwan_appliance import UplinkSelectionRule
    from testprotocols.models.wan_edge import SLAPolicy
    from testprotocols.sdwan_policy_manager import SdwanPolicyManager

    assert "*name* is the key, one policy per name" in _doc(SLAPolicy)
    configure = _doc(SdwanPolicyManager.configure_sla_policy)
    assert "creates the policy ``policy.name`` or updates it in place" in configure
    assert "one policy per name" in _doc(SdwanPolicyManager.remove_sla_policy)
    assert "``KeyError`` where none answers" in _doc(SdwanPolicyManager.remove_sla_policy)
    assert "``performance_class`` pairs by the SLA policy's key, its *name*" in _doc(
        UplinkSelectionRule
    )
    vlans = _doc(ApplianceVlans)
    for fragment in (
        "the id is unique on the device",
        "A device that holds the id on two parent interfaces is refused per value by every"
        " write that keeps or changes one VLAN selected by it (``set_vlan``;"
        ' ``NotSupportedError``, naming the interfaces; "Nothing picked"), ``delete_vlan``'
        " removes every VLAN held under the id, and ``get_vlan`` and ``list_vlans`` fail with"
        " the no-acknowledgement error, naming the id and the interfaces, since the record's key"
        ' cannot be stated ("Ambiguous object").',
    ):
        assert fragment in vlans, fragment
    assert (
        "A device that holds *vlan_id* on two parent interfaces makes the read fail with the"
        " no-acknowledgement error, naming the id and the interfaces"
        in _doc(ApplianceVlans.get_vlan)
    )


def test_addendum_p7_whole_record_removals() -> None:
    from testprotocols.dns_forwarder import DnsForwarder
    from testprotocols.l2_bridge import L2Bridge

    member = inspect.signature(L2Bridge.remove_member)
    assert [(p.name, p.annotation) for p in member.parameters.values()][1:] == [
        ("bridge", "str"),
        ("member", "BridgeMember"),
    ]
    override = inspect.signature(DnsForwarder.remove_host_override)
    assert [(p.name, p.annotation) for p in override.parameters.values()][1:] == [
        ("override", "DnsHostOverride")
    ]
    assert "removes the member with that name and kind (``KeyError`` if *bridge* has none)" in (
        _doc(L2Bridge.remove_member)
    )
    assert "A ``BridgeMember`` of kind ``WIRELESS_NETWORK`` is named by the ``WifiBss`` name" in (
        _doc(L2Bridge.remove_member)
    )
    assert "removes the override with that name and address (``KeyError`` if none)" in (
        _doc(DnsForwarder.remove_host_override)
    )


# --- addendum P9: a member for every printed origin and medium; LanHost.attachment per host ---


def test_addendum_p9_origins_and_media() -> None:
    from testprotocols.host_table import HostTable
    from testprotocols.models.cpe_gateway import HostAttachment, LanHost
    from testprotocols.models.wan_edge import RouteOrigin

    assert [m.name for m in RouteOrigin][-4:] == ["OMP", "NHRP", "ODR", "LISP"]
    origin = _doc(RouteOrigin)
    assert "read ``UNKNOWN`` only until its member lands, listed with the driver as a check" in (
        origin
    )
    media = _doc(HostAttachment)
    for fragment in (
        "``OTHER``: the gateway states, in a word the driver recognises, that the host is on a"
        " medium outside the list it can name",
        "it is never used for a device word the enum lacks",
        "named for the medium where the word fixes one",
        "``USB``, ``XPON`` and ``THREAD`` are members by the maintainer's decision of"
        " 2026-12-09, each the medium of a layer-1 interface table of the standard device data"
        " model that a host's interface reference can name",
        "no other table of that model is admitted by it",
        "which gets its own member by a later proposal or a maintainer's decision",
    ):
        assert fragment in media, fragment
    for doc in (_doc(LanHost), _doc(HostTable.list_hosts)):
        for fragment in (
            "a family that publishes the medium for some hosts and leaves it empty for this one"
            " reads ``None`` for this one; a family that publishes no medium reads ``None`` for"
            " every host",
            "``HostAttachment.OTHER`` where the gateway states that the host is on a medium"
            " outside its own list",
            "the three never overlap",
        ):
            assert fragment in doc, fragment


# --- addendum P11: REJECT, malware detection, the shaping priority level, traffic logging ---


def test_addendum_p11_enums() -> None:
    from testprotocols.models import TrafficLogging as exported
    from testprotocols.models.sdwan_appliance import MalwareMode, RuleAction, TrafficLogging

    assert exported is TrafficLogging
    assert [(m.name, m.value) for m in RuleAction] == [
        ("ALLOW", "allow"),
        ("DENY", "deny"),
        ("REJECT", "reject"),
    ]
    assert [(m.name, m.value) for m in MalwareMode] == [
        ("DISABLED", "disabled"),
        ("ENABLED", "enabled"),
        ("DETECTION", "detection"),
    ]
    assert [(m.name, m.value) for m in TrafficLogging] == [
        ("OFF", "off"),
        ("SECURITY_EVENTS", "security_events"),
        ("ALL", "all"),
    ]
    for enum in (RuleAction, MalwareMode, TrafficLogging):
        assert issubclass(enum, StrEnum)
        for m in enum:
            assert_str_value(m, m.value)
    action = _doc(RuleAction)
    for fragment in (
        "``DENY``: the rule discards the traffic. ``REJECT``: the rule itself is configured to"
        " answer the sender, with whichever answer the device's reject sends (an ICMP"
        " unreachable, a TCP reset); the form of the answer is not modelled.",
        "Whether the device answers a discard because of an interface or device-wide setting is"
        " outside the rule record: these members neither read nor write it.",
        "``DENY`` makes no claim that a discard goes unanswered.",
        "a family whose rules have one discarding action and no option to answer reports"
        " ``DENY`` and refuses ``REJECT`` per value",
        "``FirewallRuleAction.REJECT``",
        "During the period a driver not yet updated may still report ``DENY`` with its released"
        " meaning (the rule blocks, whether or not it is set to answer)",
        "on a family that holds both forms it writes ``DENY`` as the discard",
        "An unrecognised action word makes the read raise, naming the rule",
        "Deprecated: ``DENY`` in its released meaning",
    ):
        assert fragment in action, fragment
    malware = _doc(MalwareMode)
    for fragment in (
        "a family with an on/off switch only holds ``ENABLED`` and refuses ``DETECTION`` per"
        ' value; a family whose only "on" monitors reads ``DETECTION`` and refuses ``ENABLED``',
        'where they differ, the configuration has no one mode, and under "Ambiguous object" the'
        " read raises, naming the protocols",
        "a write sets every protocol the family scans to the requested mode",
        "``ENABLED`` with its released meaning (anti-malware is on, whether it blocks or only"
        " detects)",
        "Deprecated: ``ENABLED`` in its released meaning",
    ):
        assert fragment in malware, fragment
    logging = _doc(TrafficLogging)
    assert "A family without the security-only setting refuses ``SECURITY_EVENTS`` per value" in (
        logging
    )
    assert "An unrecognised logging word makes the read raise, naming the rule" in logging


def test_addendum_p11_records() -> None:
    from testprotocols.models.sdwan_appliance import (
        DhcpReservation,
        L3Rule,
        L7Rule,
        MalwareConfig,
        OneToOneNatRule,
        ReservedRange,
        RuleAction,
        ShapingRule,
        TrafficLogging,
    )
    from testprotocols.models.switch import SwitchAclRule

    l3 = dataclasses.fields(L3Rule)
    assert [(f.name, str(f.type), f.default, f.kw_only) for f in l3][7:] == [
        ("syslog_enabled", "bool", False, False),
        ("src_ports", "tuple[PortRange, ...] | None", None, True),
        ("dst_ports", "tuple[PortRange, ...] | None", None, True),
        ("traffic_logging", "TrafficLogging | None", None, True),
    ]
    rule = L3Rule(RuleAction.DENY, traffic_logging=TrafficLogging.ALL)
    assert rule.traffic_logging is TrafficLogging.ALL and rule.syslog_enabled is False
    shaping = dataclasses.fields(ShapingRule)
    assert [(f.name, str(f.type), f.default, f.kw_only) for f in shaping][-1] == (
        "priority_level",
        "int | None",
        None,
        True,
    )
    doc = _doc(L3Rule)
    for fragment in (
        "an updated driver fills both on a read (``syslog_enabled`` is ``traffic_logging is not"
        " OFF``)",
        "with it ``None``, ``syslog_enabled=False`` writes ``OFF``, and on a family that holds"
        " more than one logging level a rule with ``traffic_logging`` ``None`` and"
        " ``syslog_enabled=True`` is refused per value, naming the rule and asking for"
        " ``traffic_logging``; on a family with one level, ``True`` writes it",
        "A family whose logging is set per list or per segment, not per rule, writes a request"
        " whose rules agree on the logging level as that list's setting, and reads each rule"
        " with it; a request whose rules differ is refused per value, naming the rules",
        "``testoperations.pairs.l3_rule_traffic_logging``",
        "Deprecated: *syslog_enabled*; use *traffic_logging*",
        "*traffic_logging* defaults to ``TrafficLogging.OFF``",
        "Deprecated: ``RuleAction.DENY`` in its released meaning in *action*",
    ):
        assert fragment in doc, fragment
    assert "an accepted, documented approximation" not in doc
    for record in (L7Rule, SwitchAclRule):
        assert "Deprecated: ``RuleAction.DENY`` in its released meaning in *action*" in _doc(
            record
        ), record
    assert "Deprecated: ``MalwareMode.ENABLED`` in its released meaning in *mode*" in _doc(
        MalwareConfig
    )
    shaping_doc = _doc(ShapingRule)
    for fragment in (
        "*priority* is the neutral level and *priority_level* the device's own priority value on"
        " the family's documented scale, which the driver's docstring states.",
        "A rule states at least one of them: both ``None`` is malformed (``ValueError``) in every"
        " family. Both default to ``None``",
        "*priority* is the neutral level the family documents for that value, or ``None`` where it"
        " documents none: a driver never reports a picked neutral level for a device value",
        "a given *priority_level* is written as given, with *priority* ``None`` or the neutral"
        " level the family documents for that value",
        "With *priority_level* ``None``, *priority* is written (``NORMAL`` to a rule or family"
        " that holds no priority sends nothing, above), and refused per value where the family"
        ' documents no single value for that neutral level ("Nothing picked")',
        "a family whose levels are words, not numbers, refuses a given *priority_level* per value",
        "A ``bandwidth_limit_kbps`` the family cannot express is refused per value",
    ):
        assert fragment in shaping_doc, fragment
    assert "nearest form" not in shaping_doc
    by_name = {f.name: (str(f.type), f.default) for f in shaping}
    assert by_name["priority"] == ("ShapingPriority | None", None)
    assert (
        "A family whose plane requires an allowance on every rule refuses an empty list per value."
        in _doc(OneToOneNatRule)
    )
    reserved = _doc(ReservedRange)
    assert (
        "a family that holds no label refuses a non-empty comment per value; a family whose plane"
        " requires a label refuses an empty one per value" in reserved
    )
    assert "supplies or enforces one at its own boundary" not in reserved
    assert (
        "a family that requires a name refuses an empty one per value; a family that holds none"
        " refuses a non-empty one per value" in _doc(DhcpReservation)
    )


def test_addendum_p11_members() -> None:
    from testprotocols.first_hop_security import FirstHopSecurity
    from testprotocols.threat_prevention import ThreatPrevention

    for member in (FirstHopSecurity.set_dhcp_snooping, FirstHopSecurity.set_dai):
        doc = _doc(member)
        assert "where the plane has no switch-wide form, ``GLOBAL`` is refused per value" in doc
        assert "states the loss" not in doc
    malware = _doc(ThreatPrevention.set_malware)
    assert "Deprecated: *mode* ``MalwareMode.ENABLED`` in its released meaning" in malware
    assert "a write sets every protocol the family scans to the requested mode" in malware


# --- addendum P13: BgpPeerStatus.admin_stopped_basis --------------------------------------


def test_addendum_p13_admin_stop_basis() -> None:
    from testprotocols.models import AdminStopBasis
    from testprotocols.models.sdwan_appliance import BgpPeerStatus, BgpSessionState

    assert [(m.name, m.value) for m in AdminStopBasis] == [
        ("OPERATIONAL", "operational"),
        ("DEVICE_CONFIGURATION", "device_configuration"),
        ("CONTROLLER_CONFIGURATION", "controller_configuration"),
    ]
    assert _fields(BgpPeerStatus)[-1] == (
        "admin_stopped_basis",
        "AdminStopBasis | None",
        None,
    )
    released = BgpPeerStatus("192.0.2.1", 64512, BgpSessionState.IDLE, 3)
    assert released.admin_stopped_basis is None
    configured = BgpPeerStatus(
        "192.0.2.1",
        64512,
        BgpSessionState.ESTABLISHED,
        admin_stopped=True,
        admin_stopped_basis=AdminStopBasis.CONTROLLER_CONFIGURATION,
    )
    assert configured.admin_stopped_basis is AdminStopBasis.CONTROLLER_CONFIGURATION
    doc = _doc(BgpPeerStatus)
    for sentence in (
        "``admin_stopped_basis`` says where the value comes from; it is set exactly when"
        " ``admin_stopped`` is set and ``None`` together with it, as ``uptime_start`` is with"
        " ``uptime_seconds``",
        "A configuration basis states the setting, not that the device has applied it: a test"
        " that needs the session stopped on the device requires ``state is IDLE`` beside it",
        "A configured shutdown value under which the family documents that the session stays up"
        " (a soft graceful shutdown) is not an administrative stop: it reads ``admin_stopped``"
        " ``False``, on the configuration basis",
    ):
        assert sentence in doc, sentence
    # the member comments of the document's code block, kept in the source
    source = inspect.getsource(AdminStopBasis)
    for phrase in (
        '"operational"  # the device\'s operational report for the session',
        '"device_configuration"  # the neighbour\'s shutdown setting on the device',
        '"controller_configuration"  # the shutdown setting a controller holds',
    ):
        assert phrase in source, phrase


# addendum P7 and P11: the inline comments of the document's code blocks, kept in the source
def test_addendum_inline_comments_of_the_code_blocks() -> None:
    from testprotocols.models.sdwan_appliance import L3Rule
    from testprotocols.models.switch import LinkAggregationGroup

    assert "syslog_enabled: bool = False  # deprecated: use traffic_logging" in (
        inspect.getsource(L3Rule)
    )
    assert "name: str  # the period: the released selector; after it: the description" in (
        inspect.getsource(LinkAggregationGroup)
    )


# --- addendum P10: ContentFiltering, an action per URL pattern -----------------------------


def test_addendum_p10_web_action_and_the_match_enums() -> None:
    from testprotocols.models import UrlMatch, UrlMatchKind, WebAction
    from testprotocols.models import sdwan_appliance as home

    assert WebAction is home.WebAction and UrlMatch is home.UrlMatch
    assert UrlMatchKind is home.UrlMatchKind
    for enum in (WebAction, UrlMatch, UrlMatchKind):
        assert issubclass(enum, StrEnum)
    assert [(m.name, m.value) for m in WebAction] == [
        ("ALLOW", "allow"),
        ("BLOCK", "block"),
        ("ALERT", "alert"),
        ("DEFER", "defer"),
        ("DEFER_LOGGED", "defer_logged"),
    ]
    assert [(m.name, m.value) for m in UrlMatch] == [
        ("EXACT_HOST", "exact_host"),
        ("DOMAIN", "domain"),
        ("SUBSTRING", "substring"),
        ("WILDCARD", "wildcard"),
    ]
    assert [(m.name, m.value) for m in UrlMatchKind] == [
        ("PER_PATTERN", "per_pattern"),
        ("EXACT_HOST", "exact_host"),
        ("DOMAIN", "domain"),
        ("SUBSTRING", "substring"),
        ("WILDCARD", "wildcard"),
        ("UNSTATED", "unstated"),
    ]
    # no cannot-tell member on the passed enums; an unrecognised word raises
    for enum in (WebAction, UrlMatch):
        with pytest.raises(ValueError):
            enum("other")
    # the comments of the document's code block, kept in the source
    source = inspect.getsource(home.WebAction)
    for phrase in (
        'ALLOW = "allow"  # the list\'s verdict: not blocked by the URL list or by a category;\n'
        "    #                  not logged as an alert",
        "\"block\"  # the list's verdict: denied whatever its category's action",
        '"alert"  # as ALLOW, and the visit is logged',
        '"defer"  # no verdict: the filters after the list decide',
        '"defer_logged"  # as DEFER, and the visit is logged',
    ):
        assert phrase in source, phrase
    action = _doc(WebAction)
    for fragment in (
        "``ALLOW`` is not blocked by the URL list or by a category, whatever its category's action",
        "``BLOCK`` is denied whatever its category's action",
        "``ALERT`` is as ``ALLOW``, the visit logged",
        "``DEFER`` gives no verdict for a matching URL: the filters after the list decide",
        "an ``ALERT`` pattern is reachable, a ``DEFER_LOGGED`` one is reachable only if the"
        " filters after the list allow it",
        "A family reports the members it holds and refuses the others per value"
        " (``NotSupportedError``; a family with allow and block lists only holds ``ALLOW`` and"
        " ``BLOCK``)",
        "refuses ``ALLOW`` per value, and its read raises on a held allow entry",
        "A pattern under an action word the driver does not recognise makes the read raise,"
        " naming the pattern",
    ):
        assert fragment in action, fragment
    match_kind = _doc(UrlMatchKind)
    assert "``UNSTATED``" in match_kind and "never a guess" in match_kind
    # the two-line comments inline, as the document's code block has them
    assert (
        'DOMAIN = "domain"  # the host equals the pattern\'s or is a subdomain of it; a path\n'
        "    #                    in the pattern is a prefix of the URL's path"
    ) in inspect.getsource(home.UrlMatch)


def test_addendum_p10_url_pattern_records() -> None:
    from testprotocols.models import UrlMatch, UrlMatchKind, UrlPattern, UrlPatternList, WebAction
    from testprotocols.models import sdwan_appliance as home

    assert UrlPattern is home.UrlPattern and UrlPatternList is home.UrlPatternList
    assert _frozen(UrlPattern) and _frozen(UrlPatternList)
    assert _fields(UrlPattern) == [
        ("pattern", "str", M),
        ("action", "WebAction", M),
        ("match", "UrlMatch | None", None),
    ]
    assert _fields(UrlPatternList) == [
        ("patterns", "tuple[UrlPattern, ...]", M),
        ("match_kind", "UrlMatchKind", M),
    ]
    read = UrlPatternList(
        patterns=(
            UrlPattern("example.com", WebAction.BLOCK, UrlMatch.DOMAIN),
            UrlPattern("www.example.org", WebAction.ALLOW),
        ),
        match_kind=UrlMatchKind.PER_PATTERN,
    )
    assert read.patterns[1].match is None
    assert hash(read) == hash(
        UrlPatternList(
            (
                UrlPattern("example.com", WebAction.BLOCK, UrlMatch.DOMAIN),
                UrlPattern("www.example.org", WebAction.ALLOW, None),
            ),
            UrlMatchKind.PER_PATTERN,
        )
    )
    pattern = _doc(UrlPattern)
    assert (
        "A pattern's key is its text where the family fixes the match, its text and match where"
        " the family holds the match per pattern, and, on a family that can hold one text in"
        " several action lists, its action besides" in pattern
    )
    patterns = _doc(UrlPatternList)
    for fragment in (
        "*patterns* is in evaluation order",
        "``BLOCK`` before ``ALERT`` before ``ALLOW``",
        "reported sorted by key and compared as a set",
    ):
        assert fragment in patterns, fragment
    for source in (inspect.getsource(home.UrlPattern), inspect.getsource(home.UrlPatternList)):
        assert "# " in source
    assert "# the pattern's own match; None = the family's fixed one" in inspect.getsource(
        home.UrlPattern
    )
    assert "# in evaluation order" in inspect.getsource(home.UrlPatternList)


def test_addendum_p10_the_url_pattern_pair() -> None:
    from testprotocols.content_filtering import ContentFiltering

    assert {"get_url_patterns", "set_url_patterns"} <= protocol_attrs(ContentFiltering)
    read = inspect.signature(ContentFiltering.get_url_patterns)
    write = inspect.signature(ContentFiltering.set_url_patterns)
    assert list(read.parameters) == ["self"] and read.return_annotation == "UrlPatternList"
    assert [(p.name, p.annotation) for p in write.parameters.values()] == [
        ("self", inspect.Parameter.empty),
        ("patterns", "Sequence[UrlPattern]"),
    ]
    assert write.return_annotation == "None"
    get = _doc(ContentFiltering.get_url_patterns)
    for fragment in (
        "A pattern under an action ``WebAction`` does not name, a pattern held with a match"
        " ``UrlMatch`` does not name, and a pattern held in a list this member does not own are"
        " left out",
        "the read refuses (``NotSupportedError``, naming the entries and why) on a unit where it"
        " would leave an entry out",
        "the read and the write refuse (``NotSupportedError``, naming the list)",
        "The driver never picks a match",
        "a rule carrying the URL members' mark",
        "``NotSupportedError``, naming the rule",
    ):
        assert fragment in get, fragment
    put = _doc(ContentFiltering.set_url_patterns)
    for fragment in (
        "takes the read's tuple",
        _LIST,
        "a request whose pattern has ``match`` ``None`` is refused per value"
        " (``NotSupportedError``, asking for the match)",
        "a request whose pattern names a ``match`` is refused per value",
        "a request whose ``match`` disagrees with its text is refused per value",
        "a request that would need the setting changed is refused per value: the member does"
        " not write it",
        "Where the device holds two entries of one key, the read reports both, and every write"
        " of the list is refused per value",
        "a request whose actions are in another precedence is refused per value",
        "``ALLOW`` is written as the exemption narrowed to the category filter only",
        "a write whose patterns' position relative to the firewall rules is not determined by"
        " the request is refused per value, naming the rule",
        "the write leaves the category members' entries as held",
    ):
        assert fragment in put, fragment


def test_addendum_p10_released_url_members_deprecated_with_their_period() -> None:
    import testprotocols.content_filtering as module
    from testprotocols.content_filtering import ContentFiltering

    for member in ("set_url_rules", "read_url_rules"):
        ((marker,),) = _decorators(module, "ContentFiltering", member)
        assert marker.startswith("deprecated(") and marker.endswith("category=None)")
    write = _doc(ContentFiltering.set_url_rules)  # type: ignore[deprecated]  # the deprecated member under test
    for fragment in (
        "acts on the ``ALLOW`` and ``BLOCK`` patterns only",
        "leaves the patterns under other actions alone",
        "the allowed patterns are written before the blocked ones",
        "``NotSupportedError``, naming the two patterns",
        "Deprecated: use ``set_url_patterns``.",
    ):
        assert fragment in write, fragment
    read = _doc(ContentFiltering.read_url_rules)  # type: ignore[deprecated]  # the deprecated member under test
    for fragment in (
        "reports the ``ALLOW`` and ``BLOCK`` patterns",
        "refuses (``NotSupportedError``, naming the pattern) where one text is held with two"
        " matches",
        "Deprecated: use ``get_url_patterns``.",
    ):
        assert fragment in read, fragment
    assert "follows ``read_url_rules``" in _doc(ContentFiltering.get_url_rules)  # type: ignore[deprecated]  # the deprecated member under test
    # the released blocked-category members stay as released
    assert [
        p.annotation
        for p in inspect.signature(ContentFiltering.set_blocked_categories).parameters.values()
    ][1:] == ["list[ContentCategory]"]
    assert (
        inspect.signature(ContentFiltering.get_blocked_categories).return_annotation
        == "list[ContentCategory]"
    )
    for member in ("set_blocked_categories", "get_blocked_categories"):
        assert _decorators(module, "ContentFiltering", member) == [[]]


@pytest.mark.parametrize(
    ("module", "owner", "member", "fragment"),
    [
        (
            "testprotocols.l3_firewall",
            "L3Firewall",
            "get_outbound_rules",
            "a rule carrying the URL members' mark",
        ),
        (
            "testprotocols.l3_firewall",
            "L3Firewall",
            "set_outbound_rules",
            "a request whose rules' position relative to a held marked URL rule is not"
            " determined by the request is refused per value, naming the rule",
        ),
        (
            "testprotocols.l7_firewall",
            "L7Firewall",
            "get_rules",
            "a rule carrying the URL members' mark",
        ),
        (
            "testprotocols.l7_firewall",
            "L7Firewall",
            "set_rules",
            "a request whose rules' position relative to a held marked URL rule is not"
            " determined by the request is refused per value, naming the rule",
        ),
    ],
)
def test_addendum_p10_firewall_members_state_the_url_mark(
    module: str, owner: str, member: str, fragment: str
) -> None:
    doc = _doc(_target(module, owner, member))
    assert fragment in doc
    assert "Where the family's rule names cannot carry the mark" in doc
    assert "``NotSupportedError``, naming the rule" in doc


# addendum P10 (review of the URL-pattern items): the sentences the document fixes, each pinned
@pytest.mark.parametrize(
    ("module", "owner", "member", "fragment"),
    [
        (
            "testprotocols.content_filtering",
            "ContentFiltering",
            "set_url_rules",
            "On a family whose own allow entry hands the URL on to the category filter, the"
            " allowed patterns are written, and read, as the exemption narrowed to the category"
            " filter, ``ALLOW``",
        ),
        (
            "testprotocols.content_filtering",
            "ContentFiltering",
            "set_url_rules",
            "On a family whose documentation does not state that its allow list overrides a"
            " category block, the member keeps its released behaviour",
        ),
        (
            "testprotocols.content_filtering",
            "ContentFiltering",
            "set_url_rules",
            "or where the driver cannot show that the two are disjoint; the test is conservative,"
            " and the driver's docstring states it",
        ),
        (
            "testprotocols.content_filtering",
            "ContentFiltering",
            "get_url_patterns",
            'The read raises, naming the entry (``docs/archetypes/README.md``, "Ambiguous'
            ' object"), on a pattern under an action word the driver does not recognise',
        ),
        (
            "testprotocols.content_filtering",
            "ContentFiltering",
            "set_url_patterns",
            "Where the family's rule names cannot carry the mark, the write refuses"
            " (``NotSupportedError``, naming the rule)",
        ),
        (
            "testprotocols.l3_firewall",
            "L3Firewall",
            "set_outbound_rules",
            "a rule carrying the URL members' mark (the name mark the driver writes, which its"
            " docstring states) is neither reported nor written, and its write leaves those rules"
            " alone",
        ),
        (
            "testprotocols.l7_firewall",
            "L7Firewall",
            "set_rules",
            "a rule carrying the URL members' mark (the name mark the driver writes, which its"
            " docstring states) is neither reported nor written, and the write leaves those rules"
            " alone",
        ),
        (
            "testprotocols.l3_firewall",
            "L3Firewall",
            "get_outbound_rules",
            "a rule without the mark is a firewall rule",
        ),
        (
            "testprotocols.l7_firewall",
            "L7Firewall",
            "get_rules",
            "a rule without the mark is a firewall rule",
        ),
    ],
)
def test_addendum_p10_sentences_pinned(module: str, owner: str, member: str, fragment: str) -> None:
    assert fragment in _doc(_target(module, owner, member))


# addendum P3 and P4: the exclusion write replaces only what its read reports
def test_addendum_p4_exclusion_write_reach_is_the_reads() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    write = _doc(SiteToSiteVpn.set_vpn_exclusions)
    assert "Whole-replace" not in write
    assert (
        "The write replaces and removes only the exclusions its read (``get_vpn_exclusions``)"
        " reports; an entry the read does not report is left alone"
        ' (``docs/archetypes/README.md``, "Read and write reach")' in write
    )


# addendum P8: the gateway's wan_admin is selected by the uplink name, not by a label
def test_addendum_p8_gateway_wan_admin_comment() -> None:
    from testprotocols.devices import cpe_gateway

    source = inspect.getsource(cpe_gateway)
    assert "of the WAN by label" not in source
    assert "administrative down/up of the WAN by its uplink name" in source


# the 2026-12-09 sentences that rest on no proposal (the design deltas of that date): a pin
# is their only guard
@pytest.mark.parametrize(
    ("module", "owner", "member", "fragment"),
    [
        (
            "testprotocols.models",
            "WanMode",
            None,
            "It is a read value: a write may carry it only for a connection that reads"
            " ``UNKNOWN``, where it leaves the addressing method as the device holds it, so"
            " ``set(get())`` sends nothing for it; on any other connection it is a caller error"
            " (``ValueError``).",
        ),
        (
            "testprotocols.models",
            "RoutedInterface",
            None,
            "``subnet`` is the network that address lies in, as a prefix (``192.0.2.0/24``;"
            " ``192.0.2.1/32`` for a host address).",
        ),
        (
            "testprotocols.models",
            "RoutedInterface",
            None,
            "A mask alone (``255.255.255.0``), a prefix with host bits set, and an ``ip_address``"
            " that does not lie in ``subnet`` are caller errors in every family (``ValueError``"
            " before any device I/O).",
        ),
        (
            "testprotocols.models",
            "DhcpOption",
            None,
            "*code* is 1 to 254 (a DHCPv4 option code is one byte; 0 is padding and 255 ends the"
            " options): any other code is a caller error in every family (``ValueError`` before"
            " any device I/O).",
        ),
        (
            "testprotocols.models",
            "DhcpOption",
            None,
            "An option is identified by *code* within its list. The same code twice in one"
            " request is refused per value, naming the code, and nothing is sent.",
        ),
        (
            "testprotocols.wifi_bss",
            "WifiBss",
            "create_bss",
            "A *passphrase* given with a PSK, SAE or mixed-PSK mode is 8 to 63 printable ASCII"
            " characters (IEEE 802.11); with ``WPA2_PSK`` alone it may instead be exactly 64"
            " hexadecimal digits, the raw key.",
        ),
        (
            "testprotocols.wifi_bss",
            "WifiBss",
            "set_security",
            "required-argument rules and *passphrase* format as ``create_bss``",
        ),
        # reversible writes P2: one record per next hop; the shared-name raise and the
        # several-next-hops raise went, the read raises for two entries of one key
        (
            "testprotocols.static_routes",
            "StaticRoutes",
            "list_static_routes",
            "Where the device holds two entries of one key (a family whose own key is a number it"
            ' assigns), the read raises naming them (``docs/archetypes/README.md``, "Ambiguous'
            ' object").',
        ),
        (
            "testprotocols.firewall",
            "Firewall",
            "add_port_mapping",
            "A new name on an external port and protocol that a held mapping already owns is"
            " refused per value, naming the held mapping, and nothing is sent",
        ),
        (
            "testprotocols.switch_vlans",
            "SwitchVlans",
            "delete_vlan",
            "the delete is refused per value (``NotSupportedError`` naming the VLAN and the first"
            " such referrer), from the driver's own read before any write",
        ),
        (
            "testprotocols.switch_vlans",
            "SwitchVlans",
            "delete_vlan",
            "A trunk with no allowed list names no VLAN and blocks no delete.",
        ),
        (
            "testprotocols.access_lists",
            "AccessLists",
            "set_acl",
            "A list another binding also names is not rewritten in place, since the write would"
            " change what that binding filters",
        ),
        (
            "testprotocols.static_routes",
            "StaticRoutes",
            "add_static_route",
            "A destination with host bits set is malformed (``ValueError``): it is never written"
            ' as the network it lies in (``docs/archetypes/README.md``, "Reads back").',
        ),
        (
            "testprotocols.static_routes",
            "StaticRoutes",
            "add_static_route",
            "A next hop of another address family than the destination (an IPv6 next hop for an"
            " IPv4 destination, or the reverse) is malformed too (``ValueError``).",
        ),
        # reversible writes P2: the prefix-as-name rule went; an empty field reads ``None``
        (
            "testprotocols.models",
            "StaticRoute",
            None,
            "An empty field reads ``None``, and a write of ``None`` leaves the field empty.",
        ),
        (
            "testprotocols.models",
            "OneToManyNatRule",
            None,
            "A rule with no forwards is written where the family holds the rule as an object of"
            " its own. Where the rule exists on the device only through its forwards, a rule with"
            " none cannot read back and is refused per value",
        ),
        (
            "testprotocols.aaa_client",
            "AaaClient",
            "add_server",
            '*address* is an IP address or a host name (``docs/archetypes/README.md``, "Reads'
            ' back"); malformed text is a ``ValueError``. A family whose device form takes only'
            " an IP address refuses a host name per value (``NotSupportedError``) before any"
            " write.",
        ),
        (
            "testprotocols.aaa_client",
            "AaaClient",
            "update_server",
            "*address* is as in ``add_server``.",
        ),
        (
            "testprotocols.models",
            "NtpServer",
            None,
            "A server is identified by *host* (an address by value, a name without regard to case;"
            ' ``docs/archetypes/README.md``, "Matched by key"). One host twice in a request is'
            " refused per value, whatever *prefer* says; another *prefer* on a held host edits"
            " that entry.",
        ),
        (
            "testprotocols.models",
            "SyslogServer",
            None,
            "A destination is identified by *host* and *port* (the host an address by value or a"
            ' name without regard to case; ``docs/archetypes/README.md``, "Matched by key"): one'
            " host on two ports is two destinations, and a family that holds one destination per"
            " host refuses the second per value. The same host and port twice in a request is"
            " refused per value, whatever *roles* say; other *roles* on a held host and port edit"
            " that entry.",
        ),
    ],
)
def test_no_proposal_2026_12_09_sentences_pinned(
    module: str, owner: str, member: str | None, fragment: str
) -> None:
    assert fragment in _doc(_target(module, owner, member))


# ShapingRule: "both ``None`` is malformed" is the driver's check, not the record's
def test_shaping_rule_builds_with_both_priorities_none() -> None:
    from testprotocols.models.sdwan_appliance import ShapingRule

    rule = ShapingRule("n", None, None)
    assert rule.priority is None
    assert rule.priority_level is None
    assert "both ``None`` is malformed (``ValueError``) in every family" in _doc(ShapingRule)


# ShapingRule: a rule the device holds with no priority (the maintainer's decision of 2026-12-10)
def test_shaping_rule_with_no_priority_reads_normal() -> None:
    from testprotocols.models.sdwan_appliance import ShapingRule

    doc = _doc(ShapingRule)
    for fragment in (
        "A rule the device holds with no priority reads ``ShapingPriority.NORMAL`` with"
        " *priority_level* ``None``: the device's default scheduling is ``NORMAL`` by"
        " definition, not a derived value.",
        "A write of ``NORMAL`` to such a family or rule sends no priority command.",
        "A family whose rules hold no priority reads ``NORMAL`` and refuses every other level,"
        " and any *priority_level*, per value.",
        "both ``None`` is malformed (``ValueError``) in every family",
    ):
        assert fragment in doc, fragment


# "Ambiguous object": every docstring that cites the rule and names the error a read raises names
# the one docs/archetypes/README.md states, the no-acknowledgement error, in every family.
_AMBIGUOUS = '"Ambiguous object"'
_RAISES = re.compile(r"\b(?:raise|raises|fail|fails)\b")
_OTHER_ERRORS = ("``NotSupportedError``", "``ValueError``", "``KeyError``")


def _ambiguous_object_scopes() -> list[tuple[str, str]]:
    """Each sentence citing the rule, and each paragraph headed by it, with its owner's name."""
    import importlib
    import pkgutil

    import testprotocols

    docs: list[tuple[str, str]] = []
    for info in pkgutil.walk_packages(testprotocols.__path__, "testprotocols."):
        module = importlib.import_module(info.name)
        docs.append((info.name, inspect.getdoc(module) or ""))
        for name, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ != module.__name__:
                continue
            docs.append((f"{info.name}.{name}", inspect.getdoc(cls) or ""))
            for member_name, member in vars(cls).items():
                if inspect.isfunction(member):
                    docs.append((f"{info.name}.{name}.{member_name}", inspect.getdoc(member) or ""))
    scopes: list[tuple[str, str]] = []
    for owner, doc in docs:
        for paragraph in doc.split("\n\n"):
            text = " ".join(paragraph.split())
            if text.startswith("*Ambiguous"):
                scopes.append((owner, text))
                continue
            for sentence in re.split(r"(?<=[.:])\s+(?=[A-Z*`])", text):
                if _AMBIGUOUS in sentence:
                    scopes.append((owner, sentence))
    return scopes


def test_ambiguous_object_names_the_readme_error() -> None:
    from pathlib import Path

    readme = (Path(__file__).resolve().parents[3] / "docs" / "archetypes" / "README.md").read_text()
    assert (
        "Both fail with the no-acknowledgement error, naming the object, in every family"
        in " ".join(readme.split())
    )
    scopes = _ambiguous_object_scopes()
    named: list[str] = []
    for owner, scope in scopes:
        for clause in scope.split(";"):
            verbs = list(_RAISES.finditer(clause))
            ends = [v.start() for v in verbs[1:]] + [len(clause)] * bool(verbs)
            for verb, end in zip(verbs, ends, strict=True):
                # the error a raise names is the first one written after its verb
                tail = clause[verb.end() : end]
                found = [
                    (tail.index(e), e)
                    for e in (*_OTHER_ERRORS, "no-acknowledgement error")
                    if e in tail
                ]
                if not found:
                    continue
                error = min(found)[1]
                assert error == "no-acknowledgement error", (owner, clause)
                named.append(owner)
    # positive controls: the walk finds the citing docstrings, and the ones that name the error
    assert len(scopes) >= 15, scopes
    for owner in (
        "testprotocols.appliance_vlans.ApplianceVlans",
        "testprotocols.appliance_vlans.ApplianceVlans.list_vlans",
        "testprotocols.appliance_vlans.ApplianceVlans.get_vlan",
        "testprotocols.models.sdwan_appliance.UplinkStatus",
        "testprotocols.wan_uplinks.WanUplinks.get_uplinks",
        "testprotocols.models.sdwan_appliance.VpnPeerStatus",
    ):
        assert owner in named, (owner, named)


# A removal by key removes every object held under the key (the maintainer's decision of
# 2026-12-10); "Nothing picked" keeps refusing every other selector two held objects answer to.
def test_removal_by_key_removes_every_object_held_under_the_key() -> None:
    from pathlib import Path

    from testprotocols.appliance_vlans import ApplianceVlans
    from testprotocols.ip_routing import IpRouting
    from testprotocols.link_aggregation import LinkAggregation
    from testprotocols.static_routes import StaticRoutes

    readme = " ".join(
        (Path(__file__).resolve().parents[3] / "docs" / "archetypes" / "README.md")
        .read_text()
        .split()
    )
    for fragment in (
        "Where two or more held objects answer to the key itself, the removal removes every one"
        " of them; nothing is picked, since the caller asked for the key to be gone. One removal"
        " can therefore remove several device objects.",
        "It applies to the key alone: a name that is not the key (a description, a label) is a"
        " selector, and a removal by such a name that two held objects answer to stays under"
        ' "Nothing picked", refused per value and nothing removed.',
        "A removal by key that removes some of the objects and not all (one is referenced"
        " elsewhere and is not removed, or the device rejects a step) raises naming the step"
        ' ("Write outcome"); the driver puts nothing back',
        'A selector two held objects answer to is refused (proposal question 12, "Identity"),'
        " except by a removal by key, which removes every object held under the key and so"
        " picks none",
    ):
        assert fragment in readme, fragment
    pointer = (
        '(``docs/archetypes/README.md``, "Where two or more held objects answer to the key itself")'
    )
    for member, fragment in (
        (
            IpRouting.delete_route,
            "the call is sent and removes every route held under the key, so one call can remove"
            " several routes",
        ),
        (
            ApplianceVlans.delete_vlan,
            "Where the device holds *vlan_id* on two or more parent interfaces, the call is sent"
            " and removes every VLAN held under the id, so one call can remove several device"
            " objects",
        ),
        (
            LinkAggregation.remove_group,
            "Where *name* is the family's identifier of the group, its key, the call removes every"
            " group held under it, so one call can remove several groups",
        ),
    ):
        doc = _doc(member)
        assert fragment in doc, fragment
        assert pointer in doc, member
        assert "NotSupportedError``, naming them" not in doc
    assert "``delete_vlan`` removes every VLAN held under the id" in _doc(ApplianceVlans)
    assert (
        "``remove_group`` by the group's key removes every group held under it; by a *name* that"
        " is not the key, it is such a selector." in _doc(LinkAggregation)
    )
    # a name that is not the key stays under "Nothing picked"
    assert (
        "Where *name* is the group's description or other text that is not the key and two or"
        " more groups answer to it, the call is refused per value (``NotSupportedError``, naming"
        ' the groups), nothing removed ("Nothing picked"): a description is a selector, not a'
        " key." in _doc(LinkAggregation.remove_group)
    )
    # control: the member that already said so still does (by the key since P2 of the
    # reversible-writes proposal)
    assert (
        "Where two or more held entries answer to the key (a family whose own key is a number it"
        " assigns), the call removes every one"
    ) in _doc(StaticRoutes.remove_static_route)
