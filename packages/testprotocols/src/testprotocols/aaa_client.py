"""AAA client template — the device's one AAA-server registry.

Defines the abstract contract for a device that authenticates upstream to one
or more RADIUS or TACACS+ servers (e.g. a WiFi AP doing 802.1X, a wired switch
doing port-based authentication, a router authenticating its operators).

The device maintains a registry of known servers, each with the device's own identifier and, where
it has one, a logical *name* (``AaaServerConfig``). Consumers (e.g. ``WifiBss``, ``OperatorLogin``)
reference servers by name, and an order of servers also by ``ServerById`` — the underlying
address/port/secret resolution is the driver's responsibility. A device keeps one registry: where
one device object backs several consumers, the driver reads, merges and writes it back (SPLITS.md).
Formerly ``RadiusClient``.
"""

from __future__ import annotations

from enum import Enum
from typing import Final, Protocol, runtime_checkable

from testprotocols.models.networking import Secret
from testprotocols.models.radius import AaaProtocol, AaaServerConfig, ServerById


class NoAccounting(Enum):
    """The request of ``AaaClient.update_server`` to take a server's accounting port away. A plain
    ``Enum``: it never compares equal to a port, and it is not ``None``, which changes nothing.
    """

    NO_ACCOUNTING = "no_accounting"


#: Take the accounting port away (an enum member, not a port).
NO_ACCOUNTING: Final = NoAccounting.NO_ACCOUNTING


class NoOwnSetting(Enum):
    """The request of ``AaaClient.update_server`` to take a server's own source or timeout away. A
    plain ``Enum``: it never compares equal to a value, and it is not ``None``, which changes
    nothing.
    """

    NO_OWN_SETTING = "no_own_setting"


