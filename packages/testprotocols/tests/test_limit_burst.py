"""Pins of ``docs/proposals/2026-12-27-burst-size.md``: the burst of a rate limit.

P1 is the burst of a shaping rule's limit, P2 the burst of an uplink's limit: the shape and the
defaults of each record and argument, and the sentences the docstrings gain and lose.
"""

from __future__ import annotations

import dataclasses
import inspect
import typing
from pathlib import Path

import pytest
import testprotocols.models as models
from testprotocols.models import (
    BandwidthLimit,
    BurstRate,
    HostMatch,
    LimitBurst,
    ShapingPriority,
    ShapingRule,
)
from testprotocols.traffic_shaping import TrafficShaping

_PACKAGE = Path(__file__).resolve().parents[1]


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _fields(record: typing.Any) -> list[tuple[str, str, object, bool]]:
    return [
        (
            f.name,
            str(f.type),
            f.default if f.default is not dataclasses.MISSING else "required",
            bool(f.kw_only),
        )
        for f in dataclasses.fields(record)
    ]


def _has(doc: str, *sentences: str) -> None:
    for sentence in sentences:
        assert sentence in doc, sentence


# --- P1: the burst of a rule's limit ---


def test_burst_records() -> None:
    assert _fields(LimitBurst) == [
        ("committed_bytes", "int | None", None, True),
        ("excess_bytes", "int | None", None, True),
        ("peak_bytes", "int | None", None, True),
        ("rate", "BurstRate | None", None, True),
    ]
    assert _fields(BurstRate) == [
        ("kbps", "int", "required", True),
        ("threshold_kbps", "int", "required", True),
        ("window_ms", "int", "required", True),
    ]
    assert {"BurstRate", "LimitBurst"} <= set(models.__all__)
    burst = LimitBurst(committed_bytes=5_000_000)
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(burst, "committed_bytes", 0)  # a plain assignment is a type error


def test_an_amount_and_a_rate_stand_together() -> None:
    rate = BurstRate(kbps=20_000, threshold_kbps=8_000, window_ms=10_000)
    burst = LimitBurst(committed_bytes=125_000, rate=rate)
    assert (burst.committed_bytes, burst.rate) == (125_000, rate)
    assert burst != LimitBurst(committed_bytes=125_000)


def test_the_driver_checks_the_values_not_the_record() -> None:
    # as BandwidthLimit does: the caller errors are stated, and raised by the write
    assert LimitBurst() == LimitBurst(committed_bytes=None)
    assert LimitBurst(committed_bytes=-1).committed_bytes == -1
    assert BurstRate(kbps=0, threshold_kbps=-1, window_ms=0).kbps == 0
    assert ShapingRule("r", None, None, limit_burst=LimitBurst(peak_bytes=1)).limit_burst


def test_burst_docstrings() -> None:
    _has(
        _doc(LimitBurst),
        "*committed_bytes* is the size of the first token bucket",
        "*excess_bytes* is what may pass beyond that, from a second bucket.",
        "it is never added to *committed_bytes*.",
        "``None`` in a field: the configuration states no such value, or one the record cannot"
        " state (``ShapingRule.limit_burst``).",
        "a negative amount and a record with every field ``None`` are caller errors"
        " (``ValueError``).",
        "a value it could only hold rounded, and one amount without another that its form needs",
        "A value outside the documented range is sent: the device decides.",
        "is read in whole bytes, a part of a byte left out;",
        "the read gives the configured one",
    )
    _has(
        _doc(BurstRate),
        "while the average rate over the last *window_ms* milliseconds is not above"
        " *threshold_kbps*.",
        "is not rounded: it is a burst the record cannot state (``ShapingRule.limit_burst``).",
        "a *kbps* or *window_ms* below 1 and a negative *threshold_kbps* are caller errors"
        " (``ValueError``).",
    )


def test_a_rule_states_the_burst_of_its_limit() -> None:
    assert ("limit_burst", "LimitBurst | None", None, True) in _fields(ShapingRule)
    _has(
        _doc(ShapingRule),
        '``None`` is "none stated", never "no burst"',
        "or says that it documents none.",
        "``None`` asks for the device's own burst, and one the read reported is removed",
        "there the read gives that figure",
        "it is written and read back as a stated burst, and it is not the device's own.",
        "That is so until a device is shown to take the limit without a burst.",
        "A changed limit does not carry a reported burst along: the request states both.",
        "that the record cannot state does not make the read raise",
        "A write that keeps the rule keeps that setting, also with another limit, where"
        " *limit_burst* is as read or ``None``.",
        "Any other *limit_burst* replaces the held burst whole.",
        "A burst without a limit is a caller error (``ValueError``).",
        "With ``LimitScope.CLIENT`` each client has the burst for itself.",
        "The burst is not part of the key and no condition of the match.",
        "state the same *bandwidth_limit_kbps*, *limit_burst* and *limit_scope*.",
    )


