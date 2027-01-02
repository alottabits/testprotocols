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

In scope: the listing of the BGP processes held, the configuration of the
process of one routing instance (one record, idempotent; ``None`` for no
process), the router IDs (the one the process runs with, the one configured for
BGP, the device-wide one), neighbor session status, learned-prefix read.

Out of scope: RIB reads (see ``router``), static routes (see
``static_routes``), route maps / filters / per-neighbor policy (grow on
evidence), and other dynamic routing protocols (no driving test).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import BgpConfig, BgpPeerStatus, BgpProcess
from testprotocols.models.wan_edge import RouteEntry


@runtime_checkable
class Bgp(Protocol):
    """Abstract contract for a WAN edge's BGP configuration and state.

    A device can hold a BGP process for each routing instance. This contract names one by *vrf*, in
    the vocabulary of ``RouteEntry.vrf``; ``None`` is the instance the driver works in by default,
    which its docstring names; it has no other name here (``docs/archetypes/README.md``, "One
    meaning of ``vrf``"). The empty string is malformed (``ValueError``). An instance the device
    does not hold raises ``KeyError``, from the driver's own read before any write; no member
    creates one. A family that runs no BGP process per instance refuses every non-``None`` *vrf* per
    value, and so does a driver that does not reach one yet, which its docstring states.

    Where the device holds two processes of one instance, ``list_bgp_processes`` lists both, and
    every read of that instance raises the no-acknowledgement error naming both by ``device_id``.
    """

    def list_bgp_processes(self) -> list[BgpProcess]:
        """Return every BGP process the device holds, switched off or not, in no particular order.

        One entry per process: two processes of one instance are two entries. On a family with one
        process for all instances, the main table's entry is the process itself, and each instance
        it holds a section for is an entry of its own. The listing does not raise because a process
        holds something ``BgpConfig`` cannot state. An empty list means the device holds no BGP
        process.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a process of another virtual device or logical system, which no
        *vrf* names, is left out of this read, for now; the driver's docstring says so. Where the
        list would be empty and the management interface shows a process left out, the read raises
        the no-acknowledgement error naming it; where the interface does not show it, an empty list
        does not rule one out.
        """
        ...

    def set_bgp_config(self, config: BgpConfig | None, *, vrf: str | None = None) -> None:
        """Write *config* to the BGP process of *vrf* (idempotent); ``None`` removes that process.

        Only that process is written. ``set_bgp_config(None)`` removes the process of *vrf*, and
        every one where two answer to it. Where none is held it sends nothing, also when the device
        holds processes of other instances. A configuration for an instance two held processes
        answer to raises the no-acknowledgement error, naming both, and nothing is sent.

        The answer is for the selected instance of the virtual device the driver manages: a process
        of another virtual device or logical system is neither reported nor removed, and where the
        management interface does not show it the driver cannot name it, so neither ``None`` nor a
        removal that returns rules one out.

        The reported fields are written; an object in the record is created or updated in place,
        one absent is removed only if the read reports it; unreported parameters keep their
        values (``docs/archetypes/README.md``, "Read and write reach").

        Reading the configuration back (``get_bgp_config``) reports the neighbours and the
        advertised networks in no particular order. A network left out of ``advertised_networks`` is
        taken out of the policy that holds it, also one another hand wrote; the driver's docstring
        states what else uses that policy (``docs/archetypes/README.md``, "Shared-object scope").

        The removal takes the object whole, settings no read reports included. Its peer groups go
        with it. Where the family holds its groups apart from any process, they stay, and the
        driver's docstring says that no read shows them while no process is held. It is refused only
        where the family cannot remove the object, where the result would not read back, or, for the
        main table, while a section is held (*One process for all instances*, below). A driver that
        removed the process on ``enabled=False`` in 0.13.0 and earlier sends that same form on
        ``None``, so that no family loses its way to remove a process. Where the family holds the
        configured BGP router ID in the BGP process, ``set_bgp_config(None)`` removes it with the
        process, and ``get_configured_bgp_router_id()`` then reads ``None``; a router ID configured
        outside the process (``get_device_router_id``) stays. Where the family holds the local AS
        number as a device-wide setting that BGP uses (and ``as_number`` reports), removing BGP
        leaves it.

        ``enabled=False`` means one thing on every family: the process is held and switched off.
        Written where the instance holds no process, it creates the process switched off. A family
        that cannot hold a switched-off process (its cited pages show no off form, or the device has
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

        **One process for all instances.** On a family that holds one BGP process for every
        instance, the main table's process is the process itself, held whenever a section is, and
        *vrf* names that instance's section of it.

        - The main table's record holds the main table's own neighbours and advertised networks,
          never a section's. Its ``as_number`` and ``enabled`` are the process's. A write of it
          leaves the neighbours and networks of every section as they are.
        - ``set_bgp_config(None)`` for the main table is refused (``NotSupportedError``) while a
          section is held, naming the instances, and nothing is sent: the device would delete
          sections the caller did not name. ``set_bgp_config(None, vrf=...)`` for each is the way
          out. The same holds for a new ``as_number`` that the family can only write by removing the
          process.
        - A configuration for a section is refused (``NotSupportedError``) while no process is held,
          naming ``set_bgp_config`` without *vrf*, and nothing is sent: it would also create the
          main table's process. A configuration for an instance no process holds a section for,
          while the device holds two processes that could take it, raises the no-acknowledgement
          error naming both, and nothing is sent.
        - ``set_bgp_config(None, vrf=...)`` removes the section alone.
        - ``as_number`` in a section's record is the shared process's. A write with another number
          is refused per value, naming ``set_bgp_config`` without *vrf*.
        - ``enabled`` in a section's record is the section's own switch. A family whose section has
          none reads ``True`` and refuses ``False`` per value. A stop of the whole process is read
          on the main table's record, not on the section's. ``enabled=False`` written there stops
          every section with it.
        - Where the device holds the instance on each neighbour, and on each redistribution where
          that names one, the section is the neighbours and redistributions of that instance: it is
          held while there is one of either, and ``None`` removes both. An instance with a
          redistribution only is listed, and reads without neighbours; each redistribution is in
          ``BgpConfig.advertisement_rules`` of its own instance's record alone. A configuration with
          no neighbour is written while a redistribution of the instance is held, which stays;
          while none is, it would read back ``None``, so it is refused per value. A field the
          section has no setting for reads empty, and a value for it is refused per value.
        - *peer_groups* in a record holds every group a neighbour of that instance can be in, the
          process's own included. A group that also serves another instance or process is changed
          like any shared setting, and the driver's docstring says so. Its removal is refused per
          value, naming them, while a neighbour, a range or a group of any instance or process is
          still in it. *ipv4_unicast_default* in a section's record is the section's own where the
          family has one there, else the process's: a write of another value is then sent, changes
          the default of every instance, and the driver's docstring says so.
        - Where such a family's write replaces the whole neighbour list and cannot name an instance,
          a write whose list would have to hold a neighbour of a section is refused per value,
          naming the instances. Nothing is sent: the driver could not keep those neighbours in
          theirs.

        On a family with a process of its own for each instance, none of this applies: each is
        written and removed alone. ``set_bgp_config(None)`` for the main table and a new
        ``as_number`` are sent also while another instance holds a process. Where the family's
        documentation says that the command reaches further, the driver's docstring states it. Where
        the device holds one AS number for all its processes, a number other than theirs would not
        read back and is refused per value, naming the instance that holds theirs and the way out:
        write their number, or remove the processes of the other instances first
        (``set_bgp_config(None, vrf=...)``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found BGP configuration where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_bgp_config(self, *, vrf: str | None = None) -> BgpConfig | None:
        """Return the stored BGP configuration (the paired read of the write).

        ``None`` where the device holds no BGP process of *vrf*. Processes of other instances do not
        change the answer; ``list_bgp_processes`` shows them.

        The answer is for the selected instance of the virtual device the driver manages: a process
        of another virtual device or logical system is neither reported nor removed, and where the
        management interface does not show it the driver cannot name it, so neither ``None`` nor a
        removal that returns rules one out.

        The record holds the neighbours and advertised networks of *vrf* alone, on every family. On
        a family with one process for all instances, the main table's record therefore reports none
        that a section holds. Its ``as_number`` and ``enabled`` are the process's
        (``set_bgp_config``, *One process for all instances*).

        Every neighbour the process holds is listed, whatever its own state
        (``BgpNeighbor.enabled``, ``ipv4_unicast``). On a family whose BGP process is an object that
        always exists and whose never-configured state is on no cited page, the read never returns
        ``None`` (``set_bgp_config`` states the gap). On a family whose only off state carries AS 0,
        a record with AS 0 that holds neighbours or networks reads switched off, never ``None``.

        Where the device holds a process of the selection in a form the driver cannot read, the read
        raises the no-acknowledgement error naming it, never returning ``None``, and
        ``set_bgp_config(None)`` for that *vrf* removes it or fails naming it, never returning as if
        none were held.

        What decides the advertised networks beside single networks, such as a filter that covers
        more than one or a redistribution, is reported in ``BgpConfig.advertisement_rules``. A rule
        of this kind does not make the read raise; only text the driver cannot take apart into
        statements does.

        Each level reports its own settings: a neighbour, a range and a peer group what each holds
        itself, and ``BgpConfig.ipv4_unicast_default`` what the process holds. No field works out
        what applies in the end; ``get_bgp_neighbors`` shows the sessions.
        """
        ...

    def get_bgp_router_id(self, *, vrf: str | None = None) -> str | None:
        """Return the router ID the BGP process runs with, configured or chosen by the device.

        The ID in use, also where the process fell back to the device-wide one
        (``get_device_router_id``). *vrf* selects the process, as for ``get_bgp_config``; ``None``
        where no such process runs. A read only; a family whose cited pages show no such output
        refuses the member (``NotSupportedError``).
        """
        ...

    def get_configured_bgp_router_id(self, *, vrf: str | None = None) -> str | None:
        """Return the router ID configured for BGP; ``None`` where none is configured.

        A family whose cited pages do not show the setting refuses the member
        (``NotSupportedError``), as it refuses ``set_configured_bgp_router_id``. On a family where
        the configured BGP router ID is a setting of the BGP process, an instance with no BGP
        process reads ``None`` (none can be configured). Where the family also holds a router ID in
        the BGP context of its own, which BGP uses before a device-wide one that OSPF also falls
        back to, the configured BGP router ID is that one; the device-wide one is read through
        ``get_device_router_id``. On a family whose BGP holds no router ID of its own, the read is
        ``None``. The section of an instance in a shared process that holds no router ID of its own
        reads ``None``, also where it inherits the process's.

        *vrf* selects the process, as for ``get_bgp_config``. A family that holds no router ID for
        BGP in that instance reads ``None`` and refuses a value per value.
        """
        ...

    def set_configured_bgp_router_id(
        self, router_id: str | None, *, vrf: str | None = None
    ) -> None:
        """Write the router ID configured for BGP, *router_id*; ``None`` removes the configured one.

        A family whose cited pages do not show the setting refuses the member
        (``NotSupportedError``). An address that is not an IPv4 dotted quad is malformed
        (``ValueError``), as for ``OspfConfig.router_id``.

        On a family where the configured BGP router ID is a setting of the BGP process and the
        instance holds no BGP process, a write of ``None`` sends nothing and is accepted, so the
        found value written back restores it, and a value is refused before it starts, naming
        ``set_bgp_config`` (``docs/archetypes/README.md``, "No side effects"). On a family whose BGP
        holds no router ID of its own, a value is refused per value, naming
        ``set_device_router_id``, and ``None`` sends nothing.

        *vrf* selects the process, as for ``get_bgp_config``. A family that holds no router ID for
        BGP in that instance reads ``None`` and refuses a value per value.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found configured BGP router ID where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def get_device_router_id(self, *, vrf: str | None = None) -> str | None:
        """Return the router ID configured for *vrf* outside any one protocol; ``None`` where
        none is configured.

        The ID as configured, never one the device chose. *vrf* is in the vocabulary the class
        docstring states; ``None`` is the instance the driver works in by default, which its
        docstring names; it has no other name here (``docs/archetypes/README.md``, "One meaning of
        ``vrf``"). For ``None`` the setting is the device-wide one, where the family has one. A name
        is refused per value where the family holds one such setting for the whole device, or where
        no cited page shows one per instance.

        A protocol that holds no router ID of its own can fall back to this one. Its own members
        then read none (``get_configured_bgp_router_id`` ``None``, ``OspfConfig.router_id`` ``""``
        until its announced retype to ``None``), so this member is where the fallback is read. Which
        ID a process runs with is read by ``get_bgp_router_id`` and ``Ospf.get_ospf_router_id``.

        The member is implemented on every family whose cited pages show the setting, and refused
        (``NotSupportedError``) where they show none, until a page shows one.
        """
        ...

    def set_device_router_id(self, router_id: str | None, *, vrf: str | None = None) -> None:
        """Write the router ID configured for *vrf* outside any one protocol; ``None`` removes the
        configured one.

        The only member of this contract that writes this setting. After ``None`` none is
        configured, and what the device then chooses is its own. Where none is configured, ``None``
        sends nothing. The write needs no BGP or OSPF process. *vrf* is as for
        ``get_device_router_id``. An address that is not an IPv4 dotted quad is malformed
        (``ValueError``).

        Protocols without a router ID of their own may use the new one. When a running process takes
        it over is the device's; the driver's docstring states what its pages say, and the driver
        resets nothing. A family that refuses ``get_device_router_id`` refuses this member too; so
        does one whose cited pages do not show how the setting is written, which its docstring
        states.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found router ID where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def get_bgp_neighbors(self, *, vrf: str | None = None) -> list[BgpPeerStatus]:
        """Return the operational status of every configured neighbour of one process.

        *vrf* selects the process, as for ``get_bgp_config``. Every neighbour configured in it is
        listed, whatever its own state or the process's; neighbours of other instances are never in
        the list. An empty list means that no neighbour is configured in that instance.

        A configured neighbour that the device's report leaves out is listed with its *peer_ip*,
        ``state`` ``UNKNOWN`` and ``None`` in every other field.

        A neighbour accepted from a range (``BgpConfig.neighbor_ranges``) is not a configured one
        and is not listed.

        Operational read — products without a published BGP state read
        raise unsupported-capability rather than approximating.
        """
        ...

    def get_learned_routes(self, *, vrf: str | None = None) -> list[RouteEntry]:
        """Return the prefixes BGP learned in one instance (operational read; same convention).

        *vrf* selects the instance, as for ``get_bgp_config``; every entry's ``vrf`` is the one
        asked for.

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

    def reset_session(self, peer: str, *, vrf: str | None = None) -> None:
        """Hard-reset the BGP session to *peer* (its neighbour address).

        The session drops and re-establishes; learned routes are withdrawn and re-learned. *vrf*
        selects the process, as for ``get_bgp_config``. Raises ``KeyError`` if *peer* is not a
        neighbour configured in it. A session to the same address in another instance is not reset;
        where the family's command would reset it too, the call is refused per value and nothing is
        sent.

        The member has no state of its own to read back. ``get_bgp_neighbors`` with the same *vrf*
        shows the session, and ``BgpPeerStatus.uptime_seconds`` restarting confirms the reset where
        the family prints it. Where it prints none, a test polls that read and sees ``state`` leave
        ``BgpSessionState.ESTABLISHED`` and return; a session that is back before the next poll
        cannot be observed there.
        """
        ...
