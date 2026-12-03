"""Tests for the boundary-facing capability protocol templates.

These protocols carry vendor-neutral metadata a driver resolves from its own
config or discovers at runtime (homing, placement, identity, ownership) —
formerly bare scalars on the device archetypes. Each is a small namespace of
read-only properties so archetypes stay capability-only.
"""

from __future__ import annotations

from typing import assert_type, get_type_hints

from _helpers import protocol_attrs
from testprotocols.config_ownership import ConfigOwnership
from testprotocols.device_info import DeviceInfo
from testprotocols.network_attachment import NetworkAttachment
from testprotocols.placement import PlacementPipe, PlacementPorts
from testprotocols.uplink_ports import UplinkPortRef, UplinkPorts


def test_network_attachment_members() -> None:
    assert protocol_attrs(NetworkAttachment) == {
        "test_ip",
        "mgmt_ip",
        "segment",
        "subnet",
        "test_interface",
    }


def test_placement_pipe_members() -> None:
    assert protocol_attrs(PlacementPipe) == {"switch", "port"}


def test_placement_ports_members() -> None:
    assert protocol_attrs(PlacementPorts) == {"ports"}


def test_device_info_members() -> None:
    assert protocol_attrs(DeviceInfo) == {
        "model",
        "manufacturer",
        "serial_number",
        "software_version",
        "oui",
        "hardware_version",
    }


def _identity(info: DeviceInfo) -> tuple[str | None, str | None]:
    """Static assertion: the two identity facts read ``str | None`` (absence is ``None``)."""
    assert_type(info.manufacturer, str | None)
    assert_type(info.serial_number, str | None)
    return info.manufacturer, info.serial_number


def test_device_info_absence_is_none() -> None:
    """``manufacturer`` and ``serial_number`` read ``None`` where the family publishes no such
    field, as ``oui`` and ``hardware_version`` do; ``model`` and ``software_version`` stay
    ``str``."""
    for name in ("manufacturer", "serial_number", "oui", "hardware_version"):
        prop = getattr(DeviceInfo, name)
        assert isinstance(prop, property)
        assert get_type_hints(prop.fget)["return"] == str | None, name
    for name in ("model", "software_version"):
        assert get_type_hints(getattr(DeviceInfo, name).fget)["return"] is str, name

    class _Unpublished:
        model = "X1"
        manufacturer = None
        serial_number = None
        software_version = "1.0"
        oui = None
        hardware_version = None

    view = _Unpublished()
    assert isinstance(view, DeviceInfo)
    assert _identity(view) == (None, None)


def test_config_ownership_members() -> None:
    assert protocol_attrs(ConfigOwnership) == {"manages_network"}


def test_uplink_ports_members() -> None:
    assert protocol_attrs(UplinkPorts) == {"wan_ports"}


def test_uplink_ports_view_satisfies_runtime_check() -> None:
    """A driver view exposing the wiring mapping satisfies the runtime check."""

    class _View:
        @property
        def wan_ports(self) -> dict[str, tuple[UplinkPortRef, ...]]:
            return {
                "wan1": (
                    UplinkPortRef(member="edge-a", switch="dist-1", port="7"),
                    UplinkPortRef(member="edge-b", switch="dist-1", port="8"),
                ),
            }

    assert isinstance(_View(), UplinkPorts)
    assert _View().wan_ports["wan1"][0].switch == "dist-1"


def test_runtime_checkable_with_plain_attributes() -> None:
    """A driver view exposing plain attributes satisfies the runtime check."""

    class _View:
        test_ip = "10.1.30.50/24"
        mgmt_ip = "192.0.2.10"
        segment = "provider-vpn"
        subnet = "10.1.30.0/24"
        test_interface = "eth1"

    assert isinstance(_View(), NetworkAttachment)
