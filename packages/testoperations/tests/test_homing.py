"""Tests for testoperations.homing — VLAN-repositioning homing over sdwan_appliance protocols."""

from __future__ import annotations

import dataclasses
import warnings
from collections.abc import Callable, Iterable
from typing import override
from unittest.mock import MagicMock

import pytest
from testoperations import homing
from testoperations._refusal import NotSupportedError as OperationRefusal
from testoperations.homing import (
    HomeAssignment,
    HomeDetails,
    HomeVerification,
    home_client,
    realize,
    set_subnet_advertised,
    verify_home,
)
from testprotocols.models.sdwan_appliance import (
    SiteToSiteVpnConfig,
    VlanConfig,
    VpnHub,
    VpnPeerKind,
    VpnPeerState,
    VpnPeerStatus,
    VpnRole,
    VpnSubnet,
)


def _vlan() -> VlanConfig:
    return VlanConfig(
        vlan_id=2639,
        name="qoe-site-c",
        subnet="10.1.30.0/24",
        appliance_ip="10.1.30.1",
    )


def _note(order: list[str], label: str) -> Callable[..., None]:
    """A mock side_effect that records *label* in *order* and ignores its args.

    Ordering is the assertion these tests make, so the arguments themselves do
    not matter — but a bare lambda leaves its parameter untyped.
    """

    def _record(*_args: object, **_kw: object) -> None:
        order.append(label)

    return _record


def _vpn_mock(subnets: Iterable[VpnSubnet] | None = None) -> MagicMock:
    vpn = MagicMock()
    vpn.get_vpn_config.return_value = SiteToSiteVpnConfig(
        role=VpnRole.SPOKE, hubs=[], subnets=list(subnets or [])
    )
    return vpn


def test_home_client_defines_and_advertises_on_target() -> None:
    vlan = _vlan()
    target_lan = MagicMock()
    target_vpn = _vpn_mock()

    home_client(vlan, target_lan, target_vpn)

    target_lan.set_vlan.assert_called_once_with(vlan)
    new_cfg = target_vpn.set_vpn_config.call_args.args[0]
    assert any(s.subnet == "10.1.30.0/24" and s.advertise for s in new_cfg.subnets)


def test_home_client_withdraws_from_previous_before_defining() -> None:
    vlan = _vlan()
    order: list[str] = []
    target_lan = MagicMock()
    target_lan.set_vlan.side_effect = _note(order, "define")
    target_vpn = _vpn_mock()
    target_vpn.set_vpn_config.side_effect = _note(order, "vpn-advertise")
    previous_lan = MagicMock()
    previous_lan.get_vlan.return_value = vlan  # present on previous
    previous_lan.delete_vlan.side_effect = _note(order, "withdraw")
    previous_vpn = _vpn_mock([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])
    previous_vpn.set_vpn_config.side_effect = _note(order, "vpn-withdraw")

    home_client(vlan, target_lan, target_vpn, previous_lan=previous_lan, previous_vpn=previous_vpn)

    previous_lan.delete_vlan.assert_called_once_with(2639)
    # addendum P3: the advertisement is withdrawn with the entry kept, its flag off
    prev_cfg = previous_vpn.set_vpn_config.call_args.args[0]
    assert prev_cfg.subnets == [VpnSubnet(subnet="10.1.30.0/24", advertise=False)]
    # withdraw-before-delete on the previous appliance, then define and advertise on the target
    assert order == ["vpn-withdraw", "withdraw", "define", "vpn-advertise"]


def test_home_client_skips_withdraw_when_vlan_absent_on_previous() -> None:
    vlan = _vlan()
    target_lan = MagicMock()
    target_vpn = _vpn_mock()
    previous_lan = MagicMock()
    previous_lan.get_vlan.side_effect = KeyError(2639)  # not present
    previous_vpn = _vpn_mock()

    home_client(vlan, target_lan, target_vpn, previous_lan=previous_lan, previous_vpn=previous_vpn)

    previous_lan.delete_vlan.assert_not_called()


def test_verify_home_all_true_when_defined_advertised_and_peers_reachable() -> None:
    vlan = _vlan()
    target_lan = MagicMock()
    target_lan.get_vlan.return_value = vlan
    target_vpn = _vpn_mock([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])
    target_vpn.get_vpn_peers.return_value = [
        VpnPeerStatus(name="site-b", state=VpnPeerState.REACHABLE),
        VpnPeerStatus(name="site-a", state=VpnPeerState.REACHABLE),
    ]

    v = verify_home(vlan, target_lan, target_vpn)

    assert v == HomeVerification(
        vlan_defined=True,
        subnet_advertised=True,
        peers_reachable=True,
        details=HomeDetails(
            defined_subnet="10.1.30.0/24",
            defined_gateway="10.1.30.1",
            peer_states={"site-b": VpnPeerState.REACHABLE, "site-a": VpnPeerState.REACHABLE},
            peers=tuple(target_vpn.get_vpn_peers.return_value),
        ),
    )


