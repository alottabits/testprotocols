"""BGP template — WAN edge (twin and managed appliance).

Defines the abstract contract for a WAN edge's BGP: one configuration record
(local AS + neighbors + advertised networks), written within its read's reach
(``docs/archetypes/README.md``, "Read and write reach"), plus operational
reads of neighbor session state and learned prefixes.

The config/read split is deliberate and per-method: the configuration write
and its paired configuration read are universal across the reviewed
management planes, while the two *operational* reads are not — a product
without a published BGP state read raises unsupported-capability on those
methods rather than approximating.

In scope: BGP process configuration (one record, idempotent), neighbor
session status, learned-prefix read.

Out of scope: RIB reads (see ``router``), static routes (see
``static_routes``), route maps / filters / per-neighbor policy (grow on
evidence), and other dynamic routing protocols (no driving test).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import BgpConfig, BgpPeerStatus
from testprotocols.models.wan_edge import RouteEntry


@runtime_checkable
class Bgp(Protocol):
    """Abstract contract for a WAN edge's BGP configuration and state."""

    def set_bgp_config(self, config: BgpConfig) -> None:
        """Write the BGP configuration *config* (idempotent).

        The reported fields are written; an object in the record is created or updated in place,
        one absent is removed only if the read reports it; unreported parameters keep their
        values (``docs/archetypes/README.md``, "Read and write reach").

        Reading the configuration back (``get_bgp_config``) reports the neighbours and the
        advertised networks in no particular order, and a device that removes a disabled BGP process
        reports it as ``enabled=False``, AS 0 and no neighbours or networks.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found BGP configuration where the family commits atomically, otherwise the
        steps applied before the rejection.
        """
        ...

    def get_bgp_config(self) -> BgpConfig:
        """Return the stored BGP configuration (the paired read of the write)."""
        ...

    def get_bgp_neighbors(self) -> list[BgpPeerStatus]:
        """Return the operational status of every configured neighbor.

        Operational read — products without a published BGP state read
        raise unsupported-capability rather than approximating.
        """
        ...

    def get_learned_routes(self) -> list[RouteEntry]:
        """Return BGP-learned prefixes (operational read; same convention).

        ``gateway`` carries the peer next-hop; ``interface`` may be empty
        when not reported.
        """
        ...


@runtime_checkable
class BgpWhiteBox(Bgp, Protocol):
    """White-box extension of Bgp: operator levers with no intent-level equivalent.

    Drivers with exec-level access to the device satisfy it; drivers that only
    reach an intent-level management plane satisfy the base ``Bgp`` alone.
    Tests that need a lever pin against ``BgpWhiteBox`` and accept the
    collection-skip on drivers that do not satisfy it (LEVELS.md).
    """

    def reset_session(self, peer: str) -> None:
        """Hard-reset the BGP session to *peer* (its neighbour address).

        The session drops and re-establishes; learned routes are withdrawn and
        re-learned. Raises KeyError if *peer* is not a configured neighbour.
        """
        ...
