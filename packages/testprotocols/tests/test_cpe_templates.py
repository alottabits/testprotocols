"""Tests for TR-069 / CPE-management Protocol shapes.

Covers: Tr069Client, Tr069Server, DeviceManagement, DeviceLifecycle,
HwConsole.
"""

from __future__ import annotations

import importlib

import pytest
from _helpers import protocol_attrs

PROTOCOLS = [
    (
        "Tr069Client",
        "testprotocols.tr069_client",
        {"is_tr069_connected", "get_tr069_log", "get_id", "force_inform", "set_acs", "get_acs"},
    ),
    (
        "Tr069Server",
        "testprotocols.tr069_server",
        {
            "GPV",
            "SPV",
            "GPA",
            "SPA",
            "FactoryReset",
            "Reboot",
            "AddObject",
            "DelObject",
            "GPN",
            "ScheduleInform",
            "GetRPCMethods",
            "Download",
            "provision_cpe_via_tr069",
            "list_cpes",
            "delete_cpe_record",
            "get_cpe_connection_status",
        },
    ),
    (
        "DeviceManagement",
        "testprotocols.device_management",
        {
            "get_seconds_uptime",
            "is_online",
            "get_load_avg",
            "read_cpu_load",
            "read_load_average",
            "get_memory_utilization",
            "read_memory_utilization",
            "read_running_processes",
            "read_log_entries",
            "get_running_processes",
            "get_board_logs",
            "read_event_logs",
            "get_boottime_log",
            "get_file_content",
        },
    ),
    (
        "DeviceLifecycle",
        "testprotocols.device_lifecycle",
        {
            "verify_booting",
            "verify_cpe_is_booting",
            "upgrade_firmware",
            "export_configuration",
            "import_configuration",
            "wait_for_boot",
            "factory_reset",
            "reset",
            "finalize_boot",
            "stage_image",
            "activate_image",
            "rollback_image",
            "remove_image",
            "list_images",
        },
    ),
    (
        "HwConsole",
        "testprotocols.hw_console",
        {
            "connect_to_consoles",
            "disconnect_from_consoles",
            "get_console",
            "get_interactive_consoles",
            "power_cycle",
            "wait_for_hw_boot",
            "flash_via_bootloader",
        },
    ),
]


@pytest.mark.parametrize(("class_name", "module", "expected_methods"), PROTOCOLS)
def test_is_runtime_checkable(class_name: str, module: str, expected_methods: set[str]) -> None:
    """Each Protocol must be ``@runtime_checkable``."""
    cls = getattr(importlib.import_module(module), class_name)
    assert getattr(cls, "_is_runtime_protocol", False), (
        f"{class_name} is not a @runtime_checkable Protocol"
    )


@pytest.mark.parametrize(("class_name", "module", "expected_methods"), PROTOCOLS)
def test_protocol_shape(class_name: str, module: str, expected_methods: set[str]) -> None:
    """Each Protocol declares at least the expected method set."""
    cls = getattr(importlib.import_module(module), class_name)
    actual = protocol_attrs(cls)
    assert expected_methods <= actual, f"{class_name} missing: {expected_methods - actual}"
