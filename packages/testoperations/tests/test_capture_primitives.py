"""Tests for testoperations._capture — the family's shared primitives."""

from __future__ import annotations

from collections.abc import Callable
from unittest.mock import MagicMock, patch

import pytest
from testoperations._capture import CaptureSpec, FieldRead, capture_shared_window, read_fields


def _pcap(tshark_output: str = "") -> MagicMock:
    pcap = MagicMock()
    pcap.start_capture.return_value = "pid-1"
    pcap.read_capture.return_value = tshark_output
    return pcap


def _old_pcap(tshark_output: str = "") -> MagicMock:
    """A released driver: the old capture names only."""
    pcap = MagicMock(spec=["start_tcpdump", "stop_tcpdump", "tshark_read_pcap"])
    pcap.start_tcpdump.return_value = "pid-1"
    pcap.tshark_read_pcap.return_value = tshark_output
    return pcap


class TestCaptureSharedWindow:
    def test_all_starts_precede_any_stop(self) -> None:
        calls: list[str] = []

        def _record(event: str, result: str | None = None) -> Callable[..., str | None]:
            def _side_effect(*args: object, **kwargs: object) -> str | None:
                calls.append(event)
                return result

            return _side_effect

        one, two = _pcap(), _pcap()
        one.start_capture.side_effect = _record("start1", "p1")
        two.start_capture.side_effect = _record("start2", "p2")
        one.stop_capture.side_effect = _record("stop1")
        two.stop_capture.side_effect = _record("stop2")

        capture_shared_window(
            [CaptureSpec(one, "n0", "/tmp/a.pcap"), CaptureSpec(two, "n0", "/tmp/b.pcap")],
            window_s=0,
        )

        assert calls.index("start1") < calls.index("stop1")
        assert calls.index("start2") < calls.index("stop1")
        assert calls.index("start2") < calls.index("stop2")

    def test_single_vantage_is_the_n1_case(self) -> None:
        pcap = _pcap()
        capture_shared_window([CaptureSpec(pcap, "north0", "/tmp/x.pcap")], window_s=0)
        pcap.start_capture.assert_called_once_with(
            "north0", output_file="/tmp/x.pcap", capture_filter=None
        )
        pcap.stop_capture.assert_called_once_with("pid-1")

    def test_started_captures_stopped_even_if_wait_interrupted(self) -> None:
        one, two = _pcap(), _pcap()
        with patch("testoperations._capture.time.sleep", side_effect=KeyboardInterrupt):
            try:
                capture_shared_window(
                    [CaptureSpec(one, "n0", "/tmp/a.pcap"), CaptureSpec(two, "n0", "/tmp/b.pcap")],
                    window_s=1,
                )
            except KeyboardInterrupt:
                pass
        one.stop_capture.assert_called_once()
        two.stop_capture.assert_called_once()

    def test_started_captures_stopped_if_a_later_start_raises(self) -> None:
        one, two, three = _pcap(), _pcap(), _pcap()
        one.start_capture.return_value = "p1"
        two.start_capture.side_effect = RuntimeError("start refused")
        with (
            patch("testoperations._capture.time.sleep") as sleep,
            pytest.raises(RuntimeError, match="start refused"),
        ):
            capture_shared_window(
                [
                    CaptureSpec(one, "n0", "/tmp/a.pcap"),
                    CaptureSpec(two, "n0", "/tmp/b.pcap"),
                    CaptureSpec(three, "n0", "/tmp/c.pcap"),
                ],
                window_s=1,
            )
        sleep.assert_not_called()
        one.stop_capture.assert_called_once_with("p1")
        two.stop_capture.assert_not_called()
        three.start_capture.assert_not_called()
        three.stop_capture.assert_not_called()

    def test_every_stop_attempted_and_the_first_stop_error_raised(self) -> None:
        one, two, three = _pcap(), _pcap(), _pcap()
        one.stop_capture.side_effect = RuntimeError("first stop refused")
        two.stop_capture.side_effect = RuntimeError("second stop refused")
        with pytest.raises(RuntimeError, match="first stop refused"):
            capture_shared_window(
                [
                    CaptureSpec(one, "n0", "/tmp/a.pcap"),
                    CaptureSpec(two, "n0", "/tmp/b.pcap"),
                    CaptureSpec(three, "n0", "/tmp/c.pcap"),
                ],
                window_s=0,
            )
        one.stop_capture.assert_called_once()
        two.stop_capture.assert_called_once()
        three.stop_capture.assert_called_once()

    def test_the_later_stop_errors_ride_on_the_first_as_notes(self) -> None:
        one, two, three = _pcap(), _pcap(), _pcap()
        one.stop_capture.side_effect = RuntimeError("first stop refused")
        two.stop_capture.side_effect = RuntimeError("second stop refused")
        three.stop_capture.side_effect = OSError("third stop refused")
        with pytest.raises(RuntimeError, match="first stop refused") as raised:
            capture_shared_window(
                [
                    CaptureSpec(one, "n0", "/tmp/a.pcap"),
                    CaptureSpec(two, "n0", "/tmp/b.pcap"),
                    CaptureSpec(three, "n0", "/tmp/c.pcap"),
                ],
                window_s=0,
            )
        notes = raised.value.__notes__
        assert len(notes) == 2
        assert "second stop refused" in notes[0]
        assert "third stop refused" in notes[1]

    def test_an_interrupted_stop_does_not_skip_the_remaining_stops(self) -> None:
        one, two = _pcap(), _pcap()
        one.stop_capture.side_effect = KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt):
            capture_shared_window(
                [CaptureSpec(one, "n0", "/tmp/a.pcap"), CaptureSpec(two, "n0", "/tmp/b.pcap")],
                window_s=0,
            )
        two.stop_capture.assert_called_once()

    def test_an_interrupted_stop_outranks_an_ordinary_stop_error(self) -> None:
        one, two = _pcap(), _pcap()
        one.stop_capture.side_effect = RuntimeError("stop refused")
        two.stop_capture.side_effect = KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt) as interrupted:
            capture_shared_window(
                [CaptureSpec(one, "n0", "/tmp/a.pcap"), CaptureSpec(two, "n0", "/tmp/b.pcap")],
                window_s=0,
            )
        assert any("stop refused" in note for note in interrupted.value.__notes__)

    def test_an_interrupted_stop_outranks_a_failed_start_and_is_raised_from_it(self) -> None:
        one, two = _pcap(), _pcap()
        one.start_capture.return_value = "p1"
        one.stop_capture.side_effect = KeyboardInterrupt
        two.start_capture.side_effect = RuntimeError("start refused")
        with (
            patch("testoperations._capture.time.sleep"),
            pytest.raises(KeyboardInterrupt) as interrupted,
        ):
            capture_shared_window(
                [CaptureSpec(one, "n0", "/tmp/a.pcap"), CaptureSpec(two, "n0", "/tmp/b.pcap")],
                window_s=1,
            )
        cause = interrupted.value.__cause__
        assert isinstance(cause, RuntimeError)
        assert "start refused" in str(cause)
        notes = getattr(interrupted.value, "__notes__", [])
        assert not any("start refused" in note for note in notes)

    def test_a_stop_error_does_not_mask_the_interrupted_wait(self) -> None:
        one, two = _pcap(), _pcap()
        one.stop_capture.side_effect = RuntimeError("stop refused")
        with (
            patch("testoperations._capture.time.sleep", side_effect=KeyboardInterrupt),
            pytest.raises(KeyboardInterrupt) as interrupted,
        ):
            capture_shared_window(
                [CaptureSpec(one, "n0", "/tmp/a.pcap"), CaptureSpec(two, "n0", "/tmp/b.pcap")],
                window_s=1,
            )
        two.stop_capture.assert_called_once()
        assert any("stop refused" in note for note in interrupted.value.__notes__)


