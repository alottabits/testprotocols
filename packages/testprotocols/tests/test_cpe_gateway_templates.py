"""Protocol shapes of the CPE gateway capabilities (design §4, §6)."""

from __future__ import annotations

import dataclasses
import importlib
import importlib.util
import inspect

import pytest
from _helpers import protocol_attrs

PROTOCOLS = [
    (
        "WanConnection",
        "testprotocols.wan_connection",
        {
            "set_wan_connection",
            "remove_wan_connection",
            "get_wan_connection",
            "list_wan_connections",
            "get_wan_state",
            "reset_session",
        },
    ),
    (
        "DnsForwarder",
        "testprotocols.dns_forwarder",
        {
            "set_upstreams",
            "get_upstreams",
            "add_host_override",
            "remove_host_override",
            "list_host_overrides",
            "set_rebind_protection",
            "get_rebind_protection",
        },
    ),
    (
        "L2Bridge",
        "testprotocols.l2_bridge",
        {
            "create_bridge",
            "delete_bridge",
            "list_bridges",
            "get_bridge",
            "add_member",
            "remove_member",
            "get_members",
        },
    ),
    ("HostTable", "testprotocols.host_table", {"list_hosts", "get_host"}),
    (
        "HostFilter",
        "testprotocols.host_filter",
        {"block_host", "unblock_host", "get_host_block", "list_host_blocks"},
    ),
    (
        "AutoPortMapping",
        "testprotocols.auto_port_mapping",
        {"set_enabled", "get_enabled", "list_mappings"},
    ),
    ("AdminCredential", "testprotocols.admin_credential", {"set_password", "list_accounts"}),
    (
        "UspAgent",
        "testprotocols.usp_agent",
        {"set_controller", "remove_controller", "list_controllers", "get_agent_state"},
    ),
]

MULTI_STEP_WRITES = {
    "set_wan_connection": ("testprotocols.wan_connection", "WanConnection"),
    "set_upstreams": ("testprotocols.dns_forwarder", "DnsForwarder"),
    "create_bridge": ("testprotocols.l2_bridge", "L2Bridge"),
    "block_host": ("testprotocols.host_filter", "HostFilter"),
    "set_controller": ("testprotocols.usp_agent", "UspAgent"),
    # the removals the §6 "Method grain" table pairs with the multi-step writes above
    "unblock_host": ("testprotocols.host_filter", "HostFilter"),
    "delete_bridge": ("testprotocols.l2_bridge", "L2Bridge"),
    "remove_wan_connection": ("testprotocols.wan_connection", "WanConnection"),
    "remove_controller": ("testprotocols.usp_agent", "UspAgent"),
    "add_host_override": ("testprotocols.dns_forwarder", "DnsForwarder"),
    "remove_host_override": ("testprotocols.dns_forwarder", "DnsForwarder"),
}

BY_NAME_MEMBERS = [
    ("testprotocols.wan_connection", "WanConnection", "get_wan_connection"),
    ("testprotocols.wan_connection", "WanConnection", "remove_wan_connection"),
    ("testprotocols.usp_agent", "UspAgent", "remove_controller"),
    ("testprotocols.wan_connection", "WanConnection", "get_wan_state"),
    ("testprotocols.wan_connection", "WanConnection", "reset_session"),
    ("testprotocols.dns_forwarder", "DnsForwarder", "remove_host_override"),
    ("testprotocols.l2_bridge", "L2Bridge", "delete_bridge"),
    ("testprotocols.l2_bridge", "L2Bridge", "get_bridge"),
    ("testprotocols.l2_bridge", "L2Bridge", "add_member"),
    ("testprotocols.l2_bridge", "L2Bridge", "remove_member"),
    ("testprotocols.l2_bridge", "L2Bridge", "get_members"),
    ("testprotocols.host_table", "HostTable", "get_host"),
    ("testprotocols.host_filter", "HostFilter", "unblock_host"),
    ("testprotocols.host_filter", "HostFilter", "get_host_block"),
    ("testprotocols.admin_credential", "AdminCredential", "set_password"),
]


