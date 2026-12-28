"""Unified L2 + L3/L4 switch ACL — one ordered rule set per binding + direction.

The reviewed switches use one ACL engine matching MAC/VLAN and IP 5-tuple
fields, so this is one capability (not separate L2/L3 protocols). Rules reuse
``RuleAction`` / ``RuleProtocol``; the record is ``SwitchAclRule``. Bindings are
by port or VLAN, ingress or egress, applied as an ordered whole-list replace.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.switch import AclDirection, SwitchAclRule


@deprecated(
    "Deprecated: use AccessLists. Removal not before the first release 6 months after the "
    "release that deprecates it.",
    category=None,
)
@runtime_checkable
class SwitchAcl(Protocol):
    """Abstract contract for the switch ACL.

    Deprecated: use :class:`AccessLists`. Removal not before the first release 6 months after
    the release that deprecates it.
    """

    def set_acl(self, binding: str, direction: AclDirection, rules: list[SwitchAclRule]) -> None:
        """Replace the ordered ACL bound to *binding* (a port or ``vlan:<id>``)
        in *direction*.

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found ACL bound to *binding* in
        *direction* where the family commits atomically, otherwise the steps
        applied before the rejection.
        """
        ...

    def get_acl(self, binding: str, direction: AclDirection) -> list[SwitchAclRule]:
        """Return the ordered ACL for *binding* / *direction*."""
        ...
