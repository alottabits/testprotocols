"""Link-aggregation (LAG) configuration by member ports + mode."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import LinkAggregationGroup


@runtime_checkable
class LinkAggregation(Protocol):
    """Abstract contract for LAG configuration."""

    def list_groups(self) -> list[LinkAggregationGroup]:
        """Return every aggregation group."""
        ...

    def set_group(self, group: LinkAggregationGroup) -> None:
        """Write the group ``group.name``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        Reading the group back (``list_groups``) reports its member ports in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found group ``group.name`` (absent if it was absent) where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def remove_group(self, name: str) -> None:
        """Remove the group *name*."""
        ...
