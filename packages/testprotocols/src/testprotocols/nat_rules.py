"""NAT rules — outcome-shaped NAT: 1:1, 1:Many (PAT) and port-forwarding.

Defines the abstract contract for a device's NAT surfaces: 1:1 NAT, 1:Many
(PAT), and port-forwarding (DNAT). Each is an ordered list read and replaced as
a whole — the outcome-keyed shape, distinct from the host-tier ``nat.Nat``
(iptables SNAT/DNAT primitives, add/remove by name) used by the Linux digital
twin.

In scope: read/replace the 1:1, 1:Many, and port-forwarding rule lists.

Out of scope: low-level iptables NAT primitives (see ``nat``), firewall rules
(see ``l3_firewall`` / ``l7_firewall``).

Formerly ``ApplianceNat``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import (
    OneToManyNatRule,
    OneToOneNatRule,
    PortForwardRule,
)


@runtime_checkable
class NatRules(Protocol):
    """Abstract contract for a device's NAT rule sets."""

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
