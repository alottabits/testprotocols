"""Pins of the change ``docs/proposals/2026-12-27-sla-policy-thresholds.md`` (P1): the shape of
``SLAPolicy``, the sentences the three docstrings gain or lose, and the documents that repeat them.
"""

from __future__ import annotations

import dataclasses
import inspect
import typing
from pathlib import Path

import pytest
from testprotocols.models import SLAPolicy
from testprotocols.sdwan_policy_manager import SdwanPolicyManager

ROOT = Path(__file__).resolve().parents[3]
_THRESHOLDS = ("max_latency_ms", "max_jitter_ms", "max_loss_percent")


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


# --- the record ---


def test_a_policy_built_from_its_name_states_no_threshold() -> None:
    assert SLAPolicy("x") == SLAPolicy("x", None, None, None)


def test_the_fields_keep_their_names_and_their_order() -> None:
    assert [f.name for f in dataclasses.fields(SLAPolicy)][:4] == ["name", *_THRESHOLDS]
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


def test_the_voice_quality_threshold_is_given_by_name() -> None:
    field = dataclasses.fields(SLAPolicy)[-2]
    assert (field.name, field.default, field.kw_only) == ("min_mos", None, True)
    assert typing.get_type_hints(SLAPolicy)["min_mos"] == (float | None)
    assert SLAPolicy("voice", min_mos=3.6) != SLAPolicy("voice")


def test_the_unreported_conditions_are_the_last_field_and_given_by_name() -> None:
    field = dataclasses.fields(SLAPolicy)[-1]
    assert (field.name, field.default, field.kw_only) == ("unreported_conditions", (), True)
    assert typing.get_type_hints(SLAPolicy)["unreported_conditions"] == tuple[str, ...]
    assert SLAPolicy("voice", unreported_conditions=("remote",)) != SLAPolicy("voice")


# --- the docstrings ---


@pytest.mark.parametrize(
    "sentence",
    [
        "``None`` in a threshold means that the policy states no such threshold: the device does "
        "not judge a path by that measure for this policy.",
        '``0`` is a threshold like any other and never means "none".',
        "Latency and jitter are in milliseconds, 0 or more. Loss is a percentage from 0 to 100, "
        "so ``1`` is one percent.",
        "*min_mos* is a minimum, where the other three are maxima: a path whose voice-quality "
        "score (Mean Opinion Score, MOS) is below it does not meet the policy. The score runs from "
        "1 to 5, 5 the best.",
        "*unreported_conditions* names each condition by which the device judges or chooses a path "
        "under this policy and that no field states, in the device's own words, with its value "
        "where it has one (``remote``, ``hard_limit_app_metrics.max_rtt=100``).",
        "``None`` for all four thresholds and ``()`` is a policy without any condition; with a "
        "word it is not.",
        "It is not *unreported_matches* of the rule records: it says when a path is good enough, "
        "not which traffic is meant, and it is no part of the key.",
        "A figure outside these limits, or one that is not a finite number, is a caller error "
        "(``ValueError``).",
    ],
)
def test_the_record_says_what_none_and_a_figure_mean(sentence: str) -> None:
    assert sentence in _doc(SLAPolicy)


@pytest.mark.parametrize(
    "sentence",
    [
        "The record is complete: after the write the policy holds the thresholds given and no "
        "others.",
        "A threshold given as ``None`` is removed where the policy held one; it never means "
        '"leave as it is".',
        "A family that cannot hold a policy without that threshold refuses ``None`` per value "
        "(``NotSupportedError``), naming the field, before anything is sent.",
        "A family that cannot hold a policy without any threshold refuses ``None`` for all of "
        "them in the same way.",
        "A family that has no voice-quality threshold refuses a *min_mos* other than ``None`` per "
        "value, naming the field, and its read reports ``None``.",
        "A word of *unreported_conditions* that the held policy carries keeps that condition; a "
        "held condition the tuple leaves out is removed, as a threshold given as ``None`` is.",
        "A word that no held policy of the name carries is refused per value "
        "(``NotSupportedError``), before anything is sent, since the record cannot say what the "
        "condition is.",
        "The driver never writes a figure in the place of ``None``, neither a large one nor the "
        "device's own default.",
    ],
)
def test_the_write_says_what_none_does(sentence: str) -> None:
    assert sentence in _doc(SdwanPolicyManager.configure_sla_policy)


@pytest.mark.parametrize(
    "sentence",
    [
        "the thresholds the product applies, in the units of ``SLAPolicy``, and ``None`` for one "
        "the policy does not state",
        "A figure the device stores but does not apply reads ``None``.",
        "Where the device applies a threshold and does not publish the figure, ``None`` would be "
        "false: the read raises the no-acknowledgement error, naming the policy and the field.",
        "``SLAPolicy`` says what *min_mos* and *unreported_conditions* report. ``None`` in "
        "*min_mos* is read also where the family has no such threshold.",
        "A family whose classes are fixed, so that both writes are refused whole, refuses this "
        "read whole too (``NotSupportedError``): ``[]`` would say that no class steers the "
        "traffic.",
    ],
)
def test_the_read_says_what_it_reports(sentence: str) -> None:
    assert sentence in _doc(SdwanPolicyManager.get_sla_policies)


def test_the_removal_says_what_does_not_come_back() -> None:
    assert (
        "A removed policy comes back without its *unreported_conditions*: "
        "``configure_sla_policy`` refuses a word that no held policy carries."
    ) in _doc(SdwanPolicyManager.remove_sla_policy)


def test_the_read_no_longer_reports_what_is_only_stored() -> None:
    assert "thresholds as the product stores them" not in _doc(SdwanPolicyManager.get_sla_policies)


# --- the documents that repeat it ---


def test_the_changelog_gives_the_migration_that_keeps_the_old_policy() -> None:
    changelog = _flat("CHANGELOG.md")
    entry = (
        "`testprotocols.models:SLAPolicy.max_latency_ms`, `max_jitter_ms`, `max_loss_percent` — "
        "now `float | None`"
    )
    assert entry in changelog
    line = 'SLAPolicy("voice", max_latency_ms=150.0, max_jitter_ms=30.0, max_loss_percent=10.0)'
    assert changelog.count(line) >= 2  # Breaking for driver authors, and Consumer action


def test_the_changelog_names_the_voice_quality_threshold() -> None:
    changelog = _flat("CHANGELOG.md")
    assert (
        "- **field** `testprotocols.models:SLAPolicy.min_mos` — `float | None = None`" in changelog
    )


def test_the_changelog_names_the_unreported_conditions() -> None:
    entry = "- **field** `testprotocols.models:SLAPolicy.unreported_conditions` — "
    assert entry + "`tuple[str, ...] = ()`" in _flat("CHANGELOG.md")


def test_the_driver_rules_name_the_field_beside_the_match_conditions() -> None:
    readme = _flat("docs/archetypes/README.md")
    assert "*Conditions of an SLA policy.*" in readme
    assert "`SLAPolicy.unreported_conditions`" in readme


def test_the_design_documents_name_the_change() -> None:
    proposal = "docs/proposals/2026-12-27-sla-policy-thresholds.md"
    for document in (
        "docs/architecture/precise-types-design.md",
        "docs/architecture/typed-path-steering-protocol-design.md",
        "docs/architecture/sdwan-appliance-protocol-design.md",
    ):
        assert proposal in _flat(document), document
    assert (
        "| `SdwanPolicyManager.configure_sla_policy`, `remove_sla_policy`, `get_sla_policies` |"
        in _flat("docs/architecture/sdwan-appliance-protocol-design.md")
    )
