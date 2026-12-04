"""Operator login template — how operators log in to the device.

Login order with a local fallback, command authorization and accounting, each
expressed as an ordered list of server names registered on the device's
``AaaClient`` registry (the ``WifiBss`` reference-by-name pattern), with
``LOCAL_ACCOUNTS`` naming the device's own accounts; ``[LOCAL_ACCOUNTS]`` is the
local-only order of both order members. The driver builds the
device's method list or server group from the names. The registry itself —
which servers exist — is ``AaaClient``'s; this protocol never holds a server.
"""

from __future__ import annotations

from enum import Enum
from typing import Final, Protocol, runtime_checkable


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
    """Abstract contract for operator login policy."""

    def get_login_order(self) -> list[LoginSource]:
        """Return the ordered sources an operator login is authenticated against."""
        ...

    def set_login_order(self, order: list[LoginSource]) -> None:
        """Replace the login order.

        Each entry is a server name registered on ``AaaClient`` or
        ``LOCAL_ACCOUNTS``; a later entry is tried only when the earlier ones
        cannot be reached. Raises KeyError for a name that is not registered. An empty *order*
        is invalid: ``ValueError`` before any device I/O; ``[LOCAL_ACCOUNTS]`` is the local-only
        order.

        On a family that copies a server's registry entry into this configuration, a later
        ``AaaClient.update_server`` does not reach the copy: the caller re-issues this write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found login order where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def get_command_authorization(self) -> list[LoginSource]:
        """Return the ordered sources commands are authorized against.

        ``[LOCAL_ACCOUNTS]`` is the local-only order: local privilege levels only. Where the
        device holds different orders for different levels, written by other means, the read
        reports that of the top privilege level.
        """
        ...

    def set_command_authorization(self, order: list[LoginSource]) -> None:
        """Replace the command-authorization order (server names or ``LOCAL_ACCOUNTS``).

        The order applies to operators of every privilege level the family authorises
        separately; the member sets where commands are authorised, never which level, class or
        profile an operator holds.

        An empty *order* is invalid: ``ValueError`` before any device I/O; ``[LOCAL_ACCOUNTS]``
        is the local-only order. A family on which command authorization follows the login
        order accepts only the order the held login order implies and refuses another per value.

        On a family that copies a server's registry entry into this configuration, a later
        ``AaaClient.update_server`` does not reach the copy: the caller re-issues this write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found command-authorization order where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def get_accounting(self) -> list[str]:
        """Return the servers operator sessions and commands are accounted to; ``[]`` = none.

        Where the device holds different orders for different levels, written by other means,
        the read reports that of the top privilege level.
        """
        ...

    def set_accounting(self, servers: list[str]) -> None:
        """Replace the accounting servers (registered server names).

        The servers account the commands of every privilege level the family accounts
        separately.

        On a family that copies a server's registry entry into this configuration, a later
        ``AaaClient.update_server`` does not reach the copy: the caller re-issues this write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found accounting servers where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...
