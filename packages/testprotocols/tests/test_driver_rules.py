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


def _record(name: str) -> object:
    return getattr(importlib.import_module("testprotocols.models.sdwan_appliance"), name)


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
    assert '"Shared-object scope" names the only exceptions.' in grounds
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
        "so every rule is visible in exactly one place. Interim, for the lists `GAPS.md`"
        " (2026-12-26, rules without the driver's mark that no function reports) names, and for no"
        " other:",
        "the empty list is sent and removes it.",
        "who created an object plays no part: an object the record describes is reported and"
        " managed whoever wrote it.",
        "An entry that belongs to another function of the same device list is not part of this"
        " list and is left as held.",
        "because reporting it would be false (a syslog destination no role selects",
    ):
        assert sentence in reach, sentence
    assert "meaning-changing" not in reach
    key = _rule("Matched by key", "Ambiguous object")
    assert "A write whose list leaves that key out is sent and removes both" in key
    assert "writing the list without that key first is the way out." in key
    assert "exactly the form a cut-off write of the same function leaves" in key
    assert "or one held object the record cannot state" in key
    assert "in favour of the entry the request asks for" in key
    assert (
        "a block of either list goes ahead of an allow of the other, whatever the order of"
        " the calls" in key
    )
    assert "The order inside one requested list is never changed" in key
    assert "save where the function's docstring says that the read raises over them" in key
    undo = _rule("Undo", "Secrets")
    assert "Settings outside the record play no part." in undo


@pytest.mark.parametrize(
    "path",
    [
        "content_filtering:ContentFiltering:set_url_patterns",
        "l3_firewall:L3Firewall:set_outbound_rules",
        "l7_firewall:L7Firewall:set_rules",
        "sdwan_policy_manager:SdwanPolicyManager:set_uplink_selection",
        "site_to_site_vpn:SiteToSiteVpn:set_vpn_exclusions",
    ],
)
def test_p3_a_position_the_two_lists_fix_is_determined(path: str) -> None:
    assert (
        "Where what the two lists mean fixes the order, the position counts as determined"
        ' (``docs/archetypes/README.md``, "Matched by key").' in _doc(_member(path))
    )


@pytest.mark.parametrize(
    "path",
    [
        "content_filtering:ContentFiltering:set_url_patterns",
        "l3_firewall:L3Firewall:set_outbound_rules",
        "l7_firewall:L7Firewall:set_rules",
    ],
)
def test_p3_two_blocks_of_two_lists_have_no_fixed_order(path: str) -> None:
    assert "whether the sender gets an answer is not promised" in _doc(_member(path))
    assert "have no fixed order" in _rule("Matched by key", "Ambiguous object")


@pytest.mark.parametrize(
    ("path", "sentence"),
    [
        ("l3_firewall:L3Firewall:set_outbound_rules", "``L7Firewall.set_rules`` share it."),
        ("l7_firewall:L7Firewall:set_rules", "``L3Firewall.set_outbound_rules`` share it."),
        (
            "l3_firewall:L3Firewall:get_outbound_rules",
            "among the rules of ``L7Firewall.get_rules``",
        ),
        (
            "l7_firewall:L7Firewall:get_rules",
            "among the rules of ``L3Firewall.get_outbound_rules``",
        ),
    ],
)
def test_p3_the_address_and_the_application_rules_can_share_one_list(
    path: str, sentence: str
) -> None:
    assert sentence in _doc(_member(path))


def test_p4_a_rule_with_a_condition_is_another_rule() -> None:
    models = importlib.import_module("testprotocols.models.sdwan_appliance")
    held = models.PortForwardRule(
        name="r",
        protocol=models.RuleProtocol.TCP,
        public_port="80",
        lan_ip="192.0.2.10",
        local_port="80",
        unreported_matches=("a",),
    )
    assert held != dataclasses.replace(held, unreported_matches=())


def test_p1_a_state_written_with_nothing_held() -> None:
    state = _rule("Own state", "Kinds of state")
    assert "an object the device does not hold is a `KeyError`" in state
    assert "A write of a whole record is no such write: it creates the object" in state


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


