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

        Writing a type takes away every form of access control the type does not name, so the port
        reads back as written: ``DOT1X`` switches MAC authentication off, and ``OPEN`` removes
        802.1X, MAC authentication, the allow list and address learning. *max_macs* is a field of
        its own and is written as given.

        So ``None``, the default of *max_macs*, removes a held limit, or is refused per value where
        the family documents no form to remove it: a caller who wants to keep the limit states it.

        An allow list, a *max_macs* or a *sticky* the family cannot hold beside the type (an allow
        list beside ``DOT1X``, say) is refused per value, with nothing sent; it is never left out
        silently.

        Writing ``DOT1X_OR_MAC_AUTH`` keeps the order the port holds between the two methods. For a
        port that holds none, the driver's docstring states the order it writes, with its source.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found policy where the family commits atomically, otherwise the steps applied
        before the rejection.
        """
        ...

    def get_access_policy(self, port: str) -> AccessPolicy:
        """Return the access policy for *port*.

        A combination no member of ``AccessPolicyType`` names (both methods required, say) raises
        the no-acknowledgement error naming the port and the settings; it never reads as the nearest
        member.
        """
        ...