@pytest.mark.parametrize(("name", "module", "members"), PROTOCOLS, ids=[p[0] for p in PROTOCOLS])
def test_protocol_members(name: str, module: str, members: set[str]) -> None:
    proto = getattr(importlib.import_module(module), name)
    assert protocol_attrs(proto) == members
    assert getattr(proto, "_is_runtime_protocol", False)


@pytest.mark.parametrize(("name", "module", "members"), PROTOCOLS, ids=[p[0] for p in PROTOCOLS])
def test_every_member_has_a_docstring_naming_the_contract_exception(
    name: str, module: str, members: set[str]
) -> None:
    proto = getattr(importlib.import_module(module), name)
    for member in members:
        doc = inspect.getdoc(getattr(proto, member)) or ""
        assert doc, f"{name}.{member} has no docstring"
        assert "NotImplementedError" not in doc


@pytest.mark.parametrize("member", sorted(MULTI_STEP_WRITES))
def test_multi_step_writes_state_their_failure_outcome(member: str) -> None:
    module, name = MULTI_STEP_WRITES[member]
    owner = getattr(importlib.import_module(module), name)
    assert "rejected at any step raises naming the step" in (
        inspect.getdoc(getattr(owner, member)) or ""
    )


def test_reexported() -> None:
    import testprotocols

    for name, _, _ in PROTOCOLS:
        assert name in testprotocols.__all__
        assert hasattr(testprotocols, name)


def test_device_health_split() -> None:
    from _helpers import protocol_mro
    from testprotocols.device_health import DeviceHealth
    from testprotocols.device_management import DeviceManagement

    assert protocol_attrs(DeviceHealth) == {
        "is_online",
        "get_seconds_uptime",
        "read_cpu_load",
        "read_memory_utilization",
        "read_running_processes",
        "read_log_entries",
    }
    assert DeviceHealth in protocol_mro(DeviceManagement)
    assert "read_cpu_load" in protocol_attrs(DeviceManagement)
    assert "get_load_avg" in protocol_attrs(DeviceManagement)
    assert protocol_attrs(DeviceHealth) < protocol_attrs(DeviceManagement)


def test_cpu_load_record() -> None:
    from testprotocols.models.device_management import CpuLoad

    assert [f.name for f in dataclasses.fields(CpuLoad)] == [
        "percent",
        "percent_scope",
        "percent_window_s",
    ]
    assert CpuLoad.__dataclass_params__.frozen  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


def test_cpu_load_scope_and_window() -> None:
    """Maintainer decision 2026-12-05: the caller asks for the scope it can choose; the device
    tags the window it fixes."""
    import inspect

    from _helpers import assert_str_value
    from testprotocols.device_health import DeviceHealth
    from testprotocols.models import CpuCoverage as exported_coverage
    from testprotocols.models import CpuScope as exported
    from testprotocols.models.device_management import CpuCoverage, CpuLoad, CpuScope

    def doc(obj: object) -> str:
        return " ".join((inspect.getdoc(obj) or "").split())

    assert exported is CpuScope
    assert [(m.name, m.value) for m in CpuScope] == [
        ("CONTROL_PLANE", "control_plane"),
        ("ALL_CPUS", "all_cpus"),
        ("ANY", "any"),
    ]
    # Maintainer decision 2026-12-06 (PR #115 review note N1): the scope asked and the coverage
    # reported are two enums, so the type checker catches a value valid on one side only.
    assert exported_coverage is CpuCoverage
    assert [(m.name, m.value) for m in CpuCoverage] == [
        ("CONTROL_PLANE", "control_plane"),
        ("ALL_CPUS", "all_cpus"),
        ("UNSTATED", "unstated"),
    ]
    for m in (*CpuScope, *CpuCoverage):
        assert_str_value(m, m.value)
    fields = {f.name: (str(f.type), f.default) for f in dataclasses.fields(CpuLoad)}
    assert fields["percent"] == ("float", dataclasses.MISSING)
    assert fields["percent_scope"] == ("CpuCoverage", dataclasses.MISSING)
    assert fields["percent_window_s"] == ("float | None", None)
    assert str(inspect.signature(DeviceHealth.read_cpu_load)) == (
        "(self, scope: 'CpuScope') -> 'CpuLoad'"
    )
    scope_doc = doc(CpuScope)
    for phrase in (
        "``CONTROL_PLANE``: the control plane or control processor.",
        "``ALL_CPUS``: every processor of the device combined, forwarding included.",
        "``ANY``: the family's figure, whatever it covers.",
    ):
        assert phrase in scope_doc, phrase
    coverage_doc = doc(CpuCoverage)
    for phrase in (
        "``CONTROL_PLANE``: the control plane or control processor.",
        "``ALL_CPUS``: every processor of the device combined, forwarding included.",
        "``UNSTATED``: the family does not state what its figure covers.",
    ):
        assert phrase in coverage_doc, phrase
    assert "UNSTATED" not in scope_doc and "``ANY``" not in coverage_doc
    record = doc(CpuLoad)
    for phrase in (
        "*percent_scope* is what *percent* covers, a ``CpuCoverage``: ``CONTROL_PLANE``,"
        " ``ALL_CPUS`` or ``UNSTATED``.",
        "*percent_window_s* is the window *percent* covers, in seconds; ``None`` where the"
        ' family states none, a "current" figure with no stated window included',
    ):
        assert phrase in record, phrase
    assert "load_average_1m" not in record
    assert "routing engine" not in doc(CpuScope)  # review M5
    read = doc(DeviceHealth.read_cpu_load)
    for phrase in (
        "``scope=CONTROL_PLANE`` or ``scope=ALL_CPUS`` returns that quantity; a family that"
        " publishes no percentage for it, including one that does not state what its figure"
        " covers, refuses per value (``NotSupportedError``) before any request.",
        "``scope=ANY`` returns the family's percentage, ``percent_scope`` saying what it covers"
        " (``UNSTATED`` where the family does not say); it is refused only where the family"
        " publishes no percentage at all.",
        "``percent_scope`` is a ``CpuCoverage``.",
        "The kernel's load average is its own read, ``DeviceHealthWhiteBox.read_load_average``",
    ):
        assert phrase in read, phrase
    assert "load_average_1m" not in read
    assert "``scope=UNSTATED``" not in read


