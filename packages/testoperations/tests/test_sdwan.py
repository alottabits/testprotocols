"""Tests for testoperations.sdwan module."""

from __future__ import annotations

import dataclasses
import inspect
import typing
import warnings
from collections.abc import Iterator
from unittest.mock import MagicMock, call

import pytest
import testoperations.sdwan as sdwan
from testoperations.sdwan import CarryingUplinks, carrying_uplinks, measure_failover_convergence
from testprotocols.models import UplinkState, UplinkStatus
from testprotocols.models.impairment import Blackout

_RELEASED_WARNING = r"measure_failover_convergence\(router\) is deprecated"

# A driver with only the released member names (no ``inject_event``).
_OLD_NAMES = ["inject_transient"]

# ---------------------------------------------------------------------------
# measure_failover_convergence
# ---------------------------------------------------------------------------


class TestMeasureFailoverConvergence:
    def test_calls_inject_transient_on_netem(self) -> None:
        netem = MagicMock(spec=_OLD_NAMES)
        router = MagicMock()
        # First call returns original wan, subsequent calls return new wan
        router.get_active_wan_interface.side_effect = ["wan0", "wan0", "wan1"]

        with pytest.warns(DeprecationWarning, match=_RELEASED_WARNING):
            result = measure_failover_convergence(netem, router, "wan0", timeout_ms=3000)

        netem.inject_transient.assert_called_once_with("blackout", 3000)
        assert isinstance(result, (int, float))

    def test_returns_elapsed_ms(self) -> None:
        netem = MagicMock(spec=_OLD_NAMES)
        router = MagicMock()
        router.get_active_wan_interface.side_effect = ["wan0", "wan1"]

        with pytest.warns(DeprecationWarning, match=_RELEASED_WARNING):
            result = measure_failover_convergence(netem, router, "wan0", timeout_ms=1000)
        assert result >= 0


# ---------------------------------------------------------------------------
# addendum P6: carrying_uplinks; measure_failover_convergence with uplinks=
# (docs/proposals/2026-12-07-unambiguous-members-addendum.md)
# ---------------------------------------------------------------------------


_NEW_NETEM = ["inject_event"]
_MAX_READS = 10_000


def _status(name: str, carrying: bool | None) -> UplinkStatus:
    return UplinkStatus(name, UplinkState.UP, carrying_traffic=carrying)


class _Uplinks:
    """A ``WanUplinks`` whose successive reads are given; the last one repeats."""

    def __init__(self, *reads: list[UplinkStatus], clock: _Clock | None = None) -> None:
        self._reads = list(reads)
        self.calls = 0
        self._clock = clock

    def get_uplinks(self) -> list[UplinkStatus]:
        self.calls += 1
        if self.calls > _MAX_READS:  # a wait that never ends fails here instead of hanging
            raise AssertionError(f"more than {_MAX_READS} reads: the wait does not end")
        if self._clock is not None:
            self._clock.now += 0.01  # a read takes 10 ms
        return self._reads[min(self.calls, len(self._reads)) - 1]

    def get_uplink(self, name: str) -> UplinkStatus:
        raise KeyError(name)


class _Clock:
    """``time.monotonic`` and ``time.sleep`` on a fake clock, in seconds."""

    def __init__(self) -> None:
        self.now = 100.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Clock]:
    fake = _Clock()
    monkeypatch.setattr(sdwan, "time", fake)
    yield fake


_BOTH = [_status("wan1", True), _status("wan2", False)]
_SWITCHED = [_status("wan1", False), _status("wan2", True)]


def test_carrying_uplinks_partitions_the_role_in_read_order() -> None:
    read = [
        _status("wan3", None),
        _status("wan1", True),
        _status("wan4", False),
        _status("wan2", True),
        _status("lte1", None),
    ]
    result = carrying_uplinks(_Uplinks(read))
    assert result == CarryingUplinks(
        carrying=("wan1", "wan2"), not_carrying=("wan4",), role_unknown=("wan3", "lte1")
    )
    assert dataclasses.fields(CarryingUplinks)[0].name == "carrying"
    assert [(f.name, str(f.type)) for f in dataclasses.fields(CarryingUplinks)] == [
        ("carrying", "tuple[str, ...]"),
        ("not_carrying", "tuple[str, ...]"),
        ("role_unknown", "tuple[str, ...]"),
    ]
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.carrying = ()  # type: ignore[misc]  # frozen: the assignment under test
    assert carrying_uplinks(_Uplinks([])) == CarryingUplinks((), (), ())


