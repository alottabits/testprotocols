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


def test_p1_field() -> None:
    record = _record("switch:SwitchAclRule")
    assert dataclasses.fields(record)[-1].name == "beyond_binding"
    assert _field(record, "beyond_binding") == ("bool", False, True)
    _has(
        _doc(record),
        "``beyond_binding`` says how far the rule reaches.",
        "``AccessLists.set_acl`` keeps such a rule and never changes it.",
        "A family that binds lists reads ``False`` for every rule and refuses ``True`` per value.",
        "Which bindings share a bound list is read with ``get_bound_list``.",
        "The field says nothing about who made the rule.",
    )


def test_p1_the_write() -> None:
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "On a family with one rule table the mark plays no part.",
        "On a family that holds the rules of all interfaces in one table, the list of an"
        " ``InterfaceBinding`` is the rules that name its interface and no other, whoever made"
        " them, and the rules that also filter other bindings",
        "It never changes, moves or removes the second kind: *rules* holds each of them, equal to"
        " the held rule, its state included, and in the held order.",
        "A request that leaves one out, changes one or reorders them is refused per value",
        "this member never creates one.",
        "An empty *rules* is refused in the same way while such a rule is held",
        "write the ``beyond_binding`` rules alone",
        "The closing element denies the traffic of this binding only.",
        "An empty *rules* removes a held rule of the binding's own that the read raises over",
    )


def test_p1_the_rules_that_belong_to_neither_access_list() -> None:
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "Three kinds of rule belong to ``FirewallZones``, not to this list or to that of a"
        " ``ManagementBinding``. A rule that names an interface on each side, and a rule that"
        " ``FirewallZones`` reads as a zone's default (``Zone.default_input``,"
        " ``default_forward``, ``default_output``), stay where they are held. The third is the"
        " rule by which some families let replies pass.",
    )
    _has(
        _member("access_lists:AccessLists:get_acl"),
        "A rule that ``FirewallZones`` reads as a zone's default, and the rule that lets"
        " replies pass, are not reported either, here or for a ``ManagementBinding``.",
        "within what ``list_forwarding`` states",
        "Where that read leaves the rule out, no function reports it, for now (``GAPS.md``,"
        " 2026-12-26)",
    )


def test_p1_the_list_judges_the_opening_of_a_connection() -> None:
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "On a family with one rule table the list judges the opening of a connection, and replies"
        " pass the list; the driver's docstring says how. Where that takes a rule, this member"
        " writes the"
        " rule ahead of every access-list rule that can block replies, where no held rule in"
        " such a place lets replies pass, and never moves or"
        ' removes a held one (a stated exception to "Reads back",'
        " ``docs/archetypes/README.md``).",
    )


def _one_rule_table() -> str:
    readme = _flat("docs/archetypes/README.md")
    start = readme.index("- **One rule table.**")
    return readme[start : readme.index("- **Ambiguous object.**", start)]


