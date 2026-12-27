"""Pins of the probe-schedule change (``docs/proposals/2026-12-25-probe-schedule.md``), P1, P2."""

from __future__ import annotations

import dataclasses
import importlib
import inspect
from datetime import time
from pathlib import Path

import pytest
from _helpers import assert_str_value
from testprotocols.models.router import (
    ProbeConfig,
    ProbeSchedule,
    ProbeStart,
    ProbeStartDate,
    ProbeState,
    ProbeVerdict,
)
from testprotocols.models.sdwan_appliance import StaticRoute
from testprotocols.reachability_probe import ReachabilityProbe
from testprotocols.static_routes import StaticRoutes

ROOT = Path(__file__).resolve().parents[3]
MISSING = dataclasses.MISSING


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _fields(cls: type) -> list[tuple[str, object, object]]:
    assert dataclasses.is_dataclass(cls)
    return [(f.name, f.type, f.default) for f in dataclasses.fields(cls)]


# --- P1: the schedule is a record ---


def test_p1_records() -> None:
    assert [m.name for m in ProbeStart] == ["NOW", "AT_TIME", "ON_TRIGGER"]
    for member in ProbeStart:
        assert_str_value(member, member.name.lower())
    assert _fields(ProbeStartDate) == [
        ("month", "int", MISSING),
        ("day", "int", MISSING),
        ("year", "int | None", None),
    ]
    assert _fields(ProbeSchedule) == [
        ("start", "ProbeStart", ProbeStart.NOW),
        ("start_time", "time | None", None),
        ("start_date", "ProbeStartDate | None", None),
        ("lifetime_s", "int | None", None),
        ("daily", "bool", False),
        ("age_out_s", "int | None", None),
    ]
    assert _fields(ProbeConfig)[-2:] == [
        ("enabled", "bool", True),
        ("schedule", "ProbeSchedule", ProbeSchedule()),
    ]
    assert ProbeConfig.__dataclass_fields__["schedule"].kw_only
    for cls in (ProbeStartDate, ProbeSchedule):
        assert all(f.kw_only for f in dataclasses.fields(cls))


def test_p1_the_schedule_is_a_frozen_value() -> None:
    schedule = ProbeSchedule(
        start=ProbeStart.AT_TIME,
        start_time=time(3, 0),
        start_date=ProbeStartDate(month=2, day=29),
        lifetime_s=600,
        daily=True,
        age_out_s=3600,
    )
    assert hash(schedule) == hash(dataclasses.replace(schedule))
    with pytest.raises(dataclasses.FrozenInstanceError):
        schedule.daily = False  # type: ignore[misc]  # frozen is what is under test
    date = ProbeStartDate(month=2, day=29)
    with pytest.raises(dataclasses.FrozenInstanceError):
        date.day = 28  # type: ignore[misc]  # frozen is what is under test
    found = ProbeConfig("a", "192.0.2.1", schedule=schedule)
    assert dataclasses.replace(found, enabled=False).schedule == schedule
    assert ProbeConfig("a", "192.0.2.1").schedule == ProbeSchedule()


