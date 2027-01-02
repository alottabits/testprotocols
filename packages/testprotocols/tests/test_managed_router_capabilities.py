"""Capability changes landed with the managed-router archetype."""

from __future__ import annotations

import dataclasses
import inspect
from typing import Any

import pytest
from _helpers import protocol_attrs, protocol_mro
from testprotocols.aaa_client import AaaClient
from testprotocols.bgp import Bgp, BgpWhiteBox
from testprotocols.device_lifecycle import DeviceLifecycle
from testprotocols.models import AaaProtocol, AaaServerConfig, ImageSource, SoftwareImage
from testprotocols.operator_login import LOCAL_ACCOUNTS, LocalAccounts, OperatorLogin
from testprotocols.pcap_capture import PcapCapture


class _PreExtensionLifecycle:
    """A driver written against the lifecycle contract before its extensions."""

    def verify_cpe_is_booting(self) -> None: ...

    def wait_for_boot(self, timeout_s: int | None = None) -> None: ...

    def factory_reset(self, method: str | None = None) -> bool:
        return True

    def reset(self, method: str | None = None) -> None: ...

    def finalize_boot(self) -> bool:
        return True


class _MigratedLifecycle(_PreExtensionLifecycle):
    """The same driver after its migration: new members, the old name delegating."""

    def verify_booting(self) -> None: ...

    def stage_image(self, image: ImageSource) -> str:
        return "image-1"

    def activate_image(self, image_id: str, *, restart: bool = False) -> None: ...

    def rollback_image(self, *, restart: bool = False) -> None: ...

    def commit_image(self) -> None: ...

    def remove_image(self, image_id: str) -> None: ...

    def upgrade_firmware(self, image: ImageSource) -> None: ...

    def export_configuration(self) -> bytes:
        return b""

    def import_configuration(self, archive: bytes, replace: bool = True) -> None: ...

    def list_images(self) -> list[SoftwareImage]:
        return []


def test_pre_extension_lifecycle_driver_no_longer_conforms() -> None:
    assert not isinstance(_PreExtensionLifecycle(), DeviceLifecycle)


def test_migrated_lifecycle_driver_conforms() -> None:
    assert isinstance(_MigratedLifecycle(), DeviceLifecycle)


def test_aaa_protocol_values_and_default_ports() -> None:
    # A plain Enum since the proposal 2026-12-25 (router and switch records), P9.
    assert (AaaProtocol.RADIUS.value, AaaProtocol.TACACS_PLUS.value) == ("radius", "tacacs+")
    assert AaaProtocol.RADIUS.default_port == 1812
    assert AaaProtocol.TACACS_PLUS.default_port == 49


def test_aaa_server_config_positional_construction_unchanged() -> None:
    cfg = AaaServerConfig("rad-1", "192.0.2.10", 1812, 1813)
    assert cfg.protocol is AaaProtocol.RADIUS
    assert (cfg.port, cfg.acct_port) == (1812, 1813)


def test_add_server_takes_a_protocol_and_defaults_the_port() -> None:
    params = inspect.signature(AaaClient.add_server).parameters
    assert params["protocol"].default is AaaProtocol.RADIUS
    assert params["port"].default is None


def test_update_server_can_change_the_protocol() -> None:
    params = inspect.signature(AaaClient.update_server).parameters
    assert params["protocol"].default is None
    assert params["protocol"].kind is inspect.Parameter.KEYWORD_ONLY


def test_radius_names_are_plain_aliases() -> None:
    import testprotocols
    import testprotocols.models
    from testprotocols.radius_client import RadiusClient

    assert testprotocols.RadiusClient is RadiusClient is AaaClient
    assert testprotocols.models.RadiusServerConfig is AaaServerConfig


def test_operator_login_members() -> None:
    assert protocol_attrs(OperatorLogin) == {
        "get_login_order",
        "set_login_order",
        "get_login_after_refusal",
        "get_command_authorization",
        "set_command_authorization",
        "get_accounting",
        "set_accounting",
        "get_aaa_model_enabled",
        "set_aaa_model_enabled",
        "get_remote_login_auth",
        "set_remote_login_auth",
    }


def test_local_accounts_is_the_local_member() -> None:
    assert LOCAL_ACCOUNTS is LocalAccounts.LOCAL


