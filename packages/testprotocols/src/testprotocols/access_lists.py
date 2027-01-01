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
rules does not match them. Where one table holds the rules of every binding, ``get_rule_table``
returns all of that table that can match one binding's traffic. A rule held switched off keeps its
place and is reported there with its state; it neither opens nor closes the binding. Which device
list each slot of a binding holds (the slot named by the binding, the direction and the address
family) is read by ``get_bound_list`` and written by ``set_bound_list``, the way to bind again a
list another hand made.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.networking import IpFamily
from testprotocols.models.switch import AclBinding, AclDirection, SwitchAclRule, TableRule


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
        (``NotSupportedError``), naming ``ManagementBinding()`` (with the same *line*, where one was
        given) with rules that select the service by protocol and port: every list ends by denying
        everything else, so a list meant for one service would cut off the others, possibly the
        test's own connection (a stated exception to "Shared-object scope",
        ``docs/archetypes/README.md``). A binding the family cannot express is refused per value
        too. A *direction* the binding cannot take is refused the same way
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

        Where a slot of *binding* names a missing or empty list and ``get_acl`` raises over it, a
        non-empty *rules* is written all the same and takes the place of that list in the slot (a
        stated exception to "Which error", ``docs/archetypes/README.md``). To refuse it would leave
        the caller only the removal first, and the binding is open from then until the next write.
        The driver states in a ``lossy:`` line what of the found binding cannot be put back. The
        same holds for lines of remote logins that hold different lists, over which ``get_acl``
        raises without a line: a write without ``ManagementBinding.line`` writes every line.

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

        On a family that holds the rules of all interfaces in one table, *rules* replaces the whole
        list ``get_acl`` reports for an ``InterfaceBinding``: the rules that name its interface and
        no other, whoever made them, and the rules that also filter other bindings
        (``SwitchAclRule.beyond_binding``). So read the list first and send the shared rules back to
        keep them. A shared rule that *rules* leaves out is removed for every binding, and an empty
        *rules* removes them all, also a rule the read raises over. A shared rule equal to a held
        one keeps it, with the interfaces it names. One that equals none is written without an
        interface and then filters every interface, also where the held rule it replaces named only
        several. The driver states this reach in a ``lossy:`` line (``docs/archetypes/README.md``,
        "Shared-object scope"). Shared rules alone remove the binding's own filter: no closing
        element is written.

        The closing element there denies the traffic of this binding only. The rules are placed
        among those of ``FirewallZones`` and of other bindings as "One rule table"
        (``docs/archetypes/README.md``) states: a block ahead of an allow, but an allow rule with
        ``replies_only`` ahead of a pair, or a rule of another binding, that blocks.
        ``FirewallZones`` rules stay where they are; where one is in the way and no order gives the
        placement, the write is refused per value, naming it, and nothing is sent. The way out for a
        pair is ``FirewallZones.remove_forwarding`` and then ``set_forwarding``, for a zone's
        default ``set_zone_defaults``; any other rule is put right on the device. The lists of two
        bindings are not judged one after the other: traffic this list blocks may pass by an allow
        rule of another. ``get_rule_table`` shows which rule comes first. A list equal to what
        ``get_acl`` gives sends nothing.

        Where such a table judges every packet, a list that blocks also blocks replies, unless a
        rule ahead of the block lets them pass. The caller writes that rule
        (``SwitchAclRule.replies_only``); the driver adds none, and its docstring says whether its
        table judges every packet or only the opening of a connection.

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
        each part left open (``get_acl``). Writing that read back sends nothing, and the open part
        stays as the device holds it. In a list that differs from the read, the allow rule is
        written as the rule it is, and the driver's closing deny-all follows, save as ``get_acl``
        states for a family with one rule table; a rule that is off is written back off, in its
        place, and opens nothing. Only the order between an IPv4 rule and an IPv6 rule may differ in
        the read after such a write, which decides no packet: an allow rule for one address family,
        once written, is read among that family's rules. A found list with conditions no field
        states is put back by ``set_bound_list``. A rule tied to a time range is read with the time
        range named in ``SwitchAclRule.unreported_matches``, and a write that keeps the rule keeps
        its time range.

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
        open. For a missing or empty list this holds where the family documents, or a device shows,
        that the traffic passes; else the read raises, naming the slot. Of remote-login lines, a
        missing list is an open part only where no line of the binding holds one; where some hold
        one and others none, the read raises (``ManagementBinding``). A single allow-any rule would
        be false for a closed part, and writing it back would open that part. So a read after a
        write that left a part open does not match the rules written. Only the rules that are on
        count for this: a rule that is off neither opens nor closes the binding, and no allow rule
        is appended because of it. A rule tied to a time range, or that matches on anything else the
        record has no field for, is returned with that condition named in
        ``SwitchAclRule.unreported_matches`` (``docs/archetypes/README.md``, "Read and write
        reach"). A rule whose action lets traffic pass in a way ``RuleAction`` has no member for, a
        faster path for instance, reads ``ALLOW`` with that action as a word there. A binding with
        no filter reads back empty.

        On a family that holds the rules of all interfaces in one table, the read reports every rule
        that names the binding's interface and no other, whoever made it, and every rule that names
        no interface, or names this one together with others, with ``beyond_binding=True``. A rule
        that names an interface on each side, and one that ``FirewallZones`` reads as a zone's
        default, are not part of the list, here or for a ``ManagementBinding``. They can decide the
        same traffic first: ``get_rule_table`` returns them all, in order. A list that holds
        ``beyond_binding`` rules only means that the binding has no filter of its own; no allow rule
        is appended to it.

        Where a binding has rules of its own there and no closing element, the allow rule that is
        appended names in ``unreported_matches`` the rules between two interfaces, and the zones'
        defaults, that can decide the traffic none of the binding's rules matches. The list written
        back unchanged leaves the open end as held. In any other list the caller drops the words,
        and the plain allow rule then keeps the end open. No allow rule is appended where the device
        discards what no rule of its table matches and no such rule accepts that traffic: the list
        is closed without the element. The closing element is returned as a rule where the binding
        has no other rule of its own; ``beyond_binding`` rules do not count. It is returned too, in
        its place, where an allow rule of the list that is on comes after it, since it decides that
        rule's traffic first.

        On such a family ``ManagementBinding()`` is a list of its own, for the whole device: every
        rule of it is reported with ``beyond_binding=False``, and an interface that a rule names is
        a word in ``unreported_matches``, since there it narrows the rule. Any other held rule whose
        action or addresses the record cannot state makes the read raise the no-acknowledgement
        error, and so does a non-empty write.
        """
        ...

    def get_rule_table(self, binding: AclBinding, direction: AclDirection) -> list[TableRule]:
        """Return the rules of the rule table that can match *binding*'s traffic in *direction*.

        This member is for a family that holds the rules of all interfaces in one table. The rules
        are in the order in which the device evaluates them, and the first that is on and matches
        decides. ``TableRule.source`` says where each belongs: to this list, to the list of another
        binding, to a zone pair or a zone's default. No rule of that table that can match the
        traffic is left out: not one that is off (``SwitchAclRule.enabled``), not a closing element,
        and not one that no other function reports.

        The promise is for that table only. A device can hold other stages that drop or accept the
        traffic before the table judges it, a filter ahead of it for instance. This member returns
        none of their rules, and the driver's docstring names each such stage and the bindings whose
        traffic it can decide.

        A rule whose action or addresses the record cannot state makes the read raise the
        no-acknowledgement error, naming the rule (``docs/archetypes/README.md``, "Ambiguous
        object"). What the device does with traffic no rule of the table matches is stated in the
        driver's docstring.

        A family that binds a list to each interface refuses the member (``NotSupportedError``): it
        judges its filters in separate stages, so there is no one order to return. ``get_acl``,
        ``get_bound_list`` and ``FirewallZones`` show them. The member has no write: ``set_acl`` and
        ``FirewallZones`` write the rules. ``L3Firewall.get_rule_table`` is the member for an
        appliance, whose table holds the rules of several rule lists.
        """
        ...

    def get_bound_list(
        self, binding: AclBinding, direction: AclDirection, family: IpFamily | None
    ) -> str | None:
        """Return the device's own name of the list one slot of *binding* holds in *direction*.

        One call names exactly one slot of the device: *binding* (a ``ManagementBinding`` with its
        ``service``), *direction* and the address family *family*. *family* ``None`` means that on
        this family the slot is not divided by address family (one filter covers both); neither
        means "every slot". ``ManagementBinding(service=X)`` names the slot that filters service X;
        where several services share that slot, any one of them names it: the read through either
        returns the same list, and the write through one changes the filter of every service sharing
        the slot. ``ManagementBinding()`` names the slot only where one filter covers every
        management service; where the family holds several management slots it is refused per value
        (``NotSupportedError``), the message saying how the slots are divided. On a family that
        binds a list to each range of remote-login lines, ``ManagementBinding(line=X)`` names the
        slot of those lines and needs no *service*; without a *line* the call is for all of them, as
        ``ManagementBinding`` states. *family* given where the slot is not divided by address
        family, or ``None`` where it is, is refused per value (``NotSupportedError``), the message
        saying how the family divides its slots, so a test learns the division from the refusal
        (``docs/archetypes/README.md``, "Per-value refusal"). ``set_acl`` differs: it refuses a
        single-service binding on a shared slot, since its rules select a service by protocol and
        port, so filtering the other services would be a side effect of a rule the caller did not
        write; this pair binds a whole existing list to a slot and writes no rule.

        The name is that of the list the slot holds, whoever bound it; ``None`` where the slot holds
        no list. Lists in different slots of one binding are separate answers, one call each. Two
        slots that return one name share that list, and two services may address one slot. A family
        with no list object a binding can name (its filter is a block of rules or policies of the
        binding's own) refuses this member and ``set_bound_list`` (``NotSupportedError``), so that
        ``None`` keeps one meaning: no list is bound to the slot. Where the slot holds more than one
        list in *direction*, the read raises the no-acknowledgement error naming them
        (``docs/archetypes/README.md``, "Ambiguous object"); ``set_bound_list`` of a name raises the
        same error over such a slot, nothing sent, and unbinds it with ``None``. Lines that hold
        different lists are no such slot (``set_bound_list``).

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
        the way out is to unbind the slot with ``None`` first. Lines of remote logins that hold
        different lists are no such slot: a write without ``ManagementBinding.line`` writes every
        line.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found list of the slot where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...
