"""OSPF dynamic-routing configuration (one configuration record)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch_routing import OspfConfig, OspfNeighborStatus


@runtime_checkable
class Ospf(Protocol):
    """Abstract contract for OSPF configuration.

    A product that runs OSPF only on a gateway (not the L3 switch) raises
    unsupported-capability.
    """

    def set_ospf_config(self, config: OspfConfig | None) -> None:
        """Write the OSPF configuration *config*; ``None`` removes the process.

        The reported fields are written; an object in the record is created or updated in place,
        one absent is removed only if the read reports it; unreported parameters keep their
        values (``docs/archetypes/README.md``, "Read and write reach").

        Reading the configuration back (``get_ospf_config``) reports areas and interfaces in no
        particular order; a device that renders area IDs dotted reports ``0`` as ``0.0.0.0``; and a
        device that derives areas from its interfaces reports an area for every area an interface
        names, whatever the interface statement's own state.

        ``set_ospf_config(None)`` removes the process; on a device that holds none it sends nothing.
        The removal takes the object whole, settings no read reports included. It is refused only
        where the family cannot remove the object, or where the result would not read back. A driver
        that removed the process on ``enabled=False`` in 0.13.0 and earlier sends that same form on
        ``None``, so that no family loses its way to remove a process. Where the family holds the
        router ID outside the process (the shared router ID, see ``router_id`` below),
        ``set_ospf_config(None)`` does not remove it, and the shared ID stays for the other
        protocol. On a family whose interface-level OSPF settings stay on the interfaces after the
        process is removed, ``set_ospf_config(None)`` also removes those its read reports, so that
        no OSPF setting the record reported is left behind. There the removal takes two steps, the
        process and then each interface's OSPF lines; a step rejected raises naming it, the driver
        puts nothing back, and the state is the steps applied before it.

        ``enabled=False`` means one thing on every family: the process is held and switched off.
        Written on a device with no process, it creates the process switched off. A family that
        cannot hold a switched-off process (its cited pages show no off form, or the device has
        none) refuses ``enabled=False`` per value (``NotSupportedError``), naming
        ``set_ospf_config(None)`` as the removal.

        On a family whose OSPF process is an object that always exists and whose never-configured
        state is on no cited page, ``set_ospf_config(None)`` is refused per value
        (``NotSupportedError``) and the read never returns ``None``; the family's driver states the
        gap, naming the page or device check that closes it. A setting the family's documentation
        says is shared beyond the managed object is written like any other field, and the driver's
        docstring states its reach (``docs/archetypes/README.md``, "Shared-object scope");
        ``set_ospf_config(None)`` leaves it, and a write whose value equals the held one is sent
        without it. A write equal to the held state sends nothing, also where the family refuses its
        value per value.

        ``router_id`` is the configured router ID of the OSPF context (``OspfConfig``); a write of
        ``""`` where the context holds none writes none. On a family whose BGP and OSPF read one
        device setting, the write is sent whether or not the other protocol's process is held:
        ``Bgp.get_configured_bgp_router_id`` reports the new value too, and the driver's docstring
        states that the setting is shared (``docs/archetypes/README.md``, "Shared-object scope").

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found OSPF configuration where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_ospf_config(self) -> OspfConfig | None:
        """Return the OSPF configuration; ``None`` where the device holds no OSPF process.

        Every interface statement and every area the process holds is reported, whatever its own
        state.

        On a family whose OSPF process is an object that always exists and whose never-configured
        state is on no cited page, the read never returns ``None`` (``set_ospf_config`` states the
        gap).

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, an OSPF process beside the one read (another number, version or
        routing instance), or an interface whose subnet the configuration does not state, is left
        out of this read, for now; the driver's docstring says so. Where the device holds only such
        a process and its management interface shows it, the read raises the no-acknowledgement
        error naming it, never returning ``None``, and ``set_ospf_config(None)`` fails there too. On
        the families the same entry counts for a process of another virtual device that the
        interface does not show, neither ``None`` nor a removal that returns rules such a process
        out.
        """
        ...

    def get_ospf_router_id(self) -> str | None:
        """Return the running OSPF router ID.

        The router ID the OSPF process runs with, configured or chosen by the device; ``None``
        where no OSPF process runs. A read only; a family whose cited pages show no such output
        refuses the member (``NotSupportedError``).
        """
        ...

    def get_ospf_neighbors(self) -> list[OspfNeighborStatus]:
        """Return the state of every OSPF neighbour but those named below (operational read).

        A family that prints the state with a designated-router role reports the state alone.
        ``uptime_seconds`` is the up time the family prints for the adjacency, and
        ``uptime_start`` says what started that clock; with ``UptimeStart.ESTABLISHED`` it is
        the time since the adjacency was last established (it reached ``FULL``, or
        ``TWO_WAY`` where that is its final state). Both are ``None`` while it is not
        established, and where the family prints no such time. ``address`` and ``interface``
        are each ``None`` where the family does not print them. A family with no neighbour
        read refuses the member.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a neighbour of the OSPF version the driver does not read is left out
        of this read, for now; the driver's docstring says so.
        """
        ...
