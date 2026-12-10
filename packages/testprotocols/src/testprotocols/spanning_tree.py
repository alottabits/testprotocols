"""Spanning-tree configuration — global mode/priority + per-port guards."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.l2_common import StpMode, StpPortState
from testprotocols.models.switch import StpPortConfig


@runtime_checkable
class SpanningTree(Protocol):
    """Abstract contract for spanning-tree configuration and read."""

    def set_mode(self, mode: StpMode) -> None:
        """Set the global STP mode. RSTP-only products raise unsupported-capability on MSTP.

        ``StpMode.OFF`` disables spanning tree where the plane can. It is refused per value
        (``docs/archetypes/README.md``, "Per-value refusal") where the plane has no off form,
        and by a family whose ``get_mode`` cannot report ``StpMode.OFF``, so no family
        accepts a write its paired read cannot show. ``StpMode.UNKNOWN`` is a caller error
        (``ValueError``), raised before any write.
        """
        ...

    def get_mode(self) -> StpMode:
        """Return the active STP mode: ``StpMode.OFF`` where the plane shows spanning tree
        off, ``StpMode.UNKNOWN`` for a mode the driver cannot classify."""
        ...

    def set_bridge_priority(self, priority: int) -> None:
        """Set the bridge priority (0-61440, in steps of 4096 per IEEE 802.1D)."""
        ...

    def set_port_config(self, config: StpPortConfig) -> None:
        """Apply per-port guard/edge/path-cost/priority for ``config.port``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").
        """
        ...

    def get_port_config(self, port: str) -> StpPortConfig:
        """Return the per-port STP configuration for *port*."""
        ...

    def get_port_state(self, port: str) -> StpPortState:
        """Return the observed STP state for *port*."""
        ...
