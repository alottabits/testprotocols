"""Access lists — one ordered L2 + L3/L4 rule set per binding + direction.

One ACL engine matching MAC/VLAN and IP 5-tuple fields, so this is one
capability (not separate L2/L3 protocols). Rules reuse ``RuleAction`` /
``RuleProtocol``; the record is ``SwitchAclRule``. A binding is an
``AclBinding``: an interface (a port or a routed interface), a VLAN, or the
device's own management services, ingress or egress, applied as an ordered
whole-list replace. Distinct from ``PacketFilter`` (per-chain host rule
administration). ``SwitchAcl`` keeps the released ``str`` binding
(``testprotocols.switch_acl``).

Unmatched traffic is denied. A list is ordered and the first matching rule
decides; traffic no rule matches is dropped, whatever the device's own default
for an unmatched packet. A driver closes every non-empty list, in each address
family the binding filters, with an explicit deny-all closing element of its
own, never by leaving a list empty, and the read strips that element. An empty
rule list removes the filter: the driver unbinds every slot it owns for the
binding, and the objects that carry the driver's name mark (a name the driver
gives every object it creates, stated by the driver) are deleted, whoever
created them; an object without the mark stays, whoever created it
(``docs/archetypes/README.md``, "Read and write reach"). A binding left open
to unmatched traffic reads back with a trailing allow-any rule, so a read of
the written rules does not match them.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import AclBinding, AclDirection, SwitchAclRule


@runtime_checkable
class AccessLists(Protocol):
    """Abstract contract for ordered access lists."""

    def set_acl(
        self, binding: AclBinding, direction: AclDirection, rules: list[SwitchAclRule]
    ) -> None:
        """Replace the ordered ACL bound to *binding* in *direction*.

        *binding* is an ``InterfaceBinding`` (a port or an L3 interface), a
        ``VlanBinding``, or a ``ManagementBinding`` for traffic to the device's
        own management services. ``ManagementBinding()`` filters every service,
        each rule's ``protocol`` and ``dst_port`` selecting the service it
        matches; ``ManagementBinding(service)`` binds to one ``ManagementService``
        alone where the device filters that service on its own. A device that
        filters several services through one shared slot refuses a
        single-service binding, as it refuses any binding it cannot express
        (unsupported-capability). A *direction* the binding cannot take is
        refused the same way (``docs/archetypes/README.md``, "Per-value
        refusal").

        The first matching rule decides and traffic no rule matches is denied:
        a non-empty *rules* is closed in each address family the binding
        filters by the driver's own deny-all closing element. An empty *rules*
        removes the filter: every slot the driver owns for the binding is unbound, and
        the objects that carry the driver's name mark (a name the driver gives every
        object it creates, stated by the driver) are deleted, whoever created them; an
        object without the mark stays, whoever created it
        (``docs/archetypes/README.md``, "Read and write reach").

        A list another binding also names is not rewritten in place, since the write would
        change what that binding filters: the driver gives *binding* a list of its own where
        the family can, and otherwise refuses the write per value, naming the other bindings
        (``docs/archetypes/README.md``, "Per-value refusal"). The deprecated ``SwitchAcl``
        keeps its released behaviour for its period.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found ACL bound to *binding* in *direction* where the family commits
        atomically, otherwise the steps applied before the rejection.
        """
        ...

    def get_acl(self, binding: AclBinding, direction: AclDirection) -> list[SwitchAclRule]:
        """Return the ordered ACL for *binding* / *direction*.

        The driver's closing element is not returned. When the binding holds
        rules but lets unmatched traffic through anywhere — an address family
        left unbound, a missing or empty list, a closing element that is not an
        active deny-all, or a device default that passes unmatched traffic —
        the rules are followed by an allow-any rule, so a read after a write
        does not match the rules written. A binding with no filter reads back empty.
        """
        ...