#: Take the server's own value away (an enum member, not a value).
NO_OWN_SETTING: Final = NoOwnSetting.NO_OWN_SETTING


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
        *,
        acct_secret: str | Secret | None = None,
        enabled: bool = True,
        vrf: str | None = None,
        source: str | None = None,
        source_interface: str | None = None,
        timeout_ms: int | None = None,
    ) -> None:
        """Register an AAA server under *name*.

        *secret* is a plain ``str``, the clear secret, or a ``Secret``: ``CLEAR`` is written as
        the secret, ``DEVICE_STORED`` in the family's input form for stored text (a family with
        none refuses it per value, ``NotSupportedError``), and ``UNREADABLE`` is malformed
        (``ValueError``). A server removed by a test is put back with
        ``add_server(..., secret=found.secret)`` where the read gave ``CLEAR`` or
        ``DEVICE_STORED``; where it gave ``UNREADABLE``, the caller supplies the secret.

        *acct_secret* is as *secret*, for accounting; ``None`` writes *secret* for both. A family
        that holds one secret per server refuses another value per value. A server is put back with
        ``acct_secret=found.acct_secret``. With ``port=None`` the protocol's default is sent as a
        number, so the device's own default never applies.

        *port* is the authentication port; ``None`` means *protocol*'s default
        (``AaaProtocol.default_port``), and reads return the resolved port. *acct_port* is the
        RADIUS accounting port, or None to write none; for TACACS+ it is None. On a family whose
        entry always has an accounting port, a server added with None reads the device's default
        port (see ``AaaServerConfig``). An *acct_port* given with ``AaaProtocol.TACACS_PLUS`` raises
        ValueError before any I/O. A protocol the device does not support raises
        unsupported-capability. Raises ValueError if *name* is already
        registered. *name* is already registered where any held server carries it, in either
        protocol and in any instance. Any other name is accepted
        (``operator_login.LocalAccounts`` never equals a server name); a device that reserves a
        name, such as ``local``, refuses it as a value it cannot carry.

        *address* is an IP address or a host name (``docs/archetypes/README.md``, "Reads back");
        malformed text is a ``ValueError``. A family whose device form takes only an IP address
        refuses a host name per value (``NotSupportedError``) before any write. An address and port
        that a held server of the protocol already has, in the same instance, is refused per value,
        naming that server, on a family that cannot hold both.

        *enabled* ``False`` registers the server switched off; a family that cannot switch a
        server off refuses it per value.

        *vrf* is the instance the server is reached in; ``None`` names none
        (``docs/archetypes/README.md``, "One meaning of `vrf`"). A family whose server entry has no
        form for it, or none for this protocol or address family, refuses it per value.

        *source*, *source_interface* and *timeout_ms* are as in ``AaaServerConfig``; with ``None``
        the driver sends none, and never a default of its own. A family that counts whole seconds
        refuses another timeout per value. A family without the setting on the server refuses a
        value per value. 0 or less is a ``ValueError``.

        On a family whose login accounting is one switch of the login service for every server, the
        entry is sent whatever that switch's state, with or without an accounting port, and
        ``acct_port`` reads the port the device holds, also while the switch is off. The switch
        itself is ``OperatorLogin.set_accounting`` and ``get_accounting``.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found registered servers where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def update_server(
        self,
        name: str | None = None,
        *,
        address: str | None = None,
        secret: str | Secret | None = None,
        port: int | None = None,
        acct_port: int | NoAccounting | None = None,
        protocol: AaaProtocol | None = None,
        acct_secret: str | Secret | None = None,
        enabled: bool | None = None,
        server_id: str | None = None,
        source: str | NoOwnSetting | None = None,
        source_interface: str | NoOwnSetting | None = None,
        timeout_ms: int | NoOwnSetting | None = None,
    ) -> None:
        """Update one or more fields of an already-registered server.

        Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). *server_id* is
        taken from ``list_servers``; one the device does not hold raises ``KeyError``. *name*
        selects by the name alone, whatever the protocol and the instance. One that two held servers
        carry is refused per value, naming their *server_id*, and nothing is picked or removed.

        A server with *held_in* is changed or removed by its *server_id* where the family documents
        that write, else refused per value. ``remove_server`` of a named entry also removes its
        further servers; ``update_server`` keeps them, and the instance: to change that, remove the
        server and add it again. A changed part of the identifier, such as an address, gives a new
        *server_id*.

        Only fields passed (non-None) are changed, except the ports on a protocol change and a held
        source that the other form replaces. *secret* is as in ``add_server``. Raises KeyError if
        *name* is not registered. *address* is as in ``add_server``; an address and port that
        another held server has are refused as there. *enabled* switches the server on or off;
        ``None`` changes nothing.

        *acct_secret* ``None`` changes nothing of its own: a new *secret* also becomes the
        accounting secret where the entry's ``acct_secret`` reads ``None``, and leaves a separate
        one as held.

        *acct_port* ``NO_ACCOUNTING`` takes the accounting port of the entry away: it then reads
        ``None``. The accounting port of an entry without one is not changed, and so that of a
        TACACS+ entry never is: the ``ValueError`` of an *acct_port* there is for a number. The
        other arguments of the call are written as always. A family whose entry always has an
        accounting port refuses it per value.

        A *protocol* equal to the held one is no change. A *protocol* change without *port* sets the
        new protocol's default port (``AaaProtocol.default_port``), not the held one. An entry
        changed to TACACS+ drops its held accounting port (``acct_port`` reads None), and an
        *acct_port* given for an entry that is TACACS+ after this call (held as TACACS+ and not
        changed, or changed to it) raises ValueError before any write. On a family where an update
        rewrites the entry (a *protocol* change; on some families any change), the family carries
        the held secret into the rewritten entry where it can and refuses per value, before any
        write, an update given without *secret* where it cannot; pass *secret* with the change; the
        same holds for a separate *acct_secret*.

        *source*, *source_interface* and *timeout_ms*: ``None`` changes nothing. ``NO_OWN_SETTING``
        takes the server's own value away; where the entry always holds a timeout, it sets the
        documented default, or is refused per value where none is documented (``NO_ACCOUNTING`` is
        refused there, since no port means "none"; a default timeout is what a server without its
        own has). A *source_interface* takes the place of a held *source*, and the other way round,
        on a family that holds one of them. Where the family enters the whole server line again for
        a change, the driver carries the source and the timeout, and a setting no field states, into
        it.

        On a *protocol* change the source and the timeout are carried into the new entry. One it
        cannot hold is refused per value, naming it, unless the call gives ``NO_OWN_SETTING`` or
        another value for it. A setting no field states goes with the old entry, and the driver's
        docstring names it.

        On a family whose login accounting is one switch of the login service for every server, the
        entry is sent whatever that switch's state, with or without an accounting port, and
        ``acct_port`` reads the port the device holds, also while the switch is off. The switch
        itself is ``OperatorLogin.set_accounting`` and ``get_accounting``.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found server *name* where the family commits atomically, otherwise the steps
        applied before the rejection. After a rejected *protocol* change, a family that writes the
        new entry before removing the held one may hold *name* in both forms until it is removed or
        rewritten: ``list_servers`` then lists *name* twice, and each is reached by its
        *server_id*.
        """
        ...

    def remove_server(self, name: str | None = None, *, server_id: str | None = None) -> None:
        """Unregister the server *name* or *server_id* selects. Raises KeyError if absent.

        Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). *server_id* is
        taken from ``list_servers``; one the device does not hold raises ``KeyError``. *name*
        selects by the name alone, whatever the protocol and the instance. One that two held servers
        carry is refused per value, naming their *server_id*, and nothing is picked or removed.

        A server with *held_in* is changed or removed by its *server_id* where the family documents
        that write, else refused per value. ``remove_server`` of a named entry also removes its
        further servers; ``update_server`` keeps them, and the instance: to change that, remove the
        server and add it again. A changed part of the identifier, such as an address, gives a new
        *server_id*.

        On a family where this also removes the accounting destination held at the server's
        address, which ``OperatorLogin.get_accounting`` reports, the driver states it; the
        removal is not changed by this contract.
        """
        ...

    def list_servers(self) -> list[AaaServerConfig]:
        """Return all registered servers, each with its ``secret`` as the family gives it.

        Every server the device holds is reported, each as an entry of its own: one without a name,
        a further server of a named entry, and one private to a server group included
        (``AaaServerConfig.held_in``).
        """
        ...

    def get_server(
        self, name: str | None = None, *, server_id: str | None = None
    ) -> AaaServerConfig:
        """Return the registered server *name* or *server_id* selects, with its ``secret`` as the
        family gives it.

        Raises KeyError if *name* is not registered.

        Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). *server_id* is
        taken from ``list_servers``; one the device does not hold raises ``KeyError``. *name*
        selects by the name alone, whatever the protocol and the instance. One that two held servers
        carry is refused per value, naming their *server_id*, and nothing is picked or removed.
        """
        ...

    def get_server_order(self, protocol: AaaProtocol) -> list[str | ServerById] | None:
        """Return the held servers of *protocol*, as ``list_servers`` reports them, in the order in
        which the device tries them, where the family holds one order for this protocol.

        ``[]`` where the family holds such an order and no server of this protocol is held;
        ``None`` where the family holds servers of this protocol but no order of its own across
        them (each service names its servers in an order of its own, as ``OperatorLogin`` does).
        A family that cannot answer for this protocol refuses the read (``NotSupportedError``):
        it has no client for the protocol, or its cited pages do not show whether such an order
        exists; the message says which. It never reads ``None`` or ``[]`` for either. A family
        whose one list serves every service and holds one protocol only answers that protocol
        with its list and refuses the other. A held list of one protocol that the record cannot
        state makes that protocol's read raise, naming it; the other protocol's read and write
        are unaffected. Where ``OperatorLogin.get_login_order`` reports its servers of this protocol
        in this order, the two read one device list.

        A server with *held_in* has no place of its own in this order.
        """
        ...

    def set_server_order(self, protocol: AaaProtocol, names: list[str | ServerById]) -> None:
        """Write the order in which the device tries its held servers of *protocol*.

        *names* holds every held server of *protocol* once: a held server of it left out is refused
        per value (``NotSupportedError``, naming it), so an omission never carries a meaning; a name
        given twice is malformed (``ValueError``); a name the device does not hold raises
        ``KeyError`` from the driver's own read, before any write; a name held as a server of the
        other protocol is held but is not in this order, and is refused per value
        (``NotSupportedError``, naming it), before any write. The way to take a change away is the
        found order written back. A family that cannot answer for this protocol refuses the write
        (``NotSupportedError``), as ``get_server_order`` states, the message saying which reason;
        the write is sent where the cited pages show its form, otherwise refused per value. On a
        family where ``OperatorLogin.get_login_order`` reports its servers of this protocol in this
        order, the write is sent whatever login order is held: ``get_login_order`` reports the new
        order too, and the driver's docstring states the shared place
        (``docs/archetypes/README.md``, "Shared-object scope").

        A server with *held_in* has no place of its own in this order, so *names* does not hold it.
        A ``ServerById`` of a server with *held_in* is refused per value, naming it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found server order of *protocol* where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def test_server_reachable(
        self, name: str | None = None, timeout: float = 5.0, *, server_id: str | None = None
    ) -> bool:
        """Probe the registered server: return True if it answers an authentication
        request within *timeout* seconds.

        Drivers typically send a request for a sentinel user; any protocol reply (accept, reject, or
        any other reply the device attributes to the server) counts as reachable. No reply within
        timeout returns False.

        Exactly one of *name* and *server_id* is given (``ValueError`` otherwise). *server_id* is
        taken from ``list_servers``; one the device does not hold raises ``KeyError``. *name*
        selects by the name alone, whatever the protocol and the instance. One that two held servers
        carry is refused per value, naming their *server_id*, and nothing is picked or removed.
        """
        ...
