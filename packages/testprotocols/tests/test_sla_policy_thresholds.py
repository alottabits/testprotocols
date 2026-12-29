"""Pins of the change ``docs/proposals/2026-12-27-sla-policy-thresholds.md`` (P1 to P3): the shape
of ``SLAPolicy``, of its further conditions and of ``UplinkSelectionRule.when_no_path_meets``, the
sentences the docstrings gain or lose, and the documents that repeat them.
"""

from __future__ import annotations

import dataclasses
import inspect
import typing
from pathlib import Path

import pytest
from testprotocols import models
from testprotocols.models import (
    BestPathFallback,
    FlowMatch,
    PathMeasure,
    ProbeLimit,
    ProbeThresholds,
    SLAPolicy,
    SteeringScope,
    UnmetPolicyAction,
    UplinkSelectionRule,
    UtilizationThresholds,
)
from testprotocols.sdwan_policy_manager import SdwanPolicyManager

ROOT = Path(__file__).resolve().parents[3]
PROPOSAL = "docs/proposals/2026-12-27-sla-policy-thresholds.md"
_THRESHOLDS = ("max_latency_ms", "max_jitter_ms", "max_loss_percent")
_TOLERANCES = ("latency_tolerance_ms", "jitter_tolerance_ms", "loss_tolerance_percent")
_PROBE_LIMITS = (
    "max_latency_ms",
    "max_jitter_ms",
    "max_loss_percent",
    "max_dns_failure_percent",
    "max_connection_failure_percent",
)
_UTILIZATION = (
    "max_circuit_percent",
    "max_flows_percent",
    "max_cpu_percent",
    "max_memory_percent",
    "max_disk_percent",
)


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _names(record: type) -> list[str]:
    return [f.name for f in dataclasses.fields(record)]


# --- the records ---


def test_a_policy_built_from_its_name_states_nothing() -> None:
    policy = SLAPolicy("x")
    assert policy == SLAPolicy("x", None, None, None)
    assert policy.min_mos is None
    assert policy.use_remote_status is False
    assert policy.probe_thresholds is None
    assert policy.best_path_fallback is None
    assert policy.utilization_thresholds is None
    assert policy.unreported_conditions == ()


def test_the_released_fields_keep_their_names_and_their_order() -> None:
    assert _names(SLAPolicy)[:4] == ["name", *_THRESHOLDS]
    assert SLAPolicy("voice", 150.0, 30.0, 10.0) == SLAPolicy(
        "voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0
    )


@pytest.mark.parametrize("name", _THRESHOLDS)
def test_a_threshold_is_a_number_or_none_and_defaults_to_none(name: str) -> None:
    (field,) = [f for f in dataclasses.fields(SLAPolicy) if f.name == name]
    assert typing.get_type_hints(SLAPolicy)[name] == (float | None)
    assert field.default is None


@pytest.mark.parametrize("name", _THRESHOLDS)
def test_zero_is_a_threshold_and_not_none(name: str) -> None:
    policy = SLAPolicy("x")
    setattr(policy, name, 0.0)
    assert getattr(policy, name) == 0.0
    assert policy != SLAPolicy("x")


def test_the_new_fields_are_given_by_name_and_have_a_default() -> None:
    hints = typing.get_type_hints(SLAPolicy)
    new = [(f.name, hints[f.name], f.default, f.kw_only) for f in dataclasses.fields(SLAPolicy)[4:]]
    assert new == [
        ("min_mos", float | None, None, True),
        ("use_remote_status", bool, False, True),
        ("probe_thresholds", ProbeThresholds | None, None, True),
        ("best_path_fallback", BestPathFallback | None, None, True),
        ("utilization_thresholds", UtilizationThresholds | None, None, True),
        ("unreported_conditions", tuple[str, ...], (), True),
    ]


