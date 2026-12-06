"""The parsers of the released text forms: ports, iperf window sizes, traffic matches and
ACL bindings."""

from __future__ import annotations

import pytest
from testoperations._compat import parse_window_size
from testoperations.pairs import (
    parse_acl_binding,
    parse_nat_port_ranges,
    parse_port_ranges,
    parse_traffic_match,
)
from testprotocols.models import (
    AclBinding,
    ApplicationCategory,
    ApplicationMatch,
    CategoryMatch,
    HostMatch,
    InterfaceBinding,
    IpRangeMatch,
    L7MatchType,
    ManagementBinding,
    ManagementService,
    PortMatch,
    PortRange,
    TrafficMatch,
    VlanBinding,
)


def test_parse_port_ranges_values() -> None:
    assert parse_port_ranges("any") == ()
    assert parse_port_ranges("22, 80-90") == (PortRange.single(22), PortRange(80, 90))


@pytest.mark.parametrize("text", ["90-80", "0", "65536", "http", "", "80,", "-80", "1-2-3", "+80"])
def test_parse_port_ranges_rejects_a_malformed_spec(text: str) -> None:
    with pytest.raises(ValueError, match="malformed port spec"):
        parse_port_ranges(text)


def test_the_nat_text_for_no_port_is_empty() -> None:
    assert parse_nat_port_ranges("") == ()
    assert parse_nat_port_ranges("any") == ()
    assert parse_nat_port_ranges("80") == (PortRange.single(80),)


@pytest.mark.parametrize(
    ("text", "size"),
    [
        ("8M", 8 * 1024 * 1024),
        ("8m", 8 * 1024 * 1024),
        ("512K", 512 * 1024),
        ("1G", 1024**3),
        ("1.5M", 1572864),
        ("65536", 65536),
        (" 2M ", 2 * 1024 * 1024),
    ],
)
def test_parse_window_size_uses_iperf_binary_units(text: str, size: int) -> None:
    assert parse_window_size(text) == size


@pytest.mark.parametrize("text", ["", "8MB", "M", "-1M", "0", "eight"])
def test_parse_window_size_refuses_malformed_text(text: str) -> None:
    with pytest.raises(ValueError):
        parse_window_size(text)


def test_parse_window_size_refuses_a_non_text() -> None:
    with pytest.raises(TypeError):
        parse_window_size(8)  # type: ignore[arg-type]  # the non-text argument is the check


@pytest.mark.parametrize(
    ("kind", "value", "expected"),
    [
        (L7MatchType.APPLICATION, "webex", ApplicationMatch("webex")),
        (L7MatchType.APPLICATION_CATEGORY, "news", CategoryMatch(ApplicationCategory.NEWS)),
        (L7MatchType.HOST, "example.com", HostMatch("example.com")),
        (
            L7MatchType.PORT,
            "443,8000-8100",
            PortMatch((PortRange.single(443), PortRange(8000, 8100))),
        ),
        (L7MatchType.PORT, "any", PortMatch((PortRange(1, 65535),))),
        (L7MatchType.IP_RANGE, "198.51.100.0/24", IpRangeMatch("198.51.100.0/24")),
    ],
)
def test_parse_traffic_match(kind: L7MatchType, value: str, expected: TrafficMatch) -> None:
    assert parse_traffic_match(kind, value) == expected


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        (L7MatchType.HOST, ""),
        (L7MatchType.APPLICATION_CATEGORY, "astrology"),
        (L7MatchType.PORT, "http"),
    ],
)
def test_parse_traffic_match_refuses_text_that_names_no_match(
    kind: L7MatchType, value: str
) -> None:
    with pytest.raises(ValueError):
        parse_traffic_match(kind, value)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Gi0/1", InterfaceBinding("Gi0/1")),
        ("vlan:10", VlanBinding(10)),
        ("management", ManagementBinding()),
        ("management:ssh", ManagementBinding(ManagementService.SSH)),
        ("management:ftp", ManagementBinding(ManagementService.FTP)),
        ("management:tftp", ManagementBinding(ManagementService.TFTP)),
    ],
)
def test_parse_acl_binding(text: str, expected: AclBinding) -> None:
    assert parse_acl_binding(text) == expected


@pytest.mark.parametrize(
    "text", ["", "vlan:0", "vlan:4095", "vlan:010", "vlan:+1", "management:scp"]
)
def test_parse_acl_binding_refuses_a_malformed_text(text: str) -> None:
    with pytest.raises(ValueError, match="ACL binding"):
        parse_acl_binding(text)
