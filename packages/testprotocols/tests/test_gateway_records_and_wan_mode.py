"""Pins of three gateway changes: the home-gateway records
(``docs/proposals/2026-12-25-home-gateway-records.md``), the Wi-Fi values a device does not report
(``docs/proposals/2026-12-25-wifi-not-reported.md``) and the WAN mode split
(``docs/proposals/2026-12-15-wan-mode-split.md``).

The shapes come first, one test per item; then the sentences each docstring gains and loses.
"""

from __future__ import annotations

import dataclasses
import datetime
import enum
import importlib
import inspect
import typing
from pathlib import Path

import pytest
from _helpers import assert_str_value, protocol_attrs
from testprotocols import models
from testprotocols.models import cpe_gateway as m
from testprotocols.models.networking import Secret

ROOT = Path(__file__).resolve().parents[3]
MISSING = dataclasses.MISSING


def _doc(path: str) -> str:
    module, _, name = path.partition(":")
    target: object = importlib.import_module(f"testprotocols.{module}")
    for part in filter(None, name.split(".")):
        target = getattr(target, part)
    return " ".join((inspect.getdoc(target) or "").split())


def _fields(cls: type) -> dict[str, tuple[str, object, bool]]:
    """Each field's annotation, default and whether it is keyword-only, in order."""
    return {f.name: (str(f.type), f.default, bool(f.kw_only)) for f in dataclasses.fields(cls)}


# --- home-gateway records ---


def test_home_gateway_p1_a_block_holds_every_window() -> None:
    assert _fields(m.HostBlock) == {
        "mac": ("str", MISSING, False),
        "schedules": ("frozenset[WeeklySchedule]", frozenset(), False),
        "enabled": ("bool", True, False),
    }
    nights = m.WeeklySchedule(
        frozenset({m.Weekday.MONDAY}), datetime.time(21, 0), datetime.time(7, 0)
    )
    weekend = m.WeeklySchedule(
        frozenset({m.Weekday.SATURDAY}), datetime.time(23, 0), datetime.time(9, 0)
    )
    mac = "aa:bb:cc:00:00:01"
    # A set: the order in which a caller names the windows makes no difference.
    block = m.HostBlock(mac, frozenset({nights, weekend}))
    assert block == m.HostBlock(mac, frozenset({weekend, nights}))
    assert block != m.HostBlock(mac)


def test_home_gateway_p2_the_agent_holds_a_list_of_controllers() -> None:
    from testprotocols.usp_agent import UspAgent

    assert protocol_attrs(UspAgent) == {
        "set_controller",
        "remove_controller",
        "list_controllers",
        "get_agent_state",
    }
    assert typing.get_type_hints(UspAgent.list_controllers) == {"return": list[m.UspController]}
    assert typing.get_type_hints(UspAgent.remove_controller) == {
        "endpoint_id": str,
        "return": type(None),
    }
    fields = _fields(m.UspController)
    assert list(fields)[-1] == "enabled"
    assert fields["enabled"] == ("bool", True, True)

    class SingleRead:
        def set_controller(self, controller: m.UspController) -> None: ...
        def get_controller(self) -> None: ...
        def get_agent_state(self) -> None: ...

    assert not isinstance(SingleRead(), UspAgent)


def test_home_gateway_p3_an_override_states_its_state_and_its_reach() -> None:
    assert _fields(m.DnsHostOverride) == {
        "name": ("str", MISSING, False),
        "address": ("str", MISSING, False),
        "enabled": ("bool", True, True),
        "match_subdomains": ("bool", False, True),
    }


def test_home_gateway_p4_the_acs_passwords_are_secrets() -> None:
    from testprotocols.models.tr069 import AcsConfig

    hints = typing.get_type_hints(AcsConfig)
    for name in ("password", "connection_request_password"):
        assert hints[name] == Secret | None
        assert _fields(AcsConfig)[name][1] is MISSING
    assert hints["username"] == str | None


def test_home_gateway_p5_a_host_has_every_address() -> None:
    fields = _fields(m.LanHost)
    assert list(fields)[1:3] == ["ipv4_addresses", "ipv6_addresses"]
    assert fields["ipv4_addresses"] == ("tuple[str, ...]", MISSING, False)
    assert fields["ipv6_addresses"] == ("tuple[str, ...] | None", MISSING, False)


def test_home_gateway_p6_a_session_with_no_stated_method() -> None:
    from testprotocols.models.wifi import WpsMethod
    from testprotocols.wifi_onboarding import WifiOnboarding

    assert [member.name for member in WpsMethod] == ["PUSH_BUTTON", "PIN", "UNSTATED"]
    assert_str_value(WpsMethod.UNSTATED, "unstated")
    # A result enum only: no member takes one, so no caller can ask for UNSTATED.
    for name in protocol_attrs(WifiOnboarding):
        hints = typing.get_type_hints(getattr(WifiOnboarding, name))
        assert WpsMethod not in [hint for key, hint in hints.items() if key != "return"], name


# --- Wi-Fi values a device does not report ---


