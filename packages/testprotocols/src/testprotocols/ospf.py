"""OSPF dynamic-routing configuration (one configuration record)."""

from __future__ import annotations

from typing import Protocol, overload, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.switch_routing import (
    OspfConfig,
    OspfNeighborStatus,
    OspfProcess,
    OspfVersion,
)


@runtime_checkable
class Ospf(Protocol):
    """Abstract contract for OSPF configuration.

    A product that runs OSPF only on a gateway (not the L3 switch) raises
    unsupported-capability.

    A device can hold several OSPF processes. This contract names one by ``(vrf, version)``: the
    routing instance it serves and its OSPF version. The device's own process ID or name is a label
    (``OspfProcess.device_id``), never an argument.

    *vrf* is in the vocabulary of ``RouteEntry.vrf``; ``None`` is the instance the driver works in
    by default, which its docstring names; it has no other name here (``docs/archetypes/README.md``,
    "One meaning of ``vrf``"). The empty string is malformed (``ValueError``). An instance the
    device does not hold raises ``KeyError``, from the driver's own read before any write; no member
    creates one. A family that runs no OSPF process per instance refuses every non-``None`` *vrf*
    per value, and so does a driver that does not reach one yet, which its docstring states.

    *version* is named by the caller. ``get_ospf_config`` alone still takes a call without it, for a
    deprecation period. A version the family does not read is refused per value.

    ``OspfVersion.V2`` selects the OSPFv2 process, and ``OspfVersion.V3`` the OSPFv3 instance that
    carries IPv6 unicast. OSPFv3 can carry other address families, each in an instance of its own
    (RFC 5838), or in a block of its own inside one process. ``list_ospf_processes`` lists each of
    them, with its ``OspfProcess.address_family``. No other member reads, writes or removes one, and
    none of its own settings or neighbours appears in the answer for ``V3``.

    Where the device holds two processes that answer to one ``(vrf, version)``,
    ``list_ospf_processes`` lists both, and every read of that key raises the no-acknowledgement
    error naming both by ``device_id``. An OSPFv3 instance for another address family does not
    answer to the key.
    """

    def list_ospf_processes(self) -> list[OspfProcess]:
        """Return every OSPF process the device holds, switched off or not, in no particular order.

        One entry per ``(vrf, version, address_family)`` and process: two processes of one key are
        two entries. Where one device process serves several instances or address families, each is
        an entry, with the same ``device_id``. An OSPFv3 entry whose ``address_family`` is neither
        ``IPV6_UNICAST`` nor ``NONE`` is held, and no other member reaches it; one with ``NONE`` may
        be filled by a configuration for ``V3``, and ``set_ospf_config`` says where. On a family
        whose OSPFv3 has no address family setting, every OSPFv3 entry is ``IPV6_UNICAST``. On a
        family whose OSPFv3 process holds a block for each address family, a process with no block
        is one entry, with ``NONE``. The listing does not raise because a process holds something
        ``OspfConfig`` cannot state. An empty list means the device holds no OSPF process.

        Where one management interface serves several devices, the list holds the processes of the
        device the driver manages. A process that only another device can run is that device's and
        is not listed.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a process of another virtual device or logical system, which no
        *vrf* names, or an OSPFv3 process the family's pages do not show how to list, is left out of
        this read, for now; the driver's docstring says so. Where the list would be empty and the
        management interface shows a process left out, the read raises the no-acknowledgement error
        naming it; where the interface does not show it, an empty list does not rule one out.
        """
        ...

    @overload
    def set_ospf_config(
        self,
        config: OspfConfig,
        *,
        vrf: str | None = None,
        version: OspfVersion | None = None,
    ) -> None: ...
    @overload
    def set_ospf_config(
        self, config: None, *, vrf: str | None = None, version: OspfVersion
    ) -> None: ...
    def set_ospf_config(
        self,
        config: OspfConfig | None,
        *,
        vrf: str | None = None,
        version: OspfVersion | None = None,
    ) -> None:
        """Write *config* to the OSPF process of *vrf* and ``config.version``; ``None`` removes a
        process.

        Only that process is written. A held process of the other version, or of another instance,
        stays as it is: writing an OSPFv3 configuration leaves a held OSPFv2 process alone, and
        ``get_ospf_config(version=OspfVersion.V3)`` reads the written one back. *version* may be
        left out when *config* is given; one that differs from ``config.version`` is a
        ``ValueError``.

        ``set_ospf_config(None, version=...)`` removes the process of *vrf* and *version*, and every
        one where two answer to that key. *version* is required with ``None``: left out, the call is
        a ``ValueError`` and nothing is sent, whatever the device holds. Where no such process is
        held it sends nothing, also when the device holds processes of other instances. Where one
        device process serves several instances or address families, only the part selected is
        removed. A configuration for a key two held processes answer to raises the
        no-acknowledgement error, naming both, and nothing is sent.

        The answer is for the selected instance of the virtual device the driver manages: a process
        of another virtual device or logical system is neither reported nor removed, and where the
        management interface does not show it the driver cannot name it, so neither ``None`` nor a
        removal that returns rules one out.

        An OSPFv3 instance or block for another address family than IPv6 unicast, or for an unstated
        one, is not written, created or removed. A write or a removal that the family could only
        send by removing one is refused per value (``NotSupportedError``), naming it, and nothing is
        sent. Where one OSPFv3 process serves several address families, a setting it holds once for
        all of them (the router ID or the switch, where the family holds it there) is shared: a
        write for ``V3`` that changes it changes it for the others too, and the driver's docstring
        names those settings.

        An OSPFv3 process that holds no address family (``OspfAddressFamily.NONE``) answers to no
        key, and a removal leaves it as held. Where no process answers to the key of a configuration
        for ``V3`` and the instance holds one such process, the write fills it: it adds the IPv6
        unicast address family, and the process answers to the key from then on. ``None`` then
        removes that process whole: the state it was found in, without an address family, is not put
        back. Where two could take it, the write raises the no-acknowledgement error, naming both,
        and nothing is sent. On a family whose form for IPv6 does not enter such a process, the
        write creates a process as usual, and the driver's docstring says so.

        A new process gets the family's usual process number where that is free, and otherwise the
        lowest free one; the driver's docstring states it. A held process is found by its instance
        and version, not by its number.

        The reported fields are written; an object in the record is created or updated in place, one
        absent is removed only if the read reports it; unreported parameters keep their values
        (``docs/archetypes/README.md``, "Read and write reach"). An area left out goes whole, with
        settings no field states.

        A write that adds or removes a network statement is sent, also while an interface is
        unplaced: that interface may join or leave OSPF with it. ``OspfConfig.unplaced_interfaces``
        names it before and after the write.

        Reading the configuration back (``get_ospf_config``) reports areas and interfaces in no
        particular order; area IDs read in the dotted form; and a device that derives areas from its
        interfaces reports an area for every area an interface names, whatever the interface
        statement's own state.

        The removal takes the object whole, settings no read reports included. It is refused only
        where the family cannot remove the object or could only by removing an OSPFv3 part for
        another address family (above), or where the result would not read back. A driver that
        removed the process on ``enabled=False`` in 0.13.0 and earlier sends that same form on
        ``None``, so that no family loses its way to remove a process. A router ID configured
        outside the process (``Bgp.get_device_router_id``) stays. On a family whose interface-level
        OSPF settings stay on the interfaces after the process is removed, ``set_ospf_config(None,
        version=...)`` also removes those its read reports, so that no OSPF setting the record
        reported is left behind. There the removal takes several steps; a step rejected raises
        naming it, the driver puts nothing back, and the state is the steps applied before it.

        ``enabled=False`` means one thing on every family: the process is held and switched off.
        Written where the instance holds no process of that version, it creates the process switched
        off. A family that cannot hold a switched-off process (its cited pages show no off form, or
        the device has none) refuses ``enabled=False`` per value (``NotSupportedError``), naming
        ``set_ospf_config(None, version=...)`` as the removal.

        On a family whose OSPF process is an object that always exists and whose never-configured
        state is on no cited page, ``set_ospf_config(None, version=...)`` is refused per value
        (``NotSupportedError``) and the read never returns ``None``; the family's driver states the
        gap, naming the page or device check that closes it. A setting the family's documentation
        says is shared beyond the managed object is written like any other field, and the driver's
        docstring states its reach (``docs/archetypes/README.md``, "Shared-object scope");
        ``set_ospf_config(None, version=...)`` leaves it, and a write whose value equals the held
        one is sent without it. A write equal to the held state sends nothing, also where the family
        refuses its value per value.

        ``router_id`` is the configured router ID of the OSPF context (``OspfConfig``); a write of
        ``""`` where the context holds none writes none. On a family whose OSPF holds no router ID
        of its own, any other value is refused per value, naming ``Bgp.set_device_router_id``.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found OSPF configuration where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    @overload
    @deprecated(
        "Deprecated: the call without *version*; pass *version*. At removal *version* becomes"
        " required. Removal not before the first release 6 months after the release that"
        " deprecates it.",
        category=None,
    )
    def get_ospf_config(
        self, *, vrf: str | None = None, version: None = None
    ) -> OspfConfig | None: ...
    @overload
    def get_ospf_config(
        self, *, vrf: str | None = None, version: OspfVersion
    ) -> OspfConfig | None: ...
    def get_ospf_config(
        self, *, vrf: str | None = None, version: OspfVersion | None = None
    ) -> OspfConfig | None:
        """Return the configuration of one OSPF process, selected by *vrf* and *version*; ``None``
        where the device holds no such process.

        Processes of other instances, of the other version and of another OSPFv3 address family do
        not change the answer; ``list_ospf_processes`` shows them.

        Without *version* the read takes the OSPFv2 process of the instance where one is held, and
        otherwise the OSPFv3 one, on every family; ``OspfConfig.version`` says which. Where the only
        process held for that instance is one the driver or this contract cannot read, that call
        raises the no-acknowledgement error naming it, never ``None``.

        The answer is for the selected instance of the virtual device the driver manages: a process
        of another virtual device or logical system is neither reported nor removed, and where the
        management interface does not show it the driver cannot name it, so neither ``None`` nor a
        removal that returns rules one out.

        Every interface statement and every area the process holds is reported, whatever its own
        state.

        On a family whose OSPF process is an object that always exists and whose never-configured
        state is on no cited page, the read never returns ``None`` (``set_ospf_config`` states the
        gap).

        Where the device holds a process of the selection in a form the driver cannot read, the read
        raises the no-acknowledgement error naming it, never returning ``None``, and
        ``set_ospf_config(None, version=...)`` removes it or fails naming it, never returning as if
        none were held.

        An interface for which the configuration does not tell whether the process runs on it is
        named in ``OspfConfig.unplaced_interfaces``; the read does not raise for such an interface.

        Deprecated: the call without *version*; pass *version*. At removal *version* becomes
        required. Removal not before the first release 6 months after the release that deprecates
        it.
        """
        ...

    def get_ospf_router_id(self, *, vrf: str | None = None, version: OspfVersion) -> str | None:
        """Return the running OSPF router ID.

        The router ID the OSPF process runs with, configured or chosen by the device, also where the
        process fell back to the device-wide one (``Bgp.get_device_router_id``). *vrf* and *version*
        select the process, as for ``get_ospf_config``; ``None`` where no such process runs. A read
        only; a family whose cited pages show no such output refuses the member
        (``NotSupportedError``).
        """
        ...

    def get_ospf_neighbors(
        self, *, vrf: str | None = None, version: OspfVersion
    ) -> list[OspfNeighborStatus]:
        """Return the state of every OSPF neighbour of one process (operational read).

        *vrf* and *version* select the process, as for ``get_ospf_config``; neighbours of other
        processes, and of an OSPFv3 instance for another address family, are never in the list. An
        empty list means the device reports no neighbour for that selection.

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
