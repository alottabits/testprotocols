"""Tests for testoperations.segmentation (pure role selection + deny construction)."""

from __future__ import annotations

import dataclasses
import inspect
import warnings
from typing import Any, TypedDict

import pytest
from testoperations.segmentation import (
    DECOY_RANGE,
    DecoyDerivation,
    DenyScope,
    NoEligibleSelectionError,
    RoleAssignment,
    SpokeCandidate,
    build_deny_rule,
    derive_decoy_target,
    find_matching_deny,
    select_roles,
)
from testprotocols.models import L3Rule, PortRange, RuleAction, RuleProtocol, TrafficLogging

HUB = "HUB-MAIN"


def _spoke(name: str, model: str, hub: str = HUB, subnet: str = "10.1.0.0/24") -> SpokeCandidate:
    return SpokeCandidate(name=name, model=model, hub=hub, subnet=subnet)


# --- select_roles ------------------------------------------------------------


class TestSelectRoles:
    def _three(self) -> list[SpokeCandidate]:
        # Deliberately unsorted input to prove ordering is by name, not arrival.
        return [
            _spoke("site-c", "model-medium", subnet="10.1.30.0/24"),
            _spoke("site-a", "model-large", subnet="10.1.41.0/24"),
            _spoke("site-b", "model-small", subnet="10.1.40.0/24"),
        ]

    def test_source_selected_by_model(self) -> None:
        a = select_roles(self._three(), "model-small")
        assert isinstance(a, RoleAssignment)
        assert a.source.name == "site-b"
        assert a.source.model == "model-small"

    def test_destination_and_control_are_the_other_two(self) -> None:
        a = select_roles(self._three(), "model-small")
        roles = {a.source.name, a.destination.name, a.control.name}
        assert roles == {"site-b", "site-a", "site-c"}
        assert a.destination.name != a.control.name
        assert a.source.name not in (a.destination.name, a.control.name)

    def test_dest_control_deterministic_by_name(self) -> None:
        # Source model-small=site-b; remaining sorted by name -> site-a, site-c.
        a = select_roles(self._three(), "model-small")
        assert a.destination.name == "site-a"
        assert a.control.name == "site-c"

    def test_repeatable(self) -> None:
        a1 = select_roles(self._three(), "model-large")
        a2 = select_roles(self._three(), "model-large")
        assert a1 == a2

    def test_source_is_first_by_name_when_model_duplicated(self) -> None:
        cands = [
            _spoke("site-f", "model-medium"),
            _spoke("site-d", "model-medium"),
            _spoke("site-e", "model-large"),
        ]
        a = select_roles(cands, "model-medium")
        assert a.source.name == "site-d"  # first by name among the model-medium spokes

    def test_raises_when_model_absent(self) -> None:
        with pytest.raises(NoEligibleSelectionError, match="model-none"):
            select_roles(self._three(), "model-none")

    def test_raises_when_too_few_same_domain_peers(self) -> None:
        # Source's hub has only the source; the others home to a different hub.
        cands = [
            _spoke("Source", "model-small", hub="HUB-A"),
            _spoke("Other1", "model-medium", hub="HUB-B"),
            _spoke("Other2", "model-large", hub="HUB-B"),
        ]
        with pytest.raises(NoEligibleSelectionError, match="HUB-A"):
            select_roles(cands, "model-small")

    def test_only_same_domain_peers_are_eligible(self) -> None:
        # Two share the source's hub; a third in another domain is ignored.
        cands = [
            _spoke("site-a", "model-large", hub="HUB-A"),
            _spoke("site-c", "model-medium", hub="HUB-A"),
            _spoke("site-b", "model-small", hub="HUB-A"),
            _spoke("Foreign", "model-medium", hub="HUB-B"),
        ]
        a = select_roles(cands, "model-large")
        assert {a.destination.name, a.control.name} == {"site-b", "site-c"}