class _OldNamesOnlyCapture:
    def start_tcpdump(
        self,
        interface: str,
        port: str | None,
        output_file: str = "pkt_capture.pcap",
        filters: dict[str, Any] | None = None,
        additional_filters: str | None = "",
    ) -> str:
        return "pid"

    def stop_tcpdump(self, process_id: str) -> None: ...

    def tshark_read_pcap(
        self,
        fname: str,
        additional_args: str | None = None,
        timeout: int = 30,
        rm_pcap: bool = False,
    ) -> str:
        return ""


class _BothNamesCapture(_OldNamesOnlyCapture):
    def start_capture(
        self,
        interface: str,
        port: str | None,
        output_file: str = "pkt_capture.pcap",
        filters: dict[str, Any] | None = None,
        additional_filters: str | None = "",
    ) -> str:
        return "pid"

    def stop_capture(self, process_id: str) -> None: ...

    def read_capture(
        self,
        fname: str,
        additional_args: str | None = None,
        timeout: int = 30,
        rm_pcap: bool = False,
    ) -> str:
        return ""


def test_old_names_only_capture_driver_no_longer_conforms() -> None:
    assert not isinstance(_OldNamesOnlyCapture(), PcapCapture)


def test_capture_driver_with_both_names_conforms() -> None:
    assert isinstance(_BothNamesCapture(), PcapCapture)


def test_bgp_white_box_extends_bgp_with_the_session_reset() -> None:
    assert Bgp in protocol_mro(BgpWhiteBox)
    assert protocol_attrs(BgpWhiteBox) - protocol_attrs(Bgp) == {"reset_session"}


def test_add_server_refuses_only_a_registered_name() -> None:
    doc = " ".join((AaaClient.add_server.__doc__ or "").split())
    assert "Raises ValueError if *name* is already registered." in doc
    assert '"local"' not in doc
    assert "a device that reserves a name" in doc


def test_add_server_refuses_an_accounting_port_on_a_tacacs_entry() -> None:
    doc = " ".join((AaaClient.add_server.__doc__ or "").split())
    assert (
        "An *acct_port* given with ``AaaProtocol.TACACS_PLUS`` raises ValueError before any I/O."
        in doc
    )


def test_update_server_states_the_ports_across_a_protocol_change() -> None:
    doc = " ".join((AaaClient.update_server.__doc__ or "").split())
    assert (
        "Only fields passed (non-None) are changed, except the ports on a protocol change and a "
        "held source that the other form replaces." in doc
    )
    assert "A *protocol* equal to the held one is no change." in doc
    assert (
        "A *protocol* change without *port* sets the new protocol's default port "
        "(``AaaProtocol.default_port``), not the held one." in doc
    )
    assert (
        "An entry changed to TACACS+ drops its held accounting port (``acct_port`` reads None), "
        "and an *acct_port* given for an entry that is TACACS+ after this call (held as TACACS+ "
        "and not changed, or changed to it) raises ValueError before any write." in doc
    )


def test_update_server_states_the_rewrite_that_needs_the_secret() -> None:
    doc = " ".join((AaaClient.update_server.__doc__ or "").split())
    assert (
        "On a family where an update rewrites the entry (a *protocol* change; on some families "
        "any change), the family carries the held secret into the rewritten entry where it can "
        "and refuses per value, before any write, an update given without *secret* where it "
        "cannot; pass *secret* with the change; the same holds for a separate *acct_secret*." in doc
    )


def test_update_server_states_the_name_held_in_both_forms_after_a_rejected_change() -> None:
    doc = " ".join((AaaClient.update_server.__doc__ or "").split())
    assert (
        "After a rejected *protocol* change, a family that writes the new entry before removing "
        "the held one may hold *name* in both forms until it is removed or rewritten: "
        "``list_servers`` then lists *name* twice, and each is reached by its *server_id*." in doc
    )


def test_rollback_with_no_activation_pending_is_per_family() -> None:
    sentence = (
        "With no activation pending, what a rollback does is per family, as each archetype "
        "design composing ``DeviceLifecycle`` records for its families (§8 Driver-facing "
        "neutrality notes): it raises, re-selects the running image, or makes the other held "
        "image ``next_boot``."
    )
    assert sentence in " ".join((DeviceLifecycle.rollback_image.__doc__ or "").split())
    assert sentence in " ".join((DeviceLifecycle.list_images.__doc__ or "").split())


def test_aaa_server_config_states_the_resolved_port_and_tacacs_accounting() -> None:
    doc = AaaServerConfig.__doc__ or ""
    assert "resolved" in doc
    assert "TACACS+" in doc
    assert "OperatorLogin.set_accounting" in doc


