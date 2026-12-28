"""Pins of the rule-list, VLAN, BGP and static-route items of the proposals of 2026-12-27.

``docs/proposals/2026-12-27-every-rule-shown.md``, ``2026-12-27-lan-and-routing-records.md`` (P2 to
P5) and ``2026-12-27-probes-and-routes-shown.md`` (P2 to P5): the shape and the defaults of each
record and member, and the sentences the docstrings gain and lose.
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
import typing

import pytest


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _attr(path: str) -> typing.Any:
    module, _, names = path.partition(":")
    found: typing.Any = importlib.import_module(f"testprotocols.{module}")
    for name in names.split(":"):
        found = getattr(found, name)
    return found


def _params(path: str) -> dict[str, tuple[str, object, bool]]:
    """Name, annotation, default and keyword-only of each parameter but ``self``."""
    found = inspect.signature(_attr(path)).parameters
    return {
        name: (
            str(p.annotation),
            p.default if p.default is not p.empty else "required",
            p.kind is p.KEYWORD_ONLY,
        )
        for name, p in found.items()
        if name != "self"
    }


def _fields(record: typing.Any) -> dict[str, tuple[str, object, bool]]:
    return {
        f.name: (
            str(f.type),
            f.default if f.default is not dataclasses.MISSING else "required",
            bool(f.kw_only),
        )
        for f in dataclasses.fields(record)
    }


def _values(enum: typing.Any) -> dict[str, str]:
    return {m.name: m.value for m in enum}


def _has(doc: str, *sentences: str) -> None:
    for sentence in sentences:
        assert sentence in doc, sentence


VRF = ("str | None", None, True)

# --- every-rule-shown, P1: the vrf argument ---

RULE_LISTS = [
    *(
        f"l3_firewall:L3Firewall:{verb}_{name}_rules"
        for name in ("outbound", "inbound", "vpn")
        for verb in ("get", "set")
    ),
    "l7_firewall:L7Firewall:get_rules",
    "l7_firewall:L7Firewall:set_rules",
    *(
        f"nat_rules:NatRules:{verb}_{name}_rules"
        for name in ("one_to_one", "one_to_many", "port_forwarding", "outbound")
        for verb in ("get", "set")
    ),
    "traffic_shaping:TrafficShaping:get_shaping_rules",
    "traffic_shaping:TrafficShaping:set_shaping_rules",
    "sdwan_policy_manager:SdwanPolicyManager:get_uplink_selection",
    "sdwan_policy_manager:SdwanPolicyManager:set_uplink_selection",
    "site_to_site_vpn:SiteToSiteVpn:get_vpn_exclusions",
    "site_to_site_vpn:SiteToSiteVpn:set_vpn_exclusions",
]
VRF_TEXT = (
    "*vrf* names the instance whose rules this call reads or replaces"
    ' (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are'
    " not returned, and a write, the empty list included, leaves them as held. A rule the device"
    " holds once for several instances is returned for each of them, and a write through one"
    ' changes it for all, which the driver\'s docstring states ("Shared-object scope"). For a list'
    " the device holds once for all instances, ``None`` is that list; any other value is refused"
    " per value, saying so."
)
ONE_MEANING = (
    "is the instance the driver works in by default, which its docstring names; it has no"
    ' other name here (``docs/archetypes/README.md``, "One meaning of ``vrf``")'
)


@pytest.mark.parametrize("path", RULE_LISTS)
def test_rule_lists_take_vrf(path: str) -> None:
    assert _params(path)["vrf"] == VRF
    doc = _doc(_attr(path))
    assert VRF_TEXT in doc
    assert "network segment" not in doc


def test_both_exclusion_overloads_take_vrf() -> None:
    member = _attr("site_to_site_vpn:SiteToSiteVpn:get_vpn_exclusions")
    overloads = typing.get_overloads(member)
    assert len(overloads) == 2
    for overload in overloads:
        assert inspect.signature(overload).parameters["vrf"].default is None


def test_list_vrfs() -> None:
    member = _attr("static_routes:StaticRoutes:list_vrfs")
    assert _params("static_routes:StaticRoutes:list_vrfs") == {}
    assert inspect.signature(member).return_annotation == "list[str | None]"
    _has(
        _doc(member),
        "``None`` first, the others sorted.",
        "``[None]`` means that it holds no other.",
        "can still be refused per value by a member whose list holds for every instance",
        "shows only the instances in which something is held, the driver's docstring says so.",
    )


@pytest.mark.parametrize(
    "path",
    [
        "bgp:Bgp",
        "bgp:Bgp:get_device_router_id",
        "models.sdwan_appliance:BgpProcess",
        "models.sdwan_appliance:StaticRoute",
        "static_routes:StaticRoutes:remove_static_route",
    ],
)
def test_none_is_the_instance_the_driver_works_in(path: str) -> None:
    doc = _doc(_attr(path))
    assert ONE_MEANING in doc
    assert "is the main table" not in doc


def test_instance_zero_of_a_route() -> None:
    _has(
        _doc(_attr("models.sdwan_appliance:StaticRoute")),
        "reports instance 0 as ``None``, unless ``None`` is another instance there; instance 0 then"
        ' reads ``"0"``, and is written so.',
    )


# --- every-rule-shown, P2: a forward to the device itself ---


def test_a_forward_can_name_the_device_itself() -> None:
    record = _attr("models.sdwan_appliance:PortForwardRule")
    assert _fields(record)["lan_ip"] == ("str | None", "required", False)
    _has(
        _doc(record),
        "``None`` means the device itself, on the port *local_ports* states, or the port the"
        " traffic came for where none is stated.",
        "It never means that the device gave no address.",
        "*uplink* is then the interface the traffic arrives on, a LAN interface too, by the"
        " device's own interface name",
        '``"any"``, ``None`` after the narrowing, is every interface.',
        "*lan_ip* is not part of the key",
        "A family that holds no such rule refuses ``None`` per value.",
    )
    _has(
        _doc(_attr("models.sdwan_appliance:OneToManyNatRule")),
        "A forward with *lan_ip* ``None`` is a caller error (``ValueError``) here",
    )


def test_forwards_to_the_device_itself_are_reported() -> None:
    doc = _doc(_attr("nat_rules:NatRules:get_port_forwarding_rules"))
    _has(
        doc,
        "A rule that sends traffic to the device itself is reported with *lan_ip* ``None``, whoever"
        " wrote it.",
        "Every rule is reported;",
    )
    assert "GAPS.md" not in doc
    _has(
        _doc(_attr("nat_rules:NatRules:set_port_forwarding_rules")),
        "is written for every destination address.",
        "once removed, such a rule cannot be written back.",
    )


# --- every-rule-shown, P3: every policy route ---


def test_policy_route_shape() -> None:
    record = _attr("models.firewall:PolicyRoute")
    assert record.__dataclass_params__.frozen
    assert _fields(record) == {
        "match": ("FlowMatch | None", "required", True),
        "action": ("PolicyRouteAction", "required", True),
        "target": ("tuple[str, ...]", "required", True),
        "traffic": ("PolicyRouteTraffic", "required", True),
        "interfaces": ("tuple[RuleInterface, ...]", "required", True),
        "enabled": ("bool", "required", True),
        "is_exclusion": ("bool", "required", True),
        "unreported_matches": ("tuple[str, ...]", "required", True),
    }
    assert _values(_attr("models.firewall:PolicyRouteAction")) == {
        name.upper(): name
        for name in ("next_hop", "interface", "tunnel", "table", "drop", "exempt", "unknown")
    }
    assert _values(_attr("models.firewall:PolicyRouteTraffic")) == {
        name.upper(): name for name in ("received", "own", "unstated")
    }
    _has(
        _doc(record),
        "``None`` where it has conditions and no ``FlowMatch`` field states any.",
        "``()`` where the action names none.",
        "*action* is the first the device tries and *target* names what they lead to in that order,"
        " one element each.",
        "An entry that matches and has no forwarding action is ``EXEMPT``.",
        "With ``UNKNOWN``, *target* holds the device's words for the action, as one element.",
        "With ``OWN`` it is always ``()``, and says nothing.",
    )


def test_get_policy_routes() -> None:
    path = "site_to_site_vpn:SiteToSiteVpn:get_policy_routes"
    assert _params(path) == {}
    assert inspect.signature(_attr(path)).return_annotation == "list[PolicyRoute]"
    _has(
        _doc(_attr(path)),
        "otherwise than its routing table or its tunnels would, whoever wrote it.",
        "``PolicyRoute.is_exclusion`` marks the ones ``get_vpn_exclusions`` returns.",
        "is not repeated here.",
        "An entry held off is returned.",
        "A list that also filters traffic is returned whole where one of its entries diverts a"
        " flow.",
        "The member has no write, and it is optional.",
        "the message says which, and ``GAPS.md`` names the latter.",
    )
    doc = _doc(_attr("site_to_site_vpn:SiteToSiteVpn:get_vpn_exclusions"))
    assert "without the driver's mark is reported by ``get_policy_routes``" in doc
    assert "reported by no function" not in doc


# --- every-rule-shown, P4 and P5: the rule table of an appliance ---


def test_policy_table_rule_shape() -> None:
    record = _attr("models.firewall:PolicyTableRule")
    assert record.__dataclass_params__.frozen
    assert _fields(record) == {
        "rule": ("L3Rule | L7Rule | UrlPattern", "required", True),
        "lists": ("tuple[PolicyListName, ...]", "required", True),
        "ingress": ("tuple[RuleInterface, ...]", "required", True),
        "egress": ("tuple[RuleInterface, ...]", "required", True),
        "enabled": ("bool", "required", True),
        "is_default": ("bool", "required", True),
        "unreported_matches": ("tuple[str, ...]", "required", True),
        "policy": ("str | None", "required", True),
    }
    assert _values(_attr("models.firewall:PolicyListName")) == {
        name.upper(): name for name in ("outbound", "inbound", "vpn", "application", "url")
    }
    _has(
        _doc(record),
        "``()`` means that none does.",
        "where *lists* is empty it is an ``L7Rule`` if the rule matches an application, else an"
        " ``L3Rule``.",
        "where *rule* has that field, the two agree.",
        "it is ``()`` where *rule* names them itself.",
        "It stands behind every rule it is the answer for",
        "or behind the rules of its own pair of zones.",
        "*policy* is the device's name of the policy or policy set that holds the rule; ``None``"
        " where the family has neither.",
    )


def test_get_rule_table() -> None:
    path = "l3_firewall:L3Firewall:get_rule_table"
    assert _params(path) == {"vrf": VRF}
    assert inspect.signature(_attr(path)).return_annotation == "list[PolicyTableRule]"
    _has(
        _doc(_attr(path)),
        "the first that is on and matches decides.",
        "No rule is left out: not one that is off, not a default rule, and not one that no other"
        " function reports.",
        "only where a reported field would be false, or where two rules differ only in something"
        " unreported",
        "A family that holds each list apart refuses the member (``NotSupportedError``).",
        "The member has no write.",
        "``AccessLists.get_rule_table`` is the member for a list bound to an interface.",
        "a pair's default action last; between two pairs the order means nothing.",
        "A rule of a policy attached to two pairs is returned once for each.",
        "their order is not established, the read raises the no-acknowledgement error naming both.",
        "is in that list and not in the table: it decides no traffic.",
    )


def test_the_lists_point_to_the_table() -> None:
    outbound = _doc(_attr("l3_firewall:L3Firewall:get_outbound_rules"))
    application = _doc(_attr("l7_firewall:L7Firewall:get_rules"))
    _has(
        outbound,
        "``get_rule_table`` shows their place among the rules of ``L7Firewall.get_rules``.",
        "A rule between two zones that none of the three rule lists covers is returned by"
        " ``get_rule_table`` only; where the family refuses that member, no function reports it.",
        "A rule in a policy of another name is returned by ``get_rule_table`` only;",
    )
    _has(
        application,
        "``L3Firewall.get_rule_table`` shows their place among the rules of"
        " ``L3Firewall.get_outbound_rules``.",
        "A rule in a policy of another name is returned by ``L3Firewall.get_rule_table`` only;",
    )
    for doc in (outbound, application):
        assert "no read shows" not in doc
        assert "where the family refuses that member, no function reports it, for now" in doc
    _has(
        _doc(_attr("access_lists:AccessLists:get_rule_table")),
        "``L3Firewall.get_rule_table`` is the member for an appliance, whose table holds the rules"
        " of several rule lists.",
    )


# --- every-rule-shown, P6: rules that share one limit ---


def test_shaping_rules_can_share_a_limit() -> None:
    record = _attr("models.sdwan_appliance:ShapingRule")
    assert _fields(record)["limit_group"] == ("str | None", None, True)
    _has(
        _doc(record),
        "by the device's own name of the object that holds it (a queue, a shaper).",
        "``None``: the rule shares its limit with no other rule of this list, or has none.",
        "in which one rule alone names a group, or in which a rule names a group and no limit is a"
        " caller error (``ValueError``).",
        "The rules of a group state the same *bandwidth_limit_kbps*, *limit_burst* and"
        " *limit_scope*.",
        "Where the object that holds the limit also holds the priority, rules of one group with"
        " different priorities are refused per value.",
        "Each driver makes these checks, not the record.",
        "A family whose rules cannot share a limit refuses a group per value.",
    )
    doc = _doc(_attr("traffic_shaping:TrafficShaping:get_shaping_rules"))
    _has(
        doc,
        "returns one rule for each marking rule and each queue that takes its mark, whoever wrote"
        " them.",
        "A rule is on where its mark and its queue are.",
    )
    assert "a rule without the driver's mark" not in doc
    _has(
        _doc(_attr("traffic_shaping:TrafficShaping:set_shaping_rules")),
        "a changed limit changes it for every rule of the group",
        "given with *limit_group* ``None`` gets a limit of its own.",
    )


# --- every-rule-shown, P7: interface groups that are not zones ---


def test_interface_groups() -> None:
    record = _attr("models.firewall:InterfaceGroup")
    assert record.__dataclass_params__.frozen
    assert _fields(record) == {
        "name": ("str", "required", True),
        "interfaces": ("tuple[str, ...] | None", "required", True),
        "is_zone": ("bool", "required", True),
    }
    path = "firewall_zones:FirewallZones:list_interface_groups"
    assert _params(path) == {}
    assert inspect.signature(_attr(path)).return_annotation == "list[InterfaceGroup]"
    _has(
        _doc(_attr(path)),
        "whoever made it, the built-in ones included.",
        "``None``: the device works them out itself",
        "Where a group holds a member that is held off, the read raises the no-acknowledgement"
        " error, naming the group and the member",
        "``add_zone`` of a held name is sent, and the device answers.",
        "A family that holds no such group beside its zones refuses the member"
        " (``NotSupportedError``).",
    )


def test_zone_reads_point_to_the_other_reads() -> None:
    zones = _doc(_attr("firewall_zones:FirewallZones:list_zones"))
    pairs = _doc(_attr("firewall_zones:FirewallZones:list_forwarding"))
    assert "is no zone is reported by ``list_interface_groups``." in zones
    assert "a policy of a zone pair without the mark is left out;" in pairs
    assert "``AccessLists.get_rule_table`` returns that rule" in pairs
    for doc in (zones, pairs):
        assert "for now" not in doc
        assert "GAPS.md" not in doc


# --- lan-and-routing-records, P2 and P3: a VLAN's instance, and a network without an id ---


def test_vlan_key_fields() -> None:
    record = _attr("models.sdwan_appliance:VlanConfig")
    fields = _fields(record)
    assert next(iter(fields)) == "vlan_id"
    assert fields["vlan_id"] == ("int | None", "required", False)
    assert fields["vrf"] == VRF
    _has(
        _doc(record),
        "*vrf* is the routing instance the VLAN is in, ``None`` the default one",
        "It is part of the key.",
        "*vlan_id* ``None`` is a LAN network the device holds without a VLAN id: untagged, or not"
        " attached to a port.",
        "It is identified by ``(vrf, name)``; with an id, *name* is a label.",
        "``None`` never means that the id was not read.",
    )


def test_a_lease_names_its_network() -> None:
    record = _attr("models.sdwan_appliance:DhcpLease")
    unreported = _attr("models.sdwan_appliance:LeaseVrf")
    assert _values(unreported) == {"NOT_REPORTED": "not_reported"}
    assert not issubclass(unreported, str)
    fields = _fields(record)
    assert fields["vrf"] == ("str | LeaseVrf | None", unreported.NOT_REPORTED, True)
    assert fields["network_name"] == ("str | None", None, True)
    _has(
        _doc(record),
        "``LeaseVrf.NOT_REPORTED``, which never means the default instance.",
        "*vlan_id* keeps its meaning",
    )


@pytest.mark.parametrize("member", ["get_vlan", "delete_vlan"])
def test_vlan_selectors(member: str) -> None:
    path = f"appliance_vlans:ApplianceVlans:{member}"
    assert _params(path) == {
        "vlan_id": ("int | None", None, False),
        "name": ("str | None", None, True),
        "vrf": VRF,
    }
    _has(
        _doc(_attr(path)),
        "both or neither is a caller error (``ValueError``).",
        "*name* is compared with the networks without an id only.",
    )


def test_vlan_docstrings() -> None:
    capability = "appliance_vlans:ApplianceVlans"
    _has(
        _doc(_attr(capability)),
        "A VLAN is identified by ``(vrf, vlan_id)``",
        "where only another instance holds it, the error names that instance.",
        "there an omitted *vrf* is no filter.",
    )
    _has(
        _doc(_attr(f"{capability}:set_vlan")),
        "never changes the one another instance holds under that id.",
        "refuses it per value, naming its instance;",
        "The write creates no instance.",
        "A record without an id writes the network of that name.",
    )
    vlans = _doc(_attr(f"{capability}:list_vlans"))
    _has(vlans, "The VLANs of every routing instance are listed.", "``GAPS.md`` names both cases.")
    assert "for now" not in vlans
    delete = _doc(_attr(f"{capability}:delete_vlan"))
    assert "the call removes both, as for an id held twice." in delete
    assert "Raises KeyError where the VLAN is not held in *vrf*" in delete


def test_lease_filter() -> None:
    path = "appliance_vlans:ApplianceVlans:get_dhcp_leases"
    assert _params(path) == {
        "vlan_id": ("int | None", None, False),
        "vrf": ("str | None", ..., True),
    }
    _has(
        _doc(_attr(path)),
        "omitted, it filters nothing, and ``None`` is the default instance.",
        "returns the leases of that instance and those with ``LeaseVrf.NOT_REPORTED``",
    )


# --- lan-and-routing-records, P4 and P5: what BGP advertises, and neighbours from a range ---


def test_bgp_record_shapes() -> None:
    required = {
        "PrefixRange": {"prefix": "str", "min_length": "int", "max_length": "int"},
        "AdvertisementRule": {"match": "PrefixRange | None", "words": "str"},
        "AsRange": {"first": "int", "last": "int"},
    }
    for name, fields in required.items():
        record = _attr(f"models.sdwan_appliance:{name}")
        assert record.__dataclass_params__.frozen
        assert _fields(record) == {f: (kind, "required", True) for f, kind in fields.items()}
    record = _attr("models.sdwan_appliance:BgpNeighborRange")
    assert record.__dataclass_params__.frozen
    assert _fields(record) == {
        "prefix": ("str", "required", True),
        "accepted_as": ("tuple[AsRange, ...] | None", "required", True),
        "group": ("str | None", None, True),
        "enabled": ("bool", True, True),
        "ipv4_unicast": ("bool", True, True),
    }
    config = _fields(_attr("models.sdwan_appliance:BgpConfig"))
    assert config["advertisement_rules"] == ("tuple[AdvertisementRule, ...] | None", None, True)
    assert config["neighbor_ranges"] == ("tuple[BgpNeighborRange, ...] | None", None, True)


def test_bgp_docstrings() -> None:
    models = "models.sdwan_appliance"
    _has(
        _doc(_attr(f"{models}:AdvertisementRule")),
        "One network that an acceptance without a condition announces by itself is never a rule: it"
        " stands in ``advertised_networks`` only.",
        "Where the device announces a network only by a statement of its own, such an acceptance is"
        " a rule like any other.",
        "Every other rule has ``None``, and *words* alone states it",
    )
    _has(
        _doc(_attr(f"{models}:BgpNeighborRange")),
        "identified by ``(group, prefix)``.",
        "The same key twice in a request is a caller error (``ValueError``).",
        "``None``: the device accepts any number. ``()``: it accepts no neighbour from the range"
        " until a number is named.",
        "*ipv4_unicast* ``False``: the sessions of the range exchange no IPv4 unicast routes",
        "A setting on the range's peer group counts here",
        "``True`` otherwise, also on a family without such a setting. A family that cannot write"
        " ``False`` refuses it per value.",
    )
    _has(
        _doc(_attr(f"{models}:BgpConfig")),
        "Where one has no *match*, the others alone do not tell what is sent.",
        "for a single network that an acceptance without a condition announces by itself.",
        "A plain filter on one neighbour (a prefix or access list set there without a policy) is"
        " not in the list",
        "On a write, ``None`` makes no statement, and the value the read gives changes nothing.",
        "On a write, ``None`` makes no statement and keeps what is held",
        "a tuple states the whole set, ``()`` none.",
        "A driver creates no peer group and no filter of AS numbers for a range",
        "A request that states two different values for one such place is refused per value.",
    )
    read = _doc(_attr("bgp:Bgp:get_bgp_config"))
    assert "A rule of this kind does not make the read raise" in read
    assert "GAPS.md" not in read
    assert "also one another hand wrote;" in _doc(_attr("bgp:Bgp:set_bgp_config"))
    assert "is not a configured one and is not listed." in _doc(_attr("bgp:Bgp:get_bgp_neighbors"))


# --- probes-and-routes-shown, P2 to P5: the static route ---

ROUTE_KEY = "(vrf, destination_cidr, gateway, interface, gateway_learned, gateway_vrf)"


def test_static_route_new_fields() -> None:
    record = _attr("models.sdwan_appliance:StaticRoute")
    lookup = _attr("models.sdwan_appliance:GatewayVrf")
    assert _values(lookup) == {"SAME_AS_ROUTE": "same_as_route"}
    assert not issubclass(lookup, str)
    fields = _fields(record)
    for name in ("probe", "probe_owner", "probe_id"):
        assert fields[name] == ("str | None", None, True)
    assert fields["gateway_learned"] == ("bool", False, True)
    assert fields["gateway_vrf"] == ("str | GatewayVrf | None", lookup.SAME_AS_ROUTE, True)


def test_static_route_docstring() -> None:
    doc = _doc(_attr("models.sdwan_appliance:StaticRoute"))
    _has(
        doc,
        f"An entry is identified by ``{ROUTE_KEY}``",
        # P2
        "The route follows no probe where ``probe`` and ``probe_id`` are both ``None``.",
        "``probe_owner`` without ``probe`` is a caller error (``ValueError``).",
        "``probe`` names the probe, never the object.",
        "follows the probe by another criterion than its reachability is no such object",
        "where there is none the driver creates one",
        "neither the name nor the identifier can be read any more",
        # P4
        "``gateway`` or ``discard=True`` beside it is malformed (``ValueError``) in every family.",
        "on that family ``True`` covers those alone.",
        "An entry over an interface with another protocol reads ``True`` too: the field says what"
        " the entry holds, not that a gateway was learned.",
        "is no static entry and is not listed.",
        # P5
        "The value of ``vrf`` itself is malformed here (``ValueError``, the message naming"
        " ``SAME_AS_ROUTE``), so one route has one key.",
        "Another instance beside ``discard=True`` is malformed (``ValueError``).",
        "So are both ``None`` with ``discard=False``, unless ``gateway_learned`` is ``True`` or"
        " ``gateway_vrf`` names another instance.",
        "whose ``gateway_vrf`` is ``GatewayVrf.SAME_AS_ROUTE``; no other entry has that key",
    )
    assert "``None`` binds none" not in doc


def test_static_route_members() -> None:
    capability = "static_routes:StaticRoutes"
    lookup = _attr("models.sdwan_appliance:GatewayVrf")
    params = _params(f"{capability}:remove_static_route")
    assert params["gateway_learned"] == ("bool", False, True)
    assert params["gateway_vrf"] == ("str | GatewayVrf | None", lookup.SAME_AS_ROUTE, True)
    leftover = (
        "A tracking object the driver created for a route stays when the route goes, since"
        " something else may have come to use it. ``ReachabilityProbe.remove_probe`` takes it away"
        " with its probe, unless a route or another line names it."
    )
    add = _doc(_attr(f"{capability}:add_static_route"))
    remove = _doc(_attr(f"{capability}:remove_static_route"))
    _has(add, ROUTE_KEY, leftover, "the call is refused per value, naming the held entry")
    _has(
        remove,
        leftover,
        "with ``gateway_learned=True`` the route whose next hop is learned on no named interface.",
        "with an address in ``gateway``, or with ``name``, it is a caller error (``ValueError``).",
        "So is another *gateway_vrf* than the default beside ``name``.",
        "``remove_static_route(*, destination_cidr, gateway, interface, gateway_learned,"
        " gateway_vrf, vrf)``",
    )
    listing = _doc(_attr(f"{capability}:list_static_routes"))
    _has(
        listing,
        "The routes of every part of the device with its own routes are reported, each with its"
        " ``vrf``, whichever one the driver's inventory names.",
        "a route of another logical device on the same router is left out, for now;",
        "A route the record cannot state, in any part, makes the whole list raise, naming it.",
    )
    assert "a next hop learned from DHCP" not in listing
    assert "a next hop in another routing instance" not in listing
    module = " ".join(
        (importlib.import_module("testprotocols.static_routes").__doc__ or "").split()
    )
    assert ROUTE_KEY in module


def test_policy_routes_are_refused_beside_exclusions_and_steering_rules() -> None:
    _has(
        _doc(_attr("site_to_site_vpn:SiteToSiteVpn:get_policy_routes")),
        "where it can hold no such entry beside those ``get_vpn_exclusions`` and"
        " ``SdwanPolicyManager.get_uplink_selection`` return, or where the driver cannot read them"
        " yet",
    )
