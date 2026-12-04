"""Port link template — the configured speed, duplex and negotiation of a physical port.

In scope: the write and the read of a port's configured link setting. The negotiated result
is the ``PortStatus`` read; this capability does not repeat it.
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

    def get_port_link(self, port: str) -> PortLinkConfig:
        """Return the configured link setting of *port*; raises ``KeyError`` if absent.

        This is the configured setting; the negotiated result stays on ``PortStatus``. A port left
        at its default reads ``auto_negotiate=True`` with both values ``None``.
        """
        ...