def test_a_changed_copy_of_a_read_rule_keeps_the_burst() -> None:
    held = ShapingRule(
        "video",
        None,
        None,
        bandwidth_limit_kbps=10_000,
        priority=ShapingPriority.NORMAL,
        match=HostMatch("video.example.com"),
        limit_burst=LimitBurst(committed_bytes=5_000_000),
    )
    changed = dataclasses.replace(held, bandwidth_limit_kbps=20_000)
    assert changed.limit_burst == held.limit_burst
    assert dataclasses.replace(held, limit_burst=None) != held


def test_the_capability_reports_a_burst() -> None:
    doc = _doc(TrafficShaping)
    _has(
        doc,
        "A burst held with a rate limit is reported beside the rate (``ShapingRule.limit_burst``,"
        " ``BandwidthLimit.down_burst``, ``up_burst``).",
        "A burst the record cannot state does not make a limit unreadable whose rate it can state:",
        "and a write treats it as ``ShapingRule.limit_burst`` says.",
        "A limit whose rate is held in percent or in packets stays unreadable",
    )
    assert "later candidate" not in doc


# --- P2: the burst of an uplink's limit ---


def test_an_uplink_limit_states_a_burst_per_direction() -> None:
    assert _fields(BandwidthLimit) == [
        ("down_kbps", "int", "required", False),
        ("up_kbps", "int", "required", False),
        ("down_burst", "LimitBurst | None", None, True),
        ("up_burst", "LimitBurst | None", None, True),
    ]
    assert BandwidthLimit(0, 0) == BandwidthLimit(0, 0, down_burst=None, up_burst=None)
    _has(
        _doc(BandwidthLimit),
        "with the meaning of ``ShapingRule.limit_burst``, ``None`` included.",
        "A direction without a limit has none.",
    )


def test_the_uplink_write_takes_both_bursts() -> None:
    found = inspect.signature(TrafficShaping.set_uplink_bandwidth).parameters
    for name in ("down_burst", "up_burst"):
        assert found[name].kind is inspect.Parameter.KEYWORD_ONLY
        assert found[name].default is None
        assert str(found[name].annotation) == "LimitBurst | None"
    _has(
        _doc(TrafficShaping.set_uplink_bandwidth),
        "``None`` asks for the device's own burst and removes one the read reported, also where the"
        " rate stays the same.",
        "To keep a held burst, pass the one ``get_uplink_limits`` returned; a burst the"
        " record cannot state is then kept too.",
        "A family whose form requires a burst writes its driver's figure for ``None``",
        "A burst for a direction whose rate is ``0`` is a caller error (``ValueError``).",
        "A family that holds a burst in one direction only refuses the other per value.",
    )
    assert "The burst of each direction is reported with its rate." in _doc(
        TrafficShaping.get_uplink_limits
    )


def test_the_per_client_write_takes_no_burst() -> None:
    found = inspect.signature(TrafficShaping.set_global_client_bandwidth).parameters
    assert list(found) == ["self", "down_kbps", "up_kbps"]
    assert (
        "*down_burst* and *up_burst* both read ``None``: no reviewed family documents a burst for"
        " this limit." in _doc(TrafficShaping.get_global_client_limit)
    )


def test_the_tuple_reads_give_the_rates_only() -> None:
    uplinks = TrafficShaping.get_uplink_bandwidth  # type: ignore[deprecated]  # the released member under test
    clients = TrafficShaping.get_global_client_bandwidth  # type: ignore[deprecated]  # the released member under test
    assert "the rates of ``get_uplink_limits()``" in _doc(uplinks)
    assert "the rates of ``get_global_client_limit()``" in _doc(clients)


def test_reads_back_names_the_exception() -> None:
    readme = " ".join((_PACKAGE.parents[1] / "docs/archetypes/README.md").read_text().split())
    assert (
        "A second: a request with a burst of `None` may read back as the figure the device holds,"
        " on the families the docstring of `ShapingRule.limit_burst` describes." in readme
    )


def test_nothing_picked_names_the_exception() -> None:
    readme = " ".join((_PACKAGE.parents[1] / "docs/archetypes/README.md").read_text().split())
    assert (
        "Two stated exceptions. On a family whose form requires a burst with a rate limit, and"
        " which documents none of its own, the driver writes the figure its docstring states where"
        " the request gives none (`ShapingRule.limit_burst`)." in readme
    )


def test_the_gap_keeps_one_line() -> None:
    gaps = " ".join((_PACKAGE / "GAPS.md").read_text().split())
    assert "**A burst size on a rate limit: closed (2026-12-28).**" in gaps
    assert "**A burst in milliseconds or packets.**" in gaps
    assert "An optional burst field, added later" not in gaps
    assert "Its second half is overturned (`docs/proposals/2026-12-27-burst-size.md`, P1)" in gaps
