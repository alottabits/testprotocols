"""Pins of the change ``docs/proposals/2026-12-25-router-and-switch-records.md``.

The texts each item gives a docstring, the ones it replaces, and the shape of what it adds or
changes, P1 to P15; then the documents and registers that repeat them.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
from enum import Enum, StrEnum
from pathlib import Path
from typing import get_args

import pytest
import testprotocols
from testprotocols import models
from testprotocols.aaa_client import AaaClient
from testprotocols.models.radius import AaaProtocol, AaaServerConfig, ServerById
from testprotocols.models.router import (
    FlowExportConfig,
    FlowExportProtocol,
    PortLinkConfig,
    RemoteLoginAuth,
    RemoteLoginAuthKind,
)
from testprotocols.models.sdwan_appliance import (
    DhcpOption,
    DhcpOptionType,
    DhcpReservation,
    DiscardNotice,
    StaticRoute,
)
from testprotocols.models.switch import (
    AccessPolicyType,
    AggregationMode,
    PortMode,
    PortQosRule,
    QosRule,
    SwitchPort,
)
from testprotocols.models.switch_routing import InterfaceDhcpConfig
from testprotocols.operator_login import (
    LOCAL_ACCOUNTS,
    NO_CHECK,
    AccountingScope,
    AccountingServer,
    DevicePassword,
    LocalAccounts,
    LoginSource,
    NoCheck,
    OperatorLogin,
)
from testprotocols.switch_qos import SwitchQos

ROOT = Path(__file__).resolve().parents[3]


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(module: str, qualname: str) -> str:
    obj: object = importlib.import_module(f"testprotocols.{module}")
    for part in qualname.split(".") if qualname else ():
        obj = getattr(obj, part)
    return " ".join((inspect.getdoc(obj) or "").split())


def _field(cls: type, name: str) -> dataclasses.Field[object]:
    return {f.name: f for f in dataclasses.fields(cls)}[name]


#: item, module, object, a text its docstring states.
GAINED: list[tuple[str, str, str, str]] = [
    (
        "P1",
        "models.switch",
        "AccessPolicyType",
        "Port-level admission-control policy.",
    ),
    (
        "P1",
        "models.switch",
        "AccessPolicyType",
        "``OPEN``: no admission control by address or by authentication. ``MAC_ALLOW_LIST`` and "
        "``STICKY_MAC``: the port admits listed or learned MAC addresses, and no server is "
        "asked. ``DOT1X``: 802.1X only. ``MAC_AUTH``: an AAA server decides on the client's MAC "
        "address, and 802.1X is not used. ``DOT1X_OR_MAC_AUTH``: either method admits the "
        "client; which is tried first is not stated. ``BLOCKED``: the policy admits nobody, "
        "while the port itself stays switched on (``SwitchPort.enabled`` is another setting).",
    ),
    (
        "P1",
        "port_security",
        "PortSecurity.set_access_policy",
        "An allow list, a *max_macs* or a *sticky* the family cannot hold beside the type (an "
        "allow list beside ``DOT1X``, say) is refused per value, with nothing sent; it is never "
        "left out silently.",
    ),
    (
        "P1",
        "port_security",
        "PortSecurity.set_access_policy",
        "Writing a type takes away every form of access control the type does not name, so the "
        "port reads back as written: ``DOT1X`` switches MAC authentication off, and ``OPEN`` "
        "removes 802.1X, MAC authentication, the allow list and address learning. *max_macs* is "
        "a field of its own and is written as given.",
    ),
    (
        "P1",
        "port_security",
        "PortSecurity.set_access_policy",
        "Writing ``DOT1X_OR_MAC_AUTH`` keeps the order the port holds between the two methods. "
        "For a port that holds none, the driver's docstring states the order it writes, with "
        "its source.",
    ),
    (
        "P1",
        "port_security",
        "PortSecurity.set_access_policy",
        "A write rejected at any step raises naming the step; the driver puts nothing back. The "
        "state is then the as-found policy where the family commits atomically, otherwise the "
        "steps applied before the rejection.",
    ),
    (
        "P1",
        "port_security",
        "PortSecurity.get_access_policy",
        "A combination no member of ``AccessPolicyType`` names (both methods required, say) "
        "raises the no-acknowledgement error naming the port and the settings; it never reads "
        "as the nearest member.",
    ),
    (
        "P2",
        "models.switch",
        "SwitchPort",
        "On a trunk, ``allowed_vlans`` is the set of VLANs the port carries, and ``[]`` means "
        "every VLAN. ``allows_no_vlan=True`` means that the trunk's list is held empty and the "
        "port carries no VLAN of the list; ``allowed_vlans`` is then ``[]``. "
        "``allows_no_vlan=True`` with a non-empty ``allowed_vlans``, or on a port whose mode is "
        "not ``PortMode.TRUNK``, is malformed (``ValueError``). A port that is no trunk reads "
        "``False``. A family that cannot hold a trunk with an empty list refuses ``True`` per "
        "value.",
    ),
    (
        "P3",
        "models.switch",
        "AggregationMode",
        "Link-aggregation negotiation mode.",
    ),
    (
        "P3",
        "models.switch",
        "AggregationMode",
        "``STATIC``: the group does not negotiate. ``LACP`` and ``PAGP``: it negotiates with "
        "that protocol, whether this side starts the negotiation or only answers. A write of "
        "``PAGP`` keeps the side the group holds; for a group that holds none, the driver's "
        "docstring states which side it writes. A write of ``LACP`` keeps the held side of the "
        "negotiation, as ``PAGP`` does. A family without the protocol refuses the value.",
    ),
    (
        "P4",
        "models.switch",
        "PortQosRule",
        "A QoS rule as it applies to one port. ``managed`` is ``True`` where the rule is an "
        "entry of the list ``SwitchQos.set_rules`` manages, and ``False`` where it is in "
        "another list. The record is read only; no member takes it.",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_port_rules",
        "Return the rules of every list bound to *port*, or to the whole switch, that act on "
        "the port, whoever made them, in the order in which the device evaluates them.",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_port_rules",
        "The rules come from any list the device applies to the port: its own, one several "
        "ports share, or one for the whole switch. A rule held switched off is returned in its "
        "place, with ``enabled=False``. Where a list on the port takes the place of a "
        "switch-wide one, only the list that acts is returned. ``[]`` means that no such rule "
        "applies. Rules bound to a VLAN or a routed interface can also mark the port's traffic. "
        "They are not the port's and are not returned, and no member reads them (``GAPS.md``); "
        "the driver's docstring says where the family has them.",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_port_rules",
        "The read raises the no-acknowledgement error, naming the port and the rule or lists, "
        "where a rule that applies cannot be stated by ``QosRule``, or where two lists apply "
        "and the family's documentation does not say in which order. Another port's read is not "
        "affected. Raises ``KeyError`` for a port the switch does not have.",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_rules",
        "Return the one rule list ``set_rules`` manages. Other lists the switch holds are not "
        "in it; the driver's docstring says how it knows the managed list. ``get_port_rules`` "
        "reports the rules of every list on a port.",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_rule_ports",
        "Return the scope the list ``set_rules`` manages takes effect on, as ``set_rules`` sets "
        "it.",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.set_rules",
        "This member manages one rule list and one port set; the write replaces the list and "
        "the scope together. A list the switch holds beside it is left as held. With a "
        "non-empty rule list, where a port of the requested scope holds another list, and "
        "the managed one could take effect there "
        "only by replacing it, the write is refused per value (``NotSupportedError``), naming "
        "the port and that list, and nothing is sent. The way out is a port list without that "
        "port; no function of ``SwitchQos`` removes the other list. "
        "``PortScope.ALL`` covers every port, so one such port is enough. Where the other list "
        "is bound to the whole switch, no port list avoids it: a port the managed list is not on "
        "already is refused, and the refusal says that no port list avoids it. A scope the "
        "managed list already holds displaces nothing, so "
        "writing it again is sent.",
    ),
    (
        "P5",
        "models.router",
        "PortLinkConfig",
        "*speeds_mbps* are speeds in Mbit/s, a set without an order. With "
        "``auto_negotiate=True`` they are the speeds the port advertises, an empty set meaning "
        "no restriction, and *duplex* is the only duplex mode advertised, ``None`` meaning no "
        "restriction. ``auto_negotiate=False``: the configuration switches negotiation off.",
    ),
    (
        "P5",
        "port_link",
        "PortLink.set_port_link",
        "``PortLinkConfig`` states what its values mean with negotiation on and off. A family "
        "that can restrict negotiation to one speed only refuses several per value.",
    ),
    (
        "P5",
        "port_link",
        "PortLink.get_port_link",
        "with an empty ``speeds_mbps`` and ``duplex=None``",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "In server mode *network* (a CIDR) is the pool's subnet and *gateways* the default "
        "gateways the server hands out, in order, the first preferred; ``[]`` beside a "
        "*network* means that it hands out none. In the other modes *network* is ``None`` and "
        "*gateways* is ``[]``. A family whose pool holds fewer gateways than given refuses the "
        "list per value.",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "On a family whose server hands out an address of its own where its pool names no "
        "gateway, the read reports that address. ``[]`` is written there in the form that turns "
        "this off, and refused per value where the family has no such form.",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "Without a *network* the driver derives the pool from the interface's address: the "
        "interface's subnet, and the interface's own address as the gateway. ``gateways=[]`` "
        'does not mean "none" there.',
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "Gateways without a *network* are invalid input, ``ValueError`` before any I/O.",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "``None`` means the widest range the device's own form holds in the pool subnet "
        "(*network* when given, otherwise the interface's), minus the reserved ranges. Whether "
        "that range includes the gateways' own addresses is the family's, and the driver's "
        "docstring states it. A test that needs exact bounds gives them.",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.set_interface_dhcp",
        "In server mode with a *network*, the pool is that *network* with *gateways*, written "
        "as given; ``[]`` makes it a pool that hands out no gateway. Without a *network* (the "
        "deprecated form, ``InterfaceDhcpConfig``), the pool is the interface's subnet and "
        "hands out the interface's own address as the gateway. Gateways without a *network* are "
        "invalid input: ``ValueError`` before any device I/O.",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.set_interface_dhcp",
        "``DISABLED`` takes several steps; a step rejected raises naming it.",
    ),
    (
        "P7",
        "models.sdwan_appliance",
        "DhcpReservation",
        "``enabled`` is the reservation's own switch as configured: ``False`` means the device "
        "holds the reservation switched off by its own setting; ``True`` otherwise, also on a "
        "family whose reservations have no such setting. A family without the switch refuses "
        "``False`` per value. It is not part of the key.",
    ),
    (
        "P7",
        "models.sdwan_appliance",
        "DhcpOption",
        "``enabled`` is the option's own switch as configured: ``False`` means the device holds "
        "the option switched off by its own setting; ``True`` otherwise, also on a family whose "
        "options have no such setting. A family without the switch refuses ``False`` per value. "
        "It is not part of the key.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "DiscardNotice",
        "Whether the device tells the sender that a discard route dropped its packet. ``SENT``: "
        "it is set to send an ICMP unreachable message; it may limit their rate. ``SILENT``: it "
        "sends none. ``UNSTATED``: the record does not say which.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "``discard=True`` is a route with no next hop: the device drops the traffic. "
        "``gateway`` and ``interface`` are then both ``None``; one given with ``discard=True`` "
        "is malformed (``ValueError``) in every family. So are both ``None`` with "
        "``discard=False``, unless ``gateway_learned`` is ``True`` or ``gateway_vrf`` names "
        "another instance. A family that writes the route as a next hop through a null "
        "interface reads it as ``discard=True`` and refuses that interface's name in ``interface`` "
        "per value, naming ``discard``. A family that has no such route refuses ``True`` per "
        "value.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "``discard_notice`` says whether the sender is told. It is given exactly when "
        "``discard`` is ``True``: ``None`` means that the entry is no discard route, and any "
        "other combination is malformed (``ValueError``) in every family. It is not part of the "
        "key.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "A read gives ``UNSTATED`` only where neither the held configuration nor the family's "
        "documentation shows which applies; the driver's docstring says so and names the open "
        "question. In a request ``UNSTATED`` has the same meaning: the caller makes no "
        "statement. The driver writes the route and touches no setting that decides the notice. "
        "A family takes exactly the values its read can give for such a route and refuses the "
        "others per value, so every entry a read returned can be written again and reads the "
        "same.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "The discard route of a destination is the entry whose ``gateway`` and ``interface`` "
        "are both ``None``, whose ``gateway_learned`` is ``False`` and whose ``gateway_vrf`` is "
        "``GatewayVrf.SAME_AS_ROUTE``; no other entry has that key, so ``discard`` adds no "
        "argument to a removal.",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.add_static_route",
        "An entry whose ``gateway`` and ``interface`` are both ``None`` is malformed "
        "(``ValueError``) unless ``discard`` or ``gateway_learned`` is ``True``, or "
        "``gateway_vrf`` names another instance.",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.add_static_route",
        "``discard_notice`` is a non-key field: where the destination already holds a discard "
        "route, writing the other value changes that route and adds no second one. On a family "
        "where one setting decides the notice for every discard route (a setting of the null "
        "interface, say), a value other than the one in effect is written there, and every "
        "other discard route reads the new value too; the driver states that reach in a "
        '``lossy:`` line ("Shared-object scope"), which also names the order of the two '
        "steps. A value equal to the one in effect leaves the setting alone.",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.add_static_route",
        "Writing that setting is one of the steps the failure outcome covers. After a rejection "
        "the setting and the entry are as found where the family commits atomically; otherwise "
        "the steps applied before the rejection stay, the setting included where it was written "
        "first.",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.remove_static_route",
        "``gateway=None`` with ``interface=None`` names the discard route of the destination, "
        "whatever its ``discard_notice``, and with ``gateway_learned=True``",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.remove_static_route",
        "A setting that decides the notice for every discard route stays as held.",
    ),
    (
        "P9",
        "models.radius",
        "AaaProtocol",
        "Deliberately a plain ``Enum``, not a ``StrEnum``: as a login source it never compares "
        "equal to a server name.",
    ),
    (
        "P9",
        "operator_login",
        "NoCheck",
        "The entry of a login or authorization order that admits without a check. A plain "
        "``Enum``: it never compares equal to a server name.",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin",
        "An ``AaaProtocol`` in an order means every server of that protocol the device holds "
        "switched on, in the order the device tries them, a server registered later included. "
        "It is read and accepted with no server registered. ``AaaClient.set_server_order`` sets "
        "which of them is asked first. ``NO_CHECK`` means that an operator, or a command, that "
        "reaches this entry is admitted without a check; nothing after it is tried. It is not "
        "``None`` (nothing configured), and it is not ``RemoteLoginAuth.NONE``, the mode of one "
        "line. A family whose form takes it as the last entry only refuses another place per "
        "value.",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin",
        "One held order has one reading: each entry is reported in the form the device stores. "
        "A protocol the device stores reads as its ``AaaProtocol``, never as the names of the "
        "servers behind it. On a family whose order names protocols and never servers, a server "
        "name is refused per value (``NotSupportedError``), registered or not, and the message "
        "names the ``AaaProtocol`` to write. On a family whose order names servers, or a "
        "scheme, template or group that stands for one registered server, the read reports the "
        "server's name, and an ``AaaProtocol`` is refused per value, the message asking for "
        "server names. A family that stores both forms takes both. This holds for each order by "
        "itself: the login order, command authorization and accounting of one family can differ "
        "in form.",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin.get_login_order",
        "Where the order names servers and the family tries them in its one order for the "
        "protocol (``AaaClient.get_server_order(protocol)`` returns a list), it reports them in "
        "that order, so the two members read one device list. An ``AaaProtocol`` entry says "
        "nothing of the order among its servers.",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin.set_login_order",
        "Where the login order names servers and the family holds one order for the servers of "
        "a protocol",
    ),
    (
        "P9",
        "operator_login",
        "",
        "each expressed as an ordered list of sources: servers registered on the device's "
        "``AaaClient`` registry, by name (``ServerById`` for one a name does not single out), or "
        "a whole protocol",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin.set_login_order",
        "Each entry is a ``LoginSource``: a server registered on ``AaaClient`` (its name or a "
        "``ServerById``), a ``LocalAccounts``, a ``DevicePassword``, an ``AaaProtocol`` or "
        "``NO_CHECK``;",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin.set_command_authorization",
        "(``LoginSource`` entries)",
    ),
    (
        "P10",
        "operator_login",
        "AccountingScope",
        "What an accounting record reports: ``SESSIONS``, that an operator logged in or out; "
        "``COMMANDS``, each command an operator ran.",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.get_accounting",
        "Return the servers *scope* is accounted to. ``[]`` means that it is accounted to no "
        "server, whether nothing is configured or accounting is explicitly off. Each entry is "
        "reported in the form the device stores, as in the login order (class docstring): a "
        "whole protocol reads as its ``AaaProtocol``, which is not ``[]``, also while no server "
        "of the protocol is registered.",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.get_accounting",
        "*level* belongs to ``COMMANDS``. With ``SESSIONS`` it is ``None``, a session having no "
        "level; a number is a caller error (``ValueError``). It stays required in both.",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.set_accounting",
        "Replace the servers *scope* is accounted to: registered servers (by name, or as a "
        "``ServerById``), or a whole protocol. A family that stores one form only refuses the "
        "other per value, naming the form it takes. With ``COMMANDS``, ``level=None`` writes "
        "every privilege level the family accounts separately. ``[]`` ends the accounting of "
        "*scope* and leaves the other scope as held. A ``LocalAccounts``, a ``DevicePassword`` "
        "and ``NO_CHECK`` are no accounting servers and are malformed (``ValueError``). Which of "
        "several servers get a record, the first that answers or each, is the family's, and the "
        "driver's docstring states it.",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.set_accounting",
        "A family that does not account *scope* refuses a non-empty list per value; its read "
        "gives ``[]``. Where the cited pages do not show whether the family accounts *scope*, "
        "both members raise ``NotSupportedError``, saying so. On a family that holds one "
        "server list for both scopes, a write of one "
        "scope's servers changes the other's as well: the write is sent and the driver states "
        'it in a ``lossy:`` line ("Shared-object scope"). ``[]`` there switches off the scope '
        "alone, and the list goes with the last one.",
    ),
    (
        "P11",
        "models.router",
        "RemoteLoginAuthKind",
        "``OWN_ORDER``: the line uses a login order of its own, which ``get_login_order`` does "
        "not report. The request enum has no such member, since the contract does not write "
        "that order.",
    ),
    (
        "P11",
        "operator_login",
        "OperatorLogin.set_remote_login_auth",
        "and ``OWN_ORDER`` and ``UNKNOWN`` to ``AS_HELD``",
    ),
    (
        "P12",
        "models.radius",
        "AaaServerConfig",
        "*acct_secret* is the secret the server's accounting uses where it is another one than "
        "*secret*. ``None`` means that *secret* serves both: the family holds one, or it holds "
        "two that are equal in the form it gives. Where it holds two and the forms cannot be "
        "compared, the accounting secret is reported in its form. *acct_secret* is left out of "
        "``repr``.",
    ),
    (
        "P12",
        "models.radius",
        "AaaServerConfig",
        "For a server held without a port, it is the port the device uses, by its "
        "documentation, which can differ from the protocol's default. Where no document prints "
        "the default of a port held so, the read raises the no-acknowledgement error, naming "
        "the server and the port.",
    ),
    (
        "P12",
        "aaa_client",
        "AaaClient.add_server",
        "*acct_secret* is as *secret*, for accounting; ``None`` writes *secret* for both. A "
        "family that holds one secret per server refuses another value per value. A server is "
        "put back with ``acct_secret=found.acct_secret``. With ``port=None`` the protocol's "
        "default is sent as a number, so the device's own default never applies.",
    ),
    (
        "P12",
        "aaa_client",
        "AaaClient.update_server",
        "*acct_secret* ``None`` changes nothing of its own: a new *secret* also becomes the "
        "accounting secret where the entry's ``acct_secret`` reads ``None``, and leaves a "
        "separate one as held.",
    ),
    (
        "P13",
        "models.router",
        "FlowExportConfig",
        "``interfaces=()`` means that the export is held and no interface feeds it, never "
        '"every interface". A family that cannot hold such an export refuses it per value. '
        "Removal is ``set_flow_export(None)``.",
    ),
    (
        "P13",
        "flow_export",
        "FlowExport.set_flow_export",
        "``interfaces=()`` means that the export is held and no interface feeds it, never "
        '"every interface". A family that cannot hold such an export refuses it per value. '
        "Removal is ``set_flow_export(None)``.",
    ),
    (
        "P13",
        "flow_export",
        "FlowExport.set_flow_export",
        "*source*, *source_interface* or *sampling_rate* ``None`` writes the device's default: "
        "a value held from before is taken away. The driver's docstring states the default rate.",
    ),
    (
        "P13",
        "flow_export",
        "FlowExport.get_flow_export",
        "``sampling_rate`` is the rate in effect, the device's default included, and ``1`` "
        "where every packet is counted. It is ``None`` only where the family holds the rate on "
        "the interface and no interface feeds the export. Interfaces with different rates raise "
        "the no-acknowledgement error naming them. ``source`` and ``source_interface`` are both "
        "``None`` where no source is set and the device chooses one. A source held in a form "
        "neither field states raises, naming it.",
    ),
    (
        "P14",
        "gateway_redundancy",
        "GatewayRedundancy",
        "A driver that does not cover the IPv6 groups refuses ``IpFamily.V6`` per value, leaves "
        "those groups out of ``list_groups``, keeps them as held on every write, and says so.",
    ),
    (
        "P14",
        "gateway_redundancy",
        "GatewayRedundancy.list_groups",
        "Return every redundancy group, of every kind and address family",
    ),
    (
        "P14",
        "models.switch_routing",
        "RedundancyGroup",
        "An address of the other family in *virtual_ip* or *secondary_virtual_ips* is malformed "
        "(``ValueError``).",
    ),
    (
        "P15",
        "models.sdwan_appliance",
        "BgpNeighbor",
        "A neighbour is identified by *peer_ip* within the configuration, compared by value. "
        "The same address twice in one request is a caller error (``ValueError``).",
    ),
    (
        "P15",
        "models.switch_routing",
        "OspfInterfaceSettings",
        "A statement is identified by *interface* and *area* within the configuration, the area "
        "compared by value. The same pair twice in one request is a caller error "
        "(``ValueError``). One interface in two areas is two statements; a family that holds an "
        "interface in one area only refuses the second per value.",
    ),
    (
        "P15",
        "models.switch_routing",
        "OspfConfig",
        "Area IDs are compared by value: ``0`` and ``0.0.0.0`` are one area, and a read gives "
        "the dotted form. *areas* is a set.",
    ),
    (
        "P15",
        "models.switch_routing",
        "OspfInterfaceSettings",
        "Area IDs are compared by value: ``0`` and ``0.0.0.0`` are one area, and a read gives "
        "the dotted form.",
    ),
    (
        "P15",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "*dns_servers* is ordered, the first preferred. *relay_targets* and *reserved_ranges* "
        "are sets: their order has no meaning.",
    ),
    (
        "P15",
        "models.sdwan_appliance",
        "VlanConfig",
        "*dns_servers* is ordered, the first preferred. *relay_targets* and *reserved_ranges* "
        "are sets: their order has no meaning.",
    ),
    (
        "P15",
        "models.sdwan_appliance",
        "BgpConfig",
        "*advertised_networks* is a set, compared by value.",
    ),
    (
        "P15",
        "models.router",
        "SnmpCommunity",
        "A community is identified by its string. The same string twice in one request is a "
        "caller error (``ValueError``). Two ``DEVICE_STORED`` forms of one string may differ, "
        "and the driver's docstring says whether it can tell; where it cannot, the device "
        "decides.",
    ),
    (
        "P15",
        "ospf",
        "Ospf.set_ospf_config",
        "There the removal takes several steps; a step rejected raises naming it,",
    ),
    (
        "P15",
        "device_lifecycle",
        "DeviceLifecycle.reset",
        "On a family that boots from a saved configuration, what was written and not saved is "
        "lost; the driver never saves as part of a reset.",
    ),
    (
        "P15",
        "ospf",
        "Ospf.set_ospf_config",
        "area IDs read in the dotted form;",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.set_accounting",
        "``set_accounting([], scope=…, level=…)``",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.set_rules",
        "With a non-empty rule list, where a port of the requested scope holds another list, "
        "and the managed one could take effect there only by replacing it, the write is "
        "refused per value",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.set_rules",
        "A scope the managed list already holds displaces nothing, so writing it again is sent.",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.add_static_route",
        "A family that cannot hold a discard route beside a next hop for one destination (one"
        " route object, or one entry, per destination) refuses the add of either per value "
        "(``NotSupportedError``) while the other is held, naming it.",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.add_static_route",
        "A field a discard route of the family cannot hold (a *probe*, a *tag*) is refused per"
        " value on such a route.",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.set_accounting",
        "Where the cited pages do not show whether the family accounts *scope*, both members "
        "raise ``NotSupportedError``, saying so.",
    ),
    (
        "P12",
        "aaa_client",
        "AaaClient.update_server",
        "pass *secret* with the change; the same holds for a separate *acct_secret*.",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin.set_login_order",
        "On a family whose order names servers, raises KeyError for a name that is not registered.",
    ),
    (
        "P2",
        "models.switch",
        "SwitchPort",
        "The driver's docstring states whether the untagged native VLAN still passes on a "
        "trunk with an empty list.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "One static route entry: a destination and one next hop, or none, for a discard route.",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "one destination and one next hop, or none, for a discard route.",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.get_interface_dhcp",
        "``None`` where the pool is the widest range (``InterfaceDhcpConfig``)",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "With a *network* the driver writes it and *gateways* as the pool and does not check "
        "them against the interface's address",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "A family whose entry always names an exit interface reads it on every entry with a "
        "next hop and, for such an entry, refuses ``interface=None`` per value",
    ),
]

#: item, module, object, a text its docstring no longer states.
GONE: list[tuple[str, str, str, str]] = [
    ("P4", "switch_qos", "SwitchQos.set_rules", "no way out"),
    (
        "P1",
        "models.switch",
        "AccessPolicyType",
        "(open, MAC-based, or 802.1X)",
    ),
    (
        "P3",
        "models.switch",
        "AggregationMode",
        "(LACP or static)",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.set_rules",
        "The switch holds one rule list and one port set",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_rules",
        "GAPS.md",
    ),
    (
        "P4",
        "switch_qos",
        "SwitchQos.get_rules",
        "those named below",
    ),
    (
        "P5",
        "port_link",
        "PortLink.set_port_link",
        "both are then required",
    ),
    (
        "P5",
        "port_link",
        "PortLink.get_port_link",
        "both values",
    ),
    (
        "P5",
        "models.router",
        "PortLinkConfig",
        "both values",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "*gateway*",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "Both or neither",
    ),
    (
        "P6",
        "models.switch_routing",
        "InterfaceDhcpConfig",
        "the whole pool subnet",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.set_interface_dhcp",
        "*gateway*",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.set_interface_dhcp",
        "One of the two given without the other",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.set_interface_dhcp",
        "the interface's server or relay lines, the pool, then",
    ),
    (
        "P6",
        "interface_dhcp",
        "InterfaceDhcp.get_interface_dhcp",
        "the whole subnet",
    ),
    (
        "P8",
        "models.sdwan_appliance",
        "StaticRoute",
        "At least one of the two is given",
    ),
    (
        "P8",
        "static_routes",
        "StaticRoutes.list_static_routes",
        "discard or blackhole",
    ),
    (
        "P9",
        "operator_login",
        "OperatorLogin.set_login_order",
        "is a server name registered on ``AaaClient`` or",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.get_accounting",
        "operator sessions and commands are accounted to",
    ),
    (
        "P10",
        "operator_login",
        "OperatorLogin.set_accounting",
        "it stays valid",
    ),
    (
        "P13",
        "models.router",
        "FlowExportConfig",
        "An empty *interfaces* is a caller error",
    ),
    (
        "P13",
        "flow_export",
        "FlowExport.set_flow_export",
        "An empty *interfaces* is a caller error",
    ),
    (
        "P13",
        "flow_export",
        "FlowExport.set_flow_export",
        "reads back as the value the device holds",
    ),
    (
        "P14",
        "gateway_redundancy",
        "GatewayRedundancy.list_groups",
        "a group of IPv6 addresses",
    ),
    (
        "P15",
        "ospf",
        "Ospf.set_ospf_config",
        "a device that renders area IDs dotted",
    ),
    (
        "P15",
        "ospf",
        "Ospf.set_ospf_config",
        "the removal takes two steps",
    ),
]


@pytest.mark.parametrize(("item", "module", "qualname", "text"), GAINED)
def test_the_docstring_states_the_text(item: str, module: str, qualname: str, text: str) -> None:
    assert text in _doc(module, qualname), item


@pytest.mark.parametrize(("item", "module", "qualname", "text"), GONE)
def test_the_docstring_no_longer_states(item: str, module: str, qualname: str, text: str) -> None:
    assert text not in _doc(module, qualname), item


def test_p1_access_policy_type_members() -> None:
    assert [(m.name, m.value) for m in AccessPolicyType] == [
        ("OPEN", "open"),
        ("MAC_ALLOW_LIST", "mac_allow_list"),
        ("STICKY_MAC", "sticky_mac"),
        ("DOT1X", "dot1x"),
        ("MAC_AUTH", "mac_auth"),
        ("DOT1X_OR_MAC_AUTH", "dot1x_or_mac_auth"),
        ("BLOCKED", "blocked"),
    ]


def test_p2_a_trunk_that_carries_no_vlan() -> None:
    field = _field(SwitchPort, "allows_no_vlan")
    assert (field.type, field.default, field.kw_only) == ("bool", False, True)
    port = SwitchPort("1", PortMode.TRUNK, allows_no_vlan=True)
    assert port.allowed_vlans == [] and port != SwitchPort("1", PortMode.TRUNK)


def test_p3_aggregation_mode_members() -> None:
    assert [(m.name, m.value) for m in AggregationMode] == [
        ("LACP", "lacp"),
        ("STATIC", "static"),
        ("PAGP", "pagp"),
    ]


def test_p4_port_rules() -> None:
    assert [(f.name, f.type) for f in dataclasses.fields(PortQosRule)] == [
        ("rule", "QosRule"),
        ("managed", "bool"),
    ]
    entry = PortQosRule(QosRule("voice", None), managed=False)
    with pytest.raises(dataclasses.FrozenInstanceError):
        entry.managed = True  # type: ignore[misc]
    signature = inspect.signature(SwitchQos.get_port_rules)
    assert list(signature.parameters) == ["self", "port"]
    assert signature.parameters["port"].annotation == "str"
    assert signature.return_annotation == "list[PortQosRule]"


def test_p5_several_advertised_speeds() -> None:
    assert [(f.name, f.type, f.default) for f in dataclasses.fields(PortLinkConfig)] == [
        ("auto_negotiate", "bool", dataclasses.MISSING),
        ("speeds_mbps", "frozenset[int]", frozenset()),
        ("duplex", "Duplex | None", None),
    ]
    assert PortLinkConfig(True, frozenset({100, 1000})) == PortLinkConfig(
        True, speeds_mbps=frozenset({1000, 100})
    )


def test_p6_several_gateways_or_none() -> None:
    names = [f.name for f in dataclasses.fields(InterfaceDhcpConfig)]
    assert "gateway" not in names
    assert names[names.index("network") + 1] == "gateways"
    assert _field(InterfaceDhcpConfig, "gateways").type == "list[str]"
    assert InterfaceDhcpConfig("vlan10").gateways == []


@pytest.mark.parametrize("cls", [DhcpOption, DhcpReservation])
def test_p7_own_switch(cls: type) -> None:
    field = dataclasses.fields(cls)[-1]
    assert (field.name, field.type, field.default, field.kw_only) == ("enabled", "bool", True, True)


def test_p7_released_positional_forms_stay_valid() -> None:
    assert DhcpOption(66, DhcpOptionType.TEXT, "tftp").enabled is True
    assert DhcpReservation("00:00:5e:00:53:01", "192.0.2.10", "printer").enabled is True


def test_p8_discard_route() -> None:
    assert issubclass(DiscardNotice, StrEnum)
    assert [(m.name, m.value) for m in DiscardNotice] == [
        ("SENT", "sent"),
        ("SILENT", "silent"),
        ("UNSTATED", "unstated"),
    ]
    assert _field(StaticRoute, "discard").type == "bool"
    assert _field(StaticRoute, "discard_notice").type == "DiscardNotice | None"
    routed = StaticRoute(destination_cidr="198.51.100.0/24", gateway="192.0.2.1", interface=None)
    assert routed.discard is False and routed.discard_notice is None
    # The non-key fields an add updates in place name the notice.
    assert "``enabled``, ``discard_notice``) in place" in _doc(
        "static_routes", "StaticRoutes.add_static_route"
    )


def test_p9_sources_never_equal_a_server_name() -> None:
    assert set(get_args(LoginSource)) == {
        str,
        ServerById,
        LocalAccounts,
        DevicePassword,
        AaaProtocol,
        NoCheck,
    }
    for source in (*AaaProtocol, *LocalAccounts, *DevicePassword, NO_CHECK, LOCAL_ACCOUNTS):
        assert isinstance(source, Enum) and not isinstance(source, str)
        assert source != source.value
    assert [(m.name, m.value) for m in AaaProtocol] == [
        ("RADIUS", "radius"),
        ("TACACS_PLUS", "tacacs+"),
    ]
    assert NO_CHECK is NoCheck.NO_CHECK and NO_CHECK.value == "no_check"
    assert len(NoCheck) == 1


def test_p10_accounting_per_scope() -> None:
    assert [(m.name, m.value) for m in AccountingScope] == [
        ("SESSIONS", "sessions"),
        ("COMMANDS", "commands"),
    ]
    assert set(get_args(AccountingServer)) == {str, ServerById, AaaProtocol}
    for member in (OperatorLogin.get_accounting, OperatorLogin.set_accounting):
        parameters = inspect.signature(member).parameters
        for name, annotation in (("scope", "AccountingScope"), ("level", "int | None")):
            assert parameters[name].annotation == annotation
            assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY
            assert parameters[name].default is inspect.Parameter.empty
    assert (
        inspect.signature(OperatorLogin.get_accounting).return_annotation
        == "list[AccountingServer]"
    )
    assert "``OperatorLogin.set_accounting`` with ``AccountingScope.SESSIONS``" in _doc(
        "models.radius", "AaaServerConfig"
    )


def test_p11_a_line_with_an_order_of_its_own() -> None:
    assert [m.name for m in RemoteLoginAuthKind][-2:] == ["OWN_ORDER", "UNKNOWN"]
    assert RemoteLoginAuthKind.OWN_ORDER.value == "own_order"
    assert "OWN_ORDER" not in RemoteLoginAuth.__members__


def test_p12_a_separate_accounting_secret() -> None:
    names = [f.name for f in dataclasses.fields(AaaServerConfig)]
    assert names[5:8] == ["secret", "acct_secret", "enabled"]
    field = _field(AaaServerConfig, "acct_secret")
    assert (field.type, field.default, field.kw_only, field.repr) == (
        "Secret | None",
        None,
        True,
        False,
    )
    for member in (AaaClient.add_server, AaaClient.update_server):
        parameters = inspect.signature(member).parameters
        assert list(parameters)[-3:-1] == ["acct_secret", "enabled"]
        assert parameters["acct_secret"].annotation == "str | Secret | None"
        assert parameters["acct_secret"].default is None
        assert parameters["acct_secret"].kind is inspect.Parameter.KEYWORD_ONLY


def test_p13_the_record_holds_an_export_no_interface_feeds() -> None:
    config = FlowExportConfig("192.0.2.9", 2055, FlowExportProtocol.IPFIX, ())
    assert config.interfaces == () and config.sampling_rate is None


@pytest.mark.parametrize(
    ("package", "name"),
    [
        (models, "PortQosRule"),
        (models, "DiscardNotice"),
        (testprotocols, "NoCheck"),
        (testprotocols, "NO_CHECK"),
        (testprotocols, "AccountingScope"),
        (testprotocols, "AccountingServer"),
    ],
)
def test_new_names_are_exported(package: object, name: str) -> None:
    assert hasattr(package, name)
    assert name in package.__all__  # type: ignore[attr-defined]


# --- The documents and registers that repeat the texts ---


@pytest.mark.parametrize(
    ("path", "texts"),
    [
        (
            "docs/architecture/precise-types-design.md",
            (
                "A second exception to rule 2, beside `SecretForm`: `DiscardNotice`",
                "The exception was for this enum only; those",
            ),
        ),
        (
            "docs/architecture/l2-switch-protocol-design.md",
            (
                "whether the untagged native VLAN passes on a trunk whose list is held empty",
                "a separate accounting secret, which 3 of the 9 families hold",
                "is refused per value, with nothing sent (the maintainer's decision of 2026-12-27)",
                "is implemented on 5 of the 7 families of the access-switch list",
            ),
        ),
        (
            "docs/architecture/l3-switch-protocol-design.md",
            (
                "its open device check on the native VLAN included",
                "is implemented on 6 of the 7 families on this list",
            ),
        ),
        (
            "docs/architecture/cpe-gateway-protocol-design.md",
            (
                "`DhcpReservation.enabled` is read and written on 4 families and "
                "`DhcpOption.enabled` on 2;",
            ),
        ),
        (
            "docs/architecture/managed-router-protocol-design.md",
            ("6 families account sessions and commands, 1 sessions only, and 1 commands",),
        ),
        (
            "docs/proposals/2026-12-25-router-and-switch-records.md",
            (
                "The maintainer accepted on 2026-12-27 that the PR merges so.",
                "*Shown, 7 families*",
                "The evidence of the two Junos families is partial",
                "*Open, 11 families*",
                "*Trigger*: a page or a device that shows it for a family",
            ),
        ),
        (
            "docs/architecture/static-routes-protocol-design.md",
            (
                "**2026-12-26 — a route that discards traffic.**",
                "19 reference drivers implement the capability, and 15 of them hold such a route",
                "5 of the 6 routing-switch families that implement it",
            ),
        ),
        (
            "docs/archetypes/README.md",
            (
                "`SwitchQos.get_port_rules`, which has no write, also returns the rules",
                "a driver of `GatewayRedundancy` that does not cover the IPv6 groups leaves them "
                "out and says so",
                "`docs/proposals/2026-12-25-router-and-switch-records.md`, P4 and P14",
                "Fourth, a port that holds a QoS rule list other than the one "
                "`SwitchQos.set_rules` manages, where the managed list could take effect there "
                "only by replacing it",
                "The way out is a port list without that port. Where the other list is bound to "
                "the whole switch no port list avoids it, and the refusal says so",
            ),
        ),
        (
            "packages/testprotocols/DEPRECATIONS.md",
            (
                "| `InterfaceDhcpConfig.network` absent in server mode",
                "the given `network`; at removal it is required in server mode",
            ),
        ),
        (
            "packages/testprotocols/GAPS.md",
            (
                "`speeds_mbps`, the set advertised, or the one forced speed; empty = not "
                "restricted",
                "2026-12-26 — QoS rules bound to a VLAN or a routed interface",
                "2026-12-26 — `GatewayRedundancy`: IPv6 groups",
                "2026-12-26 — saving the running configuration, and a read of unsaved changes",
            ),
        ),
    ],
)
def test_the_documents_state_the_change(path: str, texts: tuple[str, ...]) -> None:
    flat = _flat(path)
    for text in texts:
        assert text in flat, text


def test_the_replaced_register_texts_are_gone() -> None:
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "discard or blackhole entry" not in gaps
    assert "the name form of `remove_static_route` are refused per value" not in gaps
    assert "`SwitchQos.get_rules`, on 5 switch families" not in gaps
    assert "`InterfaceDhcpConfig.network` and `gateway` absent" not in _flat(
        "packages/testprotocols/DEPRECATIONS.md"
    )