class TestReleasedDriver:
    def test_a_released_driver_is_started_and_stopped_by_the_released_names(self) -> None:
        pcap = _old_pcap()
        capture_shared_window([CaptureSpec(pcap, "north0", "/tmp/x.pcap")], window_s=0)
        pcap.start_tcpdump.assert_called_once_with(
            "north0", None, output_file="/tmp/x.pcap", additional_filters=""
        )
        pcap.stop_tcpdump.assert_called_once_with("pid-1")


class TestReadFields:
    def test_one_read_per_entry_with_filter_and_fields(self) -> None:
        pcap = _pcap("1200\n")
        read_fields(
            pcap,
            "/tmp/x.pcap",
            [
                FieldRead("frame.len>=100", ("frame.len",)),
                FieldRead("udp", ("frame.len",)),
            ],
        )
        first, second = pcap.read_capture.call_args_list
        assert first.args[0] == "/tmp/x.pcap"
        assert first.kwargs["display_filter"] == "frame.len>=100"
        assert first.kwargs["fields"] == ("frame.len",)
        assert second.kwargs["display_filter"] == "udp"

    def test_a_released_driver_reads_with_the_legacy_decoder_args(self) -> None:
        pcap = _old_pcap("1200\n")
        read_fields(pcap, "/tmp/x.pcap", [FieldRead("udp", ("frame.len",))])
        assert pcap.tshark_read_pcap.call_args.kwargs["additional_args"] == (
            "-Y 'udp' -T fields -e frame.len -E occurrence=f -E separator=/t"
        )

    def test_capture_file_removed_on_the_last_read_only(self) -> None:
        pcap = _pcap("")
        read_fields(
            pcap,
            "/tmp/x.pcap",
            [FieldRead("a", ("f",)), FieldRead("b", ("f",)), FieldRead("c", ("f",))],
        )
        removals = [call.kwargs["rm_pcap"] for call in pcap.read_capture.call_args_list]
        assert removals == [False, False, True]

    def test_removal_can_be_declined(self) -> None:
        pcap = _pcap("")
        read_fields(pcap, "/tmp/x.pcap", [FieldRead("a", ("f",))], remove_on_last=False)
        assert pcap.read_capture.call_args.kwargs["rm_pcap"] is False

    def test_returns_nonempty_lines_per_read(self) -> None:
        pcap = _pcap("18\n\n  \n46\n")
        (lines,) = read_fields(pcap, "/tmp/x.pcap", [FieldRead("a", ("f",))])
        assert lines == ["18", "46"]


class TestRecords:
    def test_capture_spec_and_field_read_are_frozen_records(self) -> None:
        spec = CaptureSpec(_pcap(), "n0", "/tmp/a.pcap")
        read = FieldRead("udp", ("f",))
        assert (spec.interface, spec.capture_file) == ("n0", "/tmp/a.pcap")
        assert (read.display_filter, read.fields) == ("udp", ("f",))
        with pytest.raises(AttributeError):
            read.display_filter = "tcp"  # type: ignore[misc]  # assigning a frozen field is the check
