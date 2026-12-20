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
        The removal is refused per value while the process holds a setting no read reports, naming
        it, a configured router ID that no member of the family reads included, or state the read
        cannot state; there is no way out through the contract (``docs/archetypes/README.md``, "A
        device can hold such text all the same"). A driver that
        removed the process on ``enabled=False`` in 0.13.0 and earlier sends that same form on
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
        says is shared beyond the managed object is read and never written:
        ``set_ospf_config(None)`` leaves it, a write whose value differs from the held one is
        refused per value naming the effect, and a write whose value equals it is sent without it.
        A write equal to the held state sends nothing, also where the family refuses its value per
        value.

        ``router_id`` is the configured router ID of the OSPF context (``OspfConfig``); a write of
        ``""`` where the context holds none writes none. On a family whose BGP and OSPF read one
        device setting, a write that would change what ``Bgp.get_configured_bgp_router_id``
        reports is refused per value while the other protocol's process is held, naming
        ``set_configured_bgp_router_id``. With the other process absent, the write is sent, and
        the driver's docstring states that the setting is shared.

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
        """Return the state of every OSPF neighbour (operational read).

        A family that prints the state with a designated-router role reports the state alone.
        ``uptime_seconds`` is the up time the family prints for the adjacency, and
        ``uptime_start`` says what started that clock; with ``UptimeStart.ESTABLISHED`` it is
        the time since the adjacency was last established (it reached ``FULL``, or
        ``TWO_WAY`` where that is its final state). Both are ``None`` while it is not
        established, and where the family prints no such time. ``address`` and ``interface``
        are each ``None`` where the family does not print them. A family with no neighbour
        read refuses the member.
        """
        ...
