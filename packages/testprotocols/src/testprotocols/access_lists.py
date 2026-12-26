"""Access lists — one ordered L2 + L3/L4 rule set per binding + direction.

One ACL engine matching MAC/VLAN and IP 5-tuple fields, so this is one
capability (not separate L2/L3 protocols). Rules reuse ``RuleAction`` /
``RuleProtocol``; the record is ``SwitchAclRule``. A binding is an
``AclBinding``: an interface (a port or a routed interface), a VLAN, or the
device's own management services, ingress or egress, applied as an ordered
whole-list replace. Distinct from ``PacketFilter`` (per-chain host rule
administration). ``SwitchAcl`` keeps the released ``str`` binding
(``testprotocols.switch_acl``).

Unmatched traffic is denied. A list is ordered and the first matching rule decides; traffic no rule
matches is dropped, whatever the device's own default for an unmatched packet. A driver closes every
non-empty list, in each address family the binding filters, with an explicit deny-all closing
element of its own, never by leaving a list empty, and the read strips that element while it is on,
unless the lists the binding holds have no other rule. An empty rule list removes the filter: the
driver unbinds whatever list the binding holds, whoever bound it, and the objects that carry the
driver's name mark (a name the driver gives every object it creates, stated by the driver) are
deleted, whoever created them; an object without the mark stays, whoever created it
(``docs/archetypes/README.md``, "Read and write reach"). On a family with one rule table nothing is
unbound and the mark plays no part (``AccessLists.set_acl``). A binding left open to unmatched
traffic reads back with a trailing allow rule for each part left open, so a read of the written
rules does not match them. A rule held switched off keeps its place and is reported there with its
state; it neither opens nor closes the binding. Which device list each slot of a binding holds (the
slot named by the binding, the direction and the address family) is read by ``get_bound_list`` and
written by ``set_bound_list``, the way to bind again a list another hand made.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.networking import IpFamily
from testprotocols.models.switch import AclBinding, AclDirection, SwitchAclRule


@runtime_checkable
class AccessLists(Protocol):
    """Abstract contract for ordered access lists."""

    def set_acl(
        self, binding: AclBinding, direction: AclDirection, rules: list[SwitchAclRule]
    ) -> None:
        """Replace the ordered ACL bound to *binding* in *direction*.

        *binding* is an ``InterfaceBinding`` (a port or an L3 interface), a ``VlanBinding``, or a
        ``ManagementBinding`` for traffic to the device's own management services.
        ``ManagementBinding()`` filters every service, each rule's ``protocol`` and ``dst_port``
        selecting the service it matches; ``ManagementBinding(service)`` binds to one
        ``ManagementService`` alone where the device filters that service on its own. A device that
        filters several services through one shared list refuses a single-service binding
        (``NotSupportedError``), naming ``ManagementBinding()`` with rules that select the service
        by protocol and port: every list ends by denying everything else, so a list meant for one
        service would cut off the others, possibly the test's own connection (a stated exception to
        "Shared-object scope", ``docs/archetypes/README.md``). A binding the family cannot express
        is refused per value too. A *direction* the binding cannot take is refused the same way
        (``docs/archetypes/README.md``, "Per-value refusal").

        The first matching rule decides and traffic no rule matches is denied: a non-empty *rules*
        is closed in each address family the binding filters by the driver's own deny-all closing
        element. The closing element denies IPv6 neighbour discovery as well. A caller whose list
        filters IPv6 and needs neighbours lists a rule that allows it (``RuleProtocol.ICMP6``). A
        driver adds no such rule of its own.

        An empty *rules* removes the filter: whatever list *binding* holds is unbound, whoever bound
        it, and the objects that carry the driver's name mark (a name the driver gives every object
        it creates, stated by the driver) are deleted, whoever created them; an object without the
        mark stays, whoever created it (``docs/archetypes/README.md``, "Read and write reach"). On a
        family with one rule table the mark plays no part. A list without the mark is thus unbound
        and kept, and ``set_bound_list`` with the name ``get_bound_list`` gave before is the way
        back. The empty *rules* are refused only where the driver cannot unbind the list, or where
        the result would not read back empty.

        Where the device holds one list per address family, a rule belongs to the family that its
        addresses or its protocol (``RuleProtocol.ICMP``, ``RuleProtocol.ICMP6``) name. The order
        between an IPv4 rule and an IPv6 rule decides no packet, so any is accepted. A rule that
        names neither family is written into both lists, at its place among the rules of each.

        ``get_acl`` reports a rule that both lists hold once, where these shared rules stand in the
        same order in both. Between two of them it returns the IPv4 rules first. Any other held rule
        that names neither family, by its addresses or its protocol, is reported for its own list,
        with ``0.0.0.0/0`` or ``::/0`` as source.

        On every device, a protocol of one family with an address of the other is a caller error
        (``ValueError``), and ``0.0.0.0/0`` and ``::/0`` only name the address family. Where the
        protocol or the other address names it already, that side reads as any address (``"any"``
        during the deprecation period). Where nothing else names it, one such prefix is reported, as
        source: a rule written with it on both sides, or as destination only, reads back with it as
        source and any address as destination. The spellings are one rule.

        On a family that holds the rules of all interfaces in one table, the list of an
        ``InterfaceBinding`` is the rules that name its interface and no other, whoever made them,
        and the rules that also filter other bindings (``SwitchAclRule.beyond_binding``). This
        member replaces and removes the first kind. It never changes, moves or removes the second
        kind: *rules* holds each of them, equal to the held rule, its state included, and in the
        held order. A request that leaves one out, changes one or reorders them is refused per value
        (``NotSupportedError``), naming the rule, and nothing is sent (a stated exception to
        "Shared-object scope", ``docs/archetypes/README.md``). A requested rule with
        ``beyond_binding=True`` that equals no held one is refused per value: this member never
        creates one. The other rules are written at the place the request gives them among these.

        An empty *rules* is refused in the same way while such a rule is held, since the read would
        not be empty. To remove the binding's own filter, write the ``beyond_binding`` rules alone:
        every other rule of the binding is removed, and no closing element is written. An empty
        *rules* removes a held rule of the binding's own that the read raises over; one that reaches
        other bindings is never removed.

        The closing element denies the traffic of this binding only. It stands behind the last rule
        of the request.

        Three kinds of rule belong to ``FirewallZones``, not to this list or to that of a
        ``ManagementBinding``. A rule that names an interface on each side, and a rule that
        ``FirewallZones`` reads as a zone's default (``Zone.default_input``, ``default_forward``,
        ``default_output``), stay where they are held. The third is the rule by which some families
        let replies pass. On a family with one rule table the list judges the opening of a
        connection, and replies pass the list; the driver's docstring says how. Where that takes a
        rule, this member writes the rule ahead of the access-list rules where it is missing, and
        never moves or removes a held one (a stated exception to "Reads back",
        ``docs/archetypes/README.md``).

        *Placement in the one table.* Only the binding's own rules and the closing element are
        placed. A ``beyond_binding`` rule stays where it is, and a request that holds these alone,
        as held, is always sent. The own rules and the closing element stand ahead of each rule
        between two interfaces that lets the binding's traffic through, and of a zone's default.
        They stand behind the rule that lets replies pass. The own allow rules stand behind each
        rule between two interfaces that blocks that traffic (``docs/archetypes/README.md``,
        "Matched by key"); a zone's default does not count as a rule that blocks.

        A list equal to what ``get_acl`` gives sends nothing, and its rules keep their places. In
        any other list every own rule, one already held included, is placed this way, and one that
        names a rule of ``FirewallZones`` in ``unreported_matches`` is refused per value: it would
        not read back with that word. The way out is to drop the word.

        Where a rule that the closing element has to stand ahead of itself stands ahead of a
        ``beyond_binding`` rule, the closing element stands ahead of both, provided that every rule
        of the request from the ``beyond_binding`` rule on has ``RuleAction.DENY``: the same traffic
        is dropped. Any other order that cannot give this placement is refused per value, naming the
        rules in the way, and nothing is sent. The way out for a pair is
        ``FirewallZones.remove_forwarding`` and then ``set_forwarding``, for a zone's default
        ``set_zone_defaults``: each gives the rule its place. Any other rule is put right on the
        device.

        Where the table holds the lists of two bindings that the same traffic can match (ingress of
        one interface, egress of another), traffic passes only if both lists let it through. Where
        the family's table has no form that gives this, the write is refused per value, naming the
        other binding, and nothing is sent. The way out is to remove the other binding's own filter
        first. This holds for a list equal to the read too.

        Where another binding also names the list, the driver gives *binding* a list of its own,
        under a free name, and the shared list stays as held. Where the family cannot, it writes
        the shared list, and its docstring states who else uses it (``docs/archetypes/README.md``,
        "Shared-object scope"). It never writes a shared list that a ``ManagementBinding`` also
        uses: that write is refused per value (``NotSupportedError``), since it could cut off the
        test's own connection, and the way out is to write the list through the
        ``ManagementBinding``, with every rule the list needs. The deprecated ``SwitchAcl`` keeps
        its released behaviour for its period. A slot found holding a shared list (its name from
        ``get_bound_list``) is given a list of its own by this member; the caller restores each
        such slot with ``set_bound_list(binding, direction, family, found_name)``, which binds the
        shared list again and deletes the driver's own copy.

        Each rule is written with its own state (``SwitchAclRule.enabled``) at its place in the
        order; the state is part of the rule's record, not of its key or its place. A family whose
        rules have no such switch refuses ``enabled=False`` per value (``NotSupportedError``) before
        anything is sent. The driver's closing element is always written on. An open binding, one
        that lets unmatched traffic through, reads back as its rules followed by an allow rule for
        each part left open (``get_acl``). Writing that read back gives the same read and the same
        traffic treatment, each open part written as the explicit allow rule the read gave (the
        driver's closing deny-all then follows), save as ``get_acl`` states for a family with one
        rule table; a rule that is off is written back off, in its place, and opens nothing. Writing
        back a deny-all list the binding holds, as ``get_acl`` returned it, sends nothing. A rule
        tied to a time range is read with the time range named in
        ``SwitchAclRule.unreported_matches``, and a write that keeps the rule keeps its time range.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found ACL bound to *binding* in *direction* where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_acl(self, binding: AclBinding, direction: AclDirection) -> list[SwitchAclRule]:
        """Return the ordered ACL for *binding* / *direction*.

        Every rule the list holds is returned in its place in the order, with its own state
        (``SwitchAclRule.enabled``); a rule that is off is returned, never left out. The driver's
        closing element is not returned while it is on, unless the lists the binding holds have no
        other rule: it is then returned as the deny-all rule it is, since the binding denies traffic
        and an empty read would say that it holds no filter. Held off, it is returned in its place
        as the deny-all rule it is, with ``enabled=False``. When the binding holds rules but lets
        unmatched traffic through anywhere — an address family left unbound, a missing or empty
        list, a list that no deny-all rule that is on closes where the device does not discard what
        reaches the end of a list, or a device default that passes unmatched traffic — the rules are
        followed by an allow rule for each part left open: for an address family left open, a rule
        for that family alone (``0.0.0.0/0`` or ``::/0``); for a management service left open, a
        rule for its protocol and port; for IPv6 neighbour discovery that the device lets through at
        the end of a list without a deny-all rule, a rule for ``RuleProtocol.ICMP6`` whose
        ``unreported_matches`` name the ICMPv6 types; an allow-any rule only where everything is
        open. A single allow-any rule would be false for a closed part, and writing it back would
        open that part. So a read after a write that left a part open does not match the rules
        written. Only the rules that are on count for this: a rule that is off neither opens nor
        closes the binding, and no allow rule is appended because of it. A rule tied to a time
        range, or that matches on anything else the record has no field for, is returned with that
        condition named in ``SwitchAclRule.unreported_matches`` (``docs/archetypes/README.md``,
        "Read and write reach"). A binding with no filter reads back empty.

        On a family that holds the rules of all interfaces in one table, the read reports every rule
        that names the binding's interface and no other, whoever made it, and every rule that names
        no interface, or names this one together with others, with ``beyond_binding=True``. A rule
        that names an interface on each side is not reported: it decides the traffic between those
        two, and ``FirewallZones`` reads it, within what ``list_forwarding`` states. Where that read
        leaves the rule out, no function reports it, for now (``GAPS.md``, 2026-12-26). A rule that
        ``FirewallZones`` reads as a zone's default, and the rule that lets replies pass, are not
        reported either, here or for a ``ManagementBinding``. A list that holds ``beyond_binding``
        rules only means that the binding has no filter of its own; no allow rule is appended to it.

        An own rule of a binding, that of a ``ManagementBinding`` and a closing element returned as
        a rule included, that stands behind an accepting rule of ``FirewallZones`` (a rule between
        two interfaces or a zone's default) which can decide the same traffic first names that rule
        in ``unreported_matches``; the list without that word is another list to ``set_acl``.

        Where a binding has rules of its own or a closing element, and that element is missing or
        stands behind such an accepting rule, an allow rule is appended. It names in
        ``unreported_matches`` the rules between two interfaces, and the zones' defaults, that can
        decide the traffic none of the binding's rules matches. The list written back unchanged
        leaves the open end as held. In any other list the caller drops the word, and the plain
        allow rule then keeps the end open.

        On such a family ``ManagementBinding()`` is a list of its own, for the whole device: every
        rule of it is reported with ``beyond_binding=False``, and an interface that a rule names is
        a word in ``unreported_matches``, since there it narrows the rule. A held rule whose action
        or addresses the record cannot state makes the read raise the no-acknowledgement error, and
        so does a non-empty write.
        """
        ...

    def get_bound_list(
        self, binding: AclBinding, direction: AclDirection, family: IpFamily | None
    ) -> str | None:
        """Return the device's own name of the list one slot of *binding* holds in *direction*.

        One call names exactly one slot of the device: *binding* (a ``ManagementBinding`` with
        its ``service``), *direction* and the address family *family*. *family* ``None`` means
        that on this family the slot is not divided by address family (one filter covers both);
        neither means "every slot". ``ManagementBinding(service=X)`` names the slot that filters
        service X; where several services share that slot, any one of them names it: the read
        through either returns the same list, and the write through one changes the filter of
        every service sharing the slot. ``ManagementBinding()`` names the slot only where one
        filter covers every management service; where the family holds several management
        slots it is refused per value (``NotSupportedError``), the message saying how the slots
        are divided. *family* given where the slot is not divided by address family, or
        ``None`` where it is, is refused per value (``NotSupportedError``), the message saying
        how the family divides its slots, so a test learns the division from the refusal
        (``docs/archetypes/README.md``, "Per-value refusal"). ``set_acl`` differs: it refuses a
        single-service binding on a shared slot, since its rules select a service by protocol
        and port, so filtering the other services would be a side effect of a rule the caller
        did not write; this pair binds a whole existing list to a slot and writes no rule.

        The name is that of the list the slot holds, whoever bound it; ``None`` where the slot holds
        no list. Lists in different slots of one binding are separate answers, one call each. Two
        slots that return one name share that list, and two services may address one slot. A family
        with no list object a binding can name (its filter is a block of rules or policies of the
        binding's own) refuses this member and ``set_bound_list`` (``NotSupportedError``), so that
        ``None`` keeps one meaning: no list is bound to the slot. Where the slot holds more than one
        list in *direction*, the read raises the no-acknowledgement error naming them
        (``docs/archetypes/README.md``, "Ambiguous object"); ``set_bound_list`` of a name raises the
        same error over such a slot, nothing sent, and unbinds it with ``None``.

        On a family whose file-transfer service over SSH (SCP, SFTP) has a filter slot of its
        own beside the SSH slot, ``ManagementBinding(service=ManagementService.SSH)`` names the
        SSH slot alone: a list bound to the file-transfer slot is not reported, and no write of
        this capability changes it (``GAPS.md``, 2026-12-15).
        """
        ...

    def set_bound_list(
        self,
        binding: AclBinding,
        direction: AclDirection,
        family: IpFamily | None,
        list_name: str | None,
    ) -> None:
        """Make one slot of *binding* hold the list *list_name* in *direction*.

        The slot is named by *binding*, *direction* and *family*, as ``get_bound_list`` states;
        a call that names a slot the family does not hold so is refused per value the same
        way, before any write. Through a service of a shared management slot the write changes
        the filter of every service sharing the slot. *list_name* names an existing list the
        device holds (``KeyError`` where it holds none of that name); it replaces the list the
        slot held, and every other slot of the binding is untouched. After the write,
        ``get_bound_list`` of the same slot returns *list_name*, or ``None`` for ``None``. The
        found name written back sends nothing.

        Where the slot held the driver's own list (one carrying the driver's name mark) that no
        binding names after the write, that list is deleted, as ``set_acl`` with an empty list
        deletes it; a list without the mark is never deleted. A *list_name* of ``None`` unbinds
        the list the slot holds, whoever bound it, and deletes it only where it carries the
        driver's mark and no binding names it; a list without the mark stays on the device.
        Where the driver's own lists of a binding come in an address-family pair, as
        ``set_acl`` writes them, each is the list of its own slot. The member writes no rule:
        what the binding then filters is what ``get_acl`` reports of its lists. A test restores
        what it changed by reading each slot before the change and writing each found name back
        to its own slot.

        A family with no list object refuses the member (``NotSupportedError``). A family whose
        cited pages do not show the unbind form refuses ``None`` per value. A *list_name* of
        ``None`` also unbinds a slot that holds several lists, or a line the read cannot state: the
        caller asked for the slot to be empty, which needs nothing the read could not state. Binding
        a name to such a slot raises the no-acknowledgement error ``get_bound_list`` raises over it,
        naming what it holds, and nothing is sent (``docs/archetypes/README.md``, "Which error");
        the way out is to unbind the slot with ``None`` first.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found list of the slot where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...
