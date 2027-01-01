"""Resolve a driver member across a deprecated rename.

A published operation keeps working through a rename's deprecation period
(CONTRIBUTING.md, "Versioning"): it calls the member's new name when the
driver has it and falls back to the old name otherwise, so a driver that has
not migrated yet still works and a migrated driver never reaches its own
deprecated alias. The fallback is removed in the release that removes the
old name.

Each accessor casts the member to a callable Protocol of the contract's exact
shape; ``tests/test_renamed_accessor_conformance.py`` checks those shapes
against the contracts with the type checkers.
"""

from __future__ import annotations

import inspect
from collections.abc import Sequence
from typing import Protocol, cast

from testprotocols.models import (
    CaptureFilter,
    IperfProcess,
    IpFamily,
    TransientEvent,
)

from testoperations._compat import parse_window_size


class _Member(Protocol):
    """A driver member, called with whatever arguments its released signature takes."""

    def __call__(self, *args: object, **kwargs: object) -> object: ...


def _callable_member(driver: object, name: str) -> _Member:
    member: object = getattr(driver, name)
    if not callable(member):
        raise TypeError(f"{type(driver).__name__}.{name} is not callable")
    return member


def _new_member(driver: object, name: str) -> _Member | None:
    """*driver*'s *name* member when it has one, else ``None``."""
    if getattr(driver, name, None) is None:
        return None
    return _callable_member(driver, name)


# --- IperfClient / IperfServer: start_traffic_* -> start_*_session --------------------


class StartSenderSession(Protocol):
    """``IperfClient.start_sender_session``: the new name's shape."""

    def __call__(
        self,
        host: str,
        traffic_port: int,
        *,
        bandwidth: int | None = ...,
        bind_to_ip: str | None = ...,
        ip_version: IpFamily | None = ...,
        udp_protocol: bool = ...,
        time: int = ...,
        client_port: int | None = ...,
        udp_only: bool | None = ...,
        reverse: bool = ...,
        omit_s: int | None = ...,
        json_output: bool = ...,
        window_bytes: int | None = ...,
        parallel: int | None = ...,
        datagram_bytes: int | None = ...,
        report_interval_s: int | None = ...,
    ) -> IperfProcess: ...


class StartTrafficSender(Protocol):
    """``IperfClient.start_traffic_sender``: the old name, with the keywords operations pass."""

    def __call__(
        self,
        host: str,
        traffic_port: int,
        bandwidth: int | None = ...,
        bind_to_ip: str | None = ...,
        ip_version: IpFamily | int | None = ...,
        udp_protocol: bool = ...,
        time: int = ...,
        client_port: int | None = ...,
        udp_only: bool | None = ...,
        reverse: bool = ...,
        omit_s: int | None = ...,
        json_output: bool = ...,
        window: str | None = ...,
        parallel: int | None = ...,
        datagram_bytes: int | None = ...,
        report_interval_s: int | None = ...,
    ) -> tuple[int, str]: ...


class StartReceiverSession(Protocol):
    """``IperfServer.start_receiver_session``: the new name's shape."""

    def __call__(
        self,
        traffic_port: int,
        *,
        bind_to_ip: str | None = ...,
        ip_version: IpFamily | None = ...,
        udp_only: bool | None = ...,
    ) -> IperfProcess: ...


class StartTrafficReceiver(Protocol):
    """``IperfServer.start_traffic_receiver``: the old name, with its released signature."""

    def __call__(
        self,
        traffic_port: int,
        bind_to_ip: str | None = ...,
        ip_version: IpFamily | int | None = ...,
        udp_only: bool | None = ...,
    ) -> tuple[int, str]: ...


def start_sender_session_of(driver: object) -> StartSenderSession | None:
    """Return a driver's ``start_sender_session`` (the new name), or ``None`` without it."""
    member = _new_member(driver, "start_sender_session")
    # The callable is checked; its shape is the IperfClient contract's.
    return None if member is None else cast(StartSenderSession, member)


def start_traffic_sender_of(driver: object) -> StartTrafficSender:
    """Return a driver's ``start_traffic_sender`` (the old name, its released signature)."""
    return cast(StartTrafficSender, _callable_member(driver, "start_traffic_sender"))


def start_receiver_session_of(driver: object) -> StartReceiverSession | None:
    """Return a driver's ``start_receiver_session`` (the new name), or ``None`` without it."""
    member = _new_member(driver, "start_receiver_session")
    return None if member is None else cast(StartReceiverSession, member)


def start_traffic_receiver_of(driver: object) -> StartTrafficReceiver:
    """Return a driver's ``start_traffic_receiver`` (the old name, its released signature)."""
    return cast(StartTrafficReceiver, _callable_member(driver, "start_traffic_receiver"))


