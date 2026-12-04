"""Switch QoS — classification rules, DSCP->CoS map, and trust mode."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import QosRule, QosTrustMode


@runtime_checkable
class SwitchQos(Protocol):
    """Abstract contract for switch QoS.

    Explicit queue-scheduler / per-port rate-limit tuning is out of scope
    (deferred); a product with limited scheduler control normalizes to
    rules + trust/map.
    """

    def set_trust_mode(self, port: str, mode: QosTrustMode) -> None:
        """Set the QoS trust mode on *port*; paired read ``get_trust_mode``."""
        ...

    def get_trust_mode(self, port: str) -> QosTrustMode:
        """Return the QoS trust mode on *port*, as ``set_trust_mode`` sets it.

        Raises ``NotSupportedError`` where the family publishes no such read.
        """
        ...

    def set_dscp_cos_map(self, mapping: dict[int, int]) -> None:
        """Replace the DSCP->CoS map; paired read ``get_dscp_cos_map``.

        Replace means that a DSCP value absent from *mapping* returns to the device default.
        A family whose unmapped value is not the device default (one that merges, or whose
        driver writes what an unmapped value becomes) says so with a ``lossy:`` line naming
        that value.

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found DSCP->CoS map where the
        family commits atomically, otherwise the steps applied before the
        rejection.
        """
        ...

    def get_dscp_cos_map(self) -> dict[int, int]:
        """Return the whole DSCP->CoS table the device holds: one entry per DSCP value 0 to
        63, defaults included.

        After a write, the keys written read as written and every other key reads the device
        default, or, on a family whose ``lossy:`` line names another unmapped value, that
        value. The read returns the shape ``set_dscp_cos_map`` takes; should the map be
        retyped to a record, both members change together.

        Raises ``NotSupportedError`` where the family publishes no such read; a family that
        holds a DSCP-to-queue table rather than a DSCP-to-CoS map raises it here.
        """
        ...

    def set_rules(self, rules: list[QosRule]) -> None:
        """Replace the ordered QoS classification rule list.

        The rules apply where the family's convention attaches them (for example
        switch-wide, on every switch of a shared network object, on the ports whose trust
        mode attaches them, or nowhere until a filter binding names them); the driver
        states where.

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found rule list where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_rules(self) -> list[QosRule]:
        """Return the QoS classification rules."""
        ...