def test_p1_the_place_among_the_rules_between_two_interfaces() -> None:
    rule = _one_rule_table()
    # "Matched by key": a block of either list goes first.
    ordered = (
        "Only the binding's own rules and the closing element are placed. A rule with"
        " `SwitchAclRule.beyond_binding` stays where it is, and a request that holds these alone,"
        " as held, is always sent.",
        "The own rules and the closing element stand ahead of each rule between two interfaces"
        " that lets the binding's traffic through, and of a zone's default. Those"
        " that can block replies stand behind the rule that lets replies pass.",
        "The own allow rules stand behind each rule between two interfaces that blocks that"
        ' traffic ("Matched by key"); a zone\'s default does not count as a rule that blocks.',
        "In a list that differs from the read every own rule, one already held included, is"
        " placed this way.",
        "the closing element stands ahead of both, provided that every rule of the request from"
        " the `beyond_binding` rule on has `RuleAction.DENY`: the same traffic is dropped.",
        # Behind the exception for the closing element, so that the two do not contradict.
        "Any other order that cannot give this placement is refused per value, naming the rules in"
        " the way, and nothing is sent.",
    )
    _has(rule, *ordered)
    places = [rule.index(sentence) for sentence in ordered]
    assert places == sorted(places)
    _has(
        _member("access_lists:AccessLists:set_acl"),
        "A list equal to what ``get_acl`` gives sends nothing, and its rules keep their places. In"
        " any other list a rule that names a rule of ``FirewallZones`` in ``unreported_matches``"
        " is refused per value: it would not read back with that word. The way out is to drop the"
        " word.",
        "The own rules and the closing element are placed among the rules of ``FirewallZones`` and"
        ' of other bindings as "One rule table" (``docs/archetypes/README.md``) states. An order'
        " that cannot give this is refused per value, naming the rules in the way, and nothing is"
        " sent.",
        "The way out for a pair is ``FirewallZones.remove_forwarding`` and then"
        " ``set_forwarding``, for a zone's default ``set_zone_defaults``: each gives the rule its"
        " place. Where the list of another binding is in the way, the write is refused for a list"
        " equal to the read too, and the way out is to remove that binding's own filter first."
        " Any other rule is put right on the device.",
        "each open part written as the explicit allow rule the read gave (the driver's closing"
        " deny-all then follows), save as ``get_acl`` states for a family with one rule table;",
    )


def test_p1_an_own_rule_behind_an_accepting_rule_names_it() -> None:
    doc = _member("access_lists:AccessLists:get_acl")
    _has(
        doc,
        "An own rule of a binding, that of a ``ManagementBinding`` and a closing element returned"
        " as a rule included, that stands behind an accepting rule of ``FirewallZones`` (a rule"
        " between two interfaces or a zone's default) which can decide the same traffic first"
        " names that rule in ``unreported_matches``; the list without that word is another list to"
        " ``set_acl``.",
        "Where a binding has rules of its own or a closing element, and that element is missing or"
        " stands behind such an accepting rule, an allow rule is appended.",
        "It names in ``unreported_matches`` the rules between two interfaces, and the zones'"
        " defaults, that can decide the traffic none of the binding's rules matches.",
        "The list written back unchanged leaves the open end as held. In any other list the caller"
        " drops the word, and the plain allow rule then keeps the end open.",
        "No allow rule is appended where the device discards what no rule of its table matches and"
        " no such accepting rule can decide that traffic: the list is closed without the element.",
        "The closing element is returned as a rule where the binding has no other rule of its own;"
        " ``beyond_binding`` rules do not count.",
    )
    # One paragraph on the appended allow rule, not two.
    assert doc.count("the traffic none of") == 1


def test_p1_the_lists_of_two_bindings() -> None:
    _has(
        _one_rule_table(),
        "Where the table holds the lists of two bindings that the same traffic can match (ingress"
        " of one interface, egress of another), traffic passes only if both lists let it through."
        " Where the family's table has no form that gives this, the write is refused per value,"
        " naming the other binding, and nothing is sent. The way out is to remove the other"
        " binding's own filter first. This holds for a list equal to the read too.",
    )


