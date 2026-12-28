"""Pins of the probe, gateway-group, OSPF and ``vrf`` changes of 2026-12-27.

``docs/proposals/2026-12-27-probes-and-routes-shown.md`` P1;
``docs/proposals/2026-12-27-lan-and-routing-records.md`` P1, P6 and P7;
``docs/proposals/2026-12-27-every-rule-shown.md`` P1 (the texts on ``vrf``).
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect

import pytest
from _helpers import assert_str_value
from testprotocols.gateway_redundancy import GatewayRedundancy
from testprotocols.models.networking import IpFamily
from testprotocols.models.router import (
    EchoCount,
    ProbeConfig,
    ProbeKey,
)
from testprotocols.models.sdwan_appliance import BgpConfig, BgpNeighborRange
from testprotocols.models.switch_routing import (
    GlbpBalancing,
    GlbpSettings,
    OspfConfig,
    OspfProcess,
    RedundancyGroup,
    RedundancyKind,
    RedundancyRole,
)
from testprotocols.models.wan_edge import RouteEntry
from testprotocols.network_probe import NetworkProbe
from testprotocols.ospf import Ospf
from testprotocols.reachability_probe import ReachabilityProbe

MISSING = dataclasses.MISSING
EMPTY = inspect.Parameter.empty


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _fields(cls: type) -> list[tuple[str, object, object, bool]]:
    assert dataclasses.is_dataclass(cls)
    return [(f.name, f.type, f.default, bool(f.kw_only)) for f in dataclasses.fields(cls)]


def _params(member: object) -> list[tuple[str, str, object, object]]:
    assert callable(member)
    parameters = list(inspect.signature(member).parameters.values())[1:]
    return [(p.name, p.kind.name, p.annotation, p.default) for p in parameters]


# --- probes-and-routes-shown P1: every probe, by the device's own key ---


def test_probe_config_shape() -> None:
    fields = _fields(ProbeConfig)
    assert fields[0] == ("name", "str | None", MISSING, False)
    assert fields[1] == ("target", "str", MISSING, False)
    assert fields[-4:] == [
        ("owner", "str | None", None, True),
        ("probe_id", "str | None", None, True),
        ("source_interface", "str | None", None, True),
        ("echo_count", "int | EchoCount | None", None, True),
    ]
    probe = ProbeConfig(None, "192.0.2.1", probe_id="10", echo_count=EchoCount.UNSTATED)
    assert (probe.name, probe.owner, probe.probe_id) == (None, None, "10")


def test_echo_count_is_a_plain_enum() -> None:
    assert [(m.name, m.value) for m in EchoCount] == [("UNSTATED", "unstated")]
    assert not issubclass(EchoCount, (str, int))
    unstated: object = EchoCount.UNSTATED
    assert unstated != "unstated"


def test_probe_key_shape() -> None:
    assert _fields(ProbeKey) == [
        ("name", "str | None", MISSING, True),
        ("owner", "str | None", MISSING, True),
        ("probe_id", "str | None", MISSING, True),
    ]
    key = ProbeKey(name="wan-check", owner="noc", probe_id=None)
    assert {key} == {dataclasses.replace(key)}
    with pytest.raises(dataclasses.FrozenInstanceError):
        key.name = "other"  # type: ignore[misc]  # frozen is what is under test


@pytest.mark.parametrize(
    ("member", "returned"),
    [
        (ReachabilityProbe.get_probe, "ProbeConfig"),
        (ReachabilityProbe.remove_probe, "None"),
        (ReachabilityProbe.get_probe_state, "ProbeState"),
    ],
)
def test_probe_members_select_by_the_key(member: object, returned: str) -> None:
    assert _params(member) == [
        ("name", "POSITIONAL_OR_KEYWORD", "str | None", None),
        ("owner", "KEYWORD_ONLY", "str | None", None),
        ("probe_id", "KEYWORD_ONLY", "str | None", None),
    ]
    assert callable(member)
    assert inspect.signature(member).return_annotation == returned
    assert "Raises ``KeyError`` where no probe answers." in _doc(member)


def test_list_probes_returns_keys() -> None:
    signature = inspect.signature(ReachabilityProbe.list_probes)
    assert list(signature.parameters) == ["self"]
    assert signature.return_annotation == "list[ProbeKey]"
    assert "GAPS.md" not in _doc(ReachabilityProbe.list_probes)


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        (
            ProbeConfig,
            "On a family that names its probes the key is ``(owner, name)``. On a family that"
            " numbers them the key is ``probe_id``, and ``name`` is a label.",
        ),
        (ProbeConfig, "``name`` is ``None`` where the device holds no name for the probe."),
        (
            ProbeConfig,
            "``None``: no owner other than the driver's is part of the key. It does not say who"
            " made the probe. The driver's docstring names its own owner; that name as a value is"
            " refused per value, the message pointing to ``None``. A family without such a part"
            " refuses every other value than ``None``.",
        ),
        (
            ProbeConfig,
            'A free text that the device calls "owner" is not this field, and the driver\'s'
            " docstring says that it is not reported.",
        ),
        (
            ProbeConfig,
            "``None`` where the name is the key. A family without one refuses any other value.",
        ),
        (
            ProbeConfig,
            "``None``: the probe names none, on a read and on a write. It is not the egress"
            " interface that ``set_probe`` derives from the route to the target; that one is not"
            " read here.",
        ),
        (
            ProbeConfig,
            "A family whose probe holds either ``source`` or ``source_interface``, but not both at"
            " once, refuses both together.",
        ),
        (
            ProbeConfig,
            "A read gives the number held, or the default the family's documentation states;"
            " ``EchoCount.UNSTATED`` where the probe holds none and the documentation states no"
            " default; ``None`` only where the family, or the probe's type, has no such setting.",
        ),
        (
            ProbeConfig,
            "``None`` on a write makes no statement: a held probe keeps its number, and a new one"
            " gets the number the driver's docstring names. ``UNSTATED`` on a write leaves the"
            " probe without a number of its own, a held one included; a family whose read never"
            " gives it refuses it per value. A family without the setting refuses both.",
        ),
        (
            ProbeConfig,
            "An *owner*, *probe_id* or *source_interface* that is empty, blank or contains a line"
            " break, an *owner* without a *name*, and an *echo_count* below 1 are caller errors"
            " (``ValueError``).",
        ),
        (
            EchoCount,
            "``UNSTATED``: the probe holds no number, and the family's documentation states no"
            " default. In a request it is that same state, no number of its own: the driver writes"
            " none and removes a held one. It never says that the caller cannot tell.",
        ),
        (
            ProbeKey,
            "``probe_id`` is ``None``, never a copy of the name, where the name is the key: select"
            " by ``probe_id`` where it is given, else by ``name`` and ``owner``.",
        ),
        (
            importlib.import_module("testprotocols.reachability_probe"),
            "Exactly one of ``name`` and ``probe_id`` is given, and ``owner`` only with ``name``"
            " (``ValueError`` otherwise). No probe answers: ``KeyError``. Two or more probes hold"
            " the name as a label: refused per value, naming their identifiers, and nothing is"
            " changed.",
        ),
        (
            importlib.import_module("testprotocols.reachability_probe"),
            "by which a feature other than a static route follows a probe, but for the object a"
            " route's binding needs (``StaticRoute.probe``),",
        ),
        (
            ReachabilityProbe.list_probes,
            "Return the key of every ICMP-echo probe the device holds, whoever made it, with or"
            " without a name, running or not; ``[]`` = none. The listing does not raise because a"
            " probe holds something ``ProbeConfig`` cannot state: ``get_probe`` of that probe"
            " raises, naming it. It raises only where a probe's key cannot be stated, or where the"
            " driver cannot tell whether an entry is an ICMP-echo probe.",
        ),
        (
            ReachabilityProbe.get_probe,
            "A schedule ``ProbeSchedule`` cannot state makes the read raise the no-acknowledgement"
            " error, naming the probe: a start after a delay, a start at a random moment, an end"
            " given as a time or as a delay, and any other form of start or end the driver does"
            " not recognise. It is never read as the nearest value.",
        ),
        (
            ReachabilityProbe.set_probe,
            "With a ``name``, the probe of that name (and ``owner``) is changed, or created where"
            " there is none.",
        ),
        (
            ReachabilityProbe.set_probe,
            "``probe_id`` is good until the next write of that probe. Where a route or a tracking"
            " object names the held probe by its number, the write keeps the number, or is refused"
            " per value, naming what refers to the probe: no write leaves a route bound to a"
            " number that no probe holds.",
        ),
        (
            ReachabilityProbe.set_probe,
            "So ``probe_id`` beside a ``name`` makes no statement, unless two or more probes hold"
            " the label. It then says which one; where it is ``None`` or names none of them, the"
            " call is refused per value, naming their identifiers.",
        ),
        (
            ReachabilityProbe.set_probe,
            "With ``name=None``, ``probe_id`` is required (``ValueError``) and names a held probe"
            " without a label, which stays without one and keeps its number. No such probe:"
            " ``KeyError``. The probe has a label: refused per value. A probe without a label is"
            " never created, so a removed one can be written back only with a name.",
        ),
        (
            ReachabilityProbe.set_probe,
            "No other probe is changed or removed, not even one that looks like the rest of a"
            " write that was cut off. Such a rest is listed, and ``remove_probe`` takes it away."
            " Writing back exactly what is held sends nothing, also where no tracking object"
            " follows the probe.",
        ),
    ],
)
def test_probe_docstrings(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)


def test_probe_texts_that_are_gone() -> None:
    config = _doc(ProbeConfig)
    assert "*name* is the key" not in config
    assert "Neither field is part of the key" not in config
    module = _doc(importlib.import_module("testprotocols.reachability_probe"))
    assert "keyed by name" not in module
    assert "the driver allocates the number" not in _doc(ReachabilityProbe.set_probe)


# --- lan-and-routing-records P1: the kind and the address family are part of the key ---


def test_redundancy_kind_and_glbp_balancing_values() -> None:
    assert [m.name for m in RedundancyKind] == [
        "VRRP",
        "HSRP",
        "GLBP",
        "WARM_SPARE",
        "ANYCAST_GATEWAY",
    ]
    assert [m.name for m in GlbpBalancing] == ["ROUND_ROBIN", "HOST_DEPENDENT", "WEIGHTED", "OFF"]
    for member in (*RedundancyKind, *GlbpBalancing):
        assert_str_value(member, member.name.lower())


def test_glbp_settings_shape() -> None:
    assert _fields(GlbpSettings) == [
        ("balancing", "GlbpBalancing | None", MISSING, True),
        ("weighting", "int | None", MISSING, True),
        ("weighting_lower", "int | None", MISSING, True),
        ("weighting_upper", "int | None", MISSING, True),
    ]
    settings = GlbpSettings(
        balancing=None, weighting=None, weighting_lower=None, weighting_upper=None
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        settings.weighting = 1  # type: ignore[misc]  # frozen is what is under test


def test_redundancy_group_shape() -> None:
    assert _fields(RedundancyGroup)[-3:] == [
        ("kind", "RedundancyKind", MISSING, True),
        ("family", "IpFamily", IpFamily.V4, True),
        ("glbp", "GlbpSettings | None", None, True),
    ]
    with pytest.raises(TypeError, match="kind"):
        RedundancyGroup(  # type: ignore[call-arg]  # a construction without kind
            1,
            "192.0.2.1",
            RedundancyRole.PRIMARY,
            "Vlan10",
            secondary_virtual_ips=(),
            priority=None,
            preempt=None,
        )


def test_gateway_redundancy_members_take_the_whole_key() -> None:
    signature = inspect.signature(GatewayRedundancy.get_group)
    assert signature.return_annotation == "RedundancyGroup"
    assert _params(GatewayRedundancy.get_group) == [
        ("group_id", "POSITIONAL_OR_KEYWORD", "int", EMPTY),
        ("interface", "POSITIONAL_OR_KEYWORD", "str | None", ...),
        ("kind", "KEYWORD_ONLY", "RedundancyKind", ...),
        ("family", "KEYWORD_ONLY", "IpFamily", IpFamily.V4),
    ]
    for member in (GatewayRedundancy.get_group_status, GatewayRedundancy.remove_group):
        assert _params(member) == [
            ("group_id", "POSITIONAL_OR_KEYWORD", "int", EMPTY),
            ("interface", "POSITIONAL_OR_KEYWORD", "str | None", EMPTY),
            ("kind", "KEYWORD_ONLY", "RedundancyKind", EMPTY),
            ("family", "KEYWORD_ONLY", "IpFamily", EMPTY),
        ]


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        (RedundancyGroup, "The key is ``(interface, group_id, kind, family)``."),
        (
            RedundancyGroup,
            "An address of the other family in *virtual_ip* or *secondary_virtual_ips* is"
            " malformed (``ValueError``). So are a GLBP group without *glbp*, a group of another"
            " kind with it, and a threshold without *weighting*.",
        ),
        (
            RedundancyGroup,
            "An anycast gateway has no number of its own: *group_id* is the VLAN id of its"
            " interface, on every family. A write with another number is a caller error"
            " (``ValueError``), raised before any request. On an interface without a VLAN id a"
            " write is refused per value, and a read that finds one raises the no-acknowledgement"
            " error naming the interface, since a number would be made up.",
        ),
        (
            RedundancyKind,
            "``GLBP``: one member, the active gateway, answers for the virtual address. It assigns"
            " a virtual MAC address to each member that forwards and gives hosts different ones,"
            " so several members carry traffic at once. *role*, *priority* and *preempt* are this"
            " member's settings for the election of the active gateway, not its settings as a"
            " forwarder.",
        ),
        (
            RedundancyKind,
            "``STANDBY`` or ``INIT`` never says that this member forwards nothing.",
        ),
        (
            GlbpSettings,
            "On a write, ``None`` over a configured value removes it where a cited page shows that"
            " form, and is refused per value elsewhere, as for ``RedundancyGroup.preempt``. For"
            " *balancing*, ``None`` (nothing configured, the default method) and"
            " ``GlbpBalancing.OFF`` are two states.",
        ),
        (
            GlbpSettings,
            "tracked objects, timers and authentication are not reported; the driver's docstring"
            " names them, and a write keeps them as held. A group that learns its virtual address"
            " from another member holds none.",
        ),
        (GatewayRedundancy, "A kind the family lacks is refused per value."),
        (
            GatewayRedundancy,
            "A driver that does not cover the IPv6 groups refuses ``IpFamily.V6`` per value, leaves"
            " those groups out of ``list_groups``, keeps them as held on every write, and says so.",
        ),
        (
            GatewayRedundancy.list_groups,
            "A group of a protocol that no ``RedundancyKind`` names raises, naming the group.",
        ),
        (
            GatewayRedundancy.get_group,
            "Deprecated: omitting *kind*. It becomes required together with *interface*, at the"
            " same removal. Until then an omitted *kind* selects the one group that has the other"
            " parts of the key, and the driver warns as for *interface*. Where groups of two kinds"
            " have them, the call is refused per value (``NotSupportedError``), naming both.",
        ),
        (
            GatewayRedundancy.set_group,
            "leaves a group of that id on another interface, of another kind or of the other"
            " address family alone",
        ),
        (
            GatewayRedundancy.set_group,
            "On a new one the virtual address goes last, since the group runs as soon as it has"
            " one.",
        ),
        (
            GatewayRedundancy.remove_group,
            "takes its virtual addresses first, so that the group stops, then its other settings.",
        ),
        (
            GatewayRedundancy.remove_group,
            "It is refused only where the family cannot remove the object, or where the result"
            " would not read back.",
        ),
    ],
)
def test_gateway_redundancy_docstrings(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)


def test_a_kind_without_a_removal_form_is_not_created() -> None:
    for member in (GatewayRedundancy.set_group, GatewayRedundancy.remove_group):
        assert (
            "Where no cited page shows how a group of one kind is removed, ``remove_group`` refuses"
            " that kind and ``set_group`` refuses to create one, per value. Both lift together."
        ) in _doc(member)


def test_gateway_redundancy_texts_that_are_gone() -> None:
    assert "GAPS.md" not in _doc(GatewayRedundancy.list_groups)
    assert "covers the IPv4 groups" not in _doc(GatewayRedundancy)
    assert "An IPv6 address in" not in _doc(RedundancyGroup)


# --- lan-and-routing-records P6: an interface whose OSPF area the configuration does not tell ---


def test_ospf_config_unplaced_interfaces() -> None:
    assert _fields(OspfConfig)[-1] == ("unplaced_interfaces", "tuple[str, ...] | None", None, True)
    assert OspfConfig(True, "192.0.2.1").unplaced_interfaces is None


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        (
            OspfConfig,
            "*unplaced_interfaces* names the interfaces of the routing instance for which the"
            " configuration does not tell whether the process runs on them",
        ),
        (
            OspfConfig,
            "An interface with an area of its own is in *interfaces*, and so is one that a"
            " statement for every address covers. ``()``: there is none, also where the process"
            " holds no network statement. It is a finding, not a setting. A read always gives a"
            " tuple. On a write, ``None`` makes no statement, and the value the read gives changes"
            " nothing. Any other value is refused per value (``NotSupportedError``).",
        ),
        (
            Ospf.get_ospf_config,
            "named in ``OspfConfig.unplaced_interfaces``; the read does not raise for such an"
            " interface.",
        ),
        (
            Ospf.set_ospf_config,
            "A write that adds or removes a network statement is sent, also while an interface is"
            " unplaced: that interface may join or leave OSPF with it."
            " ``OspfConfig.unplaced_interfaces`` names it before and after the write.",
        ),
    ],
)
def test_unplaced_interfaces_docstrings(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)


def test_get_ospf_config_leaves_nothing_out() -> None:
    assert "GAPS.md" not in _doc(Ospf.get_ospf_config)


# --- lan-and-routing-records P7: a process only another device can run ---


def test_list_ospf_processes_is_about_the_managed_device() -> None:
    assert (
        "Where one management interface serves several devices, the list holds the processes of"
        " the device the driver manages. A process that only another device can run is that"
        " device's and is not listed."
    ) in _doc(Ospf.list_ospf_processes)


# --- every-rule-shown P1: one meaning of ``vrf`` ---


@pytest.mark.parametrize(
    "owner", [Ospf, OspfProcess, ProbeConfig, RouteEntry, NetworkProbe.icmp_can_reach]
)
def test_one_meaning_of_vrf(owner: object) -> None:
    doc = _doc(owner)
    assert (
        "the instance the driver works in by default, which its docstring names; it has no other"
        ' name here (``docs/archetypes/README.md``, "One meaning of ``vrf``").'
    ) in doc
    assert "main table" not in doc


def test_the_role_of_an_anycast_gateway() -> None:
    doc = _doc(RedundancyRole)
    assert (
        "it is the one role of an ``RedundancyKind.ANYCAST_GATEWAY`` group, and of no other kind."
    ) in doc
    assert "candidate" not in doc
    assert "its *priority* is ``None`` and no number stands behind its role" in _doc(
        RedundancyGroup
    )
    bgp = _doc(BgpConfig)
    assert (
        "``BgpNeighbor.remote_as``, ``enabled`` and ``ipv4_unicast`` of each neighbour of the group"
        " that holds no such setting of its own" in bgp
    )
    assert (
        "A neighbour the request states ends with the values stated for it: where the group's new"
        " value is another, the neighbour's is written as its own setting, or refused per value,"
        " naming the neighbour, where the family has no form for it." in bgp
    )
    assert "mean what they mean on ``BgpNeighbor``" in _doc(BgpNeighborRange)
