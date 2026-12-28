"""L3 firewall template — managed SD-WAN appliance edition.

Defines the abstract contract for a managed SD-WAN appliance's L3 firewall:
**ordered allow/deny policy lists** for outbound (LAN→WAN) and inbound (WAN→LAN)
traffic. A managed appliance exposes each direction as a single ordered list
that is read as a whole and replaced within its read's reach — distinct from
``packet_filter.PacketFilter`` (netfilter INPUT/OUTPUT/FORWARD chains, add/remove
a rule by name), which models a Linux host's stateless filter.

In scope: read and replace the outbound, inbound, and site-to-site VPN
ordered rule lists, and read the one table a device can hold them in, with the
rules of other lists (``get_rule_table``).

Out of scope: L7 / application-aware rules (see ``l7_firewall``), URL / category
filtering (see ``content_filtering``), NAT and port-forwarding (see
``appliance_nat``), and netfilter-chain filtering (see ``packet_filter``).

Rules are transport-agnostic ``L3Rule`` records; the driver translates them
into its product's API. Value vocabularies (``action``, ``protocol``) are the
normalized sets in ``models.sdwan_appliance``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.firewall import PolicyTableRule
from testprotocols.models.sdwan_appliance import L3Rule


@runtime_checkable
class L3Firewall(Protocol):
    """Abstract contract for an appliance's ordered L3 firewall policy."""

    def set_outbound_rules(self, rules: list[L3Rule], *, vrf: str | None = None) -> None:
        """Replace the ordered outbound (LAN→WAN) policy with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The list is the complete policy in evaluation order, as the read reports it. The write
        replaces and removes what its read reports, a reported entry the list leaves out whole.
        Where the read raises over an entry, a non-empty list raises the same no-acknowledgement
        error, and nothing is sent; the empty list is sent and removes it. An entry that belongs to
        another function of the same device list is left as held (``docs/archetypes/README.md``,
        "Read and write reach").

        On a family whose outbound address rules and application rules are one device list in which
        the first match decides, this member and ``L7Firewall.set_rules`` share it. Each
        reports and writes its own rules and leaves the other's as held, and between the two a rule
        that blocks goes ahead of one that allows, whichever list is written first
        (``docs/archetypes/README.md``, "Matched by key").

        On a family whose URL rules sit in this outbound rule list
        (``ContentFiltering.set_url_patterns``), a rule carrying the URL members' mark (the name
        mark the driver writes, which its docstring states) is neither reported nor written, and its
        write leaves those rules alone, in the instance ``ContentFiltering`` reaches; a request
        whose rules' position relative to a held marked
        URL rule is not determined by the request is refused per value, naming the rule
        (``docs/archetypes/README.md``, "Matched by key"; ``docs/proposals/README.md``, question 12,
        *One device list*). Where what the two lists mean fixes the order, the position counts as
        determined (``docs/archetypes/README.md``, "Matched by key"). A rule that blocks then goes
        ahead of one of the other list that allows, whichever list is written first; the order
        inside *rules* is never changed. Where a rule of each list blocks the same traffic, one
        with ``DENY`` and one with ``REJECT``, the traffic is blocked and whether the sender gets
        an answer is not promised. Where the family's rule names cannot carry the mark (a name the
        device does not keep), the member refuses (``NotSupportedError``, naming the rule). Where
        the device holds two rules of one marked name, it raises the no-acknowledgement error,
        naming them (``docs/archetypes/README.md``, "Which error").

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found outbound policy where the
        family commits atomically, otherwise the steps applied before the
        rejection.
        """
        ...

    def get_outbound_rules(self, *, vrf: str | None = None) -> list[L3Rule]:
        """Return the outbound (LAN→WAN) rules in evaluation order.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported but those named below; a match condition the record has no field for
        is named in the rule's ``unreported_matches`` (``L3Rule``).

        On a family whose outbound address rules and application rules are one device list in which
        the first match decides, this read reports its own rules in their order; ``get_rule_table``
        shows their place among the rules of ``L7Firewall.get_rules``.

        On a family whose URL rules sit in this outbound rule list
        (``ContentFiltering.get_url_patterns``), a rule carrying the URL members' mark (the name
        mark the driver writes, which its docstring states) is not reported: it is a URL rule, read
        through ``ContentFiltering``; a rule without the mark is a firewall rule. In an instance
        ``ContentFiltering`` does not reach, a marked rule is a firewall rule too: it is reported,
        its URL named in ``unreported_matches``. Where the family's
        rule names cannot carry the mark (a name the device does not keep), the member refuses
        (``NotSupportedError``, naming the rule). Where the device holds two rules of one marked
        name, it raises the no-acknowledgement error, naming them (``docs/archetypes/README.md``,
        "Which error").

        On a family that keeps its rules in named policies, this read keeps to the policies the
        driver names; its docstring names them. A rule in a policy of another name is returned by
        ``get_rule_table`` only; where the family refuses that member, no function reports it, for
        now (``GAPS.md``, 2026-12-26, "rules without the driver's mark that no function reports").

        A rule between two zones that none of the three rule lists covers is returned by
        ``get_rule_table`` only; where the family refuses that member, no function reports it.
        """
        ...

    def set_inbound_rules(self, rules: list[L3Rule], *, vrf: str | None = None) -> None:
        """Replace the ordered inbound (WAN→LAN) policy with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The list is the complete policy in evaluation order, as the read reports it. The write
        replaces and removes what its read reports, a reported entry the list leaves out whole.
        Where the read raises over an entry, a non-empty list raises the same no-acknowledgement
        error, and nothing is sent; the empty list is sent and removes it. An entry that belongs to
        another function of the same device list is left as held (``docs/archetypes/README.md``,
        "Read and write reach").

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found inbound policy where the
        family commits atomically, otherwise the steps applied before the
        rejection.

        Conformance note: not every appliance family exposes a generic
        inbound rule list — some offer only an implicit stateful deny plus
        NAT-scoped inbound allowances. Such drivers raise
        unsupported-capability here rather than approximating.
        """
        ...

    def get_inbound_rules(self, *, vrf: str | None = None) -> list[L3Rule]:
        """Return the inbound (WAN→LAN) rules in evaluation order.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``L3Rule``).
        """
        ...

    def set_vpn_rules(self, rules: list[L3Rule], *, vrf: str | None = None) -> None:
        """Replace the ordered site-to-site VPN policy with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The list is the complete policy, in evaluation order, as the read reports it,
        governing traffic traversing the site-to-site VPN overlay. On some products
        this rule set is scoped wider than a single device (e.g.
        fleet-wide); that is a driver/testbed concern, not a contract one.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found VPN policy where the family
        commits atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_vpn_rules(self, *, vrf: str | None = None) -> list[L3Rule]:
        """Return the site-to-site VPN rules in evaluation order.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``L3Rule``).
        """
        ...

    def get_rule_table(self, *, vrf: str | None = None) -> list[PolicyTableRule]:
        """Return every firewall rule of the instance *vrf* in the order in which the device
        evaluates them; the first that is on and matches decides.

        *vrf* names the instance as in ``get_outbound_rules`` (``docs/archetypes/README.md``, "One
        meaning of ``vrf``"). This member is for a family that holds the rules of several lists of
        this contract in one table. No rule is left out: not one that is off, not a default rule,
        and not one that no other function reports. A match condition no field states is named in
        *unreported_matches*. The read raises the no-acknowledgement error, naming the rules, only
        where a reported field would be false, or where two rules differ only in something
        unreported (``docs/archetypes/README.md``, "Read and write reach"). A family that holds each
        list apart refuses the member (``NotSupportedError``). The member has no write.
        ``AccessLists.get_rule_table`` is the member for a list bound to an interface.

        On a family that attaches firewall policies to pairs of zones, the table holds the rules of
        every attached policy, pair by pair, a pair's default action last; between two pairs the
        order means nothing. A rule of a policy attached to two pairs is returned once for each.
        Where two policies are attached to one pair and their order is not established, the read
        raises the no-acknowledgement error naming both. A rule of a named list whose policy is
        attached to no pair is in that list and not in the table: it decides no traffic.
        """
        ...
