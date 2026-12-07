"""Tests for testoperations.homing — VLAN-repositioning homing over sdwan_appliance protocols."""

from __future__ import annotations

import warnings
from collections.abc import Callable, Iterable
from unittest.mock import MagicMock

import pytest
from testoperations import homing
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
    # previous advertisement withdrawn (subnet removed from previous vpn config)
    prev_cfg = previous_vpn.set_vpn_config.call_args.args[0]
    assert all(s.subnet != "10.1.30.0/24" for s in prev_cfg.subnets)
    # withdraw happens before define
    assert order == ["withdraw", "vpn-withdraw", "define", "vpn-advertise"]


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
        "an ``VpnPeerKind.UNKNOWN``-kind record never counts as a site and never as a gateway",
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


def test_set_subnet_advertised_appends_absent_entry_on_advertise() -> None:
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