def start_sender_session(
    driver: object,
    host: str,
    traffic_port: int,
    *,
    bandwidth: int | None = None,
    time: int = 10,
    reverse: bool = False,
    omit_s: int | None = None,
    json_output: bool = False,
    window: str | None = None,
    parallel: int | None = None,
) -> IperfProcess:
    """Start an iperf sender on *driver* with the names it has; return the process.

    A driver with ``start_sender_session`` gets the window as ``window_bytes`` (the size text
    *window*, ``"8M"``, parsed with ``parse_window_size``: malformed text raises
    ``ValueError`` before anything starts). A driver with only ``start_traffic_sender`` gets
    exactly the released call, *window* as given.
    """
    start = start_sender_session_of(driver)
    if start is not None:
        window_bytes = None if window is None else parse_window_size(window)
        return start(
            host,
            traffic_port,
            bandwidth=bandwidth,
            time=time,
            reverse=reverse,
            omit_s=omit_s,
            json_output=json_output,
            window_bytes=window_bytes,
            parallel=parallel,
        )
    pid, log_file = start_traffic_sender_of(driver)(
        host,
        traffic_port,
        bandwidth=bandwidth,
        time=time,
        reverse=reverse,
        omit_s=omit_s,
        json_output=json_output,
        window=window,
        parallel=parallel,
    )
    return IperfProcess(pid, log_file)


def start_receiver_session(driver: object, traffic_port: int) -> IperfProcess:
    """Start an iperf receiver on *driver* with the name it has; return the process."""
    start = start_receiver_session_of(driver)
    if start is not None:
        return start(traffic_port)
    pid, log_file = start_traffic_receiver_of(driver)(traffic_port)
    return IperfProcess(pid, log_file)


# --- NetemController: inject_transient -> inject_event --------------------------------


class InjectEvent(Protocol):
    """``NetemController.inject_event``: the new name's shape."""

    def __call__(self, event: TransientEvent, duration_ms: int) -> None: ...


class InjectTransient(Protocol):
    """``NetemController.inject_transient``: the old name, with its released signature."""

    def __call__(self, event: str, duration_ms: int, **kwargs: float | int) -> None: ...


def inject_event_of(driver: object) -> InjectEvent | None:
    """Return a driver's ``inject_event`` (the new name), or ``None`` without it."""
    member = _new_member(driver, "inject_event")
    return None if member is None else cast(InjectEvent, member)


def inject_transient_of(driver: object) -> InjectTransient:
    """Return a driver's ``inject_transient`` (the old name, its released signature)."""
    return cast(InjectTransient, _callable_member(driver, "inject_transient"))


def inject(
    driver: object,
    event: TransientEvent,
    duration_ms: int,
    released_kwargs: dict[str, float | int],
) -> None:
    """Inject *event* on *driver* with the name it has.

    A driver with ``inject_event`` gets the typed event. A driver with only
    ``inject_transient`` gets exactly the call the operation made before the rename:
    ``event.event_name`` and the operation's own *released_kwargs*.
    """
    inject_new = inject_event_of(driver)
    if inject_new is not None:
        inject_new(event, duration_ms)
        return
    inject_transient_of(driver)(event.event_name, duration_ms, **released_kwargs)


# --- PcapCapture: start_tcpdump / stop_tcpdump / tshark_read_pcap -> start_capture / ... ---


class StartCapture(Protocol):
    """``PcapCapture.start_capture``: the new name's shape."""

    def __call__(
        self,
        interface: str,
        output_file: str = ...,
        capture_filter: CaptureFilter | None = ...,
        *,
        duration_s: int | None = ...,
    ) -> str: ...


class StartTcpdump(Protocol):
    """``PcapCapture.start_tcpdump``: the old name, with the arguments the operations pass."""

    def __call__(
        self,
        interface: str,
        port: str | None,
        output_file: str = ...,
        *,
        additional_filters: str | None = ...,
    ) -> str: ...


class StopCapture(Protocol):
    """``PcapCapture.stop_capture`` and ``stop_tcpdump``: one shape under both names."""

    def __call__(self, process_id: str) -> None: ...


class ReadCapture(Protocol):
    """``PcapCapture.read_capture``: the new name's shape."""

    def __call__(
        self,
        fname: str,
        *,
        display_filter: str | None = ...,
        fields: Sequence[str] = ...,
        timeout: int = ...,
        rm_pcap: bool = ...,
    ) -> str: ...


class TsharkReadPcap(Protocol):
    """``PcapCapture.tshark_read_pcap``: the old name, with its released signature."""

    def __call__(
        self, fname: str, additional_args: str | None = ..., timeout: int = ..., rm_pcap: bool = ...
    ) -> str: ...


def start_capture_of(driver: object) -> StartCapture | None:
    """A driver's ``start_capture`` (the new name), or ``None`` without it."""
    member = _new_member(driver, "start_capture")
    return None if member is None else cast(StartCapture, member)


