"""NAT rules — 1:1, 1:Many (PAT), port-forwarding and outbound source NAT; the translation read.

Defines the abstract contract for a device's NAT surfaces: 1:1 NAT, 1:Many
(PAT), port-forwarding (DNAT) and outbound source NAT (port overload). Each is a
list read and replaced as a whole — the outcome-keyed shape, distinct from the
host-tier ``nat.Nat`` (iptables SNAT/DNAT primitives, add/remove by name) used
by the Linux digital twin. A typed read reports the translations the device
holds.

In scope: read/replace the 1:1, 1:Many, port-forwarding and outbound source-NAT rule lists,
and the read of the translations the device holds.

Out of scope: low-level iptables NAT primitives (see ``nat``), firewall rules
(see ``l3_firewall`` / ``l7_firewall``).

Formerly ``ApplianceNat``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import NatTranslation, OutboundNatRule
from testprotocols.models.sdwan_appliance import (
    OneToManyNatRule,
    OneToOneNatRule,
    PortForwardRule,
)


@runtime_checkable
class NatRules(Protocol):
    """Abstract contract for a device's NAT rule sets.

    Four rule lists (1:1, 1:Many, port forwarding and outbound source NAT), each replaced
    whole, and the read of the translations the device holds.
    """

    def set_one_to_one_rules(self, rules: list[OneToOneNatRule]) -> None:
        """Replace the 1:1 NAT mapping list with *rules*.

        Reading the list back (``get_one_to_one_rules``) reports the mappings in no particular
        order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found 1:1 NAT mapping list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_one_to_one_rules(self) -> list[OneToOneNatRule]:
        """Return the 1:1 NAT mappings."""
        ...

    def set_one_to_many_rules(self, rules: list[OneToManyNatRule]) -> None:
        """Replace the 1:Many (PAT) mapping list with *rules*.

        Reading the list back (``get_one_to_many_rules``) reports the mappings, and each mapping's
        port forwards, in no particular order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found 1:Many mapping list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_one_to_many_rules(self) -> list[OneToManyNatRule]:
        """Return the 1:Many (PAT) mappings."""
        ...

    def set_port_forwarding_rules(self, rules: list[PortForwardRule]) -> None:
        """Replace the port-forwarding rule list with *rules*.

        Reading the list back (``get_port_forwarding_rules``) reports the rules in no particular
        order.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found port-forwarding rule list where the family commits atomically,
        otherwise the steps applied before the rejection.
        """
        ...

    def get_port_forwarding_rules(self) -> list[PortForwardRule]:
        """Return the port-forwarding rules."""
        ...

    def set_outbound_rules(self, rules: list[OutboundNatRule]) -> None:
        """Replace the outbound source-NAT rule list with *rules*.

        Inside hosts that leave through an uplink share one address, their ports rewritten. One
        rule per uplink, keyed by ``uplink``; there is no ``"any"`` uplink. Ports are always
        rewritten (port overload), and ``translated_address`` is a pool of one address, ``None``
        meaning the uplink's own. The rule's inside is every routed interface other than
        ``uplink``.

        Traffic from a source outside a non-empty ``source_cidrs`` is not translated by the rule;
        what the device then does with it is its own policy, and a family that drops it states
        that in its driver. How a family expresses the source limit (an access list the driver
        creates, a field of the rule) is the driver's concern.

        A family refuses per value a non-empty ``source_cidrs`` it cannot narrow to, or a
        ``None`` ``translated_address`` where it cannot use the uplink's own address. A family with
        no source NAT on its plane refuses both members, this one and ``get_outbound_rules``.

        Outbound translation has one writer per device: on a device whose ``NatRules`` writes
        outbound rules, ``FirewallZones.set_zone_defaults`` refuses ``masquerade=True`` per value.

        Reading the list back (``get_outbound_rules``) reports the rules in no particular order.

        On a device whose outbound translation is a setting of each uplink rather than a table of
        rules, the list is that setting: an uplink no rule names does not translate, the empty
        list turns translation off on every uplink, and a device that cannot turn it off on an
        uplink refuses per value, naming the uplink. On a device whose outbound translation is a
        table of rules, the list is the rules this member manages, and the empty list removes
        them all.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found outbound rule list where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_outbound_rules(self) -> list[OutboundNatRule]:
        """Return the outbound source-NAT rules, one per uplink, in no particular order.

        On a device whose outbound translation is a setting of each uplink, the list is the
        device's translation state per uplink: an uplink that translates by default reads as a
        rule although no rule was written, the empty list means no uplink translates, and a state
        the driver cannot read raises instead of reading as an empty list.

        On a device whose outbound translation is a table of rules, the list is the rules this
        member manages: translation the device holds in another form is not listed, and the
        empty list means the driver holds no rule, not that no uplink translates.

        A family with no source NAT on its plane refuses both members, this one and
        ``set_outbound_rules``.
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
