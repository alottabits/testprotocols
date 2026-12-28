"""First-hop security — DHCP snooping + Dynamic ARP Inspection.

Rogue-DHCP control is the DHCP-snooping *intent*: divergent vendor shapes
(server allow/block, port-trust snooping, IMPB) normalize onto one surface.
Per-port trust / rate-limit / binding-table read are optional sub-methods; a
driver lacking one raises unsupported-capability rather than failing the
baseline. IP Source Guard is a deferred optional extension (see GAPS.md).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import BindingSource, FhsBinding, FhsScope, FhsTrustState


@runtime_checkable
class FirstHopSecurity(Protocol):
    """Abstract contract for DHCP snooping + Dynamic ARP Inspection."""

    def set_dhcp_snooping(self, scope: FhsScope, enabled: bool, vlan: int | None = None) -> None:
        """Enable/disable DHCP snooping globally or per-VLAN. A switch-wide-only
        product refuses ``PER_VLAN`` per value (``docs/archetypes/README.md``,
        "Per-value refusal").

        ``FhsScope.PER_VLAN`` with ``vlan=None`` is a caller error, raised before that
        refusal (``docs/archetypes/README.md``, "Caller error"). The global scope is switch-wide,
        the VLANs created later included: where the plane has no switch-wide form, ``GLOBAL`` is
        refused per value (``docs/archetypes/README.md``, "Reads back"). Paired read:
        ``get_dhcp_snooping``.
        """
        ...

    def get_dhcp_snooping(self, scope: FhsScope, vlan: int | None = None) -> bool:
        """Return whether DHCP snooping is switched on at *scope* (and *vlan*); paired read of
        ``set_dhcp_snooping``. ``FhsScope.PER_VLAN`` with ``vlan=None`` is a caller error. A
        family that publishes no read raises ``NotSupportedError``.

        Per VLAN, the read is that VLAN's own setting: a global setting that is off plays no
        part in it. ``True`` when it is switched on, ``False`` otherwise.
        """
        ...

    def set_dhcp_snooping_trust(self, port: str, trust: FhsTrustState) -> None:
        """Set the per-port snooping trust state. Optional — unsupported-capability
        where the product has no per-port trust (e.g. MAC allow/block only)."""
        ...

    def get_dhcp_bindings(self) -> list[FhsBinding]:
        """Return the snooping binding table. Optional — unsupported-capability
        where no binding table is published. An entry whose source the device does not give is
        reported with ``BindingSource.UNKNOWN``."""
        ...

    def set_dai(
        self,
        scope: FhsScope,
        enabled: bool,
        vlan: int | None = None,
        binding_source: BindingSource = BindingSource.DYNAMIC_SNOOPING,
    ) -> None:
        """Enable/disable Dynamic ARP Inspection. Products without DAI raise
        unsupported-capability. ``binding_source=BindingSource.UNKNOWN`` is a ``ValueError``, before
        anything is sent.

        ``FhsScope.PER_VLAN`` with ``vlan=None`` is a caller error, raised before any
        per-value refusal of the call (``docs/archetypes/README.md``, "Caller error"). The
        global scope is switch-wide, the VLANs created later included: where the plane has no
        switch-wide form, ``GLOBAL`` is refused per value (``docs/archetypes/README.md``, "Reads
        back"). Paired read: ``get_dai``.
        """
        ...

    def get_dai(self, scope: FhsScope, vlan: int | None = None) -> bool:
        """Return whether Dynamic ARP Inspection is switched on at *scope* (and *vlan*); paired
        read of ``set_dai``. ``FhsScope.PER_VLAN`` with ``vlan=None`` is a caller error. A
        family that publishes no read raises ``NotSupportedError``.

        Per VLAN, the read is that VLAN's own setting: a global setting that is off plays no
        part in it. ``True`` when it is switched on, ``False`` otherwise.
        """
        ...

    def set_arp_trust(self, port: str, trust: FhsTrustState) -> None:
        """Set the per-port ARP-inspection trust state. Optional — unsupported-capability
        where the product has no per-port ARP trust."""
        ...