def start_tcpdump_of(driver: object) -> StartTcpdump:
    """A driver's ``start_tcpdump`` (the old name)."""
    return cast(StartTcpdump, _callable_member(driver, "start_tcpdump"))


def stop_capture_of(driver: object) -> StopCapture:
    """A driver's ``stop_capture``, or ``stop_tcpdump`` without it."""
    member = _new_member(driver, "stop_capture")
    return cast(StopCapture, _callable_member(driver, "stop_tcpdump") if member is None else member)


def read_capture_of(driver: object) -> ReadCapture | None:
    """A driver's ``read_capture`` (the new name), or ``None`` without it."""
    member = _new_member(driver, "read_capture")
    return None if member is None else cast(ReadCapture, member)


def tshark_read_pcap_of(driver: object) -> TsharkReadPcap:
    """A driver's ``tshark_read_pcap`` (the old name, its released signature)."""
    return cast(TsharkReadPcap, _callable_member(driver, "tshark_read_pcap"))


def _takes_duration(start: StartCapture) -> bool:
    """Whether a driver's ``start_capture`` takes *duration_s*; ``True`` where its signature
    cannot be read."""
    try:
        parameters = inspect.signature(start).parameters
    except (TypeError, ValueError):
        return True
    return "duration_s" in parameters or any(
        p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values()
    )


def start_session(
    driver: object,
    interface: str,
    output_file: str,
    *,
    capture_filter: CaptureFilter | None = None,
    bpf: str | None = None,
    duration_s: int | None = None,
) -> str:
    """Start a capture on *driver* and return the session id to stop.

    A driver with ``start_capture`` gets *capture_filter*. A BPF expression (*bpf*, the
    deprecated form) goes to the released ``start_tcpdump``, which every driver keeps until its
    removal. A *capture_filter* for a driver without ``start_capture``, or both forms, raise
    ``ValueError`` before anything starts.

    *duration_s* is passed on only where it is given, so a driver whose ``start_capture`` does not
    know it keeps working without one. Given to a driver that cannot take it, or beside *bpf*, it
    raises ``ValueError`` before anything starts.
    """
    if capture_filter is not None and bpf:
        raise ValueError("pass capture_filter or the deprecated BPF filters, not both")
    if duration_s is not None and bpf:
        raise ValueError("pass duration_s with capture_filter, not with the deprecated BPF filters")
    start = start_capture_of(driver)
    if start is not None and not bpf:
        if duration_s is None:
            return start(interface, output_file=output_file, capture_filter=capture_filter)
        if not _takes_duration(start):
            raise ValueError(f"{type(driver).__name__}.start_capture takes no duration_s")
        return start(
            interface,
            output_file=output_file,
            capture_filter=capture_filter,
            duration_s=duration_s,
        )
    if duration_s is not None:
        raise ValueError(f"{type(driver).__name__} has no start_capture: duration_s needs it")
    if capture_filter is not None:
        raise ValueError(f"{type(driver).__name__} has no start_capture: capture_filter needs it")
    return start_tcpdump_of(driver)(
        interface, None, output_file=output_file, additional_filters=bpf or ""
    )


def legacy_decoder_args(display_filter: str | None, fields: Sequence[str]) -> str:
    """The structured decode options as the released ``tshark_read_pcap`` argument text; the
    *fields* contract (each field at its first occurrence, tab-separated) is pinned with
    ``-E occurrence=f -E separator=/t``.

    The released helpers splice the argument text into a tshark command line that a POSIX
    shell reads, so *display_filter* goes inside single quotes, each ``'`` in it written
    ``'\\''``: the shell (interactive or not) and a POSIX ``shlex`` split read it back as the
    filter, with nothing expanded (``"``, ``\\``, ``$``, a backtick and ``!`` included)."""
    parts: list[str] = []
    if display_filter is not None:
        quoted = display_filter.replace("'", "'\\''")
        parts.append(f"-Y '{quoted}'")
    if fields:
        parts.append("-T fields " + " ".join(f"-e {name}" for name in fields))
        parts.append("-E occurrence=f -E separator=/t")
    return " ".join(parts)


def read_session(
    driver: object,
    fname: str,
    *,
    display_filter: str | None = None,
    fields: Sequence[str] = (),
    opts: str = "",
    rm_pcap: bool = False,
) -> str:
    """Read *fname* through *driver*: ``read_capture`` with the structured options when the
    driver has it and no raw decoder arguments (*opts*, the deprecated form) are given, else
    the released ``tshark_read_pcap`` with the options as argument text, *opts* last."""
    read = read_capture_of(driver)
    if read is not None and not opts:
        return read(fname, display_filter=display_filter, fields=fields, rm_pcap=rm_pcap)
    args = " ".join(a for a in (legacy_decoder_args(display_filter, fields), opts) if a)
    return tshark_read_pcap_of(driver)(fname, additional_args=args, rm_pcap=rm_pcap)
