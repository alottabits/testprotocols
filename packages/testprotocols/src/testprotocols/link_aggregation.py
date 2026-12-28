"""Link-aggregation (LAG) configuration by member ports + mode."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import LinkAggregationGroup


@runtime_checkable
class LinkAggregation(Protocol):
    """Abstract contract for LAG configuration.

    A group is identified by its *group_id*, the device's own identifier
    (``LinkAggregationGroup``; ``docs/proposals/README.md``, question 12, *Identity*); a
    member that selects one group raises ``KeyError`` where none answers and refuses per value
    (``NotSupportedError``, naming the groups) where two do ("Nothing picked"). ``remove_group``
    by the group's key removes every group held under it; by a *name* that is not the key, it
    is such a selector.
    """

    def list_groups(self) -> list[LinkAggregationGroup]:
        """Return every aggregation group but those named below.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a group without a member port is left out of this read, for now; the
        driver's docstring says so.
        """
        ...

    def set_group(self, group: LinkAggregationGroup) -> None:
        """Write the group ``group.group_id``; with *group_id* ``None`` during the period, the
        group ``group.name`` selects (``LinkAggregationGroup`` states both readings and the
        creation rules). Requested and held groups are paired by the key
        (``docs/archetypes/README.md``, "Matched by key"), never resolved by a pick ("Nothing
        picked").

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        Reading the group back (``list_groups``) reports its member ports in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found group ``group.group_id`` (with *group_id* ``None`` during the
        period, the group ``group.name`` selects; absent if it was absent) where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def remove_group(self, name: str | None = None, *, group_id: str | None = None) -> None:
        """Remove the group the keyword *group_id* identifies, the device's own identifier
        (``LinkAggregationGroup``). Raises ``KeyError`` where none answers; ``list_groups``
        confirms the removal.

        During the period the released positional *name* is kept, read the same way as
        ``LinkAggregationGroup.name`` (the family's group identifier, or the group's description
        where the family's released driver selected by description). Where *name* is the
        family's identifier of the group, its key, the call removes every group held under it,
        so one call can remove several groups (``docs/archetypes/README.md``, "Where two or more
        held objects answer to the key itself"). Where *name* is the group's description or
        other text that is not the key and two or more groups answer to it, the call is refused
        per value (``NotSupportedError``, naming the groups), nothing removed ("Nothing picked"):
        a description is a selector, not a key. Of *name* and *group_id* exactly one is given
        (``ValueError`` otherwise), and the driver warns (``DeprecationWarning``, attributed to
        the caller's line) when *name* is used; nothing in ``testprotocols`` warns. A consumer
        that runs with warnings as errors migrates the call before it upgrades, or filters this
        ``DeprecationWarning`` for the period.

        At removal the member is ``remove_group(*, group_id: str)``, the identifier as the
        keyword *group_id* only: the released first position goes with *name* rather than
        change its meaning, so a positional call fails loudly.

        Deprecated: *name*; pass ``group_id=``. At removal *name* goes and *group_id* is
        keyword-only. Removal not before the first release 6 months after the release that
        deprecates it.
        """
        ...
