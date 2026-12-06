"""First-hop gateway redundancy — virtual IP + role per group."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch_routing import RedundancyGroup, RedundancyGroupStatus


@runtime_checkable
class GatewayRedundancy(Protocol):
    """Abstract contract for first-hop redundancy.

    Normalized to a virtual-IP + role group so VRRP, HSRP, and warm-spare map
    onto one concept. A product with no switch-side FHR raises
    unsupported-capability.

    A group that holds several virtual addresses reads back (``list_groups``,
    ``get_group``) with its first one in *virtual_ip*: the primary address, where the
    family names one.
    """

    def list_groups(self) -> list[RedundancyGroup]:
        """Return every redundancy group."""
        ...

    def get_group(self, group_id: int) -> RedundancyGroup:
        """Return the redundancy group *group_id*. Raises KeyError if absent."""
        ...

    def set_group(self, group: RedundancyGroup) -> None:
        """Write the redundancy group ``group.group_id``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found group ``group.group_id`` (absent if it was absent) where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_group_status(self, group_id: int) -> RedundancyGroupStatus:
        """Return the observed state of the redundancy group *group_id*: this member's state
        and the member that is active now.

        Keyed as ``get_group``. Raises ``KeyError`` if the group is absent. *active_address*
        is the interface address of the member that is active now: this member's own when it
        is the active one, and ``None`` where the family does not print it.

        The priority and preemption in use are not read: ``RedundancyGroup`` sets neither.
        No member forces a failover: a test forces one with the existing writes,
        ``set_group`` with the roles changed, or the group's interface set administratively
        down.
        """
        ...
