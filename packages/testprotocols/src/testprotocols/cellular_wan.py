"""Cellular WAN template — the state of a cellular data link, read only.

In scope: the read of registration, operator, technology, signal, access-point name and
session. Out of scope: every cellular write; disabling the interface is
``RoutedInterfaces.set_interface``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import CellularState


@runtime_checkable
class CellularWan(Protocol):
    """Abstract contract for the read of a router's cellular data links.

    Composed by the ``CellularRouterDevice`` tier.
    """

    def get_cellular_state(self, interface: str) -> CellularState:
        """Return the state of the cellular data link on *interface*.

        *interface* is the cellular data interface as the family names it, the one
        ``RoutedInterfaces`` lists; the driver finds its modem. Raises ``KeyError`` if no such
        interface exists.

        Every field is ``None`` where the family, or the technology in use, reports none.
        ``technology`` is that of the data session; ``NR`` is any 5G connection, standalone or
        not. ``nr_standalone`` is ``None`` where the family does not publish the mode in a read,
        never derived from a configured mode setting.

        No write: disabling the interface is ``RoutedInterfaces.set_interface``.
        """
        ...