def test_verify_home_false_when_vlan_absent() -> None:
    vlan = _vlan()
    target_lan = MagicMock()
    target_lan.get_vlan.side_effect = KeyError(2639)
    target_vpn = _vpn_mock()
    target_vpn.get_vpn_peers.return_value = []

    v = verify_home(vlan, target_lan, target_vpn)

    assert (v.vlan_defined, v.subnet_advertised, v.peers_reachable) == (False, False, False)
    assert v.details == HomeDetails(defined_subnet=None, defined_gateway=None, peer_states={})


def test_verify_home_peers_reachable_false_when_any_unreachable() -> None:
    vlan = _vlan()
    target_lan = MagicMock()
    target_lan.get_vlan.return_value = vlan
    target_vpn = _vpn_mock([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])
    target_vpn.get_vpn_peers.return_value = [
        VpnPeerStatus(name="site-b", state=VpnPeerState.REACHABLE),
        VpnPeerStatus(name="site-a", state=VpnPeerState.UNREACHABLE),
    ]

    v = verify_home(vlan, target_lan, target_vpn)
    assert v.peers_reachable is False


def test_verify_home_released_dict_reads_through_the_record_with_a_warning() -> None:
    vlan = _vlan()
    target_lan = MagicMock()
    target_lan.get_vlan.return_value = vlan
    target_vpn = _vpn_mock([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])
    target_vpn.get_vpn_peers.return_value = [
        VpnPeerStatus(name="site-b", state=VpnPeerState.REACHABLE)
    ]
    v = verify_home(vlan, target_lan, target_vpn)

    released = {
        "vlan_defined": True,
        "subnet_advertised": True,
        "peers_reachable": True,
        "details": {
            "defined_subnet": "10.1.30.0/24",
            "defined_gateway": "10.1.30.1",
            "peer_states": {"site-b": "reachable"},
        },
    }
    with pytest.warns(DeprecationWarning, match="as_dict"):
        assert v.as_dict() == released
    with pytest.warns(DeprecationWarning, match="indexing"):
        assert v["vlan_defined"] is True
        assert v["details"] == released["details"]
    with pytest.warns(DeprecationWarning):
        assert v == released


# ------------------------------------------------- verify_home: the records as read (P6)


def _verify(peers: list[VpnPeerStatus]) -> HomeVerification:
    vlan = _vlan()
    target_lan = MagicMock()
    target_lan.get_vlan.return_value = vlan
    target_vpn = _vpn_mock([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])
    target_vpn.get_vpn_peers.return_value = peers
    return verify_home(vlan, target_lan, target_vpn)


def _differing() -> list[VpnPeerStatus]:
    """``hub-a`` on two uplinks with different states; ``hub-b`` on one, reachable."""
    return [
        VpnPeerStatus(name="hub-a", state=VpnPeerState.REACHABLE, uplink="wan1"),
        VpnPeerStatus(name="hub-b", state=VpnPeerState.REACHABLE, uplink="wan1"),
        VpnPeerStatus(name="hub-a", state=VpnPeerState.UNREACHABLE, uplink="wan2"),
    ]


def test_verify_home_keeps_every_record_as_read() -> None:
    records = [
        VpnPeerStatus(name="hub-a", state=VpnPeerState.REACHABLE, uplink="wan1"),
        VpnPeerStatus(name="hub-a", state=VpnPeerState.REACHABLE, uplink="wan2"),
        VpnPeerStatus(name="hub-b", state=VpnPeerState.REACHABLE, uplink="wan1"),
    ]

    details = _verify(records).details

    assert isinstance(details.peers, tuple)
    assert len(details.peers) == 3
    assert all(got is read for got, read in zip(details.peers, records, strict=True))


def test_peer_states_holds_the_state_a_names_records_share() -> None:
    records = [
        VpnPeerStatus(name="hub-a", state=VpnPeerState.UNREACHABLE, uplink="wan1"),
        VpnPeerStatus(name="hub-a", state=VpnPeerState.UNREACHABLE, uplink="wan2"),
        VpnPeerStatus(name="hub-b", state=VpnPeerState.REACHABLE, uplink="wan1"),
    ]

    details = _verify(records).details

    assert details.peer_states == {
        "hub-a": VpnPeerState.UNREACHABLE,
        "hub-b": VpnPeerState.REACHABLE,
    }