def test_load_average_read() -> None:
    """Maintainer decision 2026-12-05 (review I4): the load average is its own read;
    2026-12-06 (PR #115 review, proposal C2, code C3): not a base member, and ``get_load_avg``
    is deprecated; and 2026-12-06 (PR #115 review round 2, C1, option 1): the read is the
    white-box extension ``DeviceHealthWhiteBox``, which ``DeviceManagement`` extends."""
    import testprotocols
    from _helpers import protocol_mro
    from testprotocols.device_health import DeviceHealth, DeviceHealthWhiteBox
    from testprotocols.device_management import DeviceManagement
    from testprotocols.devices.cpe_gateway import CpeGatewayDevice
    from testprotocols.devices.router import ManagedRouterDevice
    from testprotocols.models import LoadAverage as exported
    from testprotocols.models.device_management import LoadAverage

    assert testprotocols.DeviceHealthWhiteBox is DeviceHealthWhiteBox
    assert not hasattr(testprotocols, "LoadAverageRead")
    assert importlib.util.find_spec("testprotocols.load_average") is None
    assert DeviceHealth in protocol_mro(DeviceHealthWhiteBox)
    assert protocol_attrs(DeviceHealthWhiteBox) - protocol_attrs(DeviceHealth) == {
        "read_load_average"
    }
    assert "read_load_average" not in protocol_attrs(DeviceHealth)
    assert DeviceHealthWhiteBox in protocol_mro(DeviceManagement)

    def fake_with(members: frozenset[str]) -> object:
        def member(self: object, *args: object, **kwargs: object) -> None:
            return None

        return type("Fake", (), dict.fromkeys(members, member))()

    health_only = fake_with(protocol_attrs(DeviceHealth))
    assert isinstance(health_only, DeviceHealth)
    assert not isinstance(health_only, DeviceHealthWhiteBox)
    assert isinstance(fake_with(protocol_attrs(DeviceHealthWhiteBox)), DeviceHealthWhiteBox)

    for archetype in (ManagedRouterDevice, CpeGatewayDevice):
        assert "load_average" not in protocol_attrs(archetype)
        module_doc = " ".join(
            (inspect.getdoc(importlib.import_module(archetype.__module__)) or "").split()
        )
        assert "``DeviceHealthWhiteBox``" in module_doc, archetype
        assert "isinstance(device.health, DeviceHealthWhiteBox)" in module_doc, archetype
        assert "LoadAverageRead" not in module_doc, archetype
    old = " ".join((inspect.getdoc(getattr(DeviceManagement, "get_load_avg")) or "").split())
    assert "Deprecated: use ``read_load_average().one_minute``" in old
    host = " ".join((inspect.getdoc(DeviceManagement) or "").split())
    assert (
        "a host that hides the figure refuses ``read_load_average`` (``NotSupportedError``)" in host
    )

    assert exported is LoadAverage
    assert LoadAverage.__dataclass_params__.frozen  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed
    assert [(f.name, str(f.type), f.default) for f in dataclasses.fields(LoadAverage)] == [
        ("one_minute", "float", dataclasses.MISSING),
        ("five_minute", "float | None", None),
        ("fifteen_minute", "float | None", None),
    ]
    signature = str(inspect.signature(DeviceHealthWhiteBox.read_load_average))
    assert signature == "(self) -> 'LoadAverage'"
    read = " ".join((inspect.getdoc(DeviceHealthWhiteBox.read_load_average) or "").split())
    for phrase in (
        "the kernel's load average",
        "it has no scope",
        "A router or gateway driver whose family publishes no load average does not carry the"
        " extension;",
    ):
        assert phrase in read, phrase
    # Only a host driver, which carries the extension through DeviceManagement, refuses the read.
    assert read.count("refuses") == 1
    assert "a host driver carries it through ``DeviceManagement`` and refuses the read" in read


