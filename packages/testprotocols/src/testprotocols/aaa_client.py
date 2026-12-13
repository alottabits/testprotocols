"""AAA client template — the device's one AAA-server registry.

Defines the abstract contract for a device that authenticates upstream to one
or more RADIUS or TACACS+ servers (e.g. a WiFi AP doing 802.1X, a wired switch
doing port-based authentication, a router authenticating its operators).

The device maintains a registry of known servers indexed by a logical *name*.
Consumers (e.g. ``WifiBss``, ``OperatorLogin``) reference servers by name
only — the underlying address/port/secret resolution is the driver's
responsibility. A device keeps one registry: where one device object backs
several consumers, the driver reads, merges and writes it back (SPLITS.md).
Formerly ``RadiusClient``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.networking import Secret
from testprotocols.models.radius import AaaProtocol, AaaServerConfig


@runtime_checkable
class AaaClient(Protocol):
    """Abstract contract for an AAA-authenticating device."""

    def add_server(
        self,
        name: str,
        address: str,
        secret: str | Secret,
        port: int | None = None,
        acct_port: int | None = None,
        protocol: AaaProtocol = AaaProtocol.RADIUS,
    ) -> None:
        """Register an AAA server under *name*.

        *secret* is a plain ``str``, the clear secret, or a ``Secret``: ``CLEAR`` is written as
        the secret, ``DEVICE_STORED`` in the family's input form for stored text (a family with
        none refuses it per value, ``NotSupportedError``), and ``UNREADABLE`` is malformed
        (``ValueError``). A server removed by a test is put back with
        ``add_server(..., secret=found.secret)`` where the read gave ``CLEAR`` or
        ``DEVICE_STORED``; where it gave ``UNREADABLE``, the caller supplies the secret.

        *port* is the authentication port; ``None`` means *protocol*'s default
        (``AaaProtocol.default_port``), and reads return the resolved port.
        *acct_port* is the RADIUS accounting port, or None to disable
        accounting on this server; for TACACS+ it is None (see
        ``AaaServerConfig``). An *acct_port* given with
        ``AaaProtocol.TACACS_PLUS`` raises ValueError before any I/O. A protocol the device
        does not support raises
        unsupported-capability. Raises ValueError if *name* is already
        registered. Any other name is accepted (``operator_login.LocalAccounts``
        never equals a server name); a device that reserves a name, such as
        ``local``, refuses it as a value it cannot carry.

        *address* is an IP address or a host name (``docs/archetypes/README.md``, "Reads
        back"); malformed text is a ``ValueError``. A family whose device form takes only an
        IP address refuses a host name per value (``NotSupportedError``) before any write.

        A family whose login accounting is one switch of the login service for every server
        refuses per value an entry without an accounting port while it is on, and an entry
        with one while it is off; set the switch first
        (``OperatorLogin.set_accounting([], level=None)`` turns it off) or give the accounting port
        that matches it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found registered servers where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def update_server(
        self,
        name: str,
        *,
        address: str | None = None,
        secret: str | Secret | None = None,
        port: int | None = None,
        acct_port: int | None = None,
        protocol: AaaProtocol | None = None,
    ) -> None:
        """Update one or more fields of an already-registered server.

        Only fields passed (non-None) are changed, except the ports on a protocol change.
        *secret* is as in ``add_server``.
        Raises KeyError if *name* is not registered.
        *address* is as in ``add_server``.

        A *protocol* equal to the held one is no change. A *protocol* change without *port*
        sets the new protocol's default port (``AaaProtocol.default_port``), not the held one.
        An entry changed to TACACS+ drops its held accounting port (``acct_port`` reads None),
        and an *acct_port* given for an entry that is TACACS+ after this call (held as TACACS+
        and not changed, or changed to it) raises ValueError before any write. On a family
        where an update rewrites the entry (a *protocol* change; on some families any change),
        the family carries the held secret into the rewritten entry where it can and refuses
        per value, before any write, an update given without *secret* where it cannot; pass
        *secret* with the change.

        A family whose login accounting is one switch of the login service for every server
        refuses per value an entry without an accounting port while it is on, and an entry
        with one while it is off; set the switch first
        (``OperatorLogin.set_accounting([], level=None)`` turns it off) or give the accounting port
        that matches it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found server *name* where the family commits atomically, otherwise the steps
        applied before the rejection. After a rejected *protocol* change, a family that writes the
        new entry before removing the held one may hold *name* in both forms until it is removed or
        rewritten: ``list_servers`` then lists *name* twice, ``get_server`` returns the first
        entry ``list_servers`` lists for it, and ``remove_server`` removes both.
        """
        ...

    def remove_server(self, name: str) -> None:
        """Unregister the server identified by *name*. Raises KeyError if absent.

        On a family where this also removes the accounting destination held at the server's
        address, which ``OperatorLogin.get_accounting`` reports, the driver states it; the
        removal is not changed by this contract.
        """
        ...

    def list_servers(self) -> list[AaaServerConfig]:
        """Return all registered servers, each with its ``secret`` as the family gives it."""
        ...

    def get_server(self, name: str) -> AaaServerConfig:
        """Return the registered server identified by *name*, with its ``secret`` as the
        family gives it.

        Raises KeyError if *name* is not registered.
        """
        ...

    def get_server_order(self) -> list[str] | None:
        """Return the names of the held servers, as ``list_servers`` reports them, in the one
        order in which the device tries them for every service that uses them.

        ``[]`` where the family holds such an order and no server is held; ``None`` where the
        family holds no such device-wide order (each service names its servers in an order of its
        own, as ``OperatorLogin`` does). A family whose cited pages do not show the setting
        refuses this member (``NotSupportedError``) until it is established whether the device
        holds such an order; it never reads ``None`` for "not read". Where
        ``OperatorLogin.get_login_order`` reports its servers in this order, the two read one
        device list.
        """
        ...

    def set_server_order(self, names: list[str]) -> None:
        """Write the order in which the device tries its servers.

        *names* holds every held server once: a held server left out is refused per value
        (``NotSupportedError``, naming it), so an omission never carries a meaning; a name given
        twice is malformed (``ValueError``); a name the device does not hold raises ``KeyError``
        from the driver's own read, before any write. The way to take a change away is the found
        order written back. A family whose cited pages do not show the setting refuses this
        member (``NotSupportedError``); the write is sent where the cited pages show its form,
        otherwise refused per value. On a family where ``OperatorLogin.get_login_order`` reports
        its servers in this order, ``set_server_order`` is refused per value while the held login
        order names servers whose order the write would change, naming
        ``OperatorLogin.set_login_order``, and ``OperatorLogin.set_login_order`` is refused while
        the server order does not hold its servers in the order given. A test that changes both
        first writes a login order without those servers, then the server order, then the login
        order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found server order where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def test_server_reachable(self, name: str, timeout: float = 5.0) -> bool:
        """Probe the registered server: return True if it answers an authentication
        request within *timeout* seconds.

        Drivers typically send a request for a sentinel user; any protocol reply
        (accept, reject, or any other response) counts as reachable. No reply
        within timeout returns False.
        """
        ...
