"""Packet capture operations — context manager wrapping a capture's lifecycle.

Receives a resolved ``pcap`` template instance from the caller.
"""

from __future__ import annotations

import warnings
from collections.abc import Generator, Sequence
from contextlib import contextmanager

from testprotocols.models import CaptureFilter
from testprotocols.pcap_capture import PcapCapture

from testoperations._renamed import read_session, start_session, stop_capture_of


@contextmanager
def tcpdump(
    pcap_capture: PcapCapture,
    fname: str,
    interface: str,
    filters: str | None = None,
    *,
    capture_filter: CaptureFilter | None = None,
    duration_s: int | None = None,
) -> Generator[None, None, None]:
    """Context manager that starts a capture into *fname* on *interface* and stops it on exit.

    *capture_filter* is what the capture keeps (``None``: every packet). The operation calls
    ``start_capture`` / ``stop_capture`` when the driver has them and the released
    ``start_tcpdump`` / ``stop_tcpdump`` otherwise; *capture_filter* needs ``start_capture``
    (``ValueError`` without it). The stop uses the session id the start returned.

    *duration_s* is the time after which the device ends the capture by itself, passed on to
    ``start_capture``; a family whose capture always ends by itself needs one. ``None``: the
    operation states none. A driver whose ``start_capture`` does not take it, or that has only the
    released names, raises ``ValueError`` where one is given, and so does a call that also passes
    *filters*.

    Deprecated: *filters*, a BPF expression; use *capture_filter*. A call that passes it warns
    (``DeprecationWarning``) and starts the capture through ``start_tcpdump``; passing both
    raises ``ValueError``. Removal not before the first release 6 months after the release
    that deprecates it.
    """
    if filters:
        warnings.warn(
            "tcpdump(filters) is deprecated; pass capture_filter", DeprecationWarning, stacklevel=3
        )
    session = start_session(
        pcap_capture,
        interface,
        fname,
        capture_filter=capture_filter,
        bpf=filters,
        duration_s=duration_s,
    )
    try:
        yield
    finally:
        stop_capture_of(pcap_capture)(session)


def read_tcpdump(
    pcap_capture: PcapCapture,
    fname: str,
    opts: str = "",
    rm_pcap: bool = True,
    *,
    display_filter: str | None = None,
    fields: Sequence[str] = (),
) -> str:
    """Read the capture file *fname* through the harness's decoder.

    *display_filter* narrows the packets read and *fields* selects what is printed (one line
    per packet, one tab-separated column per field). The operation calls ``read_capture`` when
    the driver has it and the released ``tshark_read_pcap`` otherwise. If *rm_pcap* is True the
    file is removed after reading.

    Deprecated: *opts*, raw decoder arguments; use *display_filter* and *fields*. A call that
    passes it warns (``DeprecationWarning``) and reads through ``tshark_read_pcap``, the
    structured options first. Removal not before the first release 6 months after the release
    that deprecates it.
    """
    if opts:
        warnings.warn(
            "read_tcpdump(opts) is deprecated; pass display_filter and fields",
            DeprecationWarning,
            stacklevel=2,
        )
    return read_session(
        pcap_capture,
        fname,
        display_filter=display_filter,
        fields=fields,
        opts=opts,
        rm_pcap=rm_pcap,
    )
