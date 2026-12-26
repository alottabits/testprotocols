"""Port link template — the configured speed, duplex and negotiation of a physical port, and its
administrative state.

In scope: the write and the read of a port's configured link setting, and the write of the
port's administrative state (its read is ``PortStatus``). The negotiated result is the
``PortStatus`` read; this capability does not repeat it.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import PortLinkConfig


@runtime_checkable
class PortLink(Protocol):
    """Abstract contract for the link settings of physical ports."""

    def set_port_link(self, port: str, config: PortLinkConfig) -> None:
        """Set the speed, duplex and negotiation of *port*.

        *port* is a port name as ``PortStatus`` lists it; raises ``KeyError`` if absent. With
        ``auto_negotiate=True``, both values ``None`` negotiates freely and a set value is the only
        one advertised. ``auto_negotiate=False`` forces the port to the speed and duplex given;
        both are then required (``ValueError``). ``Duplex.AUTO`` is refused (``ValueError``). A
        speed the port cannot run, or a combination the family cannot express, is refused per
        value.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found link setting of *port* where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def set_port_enabled(self, port: str, enabled: bool) -> None:
        """Switch *port* off (``False``) or on (``True``), and nothing else.

        *port* is a port name as ``PortStatus`` lists it; raises ``KeyError`` for a port
        ``PortStatus`` does not list. Paired read:
        ``PortStatus.get_port_status(port).admin_enabled``. Refused per value
        (``NotSupportedError``, before anything is sent): ``False`` on a family whose port has no
        such setting; any value on a family whose read gives ``None``. Where ``RoutedInterfaces`` or
        ``SwitchPorts`` also reaches the port's setting (``RoutedInterface.enabled``,
        ``SwitchPort.enabled``), the write is sent, every read reports the new state, and the
        driver's docstring states the shared place (``docs/archetypes/README.md``, "Shared-object
        scope").

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found administrative state of *port* where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_port_link(self, port: str) -> PortLinkConfig:
        """Return the configured link setting of *port*; raises ``KeyError`` if absent.

        This is the configured setting; the negotiated result stays on ``PortStatus``. A port left
        at its default reads ``auto_negotiate=True`` with both values ``None``.
        """
        ...
