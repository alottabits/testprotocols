"""Flow export template — the export of flow records to one collector.

In scope: one collector, the export format, the interfaces whose received traffic is exported, the
export source (an address or an interface) and the sampling rate. Out of scope: sFlow, which sends
packet samples rather than flow records, and a read of the device's flow cache. The export itself is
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
        interfaces whose received (ingress) traffic is exported. ``interfaces=()`` means that the
        export is held and no interface feeds it, never "every interface". A family that cannot hold
        such an export refuses it per value. Removal is ``set_flow_export(None)``. An interface name
        the device does not hold raises ``KeyError``, from the driver's own read before any write. A
        *collector_port* of 0 is a caller error (``ValueError``). ``source`` is a source address the
        device holds, in address form only; a family that cannot set it in that form refuses a
        non-``None`` value. *source*, *source_interface* or *sampling_rate* ``None`` writes the
        device's default: a value held from before is taken away. The driver's docstring states the
        default rate. A family that exports one protocol only refuses the others per value, as it
        does a sampling rate it cannot set and a subset of interfaces where it exports for all.
        Under each protocol a record carries at least source and destination address and port,
        protocol, input interface, packets and bytes.

        ``None`` takes away the collector port and source an earlier write set. The export's record
        fields are device-wide, and ``None`` returns them to the device's documented default.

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

        ``sampling_rate`` is the rate in effect, the device's default included, and ``1`` where
        every packet is counted. It is ``None`` only where the family holds the rate on the
        interface and no interface feeds the export. Interfaces with different rates raise the
        no-acknowledgement error naming them. ``source`` and ``source_interface`` are both ``None``
        where no source is set and the device chooses one. A source held in a form neither field
        states raises, naming it.
        """
        ...