def test_peer_states_leaves_out_a_name_whose_records_differ() -> None:
    details = _verify(_differing()).details

    assert "hub-b" in details.peer_states  # positive control
    assert details.peer_states["hub-b"] is VpnPeerState.REACHABLE
    assert "hub-a" not in details.peer_states
    assert VpnPeerState.UNKNOWN not in details.peer_states.values()
    assert dict(details.peer_states) == {"hub-b": VpnPeerState.REACHABLE}


def test_peer_states_keeps_a_name_out_once_later_records_agree() -> None:
    records = [
        VpnPeerStatus(name="hub-a", state=VpnPeerState.REACHABLE, uplink="wan1"),
        VpnPeerStatus(name="hub-a", state=VpnPeerState.UNREACHABLE, uplink="wan2"),
        VpnPeerStatus(name="hub-a", state=VpnPeerState.UNREACHABLE, uplink="wan3"),
        VpnPeerStatus(name="hub-b", state=VpnPeerState.REACHABLE, uplink="wan1"),
    ]

    details = _verify(records).details

    assert details.peer_states == {"hub-b": VpnPeerState.REACHABLE}  # positive control
    assert "hub-a" not in details.peer_states
    assert len(details.peers) == 4


def test_an_unknown_record_makes_peers_reachable_false_and_counts_as_no_state() -> None:
    v = _verify(
        [
            VpnPeerStatus(name="hub-a", state=VpnPeerState.REACHABLE, uplink="wan1"),
            VpnPeerStatus(name="hub-b", state=VpnPeerState.UNKNOWN, uplink="wan1"),
        ]
    )

    assert v.peers_reachable is False
    assert len(v.details.peers) == 2  # positive control: both records are there
    assert not any(p.state is VpnPeerState.UNREACHABLE for p in v.details.peers)


def test_no_overlay_reads_false() -> None:
    v = _verify([])

    assert v.peers_reachable is False
    assert v.details.peers == ()
    assert v.details.peer_states == {}


def test_the_released_details_dict_follows_peer_states() -> None:
    v = _verify(_differing())

    with pytest.warns(DeprecationWarning):
        details = v["details"]

    assert details == {
        "defined_subnet": "10.1.30.0/24",
        "defined_gateway": "10.1.30.1",
        "peer_states": {"hub-b": "reachable"},
    }


def test_reading_peer_states_or_peers_never_warns() -> None:
    v = _verify(_differing())

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert v.details.peer_states == {"hub-b": VpnPeerState.REACHABLE}
        assert len(v.details.peers) == 3


def test_home_details_built_as_released_has_no_peers() -> None:
    assert HomeDetails(None, None, {}) == HomeDetails(None, None, {}, ())
    assert HomeDetails(None, None, {}).peers == ()


def _collapsed(obj: object) -> str:
    doc: str | None = getattr(obj, "__doc__", None)
    return " ".join((doc or "").split())


# ------------------------------- verify_home over site peers (addendum P1, the peer kind)


def _peer(name: str, state: VpnPeerState, kind: VpnPeerKind) -> VpnPeerStatus:
    return VpnPeerStatus(name=name, state=state, uplink="wan1", kind=kind)


def test_a_gateway_record_takes_no_part_in_the_verdict() -> None:
    v = _verify(
        [
            _peer("site-b", VpnPeerState.REACHABLE, VpnPeerKind.SITE),
            _peer("gw-1", VpnPeerState.UNREACHABLE, VpnPeerKind.GATEWAY),
        ]
    )

    assert v.peers_reachable is True
    assert len(v.details.peers) == 2  # every record kept as read, the kind included
    assert v.details.peers[1].kind is VpnPeerKind.GATEWAY


def test_gateway_records_alone_read_false() -> None:
    v = _verify([_peer("gw-1", VpnPeerState.REACHABLE, VpnPeerKind.GATEWAY)])

    assert v.peers_reachable is False
    assert v.details.peer_states == {}


def test_an_unknown_kind_record_never_makes_the_verdict_true() -> None:
    v = _verify([_peer("peer-x", VpnPeerState.REACHABLE, VpnPeerKind.UNKNOWN)])

    assert v.peers_reachable is False


