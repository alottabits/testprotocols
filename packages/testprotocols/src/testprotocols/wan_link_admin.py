"""WAN link administration template — host-substrate WAN edge.

Defines the abstract contract for administratively bringing a WAN link down
or up, identified by its uplink name. The lever is published by a Linux-based WAN edge (the
digital twin), which can admin-down its own uplink, and by a closed gateway
whose management plane carries an administrative WAN enable (the CPE gateway
archetype composes it as ``wan_admin``, with the connection's name as the
uplink name and ``wan_connection.get_wan_state`` as the paired read). An SD-WAN appliance
composes it where its management plane holds a setting that switches an uplink off (the
uplink name, ``UplinkStatus.admin_enabled`` as the paired read); link impairment stays the
traffic controller's job (the same boundary as the netem precedent; see SPLITS.md). The
methods moved here from ``router.Router`` so the read
surface stays universal across the WAN-edge archetypes while link
administration rides only on the substrates that publish it.

In scope: administrative up/down of a WAN link identified by its uplink name.

Out of scope: link impairment — latency/loss/blackout shaping (see
``netem_controller``), uplink status reads (see ``router`` /
``appliance_uplinks``), and per-netdev interface config (see ``ip_interface``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class WanLinkAdmin(Protocol):
    """Abstract contract for administrative WAN link up/down."""

    def bring_wan_down(self, uplink: str | None = None, *, label: str | None = None) -> None:
        """Bring down the uplink named *uplink*.

        *uplink* is the uplink name: on a WAN edge that composes ``WanUplinks``, the name
        ``get_uplinks()`` reports (``testprotocols.wan_uplinks``); on the Linux twin, which
        composes no ``WanUplinks``, a key of ``Router.get_wan_interface_status()``, the twin's
        read of its WAN interfaces; on a gateway, the connection's name
        (``WanConnectionConfig.name``). The setting is read back by
        ``WanSession.get_wan_state(uplink).admin_enabled`` on the gateway,
        ``WanUplinks.get_uplink(uplink).admin_enabled`` on the appliance, and
        ``Router.get_wan_interface_status`` on the twin.

        Where the device holds a switch for the uplink alone, that switch is written. Where the
        switch is the interface's and the interface carries several uplinks, the write is sent and
        acts on all of them: each reads the switch in ``admin_enabled``, and the driver's docstring
        says so.

        During the period the released keyword *label* keeps working, as for
        ``Router.get_link_health``: a driver reads whichever of *uplink* and *label* is given,
        raises ``ValueError`` when both or neither is given, and warns (``DeprecationWarning``,
        attributed to the caller's line) when *label* is used; a positional caller is
        unaffected; nothing in ``testprotocols`` warns.

        Deprecated: *label*; use *uplink*, which takes the uplink name. At removal *uplink*
        becomes required and *label* goes. Removal not before the first release 6 months after
        the release that deprecates it.
        """
        ...

    def bring_wan_up(self, uplink: str | None = None, *, label: str | None = None) -> None:
        """Bring up the uplink named *uplink*.

        *uplink* is the uplink name: on a WAN edge that composes ``WanUplinks``, the name
        ``get_uplinks()`` reports (``testprotocols.wan_uplinks``); on the Linux twin, which
        composes no ``WanUplinks``, a key of ``Router.get_wan_interface_status()``, the twin's
        read of its WAN interfaces; on a gateway, the connection's name
        (``WanConnectionConfig.name``). The setting is read back by
        ``WanSession.get_wan_state(uplink).admin_enabled`` on the gateway,
        ``WanUplinks.get_uplink(uplink).admin_enabled`` on the appliance, and
        ``Router.get_wan_interface_status`` on the twin.

        Where the device holds a switch for the uplink alone, that switch is written. Where the
        switch is the interface's and the interface carries several uplinks, the write is sent and
        acts on all of them: each reads the switch in ``admin_enabled``, and the driver's docstring
        says so.

        During the period the released keyword *label* keeps working, as for
        ``Router.get_link_health``: a driver reads whichever of *uplink* and *label* is given,
        raises ``ValueError`` when both or neither is given, and warns (``DeprecationWarning``,
        attributed to the caller's line) when *label* is used; a positional caller is
        unaffected; nothing in ``testprotocols`` warns.

        Deprecated: *label*; use *uplink*, which takes the uplink name. At removal *uplink*
        becomes required and *label* goes. Removal not before the first release 6 months after
        the release that deprecates it.
        """
        ...