def test_software_image_carries_the_boot_state() -> None:
    image = SoftwareImage("img-2", "17.9.5")
    assert (image.running, image.next_boot) == (False, False)
    running = SoftwareImage("img-1", "17.9.4", running=True, next_boot=True)
    assert (running.running, running.next_boot) == (True, True)


def test_software_image_is_a_frozen_record() -> None:
    assert dataclasses.is_dataclass(SoftwareImage)
    assert SoftwareImage.__dataclass_params__.frozen  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(SoftwareImage("img-1", "17.9.4"), "running", True)


def test_list_images_is_the_read_the_image_writes_verify_against() -> None:
    doc = DeviceLifecycle.list_images.__doc__ or ""
    for word in ("stage_image", "activate_image", "rollback_image"):
        assert word in doc


def test_pcap_capture_new_members_take_typed_options() -> None:
    import inspect
    import typing
    from ipaddress import IPv4Address, IPv6Address

    from testprotocols.models import CaptureFilter
    from testprotocols.pcap_capture import PcapCapture

    assert (
        typing.get_type_hints(PcapCapture.start_capture)["capture_filter"] == CaptureFilter | None
    )
    read = inspect.signature(PcapCapture.read_capture).parameters
    assert read["display_filter"].kind is inspect.Parameter.KEYWORD_ONLY
    assert read["fields"].default == ()
    assert typing.get_type_hints(CaptureFilter)["host"] == IPv4Address | IPv6Address | None
    assert CaptureFilter(port=70000).port == 70000  # stated in the docstring; a driver refuses it


def test_acl_bindings_and_login_sources_are_plain_types() -> None:
    import inspect
    import typing
    import warnings

    from testprotocols.access_lists import AccessLists
    from testprotocols.models import (
        AclBinding,
        InterfaceBinding,
        ManagementBinding,
        ManagementService,
        VlanBinding,
    )
    from testprotocols.models.radius import ServerById
    from testprotocols.operator_login import (
        LOCAL_ACCOUNTS,
        DevicePassword,
        LocalAccounts,
        LoginSource,
        NoCheck,
    )

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert (
            VlanBinding(5000).vlan_id == 5000
        )  # stated (1-4094), not checked: a driver refuses it
        assert InterfaceBinding("vlan:10").name == "vlan:10"  # stated reserved, not checked
    assert ManagementBinding() == ManagementBinding(None)
    assert typing.get_args(AclBinding) == (InterfaceBinding, VlanBinding, ManagementBinding)
    assert [m.value for m in ManagementService] == [
        "ssh",
        "telnet",
        "http",
        "https",
        "netconf",
        "restconf",
        "snmp",
        "ftp",
        "tftp",
    ]
    assert inspect.signature(AccessLists.set_acl).parameters["binding"].annotation == "AclBinding"
    assert typing.get_args(LoginSource) == (
        str,
        ServerById,
        LocalAccounts,
        DevicePassword,
        AaaProtocol,
        NoCheck,
    )
    local: object = LOCAL_ACCOUNTS
    assert local != "local"  # a plain Enum: never equal to a server name
    assert not hasattr(__import__("testprotocols.access_lists").access_lists, "parse_acl_binding")


def test_traffic_shaping_reads_bandwidth_limits() -> None:
    import inspect

    from testprotocols.models import BandwidthLimit
    from testprotocols.traffic_shaping import TrafficShaping

    assert inspect.signature(TrafficShaping.get_uplink_limits).return_annotation == (
        "dict[str, BandwidthLimit]"
    )
    assert inspect.signature(TrafficShaping.get_global_client_limit).return_annotation == (
        "BandwidthLimit"
    )
    assert BandwidthLimit(-1, 0).down_kbps == -1  # stated (not negative), not checked


def test_bandwidth_setters_state_that_zero_is_no_limit() -> None:
    from testprotocols.traffic_shaping import TrafficShaping

    for setter in (TrafficShaping.set_uplink_bandwidth, TrafficShaping.set_global_client_bandwidth):
        doc = " ".join((setter.__doc__ or "").split())
        assert "``0`` means no limit in that direction" in doc
        assert "never writes a zero rate" in doc


def _lifecycle_doc(member: str | None = None) -> str:
    target = DeviceLifecycle if member is None else getattr(DeviceLifecycle, member)
    return " ".join((inspect.getdoc(target) or "").split())