def test_the_new_form_waits_for_another_carrying_uplink(clock: _Clock) -> None:
    netem = MagicMock(spec=_NEW_NETEM)

    def _inject(*_: object) -> None:
        clock.now += 5.0  # the elapsed time counts from the injection call's return

    netem.inject_event.side_effect = _inject
    uplinks = _Uplinks(
        _BOTH,
        [_status("wan1", None), _status("wan2", True)],  # role_unknown never ends the wait
        [_status("wan1", False), _status("wan2", False)],  # no other uplink carries yet
        _SWITCHED,
        clock=clock,
    )
    elapsed = measure_failover_convergence(
        netem, impaired_wan="wan1", uplinks=uplinks, deadline_ms=10_000, timeout_ms=2000
    )
    assert uplinks.calls == 4
    # four reads of 10 ms and three sleeps of 50 ms after the injection returned
    assert abs(elapsed - (4 * 10 + 3 * 50)) < 1e-6
    netem.inject_event.assert_called_once_with(Blackout(), 2000)


def test_the_new_form_raises_at_the_deadline_naming_the_last_read(clock: _Clock) -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    unknown = [_status("wan1", None), _status("wan2", None)]  # a family with no role
    uplinks = _Uplinks(_BOTH, unknown, clock=clock)
    with pytest.raises(TimeoutError) as raised:
        measure_failover_convergence(netem, impaired_wan="wan1", uplinks=uplinks, deadline_ms=300)
    message = str(raised.value)
    assert "'wan1'" in message
    assert "deadline_ms=300" in message
    assert repr(CarryingUplinks((), (), ("wan1", "wan2"))) in message
    # the wait stopped at the deadline: no read returned after it but the one that found it passed
    assert clock.now - 100.0 <= 0.300 + 0.010 + 1e-9
    # nothing to undo: the one injection is the only call on the controller
    assert netem.method_calls == [call.inject_event(Blackout(), 3000)]


def test_a_read_that_returns_after_the_deadline_does_not_end_the_wait(clock: _Clock) -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    uplinks = _Uplinks(_BOTH, _SWITCHED, clock=clock)
    with pytest.raises(TimeoutError):
        # the second read returns at 10 + 50 + 10 = 70 ms, after a 60 ms deadline
        measure_failover_convergence(netem, impaired_wan="wan1", uplinks=uplinks, deadline_ms=60)


def test_an_exception_from_a_read_propagates_with_nothing_to_undo(clock: _Clock) -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    uplinks = MagicMock()
    uplinks.get_uplinks.side_effect = [_BOTH, RuntimeError("read failed")]
    with pytest.raises(RuntimeError, match="read failed"):
        measure_failover_convergence(netem, impaired_wan="wan1", uplinks=uplinks, deadline_ms=1000)
    assert netem.method_calls == [call.inject_event(Blackout(), 3000)]


def test_the_released_form_ends_its_wait_on_a_none_read() -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    router = MagicMock()
    router.get_active_wan_interface.side_effect = ["wan0", None]
    with pytest.warns(DeprecationWarning, match=_RELEASED_WARNING):
        assert measure_failover_convergence(netem, router, "wan0") >= 0
    assert router.get_active_wan_interface.call_count == 2


class NotSupportedError(Exception):
    """The driver's own refusal class: ``testprotocols`` defines none (``GAPS.md``,
    2026-12-02), so a driver raises its own, or its framework's, under this name."""


