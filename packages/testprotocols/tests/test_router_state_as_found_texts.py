"""Router state as found: the texts of the contract (P12).

Proposal: ``docs/proposals/2027-01-01-router-state-as-found.md``, P12. Each row of its table is
pinned where it stands, and the sentence it replaces is pinned as gone. Row 19 was withdrawn.
"""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path

import pytest

_README = Path(__file__).resolve().parents[3] / "docs" / "archetypes" / "README.md"


def _doc(path: str) -> str:
    """The docstring at ``module:Name.member``, its whitespace collapsed."""
    module, _, name = path.partition(":")
    found: object = importlib.import_module(f"testprotocols.{module}")
    for part in name.split("."):
        found = getattr(found, part)
    return " ".join((inspect.getdoc(found) or "").split())


def _rule(name: str) -> str:
    """One of the "Driver-facing rules" (the bullet *name* opens), its whitespace collapsed."""
    text = _README.read_text("utf-8")
    start = text.index(f"\n- **{name}.**") + 1
    return " ".join(text[start : text.index("\n- **", start)].split())


@pytest.mark.parametrize(
    ("row", "rule", "text"),
    [
        (
            1,
            "Acknowledged calls",
            "A device can print messages of its own into a session. A read whose command echo, "
            "reply or prompt such a message interrupted is sent again, a bounded number of times, "
            "or raises; it is never parsed. A configuration line is never sent again for that "
            "reason: where the reply no longer shows whether the device took it, the write raises "
            "the no-acknowledgement error.",
        ),
        (
            2,
            "Acknowledged calls",
            "A warning beside a line the device applied is an acceptance. A driver lets a warning "
            "it does not know pass only where the family's form tells a warning from a refusal.",
        ),
        (
            3,
            "Undo",
            "A sentence of the family's documentation that covers the whole command line (one word "
            "in front of a command takes it away) is a cited removal form. The driver marks it "
            "`unverified:` until a device check.",
        ),
        (
            20,
            "Secrets",
            "Where the device stores a secret in a form the driver cannot compare with the clear "
            "one, writing the same clear secret again may send it again.",
        ),
    ],
)
def test_p12_the_driver_facing_rules(row: int, rule: str, text: str) -> None:
    assert text in _rule(rule), row


_TRACKING = (
    "``ReachabilityProbe.remove_probe`` takes it away with its probe, unless a static route names "
    "it."
)
_PROBE_MAY_BE_CONFIGURED = (
    "Where the family has no command for it, a probe may be configured for its duration; the "
    "driver then takes a number or name nothing holds and removes the probe whatever ends the "
    "call."
)
_CLIENT_CONNECTS = (
    " Where the command is a client of an application, the far end sees a client connect."
)
_ONE_INSTANCE = (
    "the switch covers the default instance, and raises where the same container is active in "
    "another instance too"
)


