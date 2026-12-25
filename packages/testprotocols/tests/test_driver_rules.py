"""Pins of the driver-rules change (``docs/proposals/2026-12-24-driver-rules.md``).

One section per item, P1 to P7: the rule text, the sentences each member's docstring gains, the
ones it loses, and the one new field.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _member(path: str) -> object:
    module, owner, member = path.split(":")
    return getattr(getattr(importlib.import_module(f"testprotocols.{module}"), owner), member)


def _rule(name: str, following: str) -> str:
    readme = _flat("docs/archetypes/README.md")
    section = readme[readme.index("## Driver-facing rules") :]
    start = section.index(f"- **{name}.**")
    return section[start : section.index(f"- **{following}.**", start)]


# --- P1: the rule text ---


def test_p1_principle_terms_and_deviations() -> None:
    readme = _flat("docs/archetypes/README.md")
    for sentence in (
        "is refused only where that cannot be done exactly, cannot be read back, or cannot be"
        " undone; a read is true, and leaves no object out.",
        "stands for the interaction with one device",
        "every public docstring, and the three statements below that are contract for every member",
        "A rule that a member's docstring cites by name binds for that member as its docstring",
        "an unstated deviation fails, a stated one is accepted or refused there.",
        "a new field or function: two reviewed families document it.",
    ):
        assert sentence.lower() in readme.lower(), sentence
    assert "Strong guidance" not in readme


def test_p1_refusal_grounds() -> None:
    grounds = _rule("Refusal grounds", "Caller error")
    for word in ("*exact*", "*round trip*", "*way back*"):
        assert word in grounds
    assert "The refusal names the ground and the way out." in grounds
    assert '"Shared-object scope" names the only two exceptions.' in grounds
    assert (
        "*A removal* is judged differently, because the caller asked for the object to be gone."
        in grounds
    )
    assert "changing the kind is a removal and a new object: it is sent" in grounds


def test_p1_shared_object_scope_and_its_two_exceptions() -> None:
    scope = _rule("Shared-object scope", "Asynchronous read")
    assert "is written, never refused for its reach" in scope
    assert "both reads report the new value, and each driver states the shared place" in scope
    assert "a slot that holds one object at a time" in scope
    assert "nothing is sent, and the message names what occupies the slot" in scope
    assert "one management service on a list several services share" in scope


def test_p1_the_login_line_is_the_one_exception_to_no_prepared_ground() -> None:
    rule = _rule("No side effects", "Own state")
    assert "The driver does not prepare the ground." in rule
    assert "stays refused where it holds none (`OperatorLogin.set_remote_login_auth`)" in rule


def test_p1_questions_11_and_12_and_change_at_once() -> None:
    questions = _flat("docs/proposals/README.md")
    orthogonal = questions[questions.index("**Orthogonal.**") : questions.index("**Granularity.**")]
    assert (
        "the write refuses with `NotSupportedError` naming what occupies the slot; it never"
        " disturbs the other concern." in orthogonal
    )
    assert "Where two members share a *value*, the write is sent" in orthogonal
    assert "This is a rule for designing a member." in questions
    assert "is a field; one that a single family holds goes to a product-specific function" in (
        questions
    )
    assert "This is about a missing value" in questions
    assert "outbound translation has one writer per device" not in questions
    assert (
        "- **Change at once.** A released function changes without a period only where" in questions
    )


# --- P3, P4: the rules of a read and of a whole-list write ---


def test_p3_p4_rules() -> None:
    reach = _rule("Read and write reach", "Reads back")
    for sentence in (
        "A setting of the object that the record has no field for is no obstacle.",
        "in two cases only: a reported field would itself be false",
        "the empty tuple means that the reported fields are the whole match.",
        "A rule that names a condition no held rule carries is refused per value",
        "A read-only operational list leaves out a row it cannot attribute and says so.",
        "so every rule is visible in exactly one place.",
        "the empty list is sent and removes it.",
    ):
        assert sentence in reach, sentence
    assert "meaning-changing" not in reach
    key = _rule("Matched by key", "Ambiguous object")
    assert "A write whose list leaves that key out is sent and removes both" in key
    assert "writing the list without that key first is the way out." in key


# --- P7: which error ---


def test_p7_which_error() -> None:
    readme = _flat("docs/archetypes/README.md")
    section = readme[readme.index("**Which error.**") : readme.index("**Error text.**")]
    order = [
        section.index(case)
        for case in (
            "1. The call is wrong on every family",
            "2. This family cannot do this value",
            "3. The call names an object the device does not hold: `KeyError`.",
            "4. The device holds something the record cannot state: the no-acknowledgement error",
            "5. This family cannot do this read at all: `NotSupportedError`",
            "6. The device rejects what was sent: a rejection error",
        )
    ]
    assert order == sorted(order)
    assert "raises the same no-acknowledgement error, and nothing is sent." in section
    assert "where any readable part of its key differs from the request, it is another object" in (
        section
    )
    assert "It never raises `KeyError`" in section
    recommended = readme[readme.index("**Recommended order.**") :][:900]
    assert "is best raised before a per-value refusal" not in recommended
    assert re.search(r"not contract, and a driver is not graded on it", recommended)


# --- P2: a removal is sent ---

_WHOLE = (
    "The removal takes the object whole, settings no read reports included. It is refused only"
    " where the family cannot remove the object, or where the result would not read back."
)


@pytest.mark.parametrize(
    "path",
    [
        "static_routes:StaticRoutes:remove_static_route",
        "bgp:Bgp:set_bgp_config",
        "ospf:Ospf:set_ospf_config",
        "routed_interfaces:RoutedInterfaces:remove_interface",
        "gateway_redundancy:GatewayRedundancy:remove_group",
        "interface_dhcp:InterfaceDhcp:set_interface_dhcp",
        "firewall_zones:FirewallZones:delete_zone",
        "switch_vlans:SwitchVlans:delete_vlan",
        "appliance_vlans:ApplianceVlans:delete_vlan",
        "reachability_probe:ReachabilityProbe:remove_probe",
    ],
)
def test_p2_the_removal_takes_the_object_whole(path: str) -> None:
    doc = _doc(_member(path))
    assert _WHOLE in doc
    assert "while the process holds a setting no read reports" not in doc
    assert "no way out through the contract" not in doc


def test_p2_no_docstring_states_a_dead_end() -> None:
    source = ROOT / "packages/testprotocols/src/testprotocols"
    for path in source.rglob("*.py"):
        text = " ".join(path.read_text(encoding="utf-8").split())
        assert "no way out through the contract" not in text, path


def test_p2_members_with_a_sentence_of_their_own() -> None:
    shaping = _doc(_member("traffic_shaping:TrafficShaping:set_shaping_rules"))
    assert "the removal takes each rule whole, settings no read reports included" in shaping
    vpn = _doc(_member("site_to_site_vpn:SiteToSiteVpn:set_vpn_config"))
    assert "A removed entry goes whole, the settings no read reports included" in vpn
    forwarding = _doc(_member("firewall_zones:FirewallZones:remove_forwarding"))
    assert "The removal takes the policy whole, settings no read reports included" in forwarding
    assert "refused per value while the other direction holds an action" in forwarding
    vlan = _doc(_member("switch_vlans:SwitchVlans:delete_vlan"))
    assert "Something elsewhere that only names the VLAN" in vlan and "first such" not in vlan
    lan = _doc(_member("appliance_vlans:ApplianceVlans:delete_vlan"))
    assert "Removing the last LAN VLAN is sent" in lan
    interface = _doc(_member("routed_interfaces:RoutedInterfaces:remove_interface"))
    assert "(a static route through it, an OSPF area, a DHCP server) does not block" in interface
    address = _doc(_member("routed_interfaces:RoutedInterfaces:set_interface"))
    assert "The removal takes the address with its own settings" in address
    assert "it is refused per value, naming ``GatewayRedundancy.remove_group``" in address


# --- P3: a whole-list write, and two held entries of one key ---

_DUPLICATES = (
    "Where the device holds two entries of one key, the read reports both. A write whose list"
    " leaves that key out is sent and removes both, the empty list included. A write whose list"
    " keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing"
    " is sent, since the driver cannot tell which of the two to keep; writing the list without"
    " that key first is the way out."
)
_RAISED_OVER = (
    "Where the read raises over an entry, a non-empty list raises the same no-acknowledgement"
    " error, and nothing is sent; the empty list is sent and removes it."
)


@pytest.mark.parametrize(
    "path",
    [
        "nat_rules:NatRules:set_one_to_one_rules",
        "nat_rules:NatRules:set_one_to_many_rules",
        "nat_rules:NatRules:set_port_forwarding_rules",
        "interface_dhcp:InterfaceDhcp:set_interface_dhcp",
        "appliance_vlans:ApplianceVlans:set_vlan",
        "traffic_shaping:TrafficShaping:set_shaping_rules",
        "switch_qos:SwitchQos:set_rules",
        "sdwan_policy_manager:SdwanPolicyManager:set_uplink_selection",
        "content_filtering:ContentFiltering:set_url_patterns",
    ],
)
def test_p3_two_held_entries_of_one_key(path: str) -> None:
    doc = _doc(_member(path))
    assert _DUPLICATES in doc
    assert "every write of the list is refused per value" not in doc


@pytest.mark.parametrize(
    "path",
    [
        "l3_firewall:L3Firewall:set_outbound_rules",
        "l3_firewall:L3Firewall:set_inbound_rules",
        "l3_firewall:L3Firewall:set_vpn_rules",
        "l7_firewall:L7Firewall:set_rules",
        "nat_rules:NatRules:set_one_to_one_rules",
        "nat_rules:NatRules:set_one_to_many_rules",
        "nat_rules:NatRules:set_port_forwarding_rules",
        "traffic_shaping:TrafficShaping:set_shaping_rules",
        "sdwan_policy_manager:SdwanPolicyManager:set_uplink_selection",
        "content_filtering:ContentFiltering:set_blocked_categories",
        "content_filtering:ContentFiltering:set_url_rules",
        "content_filtering:ContentFiltering:set_url_patterns",
        "ntp_config:NtpConfig:set_ntp_servers",
        "syslog_config:SyslogConfig:set_syslog_servers",
    ],
)
def test_p3_a_whole_list_write(path: str) -> None:
    doc = _doc(_member(path))
    assert _RAISED_OVER in doc
    assert "a write that would have to remove it is refused per value" not in doc


def test_p3_server_lists() -> None:
    for path in (
        "ntp_config:NtpConfig:set_ntp_servers",
        "syslog_config:SyslogConfig:set_syslog_servers",
    ):
        doc = _doc(_member(path))
        assert "Two held entries of one key make the read raise, naming them" in doc
        assert "one learnt from DHCP" in doc and "one of another routing instance" in doc


# --- P4: the field and the reads ---

_RULE_RECORDS = {
    "models.sdwan_appliance": (
        "L3Rule",
        "L7Rule",
        "ShapingRule",
        "UplinkSelectionRule",
        "PortForwardRule",
        "OneToOneNatRule",
        "OneToManyNatRule",
    ),
    "models.firewall": ("FirewallRule", "NatRule"),
    "models.switch": ("SwitchAclRule", "QosRule"),
    "models.router": ("OutboundNatRule",),
}


def test_p4_the_field_is_last_on_the_twelve_rule_records_and_on_no_other() -> None:
    named = {name for names in _RULE_RECORDS.values() for name in names}
    assert len(named) == 12
    for module, names in _RULE_RECORDS.items():
        for name in names:
            record = getattr(importlib.import_module(f"testprotocols.{module}"), name)
            field = dataclasses.fields(record)[-1]
            assert field.name == "unreported_matches", name
            assert (str(field.type), field.default, field.kw_only) == ("tuple[str, ...]", (), True)
            doc = _doc(record)
            for sentence in (
                "``unreported_matches`` names, in the device's own words, each further condition",
                "``()`` means that the reported fields are the whole match.",
                "a rule equal to a held one keeps that rule and its conditions",
                "a rule that names a condition no held rule carries is refused per value",
                "is another rule, written as asked, without them",
            ):
                assert sentence in doc, (name, sentence)
    source = ROOT / "packages/testprotocols/src/testprotocols/models"
    declared = sum(
        path.read_text(encoding="utf-8").count("\n    unreported_matches: ")
        for path in source.rglob("*.py")
    )
    assert declared == 12


@pytest.mark.parametrize(
    "path",
    [
        "l3_firewall:L3Firewall:get_outbound_rules",
        "l3_firewall:L3Firewall:get_inbound_rules",
        "l3_firewall:L3Firewall:get_vpn_rules",
        "l7_firewall:L7Firewall:get_rules",
        "traffic_shaping:TrafficShaping:get_shaping_rules",
        "sdwan_policy_manager:SdwanPolicyManager:get_uplink_selection",
        "switch_qos:SwitchQos:get_rules",
        "packet_filter:PacketFilter:list_rules",
        "nat_rules:NatRules:get_outbound_rules",
        "access_lists:AccessLists:get_acl",
    ],
)
def test_p4_a_rule_read_names_the_conditions_it_has_no_field_for(path: str) -> None:
    doc = _doc(_member(path))
    assert "unreported_matches``" in doc
    assert "meaning-changing" not in doc


def test_p4_the_other_reads() -> None:
    categories = _doc(_member("content_filtering:ContentFiltering:get_blocked_categories"))
    assert "``ContentCategory`` has a word for" in categories
    assert "only part of them is blocked, the read raises" in categories
    routes = _doc(_member("static_routes:StaticRoutes:list_static_routes"))
    assert "Any other setting the record has no field for is no obstacle" in routes
    outbound = _doc(_member("nat_rules:NatRules:set_outbound_rules"))
    assert "names the one function that reports the rules without the mark" in outbound


# --- P5: no refusal over another function ---


@pytest.mark.parametrize(
    "path",
    [
        "static_routes:StaticRoutes:add_static_route",
        "bgp:Bgp:set_configured_bgp_router_id",
        "ospf:Ospf:set_ospf_config",
        "site_to_site_vpn:SiteToSiteVpn:set_vpn_config",
        "routed_interfaces:RoutedInterfaces:set_interface",
        "port_link:PortLink:set_port_enabled",
        "operator_login:OperatorLogin:set_login_order",
        "aaa_client:AaaClient:set_server_order",
        "aaa_client:AaaClient:add_server",
        "aaa_client:AaaClient:update_server",
        "firewall_zones:FirewallZones:set_zone_defaults",
        "nat_rules:NatRules:set_outbound_rules",
        "nat_rules:NatRules:set_uplink_translation",
    ],
)
def test_p5_a_shared_setting_is_sent_and_its_place_stated(path: str) -> None:
    doc = _doc(_member(path))
    assert '"Shared-object scope"' in doc
    assert "docstring states" in doc
    assert "keeps one writer" not in doc and "one writer per device" not in doc


def test_p5_the_refusals_that_stay() -> None:
    vpn = _doc(_member("site_to_site_vpn:SiteToSiteVpn:set_vpn_config"))
    assert "Where the flag would not read back, the write is refused per value" in vpn
    shaping = _doc(_member("traffic_shaping:TrafficShaping:set_shaping_rules"))
    assert "(one packet mark per packet) refuses per value" in shaping
    router_id = _doc(_member("bgp:Bgp:set_configured_bgp_router_id"))
    assert "a value is refused before it starts, naming ``set_bgp_config``" in router_id


# --- P6: AccessLists ---


def test_p6_set_acl() -> None:
    doc = _doc(_member("access_lists:AccessLists:set_acl"))
    for sentence in (
        "whatever list *binding* holds is unbound, whoever bound it",
        "is the way back",
        "the driver gives *binding* a list of its own, under a free name",
        "it writes the shared list, and its docstring states who else uses it",
        "This does not reach a list a ``ManagementBinding`` also uses",
        "naming ``ManagementBinding()`` with rules that select the service by protocol and port",
        "a write that keeps the rule keeps its time range",
        "Writing back a deny-all list the binding holds, as ``get_acl`` returned it, sends nothing",
    ):
        assert sentence in doc, sentence


def test_p6_an_open_binding_names_the_part_left_open() -> None:
    doc = _doc(_member("access_lists:AccessLists:get_acl"))
    assert "followed by an allow rule for each part left open" in doc
    assert "(``0.0.0.0/0`` or ``::/0``)" in doc
    assert "an allow-any rule only where everything is open" in doc
    module = _doc(importlib.import_module("testprotocols.access_lists"))
    assert "a trailing allow rule for each part left open" in module
    assert "trailing allow-any rule" not in module


def test_p6_set_bound_list_none_empties_any_slot() -> None:
    doc = _doc(_member("access_lists:AccessLists:set_bound_list"))
    assert "``None`` also unbinds a slot that holds several lists" in doc
    assert "Binding a name to such a slot is refused per value" in doc


# --- P7: the error class ---


def test_p7_members() -> None:
    remove = _doc(_member("static_routes:StaticRoutes:remove_static_route"))
    assert "raises the no-acknowledgement error naming the entry, never ``KeyError``" in remove
    patterns = _doc(_member("content_filtering:ContentFiltering:get_url_patterns"))
    assert "make the read raise the no-acknowledgement error, naming the entry" in patterns
    exclusions = _doc(_member("site_to_site_vpn:SiteToSiteVpn:set_vpn_exclusions"))
    assert "whose exit cannot be stated (``get_vpn_exclusions``), a non-empty list raises" in (
        exclusions
    )
    probe = _doc(_member("reachability_probe:ReachabilityProbe:set_probe"))
    assert "raises the no-acknowledgement error the read raises over it" in probe
