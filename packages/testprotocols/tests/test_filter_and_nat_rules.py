"""Pins of the filter and NAT rules change (``docs/proposals/2026-12-25-filter-and-nat-rules.md``).

One section per item, P1 to P12: the shape of each record, the sentences a docstring gains and the
ones it loses, and the tracking files.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
import typing
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _member(path: str) -> str:
    module, owner, member = path.split(":")
    return _doc(getattr(getattr(importlib.import_module(f"testprotocols.{module}"), owner), member))


def _record(path: str) -> typing.Any:
    module, name = path.split(":")
    return getattr(importlib.import_module(f"testprotocols.models.{module}"), name)


def _field(record: typing.Any, name: str) -> tuple[str, object, bool]:
    (field,) = [f for f in dataclasses.fields(record) if f.name == name]
    return str(field.type), field.default, bool(field.kw_only)


def _has(doc: str, *sentences: str) -> None:
    for sentence in sentences:
        assert sentence in doc, sentence


# --- P1: a family with one rule table ---


def test_p1_fields() -> None:
    record = _record("switch:SwitchAclRule")
    assert [f.name for f in dataclasses.fields(record)][-2:] == ["beyond_binding", "replies_only"]
    assert _field(record, "beyond_binding") == ("bool", False, True)
    assert _field(record, "replies_only") == ("bool", False, True)
    doc = _doc(record)
    _has(
        doc,
        "``beyond_binding`` says how far the rule reaches.",
        "a write through one binding that changes or removes it does so for all of them",
        "A family that binds lists reads ``False`` for every rule and refuses ``True`` per value.",
        "Which bindings share a bound list is read with ``get_bound_list``.",
        "The field says nothing about who made the rule.",
        "``replies_only=True`` means that the rule matches only packets of a connection the device"
        " already let in, and of connections related to it",
        "A match on TCP flags is not this: it is a word in *unreported_matches*.",
        "A family without such a match refuses ``True`` per value",
    )
    assert "never changes it" not in doc


def test_p1_the_write_replaces_the_shared_rules_too() -> None:
    doc = _member("access_lists:AccessLists:set_acl")
    _has(
        doc,
        "On a family with one rule table the mark plays no part.",
        "*rules* replaces the whole list ``get_acl`` reports for an ``InterfaceBinding``",
        "So read the list first and send the shared rules back to keep them.",
        "A shared rule that *rules* leaves out is removed for every binding, and an empty *rules*"
        " removes them all, also a rule the read raises over.",
        "A shared rule equal to a held one keeps it, with the interfaces it names.",
        "One that equals none is written without an interface and then filters every interface",
        "The driver states this reach in a ``lossy:`` line",
        "Shared rules alone remove the binding's own filter: no closing element is written.",
        "The closing element there denies the traffic of this binding only.",
        "A list equal to what ``get_acl`` gives sends nothing.",
    )
    for gone in ("It never changes, moves or removes", "never creates one", "whether *rules*"):
        assert gone not in doc, gone


def test_p1_the_write_and_the_rules_of_others() -> None:
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "``FirewallZones`` rules stay where they are; where one is in the way and no order gives"
        " the placement, the write is refused per value, naming it, and nothing is sent.",
        "The way out for a pair is ``FirewallZones.remove_forwarding`` and then"
        " ``set_forwarding``, for a zone's default ``set_zone_defaults``; any other rule is put"
        " right on the device.",
        "The lists of two bindings are not judged one after the other: traffic this list blocks"
        " may pass by an allow rule of another. ``get_rule_table`` shows which rule comes first.",
        "the allow rule is written as the rule it is, and the driver's closing deny-all follows,"
        " save as ``get_acl`` states for a family with one rule table;",
    )


def test_p1_the_driver_adds_no_rule_for_replies() -> None:
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "Where such a table judges every packet, a list that blocks also blocks replies, unless a"
        " rule ahead of the block lets them pass. The caller writes that rule"
        " (``SwitchAclRule.replies_only``); the driver adds none",
    )
    _has(
        _member("firewall_zones:FirewallZones:set_forwarding"), "The driver adds no rule for them."
    )
    zones = importlib.import_module("testprotocols.firewall_zones").FirewallZones
    assert _doc(zones) == "Abstract contract for zone-based firewall administration."
    readme = _flat("docs/archetypes/README.md")
    for gone in ("let replies pass by a rule", "the rule that lets replies pass"):
        assert gone not in readme, gone


def test_p1_the_table_record() -> None:
    from testprotocols.models import (
        RuleAction,
        RuleInterface,
        RuleInterfaceKind,
        RuleSource,
        SwitchAclRule,
        TableRule,
    )

    assert [(m.name, m.value) for m in RuleSource] == [
        ("BINDING", "binding"),
        ("SHARED", "shared"),
        ("OTHER_BINDING", "other_binding"),
        ("ZONE_PAIR", "zone_pair"),
        ("ZONE_DEFAULT", "zone_default"),
        ("CLOSING", "closing"),
    ]
    fields = [(f.name, str(f.type), f.default, f.kw_only) for f in dataclasses.fields(TableRule)]
    assert fields == [
        ("rule", "SwitchAclRule", dataclasses.MISSING, True),
        ("source", "RuleSource", dataclasses.MISSING, True),
        ("ingress", "tuple[RuleInterface, ...]", dataclasses.MISSING, True),
        ("egress", "tuple[RuleInterface, ...]", dataclasses.MISSING, True),
    ]
    held = TableRule(
        rule=SwitchAclRule(RuleAction.DENY),
        source=RuleSource.ZONE_PAIR,
        ingress=(RuleInterface("lan", RuleInterfaceKind.INTERFACE_LIST),),
        egress=(),
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        held.source = RuleSource.BINDING  # type: ignore[misc]
    _has(
        _doc(TableRule),
        "The empty tuple means that it names none there: every interface.",
        "A rule of the binding's own list is equal to the one ``get_acl`` returns.",
        "each with its kind (``RuleInterface``), sorted by name and then by the kind's value.",
        "Several entries on one side are alternatives: the rule can match traffic on any of them.",
        "Where a rule requires an interface and an interface list on one side together, the field"
        " holds the interface, and the interface list is a word in ``rule.unreported_matches``.",
    )


def test_p1_what_a_table_rule_names_has_a_kind() -> None:
    from testprotocols.models import RuleInterface, RuleInterfaceKind

    assert [(m.name, m.value) for m in RuleInterfaceKind] == [
        ("INTERFACE", "interface"),
        ("INTERFACE_LIST", "interface_list"),
        ("ZONE", "zone"),
        ("UNSTATED", "unstated"),
    ]
    fields = [(f.name, str(f.type), f.default) for f in dataclasses.fields(RuleInterface)]
    assert fields == [
        ("name", "str", dataclasses.MISSING),
        ("kind", "RuleInterfaceKind", dataclasses.MISSING),
    ]
    port = RuleInterface("lan", RuleInterfaceKind.INTERFACE)
    assert port != RuleInterface("lan", RuleInterfaceKind.INTERFACE_LIST)  # one name, two objects
    with pytest.raises(dataclasses.FrozenInstanceError):
        port.name = "wan"  # type: ignore[misc]
    _has(
        _doc(RuleInterfaceKind),
        "A family that holds its zones as interface lists reads ``INTERFACE_LIST`` for them.",
        "``UNSTATED`` is the cannot-tell member: the rule gives the name only",
        "the driver looks the name up among the device's interfaces, interface lists and zones; a"
        " name found as more than one of these, or as none, reads ``UNSTATED``.",
    )
    _has(_doc(RuleInterface), "the name alone does not say which one the rule means.")


def test_p1_the_table_read() -> None:
    from testprotocols.access_lists import AccessLists

    assert str(inspect.signature(AccessLists.get_rule_table)) == (
        "(self, binding: 'AclBinding', direction: 'AclDirection') -> 'list[TableRule]'"
    )
    _has(
        _doc(AccessLists.get_rule_table),
        "Return the rules of the rule table that can match *binding*'s traffic in *direction*.",
        "in the order in which the device evaluates them",
        "No rule of that table that can match the traffic is left out",
        "The promise is for that table only.",
        "This member returns none of their rules, and the driver's docstring names each such stage"
        " and the bindings whose traffic it can decide.",
        "makes the read raise the no-acknowledgement error, naming the rule",
        "What the device does with traffic no rule of the table matches is stated in the driver's"
        " docstring.",
        "A family that binds a list to each interface refuses the member (``NotSupportedError``)",
    )


def _one_rule_table() -> str:
    readme = _flat("docs/archetypes/README.md")
    start = readme.index("- **One rule table.**")
    return readme[start : readme.index("- **Ambiguous object.**", start)]


def test_p1_the_place_of_an_access_list() -> None:
    rule = _one_rule_table()
    _has(
        rule,
        "A shared rule (`SwitchAclRule.beyond_binding`) that is held keeps its place where the"
        " request's order allows it, and is moved only where that order needs it,"
        " never only to put a block ahead of an allow.",
        "the caller writes the rule that lets them pass (`SwitchAclRule.replies_only`), and the"
        " driver adds none.",
        "stand ahead of each rule between two interfaces that lets the binding's traffic through,"
        " and of a zone's default.",
        "a zone's default does not count as a rule that blocks.",
        "provided that every rule of the request from the shared rule on has `RuleAction.DENY`:"
        " the same traffic is dropped.",
        "Any other order that cannot give this placement is refused per value",
    )
    assert "stays where it is" not in rule


def test_p1_an_example_of_a_changed_shared_rule() -> None:
    _has(
        _one_rule_table(),
        "Sent back equal, it stays, on `lan1` and `lan2`.",
        "the held one is removed, and the new one is written without an interface. It then allows"
        " `198.51.100.0/24` in from every interface of the device, not only from those two.",
    )


def test_p1_a_rule_for_replies_stands_ahead_of_a_block() -> None:
    _has(
        _one_rule_table(),
        "The one exception is an allow rule with `SwitchAclRule.replies_only`: held or new, shared"
        " or not, it stands ahead of each rule between two interfaces that blocks.",
        "An allow rule with `SwitchAclRule.replies_only` goes ahead of a block of the other list,"
        " whichever list is written, since it lets in nothing new.",
        "An allow rule among these, other than one with `SwitchAclRule.replies_only`, stands"
        " behind each rule between two interfaces that blocks that traffic",
    )
    _has(
        _flat("docs/archetypes/README.md"),
        "save between the access lists of two bindings and for an allow rule that matches replies"
        ' only ("One rule table")',
    )
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "an allow rule with ``replies_only`` ahead of a pair, or a rule of another binding, that"
        " blocks.",
    )
    _has(
        _member("firewall_zones:FirewallZones:set_forwarding"),
        "A pair that blocks goes behind an access-list allow rule for replies"
        " (``SwitchAclRule.replies_only``).",
    )


def test_p1_an_action_without_a_member_reads_allow_with_a_word() -> None:
    _has(
        _member("access_lists:AccessLists:get_acl"),
        "A rule whose action lets traffic pass in a way ``RuleAction`` has no member for, a faster"
        " path for instance, reads ``ALLOW`` with that action as a word there.",
        "Any other held rule whose action or addresses the record cannot state makes the read",
    )
    _has(
        _doc(_record("switch:SwitchAclRule")),
        "reads ``RuleAction.ALLOW`` and names that action in *unreported_matches*.",
        "sent back equal it is kept, left out it is removed.",
    )


def test_p1_the_lists_of_two_bindings_are_never_refused() -> None:
    _has(
        _one_rule_table(),
        "A block of either list goes ahead of an allow of the other where an order gives it"
        " without moving a held shared rule.",
        "Where no order gives this, the written rules stand behind those of the other binding, and"
        " the"
        " device decides: the first match.",
        "Neither case is refused",
        "`AccessLists.get_rule_table` shows which rule comes first.",
    )


def test_p1_the_place_of_a_zone_pair() -> None:
    _has(
        _one_rule_table(),
        "A pair that blocks is written behind each access-list allow rule with"
        " `SwitchAclRule.replies_only`, and ahead of every other access-list rule that allows and"
        " of every pair that accepts. A pair that accepts is written behind every access-list"
        " rule, the closing"
        " elements included, and behind every pair that blocks.",
        'Both stand ahead of the zones\' defaults ("Matched by key"). A rule that is off, or that'
        " cannot match the pair's traffic, does not count in any of this.",
        "the way out is `set_zone_defaults`.",
    )
    _has(
        _member("firewall_zones:FirewallZones:set_forwarding"),
        "On a family that holds the rules of all interfaces in one table, the pair is written at"
        ' the place "One rule table" (``docs/archetypes/README.md``) gives, or refused per value'
        " where no order gives it.",
    )


def test_p1_the_place_of_a_zone_default() -> None:
    _has(
        _one_rule_table(),
        "A zone's default is written behind every access-list rule, the closing elements"
        " included, and behind every zone pair, whatever its action. A default that is set again"
        " with the action it has is put in that place too.",
    )
    for member in ("add_zone", "set_zone_defaults"):
        _has(
            _member(f"firewall_zones:FirewallZones:{member}"),
            "On a family that holds the rules of all interfaces in one table, a zone's default is"
            ' written at the place "One rule table" (``docs/archetypes/README.md``) gives.',
        )


def test_p1_the_module_text_names_the_one_table_exception() -> None:
    _has(
        _doc(importlib.import_module("testprotocols.access_lists")),
        "On a family with one rule table nothing is unbound and the mark plays no part"
        " (``AccessLists.set_acl``).",
        "``get_rule_table`` returns all of that table that can match one binding's traffic.",
    )


def test_p1_the_read() -> None:
    doc = _member("access_lists:AccessLists:get_acl")
    _has(
        doc,
        "the read reports every rule that names the binding's interface and no other, whoever"
        " made it, and every rule that names no interface, or names this one together with"
        " others, with ``beyond_binding=True``.",
        "They can decide the same traffic first: ``get_rule_table`` returns them all, in order.",
        "A list that holds ``beyond_binding`` rules only means that the binding has no filter of"
        " its own; no allow rule is appended to it.",
        # Open point 2, the one case in which a word names another rule here.
        "Where a binding has rules of its own there and no closing element, the allow rule that is"
        " appended names in ``unreported_matches`` the rules between two interfaces, and the"
        " zones' defaults, that can decide the traffic none of the binding's rules matches.",
        "The closing element is returned as a rule where the binding has no other rule of its own;"
        " ``beyond_binding`` rules do not count.",
        "It is returned too, in its place, where an allow rule of the list that is on comes after"
        " it, since it decides that rule's traffic first.",
        "every rule of it is reported with ``beyond_binding=False``",
    )
    for gone in ("no function reports it", "stands behind", "without that word", "replies"):
        assert gone not in doc, gone


def test_p1_adds_no_exception_to_the_shared_object_scope() -> None:
    readme = _flat("docs/archetypes/README.md")
    assert '"Shared-object scope" names the only exceptions.' in readme
    scope = readme[readme.index("- **Shared-object scope.**") :]
    scope = scope[: scope.index("- **Asynchronous read.**")]
    assert "Third, one routing process" in scope
    assert "Fourth, a port that holds a QoS rule list" in scope
    # Of a later proposal (router state as found, P12, row 18), and about DHCP.
    assert "Fifth, a DHCP change" in scope
    assert "Sixth" not in scope
    assert "beyond_binding" not in scope


# --- P2: neighbour discovery, and the order of two address families ---


def test_p2() -> None:
    doc = _member("access_lists:AccessLists:set_acl")
    _has(
        doc,
        "The closing element denies IPv6 neighbour discovery as well.",
        "lists a rule that allows it (``RuleProtocol.ICMP6``). A driver adds no such rule of its"
        " own.",
        "The order between an IPv4 rule and an IPv6 rule decides no packet, so any is accepted.",
        "A rule that names neither family is written into both lists",
        "``get_acl`` reports a rule that both lists hold once",
        "Between two of them it returns the IPv4 rules first.",
        "On every device, a protocol of one family with an address of the other is a caller error"
        " (``ValueError``)",
        "reads back with it as source and any address as destination.",
    )
    assert doc.index("deny-all closing element.") < doc.index("neighbour discovery as well.")
    read = _member("access_lists:AccessLists:get_acl")
    _has(read, "``RuleProtocol.ICMP6`` whose ``unreported_matches`` name the ICMPv6 types")


# --- P3: the text of the field, the keys, PortMapping ---

_WITH_THE_FIELD = [
    "sdwan_appliance:L3Rule",
    "sdwan_appliance:L7Rule",
    "sdwan_appliance:ShapingRule",
    "sdwan_appliance:UplinkSelectionRule",
    "sdwan_appliance:PortForwardRule",
    "sdwan_appliance:OneToOneNatRule",
    "sdwan_appliance:OneToManyNatRule",
    "sdwan_appliance:VpnExclusion",
    "firewall:FirewallRule",
    "firewall:NatRule",
    "firewall:PortMapping",
    "switch:SwitchAclRule",
    "switch:QosRule",
    "router:OutboundNatRule",
]


@pytest.mark.parametrize("path", _WITH_THE_FIELD)
def test_p3_one_text_on_every_record(path: str) -> None:
    record = _record(path)
    assert _field(record, "unreported_matches") == ("tuple[str, ...]", (), True)
    doc = _doc(record)
    # ``PortMappingProtocol`` has no ``ANY``: that record says that the read raises
    protocol = (
        ""
        if path == "firewall:PortMapping"
        else " A protocol that ``RuleProtocol`` has no member for reads ``RuleProtocol.ANY``, with"
        " the protocol in this field."
    )
    _has(
        doc,
        "*unreported_matches* names each match condition that no field of the record states, in"
        " the device's own words, with its value (``dscp=46``, not ``dscp``). The words are"
        " sorted, so two reads of one rule are equal. The empty tuple means that the reported"
        f" fields are the whole match.{protocol} When a later release gives a"
        " condition a field of its own, its word also stays here for the deprecation period, 6"
        " months, beside the new field. Where the member says so, a rule also names here another"
        " rule, of this list or another, that decides part of its traffic.",
    )
    assert "each further condition" not in doc


@pytest.mark.parametrize(
    ("path", "key"),
    [
        ("sdwan_appliance:ShapingRule", "Its key is its match and *unreported_matches*"),
        ("switch:QosRule", "Its key is its selection and *unreported_matches*"),
        (
            "sdwan_appliance:UplinkSelectionRule",
            "Its key is ``(scope, match, unreported_matches)``",
        ),
        (
            "sdwan_appliance:PortForwardRule",
            "identified by ``(protocol, public ports, uplink, unreported_matches)``",
        ),
        (
            "sdwan_appliance:PortForwardRule",
            "the parent's key and its own ``(protocol, public ports, unreported_matches)``",
        ),
        (
            "sdwan_appliance:OneToManyNatRule",
            "the parent's key and its own ``(protocol, public ports, unreported_matches)``",
        ),
        (
            "sdwan_appliance:OneToOneNatRule",
            "identified by ``(public_ip, uplink, unreported_matches)``",
        ),
        (
            "sdwan_appliance:OneToManyNatRule",
            "identified by ``(public_ip, uplink, unreported_matches)``",
        ),
    ],
)
def test_p3_the_keys(path: str, key: str) -> None:
    doc = _doc(_record(path))
    _has(doc, key, "the words compared as a set")


@pytest.mark.parametrize(
    ("path", "key"),
    [
        ("nat_rules:NatRules:set_one_to_one_rules", "``(public_ip, uplink, unreported_matches)``"),
        ("nat_rules:NatRules:set_one_to_many_rules", "``(public_ip, uplink, unreported_matches)``"),
        (
            "nat_rules:NatRules:set_one_to_many_rules",
            "each forward's ``(protocol, public ports, unreported_matches)``",
        ),
        (
            "nat_rules:NatRules:set_port_forwarding_rules",
            "``(protocol, public ports, uplink, unreported_matches)``",
        ),
        (
            "traffic_shaping:TrafficShaping:set_shaping_rules",
            "the rule's match and *unreported_matches*",
        ),
        ("switch_qos:SwitchQos:set_rules", "the rule's selection and *unreported_matches*"),
        (
            "sdwan_policy_manager:SdwanPolicyManager:set_uplink_selection",
            "``(scope, match, unreported_matches)``",
        ),
    ],
)
def test_p3_the_members_that_repeat_a_key(path: str, key: str) -> None:
    assert key in _member(path)


def test_p3_port_mapping_and_the_nested_records() -> None:
    assert dataclasses.fields(_record("firewall:PortMapping"))[-1].name == "unreported_matches"
    _has(
        _member("firewall:Firewall:add_port_mapping"),
        "A mapping with a non-empty ``unreported_matches`` is refused per value"
        " (``NotSupportedError``)",
    )
    _has(
        _doc(_record("firewall:PortMapping")),
        "``PortMappingProtocol`` has no ``ANY``, so the read raises over a mapping of a protocol",
    )
    assert "reads ``RuleProtocol.ANY``" not in _doc(_record("firewall:PortMapping"))
    _has(_doc(_record("sdwan_appliance:NatInboundAllow")), "makes the read raise")
    _has(
        _doc(_record("sdwan_appliance:FlowMatch")),
        "``VpnExclusion`` or ``UplinkSelectionRule`` around it",
    )


def test_p3_the_rule_on_match_conditions() -> None:
    _has(
        _flat("docs/archetypes/README.md"),
        "with its value (`dscp=46`, not `dscp`), the words sorted",
        "a writer may give the field, the word, or both; where they disagree, the call is a"
        " `ValueError`.",
    )


# --- P4: VPN exclusions ---


def test_p4_record() -> None:
    record = _record("sdwan_appliance:VpnExclusion")
    assert [f.name for f in dataclasses.fields(record)] == ["match", "exit", "unreported_matches"]
    _has(
        _doc(record),
        "The key is ``(match, unreported_matches)``",
        "The word by which two overlapping exclusions name each other is not part of the key",
    )


def test_p4_read() -> None:
    _has(
        _member("site_to_site_vpn:SiteToSiteVpn:get_vpn_exclusions"),
        "The list is in evaluation order; the first match decides.",
        '``form="legacy"`` has no place for it and raises the no-acknowledgement error',
        "It is no condition either: alone it does not make the legacy form raise.",
        "The LAN interfaces a write binds an exclusion to are the device's form of it and no"
        " condition.",
        "two held exclusions with different exits and overlapping matches each name the other",
        # A policy entry past another tunnel (every rule shown, P3).
        "is reported by ``get_policy_routes``",
    )


def test_p4_write() -> None:
    doc = _member("site_to_site_vpn:SiteToSiteVpn:set_vpn_exclusions")
    _has(
        doc,
        "Replace the ordered list of overlay exclusions with *rules*.",
        "An exclusion is identified by ``(match, unreported_matches)``",
        "The word by which two overlapping exclusions name each other"
        " (``get_vpn_exclusions``) is not part of the key",
        "The position is not part of the key. A request that holds the same exclusions in another"
        " order is sent.",
        "binds each new one to every LAN interface of the overlay",
        "refuses per value a request in which two exclusions with different exits overlap in"
        " their match, naming both, unless both are held and given back as read.",
        "It is the exclusion with that match and the empty tuple.",
        "as-found list of overlay exclusions",
    )
    assert "vendor rule kind" not in doc
    assert "rule set" not in doc


# --- P5: outbound NAT rules ---


def test_p5_record() -> None:
    record = _record("router:OutboundNatRule")
    fields = [(f.name, str(f.type), f.default, f.kw_only) for f in dataclasses.fields(record)]
    assert fields == [
        ("uplink", "str | None", dataclasses.MISSING, False),
        ("source_cidrs", "tuple[str, ...]", (), False),
        ("translated_address", "str | None", None, False),
        ("enabled", "bool", True, True),
        ("destination_cidrs", "tuple[str, ...]", (), True),
        ("leaves_untranslated", "bool", False, True),
        ("unreported_matches", "tuple[str, ...]", (), True),
    ]
    doc = _doc(record)
    _has(
        doc,
        "*uplink* is ``None`` where the device's own rule names no interface that the traffic"
        " leaves through, so it applies to every uplink. It is never derived",
        '``""`` and ``"any"`` are a caller error (``ValueError``).',
        "``leaves_untranslated=True`` means that traffic the rule matches leaves with its own"
        " source address, and no later rule translates it.",
        "a request that gives both is a caller error (``ValueError``)",
        "*destination_cidrs* limits the destinations the rule matches",
        "A rule is identified by ``(uplink, source_cidrs, destination_cidrs,"
        " unreported_matches)``, the prefixes compared as sets and by value.",
        "Several rules may share an uplink.",
    )
    assert "One rule per uplink" not in doc


@pytest.mark.parametrize("name", ["set_outbound_rules", "get_outbound_rules"])
def test_p5_the_whole_list(name: str) -> None:
    doc = _member(f"nat_rules:NatRules:{name}")
    _has(
        doc,
        "The list is every outbound source-NAT rule the device holds, whoever made it, in"
        " evaluation order; the first match decides.",
        "The empty list means that no rule translates outbound traffic.",
        "ahead of every zone's masquerade rule",
        "names that rule in ``unreported_matches``",
    )
    for gone in ("name mark", "one per uplink", "no particular order", "keyed by ``uplink``"):
        assert gone not in doc, gone


def test_p5_write() -> None:
    _has(
        _member("nat_rules:NatRules:set_outbound_rules"),
        "*rules* replaces the whole list. A held rule that *rules* leaves out is removed, also one"
        " made by hand.",
        "with ``None`` the rule is not limited by an interface",
        "is written in one commit where the family has one. Elsewhere the driver's docstring"
        " states the moment between the steps as a loss (``lossy:``), with its source.",
        "a request that gives them places one device rule cannot hold splits it",
        "is refused per value where a mapping that stands ahead would translate traffic it exempts",
    )


def test_p5_an_exemption_held_as_a_line_of_a_list() -> None:
    _has(
        _member("nat_rules:NatRules:get_outbound_rules"),
        "On a device that holds an exemption as a line of a translation rule's list, and not as a"
        " rule of its own, the line reads as a rule of its own, ahead of the rule it stands in;"
        " the same line in the lists of several rules reads as one exemption.",
        "Where a later rule could still translate the traffic, the read raises the"
        " no-acknowledgement error, naming the list.",
    )
    _has(
        _member("nat_rules:NatRules:set_outbound_rules"),
        "On a device that holds an exemption as a line of a translation rule's list"
        " (``get_outbound_rules``), a write puts the line in the list of every later rule of that"
        " uplink. An exemption with no later rule has no list to stand in and is refused per"
        " value.",
    )


def test_p5_a_repeated_key_is_a_caller_error() -> None:
    _has(
        _member("nat_rules:NatRules:set_outbound_rules"),
        "A request holding two entries of one key is a caller error (``ValueError``), naming the"
        " key",
    )


# --- P6: the "any" uplink ---


@pytest.mark.parametrize("name", ["PortForwardRule", "OneToOneNatRule", "OneToManyNatRule"])
def test_p6(name: str) -> None:
    _has(
        _doc(_record(f"sdwan_appliance:{name}")),
        '``"any"`` in *uplink* is every uplink',
        'A read reports ``"any"`` only where the device\'s own entry names no uplink and so applies'
        " to every one. It is never derived from the uplinks an entry happens to cover.",
        "An entry that names several uplinks reads as one rule for each of them",
    )


# --- P7: several addresses per side ---


def test_p7_record() -> None:
    record = _record("sdwan_appliance:L3Rule")
    for name in ("src_cidr", "dst_cidr"):
        assert _field(record, name) == ("str | None", "any", False)
    for name in ("src_cidrs", "dst_cidrs"):
        assert _field(record, name) == ("tuple[str, ...] | None", None, True)
    rule = record(
        importlib.import_module("testprotocols.models").RuleAction.DENY, src_cidr="192.0.2.0/24"
    )
    assert (rule.src_cidr, rule.src_cidrs, rule.dst_cidr) == ("192.0.2.0/24", None, "any")
    doc = _doc(record)
    _has(
        doc,
        "The addresses have two forms each",
        "A driver fills both. ``None`` in a text reads as any address, as announced",
        "The order of the prefixes has no meaning",
        "Deprecated: *src_cidr* and *dst_cidr*; use *src_cidrs* and *dst_cidrs*, which default to"
        " ``()`` at removal.",
    )
    assert "with ``None`` meaning unconstrained" not in doc


def test_p7_register() -> None:
    register = _flat("packages/testprotocols/DEPRECATIONS.md")
    assert "| `UplinkStatus.ip`, `gateway`, `public_ip`, `primary_dns` and" in register
    assert 'L3Rule.src_cidr`, `dst_cidr` (`"any"`), `UplinkStatus' not in register
    assert "`src_cidrs`, `dst_cidrs`" in register


# --- P8: a DSCP match ---


def test_p8_the_sixth_kind() -> None:
    from testprotocols.models import DscpMatch, TrafficMatch

    assert typing.get_args(TrafficMatch)[-1] is DscpMatch
    assert len(typing.get_args(TrafficMatch)) == 6
    assert DscpMatch(frozenset({46, 34})) == DscpMatch(frozenset({34, 46}))
    DscpMatch(frozenset())  # a plain record: the write member raises
    assert _doc(DscpMatch) == (
        "Traffic that arrives with one of these DSCP values, each 0 to 63; at least one."
    )
    _has(
        _doc(_record("sdwan_appliance:ShapingRule")),
        "``DscpMatch`` states a rule whose only condition is the DSCP value.",
        "has *match* ``None`` and names every one of them there: no driver picks one.",
        "In a write, a rule with no match and no such word is a caller error (``ValueError``).",
    )
    _has(
        _doc(_record("sdwan_appliance:L7Rule")),
        "has *match* ``None`` and names every one of them there: no driver picks one.",
        "every family refuses it per value",
    )
    _has(
        _member("traffic_shaping:TrafficShaping:set_shaping_rules"),
        "with no value, or with one outside 0 to 63, is a caller error (``ValueError``)",
        "refuses several per value",
        "refuses a set the mask cannot express",
    )


def test_p8_a_port_match_held_for_ipv4_only_is_a_stated_exception() -> None:
    _has(
        _doc(_record("sdwan_appliance:ShapingRule")),
        "a family that holds every ``PortMatch`` for IPv4 packets only accepts one and reads it"
        " without a word for the address family.",
        "Such a rule takes no IPv6 packet, and its empty tuple does not say so; the driver's"
        " docstring does (``lossy:``).",
    )
    _has(
        _member("traffic_shaping:TrafficShaping:get_shaping_rules"),
        "One condition can be missing there: on a family that holds every ``PortMatch`` for IPv4"
        " packets only, a rule on a port reads without a word for the address family",
    )
    readme = _flat("docs/archetypes/README.md")
    exceptions = readme[readme.index("The contract itself states these exceptions") :]
    exceptions = exceptions[: exceptions.index("A member's docstring that defines a mark")]
    _has(
        exceptions,
        "`TrafficShaping.get_shaping_rules`, on a family that holds every `PortMatch` for IPv4"
        " packets only, reports a rule on a port without a word for the address family",
    )
    _has(readme, "One exception, on a port match, is named below.")


# --- P9: the scope of a limit ---


def test_p9() -> None:
    from testprotocols.models import LimitScope

    assert [(m.name, m.value) for m in LimitScope] == [("CLASS", "class"), ("CLIENT", "client")]
    record = _record("sdwan_appliance:ShapingRule")
    assert _field(record, "limit_scope") == ("LimitScope", LimitScope.CLASS, True)
    doc = _doc(record)
    _has(
        doc,
        "``bandwidth_limit_kbps`` caps the traffic the rule matches (``None`` = uncapped), and"
        " *limit_scope* says whether all of it shares the limit (``LimitScope.CLASS``) or each"
        " client has the limit for itself (``LimitScope.CLIENT``).",
        "A family refuses per value a limit with a scope it does not hold.",
        "A held rule with a limit of each scope makes the read raise.",
    )
    assert "caps the class" not in doc


# --- P10: a role with no hub ---


def test_p10() -> None:
    doc = _member("site_to_site_vpn:SiteToSiteVpn:set_vpn_config")
    _has(
        doc,
        "An empty hub list is accepted under every role that then reads back; otherwise it is"
        " refused per value (``NotSupportedError``), naming the role.",
    )
    assert "accepted under every role." not in doc


# --- P11: accept means every protocol ---


def test_p11() -> None:
    _has(
        _member("firewall_zones:FirewallZones:set_forwarding"),
        "``ACCEPT`` lets the traffic from *src_zone* to *dst_zone* pass whatever its protocol",
        "Replies are promised only where the pair from *dst_zone* to *src_zone* accepts too.",
    )
    for name in ("add_zone", "set_zone_defaults"):
        _has(
            _member(f"firewall_zones:FirewallZones:{name}"),
            "``DefaultAction.ACCEPT`` covers every protocol, as in ``set_forwarding``. A family"
            " that cannot accept every protocol there refuses it per value.",
        )
    _has(
        _member("firewall_zones:FirewallZones:list_forwarding"),
        "``ACCEPT`` is reported only for a pair that accepts every protocol.",
        "the read raises the no-acknowledgement error, naming the pair.",
    )
    _has(
        _doc(_record("firewall:ZonePolicy")),
        "``DefaultAction.ACCEPT`` covers every protocol (``FirewallZones.set_forwarding``).",
    )


# --- P12: a host name that does not resolve ---


def test_p12() -> None:
    _has(
        _member("network_probe:NetworkProbe:icmp_can_reach"),
        "*host* is an address or a host name.",
        "the call raises the rejection error, naming *host*, and never returns ``False``.",
        "refuses a host name per value and takes addresses only.",
    )
    for name in ("tcp_can_connect", "udp_can_reach"):
        _has(
            _member(f"network_probe:NetworkProbe:{name}"),
            "A host name the device cannot resolve raises, as ``icmp_can_reach`` states.",
        )


# --- the tracking files ---


def test_gaps() -> None:
    gaps = _flat("packages/testprotocols/GAPS.md")
    start = gaps.index("rules without the driver's mark that no function reports [")
    unmarked = gaps[start : gaps.index("objects that a read leaves out on some families [")]
    # Ended by P5 and P1.
    assert "- `NatRules.get_outbound_rules`" not in unmarked
    assert "- `AccessLists.get_acl`" not in unmarked
    # Narrowed on 2026-12-27 to the 2 families whose driver cannot read the entries yet.
    assert "- `SiteToSiteVpn.get_policy_routes`" in unmarked
    assert "- `NatRules.get_port_forwarding_rules`" not in unmarked
    # Closed on 2026-12-27: the table read returns the rules neither list reports.
    assert (
        "`AccessLists.get_rule_table` returns every rule of the device's rule table that can match"
        " a binding's traffic" in unmarked
    )
    assert "`access_lists.py`" in unmarked
    assert "Both reads now report every rule that belongs to their list" in unmarked
    across = gaps[gaps.index("an order across two rule lists that share one device list [") :]
    across = across[: across.index("rules without the driver's mark that no function reports [")]
    assert "`access_lists.py`, `firewall_zones.py`" in across
    assert "a read does show the order, `AccessLists.get_rule_table`" in across
    assert (
        "**Refused by design, not for now:** `AccessLists.get_rule_table` (2 of 8, 0 of 3, from"
        " 2026-12-27)" in gaps
    )
    assert "a shaping rule by application, application class, host name or DSCP value" in gaps
    for title in (
        "a 1:1 NAT rule that allows a protocol outside `RuleProtocol`",
        "a port mapping of a protocol outside `PortMappingProtocol`",
        "a shaping rule with a limit of each scope",
    ):
        assert title in gaps, title
    assert "The `ShapingRule` limit stays recorded here." not in gaps
    assert "stages outside the one rule table" in gaps


def test_the_table_read_has_a_manifest_row() -> None:
    design = (ROOT / "docs/architecture/managed-router-protocol-design.md").read_text("utf-8")
    (row,) = [line for line in design.splitlines() if line.startswith("| M121 |")]
    assert "`testprotocols:AccessLists.get_rule_table(binding, direction)`" in row
    assert "documented per-method unsupported case (2 of 8 router families" in row


def test_the_delta_records_the_decisions_of_pr_145() -> None:
    proposal = _flat("docs/proposals/2026-12-25-filter-and-nat-rules.md")
    delta = proposal[proposal.index("## Design delta (2026-12-27)") :]
    delta = delta[: delta.index("## Review response")]
    _has(
        delta,
        "Decided by the maintainer on 2026-12-27",
        "They reverse open point 1",
        "`AccessLists.get_rule_table(binding, direction) -> list[TableRule]`",
        "`SwitchAclRule.replies_only`",
        "`set_forwarding` writes a blocking pair behind such a rule",
        "It also stands ahead of a block in the list of another binding",
        "never only to put a block ahead of an allow",
        "reads `ALLOW`, with that action as a word in `unreported_matches`",
        "`RuleInterface(name, kind)` is a frozen record",
        "The maintainer accepted these two points on 2026-12-27:",
        "it is complete for the device's one rule table",
        "as a stated exception to accepted P8",
        "Several entries on one side are alternatives",
        "beside it the interface list is the entry",
        "is looked up among the interface lists too",
    )