def test_p1_the_place_of_a_zone_pair() -> None:
    _has(
        _one_rule_table(),
        "A pair that blocks is written ahead of every access-list rule and of every pair that"
        " accepts. A pair that accepts is written behind every access-list rule, the closing"
        " elements included, and behind every pair that blocks. Both stand ahead of the zones'"
        ' defaults ("Matched by key"). An order that cannot give this is refused per value,'
        " naming the rules in the way; for a zone's default in the way, the way out is"
        " `set_zone_defaults`.",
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


def test_p1_the_rule_that_lets_replies_pass() -> None:
    _has(
        _doc(importlib.import_module("testprotocols.firewall_zones").FirewallZones),
        "A family that holds the rules of all interfaces in one table may need a rule that lets"
        " replies pass. The rule belongs to this capability, stands ahead of every access-list"
        " rule that can block replies, and is reported by no read. The write that needs it first,"
        " of a zone pair or of an access list, writes it where no held rule in such a place lets"
        ' replies pass (a stated exception to "Reads back",'
        " ``docs/archetypes/README.md``). ``AccessLists`` never moves or removes it. The driver's"
        " docstring states the rule.",
    )
    readme = _flat("docs/archetypes/README.md")
    assert (
        "One exception is named: a family that holds the rules of all interfaces in one table may"
        " let replies pass by a rule. The write that needs that rule first, of a zone pair"
        " (`FirewallZones`) or of an access list (`AccessLists.set_acl`), writes it ahead of"
        " every rule that can block replies, where no held rule in such a place lets them pass,"
        " and no read reports it. No member removes it (a stated departure from"
        ' "Undo"): it lets through only the traffic of a connection that was let in already.'
    ) in readme
    assert 'One exception, the rule that lets replies pass, is named under "Reads back".' in readme


def test_p1_the_module_text_names_the_one_table_exception() -> None:
    _has(
        _doc(importlib.import_module("testprotocols.access_lists")),
        "On a family with one rule table nothing is unbound and the mark plays no part"
        " (``AccessLists.set_acl``).",
    )


def test_p1_the_read() -> None:
    doc = _member("access_lists:AccessLists:get_acl")
    _has(
        doc,
        "the read reports every rule that names the binding's interface and no other, whoever"
        " made it, and every rule that names no interface, or names this one together with"
        " others, with ``beyond_binding=True``.",
        "A rule that names an interface on each side is not reported",
        "A list that holds ``beyond_binding`` rules only means that the binding has no filter of"
        " its own; no allow rule is appended to it.",
        "every rule of it is reported with ``beyond_binding=False``",
    )
    assert "without the driver's mark" not in doc
    assert "but those named below" not in doc


def test_p1_shared_object_scope_names_the_fourth_exception() -> None:
    readme = _flat("docs/archetypes/README.md")
    assert '"Shared-object scope" names the only exceptions.' in readme
    assert "Fourth, a filter rule that several bindings share (`SwitchAclRule.beyond_binding`)" in (
        readme
    )
    assert "a request that changes, moves, leaves out or adds one is refused" in readme
    assert "two exceptions" not in readme.lower()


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
    _has(
        doc,
        "*unreported_matches* names each match condition that no field of the record states, in"
        " the device's own words, with its value (``dscp=46``, not ``dscp``). The words are"
        " sorted, so two reads of one rule are equal. The empty tuple means that the reported"
        " fields are the whole match. A protocol that ``RuleProtocol`` has no member for reads"
        " ``RuleProtocol.ANY``, with the protocol in this field. When a later release gives a"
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
        # Not ended by P4 (``GAPS.md``, 2026-12-26): a policy entry past another tunnel.
        "is reported by no function, for now",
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
    # Not ended: P4 covers the record only.
    assert "- `SiteToSiteVpn.get_vpn_exclusions`" in unmarked
    assert "- `NatRules.get_port_forwarding_rules`" in unmarked
    # On both one-table families a rule between two interfaces can be reported by neither read.
    assert "and on the other, a rule between two interfaces that are not both zones" in unmarked
    assert "`access_lists.py`" in unmarked
    assert "Both reads now report every rule that belongs to their list" in unmarked
    across = gaps[gaps.index("an order across two rule lists that share one device list [") :]
    across = across[: across.index("rules without the driver's mark that no function reports [")]
    assert "`access_lists.py`, `firewall_zones.py`" in across
    assert (
        "an own allow rule that another hand put ahead of a pair that blocks reads without a word"
        " on it, and writing that read back keeps the order; a rule with"
        " `SwitchAclRule.beyond_binding` that blocks, behind a pair that accepts, reads without"
        " one too"
    ) in across
    assert "a shaping rule by application, application class, host name or DSCP value" in gaps
    for title in (
        "a 1:1 NAT rule that allows a protocol outside `RuleProtocol`",
        "a port mapping of a protocol outside `PortMappingProtocol`",
        "a shaping rule with a limit of each scope",
    ):
        assert title in gaps, title
    assert "The `ShapingRule` limit stays recorded here." not in gaps