def test_device_wide_operations_never_undo() -> None:
    doc = _lifecycle_doc()
    assert "No member undoes: a failure raises and the driver puts nothing back." in doc
    assert "``reset``, ``factory_reset``, ``upgrade_firmware`` and ``import_configuration``" in doc
    assert "``reset`` is confirmed by the matching ``wait_for_boot``" in doc
    assert "export the configuration first and import it back" in doc


def test_staged_files_are_not_partial_state() -> None:
    assert "are not partial state" in _lifecycle_doc()


def test_import_states_its_two_failure_outcomes() -> None:
    doc = _lifecycle_doc("import_configuration")
    assert (
        "A failure before the activation step raises naming the step and puts nothing back; "
        "a failure at or after it raises and the device keeps what it took." in doc
    )
    assert "The driver does not read the configuration back." in doc
    assert "imports it again (``replace=True``)" in doc


# --- method grain, 2026-10-18 (design §6 "Method grain (design question 11)") ---


def _doc(target: object) -> str:
    return " ".join((inspect.getdoc(target) or "").split())


def test_add_zone_takes_the_three_default_actions_keyword_only() -> None:
    import typing

    from testprotocols.firewall_zones import FirewallZones
    from testprotocols.models import DefaultAction

    params = inspect.signature(FirewallZones.add_zone).parameters
    assert list(params) == ["self", "name", "default_input", "default_forward", "default_output"]
    for keyword in ("default_input", "default_forward", "default_output"):
        assert params[keyword].kind is inspect.Parameter.KEYWORD_ONLY
        assert params[keyword].default is inspect.Parameter.empty
    hints = typing.get_type_hints(FirewallZones.add_zone)
    assert hints == {
        "name": str,
        "default_input": DefaultAction,
        "default_forward": DefaultAction,
        "default_output": DefaultAction,
        "return": type(None),
    }
    doc = _doc(FirewallZones.add_zone)
    assert "no interfaces and no networks" in doc
    assert "``set_zone_defaults``" in doc  # masquerade and MSS clamping stay there


def test_create_zone_delegates_to_the_split_members() -> None:
    from testprotocols.firewall_zones import FirewallZones

    doc = _doc(FirewallZones.create_zone)  # type: ignore[deprecated]  # the released member under test
    for member in ("add_zone", "add_zone_interface", "add_zone_network", "set_zone_defaults"):
        assert f"``{member}``" in doc or f":meth:`{member}`" in doc


def test_remove_zone_network_states_the_interfaces_only_refusal() -> None:
    from testprotocols.firewall_zones import FirewallZones

    assert "keep only interfaces refuses it" in _doc(FirewallZones.remove_zone_network)


def test_interface_dhcp_config_carries_the_pool_network_and_gateway() -> None:
    from dataclasses import fields

    from testprotocols.interface_dhcp import InterfaceDhcp
    from testprotocols.models.switch_routing import InterfaceDhcpConfig

    by_name = {f.name: f for f in fields(InterfaceDhcpConfig)}
    assert by_name["network"].type == "str | None" and by_name["network"].default is None
    assert by_name["gateways"].type == "list[str]"
    cfg = InterfaceDhcpConfig("vlan10")
    assert (cfg.network, cfg.gateways) == (None, [])
    doc = _doc(InterfaceDhcpConfig)
    assert "derives the pool from the interface's address" in doc
    assert "Deprecated:" in doc
    assert "required in server mode" in doc
    assert "Gateways without a *network* are invalid input, ``ValueError`` before any I/O" in doc
    write = _doc(InterfaceDhcp.set_interface_dhcp)
    assert "*network*" in write and "*gateways*" in write
    assert (
        "Gateways without a *network* are invalid input: ``ValueError`` before any device I/O"
        in write
    )
    assert "network and gateways" in _doc(InterfaceDhcp.get_interface_dhcp)


def test_rollback_image_stays_a_driver_member() -> None:
    from _helpers import protocol_attrs

    assert "rollback_image" in protocol_attrs(DeviceLifecycle)
    params = inspect.signature(DeviceLifecycle.rollback_image).parameters
    assert list(params) == ["self", "restart"]
    assert inspect.signature(DeviceLifecycle.rollback_image).return_annotation == "None"
    assert "previously running image" in _doc(DeviceLifecycle.rollback_image)


def test_import_configuration_returns_at_the_activation_acknowledgement() -> None:
    doc = _lifecycle_doc("import_configuration")
    assert "is waited for" not in doc
    assert "returns at the acknowledgement of the activation step, as ``reset`` does" in doc
    assert "``wait_for_boot``" in doc


