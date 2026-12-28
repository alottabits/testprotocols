"""L3 firewall template — managed SD-WAN appliance edition.

Defines the abstract contract for a managed SD-WAN appliance's L3 firewall:
**ordered allow/deny policy lists** for outbound (LAN→WAN) and inbound (WAN→LAN)
traffic. A managed appliance exposes each direction as a single ordered list
that is read as a whole and replaced within its read's reach — distinct from
``packet_filter.PacketFilter`` (netfilter INPUT/OUTPUT/FORWARD chains, add/remove
a rule by name), which models a Linux host's stateless filter.

In scope: read and replace the outbound, inbound, and site-to-site VPN
ordered rule lists.

Out of scope: L7 / application-aware rules (see ``l7_firewall``), URL / category
filtering (see ``content_filtering``), NAT and port-forwarding (see
``appliance_nat``), and netfilter-chain filtering (see ``packet_filter``).

Rules are transport-agnostic ``L3Rule`` records; the driver translates them
into its product's API. Value vocabularies (``action``, ``protocol``) are the
normalized sets in ``models.sdwan_appliance``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import L3Rule


@runtime_checkable
class L3Firewall(Protocol):
    """Abstract contract for an appliance's ordered L3 firewall policy."""

    def set_outbound_rules(self, rules: list[L3Rule]) -> None:
        """Replace the ordered outbound (LAN→WAN) policy with *rules*.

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
        write leaves those rules alone; a request whose rules' position relative to a held marked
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

    def get_outbound_rules(self) -> list[L3Rule]:
        """Return the outbound (LAN→WAN) rules in evaluation order.

        Every rule is reported but those named below; a match condition the record has no field for
        is named in the rule's ``unreported_matches`` (``L3Rule``).

        On a family whose outbound address rules and application rules are one device list in which
        the first match decides, this read reports its own rules in their order; no read shows their
        place among the rules of ``L7Firewall.get_rules`` (``GAPS.md``, 2026-12-26).

        On a family whose URL rules sit in this outbound rule list
        (``ContentFiltering.get_url_patterns``), a rule carrying the URL members' mark (the name
        mark the driver writes, which its docstring states) is not reported: it is a URL rule, read
        through ``ContentFiltering``; a rule without the mark is a firewall rule. Where the family's
        rule names cannot carry the mark (a name the device does not keep), the member refuses
        (``NotSupportedError``, naming the rule). Where the device holds two rules of one marked
        name, it raises the no-acknowledgement error, naming them (``docs/archetypes/README.md``,
        "Which error").

        On a family that ``GAPS.md`` (2026-12-26, "rules without the driver's mark that no function
        reports") counts for this member, a rule in a policy container of another name than the
        driver's is reported by no function, for now; the driver's docstring says so and names the
        container.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a rule of a network segment other than the one the driver's
        inventory names, or between two zones that none of the three rule lists covers, is left out
        of this read, for now; the driver's docstring says so.
        """
        ...

    def set_inbound_rules(self, rules: list[L3Rule]) -> None:
        """Replace the ordered inbound (WAN→LAN) policy with *rules*.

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

    def get_inbound_rules(self) -> list[L3Rule]:
        """Return the inbound (WAN→LAN) rules in evaluation order.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``L3Rule``).
        """
        ...

    def set_vpn_rules(self, rules: list[L3Rule]) -> None:
        """Replace the ordered site-to-site VPN policy with *rules*.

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

    def get_vpn_rules(self) -> list[L3Rule]:
        """Return the site-to-site VPN rules in evaluation order.

        Every rule is reported; a match condition the record has no field for is named in the rule's
        ``unreported_matches`` (``L3Rule``).
        """
        ...
