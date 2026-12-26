"""WAN connection — the gateway's upstream connection as one object with a mode.

A CPE gateway's uplink is one connection whose address comes from a lease, a
static assignment or a PPPoE session; IPoE on a tagged uplink is ``DHCP`` or
``STATIC`` with the VLAN part set. The configuration is a request record and a
read record, each with a mode and mode-specific parts, the state a record of its
own, and the only lever is the PPPoE session reset. The state read and the reset
are declared on ``wan_session.WanSession``, which this protocol extends
(``SPLITS.md`` 2026-12-04).

In scope: the connection's configuration (mode, credentials, static addressing,
tag, IPv6 part, the interface beneath); its observed state and the PPPoE session
reset, inherited.

Out of scope: the administrative state of the uplink (see ``wan_link_admin``,
whose label is the connection's name), the lease levers (see ``dhcp_client``),
the link beneath the connection (see ``port_status``), the forwarder's own
upstreams (see ``dns_forwarder``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.cpe_gateway import HeldWanConnection, WanConnectionConfig
from testprotocols.wan_session import WanSession


@runtime_checkable
class WanConnection(WanSession, Protocol):
    """Abstract contract for the gateway's WAN connection; ``get_wan_state`` and
    ``reset_session`` are inherited from ``WanSession``."""

    def set_wan_connection(self, config: WanConnectionConfig) -> None:
        """Write the connection *config* under its ``name``; paired read ``get_wan_connection``.

        A name the device does not hold is created where the family can create a connection under
        it, and raises ``KeyError`` otherwise; ``remove_wan_connection`` takes a created connection
        away. A write that creates states the interface beneath (``lower_interface``). ``AS_HELD``,
        for any part, raises ``KeyError`` for such a name in every family: nothing is held to keep.

        A part that does not apply to ``config.mode`` is ``None``, and a configuration whose parts
        contradict its mode is rejected before any write. The PPPoE password is confirmed by
        ``get_wan_connection`` where the read gives it in the form written, and otherwise by
        ``get_wan_state`` showing ``WanStatus.CONNECTED`` after ``AUTHENTICATING``. A family that
        publishes no selector for a part of the record (the mode, the service name, the tag, the
        tag's priority) raises ``NotSupportedError`` for a configuration that sets it, before any
        write.

        ``WanMode.AS_HELD`` keeps the addressing method and its parts, and is accepted on every
        connection the device holds. Any other mode on a connection that reads
        ``WanModeKind.UNKNOWN`` is refused per value (``NotSupportedError``): no request could
        restore the held method. The way out, where the family can create a connection, is
        ``remove_wan_connection`` and a new write, which gives up the held method and what no read
        reports; elsewhere there is none. ``WanKeep.AS_HELD`` keeps the tag, the service name or the
        interface beneath. On a family that does not publish one of them (it reads
        ``WanUnreported.NOT_REPORTED``), any other value of it, ``None`` included, is refused per
        value (``NotSupportedError``). On a held connection, ``AS_HELD`` also keeps an untagged
        uplink, a connection over no interface and the absence of an IPv6 part, and sends nothing
        for them; for the service name of a connection that is not ``PPPOE`` it raises
        ``KeyError``.

        ``WanIpv6Mode.AS_HELD`` keeps the IPv6 part. ``None`` removes it, and
        ``WanIpv6Mode.DISABLED`` switches it off and keeps it; a family that cannot hold the one or
        the other refuses it per value (``NotSupportedError``), and ``DISABLED`` where no part is
        held raises ``KeyError``. Any other IPv6 part, ``None`` included, over one that reads
        ``UNKNOWN``, or ``STATIC`` with no address, is refused per value (``NotSupportedError``): no
        request could restore it. The way out is the same as for the mode.

        ``lower_interface`` moves the connection to the named interface, its tag and IPv6 part
        included; ``None`` leaves it over no interface, and ``WanKeep.AS_HELD`` keeps the one it is
        on. Every request states one of the three. A family that states no such interface takes
        ``AS_HELD`` only (``NotSupportedError`` otherwise).

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found connection where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def remove_wan_connection(self, name: str) -> None:
        """Remove the connection *name*; paired read ``list_wan_connections``.

        The removal takes the connection whole, settings no read reports included: its PPPoE
        client with the credentials, its DHCP client, its static address, default route and
        resolvers, its IPv6 part, and the tagged interface that carries its ``vlan``. It is
        refused only where the family cannot remove the connection, or where the result would
        not read back. Every object that answers to *name* is removed.

        What is not the connection's own stays: the interface beneath it, a tagged interface
        something else uses, the entry of the connection's name in a firewall zone or an
        interface list, and every route, rule or service that names the connection. None of them
        blocks the removal; what the device then does with them is its reaction.

        A connection whose read raises is removed all the same: the removal needs its name only.
        Writing a found record back (``set_wan_connection``) creates the connection again, over
        the interface it was on, with what the record states. Settings no read reports are not
        restored. A connection whose read gave its method or its IPv6 method as ``UNKNOWN``, or
        a part as ``NOT_REPORTED``, cannot be created again from that read; nor can an IPv6 part
        that was held switched off: such a connection is created with *ipv6* ``None``.

        The driver does not check what runs over the connection. Removing the one the test itself
        reaches the device over can cut off that access, and the acknowledgement with it.

        Raises ``KeyError`` if the device holds no connection *name*. A family that cannot create
        a connection refuses the member whole (``NotSupportedError``, nothing sent).

        A removal rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found connection where the family commits atomically, otherwise the
        steps applied before the rejection: parts of the connection may be left that no read
        reports. The driver's docstring states the order of its steps."""
        ...

    def get_wan_connection(self, name: str) -> HeldWanConnection:
        """Return the configuration of the connection *name*, the PPPoE password in the form
        the family gives it (``Secret``).

        Raises ``KeyError`` if no connection named *name* exists.
        """
        ...

    def list_wan_connections(self) -> list[HeldWanConnection]:
        """Return every configured connection, the PPPoE password in the form the family gives
        it (``Secret``)."""
        ...
