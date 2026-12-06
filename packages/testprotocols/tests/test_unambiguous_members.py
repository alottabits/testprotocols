"""Unambiguous members (proposal 2026-12-05, P1 to P11)."""

from __future__ import annotations

import dataclasses
import inspect
from typing import Any

import pytest
from _helpers import protocol_attrs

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
    tuples = _doc(TrafficShaping.get_uplink_bandwidth)  # type: ignore[deprecated]  # the released member under test
    assert "the fields of ``get_uplink_limits()``" in tuples
