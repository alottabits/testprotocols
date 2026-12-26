"""Switchport configuration — the first-class object of a managed switch.

Per-port access/trunk mode, native (PVID) + allowed VLANs, enable state, voice
VLAN, and isolation. Read via a port listing; configured per whole-port object.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import SwitchPort


@runtime_checkable
class SwitchPorts(Protocol):
    """Abstract contract for per-port switchport configuration."""

    def list_ports(self) -> list[SwitchPort]:
        """Return every switchport."""
        ...

    def get_port(self, name: str) -> SwitchPort:
        """Return the port *name*. Raises KeyError if absent."""
        ...

    def set_port(self, port: SwitchPort) -> None:
        """Write the port identified by ``port.name``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        Where ``PortLink.set_port_enabled`` or ``RoutedInterfaces.set_interface`` also reaches the
        port's administrative state (``enabled``), the write is sent, every read of the state
        reports the new value, and the driver's docstring states the shared place
        (``docs/archetypes/README.md``, "Shared-object scope").
        """
        ...
