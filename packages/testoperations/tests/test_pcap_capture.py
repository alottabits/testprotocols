"""Tests for testoperations.pcap_capture module."""

from __future__ import annotations

import inspect
import os
import shlex
import shutil
import subprocess
import warnings
from collections.abc import Callable, Mapping, Sequence
from typing import cast

import pytest
from testoperations.pcap_capture import read_tcpdump, tcpdump
from testprotocols.models import CaptureFilter, RuleProtocol
from testprotocols.pcap_capture import PcapCapture


class _Old:
    """A released driver: the old names only."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []
        self.durations: list[int | None] = []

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
        *,
        duration_s: int | None = None,
    ) -> str:
        self.calls.append(("start_capture", (interface, output_file, capture_filter)))
        self.durations.append(duration_s)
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


class _BeforeDuration(_Old):
    """A migrated driver from before ``start_capture`` took a duration."""

    def start_capture(
        self,
        interface: str,
        output_file: str = "pkt_capture.pcap",
        capture_filter: CaptureFilter | None = None,
    ) -> str:
        self.calls.append(("start_capture", (interface, output_file, capture_filter)))
        return "s1"


class _Unreadable:
    """A callable whose signature cannot be read, as of some compiled ones."""

    __signature__ = 0

    def __init__(self, start: Callable[..., str]) -> None:
        self.start = start

    def __call__(self, *args: object, **kwargs: object) -> str:
        return self.start(*args, **kwargs)


class _AnyKeyword(_Old):
    """A driver that forwards every keyword."""

    def start_capture(self, interface: str, **kwargs: object) -> str:
        self.calls.append(("start_capture", (interface, kwargs.get("duration_s"))))
        return "s1"


def test_tcpdump_passes_the_duration_on() -> None:
    driver = _Both()
    with tcpdump(driver, "x.pcap", "eth0", duration_s=30):
        pass
    assert driver.durations == [30]
    assert driver.calls == [("start_capture", ("eth0", "x.pcap", None)), ("stop_capture", "s1")]
    forwards = _AnyKeyword()
    with tcpdump(cast(PcapCapture, forwards), "x.pcap", "eth0", duration_s=30):
        pass
    assert forwards.calls[0] == ("start_capture", ("eth0", 30))


def test_tcpdump_passes_the_duration_on_where_a_signature_cannot_be_read() -> None:
    driver = _Both()
    driver.__dict__["start_capture"] = _Unreadable(driver.start_capture)
    with pytest.raises(TypeError):
        inspect.signature(driver.start_capture)
    with tcpdump(driver, "x.pcap", "eth0", duration_s=30):
        pass
    assert driver.durations == [30]


def test_tcpdump_without_a_duration_calls_a_driver_that_does_not_know_it_as_before() -> None:
    driver = _BeforeDuration()
    with tcpdump(cast(PcapCapture, driver), "x.pcap", "eth0"):
        pass
    assert driver.calls == [("start_capture", ("eth0", "x.pcap", None)), ("stop_tcpdump", "s1")]


@pytest.mark.parametrize(
    ("driver", "message"),
    [
        (_BeforeDuration(), "_BeforeDuration.start_capture takes no duration_s"),
        (_Old(), "_Old has no start_capture: duration_s needs it"),
    ],
)
def test_tcpdump_names_the_driver_that_cannot_take_the_duration(driver: _Old, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        with tcpdump(cast(PcapCapture, driver), "x.pcap", "eth0", duration_s=30):
            pass
    assert driver.calls == []


def test_tcpdump_refuses_a_duration_beside_the_deprecated_filters() -> None:
    driver = _Both()
    with pytest.warns(DeprecationWarning), pytest.raises(ValueError, match="duration_s"):
        with tcpdump(driver, "x.pcap", "eth0", "port 1", duration_s=30):
            pass
    assert driver.calls == []


def test_read_tcpdump_reads_with_the_new_name_or_the_released_arguments() -> None:
    new, old = _Both(), _Old()
    assert read_tcpdump(new, "x.pcap", display_filter="udp", fields=("frame.len",)) == "new\n"
    assert new.calls == [("read_capture", ("x.pcap", "udp", ("frame.len",), True))]
    read_tcpdump(cast(PcapCapture, old), "x.pcap", display_filter="udp", fields=("frame.len",))
    assert old.calls == [
        (
            "tshark_read_pcap",
            ("x.pcap", "-Y 'udp' -T fields -e frame.len -E occurrence=f -E separator=/t", True),
        )
    ]


_FILTERS_A_SHELL_WOULD_REWRITE = [
    'http.host == "example.com"',
    'frame contains "it\'s"',
    'http.host == "a$HOME"',
    'frame contains "x`id`"',
    "udp && !dns",
    'frame contains "a\\\\b" and udp',
    'http.user_agent contains "say \\"hi\\""',
]


def _released_argument_text(display_filter: str) -> str:
    old = _Old()
    read_tcpdump(cast(PcapCapture, old), "x.pcap", display_filter=display_filter)
    ((name, call),) = old.calls
    assert name == "tshark_read_pcap"
    assert isinstance(call, tuple)
    return cast(tuple[str, str, bool], call)[1]


def _printed_words(shell: list[str], stdin: str | None = None) -> list[str]:
    """The words *shell* prints, one per ``printf '%s\\0'`` argument."""
    env = {"PATH": os.environ.get("PATH", ""), "HISTFILE": "/dev/null", "HOME": "/nonexistent"}
    # A session of its own: an interactive shell would otherwise take the terminal's
    # foreground process group and leave it pointing at a dead group on a timeout.
    result = subprocess.run(
        shell,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
        env=env,
        start_new_session=True,
    )
    return result.stdout.split("\0")[:-1]


@pytest.mark.parametrize("display_filter", _FILTERS_A_SHELL_WOULD_REWRITE)
def test_read_tcpdump_single_quotes_the_filter_for_the_released_argument_text(
    display_filter: str,
) -> None:
    args = _released_argument_text(display_filter)
    assert shlex.split(args) == ["-Y", display_filter]


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not installed")
@pytest.mark.parametrize("display_filter", _FILTERS_A_SHELL_WOULD_REWRITE)
def test_a_shell_reads_the_released_argument_text_back_as_the_filter(
    display_filter: str,
) -> None:
    # The released ``tshark_read_pcap`` helpers splice the argument text into a command line
    # sent to a shell: ``$``, a backtick and (in an interactive shell) ``!`` must not expand.
    line = "printf '%s\\0' " + _released_argument_text(display_filter)
    assert _printed_words(["bash", "-c", line]) == ["-Y", display_filter]
    interactive = ["bash", "--norc", "--noprofile", "-i"]
    assert _printed_words(interactive, stdin=line + "\n") == ["-Y", display_filter]


def test_read_tcpdump_opts_warns_at_the_caller_and_reads_through_the_released_name() -> None:
    driver = _Both()
    with pytest.warns(DeprecationWarning, match=r"read_tcpdump\(opts\)") as caught:
        read_tcpdump(driver, "x.pcap", "-c 5")
    assert caught[0].filename == __file__
    assert driver.calls == [("tshark_read_pcap", ("x.pcap", "-c 5", True))]
