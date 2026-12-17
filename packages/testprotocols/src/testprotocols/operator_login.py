"""Operator login template — how operators log in to the device.

Login order with a local fallback, command authorization and accounting, each
expressed as an ordered list of server names registered on the device's
``AaaClient`` registry (the ``WifiBss`` reference-by-name pattern), with
``LOCAL_ACCOUNTS`` naming the device's own accounts; ``[LOCAL_ACCOUNTS]`` is the
local-only order of both order members (a login source; the mode of a remote-login line
that checks the local user table itself is ``RemoteLoginAuth.LOCAL_ACCOUNTS``, another
member). The driver builds the
device's method list or server group from the names. The registry itself —
which servers exist — is ``AaaClient``'s; this protocol never holds a server.
"""

from __future__ import annotations

from enum import Enum
from typing import Final, Protocol, runtime_checkable

from testprotocols.models.router import RemoteLoginAuth, RemoteLoginLine


class LocalAccounts(Enum):
    """The device's own operator accounts, as a login or authorization source.

    Deliberately a plain ``Enum``, not a ``StrEnum``: it never compares equal
    to a server name, so a source is unambiguous.
    """

    LOCAL = "local"


#: The local accounts as a source (an enum member, not the string ``"local"``).
LOCAL_ACCOUNTS: Final = LocalAccounts.LOCAL

#: A login or authorization source: a registered ``AaaClient`` server name, or
#: the device's own accounts.
LoginSource = str | LocalAccounts


