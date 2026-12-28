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

        The removal takes the object whole, settings no read reports included. It is refused only
        where the family cannot remove the object, or where the result would not read back.
        Something elsewhere that only names the VLAN (a port, a routed interface, an access-list
        binding) does not block it: what the device then does is its reaction, and a rejection is
        reported as one.
        """
        ...