def test_the_released_form_raises_the_members_refusal() -> None:

    netem = MagicMock(spec=_NEW_NETEM)
    router = MagicMock()
    router.get_active_wan_interface.side_effect = NotSupportedError("wan1, wan2 carry traffic")
    with pytest.raises(NotSupportedError), pytest.warns(DeprecationWarning):
        measure_failover_convergence(netem, router, "wan0")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"router": MagicMock(), "impaired_wan": "wan1", "uplinks": _Uplinks(_BOTH)},
        {
            "router": MagicMock(),
            "impaired_wan": "wan1",
            "uplinks": _Uplinks(_BOTH),
            "deadline_ms": 100,
        },
        {"router": MagicMock(), "impaired_wan": "wan1", "deadline_ms": 100},
        {"router": MagicMock()},
        {"impaired_wan": "wan1", "uplinks": _Uplinks(_BOTH)},
        {"impaired_wan": "wan1", "deadline_ms": 100},
        {"uplinks": _Uplinks(_BOTH), "deadline_ms": 100},
        {"impaired_wan": "wan1"},
        {},
    ],
)
def test_a_call_in_neither_form_is_a_value_error(kwargs: dict[str, object]) -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    call_any: typing.Any = measure_failover_convergence
    with pytest.raises(ValueError, match="measure_failover_convergence"):
        call_any(netem, **kwargs)
    assert netem.method_calls == []  # refused before the injection


def test_the_two_forms_are_declared_by_overloads() -> None:
    released, new = typing.get_overloads(measure_failover_convergence)
    released_sig, new_sig = inspect.signature(released), inspect.signature(new)
    assert [(p.name, p.kind.name, p.default) for p in released_sig.parameters.values()] == [
        ("netem_controller", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("router", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("impaired_wan", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("timeout_ms", "POSITIONAL_OR_KEYWORD", 3000),
    ]
    assert [(p.name, p.kind.name, p.default) for p in new_sig.parameters.values()] == [
        ("netem_controller", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("impaired_wan", "KEYWORD_ONLY", inspect.Parameter.empty),
        ("uplinks", "KEYWORD_ONLY", inspect.Parameter.empty),
        ("deadline_ms", "KEYWORD_ONLY", inspect.Parameter.empty),
        ("timeout_ms", "KEYWORD_ONLY", 3000),
    ]
    implementation = inspect.signature(measure_failover_convergence)
    assert implementation.parameters["router"].default is None
    assert implementation.parameters["impaired_wan"].default is None


def test_the_operation_texts_state_the_wait_and_the_forms() -> None:
    doc = " ".join((inspect.getdoc(measure_failover_convergence) or "").split())
    for fragment in (
        "waits until *impaired_wan* is in ``not_carrying`` and another uplink is in ``carrying``",
        "An uplink in ``role_unknown`` never ends the wait",
        "raises ``TimeoutError`` naming *impaired_wan*, *deadline_ms* and the last"
        " ``CarryingUplinks`` it read",
        "count from the injection call's return",
        "leaves nothing to undo on any exit",
        "``ValueError`` otherwise",
        'a ``None`` read, "no uplink carries traffic", ends its wait',
        "measures to the first read in which *impaired_wan* is not the one carrying uplink",
        "Deprecated: the released form, with *router*",
        "A call in the released form warns (``DeprecationWarning``, at the caller's line)",
    ):
        assert fragment in doc, fragment
    partition = " ".join((inspect.getdoc(carrying_uplinks) or "").split())
    assert "never counted as carrying and never as not carrying" in partition
    assert "asserts nothing" in partition


def test_the_wait_ends_at_the_deadline_when_reads_take_no_time(clock: _Clock) -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    with pytest.raises(TimeoutError):
        measure_failover_convergence(
            netem, impaired_wan="wan1", uplinks=_Uplinks(_BOTH), deadline_ms=100
        )
    assert 0.100 - 1e-9 <= clock.now - 100.0 <= 0.101 + 1e-9


def test_the_released_form_warns_at_the_callers_line() -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    router = MagicMock()
    router.get_active_wan_interface.side_effect = ["wan1"]
    with pytest.warns(DeprecationWarning, match=_RELEASED_WARNING) as caught:
        measure_failover_convergence(netem, router, "wan0")
    (warning,) = caught
    assert warning.filename == __file__
    assert "pass impaired_wan=, uplinks= and deadline_ms= by keyword and drop router" in str(
        warning.message
    )


def test_the_new_form_does_not_warn(clock: _Clock) -> None:
    netem = MagicMock(spec=_NEW_NETEM)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        measure_failover_convergence(
            netem, impaired_wan="wan1", uplinks=_Uplinks(_SWITCHED), deadline_ms=100
        )


def test_a_call_in_neither_form_warns_nothing() -> None:
    call_any: typing.Any = measure_failover_convergence
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(ValueError):
            call_any(MagicMock(spec=_NEW_NETEM), MagicMock(), "wan1", deadline_ms=100)
