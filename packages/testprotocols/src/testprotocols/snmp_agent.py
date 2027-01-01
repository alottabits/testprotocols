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

        ``name`` is a ``Secret``, ``CLEAR`` or ``DEVICE_STORED`` on a write.
        ``set_communities(get_communities())`` restores the found communities on a family that reads
        them as ``CLEAR`` or ``DEVICE_STORED``. A community written back has the sources it had;
        which list holds them may differ. On a family that reads ``UNREADABLE``, a request holding
        an ``UNREADABLE`` community is malformed (``ValueError``, naming its position): the write
        would replace a held community it cannot write back, and the caller supplies the string.
        There is no add or remove member: this list write is the way to take a community away. On a
        family whose first community switches the SNMP agent on (``ManagementServices`` reports it),
        the device imposes that, and the driver states it in a ``lossy:`` line. A family whose
        communities carry no access level reports ``READ_ONLY`` and refuses ``READ_WRITE`` per
        value. An access level, a source list or a number of communities the family cannot hold is
        refused per value. The read reports the communities in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found community list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_communities(self) -> list[SnmpCommunity]:
        """Return each community, in no particular order.

        ``name`` is the community string as a ``Secret`` in the form the family gives it
        (``CLEAR``, ``DEVICE_STORED`` or ``UNREADABLE``); the community is still left out of
        ``repr``. A test verifies a community by using it (``SnmpClient``) or, where the read
        gives it as ``CLEAR`` or ``DEVICE_STORED``, by reading it back.
        """
        ...