def test_each_condition_makes_another_policy() -> None:
    held = SLAPolicy(
        "voice",
        min_mos=3.6,
        use_remote_status=True,
        probe_thresholds=ProbeThresholds(max_latency_ms=ProbeLimit(80.0, "dc-echo")),
        best_path_fallback=BestPathFallback((PathMeasure.LOSS, PathMeasure.LATENCY)),
        utilization_thresholds=UtilizationThresholds(max_cpu_percent=90.0),
        unreported_conditions=("app_round_trip=100",),
    )
    assert dataclasses.replace(held) == held
    for field in dataclasses.fields(SLAPolicy)[4:]:
        other = dataclasses.replace(held)
        setattr(other, field.name, field.default)
        assert other != held, field.name


def test_the_fallback_names_its_measures_in_order() -> None:
    fallback = BestPathFallback((PathMeasure.LATENCY,))
    assert _names(BestPathFallback) == ["criteria", *_TOLERANCES]
    assert [getattr(fallback, name) for name in _TOLERANCES] == [None] * 3
    assert typing.get_type_hints(BestPathFallback)["criteria"] == tuple[PathMeasure, ...]
    assert fallback != BestPathFallback((PathMeasure.LATENCY, PathMeasure.LOSS))


def test_a_probe_limit_needs_its_figure_and_its_probe() -> None:
    assert ProbeLimit(80.0, "dc-echo") == ProbeLimit(maximum=80.0, probe="dc-echo")
    with pytest.raises(TypeError):
        ProbeLimit(80.0)  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("group", "names", "kind"),
    [(ProbeThresholds, _PROBE_LIMITS, ProbeLimit), (UtilizationThresholds, _UTILIZATION, float)],
)
def test_a_group_holds_optional_limits_given_by_name(
    group: type, names: tuple[str, ...], kind: type
) -> None:
    fields = dataclasses.fields(group)
    assert tuple(f.name for f in fields) == names
    assert all(f.kw_only and f.default is None for f in fields)
    assert set(typing.get_type_hints(group).values()) == {kind | None}


@pytest.mark.parametrize(
    ("record", "name"),
    [
        (BestPathFallback((PathMeasure.LOSS,)), "criteria"),
        (ProbeLimit(1.0, "p"), "maximum"),
        (ProbeThresholds(max_jitter_ms=ProbeLimit(1.0, "p")), "max_jitter_ms"),
        (UtilizationThresholds(max_disk_percent=1.0), "max_disk_percent"),
    ],
)
def test_the_records_of_a_condition_are_frozen(record: object, name: str) -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(record, name, None)
    assert isinstance(hash(record), int)


def test_the_records_do_not_check_themselves() -> None:
    assert SLAPolicy("x", -1.0, min_mos=9.0).max_latency_ms == -1.0
    assert BestPathFallback(()).criteria == ()
    assert ProbeThresholds() == ProbeThresholds()
    assert UtilizationThresholds() == UtilizationThresholds()


def test_the_enums_hold_these_values() -> None:
    assert [m.value for m in PathMeasure] == ["latency", "jitter", "loss"]
    assert [m.value for m in UnmetPolicyAction] == ["drop", "best-path"]


def test_the_rule_says_what_happens_where_no_path_meets_the_policy() -> None:
    field = dataclasses.fields(UplinkSelectionRule)[-1]
    assert (field.name, field.default, field.kw_only) == ("when_no_path_meets", None, True)
    hints = typing.get_type_hints(UplinkSelectionRule)
    assert hints["when_no_path_meets"] == (UnmetPolicyAction | None)
    rule = UplinkSelectionRule("r", SteeringScope.OVERLAY, FlowMatch(), "wan1", "voice")
    assert rule.when_no_path_meets is None
    assert dataclasses.replace(rule, when_no_path_meets=UnmetPolicyAction.DROP) != rule