@runtime_checkable
class OperatorLogin(Protocol):
    """Abstract contract for operator login policy.

    ``level`` of the per-level members is the privilege level an order applies to, a number on the
    family's own scale: a required keyword-only parameter with no default, so the caller always
    states the scope. ``None`` means, explicitly, every level, and is the only value on a family
    without levels: on a write the order is written for every level the family authorises or
    accounts separately; on a read the order every such level holds is returned. Where the levels
    hold different orders, a read with ``level=None`` cannot state one and raises naming the
    levels ("Ambiguous object"); the caller reads per level. A family without levels refuses a
    non-``None`` level per value, and a level outside the family's scale is refused per value.
    """

    def get_login_order(self) -> list[LoginSource] | None:
        """Return the ordered sources an operator login is authenticated against.

        ``None`` where "nothing configured" is a state of its own on the family (the device then
        authenticates logins by its own line or console configuration). A family on which the
        device applies a default order when none is configured reads that order, never ``None``.
        On a family with remote-login lines it reports the configured order whatever the lines
        use. Where the family holds one order for the servers of a protocol
        (``AaaClient.get_server_order(protocol)`` returns a list), it reports the login servers
        of that protocol in that order, so the two members read one device list for it.
        """
        ...

    def set_login_order(self, order: list[LoginSource] | None) -> None:
        """Replace the login order; ``None`` removes it and returns to "nothing configured".

        Each entry is a server name registered on ``AaaClient`` or
        ``LOCAL_ACCOUNTS``; a later entry is tried only when the earlier ones
        cannot be reached. Raises KeyError for a name that is not registered. ``[]`` stays a
        ``ValueError`` before any device I/O; ``[LOCAL_ACCOUNTS]`` stays an explicit local-only
        order. A family on which the device applies a default order when none is configured
        refuses ``None`` per value: the default order is written back explicitly, which reads the
        same. Where it is not yet established that "nothing configured" is a state of its own on
        the family, ``None`` is refused per value.

        The write does not switch the AAA model on: on a family with the switch it is refused
        per value while the switch is off, naming ``set_aaa_model_enabled``. On a family with
        remote-login lines, an order is refused per value while a line does not authenticate by
        the login order, naming the lines and ``set_remote_login_auth``; the write does not
        switch the lines.

        On a family whose login order also needs a login flag on each server it names and a device
        switch for logins through those servers, which nothing but logins uses, the write sets them
        for the servers it names, and an order that leaves a server out takes them away from that
        server.

        Where the family holds one order for the servers of a protocol
        (``AaaClient.get_server_order(protocol)`` returns a list), the write does not reorder
        them: it is refused per value while that protocol's server order does not hold the
        order's servers of that protocol in the order given, naming
        ``AaaClient.set_server_order``. A test that changes both first writes a login order
        without those servers, then the server order, then the login order.

        On a family that copies a server's registry entry into this configuration, a later
        ``AaaClient.update_server`` does not reach the copy: the caller re-issues this write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found login order where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def get_command_authorization(self, *, level: int | None) -> list[LoginSource] | None:
        """Return the ordered sources commands are authorized against, for *level*.

        ``[LOCAL_ACCOUNTS]`` is the local-only order: local privilege levels only. ``None`` where
        "nothing configured" is a state of its own on the family (the device then authorises
        commands by its own line or console configuration), per level where levels exist. A family
        on which the device applies a default order when none is configured reads that order,
        never ``None``. With ``level=None`` where the levels hold different orders, the read
        raises naming the levels.
        """
        ...

    def set_command_authorization(
        self, order: list[LoginSource] | None, *, level: int | None
    ) -> None:
        """Replace the command-authorization order (server names or ``LOCAL_ACCOUNTS``).

        The order applies to operators of every privilege level the family authorises
        separately; the member sets where commands are authorised, never which level, class or
        profile an operator holds. *level* states the scope; ``None`` writes every level the
        family authorises separately. ``None`` as *order* removes the configured order for the
        scope and returns to "nothing configured" where that is a state of its own on the family.

        ``[]`` stays a ``ValueError`` before any device I/O; ``[LOCAL_ACCOUNTS]`` stays an
        explicit local-only order. A family on which the device applies a default order when none
        is configured refuses ``None`` per value: the default order is written back explicitly,
        which reads the same. Where it is not yet established that "nothing configured" is a state
        of its own on the family, ``None`` is refused per value. A family on which command
        authorization follows the login order accepts only the order the held login order implies
        and refuses another per value. On a family with the AAA model switch the write does not
        switch it on: it is refused per value while the switch is off, naming
        ``set_aaa_model_enabled``.

        On a family that copies a server's registry entry into this configuration, a later
        ``AaaClient.update_server`` does not reach the copy: the caller re-issues this write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found command-authorization order where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def get_accounting(self, *, level: int | None) -> list[str]:
        """Return the servers operator sessions and commands are accounted to; ``[]`` = none.

        With ``level=None`` where the levels hold different server lists, the read raises naming
        the levels.
        """
        ...

    def set_accounting(self, servers: list[str], *, level: int | None) -> None:
        """Replace the accounting servers (registered server names), for *level*.

        The servers account the commands of every privilege level the family accounts
        separately; ``level=None`` writes every such level. ``[]`` means "no accounting" and is
        the way to take the servers away; it stays valid. On a family with the AAA model switch the
        write does not switch it on: it is refused per value while the switch is off, naming
        ``set_aaa_model_enabled``.

        On a family whose accounting slot holds three audit flags, switched on and left on, the
        flags belong to the slot's accounting: ``set_accounting([], level=…)``, and a write that
        leaves the slot's server out, return them to the documented default.

        On a family that copies a server's registry entry into this configuration, a later
        ``AaaClient.update_server`` does not reach the copy: the caller re-issues this write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found accounting servers where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_aaa_model_enabled(self) -> bool | None:
        """Return the device-wide AAA model switch.

        ``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where
        the family holds the switch, the read returns its state; where the family's cited pages
        establish that it has no such switch, the read returns ``None`` and the write refuses;
        where the cited pages neither show the switch nor establish its absence, both members
        raise ``NotSupportedError``.
        """
        ...

    def set_aaa_model_enabled(self, enabled: bool) -> None:
        """Write the device-wide AAA model switch.

        Refused (``NotSupportedError``) where the family has none, and where the cited pages
        neither show the switch nor establish its absence (``get_aaa_model_enabled``). Switching
        it off while orders are held is allowed where the family's cited pages show the form and
        its effect; where they show the form but document switching back as unsupported, or do
        not state what it does to the held orders, a write of ``False`` is refused per value.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found switch where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def get_remote_login_auth(self) -> list[RemoteLoginLine] | None:
        """Return the mode of each remote-login line object that holds one, in no particular order.

        A line class, a line range or a single line, each keyed by its name exactly as the device
        holds it, with the mode that object holds. A single line with a view of its own is an entry
        of its own beside the range or class it sits in, and the mode it runs with is its own
        entry's (the device's precedence, which the driver's docstring states with its source).
        A mode word the driver does not recognise is reported as ``RemoteLoginAuthKind.UNKNOWN``,
        never raised and never mapped to another mode. ``None`` means the family's remote logins
        always use the login order (it holds no mode per line). A family whose cited pages do not
        show the setting refuses this member (``NotSupportedError``) until it is established whether
        it holds such lines; it never reads ``None`` for "not read".
        """
        ...

    def set_remote_login_auth(self, modes: dict[str, RemoteLoginAuth]) -> None:
        """Replace the modes of the remote-login lines as a whole-set write, keyed by line name.

        A mapping keyed by the line object's name, so two entries of one name cannot arise: every
        line object the read reports is in the request, and a held object left out is refused per
        value, naming it, so an omission never carries a meaning; ``{}`` is therefore accepted
        only where the device holds no line object. A name the device does not hold raises
        ``KeyError`` from the driver's own read, before any write: the write changes modes and
        creates no line object. ``RemoteLoginAuth.AS_HELD`` keeps the mode the line holds,
        whatever it is, and the write sends nothing for that line. A read-back written back maps
        each ``RemoteLoginAuthKind`` member to the ``RemoteLoginAuth`` member of the same name and
        ``UNKNOWN`` to ``AS_HELD``, so writing back the found modes sends nothing.
        ``PASSWORD`` switches a line to the password it holds; a line that holds none is refused
        per value, since the contract writes no line password. A mode is written only where the
        family's cited pages show its form, otherwise refused per value. A family whose cited
        pages do not show the setting refuses this member (``NotSupportedError``) until it is
        established whether it holds such lines.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found modes where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...
