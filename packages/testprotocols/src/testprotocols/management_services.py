"""Management services template — which of the device's own management services it accepts.

In scope: a read of each management service's state. Out of scope: a write of a service's
state, and password, banner, timeout and stored-secret posture.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import ManagementServiceState


@runtime_checkable
class ManagementServices(Protocol):
    """Abstract contract for the state of the device's own management services.

    No write: the families show no common shape for setting which services are active. This
    read says what the device is configured to accept; ``AccessLists`` filters a service and
    does not say whether it runs, and a scan from a test host shows only what that host can
    reach.
    """

    def list_services(self) -> list[ManagementServiceState]:
        """Return the state of each management service the family has.

        Every service the family has is listed. ``enabled`` is ``True`` when the device accepts
        the service on at least one interface or line, an access filter aside; it is ``None``
        where the family has the service but publishes no state for it. A service the family
        lacks is omitted.
        """
        ...
