"""``testoperations.wan_connection.restore_request``: a read record becomes the request that
writes it back (``docs/proposals/2026-12-15-wan-mode-split.md``, P1, P2, P3 and P6)."""

from __future__ import annotations

import pytest
from testoperations.wan_connection import restore_request
from testprotocols.models.cpe_gateway import (
    HeldPppoeCredentials,
    HeldWanConnection,
    HeldWanIpv6,
    PppoeCredentials,
    StaticAddressing,
    WanConnectionConfig,
    WanIpv6,
    WanIpv6Mode,
    WanIpv6ModeKind,
    WanKeep,
    WanMode,
    WanModeKind,
    WanUnreported,
    WanVlan,
)
from testprotocols.models.networking import Secret, SecretForm

CLEAR = Secret(SecretForm.CLEAR, "read-value")
STORED = Secret(SecretForm.DEVICE_STORED, "$1$stored")
UNREADABLE = Secret(SecretForm.UNREADABLE)
SUPPLIED = Secret(SecretForm.CLEAR, "supplied")
STATIC = StaticAddressing("192.0.2.2", 24, "192.0.2.1", ("198.51.100.53",))


def _pppoe(password: Secret, service_name: str | WanUnreported | None = None) -> HeldWanConnection:
    return HeldWanConnection(
        "wan",
        WanModeKind.PPPOE,
        HeldPppoeCredentials("user", password, service_name=service_name),
        lower_interface="eth1",
    )


@pytest.mark.parametrize("kind", list(WanModeKind))
def test_every_mode_maps_to_the_request_member_of_its_name(kind: WanModeKind) -> None:
    asked = restore_request(HeldWanConnection("wan", kind, lower_interface=None)).mode
    if kind is WanModeKind.UNKNOWN:
        assert asked is WanMode.AS_HELD
    else:
        assert asked is WanMode[kind.name]


@pytest.mark.parametrize("kind", list(WanIpv6ModeKind))
def test_every_ipv6_mode_maps_to_the_request_member_of_its_name(kind: WanIpv6ModeKind) -> None:
    address = "2001:db8::2/64" if kind is WanIpv6ModeKind.STATIC else None
    held = HeldWanConnection(
        "wan",
        WanModeKind.DHCP,
        ipv6=HeldWanIpv6(kind, static_address=address),
        lower_interface="eth1",
    )
    if kind is WanIpv6ModeKind.UNKNOWN:
        expected = WanIpv6(WanIpv6Mode.AS_HELD)
    else:
        expected = WanIpv6(WanIpv6Mode[kind.name], static_address=address)
    assert restore_request(held).ipv6 == expected


def test_a_full_record_is_written_back_part_by_part() -> None:
    held = HeldWanConnection(
        "wan",
        WanModeKind.STATIC,
        static=STATIC,
        vlan=WanVlan(100, 3),
        ipv6=HeldWanIpv6(WanIpv6ModeKind.DHCPV6_PD, 56),
        lower_interface="eth1",
    )
    assert restore_request(held) == WanConnectionConfig(
        "wan",
        WanMode.STATIC,
        static=STATIC,
        vlan=WanVlan(100, 3),
        ipv6=WanIpv6(WanIpv6Mode.DHCPV6_PD, 56),
        lower_interface="eth1",
    )


def test_an_absent_part_stays_absent() -> None:
    asked = restore_request(HeldWanConnection("wan", WanModeKind.DHCP, lower_interface=None))
    assert (asked.pppoe, asked.static, asked.vlan, asked.ipv6) == (None, None, None, None)
    assert asked.lower_interface is None
    credentials = restore_request(_pppoe(CLEAR)).pppoe
    assert credentials is not None
    assert credentials.service_name is None


def test_a_part_not_reported_is_kept_as_held() -> None:
    held = HeldWanConnection(
        "wan",
        WanModeKind.PPPOE,
        HeldPppoeCredentials("user", CLEAR, service_name=WanUnreported.NOT_REPORTED),
        vlan=WanUnreported.NOT_REPORTED,
        lower_interface=WanUnreported.NOT_REPORTED,
    )
    assert restore_request(held) == WanConnectionConfig(
        "wan",
        WanMode.PPPOE,
        PppoeCredentials("user", CLEAR, WanKeep.AS_HELD),
        vlan=WanKeep.AS_HELD,
        lower_interface=WanKeep.AS_HELD,
    )


def test_a_static_ipv6_part_with_no_address_is_kept_as_held() -> None:
    held = HeldWanConnection(
        "wan",
        WanModeKind.DHCP,
        ipv6=HeldWanIpv6(WanIpv6ModeKind.STATIC),
        lower_interface="eth1",
    )
    assert restore_request(held).ipv6 == WanIpv6(WanIpv6Mode.AS_HELD)


@pytest.mark.parametrize("password", [CLEAR, STORED])
def test_a_password_the_read_gave_is_written_back_as_read(password: Secret) -> None:
    expected = PppoeCredentials("user", password, "isp")
    assert restore_request(_pppoe(password, "isp")).pppoe == expected
    # One the caller passes is then not used, so one test runs on every family.
    assert restore_request(_pppoe(password, "isp"), pppoe_password=SUPPLIED).pppoe == expected


def test_an_unreadable_password_is_the_callers_to_supply() -> None:
    asked = restore_request(_pppoe(UNREADABLE), pppoe_password=SUPPLIED)
    assert asked.pppoe == PppoeCredentials("user", SUPPLIED)


@pytest.mark.parametrize("supplied", [None, UNREADABLE])
def test_an_unreadable_password_with_none_supplied_raises(supplied: Secret | None) -> None:
    with pytest.raises(ValueError, match="wan: the read gave no PPPoE password"):
        restore_request(_pppoe(UNREADABLE), pppoe_password=supplied)