@pytest.mark.parametrize(
    ("row", "path", "text"),
    [
        (
            4,
            "reachability_probe:ReachabilityProbe.get_probe_state",
            "The result code of the latest run is a verdict of the family's own.",
        ),
        (
            5,
            "reachability_probe:ReachabilityProbe.remove_probe",
            "unless a static route names it. The driver's docstring states how it recognises one.",
        ),
        (5, "static_routes:StaticRoutes.add_static_route", _TRACKING),
        (5, "static_routes:StaticRoutes.remove_static_route", _TRACKING),
        (
            6,
            "reachability_probe:ReachabilityProbe.set_probe",
            "Such a rest is listed where the device's entry is already a probe of this record, and "
            "``remove_probe`` then takes it away. The driver's docstring names a rest that is not.",
        ),
        (
            7,
            "network_probe:NetworkProbe.tcp_can_connect",
            "The driver sends no data of its own on the connection. "
            + _PROBE_MAY_BE_CONFIGURED
            + _CLIENT_CONNECTS,
        ),
        (7, "network_probe:NetworkProbe.udp_can_reach", _PROBE_MAY_BE_CONFIGURED),
        (
            8,
            "firewall_zones:FirewallZones.remove_forwarding",
            "The pair of zones is the object. A policy that other pairs can name is another "
            "object.",
        ),
        (
            9,
            "models.switch:LinkAggregationGroup",
            "any *mode* the family has is accepted, the group is written without a port",
        ),
        (
            9,
            "models.switch:AggregationMode",
            "A write of ``LACP`` keeps the held side of the negotiation, as ``PAGP`` does.",
        ),
        (
            10,
            "site_to_site_vpn:SiteToSiteVpn.set_vpn_config",
            "``None`` is not reversible on a family that marks the participation by a value no "
            "field states; the driver's docstring names it. A configuration may be written over a "
            "participation that states no role.",
        ),
        (
            11,
            "operator_login:OperatorLogin.set_remote_login_auth",
            "Another mode over a line that reads ``OWN_ORDER`` is refused per value: no value "
            "writes the own order back.",
        ),
        (
            12,
            "aaa_client:AaaClient.test_server_reachable",
            "any protocol reply (accept, reject, or any other reply the device attributes to the "
            "server) counts as reachable",
        ),
        (
            13,
            "firewall_zones:FirewallZones.add_zone",
            "Where the family holds its zones in a named container, the member does not create "
            "one. The zone goes into the container that holds the zones; where none holds any, "
            "into the only one the device has. None, or several without a zone: refused per value.",
        ),
        (13, "firewall_zones:FirewallZones.set_zone_firewall_enabled", _ONE_INSTANCE),
        (13, "firewall_zones:FirewallZones.get_zone_firewall_enabled", _ONE_INSTANCE),
        (
            14,
            "pcap_capture:PcapCapture.start_capture",
            "*output_file* is a place the test run can read. A family or test bed without one "
            "refuses it per value. A copy the driver made on the device for the transfer is "
            "removed by the driver. A filter that the family can only hold for one address family "
            "is refused per value unless the filter names that family, by an address or by its "
            "protocol.",
        ),
        (
            15,
            "models.router:CellularState",
            "A status the device prints as not registered is ``False``. *plmn* is ``None`` where "
            "the printed digits do not show their number. Where several sessions are active, the "
            "one of the interface asked for is reported.",
        ),
        (
            16,
            "access_lists:AccessLists.get_acl",
            "For a missing or empty list this holds where the family documents, or a device shows, "
            "that the traffic passes; else the read raises, naming the slot.",
        ),
        (
            17,
            "access_lists:AccessLists.set_acl",
            "Writing that read back sends nothing, and the open part stays as the device holds it. "
            "In a list that differs from the read, the allow rule is written as the rule it is, "
            "and the driver's closing deny-all follows",
        ),
        (
            17,
            "access_lists:AccessLists.set_acl",
            "A found list with conditions no field states is put back by ``set_bound_list``.",
        ),
        (
            18,
            "interface_dhcp:InterfaceDhcp.set_interface_dhcp",
            "A change after which the server would start or stop serving another interface is "
            "refused per value, naming it, as the removal is.",
        ),
        (
            21,
            "snmp_agent:SnmpAgent.set_communities",
            "A community written back has the sources it had; which list holds them may differ.",
        ),
        (
            22,
            "nat_rules:NatRules.set_outbound_rules",
            "An exemption the device already holds alone may be written back.",
        ),
        (
            22,
            "ospf:Ospf.set_ospf_config",
            "An area left out goes whole, with settings no field states.",
        ),
        (
            22,
            "models.switch_routing:InterfaceDhcpConfig",
            "A key the device itself holds twice is no caller error when the found record is "
            "written back: the write is refused per value (``NotSupportedError``), naming the "
            'entries, as "Matched by key" of ``docs/archetypes/README.md`` says.',
        ),
        (
            22,
            "interface_dhcp:InterfaceDhcp.set_interface_dhcp",
            "A key the device itself holds twice is none (``InterfaceDhcpConfig``).",
        ),
        (
            22,
            "nat_rules:NatRules.set_outbound_rules",
            "A key the device itself holds twice is none: the found list written back is refused "
            "per value (``NotSupportedError``), naming the entries.",
        ),
        (
            23,
            "traffic_shaping:TrafficShaping.get_uplink_limits",
            "A family that marks no uplinks reports every routed interface.",
        ),
        (
            23,
            "traffic_shaping:TrafficShaping.set_shaping_rules",
            "Where a family's rules act only beside a limit, the driver's docstring says so.",
        ),
        (
            23,
            "traffic_shaping:TrafficShaping.set_uplink_bandwidth",
            "A limit asked over a held policy of the kind this member writes that states no limit "
            "(one that drops everything, say) raises the no-acknowledgement error: its content "
            "cannot be told as a limit. ``0`` in that direction is sent there, as the removal it "
            "is. A policy of another function in the slot is refused per value, "
            'naming it (``docs/archetypes/README.md``, "Shared-object scope").',
        ),
        (
            24,
            "routed_interfaces:RoutedInterfaces.set_interface",
            "an address the interface takes at run time (as a DHCP client, or negotiated by its "
            'session) is not a configured primary address and reads ``""``; writing ``""`` sends '
            "nothing for it, and the interface goes on taking its address.",
        ),
        (
            24,
            "models.switch_routing:RedundancyGroup",
            "A virtual address the group learns is not configured and reads the same.",
        ),
        (
            25,
            "port_status:PortStatus.get_port_status",
            "*name* may also be a logical interface (for example a loopback, a bridge or VLAN "
            "interface, a sub-interface, a tunnel or a bundle). A family that publishes no status "
            "for a logical interface refuses it per value. ``list_port_status`` lists the ports, "
            "and only a port it lists is a key of ``PortLink``.",
        ),
        (
            26,
            "aaa_client:AaaClient.add_server",
            "An address and port that a held server of the protocol already has, in the same "
            "instance, is refused per value, naming that server, on a family that cannot hold "
            "both.",
        ),
    ],
)
def test_p12_the_docstrings(row: int, path: str, text: str) -> None:
    assert text in _doc(path), row


