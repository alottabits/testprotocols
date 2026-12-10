"""Per-port access policy — 802.1X / MAB / MAC limit / sticky.

The access policy references RADIUS servers *by name* from the composed
``radius`` (``AaaClient``) registry; address/port/secret resolution is the
driver's concern.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.switch import AccessPolicy


@runtime_checkable
class PortSecurity(Protocol):
    """Abstract contract for per-port access policy."""

    def set_access_policy(self, policy: AccessPolicy) -> None:
        """Apply the access policy for ``policy.port``.

        Create the object, or update in place the parameters the record holds; every other
        parameter keeps its value; a family that can only recreate carries the other values
        across or refuses (``docs/archetypes/README.md``, "Read and write reach").

        A ``policy.policy_type`` the family cannot set is refused per value
        (``docs/archetypes/README.md``, "Per-value refusal").
        """
        ...

    def get_access_policy(self, port: str) -> AccessPolicy:
        """Return the access policy for *port*."""
        ...
