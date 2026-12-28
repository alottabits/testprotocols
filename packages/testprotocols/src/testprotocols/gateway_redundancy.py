"""First-hop gateway redundancy — virtual IP + role per group."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.networking import IpFamily
from testprotocols.models.switch_routing import (
    RedundancyGroup,
    RedundancyGroupStatus,
    RedundancyKind,
)


@runtime_checkable
class GatewayRedundancy(Protocol):
    """Abstract contract for first-hop redundancy.

    Normalized to a virtual-IP + role group so VRRP, HSRP, and warm-spare map
    onto one concept. A product with no switch-side FHR raises
    unsupported-capability.

    A group that holds several virtual addresses reads back (``list_groups``,
    ``get_group``) with the primary address, where the family names one, in *virtual_ip*
    and the others in *secondary_virtual_ips*.

    A group is identified by ``(interface, group_id, kind, family)``
    (``docs/proposals/README.md``, question 12, *Identity*; ``docs/archetypes/README.md``,
    "Matched by key"): a group id is scoped to its interface, its kind and its address family, so
    one device may hold the same id on several interfaces, or on one interface in two kinds or for
    both address families, each another group. No member resolves a selector two groups answer to
    by a pick ("Nothing picked"). A kind the family lacks is refused per value.

    A driver that does not cover the IPv6 groups refuses ``IpFamily.V6`` per value, leaves those
    groups out of ``list_groups``, keeps them as held on every write, and says so.
    """

    def list_groups(self) -> list[RedundancyGroup]:
        """Return every redundancy group, of every kind and address family; the class docstring
        says what a driver that does not cover the IPv6 groups does.

        A group held switched off is listed, with ``enabled=False``. A group of a protocol that no
        ``RedundancyKind`` names raises, naming the group.
        """
        ...

    def get_group(
        self,
        group_id: int,
        interface: str | None = ...,
        *,
        kind: RedundancyKind = ...,
        family: IpFamily = IpFamily.V4,
    ) -> RedundancyGroup:
        """Return the redundancy group ``(interface, group_id, kind, family)``. Raises
        ``KeyError`` where none answers.

        A group is identified by ``(interface, group_id, kind, family)``, the parts
        ``RedundancyGroup`` carries; the same id on another interface is another group. *interface*
        ``None`` states "the group holds no interface" (a pair of appliances), the meaning
        ``RedundancyGroup.interface`` ``None`` takes at the end of that field's announced
        narrowing (``""`` until then, which a driver reads alike); it never means "omitted".

        During the period *interface* may be omitted: the protocol declares a default
        (``...``) and holds no sentinel object (rule C1 of
        ``docs/architecture/precise-types-design.md``), and each implementer detects the
        omission with a private sentinel default of its own. Omitted, ``get_group`` is the
        released form, selecting by the other parts of the key: it returns the group where one
        group has them, raises ``KeyError`` where none does, and refuses per value
        (``NotSupportedError``, naming the interfaces) where groups on two interfaces do; the
        driver warns (``DeprecationWarning``, attributed to the caller's line), and nothing in
        ``testprotocols`` warns. Positional callers keep their order: *interface* stays second,
        *kind* and *family* are keyword-only, and nothing shifts at removal.

        Deprecated: *group_id* without *interface*; pass *interface*, the group's interface or
        ``None`` for a group that holds none. At removal *interface* becomes required. Removal
        not before the first release 6 months after the release that deprecates it.

        Deprecated: omitting *kind*. It becomes required together with *interface*, at the same
        removal. Until then an omitted *kind* selects the one group that has the other parts of the
        key, and the driver warns as for *interface*. Where groups of two kinds have them, the call
        is refused per value (``NotSupportedError``), naming both.
        """
        ...

    def set_group(self, group: RedundancyGroup) -> None:
        """Write one redundancy group, selected by its key.

        ``set_group(group)`` writes the group ``(group.interface, group.group_id, group.kind,
        group.family)`` and leaves a group of that id on another interface, of another kind or of
        the other address family alone (the key: the class docstring).

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach"). The create is
        refused where the next paragraph says.

        A family that refuses the ``remove_group`` member refuses a write that would create a
        group (``NotSupportedError``, naming the group; nothing is sent): no member could take
        such a group away, and "Undo" (``docs/archetypes/README.md``) refuses the write before
        it starts rather than state the loss. A write onto a group the device already holds is
        not refused for this: the found record written back restores it. Where no cited page shows
        how a group of one kind is removed, ``remove_group`` refuses that kind and ``set_group``
        refuses to create one, per value. Both lift together.

        A write of a GLBP group sends ``RedundancyGroup.glbp`` too. On a new one the virtual address
        goes last, since the group runs as soon as it has one.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found group ``(group.interface, group.group_id, group.kind,
        group.family)`` (absent if it was absent) where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    def get_group_status(
        self,
        group_id: int,
        interface: str | None,
        *,
        kind: RedundancyKind,
        family: IpFamily,
    ) -> RedundancyGroupStatus:
        """Return the observed state of the redundancy group ``(interface, group_id, kind,
        family)``: this member's state and the member that is active now.

        Keyed as ``get_group``, and takes the full key now: every part is required, *interface*
        ``None`` for a group that holds no interface. Raises ``KeyError`` if the group is absent.
        *active_address* is the interface address of the member that is active now: this
        member's own when it is the active one, and ``None`` where the family does not print
        it. A group held switched off is not absent: its state is read, ``INIT`` where the
        device reports it neither active nor standby or lists no such running group.

        The priority and preemption in use are not read: the configured ones are
        ``RedundancyGroup.priority`` and ``RedundancyGroup.preempt``. No member forces a
        failover; a test uses the writes of the contract, and which of them makes a family's
        device fail over is that family's behaviour.
        """
        ...

    def remove_group(
        self,
        group_id: int,
        interface: str | None,
        *,
        kind: RedundancyKind,
        family: IpFamily,
    ) -> None:
        """Remove the redundancy group ``(interface, group_id, kind, family)``, the full key; a
        group of another key is left alone.

        *interface* is ``None`` for a group that holds none (as ``get_group_status``; ``""`` is read
        alike while ``RedundancyGroup.interface`` keeps its announced narrowing). Raises
        ``KeyError`` where none answers. The removal takes the object whole, settings no read
        reports included. It is refused only where the family cannot remove the object, or where the
        result would not read back. A family whose cited pages show no group-removal form refuses
        the member (``NotSupportedError``), and its ``set_group`` refuses to create a group ("Undo",
        ``docs/archetypes/README.md``), so that no group is created that no member removes; both
        refusals lift together, with a cited page or a device check showing the removal form. Where
        no cited page shows how a group of one kind is removed, ``remove_group`` refuses that kind
        and ``set_group`` refuses to create one, per value. Both lift together.

        A removal of a GLBP group takes its virtual addresses first, so that the group stops, then
        its other settings.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found group ``(interface, group_id, kind, family)`` (absent if it was absent)
        where the family commits atomically, otherwise the steps applied before the rejection.
        """
        ...