def test_wifi_p1_a_station_figure_can_be_absent() -> None:
    from testprotocols.models.wifi import WifiStation

    fields = _fields(WifiStation)
    assert fields["associated_since"] == ("float | None", MISSING, False)
    for name in ("tx_bytes", "rx_bytes", "tx_packets", "rx_packets", "tx_retries"):
        assert fields[name] == ("int | None", MISSING, False), name
    # Out of the item: these stay as they were (GAPS.md, 2026-12-26).
    assert fields["rssi_dbm"][0] == "int"
    assert fields["tx_rate_mbps"][0] == fields["rx_rate_mbps"][0] == "float"
    assert list(fields) == [
        "mac",
        "bss_name",
        "band",
        "ip_address",
        "associated_since",
        "rssi_dbm",
        "snr_db",
        "tx_rate_mbps",
        "rx_rate_mbps",
        "tx_bytes",
        "rx_bytes",
        "tx_packets",
        "rx_packets",
        "tx_retries",
        "capability_flags",
    ]


def test_wifi_p2_a_bss_setting_can_be_absent_in_a_read_and_not_in_a_write() -> None:
    from testprotocols.models.wifi import MfpMode, WifiBssConfig, WifiCaptiveConfig
    from testprotocols.wifi_bss import WifiBss

    hints = typing.get_type_hints(WifiBssConfig)
    assert hints["mfp"] == MfpMode | str | None
    assert hints["dtim_period"] == int | None
    assert hints["captive_portal"] == WifiCaptiveConfig | None
    for name in ("mfp", "dtim_period", "captive_portal"):
        assert _fields(WifiBssConfig)[name][1:] == (MISSING, False), name
    for write, parameter in (
        (WifiBss.create_bss, "mfp"),
        (WifiBss.create_bss, "dtim_period"),
        (WifiBss.set_security, "mfp"),
        (WifiBss.set_dtim_period, "period"),
    ):
        hint = typing.get_type_hints(write)[parameter]
        assert type(None) not in typing.get_args(hint), (write.__name__, parameter)


# --- the WAN mode split ---


def _members(cls: type[enum.Enum]) -> dict[str, object]:
    return {member.name: member.value for member in cls}


def test_wan_p1_p2_a_request_enum_and_a_result_enum() -> None:
    for request, result in ((m.WanMode, m.WanModeKind), (m.WanIpv6Mode, m.WanIpv6ModeKind)):
        asked, read = _members(request), _members(result)
        assert set(asked) - set(read) == {"AS_HELD"}
        assert set(read) - set(asked) == {"UNKNOWN"}
        # The restore maps each result member to the request member of the same value.
        assert {k: v for k, v in asked.items() if k in read} == {
            k: v for k, v in read.items() if k in asked
        }


def test_wan_p1_keep_and_not_reported_never_equal_a_name() -> None:
    for cls, name in ((m.WanKeep, "AS_HELD"), (m.WanUnreported, "NOT_REPORTED")):
        assert _members(cls) == {name: name.lower()}
        assert not issubclass(cls, str)
        assert not isinstance(cls[name], str)
    assert "``WanKeep`` and ``WanUnreported``" in _doc("models.cpe_gateway:")


def test_wan_p1_p3_p6_no_field_takes_both_the_request_and_the_read_value() -> None:
    request = typing.get_type_hints(m.WanConnectionConfig)
    read = typing.get_type_hints(m.HeldWanConnection)
    assert request == {
        "name": str,
        "mode": m.WanMode,
        "pppoe": m.PppoeCredentials | None,
        "static": m.StaticAddressing | None,
        "vlan": m.WanVlan | m.WanKeep | None,
        "ipv6": m.WanIpv6 | None,
        "lower_interface": str | m.WanKeep | None,
    }
    assert read == {
        "name": str,
        "mode": m.WanModeKind,
        "pppoe": m.HeldPppoeCredentials | None,
        "static": m.StaticAddressing | None,
        "vlan": m.WanVlan | m.WanUnreported | None,
        "ipv6": m.HeldWanIpv6 | None,
        "lower_interface": str | m.WanUnreported | None,
    }
    assert typing.get_type_hints(m.WanIpv6)["mode"] is m.WanIpv6Mode
    assert typing.get_type_hints(m.HeldWanIpv6)["mode"] is m.WanIpv6ModeKind
    asked = typing.get_type_hints(m.PppoeCredentials)
    held = typing.get_type_hints(m.HeldPppoeCredentials)
    assert asked["password"] is held["password"] is Secret
    assert asked["service_name"] == str | m.WanKeep | None
    assert held["service_name"] == str | m.WanUnreported | None


def test_wan_p6_the_interface_beneath_is_always_stated() -> None:
    for record in (m.WanConnectionConfig, m.HeldWanConnection):
        assert list(_fields(record))[-1] == "lower_interface"
        assert _fields(record)["lower_interface"][1:] == (MISSING, True)
    assert _fields(m.HeldPppoeCredentials)["service_name"][1:] == (MISSING, True)
    assert _fields(m.PppoeCredentials)["service_name"][1:] == (None, False)


