"""Unambiguous members (proposal 2026-12-05, P1 to P11)."""

from __future__ import annotations

import dataclasses
import inspect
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
    assert "it limits no traffic" in doc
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
    assert read.return_annotation == "dict[str, UplinkCapacity]"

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
        "One device setting has one writer",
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
    assert "A family whose declaration is shown to cap traffic implements this pair" in limit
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
        "no role is known: the family publishes none, or the driver does not recognise the word",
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
