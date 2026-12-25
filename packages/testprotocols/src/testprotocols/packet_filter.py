"""Firewall / PacketFilter template.

Defines the abstract contract for stateless and stateful packet-filtering
rules on a device's INPUT, OUTPUT, and FORWARD paths. Rules are addressed
by a stable logical *name* and expressed as transport-agnostic
``FirewallRule`` records — drivers translate into iptables, nftables,
pf, or vendor CLI as appropriate.

In scope: per-chain rule administration (add / remove / list / get /
flush), a rule's own switch, chain default-policy control, and per-rule packet/byte counters.

Out of scope: NAT (see ``nat``), high-level port forwarding (see the
``Firewall`` Protocol in ``firewall``, which extends ``PacketFilter``
with port-mapping methods), conntrack inspection (see ``conntrack``),
zone-based policy (see ``firewall_zones``), and L7 application-aware
classification (see ``l7_firewall`` for managed appliances).

The IPv4 / IPv6 split is not a contract dimension — each rule's address
family is inferred from its CIDR fields. Drivers that maintain separate
v4/v6 tables internally do so transparently.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.firewall import Chain, DefaultAction, FirewallRule, RuleCounters


@runtime_checkable
class PacketFilter(Protocol):
    """Abstract contract for stateless / stateful packet filtering."""

    # --- Rule lifecycle ---

    def add_rule(
        self,
        chain: Chain | str,
        rule: FirewallRule,
        position: int | None = None,
    ) -> None:
        """Insert *rule* into *chain* at *position*.

        *chain* is a :class:`~testprotocols.models.Chain` (``INPUT``, ``OUTPUT``,
        ``FORWARD``); every other *chain* parameter here is the same, except
        ``get_rule_counter_values`` and ``set_rule_enabled``, which take the bare enum. An
        unknown string raises
        ``ValueError``. *position* is 1-based: ``1`` inserts at the top, ``None`` appends at
        the end. *position* counts every rule ``list_rules`` reports, a rule that is off included.

        Deprecated: the plain ``str`` form of *chain*, on this and every other *chain*
        parameter here; each narrows to :class:`~testprotocols.models.Chain`. Removal not
        before the first release 6 months after the release that deprecates it.

        Raises ValueError if *chain* is unknown, if a rule named
        ``rule.name`` already exists in *chain*, or if *position* is
        less than 1.
        """
        ...

    def remove_rule(self, chain: Chain | str, name: str) -> None:
        """Remove the rule identified by *name* from *chain*.

        Raises ValueError if *chain* is unknown.
        Raises KeyError if no rule with that name exists in *chain*.
        """
        ...

    def list_rules(self, chain: Chain | str) -> list[FirewallRule]:
        """Return all rules currently installed in *chain*, in evaluation order.

        Each rule is returned with its own state (``FirewallRule.enabled``); a rule held switched
        off is returned in its place. Every rule is reported; a match condition the record has no
        field for is named in the rule's ``unreported_matches``.

        Raises ValueError if *chain* is unknown.
        """
        ...

    def get_rule(self, chain: Chain | str, name: str) -> FirewallRule:
        """Return the rule identified by *name* in *chain*.

        A match condition the record has no field for is named in ``unreported_matches``, as
        ``list_rules`` does.

        Raises ValueError if *chain* is unknown.
        Raises KeyError if no rule with that name exists in *chain*.
        """
        ...

    def set_rule_enabled(self, chain: Chain, name: str, enabled: bool) -> None:
        """Switch the rule *name* in *chain* on or off in place, without removing it: it keeps its
        place in the evaluation order and its other values.

        Paired read: ``get_rule(chain, name).enabled``. Raises ``KeyError`` if no rule with that
        name exists in *chain*. A family whose rules have no switch refuses ``False`` per value
        (``NotSupportedError``) before anything is sent; ``True`` there sends nothing. Where the
        family changes a rule's state only by removing the rule and adding it again, the driver
        carries the rule's other values and its place across and states the window in its
        ``lossy:`` line.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found rule where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def flush_chain(self, chain: Chain | str) -> None:
        """Remove every rule from *chain*. Default policy is unchanged.

        Raises ValueError if *chain* is unknown.
        """
        ...

    # --- Default policy ---

    def set_default_policy(self, chain: Chain | str, policy: DefaultAction | str) -> None:
        """Set the default action for traffic on *chain* that matches no rule.

        *policy* is a :class:`~testprotocols.models.DefaultAction` (``accept``,
        ``drop``, ``reject``). Raises ValueError if *chain* is unknown or *policy* is not a
        valid value.

        Deprecated: the plain ``str`` form of *policy*; the parameter narrows to
        :class:`~testprotocols.models.DefaultAction`. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...

    def get_default_policy(self, chain: Chain | str) -> str:
        """Return the current default policy of *chain*.

        The result is a ``str`` (``"accept"``, ``"drop"``, ``"reject"``). A driver may already
        return the member.

        Deprecated: the return type ``str``; it narrows to
        :class:`~testprotocols.models.DefaultAction`. A ``DefaultAction`` is a ``str``, so a
        caller that compares with the plain words keeps working. Removal not before the first
        release 6 months after the release that deprecates it.

        Raises ValueError if *chain* is unknown.
        """
        ...

    # --- Counters ---

    def get_rule_counter_values(self, chain: Chain, name: str) -> RuleCounters:
        """Return what the rule has matched since it was added, as
        :class:`~testprotocols.models.RuleCounters`.

        *chain* is a :class:`~testprotocols.models.Chain`: the member is new and has no
        released text form, so a caller holding the chain as text converts it with
        ``Chain(text)``.

        Raises ValueError if *chain* is unknown.
        Raises KeyError if no rule with that name exists in *chain*.
        Drivers without per-rule counter support raise ``NotSupportedError`` (the stub the
        extend rule of ``docs/proposals/README.md`` gives a new member; the deprecated
        member's ``NotImplementedError`` stays as released).
        """
        ...

    @deprecated(
        "Deprecated: use get_rule_counter_values. Removal not before the first "
        "release 6 months after the release that deprecates it.",
        category=None,
    )
    def get_rule_counters(self, chain: Chain | str, name: str) -> tuple[int, int]:
        """Return ``(packets, bytes)`` matched by the rule since it was added.

        Raises ValueError if *chain* is unknown.
        Raises KeyError if no rule with that name exists in *chain*.
        Drivers without per-rule counter support raise NotImplementedError.

        Deprecated: use :meth:`get_rule_counter_values`. Removal not before the first release 6
        months after the release that deprecates it.
        """
        ...


@runtime_checkable
class PacketFilterWhiteBox(PacketFilter, Protocol):
    """White-box extension of PacketFilter for raw kernel-level introspection.

    Linux drivers that can shell into the box satisfy this extension by
    capturing the underlying iptables / nftables ruleset. Vendor-RTOS or
    locked-down devices typically satisfy only the base ``PacketFilter``
    Protocol; tests requiring kernel-level rule verification should pin
    against ``PacketFilterWhiteBox`` and accept the collection-skip on
    drivers that don't satisfy it (per the ``@white_box`` scenario tag rule).
    """

    def get_kernel_iptables_dump(self) -> str:
        """Return the raw ``iptables-save`` output (legacy iptables backend).

        For drivers running on a Linux kernel with the legacy iptables
        backend. Format is the standard iptables-save serialisation. Tests
        parse this to verify rules landed at the kernel level rather than
        only in the driver's intermediate state.
        """
        ...

    def get_nftables_ruleset(self) -> str:
        """Return the raw ``nft list ruleset`` output (nftables backend).

        For drivers running on a Linux kernel with the nftables backend.
        Format is the standard nftables ruleset serialisation. Returns
        the entire ruleset across all tables and families; tests grep
        for the rules they care about.
        """
        ...
