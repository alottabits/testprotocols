"""NAT rules — 1:1, 1:Many (PAT), port-forwarding and outbound source NAT; the translation read.

Defines the abstract contract for a device's NAT surfaces: 1:1 NAT, 1:Many
(PAT), port-forwarding (DNAT) and outbound source NAT (port overload). Each is a
list read as a whole and replaced within its read's reach — the outcome-keyed shape,
distinct from the host-tier ``nat.Nat`` (iptables SNAT/DNAT primitives, add/remove by
name) used by the Linux digital twin — except outbound source NAT on a device where it
is a setting of each uplink, read per uplink and set one uplink at a time. A typed read
reports the translations the device holds.

In scope: read/replace the 1:1, 1:Many, port-forwarding and outbound source-NAT rule lists,
the per-uplink outbound translation setting, the NAT interface marks, the per-uplink 1:1 switch,
and the read of the translations the device holds.

Out of scope: low-level iptables NAT primitives (see ``nat``), firewall rules
(see ``l3_firewall`` / ``l7_firewall``).

Formerly ``ApplianceNat``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import (
    NatInterfaceMark,
    NatTranslation,
    OneToOneUplinkState,
    OutboundNatRule,
    UplinkTranslation,
)
from testprotocols.models.sdwan_appliance import (
    OneToManyNatRule,
    OneToOneNatRule,
    PortForwardRule,
)


@runtime_checkable
class NatRules(Protocol):
    """Abstract contract for a device's NAT rule sets.

    Four rule lists (1:1, 1:Many, port forwarding and outbound source NAT), each replaced
    within its read's reach (``docs/archetypes/README.md``, "Read and write reach");
    outbound source translation as a setting of each uplink, for a device that holds it that
    way; the NAT interface marks and the per-uplink 1:1 switch, each a setting of its own; and the
    read of the translations the device holds.

    Each list reports every entry the device holds, with its own state (``enabled``); an entry held
    off is never left out. The state is not part of an entry's key. A match condition the record has
    no field for is named in the entry's ``unreported_matches``.
    """

    def set_one_to_one_rules(self, rules: list[OneToOneNatRule], *, vrf: str | None = None) -> None:
        """Replace the 1:1 NAT mapping list with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        Reading the list back (``get_one_to_one_rules``) reports the mappings in no particular
        order.

        Requested entries are paired with held ones by the key, ``(public_ip, uplink,
        unreported_matches)`` (``OneToOneNatRule``) (``docs/archetypes/README.md``, "Matched by
        key"; ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a
        label, and no selector is resolved by a pick ("Nothing picked"): two entries of one request
        that share a label are accepted where the family holds the name as a label; where the
        family's device keys the entry by that name (it refuses a second entry of one name), a
        request holding two entries of one name is refused per value (``NotSupportedError``, naming
        the name), nothing sent.

        Where the device holds two entries of one key, the read reports both. A write whose list
        leaves that key out is sent and removes both, the empty list included. A write whose list
        keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing
        is sent, since the driver cannot tell which of the two to keep; writing the list without
        that key first is the way out. What a cut-off write of the same function left, two entries
        of one key or one object the record cannot state, is completed instead
        (``docs/archetypes/README.md``, "Matched by key"). A request holding two entries of one key
        is a caller error (``ValueError``), naming the key, and nothing is sent.

        A mark the rule needs is a setting of its own, ``set_nat_interface_marks``; this member
        never sets it. Which interfaces the device needs marked for a static translation is a
        device check.

        The per-uplink 1:1 switch is a setting of its own, ``set_one_to_one_uplink_enabled``; this
        member never sets it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found 1:1 NAT mapping list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_one_to_one_rules(self, *, vrf: str | None = None) -> list[OneToOneNatRule]:
        """Return the 1:1 NAT mappings.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``OneToOneNatRule``).
        """
        ...

    def set_one_to_many_rules(
        self, rules: list[OneToManyNatRule], *, vrf: str | None = None
    ) -> None:
        """Replace the 1:Many (PAT) mapping list with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        Reading the list back (``get_one_to_many_rules``) reports the mappings, and each mapping's
        port forwards, in no particular order.

        Requested entries are paired with held ones by the key, ``(public_ip, uplink,
        unreported_matches)``, and within a mapping each forward's ``(protocol, public ports,
        unreported_matches)`` (``OneToManyNatRule``, ``PortForwardRule``)
        (``docs/archetypes/README.md``, "Matched by key"; ``docs/proposals/README.md``, question 12,
        *Identity*), never by position or by a label, and no selector is resolved by a pick
        ("Nothing picked"): two entries of one request that share a label are accepted where the
        family holds the name as a label; where the family's device keys the entry by that name (it
        refuses a second entry of one name), a request holding two entries of one name is refused
        per value (``NotSupportedError``, naming the name), nothing sent.

        Where the device holds two entries of one key, the read reports both. A write whose list
        leaves that key out is sent and removes both, the empty list included. A write whose list
        keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing
        is sent, since the driver cannot tell which of the two to keep; writing the list without
        that key first is the way out. What a cut-off write of the same function left, two entries
        of one key or one object the record cannot state, is completed instead
        (``docs/archetypes/README.md``, "Matched by key"). A request holding two entries of one key
        is a caller error (``ValueError``), naming the key, and nothing is sent.

        A mark the rule needs is a setting of its own, ``set_nat_interface_marks``; this member
        never sets it. Which interfaces the device needs marked for a static translation is a
        device check.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found 1:Many mapping list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_one_to_many_rules(self, *, vrf: str | None = None) -> list[OneToManyNatRule]:
        """Return the 1:Many (PAT) mappings.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``OneToManyNatRule``).
        """
        ...

    def set_port_forwarding_rules(
        self, rules: list[PortForwardRule], *, vrf: str | None = None
    ) -> None:
        """Replace the port-forwarding rule list with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        Reading the list back (``get_port_forwarding_rules``) reports the rules in no particular
        order.

        Requested entries are paired with held ones by the key, ``(protocol, public ports, uplink,
        unreported_matches)`` (``PortForwardRule``) (``docs/archetypes/README.md``, "Matched by
        key"; ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a
        label, and no selector is resolved by a pick ("Nothing picked"): two entries of one request
        that share a label are accepted where the family holds the name as a label; where the
        family's device keys the entry by that name (it refuses a second entry of one name), a
        request holding two entries of one name is refused per value (``NotSupportedError``, naming
        the name), nothing sent.

        A new rule with *lan_ip* ``None`` is written for every destination address. A condition
        without a field, such as a group of interfaces, is kept on a held rule; once removed, such a
        rule cannot be written back.

        Where the device holds two entries of one key, the read reports both. A write whose list
        leaves that key out is sent and removes both, the empty list included. A write whose list
        keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing
        is sent, since the driver cannot tell which of the two to keep; writing the list without
        that key first is the way out. What a cut-off write of the same function left, two entries
        of one key or one object the record cannot state, is completed instead
        (``docs/archetypes/README.md``, "Matched by key"). A request holding two entries of one key
        is a caller error (``ValueError``), naming the key, and nothing is sent.

        A mark the rule needs is a setting of its own, ``set_nat_interface_marks``; this member
        never sets it. Which interfaces the device needs marked for a static translation is a
        device check.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found port-forwarding rule list where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def get_port_forwarding_rules(self, *, vrf: str | None = None) -> list[PortForwardRule]:
        """Return the port-forwarding rules.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``PortForwardRule``).

        A rule that sends traffic to the device itself is reported with *lan_ip* ``None``, whoever
        wrote it.
        """
        ...

    def set_outbound_rules(self, rules: list[OutboundNatRule], *, vrf: str | None = None) -> None:
        """Replace the outbound source-NAT rule list with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Inside hosts that leave through an uplink share one address, their ports rewritten. A rule
        is identified by ``(uplink, source_cidrs, destination_cidrs, unreported_matches)``, the
        prefixes compared as sets and by value. ``None`` is an uplink value of its own: a rule for
        every uplink and a rule that names one are two rules. Several rules may share an uplink. A
        request holding two entries of one key is a caller error (``ValueError``), naming the key
        (``docs/archetypes/README.md``, "Matched by key"). A key the device itself holds twice is
        none: the found list written back is refused per value (``NotSupportedError``), naming the
        entries. Where a rule translates, ports are always rewritten (port overload), and
        ``translated_address`` is a pool of one address, ``None`` meaning the uplink's own. The
        rule's inside is every routed interface other than ``uplink``; with ``None`` the rule is
        not limited by an interface.

        Traffic from a source outside a non-empty ``source_cidrs`` is not translated by the rule;
        what the device then does with it is its own policy, and a family that drops it states
        that in its driver. How a family expresses the source limit (an access list the driver
        creates, a field of the rule) is the driver's concern.

        A family refuses per value a non-empty ``source_cidrs`` it cannot narrow to, or a
        ``None`` ``translated_address`` where it cannot use the uplink's own address. A family with
        no source NAT on its plane refuses both members, this one and ``get_outbound_rules``.

        *rules* replaces the whole list. A held rule that *rules* leaves out is removed, also one
        made by hand. Reading the list back (``get_outbound_rules``) reports the rules in evaluation
        order.

        A device rule on several named uplinks reads as one rule for each. A request that holds all
        of these rules keeps the device rule, and one that holds some of them narrows it to those; a
        request that gives them places one device rule cannot hold splits it into one device rule
        for each uplink, each with the settings of the held one.

        On a device that holds an exemption as a line of a translation rule's list
        (``get_outbound_rules``), a write puts the line in the list of every later rule of that
        uplink. An exemption with no later rule has no list to stand in and is refused per value. An
        exemption the device already holds alone may be written back. An exemption that the device
        holds as a line in several lists is written in one commit where the family has one.
        Elsewhere the driver's docstring states the moment between the steps as a loss (``lossy:``),
        with its source.

        For a device whose outbound source translation is a table of rules. The list is every
        outbound source-NAT rule the device holds, whoever made it, in evaluation order; the first
        match decides. A rule with ``uplink`` ``None`` takes part in the order of every uplink.
        Where the device holds its rules per interface, only the order among the rules of one uplink
        is held; the order between two uplinks decides no packet, and any is accepted. The empty
        list means that no rule translates outbound traffic. The rules of the other lists are not
        part of it and stay as held: those ``FirewallZones`` reads as a zone's masquerade, and those
        ``get_one_to_one_rules``, ``get_one_to_many_rules`` and ``get_port_forwarding_rules``
        report. A rule is reported with the fields the record has, and a match condition with none
        is named in its ``unreported_matches``. Where a device rule fits both a zone's masquerade
        and this list, the driver's docstring names the one member that reports it.

        Where the device holds the rules of several members in one table, the first match decides
        there too. This member writes its rules behind the source side of the 1:1 and 1:many
        mappings and ahead of every zone's masquerade rule. A mapping ahead decides first for its
        own host, and a translating rule does not say so. In every other case, a rule of this list
        that takes only what an earlier rule of another list leaves names that rule in
        ``unreported_matches``. A request with ``leaves_untranslated=True`` is refused per value
        where a mapping that stands ahead would translate traffic it exempts, naming the mapping.

        A device whose outbound source translation is a setting of each uplink refuses both members,
        this one and ``get_outbound_rules``, with ``NotSupportedError``, and carries
        ``get_uplink_translation`` / ``set_uplink_translation`` instead.

        A mark the rule needs is a setting of its own, ``set_nat_interface_marks``; this member
        never sets it.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found outbound rule list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_outbound_rules(self, *, vrf: str | None = None) -> list[OutboundNatRule]:
        """Return the outbound source-NAT rules, in evaluation order.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        For a device whose outbound source translation is a table of rules. The list is every
        outbound source-NAT rule the device holds, whoever made it, in evaluation order; the first
        match decides. A rule with ``uplink`` ``None`` takes part in the order of every uplink.
        Where the device holds its rules per interface, only the order among the rules of one uplink
        is held; the order between two uplinks decides no packet, and any is accepted. The empty
        list means that no rule translates outbound traffic. The rules of the other lists are not
        part of it and stay as held: those ``FirewallZones`` reads as a zone's masquerade, and those
        ``get_one_to_one_rules``, ``get_one_to_many_rules`` and ``get_port_forwarding_rules``
        report. A rule is reported with the fields the record has, and a match condition with none
        is named in its ``unreported_matches``. Where a device rule fits both a zone's masquerade
        and this list, the driver's docstring names the one member that reports it.

        Where the device holds the rules of several members in one table, the first match decides
        there too. ``set_outbound_rules`` writes its rules behind the source side of the 1:1 and
        1:many mappings and ahead of every zone's masquerade rule. A mapping ahead decides first for
        its own host, and a translating rule does not say so. In every other case, a rule of this
        list that takes only what an earlier rule of another list leaves names that rule in
        ``unreported_matches``. A request with ``leaves_untranslated=True`` is refused per value
        where a mapping that stands ahead would translate traffic it exempts, naming the mapping.

        On a device that holds an exemption as a line of a translation rule's list, and not as a
        rule of its own, the line reads as a rule of its own, ahead of the rule it stands in; the
        same line in the lists of several rules reads as one exemption. Where a later rule could
        still translate the traffic, the read raises the no-acknowledgement error, naming the list.

        A device whose outbound source translation is a setting of each uplink refuses both members,
        this one and ``set_outbound_rules``, with ``NotSupportedError``, and carries
        ``get_uplink_translation`` / ``set_uplink_translation`` instead.

        A family with no source NAT on its plane refuses both members, this one and
        ``set_outbound_rules``.
        """
        ...

    def get_uplink_translation(self) -> list[UplinkTranslation]:
        """Return the outbound source translation of every uplink, in no particular order.

        For a device whose outbound source translation is a setting of each uplink. One entry per
        uplink of the device, keyed by ``uplink``, the uplink traffic leaves through: the
        uplink name (``testprotocols.wan_uplinks``), as ``OutboundNatRule.uplink`` and
        ``TrafficShaping.set_uplink_bandwidth`` name it.
        ``state`` is how traffic leaving by that uplink is translated (``UplinkTranslationState``),
        a default the device holds included. ``None`` has one meaning: the device does not
        publish the translation state of this uplink. Every uplink the device holds is listed,
        each with its state: an uplink whose state is ``OTHER``, ``UNKNOWN`` or ``None`` does not
        make the read raise and is never left out.

        A device whose outbound source translation is a table of rules refuses both members, this
        one and ``set_uplink_translation``, with ``NotSupportedError``, and carries
        ``get_outbound_rules`` / ``set_outbound_rules`` instead. A family with no source NAT on
        its plane refuses both members.
        """
        ...

    def set_uplink_translation(self, uplink: str, enabled: bool) -> None:
        """Turn outbound source translation on or off on *uplink*; no other uplink changes.

        For a device whose outbound source translation is a setting of each uplink. *uplink* is
        the uplink name (``testprotocols.wan_uplinks``), as ``get_uplink_translation`` reports
        it. ``enabled=True`` sets ``UplinkTranslationState.OWN_ADDRESS``; ``enabled=False``
        sets ``UplinkTranslationState.UNTRANSLATED``.

        Raises ``KeyError`` for an uplink the device does not hold, from the driver's own read,
        before any write. An uplink whose state is ``OTHER``, ``UNKNOWN`` or ``None`` is refused
        per value (``NotSupportedError``) before any write, naming the state: the member cannot
        restore what it would replace, and cannot confirm a write it cannot read. A device that
        cannot turn translation off on *uplink* refuses ``enabled=False`` per value before any
        write. Writing the state the uplink already reports sends no write.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found translation of *uplink* where the family commits atomically, otherwise
        the steps applied before the rejection.

        A device whose outbound source translation is a table of rules refuses both members, this
        one and ``get_uplink_translation``, with ``NotSupportedError``, and carries
        ``set_outbound_rules`` / ``get_outbound_rules`` instead. A family with no source NAT on
        its plane refuses both members.
        """
        ...

    def get_nat_interface_marks(self) -> list[NatInterfaceMark] | None:
        """Return every routed interface that holds a NAT mark, one entry each.

        In no particular order. The key is the routed interface name as ``RoutedInterfaces``
        lists it (``NatInterfaceMark.interface``). ``[]`` means no interface holds a mark;
        ``None`` means the family holds no such marks (its NAT rules apply without them). The
        read never reads ``None`` for "not read": a family whose cited pages do not show the
        setting refuses this member and ``set_nat_interface_marks`` (``NotSupportedError``) until
        it is established whether it holds the setting.
        """
        ...

    def set_nat_interface_marks(self, marks: list[NatInterfaceMark]) -> None:
        """Replace the held NAT interface marks with *marks*, within the read's reach.

        A listed interface gets its role, and a held mark not listed is removed, as the
        capability's other list writes do. Two entries of one interface are malformed
        (``ValueError``); an interface the device does not hold raises ``KeyError`` from the
        driver's own read, before any write. The key is the routed interface name as
        ``RoutedInterfaces`` lists it. An outbound rule's ``uplink`` is an uplink name
        (``testprotocols.wan_uplinks``), a different key: on a family with marks, the driver
        resolves the uplink to the routed interface traffic leaves through, as its rule write
        already does, and every refusal names that routed interface.

        A mark is removed only where the family's cited pages show that form; elsewhere such a
        write is refused per value (``NotSupportedError``) before any write. Removing a mark is
        allowed whatever rules are held; it changes no rule. A family whose cited pages do not show
        the setting refuses both members of the pair (``NotSupportedError``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found NAT interface marks where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_one_to_one_uplink_states(self) -> list[OneToOneUplinkState] | None:
        """Return whether each uplink applies the 1:1 mappings, per uplink.

        The read returns one entry for every uplink the device holds, in no particular order, keyed
        by the uplink name (``testprotocols.wan_uplinks``), the key ``OneToOneNatRule.uplink`` uses;
        ``enabled`` says whether the device applies the 1:1 mappings there. ``[]`` means the device
        holds no uplink. ``None`` means the family holds no such switch per uplink (a 1:1 mapping
        applies by its rule alone). The read never reads ``None`` for "not read": a family whose
        cited pages do not show the setting refuses this member and
        ``set_one_to_one_uplink_enabled`` (``NotSupportedError``) until it is established whether it
        holds the setting.
        """
        ...

    def set_one_to_one_uplink_enabled(self, uplink: str, enabled: bool) -> None:
        """Switch the 1:1 mappings on or off on *uplink*; no other uplink changes.

        This pair follows the capability's own precedent, ``get_uplink_translation`` /
        ``set_uplink_translation``: the switch is a state every uplink has, so it is set one uplink
        at a time and nothing is ever switched off by being left out. *uplink* is the uplink name
        (``testprotocols.wan_uplinks``). An uplink the device does not hold raises ``KeyError``
        from the driver's own read, before any write; writing the state the uplink already reports
        sends no write.

        An uplink is switched off only where the family's cited pages show that form; elsewhere
        ``enabled=False`` is refused per value (``NotSupportedError``) before any write. Switching
        an uplink off is allowed whatever rules are held; it changes no rule. A family whose cited
        pages do not show the setting refuses both members of the pair (``NotSupportedError``).

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found switch of *uplink* where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_translations(self) -> list[NatTranslation]:
        """Return every active translation the device reports at the time of the call.

        An operational read, of dynamic and static translations alike. A configured static
        mapping that the family's table lists with no flow is reported too, its ports and
        destination ``None``. ``inside_address`` is always the host on the inside and
        ``translated_address`` what the outside sees for it, whichever side opened the flow.

        An entry of a protocol outside ``RuleProtocol`` is not reported, so ``protocol=None`` has
        one meaning, an address-only entry. ``RuleProtocol.ANY`` is never reported; a port is
        ``None`` for a protocol without ports.

        No member clears the table: on several families the clear removes every session and
        disturbs other traffic. A family that publishes no table refuses the member.
        """
        ...
