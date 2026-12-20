"""Tests for the L2 switch model vocabularies and records."""

from __future__ import annotations

import importlib

import pytest
from _helpers import assert_str_value


def test_l2_common_enums_are_str() -> None:
    from testprotocols.models.l2_common import StpGuard, StpMode, StpPortState

    assert_str_value(StpMode.RSTP, "rstp")
    assert_str_value(StpGuard.ROOT, "root")
    assert_str_value(StpPortState.FORWARDING, "forwarding")
    with pytest.raises(ValueError):
        StpMode("pvst")  # vendor-proprietary value is rejected


def test_stp_mode_off_is_spanning_tree_disabled() -> None:
    from testprotocols.models.l2_common import StpMode

    assert StpMode("off") is StpMode.OFF
    assert_str_value(StpMode.OFF, "off")
    # the closed vocabulary: the IEEE modes, OFF, and UNKNOWN for a mode not classified
    assert {m.value for m in StpMode} == {"stp", "rstp", "mstp", "off", "unknown"}
    # the released members keep their values and order
    assert [m.value for m in StpMode if m is not StpMode.OFF] == ["stp", "rstp", "mstp", "unknown"]


def test_mac_table_entry_fields() -> None:
    from testprotocols.models.l2_common import MacTableEntry

    e = MacTableEntry(mac="00:11:22:33:44:55", port="1", vlan=10)
    assert (e.mac, e.port, e.vlan) == ("00:11:22:33:44:55", "1", 10)


def test_switch_enums_values() -> None:
    from testprotocols.models.switch import (
        AccessPolicyType,
        AclDirection,
        AggregationMode,
        BindingSource,
        DiscoveryProtocol,
        Duplex,
        FhsScope,
        FhsTrustState,
        LinkState,
        PoePriority,
        PoeStatus,
        PortMode,
        QosTrustMode,
        StormControlType,
    )

    assert_str_value(PortMode.TRUNK, "trunk")
    # By name, so that the deprecated class is not a typed reference.
    port_admin_state = importlib.import_module("testprotocols.models.switch").PortAdminState
    assert_str_value(port_admin_state.ENABLED, "enabled")
    assert_str_value(LinkState.UP, "up")
    assert_str_value(Duplex.FULL, "full")
    assert_str_value(AggregationMode.LACP, "lacp")
    assert_str_value(PoeStatus.DELIVERING, "delivering")
    assert_str_value(PoePriority.CRITICAL, "critical")
    assert_str_value(AccessPolicyType.DOT1X, "dot1x")
    assert_str_value(AclDirection.INGRESS, "ingress")
    assert_str_value(DiscoveryProtocol.LLDP, "lldp")
    assert_str_value(StormControlType.BROADCAST, "broadcast")
    assert_str_value(QosTrustMode.DSCP, "dscp")
    assert_str_value(FhsTrustState.TRUSTED, "trusted")
    assert_str_value(FhsScope.PER_VLAN, "per_vlan")
    assert_str_value(BindingSource.STATIC, "static")
    with pytest.raises(ValueError):
        DiscoveryProtocol("cdp")  # CDP normalizes onto LLDP; not a member


def test_switch_records() -> None:
    from testprotocols.models.sdwan_appliance import RuleAction
    from testprotocols.models.switch import (
        AccessPolicy,
        AccessPolicyType,
        FhsBinding,
        LinkAggregationGroup,
        LinkState,
        LldpNeighbor,
        NtpServer,
        PoePortStatus,
        PoeStatus,
        PortStatusEntry,
        QosRule,
        StormControlConfig,
        StpPortConfig,
        SwitchAclRule,
        SwitchPort,
        VlanDef,
    )

    p = SwitchPort(name="1", mode="access")  # type: ignore[arg-type]
    assert p.mode == "access"  # StrEnum coercion: plain str accepted as member
    assert p.enabled is True and p.allowed_vlans == [] and p.isolated is False
    assert VlanDef(vlan_id=10).name == ""
    assert StpPortConfig(port="1").guard == "none"
    assert LinkAggregationGroup(name="po1", member_ports=["1", "2"]).mode == "lacp"
    assert PoePortStatus(port="1", status=PoeStatus.DELIVERING).draw_watts is None
    assert AccessPolicy(port="1", policy_type=AccessPolicyType.DOT1X).max_macs is None
    assert StormControlConfig(port="1").thresholds == {}
    r = SwitchAclRule(action=RuleAction.DENY, vlan=10)
    assert r.src_mac is None and r.dst_cidr == "any"
    assert LldpNeighbor(local_port="1", remote_system="sw2", remote_port="5").protocol == "lldp"
    assert PortStatusEntry(name="1", link_state=LinkState.UP).duplex == "auto"
    assert QosRule(name="voip", match="vlan 10").dscp is None
    assert FhsBinding(mac="aa", ip="10.0.0.1", vlan=10, port="1").source == "dynamic_snooping"
    assert NtpServer(host="10.0.0.1").prefer is False


def test_ntp_server_states_the_refusal_of_a_preferred_server() -> None:
    from testprotocols.models.switch import NtpServer

    doc = " ".join((NtpServer.__doc__ or "").split())
    assert (
        "A family that cannot mark a preferred server refuses ``prefer=True`` per value "
        '(``docs/archetypes/README.md``, "Per-value refusal"); it is never dropped.' in doc
    )