def test_local_accounts_is_the_one_local_only_order() -> None:
    assert "``[]``" not in _doc(OperatorLogin.get_command_authorization)
    assert "``[LOCAL_ACCOUNTS]``" in _doc(OperatorLogin.get_command_authorization)
    for write in (OperatorLogin.set_login_order, OperatorLogin.set_command_authorization):
        doc = _doc(write)
        assert "``[]`` stays a ``ValueError`` before any device I/O" in doc
        assert "``[LOCAL_ACCOUNTS]``" in doc


def test_command_authorization_follows_a_coupled_login_order() -> None:
    doc = _doc(OperatorLogin.set_command_authorization)
    assert "accepts only the order the held login order implies" in doc


def test_operator_login_writes_state_the_registry_copy() -> None:
    for write in (
        OperatorLogin.set_login_order,
        OperatorLogin.set_command_authorization,
        OperatorLogin.set_accounting,
    ):
        assert "a later ``AaaClient.update_server`` does not reach the copy" in _doc(write)


def test_aaa_writes_state_the_login_accounting_switch() -> None:
    for write in (AaaClient.add_server, AaaClient.update_server):
        doc = _doc(write)
        assert "one switch of the login service" in doc
        assert "the entry is sent whatever that switch's state" in doc


def test_routed_interface_admin_state_follows_the_interface_nature() -> None:
    from testprotocols.models.switch_routing import RoutedInterface
    from testprotocols.routed_interfaces import RoutedInterfaces

    model = _doc(RoutedInterface)
    assert "views of" not in model
    assert "``SwitchPorts.get_port`` reports the new state as well" in model
    write = _doc(RoutedInterfaces.set_interface)
    assert "switched off on its tunnel interface" in write
    assert "``SiteToSiteVpn.get_vpn_config`` then reports the new state too" in write


def test_vpn_config_owns_the_overlay_tunnel_admin_state() -> None:
    from testprotocols.site_to_site_vpn import SiteToSiteVpn

    assert "The participation's own administrative state is ``config.enabled``" in _doc(
        SiteToSiteVpn.set_vpn_config
    )


def test_static_routes_state_the_reserved_overlay_route_name() -> None:
    from testprotocols.static_routes import StaticRoutes

    assert "raises ``ValueError``" in _doc(StaticRoutes.add_static_route)
    assert "raises ``KeyError``" in _doc(StaticRoutes.remove_static_route)
    assert "overlay's default route" in _doc(StaticRoutes.list_static_routes)


def test_shaping_writes_state_the_one_mark_refusal() -> None:
    from testprotocols.traffic_shaping import TrafficShaping

    for write in (TrafficShaping.set_shaping_rules, TrafficShaping.set_uplink_bandwidth):
        assert "one packet mark per packet" in _doc(write)


def test_stage_image_takes_the_image_source_upgrade_firmware_takes() -> None:
    staged = inspect.signature(DeviceLifecycle.stage_image).parameters["image"]
    upgraded = inspect.signature(DeviceLifecycle.upgrade_firmware).parameters["image"]
    assert staged.annotation == upgraded.annotation == "ImageSource"


def test_configuration_transfer_carries_bytes_and_replaces_by_default() -> None:
    export = inspect.signature(DeviceLifecycle.export_configuration)
    assert export.return_annotation == "bytes"
    params = inspect.signature(DeviceLifecycle.import_configuration).parameters
    assert list(params) == ["self", "archive", "replace"]
    assert params["archive"].annotation == "bytes"
    assert params["replace"].annotation == "bool"
    assert params["replace"].default is True


def test_stage_image_returns_the_staged_id() -> None:
    assert inspect.signature(DeviceLifecycle.stage_image).return_annotation == "str"


def test_the_two_lifecycle_refusals_are_stated() -> None:
    assert (
        "raises ``NotSupportedError`` from all five staged members: ``list_images``, "
        "``stage_image``, ``activate_image``, ``rollback_image`` and ``commit_image``"
        in _lifecycle_doc()
    )
    assert (
        "A family whose import only replaces refuses ``replace=False`` per value "
        "(``NotSupportedError``) before any I/O." in _lifecycle_doc("import_configuration")
    )


def test_a_checksum_is_refused_where_no_sha256_check_is_published() -> None:
    assert (
        "refuses a given checksum per value (``NotSupportedError``) before any I/O"
        in _lifecycle_doc("stage_image")
    )
    assert "treated as ``stage_image`` treats it" in _lifecycle_doc("upgrade_firmware")
