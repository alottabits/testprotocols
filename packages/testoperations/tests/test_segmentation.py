"""Tests for testoperations.segmentation (pure role selection + deny construction)."""

from __future__ import annotations

import warnings
from typing import TypedDict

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
from testprotocols.models import L3Rule, RuleAction, RuleProtocol, TrafficLogging

HUB = "HUB-MAIN"


def _spoke(name: str, model: str, hub: str = HUB, subnet: str = "10.1.0.0/24") -> SpokeCandidate:
    return SpokeCandidate(name=name, mx_model=model, hub=hub, subnet=subnet)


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
        assert a.source.mx_model == "model-small"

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
