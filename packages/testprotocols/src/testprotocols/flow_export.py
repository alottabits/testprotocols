"""Flow export template — the export of flow records to one collector.

In scope: one collector, the export format, the interfaces whose received traffic is exported,
the export source address and the sampling rate. Out of scope: sFlow, which sends packet
samples rather than flow records, and a read of the device's flow cache. The export itself is
asserted by a capture toward the collector address.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import FlowExportConfig


@runtime_checkable
class FlowExport(Protocol):
    """Abstract contract for the export of flow records to one collector.

    sFlow is not a member: it sends packet samples, not flow records, and stays a driver note.
    No flow-cache read.
    """

    def set_flow_export(self, config: FlowExportConfig | None) -> None:
        """Configure the export of flow records, or remove it.

        One collector. ``set_flow_export(None)`` removes the export. ``interfaces`` are the
        interfaces whose received (ingress) traffic is exported. An empty *interfaces* is a
        caller error (``ValueError``): it does not mean every interface, unlike the empty tuples
        elsewhere in the contract that mean any; removal is ``set_flow_export(None)``. An
        interface name the device does not hold raises ``KeyError``, from the driver's own read
        before any write. A *collector_port* of 0 is a caller error (``ValueError``). ``source``
        is a source address the device holds, in address form only; a family that cannot set it
        in that form refuses a non-``None`` value. A field left ``None`` on a write reads back
        as the value the device holds, which may be the family's default. A family that exports
        one protocol only refuses the others per value, as it does a sampling rate it cannot set
        and a subset of interfaces where it exports for all. Under each protocol a record
        carries at least source and destination address and port, protocol, input interface,
        packets and bytes.

        ``None`` takes away the collector port and source address an earlier write set. The
        export's record fields are device-wide, and ``None`` returns them to the device's
        documented default.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found export where the family commits atomically, otherwise the steps applied
        before the rejection.

        ``enabled=False`` writes the export held switched off; a family whose export has no such
        switch refuses it per value.
        """
        ...

    def get_flow_export(self) -> FlowExportConfig | None:
        """Return the configured export; ``None`` when none is configured.

        An export held switched off is configured: it reads as its record with ``enabled=False``,
        never ``None``.
        """
        ...
