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
    window. The stops run in a ``finally`` so an interrupted wait still
    releases every started capture.
    """
    started: list[tuple[PcapCapture, str]] = []
    for spec in captures:
        started.append((spec.pcap, start_session(spec.pcap, spec.interface, spec.capture_file)))
    try:
        time.sleep(window_s)
    finally:
        for pcap, process_id in started:
            stop_capture_of(pcap)(process_id)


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
