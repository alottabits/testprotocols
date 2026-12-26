"""L7 firewall template — application-aware allow/deny for a managed appliance.

Defines the abstract contract for an SD-WAN appliance's L7 (application-aware)
firewall: an ordered list of rules that match by application, application
category, host, port, or IP range and allow/deny accordingly. Like
``l3_firewall.L3Firewall`` the policy is read as a whole list and replaced within its
read's reach.

In scope: read and replace the ordered L7 rule list.

Out of scope: L3 5-tuple filtering (see ``l3_firewall``), URL / content-category
blocking (see ``content_filtering``), and traffic shaping (see
``traffic_shaping``).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import L7Rule


@runtime_checkable
class L7Firewall(Protocol):
    """Abstract contract for an appliance's ordered L7 firewall policy."""

    def set_rules(self, rules: list[L7Rule]) -> None:
        """Replace the ordered L7 policy with *rules* (complete, in order, as the read
        reports it).

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        Each rule's traffic class is its *match* when filled, else its released
        *match_type* / *value*; a match kind the product cannot classify on is refused per
        value, before any change.

        On a family whose outbound address rules and application rules are one device list in which
        the first match decides, this member and ``L3Firewall.set_outbound_rules`` share it. Each
        reports and writes its own rules and leaves the other's as held, and between the two a rule
        that blocks goes ahead of one that allows, whichever list is written first
        (``docs/archetypes/README.md``, "Matched by key").

        On a family whose URL rules sit in the firewall rule list this member writes
        (``ContentFiltering.set_url_patterns``), a rule carrying the URL members' mark (the name
        mark the driver writes, which its docstring states) is neither reported nor written, and the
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

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found L7 policy where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def get_rules(self) -> list[L7Rule]:
        """Return the L7 rules in evaluation order.

        Every rule is reported but those named below; a match condition the record has no field for
        is named in the rule's ``unreported_matches`` (``L7Rule``).

        On a family whose outbound address rules and application rules are one device list in which
        the first match decides, this read reports its own rules in their order; no read shows their
        place among the rules of ``L3Firewall.get_outbound_rules`` (``GAPS.md``, 2026-12-26).

        On a family whose URL rules sit in the firewall rule list this member reads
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
        inventory names is left out of this read, for now; the driver's docstring says so.
        """
        ...