def test_wan_p1_p4_members() -> None:
    from testprotocols.wan_connection import WanConnection

    hints = typing.get_type_hints
    assert hints(WanConnection.set_wan_connection)["config"] is m.WanConnectionConfig
    assert hints(WanConnection.get_wan_connection)["return"] is m.HeldWanConnection
    assert hints(WanConnection.list_wan_connections)["return"] == list[m.HeldWanConnection]
    assert hints(WanConnection.remove_wan_connection) == {"name": str, "return": type(None)}


def test_the_new_names_are_exported() -> None:
    for name in (
        "WanModeKind",
        "WanIpv6ModeKind",
        "WanKeep",
        "WanUnreported",
        "HeldWanConnection",
        "HeldWanIpv6",
        "HeldPppoeCredentials",
    ):
        assert name in models.__all__
        assert getattr(models, name) is getattr(m, name)


# --- the sentences ---

GAINED = [
    # home-gateway P1
    (
        "models.cpe_gateway:WeeklySchedule",
        "The days and the daily window a block applies on. *days* are the days the window starts"
        " on. An *end* before *start* runs past midnight, and an *end* equal to *start* is 24"
        " hours. The record holds no check: a driver given empty *days* raises ``ValueError``.",
    ),
    (
        "models.cpe_gateway:HostBlock",
        "A per-host block of traffic through the gateway. *mac* is the canonical lowercase"
        " colon-separated form. *schedules* are the weekly windows the block applies in; the"
        " empty set is a block that applies at all times. *schedules* states the times at which"
        " the host is blocked, whatever entries the device holds them in. A read reports them in"
        " one form: times that overlap or adjoin are one run; a run of at most 24 hours is one"
        " window, and a longer one is split every 24 hours from its start; windows with the same"
        " start and end are one ``WeeklySchedule`` with all their days; and windows that cover"
        " the whole week read as the empty set. A write accepts any set of windows and compares"
        " the times, not the windows.",
    ),
    (
        "host_filter:HostFilter.block_host",
        "After the write the host is blocked at the times ``HostBlock.schedules`` states and at"
        " no other, also where the device held its block in several entries. Times the family"
        " cannot hold are refused per value. Where the device holds entries of the host both"
        " switched on and switched off, the write is refused per value, naming the entries, and"
        " nothing is sent: ``unblock_host`` first is the way out. An entry that names other hosts"
        " too is changed for this host only.",
    ),
    (
        "host_filter:HostFilter.unblock_host",
        "Every entry of the host is removed, one switched off and one the read raises over"
        " included. An entry that names other hosts too stays for them. Afterwards the device"
        " holds no block on *mac*.",
    ),
    (
        "host_filter:HostFilter.get_host_block",
        "Where the device holds entries of the host both switched on and switched off, one record"
        " cannot state them: the read raises the no-acknowledgement error, naming the entries."
        " ``list_host_blocks`` reports them.",
    ),
    (
        "host_filter:HostFilter.list_host_blocks",
        "Return every host block, every ``mac`` canonical. A host has one record, however many"
        " entries the device holds for it. Only where some of its entries are switched on and"
        " others off does it have two: one with the times of the entries switched on, and one,"
        " ``enabled=False``, with the times of those switched off. A held entry whose times"
        " cannot be stated makes the read raise the no-acknowledgement error, naming the entry.",
    ),
    # home-gateway P2
    (
        "models.cpe_gateway:UspController",
        "One controller of the USP agent. *endpoint_id* is the controller's endpoint identifier"
        " and the key, compared as written. *path* is the WebSocket resource path and ``None`` on"
        " the other transports, which have none. ``enabled`` is the controller's own"
        " administrative state: ``False`` means the device holds the controller switched off;"
        " ``True`` otherwise. A family whose controllers have no such switch reads ``True`` and"
        " refuses ``False`` per value. The credentials the agent uses with the controller, and"
        " the rights the controller has on the device, are not reported; the driver's docstring"
        " names those the family holds.",
    ),
    (
        "usp_agent:UspAgent.set_controller",
        "Add *controller*, or change the held one with its ``endpoint_id``; paired read"
        " ``list_controllers``. Every other controller stays as held. A new controller takes the"
        " device's own default for each setting the record has no field for; where the family"
        " requires such a setting and documents no default, the add is refused per value, naming"
        " it. A change keeps those settings as held. Where the family can make the change only by"
        " removing the controller and adding it again, and holds a credential that no read"
        " returns, the change is refused per value: ``remove_controller`` first is the way out. A"
        " family that holds one controller refuses another ``endpoint_id`` per value while one is"
        " held, naming the held one, with the same way out. Where the device holds two"
        " controllers with this ``endpoint_id``, the write is refused per value, naming them,"
        " with the same way out.",
    ),
    (
        "usp_agent:UspAgent.set_controller",
        "The state is then the as-found controller list where the family commits atomically,",
    ),
    (
        "usp_agent:UspAgent.remove_controller",
        "Remove the controller *endpoint_id*; paired read ``list_controllers``. Raises"
        " ``KeyError`` if the agent holds none. The removal takes the controller whole, settings"
        " no read reports included, and every held entry with that ``endpoint_id``. A credential"
        " or an access right goes with it: ``set_controller`` brings back what ``UspController``"
        " states and nothing more. The last controller is removed like any other: the list is"
        " then empty. A write rejected at any step raises naming the step; the driver puts"
        " nothing back. The state is then the as-found controller list where the family commits"
        " atomically, otherwise the steps applied before the rejection.",
    ),
    (
        "usp_agent:UspAgent.list_controllers",
        "Return every controller the agent holds, one switched off with ``enabled=False``; the"
        " empty list where it holds none. Two held entries with one ``endpoint_id`` are both"
        " reported. A controller the family keeps outside its configured controllers, for a"
        " service of its own, is left out; the driver's docstring names it.",
    ),
    (
        "usp_agent:",
        "In scope: the agent's controllers (write, remove, read), the agent's own endpoint"
        " identifier.",
    ),
    # home-gateway P3
    (
        "models.cpe_gateway:DnsHostOverride",
        "One name the forwarder answers itself with *address*. *name* and *address* together"
        " identify the override: one name with two addresses is two overrides. ``enabled`` is the"
        " override's own administrative state: ``False`` means the device holds the override"
        " switched off; ``True`` otherwise. *match_subdomains* is ``True`` where the override"
        " also answers every name below *name*, at any depth, unless another entry of the device"
        " answers that name; it is ``False`` where the override answers *name* alone. A family"
        " that has no form for a value of either field refuses it per value and never reads it.",
    ),
    (
        "dns_forwarder:DnsForwarder.add_host_override",
        "Add the host *override*, or change the held one with its name and address; paired read"
        " ``list_host_overrides``. Both ``enabled`` and ``match_subdomains`` are written. Where"
        " the device holds two entries with that name and address, the write is refused per"
        " value, naming them: ``remove_host_override`` first is the way out.",
    ),
    (
        "dns_forwarder:DnsForwarder.add_host_override",
        "A write rejected at any step raises naming the step; the driver puts nothing back. The"
        " state is then the as-found override list where the family commits atomically, otherwise"
        " the steps applied before the rejection.",
    ),
    (
        "dns_forwarder:DnsForwarder.remove_host_override",
        "``enabled`` and ``match_subdomains`` are not part of the key: the removal ignores them,"
        " and takes every held entry with that name and address. A write rejected at any step"
        " raises naming the step; the driver puts nothing back. The state is then the as-found"
        " override list where the family commits atomically, otherwise the steps applied before"
        " the rejection.",
    ),
    (
        "dns_forwarder:DnsForwarder.list_host_overrides",
        "Return every configured host override, one switched off with ``enabled=False``. Two held"
        " entries with one name and address are both reported. An entry that matches names by a"
        " pattern, or answers with anything but an address, is not a host override; the driver's"
        " docstring names such entries.",
    ),
    # home-gateway P4
    (
        "models.tr069:AcsConfig",
        "*username* and *password* authenticate the CPE to the ACS, *connection_request_username*"
        " and *connection_request_password* the ACS to the CPE. A user name is ``None`` where the"
        " device holds none for that direction. Each password is a ``Secret`` in the form the"
        " device gives it, or ``None`` where the device holds none. ``UNREADABLE`` means that the"
        " device holds a user name for the direction and does not return the password; a mask in"
        " its place is no password. Each password is judged on its own: a device may return one"
        " and not the other. Both are left out of ``repr``. A family that returns no password"
        " cannot show one held without a user name: there the field reads ``None``, and writing"
        " that configuration back removes the password.",
    ),
    (
        "tr069_client:Tr069Client.set_acs",
        "Each password is written as given: ``None`` writes that direction without a password,"
        " and never means that the held one stays. ``None`` for both the user name and the"
        " password removes the credential of that direction, a password the read could not show"
        " included. A user name without a password, or a password without a user name, is refused"
        " per value where the read could not show it. An ``UNREADABLE`` password is a"
        " ``ValueError`` naming the field: the caller supplies the password, for example with"
        " ``dataclasses.replace``. So the configuration ``get_acs`` returned can be written back"
        " where the device returns its passwords. Where it does not, a supplied password is sent"
        " whether or not it equals the held one, and is confirmed by ``is_tr069_connected`` after"
        " the next inform.",
    ),
    (
        "tr069_client:Tr069Client.get_acs",
        "Return the ACS configuration, each password in the form the device gives it"
        " (``AcsConfig``).",
    ),
    # home-gateway P5
    (
        "models.cpe_gateway:LanHost",
        "*ipv4_addresses* and *ipv6_addresses* are every address the gateway knows for the host,"
        " each once, in no meaningful order: compare them as sets. An empty tuple means the"
        " gateway knows none for this host. *ipv6_addresses* is ``None`` where the family"
        " publishes no IPv6 address of any host. *hostname* is ``None`` where the host has none"
        " the gateway knows; *interface* is ``None`` where the family publishes no interface.",
    ),
    # home-gateway P6
    (
        "models.wifi:WpsState",
        "A BSS's WPS session: its *session* state and the *method* it was opened with. *method*"
        " is ``None`` exactly while *session* is ``IDLE``, and ``WpsMethod.UNSTATED`` where the"
        " device reports a session and not the method it was opened with, or where *session* is"
        " ``UNKNOWN`` and no method is stated.",
    ),
    # wifi-not-reported P1
    (
        "models.wifi:WifiStation",
        "``None`` in *associated_since*, in a byte or packet counter or in *tx_retries* means"
        " that the driver cannot give the figure for a station: the device does not report it, or"
        " its form is not yet established. ``0`` is never a stand-in, and neither is the time of"
        " the read. *tx_retries* is a count, never a share of recent packets.",
    ),
    # wifi-not-reported P2
    (
        "models.wifi:WifiBssConfig",
        "``None`` in *mfp*, *dtim_period* or *captive_portal* means that the device does not"
        " report the setting for a BSS. It is never replaced by a usual value or by one worked"
        " out from *security_mode*. No member of ``WifiBss`` takes ``None`` for these three: a"
        " caller that writes found values back leaves them out. *radius_server_name* is ``None``"
        " when the mode is not an Enterprise one, and when the device does not name the server of"
        " an Enterprise BSS; *security_mode* tells the two apart.",
    ),
    (
        "models.wifi:WifiBssConfig",
        "each field narrows to its enum, *mfp* to ``MfpMode | None``.",
    ),
    (
        "wifi_bss:WifiBss.create_bss",
        "the paired read (``get_bss_config``) reports ``REQUIRED``, or ``None`` where the device"
        " does not report the setting.",
    ),
    (
        "wifi_bss:WifiBss.set_security",
        "the paired read (``get_bss_config``) reports ``REQUIRED``, or ``None`` where the device"
        " does not report the setting.",
    ),
    # wan-mode-split P1
    (
        "wan_connection:WanConnection.set_wan_connection",
        "``WanMode.AS_HELD`` keeps the addressing method and its parts, and is accepted on every"
        " connection the device holds. Any other mode on a connection that reads"
        " ``WanModeKind.UNKNOWN`` is refused per value (``NotSupportedError``): no request could"
        " restore the held method. The way out, where the family can create a connection, is"
        " ``remove_wan_connection`` and a new write, which gives up the held method and what no"
        " read reports; elsewhere there is none. ``WanKeep.AS_HELD`` keeps the tag, the service"
        " name or the interface beneath. On a family that does not publish one of them (it reads"
        " ``WanUnreported.NOT_REPORTED``), any other value of it, ``None`` included, is refused"
        " per value (``NotSupportedError``).",
    ),
    (
        "wan_connection:",
        "The configuration is a request record and a read record, each with a mode and"
        " mode-specific parts, the state a record of its own",
    ),
    (
        "models.cpe_gateway:WanMode",
        "How the WAN connection is to obtain its address: the request enum. IPoE on a tagged"
        " uplink is ``DHCP`` or ``STATIC`` with the ``vlan`` part set. ``AS_HELD`` keeps the"
        " addressing method the connection holds, whatever it is, with that method's own parts;"
        " nothing is sent for them. It is a choice of the caller, not a cannot-tell member.",
    ),
    (
        "models.cpe_gateway:WanModeKind",
        "How the WAN connection obtains its address, as read: the result enum. ``UNKNOWN``: the"
        " device does not state how the connection obtains its address (a family that publishes"
        " an IP connection without its addressing method), or states a word this contract has no"
        " member for. A driver reports it and never picks ``DHCP`` or ``STATIC`` in its place"
        ' (``docs/archetypes/README.md``, "Nothing picked", "Unrecognised word"). Until each'
        " has a member of its own, ``UNKNOWN`` also stands for two states a device does report:"
        " IPv4 switched off, and IPv4 carried over IPv6 (DS-Lite).",
    ),
    (
        "models.cpe_gateway:WanKeep",
        "What a write says for a part it leaves alone: the tag, the PPPoE service name and the"
        " interface beneath the connection. A plain ``Enum``, not a ``StrEnum``: it never"
        " compares equal to a name. ``AS_HELD`` keeps the part as the device holds it, whatever"
        " that is; nothing is sent for it. Where nothing is held, as for a connection the device"
        " does not hold, it is a ``KeyError``.",
    ),
    (
        "models.cpe_gateway:WanUnreported",
        "What a read says for a part the family does not publish, or whose place on the device is"
        " not established: the tag, the PPPoE service name and the interface beneath the"
        ' connection. A plain ``Enum``, for the reason of ``WanKeep``. It never means "none":'
        " an untagged connection, a session that takes any service and a connection over no"
        " interface read ``None``. A write that carries it is malformed (``ValueError``).",
    ),
    (
        "models.cpe_gateway:WanConnectionConfig",
        "One WAN connection as a write takes it: its *name* (the uplink name ``wan_admin`` takes"
        " too), its *mode* and the mode-specific parts. A part that does not apply to the mode is"
        " ``None``, and under ``WanMode.AS_HELD`` both ``pppoe`` and ``static`` are; a"
        " configuration whose parts contradict its mode is rejected before any write. *vlan*"
        " ``None`` is an untagged uplink, and ``WanKeep.AS_HELD`` keeps the tag as held. *ipv6*"
        " ``None`` is no IPv6 part. *lower_interface* is the interface the connection is to run"
        " over, by the device's own name: beneath the tag of *vlan*, and beneath the PPPoE"
        " client. Every request states it: a name, ``None`` for a connection over no interface,"
        " or ``WanKeep.AS_HELD``.",
    ),
    (
        "models.cpe_gateway:HeldWanConnection",
        "One WAN connection as the reads return it. *pppoe* is filled exactly when *mode* is"
        " ``PPPOE``, *static* exactly when it is ``STATIC``. *vlan* ``None`` is an untagged"
        " uplink. *ipv6* ``None``: the connection has no IPv6 part; one it holds switched off"
        " reads ``WanIpv6ModeKind.DISABLED``. Both are IPv6 off for traffic. *lower_interface* is"
        " the interface the connection runs over, by the device's own name: beneath the tag of"
        " *vlan*, and beneath the PPPoE client; ``None`` is a connection over no interface. A tag"
        " or an interface the device does not state is ``WanUnreported.NOT_REPORTED``, never"
        " ``None``. ``testoperations.wan_connection.restore_request`` gives the request that"
        " writes it back.",
    ),
    # wan-mode-split P2
    (
        "wan_connection:WanConnection.set_wan_connection",
        "``WanIpv6Mode.AS_HELD`` keeps the IPv6 part. ``None`` removes it, and"
        " ``WanIpv6Mode.DISABLED`` switches it off and keeps it; a family that cannot hold the"
        " one or the other refuses it per value (``NotSupportedError``), and ``DISABLED`` where"
        " no part is held raises ``KeyError``. Any other IPv6 part, ``None`` included, over one"
        " that reads ``UNKNOWN``, or ``STATIC`` with no address, is refused per value"
        " (``NotSupportedError``): no request could restore it. The way out is the same as for"
        " the mode.",
    ),
    (
        "models.cpe_gateway:WanIpv6Mode",
        "How the connection is to obtain its IPv6 address and prefix: the request enum."
        " ``DISABLED`` switches off the IPv6 part the connection holds and keeps it; to have no"
        " IPv6 part, the connection's *ipv6* is ``None``. ``AS_HELD`` keeps the IPv6 part the"
        " connection holds, whatever it is; nothing is sent for the method.",
    ),
    (
        "models.cpe_gateway:WanIpv6ModeKind",
        "How the connection obtains its IPv6 address and prefix, as read: the result enum."
        " ``UNKNOWN``: the device does not state the method, or does not state whether IPv6 is"
        " configured at all, or states a word this contract has no member for. An IPv6 address in"
        " use does not say how it was obtained, and a word that names only the link the method"
        " runs over does not either: a driver reports ``UNKNOWN`` and never picks a method. Until"
        " each has a member of its own, ``UNKNOWN`` also stands for two states a device does"
        " report: IPv6 in a tunnel, and a DHCPv6 address without a prefix. ``DISABLED``: the"
        " connection holds an IPv6 part that is switched off. A connection with no IPv6 part has"
        ' *ipv6* ``None``. Both are IPv6 off for traffic: a test that asserts "off" accepts'
        " both. ``DISABLED`` does not name the method the part has: a test that writes a method"
        " over it cannot restore the earlier one through the contract.",
    ),
    (
        "models.cpe_gateway:WanIpv6",
        "The connection's IPv6 part as a write takes it. *requested_prefix_length* is ``None``"
        " unless the mode is ``DHCPV6_PD`` and a length is requested; *static_address* is"
        " required under ``STATIC`` and ``None`` otherwise. Under ``AS_HELD`` and ``DISABLED``"
        " both are ``None``.",
    ),
    (
        "models.cpe_gateway:HeldWanIpv6",
        "The connection's IPv6 part as the reads return it. *requested_prefix_length* is ``None``"
        " unless the mode is ``DHCPV6_PD`` and a length is requested. *static_address* is"
        " ``None`` unless the mode is ``STATIC``, and also under ``STATIC`` where the device"
        " states no address.",
    ),
    # wan-mode-split P3
    (
        "wan_connection:WanConnection.set_wan_connection",
        "The PPPoE password is confirmed by ``get_wan_connection`` where the read gives it in the"
        " form written, and otherwise by ``get_wan_state`` showing ``WanStatus.CONNECTED`` after"
        " ``AUTHENTICATING``.",
    ),
    (
        "wan_connection:WanConnection.get_wan_connection",
        "the PPPoE password in the form the family gives it (``Secret``).",
    ),
    (
        "wan_connection:WanConnection.list_wan_connections",
        "the PPPoE password in the form the family gives it (``Secret``).",
    ),
    (
        "models.networking:Secret",
        "One record serves every secret, the PPPoE password among them, and a Wi-Fi passphrase"
        " later.",
    ),
    (
        "models.cpe_gateway:PppoeCredentials",
        "The PPPoE session's credentials as a write takes them. *password* is a ``Secret`` in the"
        " form ``CLEAR`` or ``DEVICE_STORED``. A family with no input form for stored text"
        " refuses ``DEVICE_STORED`` per value (``NotSupportedError``); ``UNREADABLE`` is"
        " malformed (``ValueError``). A caller who does not have the password keeps the held"
        " credentials with ``WanMode.AS_HELD``. *password* is left out of ``repr``."
        " *service_name* is ``None`` when the session accepts any access concentrator's service;"
        " ``WanKeep.AS_HELD`` keeps the held one.",
    ),
    (
        "models.cpe_gateway:HeldPppoeCredentials",
        "The PPPoE session's credentials as the reads return them. *password* is a ``Secret`` in"
        " the form the family gives it (``CLEAR``, ``DEVICE_STORED`` or ``UNREADABLE``), and is"
        " left out of ``repr``. *service_name* is ``None`` when the session accepts any access"
        " concentrator's service, and ``WanUnreported.NOT_REPORTED`` where the family does not"
        " publish it. ``testoperations.wan_connection.restore_request`` gives the credentials"
        " that write them back.",
    ),
    # wan-mode-split P4
    (
        "wan_connection:WanConnection.set_wan_connection",
        "A name the device does not hold is created where the family can create a connection"
        " under it, and raises ``KeyError`` otherwise; ``remove_wan_connection`` takes a created"
        " connection away. A write that creates states the interface beneath"
        " (``lower_interface``). ``AS_HELD``, for any part, raises ``KeyError`` for such a name"
        " in every family: nothing is held to keep.",
    ),
    (
        "wan_connection:WanConnection.remove_wan_connection",
        "Remove the connection *name*; paired read ``list_wan_connections``. The removal takes"
        " the connection whole, settings no read reports included: its PPPoE client with the"
        " credentials, its DHCP client, its static address, default route and resolvers, its IPv6"
        " part, and the tagged interface that carries its ``vlan``. It is refused only where the"
        " family cannot remove the connection, or where the result would not read back. Every"
        " object that answers to *name* is removed. What is not the connection's own stays: the"
        " interface beneath it, a tagged interface something else uses, the entry of the"
        " connection's name in a firewall zone or an interface list, and every route, rule or"
        " service that names the connection. None of them blocks the removal; what the device"
        " then does with them is its reaction. A connection whose read raises is removed all the"
        " same: the removal needs its name only. Writing a found record back"
        " (``set_wan_connection``) creates the connection again, over the interface it was on,"
        " with what the record states. Settings no read reports are not restored. A connection"
        " whose read gave its method or its IPv6 method as ``UNKNOWN``, or a part as"
        " ``NOT_REPORTED``, cannot be created again from that read; nor can an IPv6 part that was"
        " held switched off: such a connection is created with *ipv6* ``None``. The driver does"
        " not check what runs over the connection. Removing the one the test itself reaches the"
        " device over can cut off that access, and the acknowledgement with it. Raises"
        " ``KeyError`` if the device holds no connection *name*. A family that cannot create a"
        " connection refuses the member whole (``NotSupportedError``, nothing sent). A removal"
        " rejected at any step raises naming the step; the driver puts nothing back. The state is"
        " then the as-found connection where the family commits atomically, otherwise the steps"
        " applied before the rejection: parts of the connection may be left that no read reports."
        " The driver's docstring states the order of its steps.",
    ),
    # wan-mode-split P5
    (
        "wan_uplinks:",
        "the uplink name is the name ``get_uplinks()`` reports for the uplink, the device's own"
        " key for the uplink, and every member that takes or returns an uplink uses that name."
        " Where an interface carries one uplink, that key is the interface's name. Where an"
        " interface carries several, each is named by the device's own key of that uplink, never"
        " by a label. The name of an uplink therefore changes when a second uplink joins its"
        " interface, and changes back when it is alone again: a name read before such a change is"
        " read again after it.",
    ),
    (
        "wan_uplinks:",
        "The administrative switch is the exception (``WanLinkAdmin``).",
    ),
    (
        "wan_link_admin:WanLinkAdmin.bring_wan_down",
        "Bring down the uplink named *uplink*.",
    ),
    (
        "wan_link_admin:WanLinkAdmin.bring_wan_down",
        "Where the device holds a switch for the uplink alone, that switch is written. Where the"
        " switch is the interface's and the interface carries several uplinks, the write is sent"
        " and acts on all of them: each reads the switch in ``admin_enabled``, and the driver's"
        " docstring says so.",
    ),
    (
        "wan_link_admin:WanLinkAdmin.bring_wan_up",
        "Bring up the uplink named *uplink*.",
    ),
    (
        "wan_link_admin:WanLinkAdmin.bring_wan_up",
        "Where the device holds a switch for the uplink alone, that switch is written. Where the"
        " switch is the interface's and the interface carries several uplinks, the write is sent"
        " and acts on all of them: each reads the switch in ``admin_enabled``, and the driver's"
        " docstring says so.",
    ),
    # wan-mode-split P6
    (
        "wan_connection:WanConnection.set_wan_connection",
        "``lower_interface`` moves the connection to the named interface, its tag and IPv6 part"
        " included; ``None`` leaves it over no interface, and ``WanKeep.AS_HELD`` keeps the one"
        " it is on. Every request states one of the three. A family that states no such interface"
        " takes ``AS_HELD`` only (``NotSupportedError`` otherwise).",
    ),
    (
        "wan_connection:",
        "(mode, credentials, static addressing, tag, IPv6 part, the interface beneath)",
    ),
]