@pytest.mark.parametrize(
    ("row", "path", "text"),
    [
        (5, "reachability_probe:ReachabilityProbe.remove_probe", "another line names it"),
        (5, "static_routes:StaticRoutes.add_static_route", "another line names it"),
        (5, "static_routes:StaticRoutes.remove_static_route", "another line names it"),
        (6, "reachability_probe:ReachabilityProbe.set_probe", "Such a rest is listed, and"),
        (7, "network_probe:NetworkProbe.tcp_can_connect", "read-only"),
        (7, "network_probe:NetworkProbe.tcp_can_connect", "without side effects"),
        (7, "network_probe:NetworkProbe.udp_can_reach", "a client connect"),
        (9, "models.switch:LinkAggregationGroup", "any *mode* is accepted"),
        (12, "aaa_client:AaaClient.test_server_reachable", "any other response"),
        (17, "access_lists:AccessLists.set_acl", "the same traffic treatment"),
        (17, "access_lists:AccessLists.set_acl", "Writing back a deny-all list"),
        (
            23,
            "traffic_shaping:TrafficShaping.set_uplink_bandwidth",
            "A write over a policy that is no limit",
        ),
        (24, "routed_interfaces:RoutedInterfaces.set_interface", "does not stop the client"),
    ],
)
def test_p12_the_replaced_sentences_are_gone(row: int, path: str, text: str) -> None:
    assert text not in _doc(path), row


def test_p12_the_port_listing_stays_as_released() -> None:
    assert _doc("port_status:PortStatus.list_port_status") == "Return status for every port."


# --- beside the table ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("row", "rule", "text"),
    [
        (
            18,
            "Shared-object scope",
            "Fifth, a DHCP change after which the server would start or stop serving another "
            "interface (`InterfaceDhcp.set_interface_dhcp`). The write is refused per value, "
            "naming that interface, as the removal is. *Why:* the ground of the first: the "
            "driver's own command would start or stop a service the caller did not name.",
        ),
        (
            23,
            "Shared-object scope",
            "A held policy of the kind `TrafficShaping.set_uplink_bandwidth` itself writes, which "
            "states no limit, is not such an object: its content cannot be told as a limit, and "
            'a limit asked over it raises the no-acknowledgement error ("Which error"), while `0` '
            "is sent as the removal it is.",
        ),
        (
            7,
            "No side effects",
            "A second stated exception: where the family has no command for a reachability check, "
            "`NetworkProbe` may configure a probe for the duration of the call. The driver takes a "
            "number or name nothing holds, and removes the probe whatever ends the call.",
        ),
    ],
)
def test_p12_the_rules_a_row_is_an_exception_to(row: int, rule: str, text: str) -> None:
    assert text in _rule(rule), row


def test_p2_the_implied_command_authorization_names_the_local_accounts_as_local() -> None:
    assert (
        "accepts only the order the held login order implies and refuses another per value. In "
        "that order the local accounts are ``LOCAL``, also where the login order holds "
        "``ALSO_AFTER_REFUSAL``."
    ) in _doc("operator_login:OperatorLogin.set_command_authorization")


def test_p3_any_held_server_may_be_named_by_its_identifier() -> None:
    assert (
        "On a write a ``ServerById`` may name any held server; one the device does not hold raises "
        "``KeyError`` first"
    ) in _doc("models.radius:ServerById")


def test_p3_a_name_two_held_servers_carry_is_refused_on_a_write() -> None:
    assert (
        "A name that two held servers carry is refused per value on a write, naming each "
        "*server_id*."
    ) in _doc("models.radius:ServerById")


def test_p11_a_test_sees_whether_a_rollback_restarted() -> None:
    assert (
        "A test calls ``wait_for_boot``, which waits for the new start where the baseline was "
        "recorded, and then sees by the uptime (``DeviceHealth.get_seconds_uptime``) whether the "
        "device restarted."
    ) in _doc("device_lifecycle:DeviceLifecycle.rollback_image")


def test_p12_a_list_is_written_over_a_missing_or_empty_one() -> None:
    doc = _doc("access_lists:AccessLists.set_acl")
    assert (
        "Where a slot of *binding* names a missing or empty list and ``get_acl`` raises over it, a"
        " non-empty *rules* is written all the same and takes the place of that list in the slot"
        in doc
    )
    readme = " ".join(_README.read_text("utf-8").split())
    assert "`AccessLists.set_acl` over a missing or empty list" in readme


def test_p12_an_update_to_an_address_another_server_holds_is_refused() -> None:
    assert "an address and port that another held server has are refused as there" in _doc(
        "aaa_client:AaaClient.update_server"
    )