@pytest.mark.parametrize(
    "name",
    [
        "BestPathFallback",
        "PathMeasure",
        "ProbeLimit",
        "ProbeThresholds",
        "SLAPolicy",
        "UnmetPolicyAction",
        "UtilizationThresholds",
    ],
)
def test_the_models_package_exports_the_types(name: str) -> None:
    assert name in models.__all__
    assert hasattr(models, name)


# --- the docstrings ---


@pytest.mark.parametrize(
    ("record", "sentence"),
    [
        (
            SLAPolicy,
            "``None`` in a threshold means that the policy states no such threshold: the device "
            "does not judge a path by that measure for this policy.",
        ),
        (SLAPolicy, '``0`` is a threshold like any other and never means "none".'),
        (
            SLAPolicy,
            "Latency and jitter are in milliseconds, 0 or more. Loss is a percentage from 0 to "
            "100, so ``1`` is one percent.",
        ),
        (
            SLAPolicy,
            "*min_mos* is a minimum, where the other three are maxima: a path whose voice-quality "
            "score (Mean Opinion Score, MOS) is below it does not meet the policy.",
        ),
        (SLAPolicy, "It is a setting, not the status itself."),
        (
            SLAPolicy,
            "It takes effect for a rule whose *when_no_path_meets* is "
            "``UnmetPolicyAction.BEST_PATH`` (``UplinkSelectionRule``).",
        ),
        (
            SLAPolicy,
            "``None`` in any of the three, or in one limit of *probe_thresholds* or "
            "*utilization_thresholds*, means that the policy holds no such condition in a form "
            "the field can state.",
        ),
        (
            SLAPolicy,
            "Where it holds one in another form, *unreported_conditions* has a word for it. So "
            '"none held" is ``None`` with no word for that condition.',
        ),
        (
            SLAPolicy,
            '*use_remote_status* has no other form: ``False`` always means "not held".',
        ),
        (
            SLAPolicy,
            "they say how the device judges or picks a path, not which traffic is meant.",
        ),
        (
            SLAPolicy,
            "*unreported_conditions* names each condition of the policy that no field states, or "
            "that its field cannot state in full, in the device's own words and with its value "
            "(``app_round_trip=100``, not ``app_round_trip``).",
        ),
        (
            SLAPolicy,
            'The words are a signal for the reader and no input ("Device text is a signal", '
            "``docs/archetypes/README.md``).",
        ),
        (
            SLAPolicy,
            "So is an empty ``ProbeThresholds()`` or ``UtilizationThresholds()``: a "
            "request without such a limit gives ``None``.",
        ),
        (
            BestPathFallback,
            "It holds at least one, and none twice: anything else is a caller error "
            "(``ValueError``).",
        ),
        (
            BestPathFallback,
            "The loss tolerance is in percentage points, 0 to 100: with ``1`` and a best path at "
            "2 %, a path at 3 % is as good.",
        ),
        (
            ProbeLimit,
            "*probe* is the probe's name, as the device lists it, and never the device's internal "
            "number.",
        ),
        (ProbeLimit, "An empty name is a caller error."),
        (
            ProbeThresholds,
            "Each limit names its own probe, and two limits may name different ones.",
        ),
        (
            UtilizationThresholds,
            "No limit here moves traffic, and a rule that uses the policy does not fail over on "
            "it.",
        ),
        (
            UnmetPolicyAction,
            "``DROP``: drop it. ``BEST_PATH``: use the path that the policy's "
            "*best_path_fallback* picks (``SLAPolicy``).",
        ),
        (
            UplinkSelectionRule,
            "In a request ``None`` takes a held value away: it never means "
            '"leave as it is" ("``None`` in a request", ``docs/archetypes/README.md``).',
        ),
        (
            UplinkSelectionRule,
            "A value without a *performance_class* is a caller error (``ValueError``).",
        ),
        (
            UplinkSelectionRule,
            "``BEST_PATH`` for a policy without a *best_path_fallback* is sent",
        ),
    ],
)
def test_the_records_say_what_a_field_means(record: type, sentence: str) -> None:
    assert sentence in _doc(record)


