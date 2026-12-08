"""VLAN id/name registry for a managed switch.

A switch VLAN registry tracks id/name membership and port assignment; this is
distinct from an appliance VLAN surface, which pairs each VLAN with an SVI,
DHCP scope, and routing policy. Keeping them separate lets each capability
protocol stay minimal and composable.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import VlanDef


@runtime_checkable
class SwitchVlans(Protocol):
    """Abstract contract for the switch VLAN registry."""

    def list_vlans(self) -> list[VlanDef]:
        """Return every configured VLAN."""
        ...

    def create_vlan(self, vlan: VlanDef) -> None:
        """Create or rename the VLAN ``vlan.vlan_id``.

        A driver whose product treats VLANs as implicit (no first-class CRUD)
        raises unsupported-capability here.
        """
        ...

    def delete_vlan(self, vlan_id: int) -> None:
        """Delete VLAN *vlan_id*. Raises unsupported-capability where VLANs are implicit.

        A VLAN that something on the device still names is not deleted under it: where a
        port (as its access VLAN, its native VLAN, or in an allowed list that states it), a
        routed interface of the VLAN, or a binding on the VLAN names *vlan_id*, the delete is
        refused per value (``NotSupportedError`` naming the VLAN and the first such
        referrer), from the driver's own read before any write. A trunk with no allowed
        list names no VLAN and blocks no delete.
        """
        ...