def test_an_unknown_kind_record_not_reachable_makes_the_verdict_false() -> None:
    reachable = _verify(
        [
            _peer("site-b", VpnPeerState.REACHABLE, VpnPeerKind.SITE),
            _peer("peer-x", VpnPeerState.REACHABLE, VpnPeerKind.UNKNOWN),
        ]
    )
    not_reachable = _verify(
        [
            _peer("site-b", VpnPeerState.REACHABLE, VpnPeerKind.SITE),
            _peer("peer-x", VpnPeerState.UNREACHABLE, VpnPeerKind.UNKNOWN),
        ]
    )

    assert reachable.peers_reachable is True  # positive control
    assert not_reachable.peers_reachable is False


def test_peer_states_holds_site_records_only() -> None:
    details = _verify(
        [
            _peer("hub-a", VpnPeerState.REACHABLE, VpnPeerKind.SITE),
            _peer("hub-a", VpnPeerState.UNREACHABLE, VpnPeerKind.GATEWAY),
            _peer("peer-x", VpnPeerState.REACHABLE, VpnPeerKind.UNKNOWN),
        ]
    ).details

    assert details.peer_states == {"hub-a": VpnPeerState.REACHABLE}
    assert len(details.peers) == 3


def test_verify_home_and_home_details_state_the_site_verdict() -> None:
    doc = _collapsed(verify_home)
    for fragment in (
        "``peers_reachable`` is at least one site record, and every record that may be a site"
        " reads reachable",
        "A ``VpnPeerKind.GATEWAY`` record takes no part in the verdict",
        "a ``VpnPeerKind.UNKNOWN``-kind record never counts as a site and never as a gateway",
        "a caller that needs every tunnel, gateways included, reads ``details.peers``",
    ):
        assert fragment in doc, fragment
    assert "every record ``get_vpn_peers`` returns reads ``VpnPeerState.REACHABLE``" not in doc
    details_doc = _collapsed(HomeDetails)
    assert "holds the ``VpnPeerKind.SITE`` records only" in details_doc


def test_homing_docstrings_rest_on_the_reach_rule() -> None:
    reach_texts = (homing, homing._set_advertise, set_subnet_advertised)  # pyright: ignore[reportPrivateUsage]  # the private helper's docstring is pinned too
    for obj in reach_texts:
        doc = _collapsed(obj)
        assert '"Read and write reach"' in doc, obj
        assert "replaced whole" not in doc, obj
        assert "whole-replace" not in doc, obj

    doc = _collapsed(home_client)
    assert "updates the VLAN in place (``ApplianceVlans.set_vlan``)" in doc
    assert "re-advertises the subnet with no duplication" in doc  # positive control
    assert "replaces the VLAN" not in doc

    doc = _collapsed(verify_home)
    assert doc.startswith("Appliance-side verification"), doc
    assert "``VpnPeerState.REACHABLE``" in doc
    assert "never counts as reachable and never as unreachable" in doc
    assert "The members it composes" in doc  # the caller's-choice check, addendum P1 wording

    details_doc = _collapsed(HomeDetails)
    assert "Deprecated: ``peer_states``" in details_doc
    assert "a name whose records differ is left out of the mapping" in details_doc


def _appliance(name: str, defined_vlan_ids: Iterable[int] = ()) -> MagicMock:
    """Fake SdwanApplianceDevice exposing .lan and .vpn."""
    ap = MagicMock()
    ap.name = name
    present = set(defined_vlan_ids)

    def get_vlan(vid: int) -> VlanConfig:
        if vid in present:
            return _vlan()
        raise KeyError(vid)

    def delete_vlan(vid: int) -> None:
        present.discard(vid)

    def set_vlan(config: VlanConfig) -> None:
        assert config.vlan_id is not None
        present.add(config.vlan_id)

    ap.lan.get_vlan.side_effect = get_vlan
    ap.lan.delete_vlan.side_effect = delete_vlan
    ap.lan.set_vlan.side_effect = set_vlan
    ap.vpn.get_vpn_config.return_value = SiteToSiteVpnConfig(
        role=VpnRole.SPOKE, hubs=[], subnets=[]
    )
    return ap


def test_realize_defines_on_target_and_withdraws_elsewhere() -> None:
    site_c = _appliance("site-c")
    site_a = _appliance("site-a", defined_vlan_ids=[2639])  # stray definition
    vlan = _vlan()

    realize([HomeAssignment(vlan=vlan, target=site_c)], [site_c, site_a])

    site_c.lan.set_vlan.assert_called_once_with(vlan)
    site_a.lan.delete_vlan.assert_called_once_with(2639)  # single-definer enforced