@pytest.mark.parametrize(
    "sentence",
    [
        "The record is complete: after the write the policy holds the thresholds and conditions "
        "given and no others.",
        "A field given as ``None``, or ``False`` for *use_remote_status*, takes away what the "
        'policy held in that field\'s form. It never means "leave as it is"',
        "A family that has no such threshold or condition refuses a value per value "
        "(``NotSupportedError``), naming the field, and its read reports ``None`` or ``False``.",
        "A family that cannot hold a policy without a given threshold, or without any, refuses "
        "``None`` in the same way. All refusals come before anything is sent.",
        "The driver never writes a figure in the place of ``None``, neither a large one nor the "
        "device's own default.",
        "*unreported_conditions* is no input. The words of the request must be those of the held "
        "policy, and the conditions then stay as they are.",
        "A request that leaves a held word out is refused per value, naming the word, since the "
        "condition could not be put back; ``remove_sla_policy`` is the way out, which takes the "
        "policy whole.",
        "A word the held policy does not carry is refused per value too, and so is any word for a "
        "policy the device does not hold.",
        "A field whose held form is among the words stays ``None`` in the request, as it was read, "
        "and the condition stays; a value for it is refused per value, naming both.",
        "A probe the device does not hold is a ``KeyError``, naming it. The member creates no "
        "probe.",
    ],
)
def test_the_write_says_what_none_and_a_word_do(sentence: str) -> None:
    assert sentence in _doc(SdwanPolicyManager.configure_sla_policy)


@pytest.mark.parametrize(
    "sentence",
    [
        "the thresholds and conditions the product applies, in the units of ``SLAPolicy``, and "
        "``None`` for one the policy does not state",
        "for a further condition held in a form its field cannot state",
        "A figure the device stores but does not apply reads ``None``.",
        "Where the device applies a threshold and does not publish the figure, ``None`` would be "
        "false: the read raises the no-acknowledgement error, naming the policy and the field.",
        "``None`` is read also where the family has no such threshold or condition, and",
        "A family whose classes are fixed, so that both writes are refused whole, refuses this "
        "read whole too (``NotSupportedError``): ``[]`` would say that no class steers the "
        "traffic.",
    ],
)
def test_the_read_says_what_it_reports(sentence: str) -> None:
    assert sentence in _doc(SdwanPolicyManager.get_sla_policies)


def test_the_removal_says_what_does_not_come_back() -> None:
    assert (
        "The policy goes whole, its *unreported_conditions* included. These cannot be written "
        "back: ``configure_sla_policy`` accepts no word that the held policy does not carry."
    ) in _doc(SdwanPolicyManager.remove_sla_policy)


def test_the_steering_members_say_what_an_omitted_action_does() -> None:
    assert (
        "A rule given with *when_no_path_meets* ``None`` holds no such setting after the write: a "
        "held value is taken away."
    ) in _doc(SdwanPolicyManager.set_uplink_selection)
    assert (
        "*when_no_path_meets* is ``None`` where the rule holds no such setting, and on a family "
        "without one."
    ) in _doc(SdwanPolicyManager.get_uplink_selection)


def test_the_replaced_texts_are_gone() -> None:
    assert "thresholds as the product stores them" not in _doc(SdwanPolicyManager.get_sla_policies)
    assert "a held condition the tuple leaves out is removed" not in _doc(
        SdwanPolicyManager.configure_sla_policy
    )


# --- the documents that repeat it ---


def test_the_changelog_gives_both_migrations_twice() -> None:
    changelog = _flat("CHANGELOG.md")
    entry = (
        "`testprotocols.models:SLAPolicy.max_latency_ms`, `max_jitter_ms`, `max_loss_percent` — "
        "now `float | None`"
    )
    assert entry in changelog
    for line in (
        'SLAPolicy("voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0)',
        "sdwan.configure_sla_policy(dataclasses.replace(found, max_latency_ms=100.0))",
    ):
        assert changelog.count(line) == 2, line  # Breaking for driver authors, Consumer action