# --- addendum P14: neutral names for the spoke's model ------------------------


def _three_spokes() -> list[SpokeCandidate]:
    return [
        _spoke("site-c", "model-medium", subnet="10.1.30.0/24"),
        _spoke("site-a", "model-large", subnet="10.1.41.0/24"),
        _spoke("site-b", "model-small", subnet="10.1.40.0/24"),
    ]


class TestNeutralModelNames:
    def test_positional_and_new_keyword_construction(self) -> None:
        positional = SpokeCandidate("site-a", "model-small", HUB, "10.1.0.0/24")
        keyword = SpokeCandidate(name="site-a", model="model-small", hub=HUB, subnet="10.1.0.0/24")
        assert positional == keyword
        assert positional.model == "model-small"

    def test_released_keyword_constructs_and_does_not_warn(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            released = SpokeCandidate(  # type: ignore[deprecated]  # the released keyword under test
                "site-a", mx_model="model-small", hub=HUB, subnet="10.1.0.0/24"
            )
        assert released == SpokeCandidate("site-a", "model-small", HUB, "10.1.0.0/24")
        assert released.model == "model-small"
        assert released.mx_model == "model-small"

    def test_both_or_neither_model_name_raises(self) -> None:
        both: Any = SpokeCandidate
        with pytest.raises(ValueError, match=r"model.*mx_model"):
            both("site-a", "model-small", HUB, "10.1.0.0/24", mx_model="model-small")
        with pytest.raises(ValueError, match=r"model.*mx_model"):
            both("site-a", hub=HUB, subnet="10.1.0.0/24")

    def test_released_dataclass_behaviour_kept(self) -> None:
        c = SpokeCandidate("site-a", "model-small", HUB, "10.1.0.0/24")
        assert [f.name for f in dataclasses.fields(c)] == ["name", "mx_model", "hub", "subnet"]
        assert dataclasses.asdict(c) == {
            "name": "site-a",
            "mx_model": "model-small",
            "hub": HUB,
            "subnet": "10.1.0.0/24",
        }
        assert "mx_model='model-small'" in repr(c)
        assert hash(c) == hash(SpokeCandidate("site-a", "model-small", HUB, "10.1.0.0/24"))
        with pytest.raises(dataclasses.FrozenInstanceError):
            c.name = "site-b"  # type: ignore[misc]  # frozen, under test
        with pytest.raises(AttributeError):
            c.model = "model-large"  # type: ignore[misc]  # read-only property, under test

    def test_replace_by_each_name(self) -> None:
        c = SpokeCandidate("site-a", "model-small", HUB, "10.1.0.0/24")
        assert dataclasses.replace(c, hub="HUB-B").hub == "HUB-B"
        assert dataclasses.replace(c, mx_model="model-large").model == "model-large"
        by_new: dict[str, Any] = {"model": "model-large"}
        with pytest.raises(ValueError, match=r"model.*mx_model"):
            dataclasses.replace(c, **by_new)

    def test_select_roles_new_forms_do_not_warn(self) -> None:
        cands = _three_spokes()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            positional = select_roles(cands, "model-small")
            keyword = select_roles(cands, source_model="model-small")
        assert positional == keyword

    def test_select_roles_released_keyword_warns_at_the_caller(self) -> None:
        cands = _three_spokes()
        with pytest.warns(
            DeprecationWarning, match=r"select_roles\(source_mx_model\) is deprecated"
        ) as caught:
            a = select_roles(cands, source_mx_model="model-small")
        assert len(caught) == 1 and caught[0].filename == __file__
        assert a == select_roles(cands, "model-small")

    def test_select_roles_both_or_neither_raises(self) -> None:
        cands = _three_spokes()
        with pytest.raises(ValueError, match=r"source_model.*source_mx_model"):
            select_roles(cands, "model-small", source_mx_model="model-small")
        with pytest.raises(ValueError, match=r"source_model.*source_mx_model"):
            select_roles(cands)

    def test_select_roles_signature(self) -> None:
        sig = inspect.signature(select_roles)
        assert [(p.name, p.kind.name, p.default) for p in sig.parameters.values()] == [
            ("candidates", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
            ("source_model", "POSITIONAL_OR_KEYWORD", None),
            ("source_mx_model", "KEYWORD_ONLY", None),
        ]

    def test_error_message_neutral(self) -> None:
        with pytest.raises(
            NoEligibleSelectionError,
            match=r"no spoke with appliance model 'model-none'; available models: \[",
        ):
            select_roles(_three_spokes(), "model-none")

    def test_texts_neutral(self) -> None:
        import testoperations.segmentation as module

        texts = {
            "module": " ".join((module.__doc__ or "").split()),
            "record": " ".join((inspect.getdoc(SpokeCandidate) or "").split()),
            "select": " ".join((inspect.getdoc(select_roles) or "").split()),
        }
        assert (
            "a *source* spoke of a requested appliance model, and a *destination* and *control*"
            " drawn deterministically from the remaining spokes in the same overlay domain"
            in texts["module"].replace("**", "")
        )
        assert (
            "*name* is the spoke's network identity, *model* its appliance model (joined from"
            " inventory), *hub* the overlay hub it homes to (the domain key: two spokes can peer"
            " only if they share a hub), and *subnet* its advertised overlay subnet"
            in texts["record"]
        )
        assert "whose ``model`` equals *source_model*" in texts["select"]
        assert (
            "During the period the released keyword, ``source_mx_model``, is kept, keyword-only"
            in texts["select"]
        )
        assert (
            "Deprecated: use ``model``. Removal not before the first release 6 months after the"
            " release that deprecates it." in texts["record"]
        )
        assert (
            "Deprecated: use ``source_model``. Removal not before the first release 6 months"
            " after the release that deprecates it." in texts["select"]
        )


# --- build_deny_rule ---------------------------------------------------------


class _Endpoints(TypedDict):
    """The four address arguments every build_deny_rule case shares.

    A TypedDict rather than a plain dict so ``**_ARGS`` keeps its per-key types
    at the call site; a ``dict[str, str]`` would collapse them and collide with
    the keyword-only ``syslog_enabled: bool``.
    """

    source_subnet: str
    source_host: str
    dest_subnet: str
    dest_host: str


_ARGS: _Endpoints = {
    "source_subnet": "10.1.40.0/24",
    "source_host": "10.1.40.50",
    "dest_subnet": "10.1.41.0/24",
    "dest_host": "10.1.41.50",
}


class _Current(TypedDict):
    """The current call form's keywords (addendum P11): the blocking form and the logging."""

    action: RuleAction
    traffic_logging: TrafficLogging


_CURRENT: _Current = {"action": RuleAction.DENY, "traffic_logging": TrafficLogging.ALL}


class TestBuildDenyRule:
    def test_host_scope_uses_slash32_hosts(self) -> None:
        r = build_deny_rule(scope=DenyScope.HOST, proto=RuleProtocol.ICMP, **_ARGS, **_CURRENT)
        assert r.src_cidr == "10.1.40.50/32"
        assert r.dst_cidr == "10.1.41.50/32"

    def test_subnet_scope_uses_subnets(self) -> None:
        r = build_deny_rule(scope=DenyScope.SUBNET, proto=RuleProtocol.ANY, **_ARGS, **_CURRENT)
        assert r.src_cidr == "10.1.40.0/24"
        assert r.dst_cidr == "10.1.41.0/24"

    def test_the_current_form_builds_the_requested_action_and_logging(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            r = build_deny_rule(scope=DenyScope.HOST, proto=RuleProtocol.ICMP, **_ARGS, **_CURRENT)
            reject = build_deny_rule(
                scope=DenyScope.HOST,
                proto=RuleProtocol.TCP,
                **_ARGS,
                action=RuleAction.REJECT,
                traffic_logging=TrafficLogging.OFF,
            )
        assert r.action is RuleAction.DENY
        assert (r.traffic_logging, r.syslog_enabled) == (TrafficLogging.ALL, True)
        assert reject.action is RuleAction.REJECT
        # both forms filled: syslog_enabled is traffic_logging is not OFF
        assert (reject.traffic_logging, reject.syslog_enabled) == (TrafficLogging.OFF, False)
        events = build_deny_rule(
            scope=DenyScope.HOST,
            proto=RuleProtocol.TCP,
            **_ARGS,
            action=RuleAction.DENY,
            traffic_logging=TrafficLogging.SECURITY_EVENTS,
        )
        assert events.syslog_enabled is True

    def test_the_released_call_warns_and_builds_the_released_rule(self) -> None:
        with pytest.warns(DeprecationWarning) as caught:
            r = build_deny_rule(scope=DenyScope.HOST, proto=RuleProtocol.ICMP, **_ARGS)
        messages = sorted(str(w.message) for w in caught)
        assert messages == [
            "build_deny_rule() without action is deprecated; pass action",
            "build_deny_rule() without traffic_logging is deprecated; pass traffic_logging",
        ]
        assert {w.filename for w in caught} == {__file__}
        assert r.action is RuleAction.DENY
        assert (r.traffic_logging, r.syslog_enabled) == (TrafficLogging.ALL, True)

    @pytest.mark.parametrize(
        ("flag", "level"), [(True, TrafficLogging.ALL), (False, TrafficLogging.OFF)]
    )
    def test_syslog_enabled_warns_and_maps_to_a_level(
        self, flag: bool, level: TrafficLogging
    ) -> None:
        with pytest.warns(
            DeprecationWarning,
            match=r"^build_deny_rule\(syslog_enabled\) is deprecated; pass traffic_logging$",
        ) as caught:
            r = build_deny_rule(
                scope=DenyScope.SUBNET,
                proto=RuleProtocol.ANY,
                **_ARGS,
                action=RuleAction.DENY,
                syslog_enabled=flag,
            )
        assert len(caught) == 1 and caught[0].filename == __file__
        assert (r.traffic_logging, r.syslog_enabled) == (level, flag)

    def test_both_logging_keywords_and_allow_are_caller_errors(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with pytest.raises(ValueError, match="syslog_enabled"):
                build_deny_rule(
                    scope=DenyScope.HOST,
                    proto=RuleProtocol.TCP,
                    **_ARGS,
                    action=RuleAction.DENY,
                    syslog_enabled=True,
                    traffic_logging=TrafficLogging.ALL,
                )
            with pytest.raises(ValueError, match="action"):
                build_deny_rule(
                    scope=DenyScope.HOST,
                    proto=RuleProtocol.TCP,
                    **_ARGS,
                    action=RuleAction.ALLOW,
                    traffic_logging=TrafficLogging.ALL,
                )

    def test_protocol_maps_from_string(self) -> None:
        assert (
            build_deny_rule(
                scope=DenyScope.HOST, proto=RuleProtocol.UDP, **_ARGS, **_CURRENT
            ).protocol
            is RuleProtocol.UDP
        )
        assert (
            build_deny_rule(
                scope=DenyScope.SUBNET, proto=RuleProtocol.ANY, **_ARGS, **_CURRENT
            ).protocol
            is RuleProtocol.ANY
        )

    def test_comment_passthrough(self) -> None:
        r = build_deny_rule(
            scope=DenyScope.HOST,
            proto=RuleProtocol.TCP,
            comment="segmentation-deny",
            **_ARGS,
            **_CURRENT,
        )
        assert r.comment == "segmentation-deny"

    def test_unknown_scope_raises(self) -> None:
        with pytest.raises(ValueError, match="scope"):
            build_deny_rule(scope="vlan", proto=RuleProtocol.ICMP, **_ARGS, **_CURRENT)

    def test_invalid_protocol_raises(self) -> None:
        with pytest.raises(ValueError):
            build_deny_rule(scope=DenyScope.HOST, proto="sctp", **_ARGS, **_CURRENT)


# --- find_matching_deny ------------------------------------------------------


class TestFindMatchingDeny:
    def _rules(self) -> list[L3Rule]:
        return [
            L3Rule(
                action=RuleAction.ALLOW, protocol=RuleProtocol.ANY, src_cidr="any", dst_cidr="any"
            ),
            L3Rule(
                action=RuleAction.DENY,
                protocol=RuleProtocol.ICMP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
            ),
        ]

    def test_finds_matching_deny(self) -> None:
        found = find_matching_deny(
            self._rules(),
            protocol=RuleProtocol.ICMP,
            src_cidr="10.1.40.50/32",
            dst_cidr="10.1.41.50/32",
            action=RuleAction.DENY,
        )
        assert found is not None
        assert found.action is RuleAction.DENY

    def test_returns_none_when_protocol_differs(self) -> None:
        assert (
            find_matching_deny(
                self._rules(),
                protocol=RuleProtocol.TCP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
                action=RuleAction.DENY,
            )
            is None
        )

    def test_returns_none_when_cidr_differs(self) -> None:
        assert (
            find_matching_deny(
                self._rules(),
                protocol=RuleProtocol.ICMP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.9.9.9/32",
                action=RuleAction.DENY,
            )
            is None
        )

    def test_ignores_allow_rule_with_same_tuple(self) -> None:
        rules = [
            L3Rule(
                action=RuleAction.ALLOW,
                protocol=RuleProtocol.ICMP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
            ),
        ]
        assert (
            find_matching_deny(
                rules,
                protocol=RuleProtocol.ICMP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
                action=RuleAction.DENY,
            )
            is None
        )

    def test_the_action_is_compared_exactly(self) -> None:
        rules = [
            L3Rule(RuleAction.REJECT, RuleProtocol.TCP, "10.1.40.50/32", dst_cidr="10.1.41.50/32"),
            L3Rule(RuleAction.DENY, RuleProtocol.TCP, "10.1.40.50/32", dst_cidr="10.1.41.50/32"),
        ]

        def find(held: list[L3Rule], action: RuleAction) -> L3Rule | None:
            return find_matching_deny(
                held,
                protocol=RuleProtocol.TCP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
                action=action,
            )

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert find(rules, RuleAction.REJECT) is rules[0]
            assert find(rules, RuleAction.DENY) is rules[1]
            assert find(rules[:1], RuleAction.DENY) is None
            assert find(rules[1:], RuleAction.REJECT) is None
            with pytest.raises(ValueError, match="action"):
                find(rules, RuleAction.ALLOW)

    def test_the_released_call_warns_and_finds_a_deny(self) -> None:
        with pytest.warns(
            DeprecationWarning,
            match=r"^find_matching_deny\(\) without action is deprecated; pass action$",
        ) as caught:
            found = find_matching_deny(
                self._rules(),
                protocol=RuleProtocol.ICMP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
            )
        assert len(caught) == 1 and caught[0].filename == __file__
        assert found is not None and found.action is RuleAction.DENY


# --- derive_decoy_target ------------------------------------------------------


def test_decoy_deterministic_with_fixed_forms() -> None:
    first = derive_decoy_target([])
    second = derive_decoy_target([])
    assert first == second
    assert first == DecoyDerivation(subnet="198.51.100.0/24", host="198.51.100.1/32", collisions=())


def test_decoy_clean_on_a_realistic_in_use_set() -> None:
    derivation = derive_decoy_target(
        ["10.1.30.0/24", "10.8.1.0/24", "198.18.200.0/24", "198.18.63.120/29", "192.168.114.0/24"]
    )
    assert derivation.collisions == ()


def test_decoy_supernet_swallowing_the_range_collides() -> None:
    assert derive_decoy_target(["198.51.0.0/16"]).collisions == ("198.51.0.0/16",)


def test_decoy_host_inside_the_range_collides() -> None:
    assert derive_decoy_target(["198.51.100.9/32"]).collisions == ("198.51.100.9/32",)


def test_decoy_exact_range_equality_collides() -> None:
    assert derive_decoy_target([DECOY_RANGE]).collisions == ("198.51.100.0/24",)


def test_decoy_valid_other_family_entries_are_skipped_not_compared() -> None:
    assert derive_decoy_target(["2001:db8::/32", "10.1.30.0/24"]).collisions == ()


def test_decoy_malformed_entry_raises_never_skipped() -> None:
    with pytest.raises(ValueError):
        derive_decoy_target(["not-a-cidr", "10.1.30.0/24"])


def test_decoy_host_bearing_entry_is_normalized_and_still_checked() -> None:
    assert derive_decoy_target(["198.51.100.7/24"]).collisions == ("198.51.100.0/24",)


def test_decoy_collisions_deduplicated_in_input_order() -> None:
    derivation = derive_decoy_target(["198.51.100.0/24", "198.51.100.0/24", "198.51.0.0/16"])
    assert derivation.collisions == ("198.51.100.0/24", "198.51.0.0/16")


def test_find_matching_deny_skips_a_rule_that_is_off() -> None:
    def deny(enabled: bool) -> list[L3Rule]:
        return [
            L3Rule(
                action=RuleAction.DENY,
                protocol=RuleProtocol.ICMP,
                src_cidr="10.1.40.50/32",
                dst_cidr="10.1.41.50/32",
                enabled=enabled,
            )
        ]

    kwargs = {
        "protocol": RuleProtocol.ICMP,
        "src_cidr": "10.1.40.50/32",
        "dst_cidr": "10.1.41.50/32",
        "action": RuleAction.DENY,
    }
    assert find_matching_deny(deny(False), **kwargs) is None  # type: ignore[arg-type]
    assert find_matching_deny(deny(True), **kwargs) is not None  # type: ignore[arg-type]


def test_find_matching_deny_skips_a_rule_that_carries_a_condition() -> None:
    def deny(*conditions: str) -> L3Rule:
        return L3Rule(
            action=RuleAction.DENY,
            protocol=RuleProtocol.ICMP,
            src_cidr="10.1.40.50/32",
            dst_cidr="10.1.41.50/32",
            unreported_matches=conditions,
        )

    def find(rules: list[L3Rule]) -> L3Rule | None:
        return find_matching_deny(
            rules,
            protocol=RuleProtocol.ICMP,
            src_cidr="10.1.40.50/32",
            dst_cidr="10.1.41.50/32",
            action=RuleAction.DENY,
        )

    whole = deny()
    assert find([deny("time-range night")]) is None
    assert find([deny("time-range night"), whole]) is whole
    doc = " ".join((find_matching_deny.__doc__ or "").split())
    assert "A rule whose ``unreported_matches`` is not empty is skipped" in doc


# --- several addresses per side (filter and NAT rules, P7) --------------------


def _named(rule: L3Rule, src: str = "192.0.2.0/25", dst: str = "any") -> bool:
    found = find_matching_deny(
        [rule], protocol=RuleProtocol.ANY, src_cidr=src, dst_cidr=dst, action=RuleAction.DENY
    )
    return found is rule


def test_find_matching_deny_with_several_addresses() -> None:
    two = ("192.0.2.0/25", "198.51.100.0/24")
    text = ", ".join(two)
    assert _named(L3Rule(RuleAction.DENY, src_cidr=text, src_cidrs=two))
    # Only contained, not named; and a side with no address.
    assert not _named(L3Rule(RuleAction.DENY, src_cidrs=("192.0.2.0/24",)))
    assert not _named(L3Rule(RuleAction.DENY, src_cidrs=()))
    # Narrower, and held off.
    assert not _named(
        L3Rule(RuleAction.DENY, src_cidrs=two, unreported_matches=("application=voip",))
    )
    assert not _named(L3Rule(RuleAction.DENY, src_cidrs=two, enabled=False))
    # The released text form.
    assert _named(L3Rule(RuleAction.DENY, src_cidr="192.0.2.0/25"))
    assert _named(L3Rule(RuleAction.DENY, src_cidr=text))
    # "any" asks for the unrestricted side only.
    assert _named(L3Rule(RuleAction.DENY), src="any")
    assert not _named(L3Rule(RuleAction.DENY, src_cidrs=two), src="any")
    # Two spellings of one prefix are one value; the destination compares the same way.
    v6 = L3Rule(RuleAction.DENY, dst_cidrs=("2001:DB8:0::/48",))
    assert _named(v6, src="any", dst="2001:db8::/48")
    doc = " ".join((find_matching_deny.__doc__ or "").split())
    assert (
        "A rule with several addresses on a side matches where *src_cidr* and *dst_cidr* are each"
        " among them: it blocks that pair as well." in doc
    )


def test_build_deny_rule_fills_both_address_forms() -> None:
    def build(source: str, dest: str) -> L3Rule:
        return build_deny_rule(
            scope=DenyScope.SUBNET,
            proto=RuleProtocol.ANY,
            source_subnet=source,
            source_host="192.0.2.10",
            dest_subnet=dest,
            dest_host="198.51.100.10",
            traffic_logging=TrafficLogging.OFF,
            action=RuleAction.DENY,
        )

    rule = build("192.0.2.0/24", "any")
    assert (rule.src_cidr, rule.src_cidrs) == ("192.0.2.0/24", ("192.0.2.0/24",))
    assert (rule.dst_cidr, rule.dst_cidrs) == ("any", ())


# --- find_matching_deny and the ports -----------------------------------------


def _tcp_deny(
    *,
    src: tuple[PortRange, ...] | None = None,
    dst: tuple[PortRange, ...] | None = None,
    dst_text: str | None = "any",
    src_text: str | None = "any",
) -> L3Rule:
    return L3Rule(
        action=RuleAction.DENY,
        protocol=RuleProtocol.TCP,
        src_port=src_text,
        dst_port=dst_text,
        src_ports=src,
        dst_ports=dst,
    )


def _find_tcp(rules: list[L3Rule], dst_port: int | None = None) -> L3Rule | None:
    return find_matching_deny(
        rules,
        protocol=RuleProtocol.TCP,
        src_cidr="any",
        dst_cidr="any",
        dst_port=dst_port,
        action=RuleAction.DENY,
    )


_SSH = PortRange.single(22)
_ONE_PORT = [
    pytest.param(_tcp_deny(dst=(_SSH,)), id="typed"),
    pytest.param(_tcp_deny(dst_text="22"), id="text"),
    pytest.param(_tcp_deny(dst=(_SSH,), dst_text=None), id="typed-text-none"),
    pytest.param(_tcp_deny(dst=(PortRange(20, 25), PortRange.single(443))), id="ranges"),
    pytest.param(_tcp_deny(dst_text="443, 20-25"), id="text-list"),
]
_EVERY_PORT = [
    pytest.param(_tcp_deny(), id="released-default"),
    pytest.param(_tcp_deny(src=(), dst=()), id="typed"),
    pytest.param(_tcp_deny(src_text=None, dst_text=None), id="neither-form"),
    pytest.param(_tcp_deny(dst=(PortRange(1, 65535),)), id="whole-range"),
    pytest.param(_tcp_deny(dst_text="1024-65535,1-1023"), id="whole-range-in-two"),
    pytest.param(_tcp_deny(src=(PortRange(1, 65535),)), id="whole-source-range"),
]


@pytest.mark.parametrize("rule", _ONE_PORT)
def test_a_rule_for_some_ports_is_not_the_whole_block(rule: L3Rule) -> None:
    whole = _tcp_deny()
    assert _find_tcp([rule]) is None
    assert _find_tcp([rule, whole]) is whole


@pytest.mark.parametrize("rule", _ONE_PORT)
def test_a_rule_for_some_ports_blocks_the_asked_port(rule: L3Rule) -> None:
    assert _find_tcp([rule], 22) is rule
    assert _find_tcp([rule], 80) is None


@pytest.mark.parametrize("rule", _EVERY_PORT)
def test_a_rule_for_every_port_blocks_with_and_without_an_asked_port(rule: L3Rule) -> None:
    assert _find_tcp([rule]) is rule
    assert _find_tcp([rule], 22) is rule


def test_a_range_that_misses_an_end_is_not_every_port() -> None:
    assert _find_tcp([_tcp_deny(dst=(PortRange(2, 65535),))]) is None
    assert _find_tcp([_tcp_deny(dst=(PortRange(1, 65534),))]) is None
    assert _find_tcp([_tcp_deny(dst_text="1-1023,1025-65535")]) is None


@pytest.mark.parametrize("asked", [None, 22])
def test_a_rule_limited_by_its_source_port_never_counts(asked: int | None) -> None:
    assert _find_tcp([_tcp_deny(src=(_SSH,))], asked) is None
    assert _find_tcp([_tcp_deny(src_text="1024-65535")], asked) is None
    assert _find_tcp([_tcp_deny(src=(_SSH,), dst=(_SSH,))], asked) is None


@pytest.mark.parametrize("protocol", [RuleProtocol.ICMP, RuleProtocol.ICMP6, RuleProtocol.ANY])
def test_an_asked_port_needs_a_protocol_with_ports(protocol: RuleProtocol) -> None:
    with pytest.raises(ValueError, match="dst_port requires protocol TCP or UDP"):
        find_matching_deny(
            [],
            protocol=protocol,
            src_cidr="any",
            dst_cidr="any",
            dst_port=22,
            action=RuleAction.DENY,
        )


@pytest.mark.parametrize("asked", [0, 65536, True])
def test_an_asked_port_that_is_no_port_number_is_refused(asked: int) -> None:
    with pytest.raises(ValueError, match="dst_port"):
        _find_tcp([], asked)


@pytest.mark.parametrize(("asked", "found"), [(53, True), (54, False), (None, False)])
def test_the_asked_port_of_a_udp_rule(asked: int | None, found: bool) -> None:
    dns = L3Rule(
        action=RuleAction.DENY,
        protocol=RuleProtocol.UDP,
        src_ports=(),
        dst_ports=(PortRange.single(53),),
    )
    rule = find_matching_deny(
        [dns],
        protocol=RuleProtocol.UDP,
        src_cidr="any",
        dst_cidr="any",
        dst_port=asked,
        action=RuleAction.DENY,
    )
    assert rule is (dns if found else None)


def test_a_malformed_port_text_raises() -> None:
    with pytest.raises(ValueError, match="malformed port spec"):
        _find_tcp([_tcp_deny(dst_text="ssh")])


def test_a_malformed_port_text_on_a_rule_that_does_not_match_is_not_read() -> None:
    other = L3Rule(
        action=RuleAction.ALLOW, protocol=RuleProtocol.TCP, src_port="any", dst_port="ssh"
    )
    whole = _tcp_deny()
    assert _find_tcp([other, whole]) is whole


def test_find_matching_deny_states_its_ports() -> None:
    doc = " ".join((find_matching_deny.__doc__ or "").split())
    assert "With *dst_port* ``None``, only a rule that blocks every port is a match" in doc
    assert "A rule limited by its source port is never a match" in doc
