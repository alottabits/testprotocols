"""WAN session — the read and the reset of an upstream session, on a gateway or a router.

The two members a gateway's WAN connection and a router's PPP-negotiated interface share:
the session's observed state and the session reset. Split off ``WanConnection``
(``SPLITS.md`` 2026-12-04), which inherits it, so a gateway composes the whole connection
while a router composes this base alone, with no session configuration.

In scope: the session's observed state, the session reset.

Out of scope: the connection's configuration (see ``wan_connection``), the router
interface's addressing (see ``routed_interfaces``), the lease levers (see ``dhcp_client``),
the administrative state of the uplink (see ``wan_link_admin``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.cpe_gateway import WanConnectionState


@runtime_checkable
class WanSession(Protocol):
    """Abstract contract for the state and the reset of a WAN session."""

    def get_wan_state(self, name: str) -> WanConnectionState:
        """Return the observed state of the session *name*.

        On a gateway *name* is the connection's name (``WanConnectionConfig.name``); on a
        router it is the PPP-negotiated interface as ``RoutedInterfaces`` lists it. A status
        the family prints in its own words is mapped onto ``WanStatus``. A printed status word
        the driver does not recognise is reported as ``WanStatus.UNKNOWN``: the driver never
        raises for it and never reports it as another status. A reply that carries no status
        at all raises. On a router, a session that is up while its interface holds no address
        yet reads ``CONNECTING``. Where the session read prints no address, the driver fills
        ``ipv4_address`` from the interface's own address read, so the rule of
        ``WanConnectionState`` holds on both. ``dns_servers`` are the resolvers the session
        supplies, not the forwarder's configured upstreams (``dns_forwarder.get_upstreams``),
        and the list is empty where the family prints none; ``uptime_s`` is ``None`` where the
        family prints no session uptime.
        Raises ``KeyError`` if no connection or interface named *name* exists.
        """
        ...

    def reset_session(self, name: str) -> None:
        """Terminate and redial the session *name*.

        A lever on a gateway's ``PPPOE`` connection and on a router's PPP-negotiated
        interface, confirmed by ``get_wan_state`` showing the status leave ``CONNECTED`` and
        return. The member has one meaning, on a gateway as on a router: the family's
        documented session reset. A family with no documented session reset raises
        ``NotSupportedError`` and sends nothing. A family whose only way to make the session
        redial is an administrative down and up refuses the member (``NotSupportedError``,
        nothing sent): that lever is, on a gateway, ``wan_admin`` (``WanLinkAdmin``:
        ``bring_wan_down``, then ``bring_wan_up``), and on a router the interface's
        administrative state (``RoutedInterface.enabled``, written by
        ``RoutedInterfaces.set_interface``). On a gateway connection in
        ``DHCP`` or ``STATIC`` mode raises ``NotSupportedError``: use ``dhcp_client`` (release
        and renew) for the lease and ``wan_admin`` (down and up, with the connection's name as
        the uplink name) for the administrative state; their paired read on a gateway is
        ``get_wan_state``.
        Raises ``KeyError`` if no connection or interface named *name* exists.
        """
        ...