def test_p1_exports() -> None:
    models = importlib.import_module("testprotocols.models")
    for cls in (ProbeStart, ProbeStartDate, ProbeSchedule):
        assert getattr(models, cls.__name__) is cls
        assert cls.__name__ in models.__all__


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        (
            ProbeStart,
            "``ON_TRIGGER``: the probe is held ready, and an event or a command outside this"
            " record starts it; what that is, no member here reads or writes. The value is the"
            " setting the device holds: it stays the same after the time has passed or the trigger"
            " has fired.",
        ),
        (
            ProbeStartDate,
            "a month outside 1 to 12, a day the month does not have and a year below 1 are caller"
            " errors (``ValueError``); 29 February without a year is a date.",
        ),
        (ProbeStartDate, "refuses the other form per value"),
        (
            ProbeSchedule,
            "*start_time* is a time of day on the device's own clock, set exactly with"
            " ``ProbeStart.AT_TIME``.",
        ),
        (ProbeSchedule, "*lifetime_s* is how long the probe runs from its start; ``None`` means"),
        (
            ProbeSchedule,
            "at *start_time* with ``AT_TIME``, and with another start at a time of day that is the"
            " device's own.",
        ),
        (
            ProbeSchedule,
            "On a write these are caller errors (``ValueError``, before any request): ``AT_TIME``"
            " without *start_time*; *start_time* or *start_date* with another start; a"
            " *start_time* with a time zone or a fraction of a second; a *lifetime_s* or"
            " *age_out_s* below 1.",
        ),
        (
            ProbeConfig,
            "``True`` means the device holds the probe scheduled, also while it waits for its start"
            " time or its trigger and after its lifetime has passed; ``False`` means it holds the"
            " probe not scheduled (no schedule, or its own switch off).",
        ),
        (
            ProbeConfig,
            "A probe not scheduled reads each setting the device still holds, and the default for"
            " every other.",
        ),
        (ProbeConfig, "Neither field is part of the key."),
        (
            ReachabilityProbe.set_probe,
            "It writes the whole of ``probe.schedule``: a setting left at its default is written as"
            " the default, also over a held value. So ``enabled=False`` with the default schedule"
            " takes a held schedule away.",
        ),
        (
            ReachabilityProbe.set_probe,
            "``enabled=False`` with a schedule the family cannot hold for a probe not scheduled is"
            " refused per value, naming the settings; stating the default schedule is the way out.",
        ),
        (
            ReachabilityProbe.set_probe,
            "An age-out is written also while a static route follows the probe.",
        ),
        (
            ReachabilityProbe.set_probe,
            "A write to a held probe whose schedule the record cannot state (``list_probes``)"
            " raises the no-acknowledgement error, naming the probe, and nothing is sent. A write"
            " of exactly what the device holds sends nothing, and starts no new run.",
        ),
        (
            ReachabilityProbe.set_probe,
            "A ``source`` or ``timeout_ms`` left ``None`` on a write reads back as the value the"
            " device holds",
        ),
        (
            ReachabilityProbe.set_probe,
            "A family that replaces a probe by delete-and-re-create, or stops it to change it,"
            " records, in a ``lossy:`` line",
        ),
        (
            ReachabilityProbe.list_probes,
            "A probe that waits for its start time or its trigger is listed with ``enabled=True``"
            " and its schedule. A schedule ``ProbeSchedule`` cannot state makes the read raise the"
            " no-acknowledgement error, naming the probe (``get_probe`` likewise): a start after a"
            " delay, a start at a random moment, an end given as a time or as a delay, and any"
            " other form of start or end the driver does not recognise. It is never read as the"
            " nearest value.",
        ),
        (
            StaticRoute,
            "On a write the probe must exist: the field does not create it. The device may delete"
            " the probe later (``ProbeSchedule.age_out_s``), and so may a caller"
            " (``ReachabilityProbe.remove_probe``).",
        ),
        (StaticRoute, "it never reports ``None`` for a binding the device holds"),
        (
            StaticRoutes.list_static_routes,
            "a next hop in another routing instance. So does an entry bound to a deleted probe"
            " whose name can no longer be read (``StaticRoute.probe``).",
        ),
    ],
)
def test_p1_docstrings(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)


def test_p1_the_module_names_the_schedule() -> None:
    module = _doc(importlib.import_module("testprotocols.reachability_probe"))
    assert "with its schedule, keyed by name, and the probe's current verdict" in module
    assert "Out of scope: what starts a probe that waits for a trigger," in module


@pytest.mark.parametrize("owner", [ProbeVerdict, ProbeState, ReachabilityProbe.get_probe_state])
def test_p1_a_probe_that_does_not_run_may_be_waiting(owner: object) -> None:
    doc = _doc(owner)
    assert "does not run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``)" in doc
    assert "does not run (``ProbeConfig.enabled``)" not in doc


def test_p1_the_stopgap_is_gone() -> None:
    for owner in (ProbeConfig, ReachabilityProbe.set_probe, ReachabilityProbe.list_probes):
        doc = _doc(owner)
        assert 'a trigger other than "now"' not in doc
        assert "It sets no start time or trigger" not in doc
    assert "The probe must exist: the field" not in _doc(StaticRoute)
    gaps = " ".join((ROOT / "packages/testprotocols/GAPS.md").read_text("utf-8").split())
    assert 'a probe whose start is not "now" raises' not in gaps
    assert "## 2026-12-26 — `ReachabilityProbe`: the start and end forms a schedule cannot" in gaps


# --- P2: one run ---


def test_p2_interval_none_is_one_run() -> None:
    (interval,) = [f for f in _fields(ProbeConfig) if f[0] == "interval_s"]
    assert interval == ("interval_s", "int | None", 60)
    assert ProbeConfig("a", "192.0.2.1", interval_s=None).interval_s is None
    doc = _doc(ProbeConfig)
    assert (
        "*interval_s* is the time between probe runs; ``None`` means that the probe runs once each"
        " time it is started."
    ) in doc
    assert "an *interval_s* below 1" in doc


def test_p2_what_the_state_read_reports() -> None:
    assert (
        "For a probe that runs once (``ProbeConfig.interval_s`` is ``None``), the verdict and the"
        " figures are those of its latest run, and nothing replaces them until the probe is started"
        " again. The verdict is ``NO_RESULT`` before the first run ends, and also afterwards where"
        " the device reports no result of it. The driver keeps no result of its own."
    ) in _doc(ReachabilityProbe.get_probe_state)


# --- Fix round 1 of the review: the sentences no test held ---


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        (
            StaticRoute,
            "The read then reports the name where the route's configuration still holds it.",
        ),
        (
            ProbeConfig,
            "A delay after the probe or the device starts is not a start time: it is not reported,"
            " and a write keeps it as held.",
        ),
        (
            ProbeSchedule,
            "After that deletion the probe is an unknown name, also where a static route follows"
            " it;",
        ),
        (ProbeSchedule, "*start_date* belongs to ``AT_TIME`` too;"),
    ],
)
def test_fix_round_1_sentences(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)
