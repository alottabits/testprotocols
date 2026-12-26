"""BGP template — WAN edge (twin and managed appliance).

Defines the abstract contract for a WAN edge's BGP: one configuration record
(local AS + neighbors + advertised networks), written within its read's reach
(``docs/archetypes/README.md``, "Read and write reach"), plus operational
reads of neighbor session state and learned prefixes.

The config/read split is deliberate and per-method: the configuration write
and its paired configuration read are universal across the reviewed
management planes, while the two *operational* reads are not — a product
without a published BGP state read raises unsupported-capability on those
methods rather than approximating.

In scope: BGP process configuration (one record, idempotent; ``None`` for no
process), the router IDs (the one the process runs with, the one configured for
BGP, the device-wide one), neighbor session status, learned-prefix read.

Out of scope: RIB reads (see ``router``), static routes (see
``static_routes``), route maps / filters / per-neighbor policy (grow on
evidence), and other dynamic routing protocols (no driving test).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import BgpConfig, BgpPeerStatus
from testprotocols.models.wan_edge import RouteEntry


@runtime_checkable
class Bgp(Protocol):
    """Abstract contract for a WAN edge's BGP configuration and state."""

    def set_bgp_config(self, config: BgpConfig | None) -> None:
        """Write the BGP configuration *config* (idempotent); ``None`` removes the process.

        The reported fields are written; an object in the record is created or updated in place,
        one absent is removed only if the read reports it; unreported parameters keep their
        values (``docs/archetypes/README.md``, "Read and write reach").

        Reading the configuration back (``get_bgp_config``) reports the neighbours and the
        advertised networks in no particular order.

        ``set_bgp_config(None)`` removes the process; on a device that holds none it sends nothing.
        The removal takes the object whole, settings no read reports included. It is refused only
        where the family cannot remove the object, or where the result would not read back. A driver
        that removed the process on ``enabled=False`` in 0.13.0 and earlier sends that same form on
        ``None``, so that no family loses its way to remove a process. Where the family holds the
        configured BGP router ID in the BGP process, ``set_bgp_config(None)`` removes it with the
        process, and ``get_configured_bgp_router_id()`` then reads ``None``; where the family holds
        the router ID outside the process (the shared router ID, see
        ``set_configured_bgp_router_id``), neither ``set_bgp_config(None)`` nor
        ``set_ospf_config(None)`` removes it, and the shared ID stays for the other protocol. Where
        the family holds the local AS number as a device-wide setting that BGP uses (and
        ``as_number`` reports), removing BGP leaves it.

        ``enabled=False`` means one thing on every family: the process is held and switched off.
        Written on a device with no process, it creates the process switched off. A family that
        cannot hold a switched-off process (its cited pages show no off form, or the device has
        none) refuses ``enabled=False`` per value (``NotSupportedError``), naming
        ``set_bgp_config(None)`` as the removal. On a family whose only off state carries AS 0,
        ``enabled=False`` is accepted with AS 0 (so a read value can be written back) and refused
        per value with any other AS.

        On a family whose BGP process is an object that always exists and whose never-configured
        state is on no cited page, ``set_bgp_config(None)`` is refused per value
        (``NotSupportedError``) and the read never returns ``None``; the family's driver states the
        gap, naming the page or device check that closes it. On a family on which no operation
        removes the BGP process (its pages describe an omitted part as following an inherited
        profile), ``set_bgp_config(None)`` is refused per value too. A setting the family's
        documentation says is shared beyond the managed object is written like any other field, and
        the driver's docstring states its reach (``docs/archetypes/README.md``, "Shared-object
        scope"); ``set_bgp_config(None)`` leaves it, and a write whose value equals the held one is
        sent without it. A write equal to the held state sends nothing, also where the family
        refuses its value per value. Where ``advertised_networks`` is the list the overlay's
        advertisement also reads (``SiteToSiteVpn.set_vpn_config``), the write is sent,
        ``get_vpn_config`` then reports the new flags too, and the driver's docstring states the
        shared place.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found BGP configuration where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_bgp_config(self) -> BgpConfig | None:
        """Return the stored BGP configuration (the paired read of the write).

        ``None`` where the device holds no BGP process. Every neighbour the process holds is
        listed, whatever its own state (``BgpNeighbor.enabled``, ``ipv4_unicast``). On a family
        whose BGP process is an object that always exists and whose never-configured state is on
        no cited page, the read never returns ``None`` (``set_bgp_config`` states the gap). On a
        family whose only off state carries AS 0, a record with AS 0 that holds neighbours or
        networks reads switched off, never ``None``.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a BGP process or neighbour beside the ones read (another routing
        instance or driver group), or an advertised network the device holds as a filter that covers
        more than that network, is left out of this read, for now; the driver's docstring says so.
        Where the device holds only such a process and its management interface shows it, the read
        raises the no-acknowledgement error naming it, never returning ``None``, and
        ``set_bgp_config(None)`` fails there too. On the families the same entry counts for a
        process of another virtual device that the interface does not show, neither ``None`` nor a
        removal that returns rules such a process out.
        """
        ...

    def get_bgp_router_id(self) -> str | None:
        """Return the router ID the BGP process runs with, configured or chosen by the device.

        ``None`` where no BGP process runs. A read only; a family whose cited pages show no such
        output refuses the member (``NotSupportedError``).
        """
        ...

    def get_configured_bgp_router_id(self) -> str | None:
        """Return the router ID configured for BGP; ``None`` where none is configured.

        A family whose cited pages do not show the setting refuses the member
        (``NotSupportedError``), as it refuses ``set_configured_bgp_router_id``. On a family where
        the configured BGP router ID is a setting of the BGP process, a device with no BGP process
        reads ``None`` (none can be configured). Where the family also holds a router ID in the BGP
        context of its own, which BGP uses before a device-wide one that OSPF also falls back to,
        the configured BGP router ID is that one; the device-wide one is read through
        ``get_device_router_id``. On a family whose BGP and OSPF read one device setting,
        ``OspfConfig.router_id`` and ``get_configured_bgp_router_id()`` both report it, and the
        read reports the held ID with or without a BGP process.
        """
        ...

    def set_configured_bgp_router_id(self, router_id: str | None) -> None:
        """Write the router ID configured for BGP, *router_id*; ``None`` removes the configured one.

        A family whose cited pages do not show the setting refuses the member
        (``NotSupportedError``). An address that is not an IPv4 dotted quad is malformed
        (``ValueError``), as for ``OspfConfig.router_id``.

        On a family where the configured BGP router ID is a setting of the BGP process and no BGP
        process is held, a write of ``None`` sends nothing and is accepted, so the found value
        written back restores it, and a value is refused before it starts, naming
        ``set_bgp_config`` (``docs/archetypes/README.md``, "No side effects"). On a family that
        holds the router ID outside the process, the write is sent with no BGP process held, and
        ``None`` removes it there too.

        On a family whose BGP and OSPF read one device setting, the write is sent whether or not the
        other protocol's process is held: ``get_ospf_config`` reports the new value too, and the
        driver's docstring states that the setting is shared (``docs/archetypes/README.md``,
        "Shared-object scope"). This holds on a family whose one device-wide router ID both
        protocols read and neither holds one of its own.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found configured BGP router ID where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def get_device_router_id(self) -> str | None:
        """Return the router ID configured device-wide, outside any one protocol's context.

        The ID as configured; ``None`` where none is configured. The ID BGP runs with is
        ``get_bgp_router_id()``. The member is implemented on every family whose cited pages show
        such a device-wide setting, also where another member reports the same setting, and
        refused (``NotSupportedError``) where they show none, until a page shows one. OSPF falls
        back to the same setting on some families, and ``OspfConfig.router_id`` reports the OSPF
        instance's own setting only, ``""`` where it holds none (the exception for a family with
        one device-wide router ID is stated on ``OspfConfig``), so this member is where the
        fallback is read. On a family whose BGP and OSPF read one device-wide router ID,
        ``set_ospf_config`` and ``set_configured_bgp_router_id`` write it; elsewhere no member of
        this contract writes it.
        """
        ...

    def get_bgp_neighbors(self) -> list[BgpPeerStatus]:
        """Return the operational status of every configured neighbor.

        Every configured neighbour is listed, whatever its own state or the process's.

        Operational read — products without a published BGP state read
        raise unsupported-capability rather than approximating.
        """
        ...

    def get_learned_routes(self) -> list[RouteEntry]:
        """Return BGP-learned prefixes (operational read; same convention).

        ``gateway`` carries the peer next-hop; ``interface`` may be empty
        when not reported.
        """
        ...


@runtime_checkable
class BgpWhiteBox(Bgp, Protocol):
    """White-box extension of Bgp: operator levers with no intent-level equivalent.

    Drivers with exec-level access to the device satisfy it; drivers that only
    reach an intent-level management plane satisfy the base ``Bgp`` alone.
    Tests that need a lever pin against ``BgpWhiteBox`` and accept the
    collection-skip on drivers that do not satisfy it (LEVELS.md).
    """

    def reset_session(self, peer: str) -> None:
        """Hard-reset the BGP session to *peer* (its neighbour address).

        The session drops and re-establishes; learned routes are withdrawn and
        re-learned. Raises KeyError if *peer* is not a configured neighbour.
        """
        ...