def test_realize_is_idempotent_on_clean_apply() -> None:
    site_c = _appliance("site-c")
    site_a = _appliance("site-a")
    vlan = _vlan()
    assignments = [HomeAssignment(vlan=vlan, target=site_c)]

    realize(assignments, [site_c, site_a])
    realize(assignments, [site_c, site_a])  # second apply == same end state

    # target defined both times; non-target never had it, so never deleted
    assert site_c.lan.set_vlan.call_count == 2
    site_a.lan.delete_vlan.assert_not_called()


def test_realize_restores_default_after_a_rehome() -> None:
    site_c = _appliance("site-c")
    site_a = _appliance("site-a", defined_vlan_ids=[2639])  # moved here by a scenario
    vlan = _vlan()

    # restore default: qoe VLAN belongs on site_c
    realize([HomeAssignment(vlan=vlan, target=site_c)], [site_c, site_a])

    site_a.lan.delete_vlan.assert_called_once_with(2639)
    site_c.lan.set_vlan.assert_called_once_with(vlan)


# --------------------------------------------------------------------------- set_subnet_advertised


def _three_subnets() -> list[VpnSubnet]:
    return [
        VpnSubnet(subnet="10.1.30.0/24", advertise=True),
        VpnSubnet(subnet="203.0.113.0/24", advertise=False),
        VpnSubnet(subnet="10.1.31.0/24", advertise=True),
    ]


def _vpn_with_hubs(subnets: list[VpnSubnet]) -> MagicMock:
    vpn = MagicMock()
    vpn.get_vpn_config.return_value = SiteToSiteVpnConfig(
        role=VpnRole.SPOKE,
        hubs=[VpnHub(name="hub-a", use_default_route=True), VpnHub(name="hub-b")],
        subnets=subnets,
    )
    return vpn


def test_set_subnet_advertised_flips_existing_entry_in_place() -> None:
    vpn = _vpn_with_hubs(_three_subnets())

    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=True)

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert written.subnets == [
        VpnSubnet(subnet="10.1.30.0/24", advertise=True),
        VpnSubnet(subnet="203.0.113.0/24", advertise=True),
        VpnSubnet(subnet="10.1.31.0/24", advertise=True),
    ]
    assert written.role is VpnRole.SPOKE
    assert written.hubs == [VpnHub(name="hub-a", use_default_route=True), VpnHub(name="hub-b")]


def test_set_subnet_advertised_preserves_entry_order() -> None:
    subnets = _three_subnets()
    vpn = _vpn_with_hubs(subnets)

    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=True)

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert [s.subnet for s in written.subnets] == [s.subnet for s in subnets]


def test_set_subnet_advertised_withdraw_keeps_entry_with_flag_off() -> None:
    vpn = _vpn_with_hubs(
        [
            VpnSubnet(subnet="10.1.30.0/24", advertise=True),
            VpnSubnet(subnet="203.0.113.0/24", advertise=True),
        ]
    )

    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=False)

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert written.subnets == [
        VpnSubnet(subnet="10.1.30.0/24", advertise=True),
        VpnSubnet(subnet="203.0.113.0/24", advertise=False),
    ]


def test_set_subnet_advertised_passes_an_unreported_subnet_as_requested() -> None:
    # addendum P3: the request carries it, so the driver's per-value refusal reaches the caller
    vpn = _vpn_with_hubs([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])

    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=True)

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert written.subnets == [
        VpnSubnet(subnet="10.1.30.0/24", advertise=True),
        VpnSubnet(subnet="203.0.113.0/24", advertise=True),
    ]


def test_set_subnet_advertised_withdraw_of_absent_entry_performs_no_write() -> None:
    vpn = _vpn_with_hubs([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])

    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=False)

    vpn.set_vpn_config.assert_not_called()


def test_set_subnet_advertised_second_identical_call_performs_no_write() -> None:
    vpn = _vpn_with_hubs(_three_subnets())

    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=True)
    assert vpn.set_vpn_config.call_count == 1
    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]

    vpn.get_vpn_config.return_value = written  # the appliance now reads back what was written
    set_subnet_advertised(vpn, "203.0.113.0/24", advertise=True)

    assert vpn.set_vpn_config.call_count == 1


def test_set_subnet_advertised_matches_subnet_by_exact_string() -> None:
    vpn = _vpn_with_hubs([VpnSubnet(subnet="203.0.113.0/24", advertise=False)])

    set_subnet_advertised(vpn, "203.0.113.0/25", advertise=True)

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert written.subnets == [
        VpnSubnet(subnet="203.0.113.0/24", advertise=False),
        VpnSubnet(subnet="203.0.113.0/25", advertise=True),
    ]