@pytest.mark.parametrize(
    ("path", "case"),
    [
        ("bgp:Bgp:set_bgp_config", "for the main table, while a section is held"),
        (
            "ospf:Ospf:set_ospf_config",
            "could only by removing an OSPFv3 part for another address family (above)",
        ),
    ],
)
def test_p2_the_routing_removals_state_their_one_more_case(path: str, case: str) -> None:
    """``docs/proposals/2026-12-25-routing-processes.md``, P1 and P4."""
    doc = _doc(_member(path))
    assert "The removal takes the object whole, settings no read reports included." in doc
    assert "It is refused only where the family cannot remove the object" in doc
    assert "where the result would not read back" in doc
    assert case in doc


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
    " that key first is the way out. What a cut-off write of the same function left, two entries"
    " of one key or one object the record cannot state, is completed instead"
    ' (``docs/archetypes/README.md``, "Matched by key").'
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
        "switch_qos:SwitchQos:set_rules",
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
        assert (
            "Two held entries of one key make the read raise, naming them, and the empty list is"
            " sent." in doc
        )
        assert "one learnt from DHCP" in doc
    # Syslog transport, P1: a syslog destination names its routing instance.
    ntp = _doc(_member("ntp_config:NtpConfig:set_ntp_servers"))
    assert "one of another routing instance, which the record cannot name" in ntp


def test_p3_exclusions() -> None:
    doc = _doc(_member("site_to_site_vpn:SiteToSiteVpn:set_vpn_exclusions"))
    assert "A write whose list leaves that key out is sent and removes both" in doc
    assert "or one object the record cannot state, is completed instead" in doc
    assert "A rule of another function of the same device list is left as held." in doc
    # Filter and NAT rules, P4: the read reports every exclusion, so no rule kind is left out.
    assert "left out by design" not in doc
    assert "is left alone" not in doc


def test_p1_a_change_of_kind_is_sent() -> None:
    doc = _doc(_member("interface_dhcp:InterfaceDhcp:set_interface_dhcp"))
    assert (
        "A write that changes a held server into a relay, or a relay into a server, is sent too"
        in doc
    )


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
        "VpnExclusion",  # filter and NAT rules, P4
    ),
    "models.firewall": ("FirewallRule", "NatRule", "PortMapping"),  # PortMapping: the same, P3
    "models.switch": ("SwitchAclRule", "QosRule"),
    "models.router": ("OutboundNatRule",),
}


