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
    assert [m.value for m in BgpSetting] == [
        "remote_as",
        "enabled",
        "ipv4_unicast",
        "password",
        "description",
    ]


def test_the_new_names_are_exported() -> None:
    for name in ("BgpPeerGroup", "BgpSetting", "PeerAs", "PeerGroupKey", "PeerGroupKind"):
        assert name in models.__all__


def test_a_group_holds_nothing_unless_stated() -> None:
    group = BgpPeerGroup(key=_KEY)
    assert (group.remote_as, group.accepted_as, group.enabled, group.ipv4_unicast) == (None,) * 4
    assert (group.follows, group.interfaces) == ((), ())
    assert BgpPeerGroup.__dataclass_params__.frozen  # type: ignore[attr-defined]  # not in the stubs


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


def test_a_neighbour_s_settings_are_written_as_stated() -> None:
    doc = _doc(BgpNeighbor)
    for sentence in (
        "a value becomes the neighbour's own, also where its group holds the same, and ``None``"
        " takes the neighbour's own away, so that it follows its group again.",
        "The value the read gives changes nothing.",
        "Refused per value, naming the setting: a value the neighbour could not hold as its own;"
        " ``None`` for a held setting where no documented form takes it away",
        "``None`` in *remote_as* where the device cannot hold the neighbour without a number",
        "A family without such a setting reads ``None``.",
    ):
        assert sentence in doc


def test_on_and_off_of_a_neighbour_in_no_group_may_read_none() -> None:
    doc = _doc(BgpNeighbor)
    for sentence in (
        "There ``True`` on a neighbour that is in no group is accepted, since nothing above it can"
        ' switch it off: its own "off" is taken away, and ``None`` reads back.',
        "In a group ``True`` is refused per value, and ``None`` is the way to follow the group.",
        'on a family that stores only the "on": ``False`` on a neighbour that is in no group is'
        " accepted where the exchange is off without a statement",
        'It is refused per value where no documented form takes a held "on" away, where the'
        " exchange would still run, and in a group.",
    ):
        assert sentence in doc


def test_a_neighbour_moves_only_where_the_request_says_so() -> None:
    doc = _doc(BgpNeighbor)
    for sentence in (
        "In *groups*, ``None`` and the held value make no statement. Another value moves the"
        " neighbour: into the groups stated, ``()`` out of every one.",
        "``()`` is refused per value where the family requires a group, and so are more groups"
        " than the family allows.",
        "where it cannot, the move is refused per value.",
        "or, where the family requires one, in the group the driver's docstring names",
    ):
        assert sentence in doc


def test_the_mark_makes_no_statement_on_a_write() -> None:
    doc = _doc(BgpNeighbor)
    assert "On a write it makes no statement." in doc
    assert (
        "``None`` sends the documented form that takes the neighbour's own away, and is refused"
        " per value, naming the setting, where there is none." in doc
    )


def test_the_default_of_the_process_is_read_or_refused() -> None:
    doc = _doc(BgpConfig)
    for sentence in (
        "A read gives ``True`` or ``False`` on a family with the setting, also where it stands at"
        " the device's default, and ``None`` on a family without it",
        "On a write, ``None`` makes no statement. A family without the setting refuses a value per"
        " value.",
    ):
        assert sentence in doc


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
