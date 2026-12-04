"""SNMP agent template — the device's SNMP communities and the sources that may use each.

In scope: the write and the read of the community list. Out of scope: SNMP version 3 users,
which follow with a version 3 form of ``SnmpClient``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import SnmpCommunity


@runtime_checkable
class SnmpAgent(Protocol):
    """Abstract contract for the SNMP communities of the device's own agent.

    The source restriction lives on the community (``SnmpCommunity.allowed_sources``), not on
    the ``management`` binding of ``AccessLists``. A family with both filters keeps both, and
    neither member writes the other's object.

    This contract holds communities only; version 3 users follow with a version 3 form of
    ``SnmpClient``.
    """

    def set_communities(self, communities: list[SnmpCommunity]) -> None:
        """Replace the device's SNMP communities with *communities*.

        ``name`` is required on a write (``ValueError`` for ``None``). A family whose communities
        carry no access level reports ``READ_ONLY`` and refuses ``READ_WRITE`` per value. An
        access level, a source list or a number of communities the family cannot hold is refused
        per value. The read reports the communities in no particular order, without their names.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found community list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_communities(self) -> list[SnmpCommunity]:
        """Return the ``access`` and ``allowed_sources`` of each community, in no particular order.

        The community string is a secret, and a read never returns it: ``name=None`` on every
        family. A test verifies a community by using it (``SnmpClient``), not by reading it back.
        """
        ...
