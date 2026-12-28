"""Control-plane protection template — the counters of the device's own control-plane policy.

In scope: a read of the passed and dropped packets per control-plane class. Out of scope: a
write of a control-plane limit; the limit is provisioned on the test bed.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import ControlPlaneClassCounters


@runtime_checkable
class ControlPlaneProtection(Protocol):
    """Abstract contract for the counters of the device's control-plane protection.

    No write: the families protect the control plane by different mechanisms with no shared
    shape, and the limit is provisioned on the test bed.
    """

    def get_control_plane_counters(self) -> list[ControlPlaneClassCounters]:
        """Return the passed and dropped packets of each control-plane class.

        ``class_name`` is the device's own word, an open value: the classes are fixed packet
        types on some families and user-defined on others. A counter the family does not publish
        is ``None``; a family with no control-plane counter refuses the member. A device with no
        control-plane policy provisioned returns ``[]``. A family with two counting mechanisms
        states in its driver which one it reads.
        """
        ...