def test_device_info_identity_properties() -> None:
    from testprotocols.device_info import DeviceInfo

    assert protocol_attrs(DeviceInfo) == {
        "model",
        "manufacturer",
        "serial_number",
        "software_version",
        "oui",
        "hardware_version",
    }
    for name in ("manufacturer", "serial_number", "software_version", "oui", "hardware_version"):
        assert isinstance(inspect.getattr_static(DeviceInfo, name), property)


def test_lifecycle_extension_and_rename() -> None:
    from testprotocols.device_lifecycle import DeviceLifecycle

    assert {
        "upgrade_firmware",
        "export_configuration",
        "import_configuration",
        "verify_booting",
        "verify_cpe_is_booting",
    } <= protocol_attrs(DeviceLifecycle)
    doc = inspect.getdoc(getattr(DeviceLifecycle, "verify_cpe_is_booting")) or ""
    assert "Deprecated: use verify_booting." in doc


def test_tr069_client_acs_members_and_neutral_inform() -> None:
    from testprotocols.tr069_client import Tr069Client

    assert {"set_acs", "get_acs"} <= protocol_attrs(Tr069Client)
    doc = inspect.getdoc(Tr069Client.force_inform) or ""
    assert "ubus" not in doc
    assert "NotSupportedError" in doc


def test_acs_config_and_image_source_records() -> None:
    from testprotocols.models.device_management import ImageSource
    from testprotocols.models.tr069 import AcsConfig

    assert [f.name for f in dataclasses.fields(AcsConfig)] == [
        "enabled",
        "url",
        "username",
        "password",
        "periodic_inform_enabled",
        "periodic_inform_interval_s",
        "connection_request_username",
        "connection_request_password",
    ]
    assert dataclasses.fields(ImageSource)[1].default is None
    assert ImageSource.__dataclass_params__.frozen  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


def test_ntp_sync_state_extension() -> None:
    from testprotocols.models.switch import NtpSyncState, NtpSyncStatus
    from testprotocols.ntp_config import NtpConfig

    assert protocol_attrs(NtpConfig) == {
        "set_ntp_servers",
        "get_ntp_servers",
        "get_sync_state",
        "get_ntp_enabled",
        "set_ntp_enabled",
    }
    assert [m.name for m in NtpSyncStatus] == [
        "SYNCHRONISED",
        "UNSYNCHRONISED",
        "NOT_RUNNING",
        "UNKNOWN",
    ]
    assert [f.name for f in dataclasses.fields(NtpSyncState)] == [
        "status",
        "server",
        "offset_ms",
    ]