@pytest.mark.parametrize(
    "entry",
    [
        "- **field** `testprotocols.models:SLAPolicy.min_mos` — `float | None = None`",
        "- **fields** `testprotocols.models:SLAPolicy.use_remote_status`, `probe_thresholds`, "
        "`best_path_fallback`, `utilization_thresholds` — ",
        "- **enum and models** `testprotocols.models:PathMeasure`, `BestPathFallback`, "
        "`ProbeLimit`, `ProbeThresholds`, `UtilizationThresholds` — ",
        "- **field** `testprotocols.models:SLAPolicy.unreported_conditions` — "
        "`tuple[str, ...] = ()`",
        "- **enum and field** `testprotocols.models:UnmetPolicyAction`, "
        "`testprotocols.models:UplinkSelectionRule.when_no_path_meets` — ",
        "- **field** `testprotocols.models:UplinkSelectionRule.when_no_path_meets` — on the family "
        "that has the setting",
        "- **behaviour** driver-facing rules, two more — ",
    ],
)
def test_the_changelog_names_each_change(entry: str) -> None:
    assert entry in _flat("CHANGELOG.md")


@pytest.mark.parametrize(
    "sentence",
    [
        "Twenty-four named rules every driver of a capability follows",
        '"Device text is a signal" and "A condition a test needs has a field"',
        "- **Device text is a signal.** Text in the device's own words that a read gives because "
        "no field states a condition (*unreported_matches*, *unreported_conditions*) tells the "
        "reader that the device holds something more. It is no input.",
        "Text the device does not hold is refused per value. Where a condition later gets a field "
        "and its word stays beside it for the deprecation period, the driver writes the field in "
        "the device's words and compares the texts; it does not read the word.",
        "*Added 2026-12-28.* One stated exception, by the maintainer's decision of that day "
        "(`docs/proposals/2026-12-27-sla-policy-thresholds.md`, P1, *The bar*, and P2)",
        "- **A condition a test needs has a field.** Where a test has to set, change or remove "
        "such a condition, the condition gets a field of its own",
        "The conditions of an SLA policy are the exception (next paragraph). *Conditions of an SLA "
        "policy.* `SLAPolicy.unreported_conditions` names, in the same form and with its value, "
        "each condition of a policy that no field states.",
        "It is refused per value, naming the word, before any request; removing the whole policy "
        "is the way out.",
    ],
)
def test_the_driver_rules_state_the_two_rules_and_the_exception(sentence: str) -> None:
    assert sentence in _flat("docs/archetypes/README.md")


@pytest.mark.parametrize(
    "document",
    [
        "docs/architecture/precise-types-design.md",
        "docs/architecture/typed-path-steering-protocol-design.md",
        "docs/architecture/sdwan-appliance-protocol-design.md",
        "docs/architecture/managed-router-protocol-design.md",
        "packages/testprotocols/GAPS.md",
    ],
)
def test_the_documents_name_the_change(document: str) -> None:
    assert PROPOSAL in _flat(document)


def test_the_refused_read_is_in_the_row_of_the_two_writes() -> None:
    assert (
        "| `SdwanPolicyManager.configure_sla_policy`, `remove_sla_policy`, `get_sla_policies` |"
        in _flat("docs/architecture/sdwan-appliance-protocol-design.md")
    )


def test_the_migrations_of_the_policy_and_of_the_rule_stand_together() -> None:
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    kinds = [line for line in changelog.splitlines() if line.startswith("- **")]
    rule = "- **field** `testprotocols.models:UplinkSelectionRule.when_no_path_meets` — "
    at = [i for i, line in enumerate(kinds) if line.startswith(rule)]
    assert len(at) == 2  # Breaking for driver authors, Consumer action
    for i in at:
        assert "`testprotocols.models:SLAPolicy.max_latency_ms`" in kinds[i - 1]