# ----------------------------------------- the subnet list and withdraw-before-delete (addendum P3)


class _Refused(Exception):
    """Stands in for the driver's per-value refusal of a subnet the read does not report."""


def test_set_subnet_advertised_lets_the_drivers_refusal_reach_the_caller() -> None:
    vpn = _vpn_with_hubs([VpnSubnet(subnet="10.1.30.0/24", advertise=True)])
    vpn.set_vpn_config.side_effect = _Refused("203.0.113.0/24")

    with pytest.raises(_Refused):
        set_subnet_advertised(vpn, "203.0.113.0/24", advertise=True)


def test_the_helper_withdraws_by_flag_and_never_drops_an_entry() -> None:
    vpn = _vpn_with_hubs(_three_subnets())

    homing._set_advertise(vpn, "10.1.30.0/24", advertise=False)  # pyright: ignore[reportPrivateUsage]  # the helper's withdrawal form is pinned

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert written.subnets == [
        VpnSubnet(subnet="10.1.30.0/24", advertise=False),
        VpnSubnet(subnet="203.0.113.0/24", advertise=False),
        VpnSubnet(subnet="10.1.31.0/24", advertise=True),
    ]
    assert written.hubs == [VpnHub(name="hub-a", use_default_route=True), VpnHub(name="hub-b")]


def test_the_helper_writes_nothing_to_withdraw_an_unreported_subnet() -> None:
    vpn = _vpn_with_hubs([VpnSubnet(subnet="10.1.31.0/24", advertise=True)])

    homing._set_advertise(vpn, "10.1.30.0/24", advertise=False)  # pyright: ignore[reportPrivateUsage]  # the helper's withdrawal form is pinned

    vpn.set_vpn_config.assert_not_called()


def test_the_helper_advertises_by_flag_in_place() -> None:
    vpn = _vpn_with_hubs(_three_subnets())

    homing._set_advertise(vpn, "203.0.113.0/24", advertise=True)  # pyright: ignore[reportPrivateUsage]  # the helper's advertisement form is pinned

    written: SiteToSiteVpnConfig = vpn.set_vpn_config.call_args.args[0]
    assert [(s.subnet, s.advertise) for s in written.subnets] == [
        ("10.1.30.0/24", True),
        ("203.0.113.0/24", True),
        ("10.1.31.0/24", True),
    ]


def test_realize_withdraws_before_it_deletes_on_every_other_appliance() -> None:
    order: list[str] = []
    site_c = _appliance("site-c")
    site_a = _appliance("site-a", defined_vlan_ids=[2639])
    site_a.vpn.get_vpn_config.return_value = SiteToSiteVpnConfig(
        role=VpnRole.SPOKE, hubs=[], subnets=[VpnSubnet(subnet="10.1.30.0/24", advertise=True)]
    )
    site_a.vpn.set_vpn_config.side_effect = _note(order, "a-withdraw")
    site_a.lan.delete_vlan.side_effect = _note(order, "a-delete")
    site_c.lan.set_vlan.side_effect = _note(order, "c-define")
    site_c.vpn.set_vpn_config.side_effect = _note(order, "c-advertise")

    realize([HomeAssignment(vlan=_vlan(), target=site_c)], [site_c, site_a])

    assert order == ["a-withdraw", "a-delete", "c-define", "c-advertise"]
    withdrawn: SiteToSiteVpnConfig = site_a.vpn.set_vpn_config.call_args.args[0]
    assert withdrawn.subnets == [VpnSubnet(subnet="10.1.30.0/24", advertise=False)]


def test_homing_texts_state_the_subnet_list_and_the_order() -> None:
    module = _collapsed(homing)
    assert (
        "a request lists every subnet the read reports and states each one's advertisement; the"
        " write never creates or removes a subnet" in module
    )
    assert '"Read and write reach"' in module  # positive control
    for obj in (homing, homing._set_advertise, set_subnet_advertised):  # pyright: ignore[reportPrivateUsage]  # the helper's docstring is pinned too
        doc = _collapsed(obj)
        assert "a subnet absent from the record that the read reports is removed" not in doc, obj
    advertised = _collapsed(set_subnet_advertised)
    assert "an absent entry is appended with ``advertise=True`` when advertising" not in advertised
    assert "the driver's ``NotSupportedError`` reaches the caller" in advertised
    helper = _collapsed(homing._set_advertise)  # pyright: ignore[reportPrivateUsage]  # the helper's docstring is pinned too
    assert (
        "every entry the read reports is passed back in its position, and an entry the read"
        " does not report is passed as requested, for the driver to refuse" in helper
    )
    assert "never drops or appends" not in helper
    for op in (home_client, realize):
        doc = _collapsed(op)
        assert (
            "Withdraw-before-delete: the advertisement is withdrawn while the subnet is still"
            " local, then the VLAN definition is removed" in doc
        ), op
        assert (
            "An admitting entry an earlier delete-then-withdraw run left behind is for a prefix"
            " that is no longer local, so the read does not report it and these operations do"
            " not clean it; it is removed on the device." in doc
        ), op
        assert "remove the VLAN definition and its advertisement there first" not in doc, op