def test_p4_the_field_is_last_on_the_rule_records_and_on_no_other() -> None:
    named = {name for names in _RULE_RECORDS.values() for name in names}
    assert len(named) == 14
    for module, names in _RULE_RECORDS.items():
        for name in names:
            record = getattr(importlib.import_module(f"testprotocols.{module}"), name)
            # ``beyond_binding`` and ``replies_only`` (filter and NAT rules, P1) stand behind it.
            field = dataclasses.fields(record)[-3 if name == "SwitchAclRule" else -1]
            assert field.name == "unreported_matches", name
            assert (str(field.type), field.default, field.kw_only) == ("tuple[str, ...]", (), True)
            doc = _doc(record)
            for sentence in (
                "names each match condition that no field of the record states, in the device's own"
                " words, with its value",
                "The empty tuple means that the reported fields are the whole match.",
            ):
                assert sentence in doc, (name, sentence)
            if name == "PortMapping":  # no list write; ``add_port_mapping`` refuses the words
                continue
            for sentence in (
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
    assert declared == 14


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
        "packet_filter:PacketFilter:get_rule",
        "nat_rules:NatRules:get_one_to_one_rules",
        "nat_rules:NatRules:get_one_to_many_rules",
        "nat_rules:NatRules:get_port_forwarding_rules",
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
    assert "holds a second tag, or a tag with a type qualifier" in routes
    route = _doc(_record("StaticRoute"))
    assert "``enabled=False``: an entry holding one is reported with its fields" in route
    for name in ("UrlMatch", "WebAction"):
        assert "makes the read raise, naming the pattern" in _doc(_record(name)), name
    outbound = _doc(_member("nat_rules:NatRules:set_outbound_rules"))
    # Filter and NAT rules, P5: every rule is reported, whoever made it.
    assert "every outbound source-NAT rule the device holds, whoever made it" in outbound


# --- P5: no refusal over another function ---


@pytest.mark.parametrize(
    ("path", "sent"),
    [
        (
            "static_routes:StaticRoutes:add_static_route",
            "the write is sent: it changes the field for the sibling entries",
        ),
        (
            "bgp:Bgp:set_bgp_config",
            "the write is sent, ``get_vpn_config`` then reports the new flags too",
        ),
        (
            "site_to_site_vpn:SiteToSiteVpn:set_vpn_config",
            "Both are sent: a flag change also changes what ``get_bgp_config`` reports",
        ),
        ("routed_interfaces:RoutedInterfaces:set_interface", "a write of ``enabled`` is sent"),
        ("port_link:PortLink:set_port_enabled", "the write is sent, every read reports"),
        ("switch_ports:SwitchPorts:set_port", "the write is sent, every read of the state"),
        (
            "operator_login:OperatorLogin:set_login_order",
            "the write is sent and orders the login order's servers",
        ),
        (
            "aaa_client:AaaClient:set_server_order",
            "the write is sent whatever login order is held",
        ),
    ],
)
def test_p5_a_shared_setting_is_sent_and_its_place_stated(path: str, sent: str) -> None:
    doc = _doc(_member(path))
    assert sent in doc
    assert '"Shared-object scope"' in doc
    assert "docstring states" in doc
    assert "keeps one writer" not in doc and "one writer per device" not in doc


def test_two_functions_that_write_settings_of_their_own_say_so() -> None:
    """The maintainer's decisions of 2026-12-27: the accounting port is the server's and the
    switch the login's; a zone's masquerade is the zone's and an outbound rule the list's."""
    port = _doc(importlib.import_module("testprotocols.models.radius").AaaServerConfig)
    assert "the RADIUS accounting port the device holds for the server" in port
    assert "which ``OperatorLogin.get_accounting`` reads" in port
    for member in ("add_server", "update_server"):
        doc = _doc(_member(f"aaa_client:AaaClient:{member}"))
        assert "the entry is sent whatever that switch's state" in doc
        assert "``acct_port`` reads the port the device holds, also while the switch is off" in doc
    zone = _doc(_member("firewall_zones:FirewallZones:set_zone_defaults"))
    assert "*masquerade* is sent like any other field. It is the zone's own setting" in zone
    assert "``NatRules.get_outbound_rules`` leaves it out" in zone
    for member in ("set_zone_defaults", "set_outbound_rules", "set_uplink_translation"):
        owner = "firewall_zones:FirewallZones" if "zone" in member else "nat_rules:NatRules"
        assert "both reads agree" not in _doc(_member(f"{owner}:{member}"))


def test_no_mac_limit_is_none() -> None:
    doc = _doc(importlib.import_module("testprotocols.models.switch").AccessPolicy)
    assert "``None`` means no limit: a write of ``None`` removes a held one" in doc
    assert "is refused per value where no form to remove it is documented" in doc


@pytest.mark.parametrize("path", ["bgp:Bgp:set_bgp_config", "ospf:Ospf:set_ospf_config"])
def test_p1_a_setting_shared_beyond_the_object_is_written(path: str) -> None:
    doc = _doc(_member(path))
    assert "shared beyond the managed object is written like any other field" in doc
    assert "never written" not in doc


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
        "It never writes a shared list that a ``ManagementBinding`` also uses",
        "the way out is to write the list through the ``ManagementBinding``, with every rule the"
        " list needs.",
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
    assert "Binding a name to such a slot raises the no-acknowledgement error" in doc


# --- P7: the error class ---


def test_p7_members() -> None:
    add = _doc(_member("static_routes:StaticRoutes:add_static_route"))
    assert (
        "A write of a key whose held entry ``list_static_routes`` raises over raises the same"
        " no-acknowledgement error, and nothing is sent" in add
    )
    remove = _doc(_member("static_routes:StaticRoutes:remove_static_route"))
    assert "The name form too is sent where ``list_static_routes`` raises over the entry" in remove
    assert "raises the no-acknowledgement error naming the entry, never ``KeyError``" in remove
    patterns = _doc(_member("content_filtering:ContentFiltering:get_url_patterns"))
    assert "make the read raise the no-acknowledgement error, naming the entry" in patterns
    exclusions = _doc(_member("site_to_site_vpn:SiteToSiteVpn:set_vpn_exclusions"))
    assert (
        "whose exit cannot be stated (``get_vpn_exclusions``), a non-empty list raises the"
        " same no-acknowledgement error" in exclusions
    )
    probe = _doc(_member("reachability_probe:ReachabilityProbe:set_probe"))
    assert "whose schedule the record cannot state (``list_probes``) raises the" in probe


@pytest.mark.parametrize(
    ("path", "sentence"),
    [
        (
            "content_filtering:ContentFiltering:get_url_patterns",
            "would not be the order the device evaluates, the read raises the no-acknowledgement"
            " error, naming the list",
        ),
        (
            "content_filtering:ContentFiltering:get_url_patterns",
            "holds two rules of one marked name, it raises the no-acknowledgement error",
        ),
        (
            "content_filtering:ContentFiltering:set_url_patterns",
            "a non-empty list raises the same no-acknowledgement error as the read, naming that"
            " list",
        ),
        (
            "content_filtering:ContentFiltering:set_url_patterns",
            "holds two rules of one marked name, it raises the error the read raises",
        ),
        (
            "content_filtering:ContentFiltering:read_url_rules",
            "raises the no-acknowledgement error, naming the pattern, where one text is held with"
            " two matches",
        ),
        (
            "l3_firewall:L3Firewall:set_outbound_rules",
            "holds two rules of one marked name, it raises the no-acknowledgement error",
        ),
        (
            "l3_firewall:L3Firewall:get_outbound_rules",
            "holds two rules of one marked name, it raises the no-acknowledgement error",
        ),
        (
            "l7_firewall:L7Firewall:set_rules",
            "holds two rules of one marked name, it raises the no-acknowledgement error",
        ),
        (
            "l7_firewall:L7Firewall:get_rules",
            "holds two rules of one marked name, it raises the no-acknowledgement error",
        ),
        (
            "firewall_zones:FirewallZones:set_zone_firewall_enabled",
            "Where more than one does, ``True`` raises the no-acknowledgement error",
        ),
    ],
)
def test_p7_what_the_device_holds_is_not_a_family_limit(path: str, sentence: str) -> None:
    assert sentence in _doc(_member(path))


def test_p7_the_exceptions_to_which_error() -> None:
    readme = _flat("docs/archetypes/README.md")
    assert 'Excepted are what a cut-off write left ("Matched by key")' in readme
    doc = _doc(_member("interface_dhcp:InterfaceDhcp:set_interface_dhcp"))
    assert "cannot remove the object, and the refusal names those interfaces" in doc
    for member in (
        "interface_dhcp:InterfaceDhcp:set_interface_dhcp",
        "appliance_vlans:ApplianceVlans:set_vlan",
    ):
        doc = _doc(_member(member))
        assert "it sets the field and removes every held option of that code" in doc, member
        assert "the read raises, and a write in server mode is sent all the same" in doc, member
    doc = _doc(_member("interface_dhcp:InterfaceDhcp:set_interface_dhcp"))
    assert (
        "a held range bound, mask, gateways or DNS server list is one the record cannot state"
        in doc
    )


@pytest.mark.parametrize(
    "member",
    [
        "nat_rules:NatRules:get_port_forwarding_rules",
        "site_to_site_vpn:SiteToSiteVpn:get_vpn_exclusions",
        "traffic_shaping:TrafficShaping:get_shaping_rules",
        "firewall_zones:FirewallZones:list_zones",
        "firewall_zones:FirewallZones:list_forwarding",
        "l3_firewall:L3Firewall:get_outbound_rules",
        "l7_firewall:L7Firewall:get_rules",
        "sdwan_policy_manager:SdwanPolicyManager:get_uplink_selection",
    ],
)
def test_p4_a_read_says_which_rules_no_function_reports(member: str) -> None:
    doc = _doc(_member(member))
    assert "rules without the driver's mark that no function reports" in doc
    if member.endswith("list_forwarding"):  # the rule is in the table read (2026-12-27)
        assert "is left out, for now" in doc
        assert "``AccessLists.get_rule_table`` returns that rule" in doc
        return
    assert "is reported by no function, for now" in doc


@pytest.mark.parametrize(
    "member",
    [
        "reachability_probe:ReachabilityProbe:list_probes",
        "gateway_redundancy:GatewayRedundancy:list_groups",
        "link_aggregation:LinkAggregation:list_groups",
        "static_routes:StaticRoutes:list_static_routes",
        "appliance_vlans:ApplianceVlans:list_vlans",
        "nat_rules:NatRules:get_one_to_one_rules",
        "nat_rules:NatRules:get_one_to_many_rules",
        "nat_rules:NatRules:get_port_forwarding_rules",
        "l3_firewall:L3Firewall:get_outbound_rules",
        "l7_firewall:L7Firewall:get_rules",
        "ospf:Ospf:get_ospf_config",
        "ospf:Ospf:list_ospf_processes",
        "bgp:Bgp:get_bgp_config",
        "bgp:Bgp:list_bgp_processes",
        "aaa_client:AaaClient:list_servers",
    ],
)
def test_p4_a_read_says_which_objects_some_families_leave_out(member: str) -> None:
    doc = _doc(_member(member))
    assert "objects that a read leaves out on some families" in doc
    assert "is left out of this read, for now" in doc


@pytest.mark.parametrize("member", ["ospf:Ospf:get_ospf_config", "bgp:Bgp:get_bgp_config"])
def test_p4_none_never_stands_for_a_held_process_the_driver_cannot_read(member: str) -> None:
    doc = _doc(_member(member))
    assert "a process of the selection in a form the driver cannot read, the read" in doc
    assert "raises the no-acknowledgement error naming it, never returning ``None``" in doc
    assert "removes it or fails naming it, never returning as if none were held" in doc


def test_p4_bgp_says_a_wider_filter_is_left_out() -> None:
    doc = _doc(_member("bgp:Bgp:get_bgp_config"))
    assert "the device holds as a filter that covers more than that network" in doc


def test_p3_gaps_names_the_policy_rules_that_cannot_stand_side_by_side() -> None:
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "policy rules of several functions in one list that cannot stand side by side" in gaps