@pytest.mark.parametrize(
    ("path", "sentence"), GAINED, ids=[f"{i}-{path}" for i, (path, _) in enumerate(GAINED)]
)
def test_the_docstring_says(path: str, sentence: str) -> None:
    assert sentence in _doc(path)


LOST = [
    ("host_filter:HostFilter.block_host", "``None`` blocks at all times"),
    ("models.cpe_gateway:HostBlock", "*schedule* is"),
    ("usp_agent:UspAgent.set_controller", "get_controller"),
    ("usp_agent:UspAgent.set_controller", "as-found controller configuration"),
    ("models.tr069:AcsConfig", "no family returns a stored secret"),
    ("tr069_client:Tr069Client.set_acs", "``None`` on every read"),
    ("models.cpe_gateway:LanHost", "*ipv4_address*"),
    ("models.cpe_gateway:WanMode", "UNKNOWN"),
    ("models.cpe_gateway:WanMode", "It is a read value"),
    ("models.cpe_gateway:PppoeCredentials", "no family returns a stored secret"),
    ("wan_connection:WanConnection.set_wan_connection", "``None`` on every read"),
    ("wan_connection:WanConnection.get_wan_connection", "every secret ``None``"),
    ("wan_connection:WanConnection.list_wan_connections", "every secret ``None``"),
    ("models.networking:Secret", "so that later secrets"),
    ("wan_uplinks:", "the device's own key for the WAN interface"),
    ("wan_link_admin:WanLinkAdmin.bring_wan_down", "the WAN interface named"),
    ("wan_link_admin:WanLinkAdmin.bring_wan_up", "the WAN interface named"),
    ("nat_rules:NatRules.get_uplink_translation", "the WAN interface traffic leaves through"),
    ("models.router:UplinkTranslation", "the WAN interface traffic leaves through"),
]