# --- own state per object (proposal 2026-12-18, P4) ---


class NotSupportedError(Exception):
    """The driver's own refusal class: ``testprotocols`` defines none (``GAPS.md``,
    2026-12-02), so a driver raises its own, or its framework's, under this name."""


class _Fake:
    """A ``SiteToSiteVpn`` whose ``get_vpn_config`` records the form it was asked for."""

    def __init__(self, config: SiteToSiteVpnConfig | None, *, refuses_current: bool) -> None:
        self.config = config
        self.refuses_current = refuses_current
        self.forms: list[str] = []
        self.written: list[SiteToSiteVpnConfig | None] = []

    def get_vpn_config(self, form: str = "legacy") -> SiteToSiteVpnConfig | None:
        self.forms.append(form)
        if form == "current" and self.refuses_current:
            raise NotSupportedError("form='current': implement the current form")
        return self.config

    def set_vpn_config(self, config: SiteToSiteVpnConfig | None) -> None:
        self.written.append(config)

    def get_vpn_peers(self) -> list[VpnPeerStatus]:
        return []


def _participation(*, enabled: bool = True) -> SiteToSiteVpnConfig:
    return SiteToSiteVpnConfig(
        role=VpnRole.SPOKE,
        enabled=enabled,
        hubs=[VpnHub("hub-a", True, default_route_enabled=False)],
        subnets=[VpnSubnet("10.1.30.0/24", False)],
    )


