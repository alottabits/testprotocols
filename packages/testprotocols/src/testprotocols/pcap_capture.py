"""Packet capture template.

Defines the abstract contract for capturing a device's own traffic to a
file and reading it back: start and stop a capture session, then read the
capture through the harness's packet decoder. The file reaches the harness
pulled from the device or pushed by it to a harness-side file server; that is
a driver concern.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.capture import CaptureFilter


@runtime_checkable
class PcapCapture(Protocol):
    """Abstract contract for packet capture operations."""

    def start_capture(
        self,
        interface: str,
        output_file: str = "pkt_capture.pcap",
        capture_filter: CaptureFilter | None = None,
        *,
        duration_s: int | None = None,
    ) -> str:
        """Start a capture on *interface* into *output_file* and return the session
        identifier. *capture_filter* is what the capture keeps (``None``: every packet); the
        driver lowers it to the device's own capture filter and refuses, per value and before
        any device I/O, a field the device cannot express.

        *output_file* is a place the test run can read. A family or test bed without one refuses it
        per value. A copy the driver made on the device for the transfer is removed by the driver. A
        filter that the family can only hold for one address family is refused per value unless the
        filter names that family, by an address or by its protocol.

        *duration_s* is the time after which the device ends the capture by itself. ``None``: no
        time limit; the capture runs until ``stop_capture``. Below 1 is a ``ValueError``. A family
        whose capture always ends by itself refuses ``None`` per value, naming the range it takes. A
        family whose capture has no time limit refuses a value per value: the driver never ends the
        capture in the device's place. A limit in packets that the family applies is named in the
        driver's docstring. ``stop_capture`` is accepted after the capture has ended by itself and
        gives the same file.
        """
        ...

    def stop_capture(self, process_id: str) -> None:
        """Stop the capture session identified by *process_id*.

        Session ids are shared by the old and new names during the deprecation period: a
        session started by ``start_tcpdump`` stops here, and one started by ``start_capture``
        stops through ``stop_tcpdump``.
        """
        ...

    def read_capture(
        self,
        fname: str,
        *,
        display_filter: str | None = None,
        fields: Sequence[str] = (),
        timeout: int = 30,
        rm_pcap: bool = False,
    ) -> str:
        """Decode the capture file *fname* and return the decoder's output.

        *display_filter* narrows which packets are read and *fields* selects what is printed;
        both are open values in the decoder's own language (``None`` / empty: every packet,
        the decoder's default summary). With *fields*, the output is one line per packet and
        one tab-separated column per field, in order, each field at its first occurrence in
        the packet. The decoder's argument vector is the driver's concern.
        """
        ...

    @deprecated(
        "Deprecated: use start_capture. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def start_tcpdump(  # type: ignore[explicit-any]  # released signature kept until removal
        self,
        interface: str,
        port: str | None,
        output_file: str = "pkt_capture.pcap",
        filters: dict[str, Any] | None = None,
        additional_filters: str | None = "",
    ) -> str:
        """Start a tcpdump capture on *interface* and return the process identifier.

        Deprecated: use :meth:`start_capture`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    @deprecated(
        "Deprecated: use stop_capture. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def stop_tcpdump(self, process_id: str) -> None:
        """Stop the tcpdump process identified by *process_id*.

        Deprecated: use :meth:`stop_capture`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    @deprecated(
        "Deprecated: use read_capture. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def tshark_read_pcap(
        self,
        fname: str,
        additional_args: str | None = None,
        timeout: int = 30,
        rm_pcap: bool = False,
    ) -> str:
        """Read and parse pcap file *fname* using tshark and return the output.

        Deprecated: use :meth:`read_capture`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...
