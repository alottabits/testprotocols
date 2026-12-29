"""BGP peer groups, each level by itself.

Proposal: ``docs/proposals/2026-12-28-bgp-peer-groups.md`` (P1 to P3).
"""

from __future__ import annotations

import dataclasses
import inspect
from pathlib import Path

import testprotocols.models as models
from testprotocols.bgp import Bgp
from testprotocols.models.sdwan_appliance import (
    AsRange,
    BgpConfig,
    BgpNeighbor,
    BgpNeighborRange,
    BgpPeerGroup,
    BgpSetting,
    PeerAs,
    PeerGroupKey,
    PeerGroupKind,
)

_ROOT = Path(__file__).resolve().parents[3]
_KEY = PeerGroupKey(kind=PeerGroupKind.GROUP, name="edge")


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _text(path: str) -> str:
    return " ".join((_ROOT / path).read_text().split())


def test_the_enums_are_closed() -> None:
    assert [m.value for m in PeerGroupKind] == ["group", "template"]
    assert [m.value for m in PeerAs] == ["internal", "external"]
    assert [m.value for m in BgpSetting] == ["remote_as", "enabled", "ipv4_unicast"]


def test_the_new_names_are_exported() -> None:
    for name in ("BgpPeerGroup", "BgpSetting", "PeerAs", "PeerGroupKey", "PeerGroupKind"):
        assert name in models.__all__


def test_a_group_holds_nothing_unless_stated() -> None:
    group = BgpPeerGroup(key=_KEY)
    assert (group.remote_as, group.accepted_as, group.enabled, group.ipv4_unicast) == (None,) * 4
    assert (group.follows, group.interfaces) == ((), ())
    assert BgpPeerGroup.__dataclass_params__.frozen  # type: ignore[attr-defined]


def test_an_assigned_number_stands_beside_the_accepted_ones() -> None:
    group = BgpPeerGroup(
        key=_KEY,
        remote_as=65001,
        accepted_as=(AsRange(first=65001, last=65001), AsRange(first=65010, last=65019)),
    )
    assert group.remote_as == 65001
    assert group.accepted_as is not None and len(group.accepted_as) == 2
    assert BgpPeerGroup(key=_KEY, remote_as=PeerAs.INTERNAL).remote_as is PeerAs.INTERNAL


def test_a_group_and_a_template_of_one_name_have_two_keys() -> None:
    assert PeerGroupKey(kind=PeerGroupKind.TEMPLATE, name="edge") != _KEY
    assert len({_KEY, PeerGroupKey(kind=PeerGroupKind.GROUP, name="edge")}) == 1


def test_a_released_neighbour_states_no_switch_and_no_group() -> None:
    neighbour = BgpNeighbor("192.0.2.1", 65001)
    assert (neighbour.enabled, neighbour.ipv4_unicast, neighbour.groups) == (None,) * 3
    assert neighbour.maybe_inherited == ()
    assert BgpNeighbor("192.0.2.1", None).remote_as is None
    assert dataclasses.replace(neighbour, groups=(_KEY,)).groups == (_KEY,)


def test_a_released_configuration_makes_no_statement() -> None:
    config = BgpConfig(True, 65000, [BgpNeighbor("192.0.2.1", 65001)])
    assert config.peer_groups is None
    assert config.ipv4_unicast_default is None


def test_a_range_is_its_groups_and_prefix() -> None:
    held = BgpNeighborRange(prefix="192.0.2.0/24")
    assert held.groups == ()
    assert (held.accepted_as, held.enabled, held.ipv4_unicast) == (None,) * 3
    assert "``(groups, prefix)``" in _doc(BgpNeighborRange)


def test_an_empty_set_means_none_accepted_on_a_range_only() -> None:
    assert "``()``: the range holds a filter that accepts none" in _doc(BgpNeighborRange)
    assert "``()`` is a caller error" in _doc(BgpPeerGroup)


def test_no_field_states_what_applies() -> None:
    assert "No field states what applies in the end" in _doc(BgpNeighbor)
    assert "No field works out what applies in the end" in _doc(Bgp.get_bgp_config)
    assert 'It never means "off".' in _doc(BgpPeerGroup)


def test_the_write_of_groups_is_stated() -> None:
    config = _doc(BgpConfig)
    for sentence in (
        "A tuple states the whole set: a group not held is created, a held one is changed in"
        " place, and one left out is removed.",
        "So no removal deletes a neighbour the request keeps.",
        "a key the device does not hold is a ``KeyError``",
    ):
        assert sentence in config
    write = _doc(Bgp.set_bgp_config)
    assert "Its peer groups go with it." in write
    assert (
        "*peer_groups* in a record holds every group a neighbour of that instance can be" in write
    )


def test_the_rules_name_the_exceptions() -> None:
    rules = _text("docs/archetypes/README.md")
    for sentence in (
        "Excepted are `BgpNeighbor`, `BgpNeighborRange` and `BgpPeerGroup`",
        "On a family that has no BGP neighbour without a peer group",
        "`True` on a neighbour in no group reads back as `None`",
        'and `ipv4_unicast=False` where it stores only the "on"',
        "the removal of a peer group that a neighbour, a range or a group of another instance",
    ):
        assert sentence in rules
