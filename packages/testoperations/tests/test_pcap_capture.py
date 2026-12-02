"""Tests for testoperations.pcap_capture module."""

from __future__ import annotations

import shlex
import warnings
from collections.abc import Mapping, Sequence
from typing import cast

import pytest
from testoperations.pcap_capture import read_tcpdump, tcpdump
from testprotocols.models import CaptureFilter, RuleProtocol
from testprotocols.pcap_capture import PcapCapture


class _Old:
    """A released driver: the old names only."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def start_tcpdump(
        self,
        interface: str,
        port: str | None,
        output_file: str = "pkt_capture.pcap",
        filters: Mapping[str, object] | None = None,
        additional_filters: str | None = "",
    ) -> str:
        self.calls.append(("start_tcpdump", (interface, port, output_file, additional_filters)))
        return "p1"

    def stop_tcpdump(self, process_id: str) -> None:
        self.calls.append(("stop_tcpdump", process_id))

    def tshark_read_pcap(
        self,
        fname: str,
        additional_args: str | None = None,
        timeout: int = 30,
        rm_pcap: bool = False,
    ) -> str:
        self.calls.append(("tshark_read_pcap", (fname, additional_args, rm_pcap)))
        return "old\n"


class _Both(_Old):
    """A migrated driver: the new names, and the old ones it keeps for the period."""

    def start_capture(
        self,
        interface: str,
        output_file: str = "pkt_capture.pcap",
        capture_filter: CaptureFilter | None = None,
    ) -> str:
        self.calls.append(("start_capture", (interface, output_file, capture_filter)))
        return "s1"

    def stop_capture(self, process_id: str) -> None:
        self.calls.append(("stop_capture", process_id))

    def read_capture(
        self,
        fname: str,
        *,
        display_filter: str | None = None,
        fields: Sequence[str] = (),
        timeout: int = 30,
        rm_pcap: bool = False,
    ) -> str:
        self.calls.append(("read_capture", (fname, display_filter, tuple(fields), rm_pcap)))
        return "new\n"


def test_tcpdump_calls_the_new_names_with_the_capture_filter() -> None:
    driver = _Both()
    wanted = CaptureFilter(protocol=RuleProtocol.UDP, port=5060)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with tcpdump(driver, "x.pcap", "eth0", capture_filter=wanted):
            pass
    assert driver.calls == [("start_capture", ("eth0", "x.pcap", wanted)), ("stop_capture", "s1")]


def test_tcpdump_stops_the_capture_when_the_block_raises() -> None:
    driver = _Both()
    with pytest.raises(RuntimeError):
        with tcpdump(driver, "x.pcap", "eth0"):
            raise RuntimeError("oops")
    assert driver.calls[-1] == ("stop_capture", "s1")


def test_tcpdump_falls_back_to_the_released_names() -> None:
    driver = _Old()
    with tcpdump(cast(PcapCapture, driver), "x.pcap", "eth0"):
        pass
    assert driver.calls == [
        ("start_tcpdump", ("eth0", None, "x.pcap", "")),
        ("stop_tcpdump", "p1"),
    ]


def test_tcpdump_filters_warns_at_the_caller_and_starts_through_the_released_name() -> None:
    driver = _Both()
    with pytest.warns(DeprecationWarning, match=r"tcpdump\(filters\)") as caught:
        with tcpdump(driver, "x.pcap", "eth0", "udp port 5060"):
            pass
    assert caught[0].filename == __file__
    assert driver.calls == [
        ("start_tcpdump", ("eth0", None, "x.pcap", "udp port 5060")),
        ("stop_capture", "p1"),
    ]


def test_tcpdump_refuses_both_filter_forms_and_a_filter_the_driver_cannot_take() -> None:
    with pytest.warns(DeprecationWarning), pytest.raises(ValueError, match="not both"):
        with tcpdump(_Both(), "x.pcap", "eth0", "port 1", capture_filter=CaptureFilter(port=1)):
            pass
    with pytest.raises(ValueError, match="start_capture"):
        with tcpdump(cast(PcapCapture, _Old()), "x.pcap", "eth0", capture_filter=CaptureFilter()):
            pass


def test_read_tcpdump_reads_with_the_new_name_or_the_released_arguments() -> None:
    new, old = _Both(), _Old()
    assert read_tcpdump(new, "x.pcap", display_filter="udp", fields=("frame.len",)) == "new\n"
    assert new.calls == [("read_capture", ("x.pcap", "udp", ("frame.len",), True))]
    read_tcpdump(cast(PcapCapture, old), "x.pcap", display_filter="udp", fields=("frame.len",))
    assert old.calls == [
        (
            "tshark_read_pcap",
            ("x.pcap", '-Y "udp" -T fields -e frame.len -E occurrence=f -E separator=/t', True),
        )
    ]


@pytest.mark.parametrize(
    "display_filter",
    [
        'http.host == "example.com"',
        'frame contains "a\\\\b" and udp',
        'http.user_agent contains "say \\"hi\\""',
    ],
)
def test_read_tcpdump_quotes_a_string_comparison_for_the_released_argument_text(
    display_filter: str,
) -> None:
    old = _Old()
    read_tcpdump(cast(PcapCapture, old), "x.pcap", display_filter=display_filter)
    ((name, call),) = old.calls
    assert name == "tshark_read_pcap"
    assert isinstance(call, tuple)
    args = cast(tuple[str, str, bool], call)[1]
    assert shlex.split(args) == ["-Y", display_filter]


def test_read_tcpdump_opts_warns_at_the_caller_and_reads_through_the_released_name() -> None:
    driver = _Both()
    with pytest.warns(DeprecationWarning, match=r"read_tcpdump\(opts\)") as caught:
        read_tcpdump(driver, "x.pcap", "-c 5")
    assert caught[0].filename == __file__
    assert driver.calls == [("tshark_read_pcap", ("x.pcap", "-c 5", True))]