@pytest.mark.parametrize(
    ("path", "sentence"), LOST, ids=[f"{i}-{path}" for i, (path, _) in enumerate(LOST)]
)
def test_the_docstring_no_longer_says(path: str, sentence: str) -> None:
    assert sentence not in _doc(path)


HELD_NOTHING = (
    "On a held connection, ``AS_HELD`` also keeps an untagged uplink, a connection over no"
    " interface and the absence of an IPv6 part, and sends nothing for them; for the service name"
    " of a connection that is not ``PPPOE`` it raises ``KeyError``."
)


def test_as_held_keeps_a_part_that_is_none() -> None:
    assert HELD_NOTHING in _doc("wan_connection:WanConnection.set_wan_connection")


def test_a_removal_of_a_held_address_does_not_raise_over_another() -> None:
    doc = _doc("dns_forwarder:DnsForwarder.remove_host_override")
    assert (
        "Raises ``KeyError`` where an override of that name is held only with another address:"
        " the address is part of the key." in doc
    )


def test_the_usp_tier_names_the_agents_controllers() -> None:
    doc = _doc("devices.cpe_gateway:CpeGatewayUspTier")
    assert "Adds the USP agent: the agent's controllers, the agent's own endpoint" in doc
    assert "controller endpoint" not in doc


def test_the_readme_excepts_a_host_block_from_the_mixed_state_rule() -> None:
    readme = " ".join((ROOT / "docs/archetypes/README.md").read_text(encoding="utf-8").split())
    assert (
        "while they differ the read raises naming them, and a write of the state sets every one."
        " Excepted are `HostFilter.list_host_blocks`, which reports each state in a record of its"
        " own, and `HostFilter.block_host`, which is refused over such a host." in readme
    )
    assert (
        "a case the function's docstring states as an exception"
        " (`InterfaceDhcp.set_interface_dhcp`, `ApplianceVlans.set_vlan`,"
        " `HostFilter.block_host`, `AccessLists.set_acl` over a missing or empty list, and it and"
        " `set_bound_list` over login lines that hold different lists)." in readme
    )


def test_question_12_names_an_uplink_by_its_own_key() -> None:
    questions = " ".join((ROOT / "docs/proposals/README.md").read_text(encoding="utf-8").split())
    assert (
        "an uplink is the interface the device names, or the uplink's own key where one"
        " interface carries several, and a label the device attaches to the uplink is an"
        " attribute." in questions
    )