def test_ntp_sync_status_one_meaning_per_member() -> None:
    """Maintainer decision 2026-12-05: one meaning per member, plus ``UNKNOWN``."""
    from _helpers import assert_str_value
    from testprotocols.models.switch import NtpSyncState, NtpSyncStatus
    from testprotocols.ntp_config import NtpConfig

    def doc(obj: object) -> str:
        return " ".join((inspect.getdoc(obj) or "").split())

    for m in NtpSyncStatus:
        assert_str_value(m, m.name.lower())
    status = doc(NtpSyncStatus)
    for phrase in (
        "``SYNCHRONISED``: the clock follows a server (``NtpSyncState.server`` names it where the"
        " family publishes which).",
        "``UNSYNCHRONISED``: NTP is on and at least one server is configured, and the clock"
        " follows none (none reachable yet, none selected, or the device says it runs on its"
        " local clock).",
        "``NOT_RUNNING``: synchronisation does not run on the device: its NTP client is switched"
        " off, or it holds no server.",
        "``UNKNOWN``: the device printed a status word the driver does not recognise; it is"
        " reported, never raised and never mapped to another member.",
    ):
        assert phrase in status, phrase
    read = doc(NtpConfig.get_sync_state)
    for phrase in (
        "``status`` is an ``NtpSyncStatus``, each member with the one meaning its docstring gives",
        "a status word the driver does not recognise is ``UNKNOWN``, never raised and never"
        " mapped to another member; a reply that carries no status at all raises.",
    ):
        assert phrase in read, phrase
    assert (
        "*server* is the server the clock follows, set only when *status* is ``SYNCHRONISED``,"
        " and ``None`` under ``SYNCHRONISED`` where the family does not publish which server it"
        " follows; under every other status it is ``None``." in doc(NtpSyncState)
    )  # controller correction of review M4
    assert "set exactly when" not in doc(NtpSyncState)
    assert (
        "``SYNCHRONISED`` with ``server=None`` has one meaning: synchronised, the server not"
        " published." in doc(NtpConfig.get_sync_state)
    )


def test_wps_cancel_and_state() -> None:
    from testprotocols.models.wifi import WpsMethod, WpsSessionState, WpsState
    from testprotocols.wifi_onboarding import WifiOnboarding

    assert {"cancel_wps", "get_wps_state"} <= protocol_attrs(WifiOnboarding)
    assert [m.name for m in WpsSessionState] == [
        "IDLE",
        "ACTIVE",
        "SUCCESS",
        "FAILED",
        "TIMEOUT",
        "UNKNOWN",
    ]
    assert [m.name for m in WpsMethod] == ["PUSH_BUTTON", "PIN", "UNSTATED"]
    assert [f.name for f in dataclasses.fields(WpsState)] == ["session", "method"]
    module_doc = inspect.getdoc(importlib.import_module("testprotocols.wifi_onboarding")) or ""
    assert "NotImplementedError" not in module_doc


def test_defaulted_fields() -> None:
    from testprotocols.models.switch_routing import InterfaceDhcpConfig
    from testprotocols.models.wifi import MeshRole, WifiMeshNode

    cfg = InterfaceDhcpConfig("br-lan")
    assert cfg.pool_start is None
    assert cfg.pool_end is None
    node = WifiMeshNode("aa:bb:cc:dd:ee:ff", MeshRole.AGENT, None, 1)
    assert node.backhaul_link is None


def test_generalised_docstrings() -> None:
    for module in ("testprotocols.wan_link_admin", "testprotocols.wifi_mesh"):
        doc = inspect.getdoc(importlib.import_module(module)) or ""
        assert "NotImplementedError" not in doc
    # M28: the lever is published by closed gateways too, not only by the Linux twin
    assert "closed gateway" in (
        inspect.getdoc(importlib.import_module("testprotocols.wan_link_admin")) or ""
    )


@pytest.mark.parametrize(
    ("module", "name", "member"), BY_NAME_MEMBERS, ids=[m[2] for m in BY_NAME_MEMBERS]
)
def test_by_name_members_state_the_unknown_name_outcome(
    module: str, name: str, member: str
) -> None:
    """A member keyed by a name says what an unknown name does (the house form: ``KeyError``)."""
    owner = getattr(importlib.import_module(module), name)
    assert "Raises ``KeyError``" in (inspect.getdoc(getattr(owner, member)) or "")
