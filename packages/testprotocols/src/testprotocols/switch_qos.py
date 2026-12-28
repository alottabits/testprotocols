"""Switch QoS — classification rules, DSCP->CoS map, and trust mode."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import PortQosRule, PortScope, QosRule, QosTrustMode


@runtime_checkable
class SwitchQos(Protocol):
    """Abstract contract for switch QoS.

    Explicit queue-scheduler / per-port rate-limit tuning is out of scope
    (deferred); a product with limited scheduler control normalizes to
    rules + trust/map.
    """

    def set_trust_mode(self, port: str, mode: QosTrustMode) -> None:
        """Set the QoS trust mode on *port*; paired read ``get_trust_mode``.

        The write changes only the trust mode of the port; the rules' attachment does not
        follow it: the ports the classification rules take effect on are set by ``set_rules``
        and read by ``get_rule_ports``.
        """
        ...

    def get_trust_mode(self, port: str) -> QosTrustMode:
        """Return the QoS trust mode on *port*, as ``set_trust_mode`` sets it.

        Raises ``NotSupportedError`` where the family publishes no such read.
        """
        ...

    def set_dscp_cos_map(self, mapping: dict[int, int]) -> None:
        """Replace the DSCP->CoS map; paired read ``get_dscp_cos_map``.

        Replace means that a DSCP value absent from *mapping* returns to the device default.
        A family whose unmapped value is not the device default (one that merges, or whose
        driver writes what an unmapped value becomes) says so with a ``lossy:`` line naming
        that value.

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found DSCP->CoS map where the
        family commits atomically, otherwise the steps applied before the
        rejection.
        """
        ...

    def get_dscp_cos_map(self) -> dict[int, int]:
        """Return the whole DSCP->CoS table the device holds: one entry per DSCP value 0 to
        63, defaults included.

        After a write, the keys written read as written and every other key reads the device
        default, or, on a family whose ``lossy:`` line names another unmapped value, that
        value. The read returns the shape ``set_dscp_cos_map`` takes; should the map be
        retyped to a record, both members change together.

        Raises ``NotSupportedError`` where the family publishes no such read; a family that
        holds a DSCP-to-queue table rather than a DSCP-to-CoS map raises it here.
        """
        ...

    def set_rules(self, rules: list[QosRule], ports: PortScope | list[str] | None = None) -> None:
        """Replace the ordered QoS classification rule list and the ports it takes effect on.

        This member manages one rule list and one port set; the write replaces the list and the
        scope together. A list the switch holds beside it is left as held. With a non-empty rule
        list, where a port of the requested scope holds another list, and the managed one could take
        effect there only by replacing it, the write is refused per value (``NotSupportedError``),
        naming the port and that list, and nothing is sent. The way out is a port list without that
        port; no function of ``SwitchQos`` removes the other list. ``PortScope.ALL`` covers every
        port, so one such port is enough. Where the other list is bound to the whole switch, no port
        list avoids it: a port the managed list is not on already is refused, and the refusal says
        that no port list avoids it. A scope the managed list already holds displaces nothing, so
        writing it again is sent. *ports*
        ``PortScope.ALL`` is every port of this switch; a list of ports means the rules take effect
        on the ports named and on no other. A port the switch does not have is a ``KeyError``,
        before any write. An empty port list with a non-empty rule list holds the rules bound to no
        port; a family that cannot hold rules so refuses it per value (``NotSupportedError``),
        before any write. ``set_rules([], ...)`` is accepted with any scope, ``[]`` included: with
        no rules there is nothing to take effect. The scope of an empty rule list is not held:
        ``get_rule_ports`` then reads ``[]`` whatever scope was passed, the one stated exception to
        "Reads back". Paired reads ``get_rules`` and ``get_rule_ports``.

        A family that attaches the rules switch-wide only refuses a port list per value
        (``NotSupportedError``). A family that cannot make the rules take effect refuses the
        member. A family whose rules live in a shared object (several switches) follows
        "Shared-object scope" (``docs/archetypes/README.md``): it accepts ``PortScope.ALL``,
        which does take effect on every port of this switch, states the network-wide reach in
        a ``lossy:`` line, and refuses a port list per value where it cannot narrow the rules
        to ports. Where the family's documented mechanism makes the replace of the rules and
        the scope atomic (one commit of a candidate configuration; a configuration session),
        the driver uses it; only a window the family cannot avoid is stated, in a ``lossy:``
        line that cites its source.

        During the period a call without *ports* (``None``, the default) is accepted: the
        driver warns (``DeprecationWarning``) and acts as ``PortScope.ALL``. Each implementing
        driver raises the warning, attributed to the caller's line (``stacklevel=2`` from the
        member); nothing in ``testprotocols`` warns. A consumer that runs with warnings as
        errors sees the warning only on the deprecated call form: it migrates the call before
        it upgrades, or filters this ``DeprecationWarning`` for the period
        (``filterwarnings``); the migrated call never warns.

        Requested entries are paired with held ones by the key, the rule's selection and
        *unreported_matches* (``QosRule``) (``docs/archetypes/README.md``, "Matched by key";
        ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a label, and
        no selector is resolved by a pick ("Nothing picked"): two entries of one request that share
        a label are accepted where the family holds the name as a label; where the family's device
        keys the entry by that name (it refuses a second entry of one name), a request holding two
        entries of one name is refused per value (``NotSupportedError``, naming the name), nothing
        sent.

        Where the device holds two entries of one key, the read reports both. A write whose list
        leaves that key out is sent and removes both, the empty list included. A write whose list
        keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing
        is sent, since the driver cannot tell which of the two to keep; writing the list without
        that key first is the way out. What a cut-off write of the same function left, two entries
        of one key or one object the record cannot state, is completed instead
        (``docs/archetypes/README.md``, "Matched by key"). A request holding two entries of one key
        is refused per value (``NotSupportedError``, naming the key), before any write. This is not
        a caller error: a device can hold it. Where the read raises over an entry, a non-empty list
        raises the same no-acknowledgement error, and nothing is sent; the empty list is sent and
        removes it.

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found rule list where the family
        commits atomically, otherwise the steps applied before the rejection; the
        sentence covers the scope.

        Deprecated: a call without *ports*; pass ``PortScope.ALL`` or the ports meant. At
        removal *ports* becomes required, ``PortScope | list[str]``, and the default goes.
        Removal not before the first release 6 months after the release that deprecates it.
        """
        ...

    def get_rules(self) -> list[QosRule]:
        """Return the one rule list ``set_rules`` manages. Other lists the switch holds are not in
        it; the driver's docstring says how it knows the managed list. ``get_port_rules`` reports
        the rules of every list on a port.

        Each rule is returned with its own state (``QosRule.enabled``); a rule held switched off is
        returned in its place. Every rule of the list is reported; a match condition the record has
        no field for is named in the rule's ``unreported_matches``.
        """
        ...

    def get_rule_ports(self) -> PortScope | list[str]:
        """Return the scope the list ``set_rules`` manages takes effect on, as ``set_rules`` sets
        it.

        ``PortScope.ALL`` (every port of this switch), or the ports in the family's order
        (compared as a set), or ``[]``: the rules are bound to no port, whether or not rules are
        held. Every value it returns has one meaning, and
        ``set_rules(get_rules(), get_rule_ports())`` always sends a call the member accepts.
        """
        ...

    def get_port_rules(self, port: str) -> list[PortQosRule]:
        """Return the rules of every list bound to *port*, or to the whole switch, that act on the
        port, whoever made them, in the order in which the device evaluates them.

        The rules come from any list the device applies to the port: its own, one several ports
        share, or one for the whole switch. A rule held switched off is returned in its place, with
        ``enabled=False``. Where a list on the port takes the place of a switch-wide one, only the
        list that acts is returned. ``[]`` means that no such rule applies. Rules bound to a VLAN or
        a routed interface can also mark the port's traffic. They are not the port's and are not
        returned, and no member reads them (``GAPS.md``); the driver's docstring says where the
        family has them.

        The read raises the no-acknowledgement error, naming the port and the rule or lists, where a
        rule that applies cannot be stated by ``QosRule``, or where two lists apply and the family's
        documentation does not say in which order. Another port's read is not affected. Raises
        ``KeyError`` for a port the switch does not have.
        """
        ...