def test_homing_reads_the_current_form_and_falls_back() -> None:
    current = _Fake(_participation(), refuses_current=False)
    set_subnet_advertised(current, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    assert current.forms == ["current"]
    assert len(current.written) == 1

    legacy = _Fake(_participation(), refuses_current=True)
    set_subnet_advertised(legacy, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    assert legacy.forms == ["current", "legacy"]
    assert len(legacy.written) == 1

    verify = _Fake(_participation(), refuses_current=True)
    verify_home(_vlan(), MagicMock(), verify)  # type: ignore[arg-type]  # a structural fake
    assert verify.forms[:2] == ["current", "legacy"]


class _NoForm:
    """A driver still on the released signature: ``get_vpn_config()`` takes no ``form``."""

    def __init__(self) -> None:
        self.calls = 0
        self.written: list[SiteToSiteVpnConfig | None] = []

    def get_vpn_config(self) -> SiteToSiteVpnConfig | None:
        self.calls += 1
        return _participation()

    def set_vpn_config(self, config: SiteToSiteVpnConfig | None) -> None:
        self.written.append(config)


class _Raises(_Fake):
    def __init__(self, error: Exception) -> None:
        super().__init__(_participation(), refuses_current=False)
        self.error = error

    @override
    def get_vpn_config(self, form: str = "legacy") -> SiteToSiteVpnConfig | None:
        self.forms.append(form)
        if form == "current":
            raise self.error
        return self.config


def test_homing_reads_a_driver_without_the_form_parameter_through_the_legacy_form() -> None:
    fake = _NoForm()
    set_subnet_advertised(fake, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    assert fake.calls == 1
    assert len(fake.written) == 1


def test_homing_propagates_a_value_error_of_the_current_read() -> None:
    fake = _Raises(ValueError("bad"))
    with pytest.raises(ValueError, match="bad"):
        set_subnet_advertised(fake, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    assert fake.forms == ["current"]
    assert fake.written == []


def test_homing_propagates_a_type_error_raised_inside_the_driver() -> None:
    fake = _Raises(TypeError("inside the driver"))
    with pytest.raises(TypeError, match="inside the driver"):
        set_subnet_advertised(fake, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    assert fake.forms == ["current"]
    assert fake.written == []


def test_homing_passes_enabled_through() -> None:
    fake = _Fake(_participation(enabled=False), refuses_current=False)
    set_subnet_advertised(fake, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    written = fake.written[0]
    assert written is not None
    assert written.enabled is False
    assert written.role is VpnRole.SPOKE
    assert written.hubs == [VpnHub("hub-a", True, default_route_enabled=False)]
    assert written.subnets == [VpnSubnet("10.1.30.0/24", True)]

    helper = _Fake(_participation(enabled=False), refuses_current=False)
    homing._set_advertise(helper, "10.1.30.0/24", True)  # type: ignore[arg-type]  # pyright: ignore[reportPrivateUsage]  # a structural fake
    assert helper.written[0] == written


def test_homing_reads_none_as_no_local_subnet() -> None:
    absent = _Fake(None, refuses_current=False)
    set_subnet_advertised(absent, "10.1.30.0/24", False)  # type: ignore[arg-type]  # a structural fake
    homing._set_advertise(absent, "10.1.30.0/24", False)  # type: ignore[arg-type]  # pyright: ignore[reportPrivateUsage]  # a structural fake
    assert absent.written == []
    with pytest.raises(Exception, match="no overlay participation") as raised:
        set_subnet_advertised(absent, "10.1.30.0/24", True)  # type: ignore[arg-type]  # a structural fake
    assert type(raised.value).__name__ == "NotSupportedError"
    with pytest.raises(Exception, match="no overlay participation") as raised:
        homing._set_advertise(absent, "10.1.30.0/24", True)  # type: ignore[arg-type]  # pyright: ignore[reportPrivateUsage]  # a structural fake
    assert type(raised.value).__name__ == "NotSupportedError"
    assert absent.written == []
    verdict = verify_home(_vlan(), MagicMock(), absent)  # type: ignore[arg-type]  # a structural fake
    assert verdict.subnet_advertised is False


# --- the key of a VLAN: instance, id or name (2026-12-27-lan-and-routing-records.md, P2, P3) ---


def test_a_vlan_of_another_instance_is_refused_before_the_first_write() -> None:
    guest = dataclasses.replace(_vlan(), vrf="guest")
    lan, vpn, previous_lan, previous_vpn = MagicMock(), _vpn_mock(), MagicMock(), _vpn_mock()
    first, second = _appliance("site-a"), _appliance("site-b")

    with pytest.raises(OperationRefusal, match="guest"):
        home_client(guest, lan, vpn, previous_lan=previous_lan, previous_vpn=previous_vpn)
    with pytest.raises(OperationRefusal, match="guest"):
        realize([HomeAssignment(_vlan(), first), HomeAssignment(guest, second)], [first, second])
    with pytest.raises(OperationRefusal, match="guest"):
        verify_home(guest, lan, vpn)

    for touched in (lan, previous_lan, first.lan, second.lan):
        touched.set_vlan.assert_not_called()
        touched.delete_vlan.assert_not_called()
    for touched in (vpn, previous_vpn, first.vpn, second.vpn):
        touched.set_vpn_config.assert_not_called()


def test_a_vlan_without_an_id_is_found_by_its_name() -> None:
    office = dataclasses.replace(_vlan(), vlan_id=None, name="office")
    target_lan, previous_lan = MagicMock(), MagicMock()

    home_client(office, target_lan, _vpn_mock(), previous_lan=previous_lan)

    previous_lan.get_vlan.assert_called_once_with(name="office")
    previous_lan.delete_vlan.assert_called_once_with(name="office")
    target_lan.set_vlan.assert_called_once_with(office)


def test_a_family_without_networks_without_an_id_holds_none_of_that_name() -> None:
    """Such a family raises ``KeyError`` for every name, so the call ends as for an absent VLAN."""
    office = dataclasses.replace(_vlan(), vlan_id=None, name="office")
    target_lan, previous_lan = MagicMock(), MagicMock()
    target_vpn, previous_vpn = _vpn_mock(), _vpn_mock()
    previous_lan.get_vlan.side_effect = KeyError("office")

    home_client(
        office, target_lan, target_vpn, previous_lan=previous_lan, previous_vpn=previous_vpn
    )

    previous_lan.get_vlan.assert_called_once_with(name="office")
    previous_lan.delete_vlan.assert_not_called()
    target_lan.set_vlan.assert_called_once_with(office)
    target_vpn.set_vpn_config.assert_called()

    target_lan.get_vlan.side_effect = KeyError("office")
    assert not verify_home(office, target_lan, target_vpn).vlan_defined


def test_a_vlan_with_an_id_makes_the_released_call() -> None:
    previous_lan = MagicMock()

    home_client(_vlan(), MagicMock(), _vpn_mock(), previous_lan=previous_lan)

    previous_lan.get_vlan.assert_called_once_with(2639)
    previous_lan.delete_vlan.assert_called_once_with(2639)
