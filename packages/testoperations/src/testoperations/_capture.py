"""Private capture-composition primitives for the capture-analysis family.

The family's shared mechanic, factored once: a shared observation window
(every capture started before any stops — what lets a multi-vantage caller
read presence-here/absence-there as one fact; a single vantage is the N=1
case of the same bracket) and the per-filter field read over a finished
capture file. Public operations (``path_placement``,
``marking_observation``) compose these; tshark field tokens and display
filters never appear in a public signature.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass

from testprotocols.pcap_capture import PcapCapture

from testoperations._renamed import read_session, start_session, stop_capture_of


@dataclass(frozen=True)
class CaptureSpec:
    """One capture of a shared window: start *pcap* on *interface*, into *capture_file*."""

    pcap: PcapCapture
    interface: str
    capture_file: str


@dataclass(frozen=True)
class FieldRead:
    """One tshark read of a finished capture: *display_filter* selects the frames,
    *fields* names the fields to print."""

    display_filter: str
    fields: tuple[str, ...]


def capture_shared_window(
    captures: Sequence[CaptureSpec],
    window_s: float,
) -> None:
    """Capture every :class:`CaptureSpec` for ONE shared window.

    All starts precede the wait and all stops follow it — no capture stops
    before another starts, so every file describes the same observation
    window. Every started capture is stopped on every exit: a start that
    raises stops the captures started before it, an interrupted wait stops
    them all, and every stop is attempted even when one raises, a
    ``KeyboardInterrupt`` or other ``BaseException`` included (an interrupt
    during the stops ends the stop it interrupts, not the ones after it).

    One error is raised after the stops, and every other error rides on it as
    a note (``add_note``). It is the first in order — the failed start or the
    interrupted wait, then the stops in start order — except that an error
    that is not an ``Exception`` (a ``KeyboardInterrupt``, a ``SystemExit``)
    outranks an ordinary one, so a stop interrupted after a failed start
    raises the interrupt from the start error (its ``__cause__``), which is
    then not also a note.
    """
    started: list[tuple[PcapCapture, str]] = []
    try:
        for spec in captures:
            started.append((spec.pcap, start_session(spec.pcap, spec.interface, spec.capture_file)))
        time.sleep(window_s)
    except BaseException as exc:
        raised = _first_error([exc, *_stop_all(started)], cause=exc)
        if raised is exc:
            raise
        raise raised from exc
    errors = _stop_all(started)
    if errors:
        raise _first_error(errors)


def _stop_all(started: Sequence[tuple[PcapCapture, str]]) -> list[BaseException]:
    """Stop every capture in *started*, attempting each; return the stop errors in order."""
    errors: list[BaseException] = []
    for pcap, process_id in started:
        try:
            stop_capture_of(pcap)(process_id)
        except BaseException as exc:  # every stop is attempted; the caller raises one
            errors.append(exc)
    return errors


def _first_error(
    errors: Sequence[BaseException], *, cause: BaseException | None = None
) -> BaseException:
    """The error to raise from *errors* (in order, at least one): the first that is not an
    ``Exception``, else the first; every other error is added to it as a note, except
    *cause*, which the caller raises it from."""
    raised = next((error for error in errors if not isinstance(error, Exception)), errors[0])
    for error in errors:
        if error is not raised and error is not cause:
            raised.add_note(f"the shared capture window also raised: {error!r}")
    return raised


def read_fields(
    pcap: PcapCapture,
    capture_file: str,
    reads: Sequence[FieldRead],
    remove_on_last: bool = True,
) -> list[list[str]]:
    """One tshark read of *capture_file* per :class:`FieldRead`.

    Returns the non-empty output lines per read, in order; the capture file
    is removed on the last read (the finished window has been fully
    consumed). Filter and field syntax stay the operations' private
    concern — callers of the public API never see them.
    """
    outputs: list[list[str]] = []
    for index, read in enumerate(reads):
        last = index == len(reads) - 1
        out = read_session(
            pcap,
            capture_file,
            display_filter=read.display_filter,
            fields=read.fields,
            rm_pcap=remove_on_last and last,
        )
        outputs.append([line for line in out.splitlines() if line.strip()])
    return outputs
